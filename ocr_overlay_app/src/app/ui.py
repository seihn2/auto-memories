import threading
from typing import Optional
from pathlib import Path

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QComboBox,
    QLineEdit,
    QSlider,
    QFormLayout,
)

from .config import AppConfig
from .orchestrator import process_image
from .overlay import ResultOverlay
from .screenshot import SelectionOverlay, capture_region
from .utils import image_to_png_bytes


class _Worker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, image_bytes: bytes, config: AppConfig) -> None:
        super().__init__()
        self.image_bytes = image_bytes
        self.config = config

    def run(self) -> None:
        try:
            result = process_image(self.image_bytes, self.config)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class ControlWindow(QMainWindow):
    """主控小窗：触发截图与结果展示。"""

    hotkey_signal = Signal()

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.setWindowTitle("DeepSeek OCR 辅助")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.result_overlay = ResultOverlay()
        self.selection_overlay = SelectionOverlay(self._on_region_selected)
        self.worker_thread: Optional[threading.Thread] = None
        self.hotkey_listener_thread: Optional[threading.Thread] = None

        self.status_label = QLabel("准备就绪")
        self.capture_btn = QPushButton("选择区域识别")
        self.capture_btn.clicked.connect(self._start_selection)
        self.save_btn = QPushButton("保存配置到 .env")
        self.save_btn.clicked.connect(self._save_env)

        # 语言与 Prompt 配置
        self.ocr_lang_combo = QComboBox()
        self.ocr_lang_combo.addItems(["日语", "中文", "英文", "自动"])
        self.ocr_lang_combo.setCurrentIndex(0)

        self.target_lang_combo = QComboBox()
        self.target_lang_combo.addItems(["中文", "日语", "英文"])
        target_lang = (self.config.target_lang or "中文").lower()
        if target_lang.startswith("ja"):
            self.target_lang_combo.setCurrentIndex(1)
        elif target_lang.startswith("en"):
            self.target_lang_combo.setCurrentIndex(2)
        else:
            self.target_lang_combo.setCurrentIndex(0)

        self.ocr_prompt_edit = QLineEdit(
            self.config.ocr_prompt or "提取图中的{lang}文本。"
        )
        self.translate_prompt_edit = QLineEdit(
            self.config.translate_prompt
            or "你是专业翻译助手。仅返回译文，不要解释或添加前后缀。目标语言：{target}。请翻译以下文本：{source}"
        )

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(20, 100)
        self.opacity_slider.setValue(50)
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)

        # API/模型/端点配置
        self.api_key_edit = QLineEdit(self.config.api_key)
        self.ocr_model_edit = QLineEdit(self.config.ocr_model)
        self.trans_model_edit = QLineEdit(self.config.translate_model)
        self.ocr_ep_edit = QLineEdit(self.config.ocr_endpoint)
        self.trans_ep_edit = QLineEdit(self.config.translate_endpoint)

        button_bar = QHBoxLayout()
        button_bar.addWidget(self.capture_btn)
        button_bar.addWidget(QLabel("OCR语言"))
        button_bar.addWidget(self.ocr_lang_combo)
        button_bar.addWidget(QLabel("翻译目标"))
        button_bar.addWidget(self.target_lang_combo)
        button_bar.addWidget(self.save_btn)

        form = QFormLayout()
        form.addRow("API Key", self.api_key_edit)
        form.addRow("OCR 模型", self.ocr_model_edit)
        form.addRow("翻译模型", self.trans_model_edit)
        form.addRow("OCR Endpoint", self.ocr_ep_edit)
        form.addRow("翻译 Endpoint", self.trans_ep_edit)

        layout = QVBoxLayout()
        layout.addLayout(button_bar)
        layout.addLayout(form)
        layout.addWidget(QLabel("OCR Prompt 模板（可用 {lang} 占位）"))
        layout.addWidget(self.ocr_prompt_edit)
        layout.addWidget(QLabel("翻译 Prompt 模板（可用 {target} {source} 占位）"))
        layout.addWidget(self.translate_prompt_edit)
        layout.addWidget(QLabel("结果浮窗透明度（%）"))
        layout.addWidget(self.opacity_slider)
        layout.addWidget(self.status_label)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        self.setFixedSize(720, 520)

        self._init_hotkey_listener()
        self.hotkey_signal.connect(self._start_selection)

    def _start_selection(self) -> None:
        # 将界面选择同步到配置
        lang = self.ocr_lang_combo.currentText()
        self.config.ocr_prompt = (self.ocr_prompt_edit.text().strip() or self.config.ocr_prompt or "").format(
            lang=lang
        )
        target_text = self.target_lang_combo.currentText()
        # 更新 target_lang
        if target_text.startswith("中"):
            self.config.target_lang = "zh"
        elif target_text.startswith("日"):
            self.config.target_lang = "ja"
        else:
            self.config.target_lang = "en"
        self.config.translate_prompt = (
            self.translate_prompt_edit.text().strip() or self.config.translate_prompt or ""
        )
        self.config.api_key = self.api_key_edit.text().strip()
        self.config.ocr_model = self.ocr_model_edit.text().strip()
        self.config.translate_model = self.trans_model_edit.text().strip()
        self.config.ocr_endpoint = self.ocr_ep_edit.text().strip()
        self.config.translate_endpoint = self.trans_ep_edit.text().strip()

        self.status_label.setText("请拖拽选择区域...")
        self.selection_overlay.start()

    def _on_region_selected(self, rect, dpr: float) -> None:
        self.last_rect = rect
        self.status_label.setText("截图中...")
        img = capture_region(rect, dpr)
        image_bytes = image_to_png_bytes(img)
        self.status_label.setText("调用模型中...")
        self._run_in_thread(image_bytes)

    def _run_in_thread(self, image_bytes: bytes) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            self.status_label.setText("已有任务进行中...")
            return

        worker = _Worker(image_bytes, self.config)

        def task():
            worker.run()

        self.worker_thread = threading.Thread(target=task, daemon=True)
        worker.finished.connect(self._on_done)
        worker.failed.connect(self._on_failed)
        self.worker_thread.start()

    def _on_done(self, result: dict) -> None:
        translated = result.get("translated") or ""
        display = translated
        self.result_overlay.update_text(display, getattr(self, "last_rect", None))
        self.status_label.setText("完成")

    def _on_failed(self, message: str) -> None:
        self.result_overlay.update_text(f"[任务失败] {message}")
        self.status_label.setText("任务失败")

    def _on_opacity_changed(self, value: int) -> None:
        self.result_overlay.set_overlay_opacity(value / 100.0)

    def _init_hotkey_listener(self) -> None:
        if self.hotkey_listener_thread and self.hotkey_listener_thread.is_alive():
            return

        def listen():
            try:
                import keyboard  # type: ignore

                keyboard.add_hotkey("ctrl+alt+shift+s", lambda: self.hotkey_signal.emit(), suppress=False)
                keyboard.wait()
            except Exception:
                pass

        self.hotkey_listener_thread = threading.Thread(target=listen, daemon=True)
        self.hotkey_listener_thread.start()

    def _save_env(self) -> None:
        root = Path(__file__).resolve().parent.parent
        env_path = root / ".env"
        content = [
            f"DEEPSEEK_API_KEY={self.api_key_edit.text().strip()}",
            f"DEEPSEEK_API_BASE=https://api.deepseek.com/v1",
            f"OCR_MODEL={self.ocr_model_edit.text().strip()}",
            f"OCR_ENDPOINT={self.ocr_ep_edit.text().strip()}",
            f"TRANSLATE_MODEL={self.trans_model_edit.text().strip()}",
            f"TRANSLATE_ENDPOINT={self.trans_ep_edit.text().strip()}",
            f"TARGET_LANG={self.config.target_lang}",
            f"REQUEST_TIMEOUT=30",
        ]
        env_path.write_text("\n".join(content) + "\n", encoding="utf-8")
        self.status_label.setText(f"已保存到 {env_path.name}")

