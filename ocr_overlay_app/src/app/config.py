import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass
class AppConfig:
    api_key: str
    api_base: str
    ocr_model: str
    ocr_endpoint: str
    translate_model: str
    translate_endpoint: str
    target_lang: str
    request_timeout: float = 30.0
    ocr_prompt: str = ""
    translate_prompt: str = ""


def _normalize_endpoint(endpoint: str, api_base: str) -> str:
    """
    归一化接口地址：
    - 支持 .env 中写绝对地址（含 https://）
    - 支持写相对路径（/images/ocr 或 images/ocr），会自动拼接 api_base
    - 支持 ${VAR} 插值（python-dotenv 已导入到环境，再用 expandvars 兜底）
    """
    if not endpoint:
        return api_base
    ep = os.path.expandvars(endpoint.strip())
    if ep.startswith("http://") or ep.startswith("https://"):
        return ep
    if ep.startswith("/"):
        return api_base.rstrip("/") + ep
    return api_base.rstrip("/") + "/" + ep.lstrip("/")


def load_config() -> AppConfig:
    load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"), override=False)
    load_dotenv(override=False)  # 兼容工作区根目录

    api_base = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1")
    default_translate_ep = os.getenv("TRANSLATE_ENDPOINT", f"{api_base}/chat/completions")
    default_ocr_ep = os.getenv("OCR_ENDPOINT") or default_translate_ep
    return AppConfig(
        api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        api_base=api_base.rstrip("/"),
        ocr_model=os.getenv("OCR_MODEL", "deepseek-ai/DeepSeek-OCR"),
        ocr_endpoint=_normalize_endpoint(default_ocr_ep, api_base),
        translate_model=os.getenv("TRANSLATE_MODEL", "deepseek-ai/DeepSeek-V3.2"),
        translate_endpoint=_normalize_endpoint(default_translate_ep, api_base),
        target_lang=os.getenv("TARGET_LANG", "zh"),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT", "30.0")),
        ocr_prompt=os.getenv(
            "OCR_PROMPT_TEMPLATE",
            "提取图中的{lang}文本。",
        ),
        translate_prompt=os.getenv(
            "TRANSLATE_PROMPT_TEMPLATE",
            (
                "你是专业翻译助手。仅返回译文，不要解释或添加前后缀。\n"
                "目标语言：{target}\n"
                "输入可能为日语/中文/英文，请翻译为目标语言。\n"
                "要求：\n"
                "1) 保持原文的换行/段落/基本排版；\n"
                "2) 专有名词若有不确定请保留原文或用拉丁字母标注；\n"
                "3) 代码/公式/表格保持格式，不要翻译代码标识符；\n"
                "4) 若原文本身已是目标语言或空内容，则原样返回；\n"
                "请将以下 OCR 文本翻译：\n"
                "{source}"
            ),
        ),
    )

