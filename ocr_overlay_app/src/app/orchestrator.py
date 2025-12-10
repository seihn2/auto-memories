from .config import AppConfig
from .ocr_client import run_ocr
from .translate_client import translate_text


def process_image(image_bytes: bytes, config: AppConfig) -> dict:
    """串联 OCR -> 翻译，返回结果字典。"""
    ocr_text = run_ocr(image_bytes, config)
    translated = translate_text(ocr_text, config)
    return {"ocr_text": ocr_text, "translated": translated}

