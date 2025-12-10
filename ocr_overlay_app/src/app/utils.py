from typing import Tuple
from PIL import Image
import io
import base64


def image_to_png_bytes(image: Image.Image) -> bytes:
    """Pillow Image -> PNG bytes，用于 HTTP 上传。"""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def png_bytes_to_data_url(png_bytes: bytes) -> str:
    """PNG bytes -> data URL，适配 /chat/completions 的 image_url 输入。"""
    b64 = base64.b64encode(png_bytes).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def rect_to_bbox(rect) -> Tuple[int, int, int, int]:
    """Qt QRect（全局坐标）-> MSS 需要的 (left, top, width, height)。"""
    return rect.x(), rect.y(), rect.width(), rect.height()

