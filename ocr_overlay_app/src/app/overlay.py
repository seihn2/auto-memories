from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import QLabel, QWidget, QPushButton
from PySide6.QtGui import QGuiApplication


class ResultOverlay(QWidget):
    """置顶浮窗展示 OCR/翻译结果，可拖动。"""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("DeepSeek OCR Overlay")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setWindowFlag(Qt.Tool)
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setMinimumSize(420, 260)
        self.setWindowOpacity(0.5)
        self.label = QLabel("", self)
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.label.setMargin(0)
        self.label.setFont(QFont("Segoe UI", 11))

        self.close_btn = QPushButton("✕", self)
        self.close_btn.setFixedSize(22, 22)
        self.close_btn.clicked.connect(self.hide)
        self.close_btn.setStyleSheet("QPushButton { border: none; font-size: 13px; background: rgba(0,0,0,0.1);} QPushButton:hover { background: rgba(0,0,0,0.2);} ")
        self._drag_pos = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None

    def _auto_font_size_to_rect(self, text: str, rect: QRect) -> None:
        """按目标矩形内尺寸动态调整字号。"""
        pad = 16
        avail_w = max(80, rect.width() - pad * 2)
        avail_h = max(60, rect.height() - pad * 2)
        base_font = self.label.font()
        for size in range(18, 8, -1):
            font = QFont(base_font)
            font.setPointSize(size)
            fm = QFontMetrics(font)
            br = fm.boundingRect(0, 0, avail_w, 10_000, Qt.TextWordWrap, text)
            if br.height() <= avail_h:
                self.label.setFont(font)
                return
        # 最小字号兜底
        font = QFont(base_font)
        font.setPointSize(9)
        self.label.setFont(font)

    def update_text(self, text: str, target_rect: QRect | None = None) -> None:
        if target_rect:
            # 1:1 复刻用户选区大小和位置
            min_w, min_h = 200, 120
            w = max(min_w, target_rect.width())
            h = max(min_h, target_rect.height())
            self.setGeometry(target_rect.left(), target_rect.top(), w, h)
            self._auto_font_size_to_rect(text, QRect(0, 0, w, h))
        else:
            self._auto_font_size_to_rect(text, QRect(0, 0, self.width(), self.height()))
        self.label.setText(text)
        self.show()
        self.raise_()

    def resizeEvent(self, event) -> None:
        # label 填满，无额外留白；关闭按钮悬浮在右上角
        self.label.setGeometry(0, 0, self.width(), self.height())
        self.close_btn.move(self.width() - self.close_btn.width() - 4, 4)
        super().resizeEvent(event)

    def set_overlay_opacity(self, value: float) -> None:
        """0.0-1.0"""
        self.setWindowOpacity(max(0.1, min(1.0, value)))

