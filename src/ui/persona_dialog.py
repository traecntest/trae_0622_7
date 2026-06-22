from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QMessageBox, QColorDialog
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from ..models import Persona


class PersonaDialog(QDialog):
    def __init__(self, persona: Optional[Persona] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("人格配置" if persona else "新建人格")
        self.setMinimumWidth(500)
        self.setMinimumHeight(500)
        self._persona = persona or Persona()
        self._selected_color = persona.color if persona else "#6366f1"
        self._init_ui()
        self._load_persona_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        name_layout = QHBoxLayout()
        name_label = QLabel("名称：")
        name_label.setFixedWidth(80)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("例如：职场精英版")
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_input, 1)
        layout.addLayout(name_layout)

        icon_layout = QHBoxLayout()
        icon_label = QLabel("图标：")
        icon_label.setFixedWidth(80)
        self.icon_input = QLineEdit()
        self.icon_input.setPlaceholderText("例如：💼")
        self.icon_input.setMaxLength(2)
        icon_layout.addWidget(icon_label)
        icon_layout.addWidget(self.icon_input, 1)
        layout.addLayout(icon_layout)

        desc_layout = QHBoxLayout()
        desc_label = QLabel("描述：")
        desc_label.setFixedWidth(80)
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("简短描述这个人设的特点")
        desc_layout.addWidget(desc_label)
        desc_layout.addWidget(self.desc_input, 1)
        layout.addLayout(desc_layout)

        color_layout = QHBoxLayout()
        color_label = QLabel("主题色：")
        color_label.setFixedWidth(80)
        self.color_btn = QPushButton()
        self.color_btn.setFixedWidth(100)
        self.color_btn.setFixedHeight(36)
        self.color_btn.clicked.connect(self._on_color_clicked)
        self._update_color_button()
        color_layout.addWidget(color_label)
        color_layout.addWidget(self.color_btn)
        color_layout.addStretch(1)
        layout.addLayout(color_layout)

        prompt_label = QLabel("系统提示词（定义人格风格）：")
        prompt_label.setStyleSheet("font-weight: 600; margin-top: 8px;")
        layout.addWidget(prompt_label)

        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText(
            "详细描述这个人设的沟通风格、特点和注意事项。\n\n"
            "例如：你是一位专业、干练的职场精英。沟通风格职业化、逻辑清晰、数据导向。"
            "善于使用专业术语但不过度，英文缩写适当使用，体现专业素养。"
        )
        self.prompt_input.setMinimumHeight(200)
        layout.addWidget(self.prompt_input, 1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("secondaryBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        if self._persona and self._persona.id:
            delete_btn = QPushButton("删除")
            delete_btn.setStyleSheet("""
                QPushButton {
                    background-color: #fee2e2;
                    color: #dc2626;
                    border: 1px solid #fecaca;
                    border-radius: 6px;
                    padding: 8px 20px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background-color: #fecaca;
                }
            """)
            delete_btn.clicked.connect(self._on_delete_clicked)
            btn_layout.addWidget(delete_btn)

        save_btn = QPushButton("保存")
        save_btn.setObjectName("primaryBtn")
        save_btn.clicked.connect(self._on_save_clicked)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    def _load_persona_data(self):
        if self._persona:
            self.name_input.setText(self._persona.name)
            self.icon_input.setText(self._persona.icon)
            self.desc_input.setText(self._persona.description)
            self.prompt_input.setPlainText(self._persona.system_prompt)
            self._selected_color = self._persona.color
            self._update_color_button()

    def _update_color_button(self):
        self.color_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self._selected_color};
                border: none;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                opacity: 0.9;
            }}
        """)

    def _on_color_clicked(self):
        color = QColorDialog.getColor(
            QColor(self._selected_color),
            self,
            "选择主题色"
        )
        if color.isValid():
            self._selected_color = color.name()
            self._update_color_button()

    def _on_save_clicked(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入人格名称")
            return

        prompt = self.prompt_input.toPlainText().strip()
        if not prompt:
            QMessageBox.warning(self, "提示", "请输入系统提示词")
            return

        self._persona.name = name
        self._persona.icon = self.icon_input.text().strip() or "🎭"
        self._persona.description = self.desc_input.text().strip()
        self._persona.system_prompt = prompt
        self._persona.color = self._selected_color

        if self._persona.save():
            self.accept()
        else:
            QMessageBox.critical(self, "错误", "保存失败，请重试")

    def _on_delete_clicked(self):
        if self._persona and self._persona.id:
            reply = QMessageBox.question(
                self,
                "确认删除",
                f"确定要删除「{self._persona.name}」吗？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                if self._persona.delete():
                    self.accept()
                else:
                    QMessageBox.critical(self, "错误", "删除失败，请重试")

    def get_persona(self) -> Persona:
        return self._persona
