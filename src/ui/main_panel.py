from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QLineEdit, QFrame
)
from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QGuiApplication

from ..services import GenerationService
from ..llm import GenerationResult


class MainPanel(QWidget):
    generate_clicked = Signal(str)
    cancel_clicked = Signal()
    copy_clicked = Signal()
    clear_clicked = Signal()

    def __init__(self, generation_service: GenerationService, parent=None):
        super().__init__(parent)
        self.setObjectName("mainContent")
        self._generation_service = generation_service
        self._generated_text = ""
        self._init_ui()
        self._connect_signals()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        audience_layout = QHBoxLayout()
        audience_layout.setSpacing(8)
        
        audience_label = QLabel("沟通对象：")
        audience_label.setStyleSheet("color: #475569; font-weight: 500;")
        audience_layout.addWidget(audience_label)
        
        self.audience_input = QLineEdit()
        self.audience_input.setObjectName("audienceInput")
        self.audience_input.setPlaceholderText("例如：张总、技术团队、粉丝群...")
        self.audience_input.textChanged.connect(self._on_audience_changed)
        audience_layout.addWidget(self.audience_input, 1)
        
        layout.addLayout(audience_layout)

        output_container = QFrame()
        output_container.setObjectName("outputContainer")
        output_layout = QVBoxLayout(output_container)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(12)

        output_header = QHBoxLayout()
        output_title = QLabel("✨ 润色结果")
        output_title.setObjectName("outputTitle")
        output_header.addWidget(output_title)
        output_header.addStretch(1)
        
        self.loading_label = QLabel("")
        self.loading_label.setObjectName("loadingIndicator")
        output_header.addWidget(self.loading_label)
        
        output_layout.addLayout(output_header)

        self.output_text = QTextEdit()
        self.output_text.setObjectName("outputText")
        self.output_text.setPlaceholderText("生成的回复将显示在这里...")
        self.output_text.setReadOnly(False)
        output_layout.addWidget(self.output_text)

        layout.addWidget(output_container)

        input_container = QFrame()
        input_container.setObjectName("inputContainer")
        input_layout = QVBoxLayout(input_container)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(12)

        input_title = QLabel("💬 原始想法")
        input_title.setObjectName("inputTitle")
        input_layout.addWidget(input_title)

        self.input_text = QTextEdit()
        self.input_text.setObjectName("inputText")
        self.input_text.setPlaceholderText("在这里输入你想说的话，我来帮你润色成合适的风格...")
        input_layout.addWidget(self.input_text)

        action_layout = QHBoxLayout()
        action_layout.setObjectName("actionBar")
        action_layout.setSpacing(12)

        self.generate_btn = QPushButton("🚀 一键润色")
        self.generate_btn.setObjectName("generateBtn")
        self.generate_btn.clicked.connect(self._on_generate_clicked)
        self.generate_btn.setShortcut("Ctrl+Enter")
        action_layout.addWidget(self.generate_btn)

        self.cancel_btn = QPushButton("⏹️ 取消")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.hide()
        action_layout.addWidget(self.cancel_btn)

        self.copy_btn = QPushButton("📋 复制结果")
        self.copy_btn.setObjectName("copyBtn")
        self.copy_btn.clicked.connect(self._on_copy_clicked)
        action_layout.addWidget(self.copy_btn)

        self.clear_btn = QPushButton("🗑️ 清空")
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.clicked.connect(self._on_clear_clicked)
        action_layout.addWidget(self.clear_btn)

        action_layout.addStretch(1)

        input_layout.addLayout(action_layout)
        layout.addWidget(input_container)

    def _connect_signals(self):
        self._generation_service.generation_started.connect(self._on_generation_started)
        self._generation_service.generation_progress.connect(self._on_generation_progress)
        self._generation_service.generation_finished.connect(self._on_generation_finished)
        self._generation_service.generation_error.connect(self._on_generation_error)

    @Slot()
    def _on_generate_clicked(self):
        text = self.input_text.toPlainText().strip()
        if text:
            self.output_text.clear()
            self._generated_text = ""
            self.generate_clicked.emit(text)

    @Slot()
    def _on_cancel_clicked(self):
        self.cancel_clicked.emit()

    @Slot()
    def _on_copy_clicked(self):
        text = self.output_text.toPlainText().strip()
        if text:
            QGuiApplication.clipboard().setText(text)
            self.copy_btn.setText("✅ 已复制！")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self.copy_btn.setText("📋 复制结果"))
        self.copy_clicked.emit()

    @Slot()
    def _on_clear_clicked(self):
        self.input_text.clear()
        self.output_text.clear()
        self._generated_text = ""
        self.clear_clicked.emit()

    @Slot(str)
    def _on_audience_changed(self, text: str):
        self._generation_service.set_target_audience(text.strip())

    @Slot()
    def _on_generation_started(self):
        self.generate_btn.setEnabled(False)
        self.generate_btn.setVisible(False)
        self.cancel_btn.setVisible(True)
        self.cancel_btn.setEnabled(True)
        self.loading_label.setText("正在润色，请稍候...")

    @Slot(str)
    def _on_generation_progress(self, chunk: str):
        self._generated_text += chunk
        cursor = self.output_text.textCursor()
        cursor.insertText(chunk)
        self.output_text.setTextCursor(cursor)

    @Slot(GenerationResult)
    def _on_generation_finished(self, result: GenerationResult):
        self.cancel_btn.setVisible(False)
        self.generate_btn.setVisible(True)
        self.generate_btn.setEnabled(True)
        self.loading_label.setText(f"✓ 生成完成 | {result.total_tokens} tokens")
        
        self._generation_service.save_to_history(
            original_text=self.input_text.toPlainText(),
            polished_text=result.text,
        )

    @Slot(str)
    def _on_generation_error(self, error: str):
        self.cancel_btn.setVisible(False)
        self.generate_btn.setVisible(True)
        self.generate_btn.setEnabled(True)
        self.loading_label.setText(f"❌ {error}")
        self.output_text.setPlainText(f"错误：{error}")

    def get_input_text(self) -> str:
        return self.input_text.toPlainText()

    def set_input_text(self, text: str):
        self.input_text.setPlainText(text)

    def get_output_text(self) -> str:
        return self.output_text.toPlainText()

    def focus_input(self):
        self.input_text.setFocus()
