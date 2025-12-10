import json
from typing import Dict, Any

import requests

from .config import AppConfig


def translate_text(source: str, config: AppConfig) -> str:
    """
    调用 DeepSeek 翻译（默认走 chat/completions 风格），可替换为自建服务。
    """
    if not config.api_key:
        return "[未配置 DEEPSEEK_API_KEY，已跳过翻译]\n" + source

    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    target = config.target_lang or "zh"
    prompt_tpl = config.translate_prompt or (
        "你是专业翻译助手。仅返回译文，不要解释或添加前后缀。\n"
        "目标语言：{target}\n"
        "请将以下文本翻译为目标语言：\n"
        "{source}"
    )
    prompt = prompt_tpl.format(target=target, source=source)

    body: Dict[str, Any] = {
        "model": config.translate_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }

    try:
        resp = requests.post(
            config.translate_endpoint,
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
                    return str(message["content"]).strip()
        return json.dumps(payload, ensure_ascii=False)
    except Exception as exc:  # noqa: BLE001
        return f"[翻译调用失败: {exc}]\n{source}"

