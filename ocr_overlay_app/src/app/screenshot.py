from typing import Callable, Optional

import mss
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QGuiApplication
from PySide6.QtWidgets import QWidget
from PIL import Image

from .utils import rect_to_bbox


class SelectionOverlay(QWidget):
    """
    全屏半透明选择层，框选后回调矩形区域。
    """

    def __init__(self, on_region_selected: Callable[[QRect, float], None]) -> None:
        super().__init__()
        self.on_region_selected = on_region_selected
        self.start_point: Optional[QPoint] = None
        self.end_point: Optional[QPoint] = None
        self.dpr: float = 1.0
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setWindowFlag(Qt.Tool)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.full_rect = QGuiApplication.primaryScreen().virtualGeometry()
        self.setGeometry(self.full_rect)

    def start(self) -> None:
        self.start_point = None
        self.end_point = None
        self.setGeometry(self.full_rect)
        self.show()
        self.activateWindow()
        self.setFocus()
        self.raise_()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.start_point = event.pos()
            self.end_point = event.pos()
            global_pos = self.mapToGlobal(event.pos())
            screen = QGuiApplication.screenAt(global_pos)
            self.dpr = float(screen.devicePixelRatio()) if screen else 1.0
            self.update()

    def mouseMoveEvent(self, event) -> None:
        if self.start_point:
            self.end_point = event.pos()
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self.start_point and self.end_point:
            rect = QRect(self.start_point, self.end_point).normalized()
            # 将选区转为全局坐标，避免虚拟屏原点偏移
            rect_global = QRect(
                self.mapToGlobal(rect.topLeft()),
                self.mapToGlobal(rect.bottomRight()),
            ).normalized()
            self.hide()
            if rect.width() > 5 and rect.height() > 5:
                self.on_region_selected(rect_global, self.dpr)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.start_point = None
            self.end_point = None
            self.hide()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.full_rect, QColor(0, 0, 0, 80))
        if self.start_point and self.end_point:
            selection_rect = QRect(self.start_point, self.end_point)
            painter.fillRect(selection_rect, QColor(0, 120, 215, 80))
            pen = QPen(QColor(0, 120, 215), 2, Qt.SolidLine)
            painter.setPen(pen)
            painter.drawRect(selection_rect)


def capture_region(rect: QRect, dpr: float = 1.0) -> Image.Image:
    """使用 mss 截图指定矩形区域（全局坐标），返回 Pillow Image。"""
    left, top, width, height = rect_to_bbox(rect)
    scale = dpr or 1.0
    left = int(left * scale)
    top = int(top * scale)
    width = int(width * scale)
    height = int(height * scale)
    with mss.mss() as sct:
        monitor = {"left": left, "top": top, "width": width, "height": height}
        raw = sct.grab(monitor)
        img = Image.frombytes("RGB", raw.size, raw.rgb)
        return img

