from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QComboBox, QFrame
)
from PySide6.QtCore import Qt, Signal, Slot, QPoint
from PySide6.QtGui import QGuiApplication, QMouseEvent

from ..services import GenerationService
from ..models import Persona, Scene
from ..config import Config


class FloatingWindow(QWidget):
    generate_clicked = Signal(str)
    cancel_clicked = Signal()
    show_main_window = Signal()

    def __init__(
        self,
        generation_service: GenerationService,
        parent=None
    ):
        super().__init__(parent)
        self.setObjectName("floatingWindow")
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(Config.FLOATING_WIDTH, Config.FLOATING_HEIGHT)
        self._generation_service = generation_service
        self._generated_text = ""
        self._drag_position: Optional[QPoint] = None
        self._init_ui()
        self._connect_signals()
        self._center_on_screen()

    def _init_ui(self):
        container = QFrame(self)
        container.setObjectName("floatingWindow")
        container.setGeometry(0, 0, self.width(), self.height())
        container.setStyleSheet("""
            QFrame#floatingWindow {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
            }
        """)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(10)

        header_layout = QHBoxLayout()
        
        title = QLabel("🎭 Persona Mirror")
        title.setStyleSheet("font-weight: 600; font-size: 14px; color: #1e293b;")
        header_layout.addWidget(title)
        
        header_layout.addStretch(1)

        self.persona_combo = QComboBox()
        self.persona_combo.setStyleSheet("""
            QComboBox {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 6px 10px;
                font-size: 12px;
                min-width: 120px;
            }
        """)
        self.persona_combo.currentIndexChanged.connect(self._on_persona_changed)
        header_layout.addWidget(self.persona_combo)

        expand_btn = QPushButton("⛶")
        expand_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                font-size: 14px;
                padding: 4px 8px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #f1f5f9;
            }
        """)
        expand_btn.clicked.connect(self.show_main_window.emit)
        header_layout.addWidget(expand_btn)

        close_btn = QPushButton("✕")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                font-size: 14px;
                padding: 4px 8px;
                border-radius: 4px;
                color: #64748b;
            }
            QPushButton:hover {
                background-color: #fee2e2;
                color: #dc2626;
            }
        """)
        close_btn.clicked.connect(self.hide)
        header_layout.addWidget(close_btn)

        layout.addLayout(header_layout)

        self.output_text = QTextEdit()
        self.output_text.setPlaceholderText("润色结果...")
        self.output_text.setReadOnly(False)
        self.output_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
                color: #334155;
            }
        """)
        layout.addWidget(self.output_text, 1)

        self.input_text = QTextEdit()
        self.input_text.setPlaceholderText("输入你的想法...")
        self.input_text.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
                color: #334155;
            }
            QTextEdit:focus {
                border-color: #6366f1;
            }
        """)
        self.input_text.setFixedHeight(80)
        layout.addWidget(self.input_text)

        action_layout = QHBoxLayout()
        
        self.generate_btn = QPushButton("🚀 润色")
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #4f46e5;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #4338ca;
            }
            QPushButton:disabled {
                background-color: #a5b4fc;
            }
        """)
        self.generate_btn.clicked.connect(self._on_generate_clicked)
        self.generate_btn.setShortcut("Ctrl+Enter")
        action_layout.addWidget(self.generate_btn)

        self.cancel_btn = QPushButton("⏹️ 取消")
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #b91c1c;
            }
        """)
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        self.cancel_btn.setVisible(False)
        action_layout.addWidget(self.cancel_btn)

        self.copy_btn = QPushButton("📋 复制")
        self.copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #ffffff;
                color: #475569;
                border: 1px solid #e2e8f0;
                border-radius: 6px;
                padding: 8px 14px;
                font-weight: 500;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #f1f5f9;
            }
        """)
        self.copy_btn.clicked.connect(self._on_copy_clicked)
        action_layout.addWidget(self.copy_btn)

        action_layout.addStretch(1)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("font-size: 11px; color: #64748b;")
        action_layout.addWidget(self.status_label)

        layout.addLayout(action_layout)

        self._load_personas()

    def _connect_signals(self):
        self._generation_service.generation_started.connect(self._on_generation_started)
        self._generation_service.generation_progress.connect(self._on_generation_progress)
        self._generation_service.generation_finished.connect(self._on_generation_finished)
        self._generation_service.generation_error.connect(self._on_generation_error)

    def _load_personas(self):
        self.persona_combo.clear()
        personas = Persona.get_all()
        for i, persona in enumerate(personas):
            self.persona_combo.addItem(f"{persona.icon} {persona.name}", persona)
            if persona.is_default:
                self.persona_combo.setCurrentIndex(i)

    def _on_persona_changed(self, index: int):
        persona = self.persona_combo.itemData(index)
        if persona:
            self._generation_service.set_persona(persona)

    def _on_generate_clicked(self):
        text = self.input_text.toPlainText().strip()
        if text:
            self.output_text.clear()
            self._generated_text = ""
            self.generate_clicked.emit(text)

    def _on_cancel_clicked(self):
        self.cancel_clicked.emit()

    def _on_copy_clicked(self):
        text = self.output_text.toPlainText().strip()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.copy_btn.setText("✅ 已复制")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self.copy_btn.setText("📋 复制"))

    @Slot()
    def _on_generation_started(self):
        self.generate_btn.setEnabled(False)
        self.generate_btn.setVisible(False)
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.status_label.setText("正在润色...")

    @Slot(str)
    def _on_generation_progress(self, chunk: str):
        self._generated_text += chunk
        cursor = self.output_text.textCursor()
        cursor.insertText(chunk)
        self.output_text.setTextCursor(cursor)

    @Slot(object)
    def _on_generation_finished(self, result):
        self.cancel_btn.setVisible(False)
        self.generate_btn.setVisible(True)
        self.generate_btn.setEnabled(True)
        self.status_label.setText(f"✓ 完成 | {result.total_tokens} tokens")

    @Slot(str)
    def _on_generation_error(self, error: str):
        self.cancel_btn.setVisible(False)
        self.generate_btn.setVisible(True)
        self.generate_btn.setEnabled(True)
        self.status_label.setText(f"❌ 错误")
        self.output_text.setPlainText(f"错误：{error}")

    def _center_on_screen(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            x = (screen_geometry.width() - self.width()) // 2
            y = (screen_geometry.height() - self.height()) // 3
            self.move(x, y)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton and self._drag_position:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_position = None

    def set_input_text(self, text: str):
        self.input_text.setPlainText(text)

    def showEvent(self, event):
        super().showEvent(event)
        self.input_text.setFocus()
        self._load_personas()
