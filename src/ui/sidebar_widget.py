from typing import Optional, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QHBoxLayout, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from ..models import Persona


class PersonaListWidget(QWidget):
    persona_selected = Signal(object)
    add_persona_clicked = Signal()
    edit_persona_clicked = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self._personas: List[Persona] = []
        self._current_persona: Optional[Persona] = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        title = QLabel("人格配置中心")
        title.setObjectName("sidebarTitle")
        layout.addWidget(title)

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(12, 8, 12, 8)
        
        add_btn = QPushButton("+ 新建人格")
        add_btn.setObjectName("toolBtn")
        add_btn.clicked.connect(self.add_persona_clicked.emit)
        btn_layout.addWidget(add_btn)
        
        edit_btn = QPushButton("编辑")
        edit_btn.setObjectName("toolBtn")
        edit_btn.clicked.connect(self._on_edit_clicked)
        btn_layout.addWidget(edit_btn)
        
        layout.addLayout(btn_layout)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("personaList")
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        self.list_widget.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.list_widget, 1)

        self.load_personas()

    def load_personas(self):
        self._personas = Persona.get_all()
        self.list_widget.clear()

        for persona in self._personas:
            item = QListWidgetItem(self.list_widget)
            item.setData(Qt.UserRole, persona)
            
            widget = self._create_persona_item_widget(persona)
            widget.adjustSize()
            item.setSizeHint(widget.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, widget)

        if self._personas:
            default_idx = 0
            for i, p in enumerate(self._personas):
                if p.is_default:
                    default_idx = i
                    break
            self.list_widget.setCurrentRow(default_idx)

    def _create_persona_item_widget(self, persona: Persona) -> QWidget:
        widget = QFrame()
        widget.setObjectName("personaItemFrame")
        widget.setMinimumHeight(64)
        widget.setStyleSheet(f"""
            QFrame#personaItemFrame {{
                background-color: transparent;
                border: none;
            }}
        """)
        
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        icon_label = QLabel(persona.icon)
        icon_label.setStyleSheet("font-size: 24px;")
        icon_label.setFixedSize(32, 32)
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        name_label = QLabel(persona.name)
        name_label.setStyleSheet("""
            font-size: 14px;
            font-weight: 600;
            color: #334155;
        """)
        name_label.setMaximumWidth(180)
        if persona.is_default:
            name_label.setText(f"{persona.name}  ⭐")
        
        desc_label = QLabel(persona.description)
        desc_label.setStyleSheet("""
            font-size: 11px;
            color: #94a3b8;
        """)
        desc_label.setMaximumWidth(180)
        desc_label.setWordWrap(False)
        
        font_metrics = desc_label.fontMetrics()
        elided_desc = font_metrics.elidedText(persona.description, Qt.ElideRight, 170)
        desc_label.setText(elided_desc)
        desc_label.setToolTip(persona.description)
        
        info_layout.addWidget(name_label)
        info_layout.addWidget(desc_label)
        layout.addLayout(info_layout, 1)

        color_dot = QLabel()
        color_dot.setFixedSize(12, 12)
        color_dot.setStyleSheet(f"""
            background-color: {persona.color};
            border-radius: 6px;
        """)
        layout.addWidget(color_dot)

        return widget

    def _on_selection_changed(self):
        items = self.list_widget.selectedItems()
        if items:
            persona = items[0].data(Qt.UserRole)
            self._current_persona = persona
            self.persona_selected.emit(persona)

    def _on_item_double_clicked(self, item: QListWidgetItem):
        persona = item.data(Qt.UserRole)
        self.edit_persona_clicked.emit(persona)

    def _on_edit_clicked(self):
        if self._current_persona:
            self.edit_persona_clicked.emit(self._current_persona)

    def get_current_persona(self) -> Optional[Persona]:
        return self._current_persona

    def refresh(self):
        current_id = self._current_persona.id if self._current_persona else None
        self.load_personas()
        if current_id:
            for i, p in enumerate(self._personas):
                if p.id == current_id:
                    self.list_widget.setCurrentRow(i)
                    break
