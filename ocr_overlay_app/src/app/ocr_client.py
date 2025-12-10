import json
from typing import Dict, Any

import requests

from .config import AppConfig
from .utils import png_bytes_to_data_url


def run_ocr(image_bytes: bytes, config: AppConfig) -> str:
    """
    使用 /chat/completions 兼容接口进行多模态 OCR。
    参考 SiliconFlow 文档：messages.content 支持 image_url base64。
    """
    if not config.api_key:
        return "[未配置 DEEPSEEK_API_KEY，已跳过 OCR]"

    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    image_data_url = png_bytes_to_data_url(image_bytes)
    lang = "日语"
    # 允许在 config.ocr_prompt 中用 {lang} 占位
    prompt_tpl = config.ocr_prompt or "提取图中的{lang}文本。"
    prompt_text = prompt_tpl.format(lang=lang)
    body: Dict[str, Any] = {
        "model": config.ocr_model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_data_url,
                            "detail": "high",
                        },
                    },
                    {"type": "text", "text": prompt_text},
                ],
            }
        ],
        "temperature": 0,
    }

    try:
        resp = requests.post(
            config.ocr_endpoint,
            headers=headers,
            json=body,
            timeout=config.request_timeout,
        )
        resp.raise_for_status()
        payload = resp.json()
        # OpenAI/DeepSeek chat completion 解析
        if isinstance(payload, dict):
            choices = payload.get("choices")
            if choices and isinstance(choices, list):
                message = choices[0].get("message") if isinstance(choices[0], dict) else None
                if message and "content" in message:
                    # content 可能是字符串或列表
                    content_val = message["content"]
                    if isinstance(content_val, str):
                        return content_val.strip()
                    if isinstance(content_val, list):
                        # 取 text 段落拼接
                        texts = [
                            part.get("text", "")
                            for part in content_val
                            if isinstance(part, dict) and part.get("type") == "text"
                        ]
                        if texts:
                            return "\n".join(t.strip() for t in texts if t.strip())
        return json.dumps(payload, ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001
        return f"[OCR 调用失败: {exc}]"

