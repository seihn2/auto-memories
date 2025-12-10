"""
使用 SiliconFlow /chat/completions 多模态接口对同一图片做 OCR，对比两个模型：
- Qwen/Qwen3-VL-32B-Instruct
- deepseek-ai/DeepSeek-OCR

要求：
1) 准备 .env，包含 DEEPSEEK_API_KEY（SiliconFlow Key），可选自定义端点 TRANSLATE_ENDPOINT。
2) 将测试图片放在 tmp_files/cn_ocr_test.png（或通过命令行参数传入）。

运行：
  cd ocr_overlay_app
  .\.venv\Scripts\Activate.ps1
  python scripts/dual_ocr_test.py tmp_files/cn_ocr_test.png
"""

import base64
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any

import requests
from dotenv import load_dotenv


def load_key_and_endpoint() -> Dict[str, str]:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY", "")
    endpoint = os.getenv("TRANSLATE_ENDPOINT", "https://api.siliconflow.cn/v1/chat/completions")
    if not endpoint.startswith("http"):
        endpoint = "https://api.siliconflow.cn/v1/chat/completions"
    return {"api_key": api_key, "endpoint": endpoint}


def image_to_data_url(path: Path) -> str:
    data = path.read_bytes()
    b64 = base64.b64encode(data).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def run_ocr(model: str, image_data_url: str, api_key: str, endpoint: str) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body: Dict[str, Any] = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": image_data_url, "detail": "high"},
                    },
                    {
                        "type": "text",
                        "text": "Extract all visible text verbatim. Keep line breaks. Output plain text only.",
                    },
                ],
            }
        ],
        "temperature": 0,
    }
    resp = requests.post(endpoint, headers=headers, json=body, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    if isinstance(payload, dict):
        choices = payload.get("choices")
        if choices and isinstance(choices, list):
            message = choices[0].get("message") if isinstance(choices[0], dict) else None
            if message and "content" in message:
                content_val = message["content"]
                if isinstance(content_val, str):
                    return content_val.strip()
                if isinstance(content_val, list):
                    texts = [
                        part.get("text", "")
                        for part in content_val
                        if isinstance(part, dict) and part.get("type") == "text"
                    ]
                    if texts:
                        return "\n".join(t.strip() for t in texts if t.strip())
    return json.dumps(payload, ensure_ascii=False)


def main():
    cfg = load_key_and_endpoint()
    if not cfg["api_key"]:
        print("缺少 DEEPSEEK_API_KEY，请在 .env 配置。")
        sys.exit(1)

    image_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("tmp_files/cn_ocr_test.png")
    if not image_path.exists():
        print(f"找不到图片: {image_path}")
        sys.exit(1)

    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("tmp_files/dual_ocr_results.txt")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    data_url = image_to_data_url(image_path)

    models = [
        "Qwen/Qwen3-VL-32B-Instruct",
        "deepseek-ai/DeepSeek-OCR",
    ]

    outputs = []
    for model in models:
        print("=" * 60)
        print(f"Model: {model}")
        try:
            text = run_ocr(model, data_url, cfg["api_key"], cfg["endpoint"])
            print(text)
            outputs.append(f"{'='*60}\nModel: {model}\n{text}")
        except Exception as exc:  # noqa: BLE001
            print(f"[ERROR] {exc}")
            outputs.append(f"{'='*60}\nModel: {model}\n[ERROR] {exc}")

    # 持久化保存
    out_path.write_text("\n\n".join(outputs), encoding="utf-8")
    print(f"\n已保存到 {out_path}")


if __name__ == "__main__":
    main()

