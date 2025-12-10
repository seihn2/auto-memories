import sys
import ctypes
import platform

from PySide6.QtWidgets import QApplication

from src.app.config import load_config
from src.app.ui import ControlWindow


def _set_dpi_awareness() -> None:
    """避免高 DPI 下坐标偏移，仅在 Windows 处理，失败则静默。"""
    if platform.system() != "Windows":
        return
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)  # Per-Monitor V2
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> None:
    _set_dpi_awareness()
    app = QApplication(sys.argv)
    config = load_config()
    window = ControlWindow(config)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

