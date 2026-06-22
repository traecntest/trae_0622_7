from typing import Optional, List
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QButtonGroup
from PySide6.QtCore import Signal

from ..models import Scene


class SceneBar(QWidget):
    scene_selected = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sceneBar")
        self._scenes: List[Scene] = []
        self._current_scene: Optional[Scene] = None
        self._button_group = QButtonGroup(self)
        self._button_group.setExclusive(True)
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        all_btn = QPushButton("全部场景")
        all_btn.setObjectName("sceneBtn")
        all_btn.setCheckable(True)
        all_btn.setChecked(True)
        all_btn.clicked.connect(lambda *args: self._on_scene_clicked(None))
        self._button_group.addButton(all_btn)
        layout.addWidget(all_btn)

        self._scene_buttons: List[QPushButton] = []
        self.load_scenes()

        layout.addStretch(1)

    def load_scenes(self):
        for btn in self._scene_buttons:
            self.layout().removeWidget(btn)
            btn.deleteLater()
        self._scene_buttons.clear()

        self._scenes = Scene.get_all()

        for scene in self._scenes:
            btn = QPushButton(f"{scene.icon}  {scene.name}")
            btn.setObjectName("sceneBtn")
            btn.setCheckable(True)
            btn.setStyleSheet(f"""
                QPushButton#sceneBtn:checked {{
                    background-color: {scene.color};
                    border-color: {scene.color};
                    color: #ffffff;
                }}
            """)
            btn.clicked.connect(lambda *args, s=scene: self._on_scene_clicked(s))
            self._button_group.addButton(btn)
            self.layout().insertWidget(len(self._scene_buttons) + 1, btn)
            self._scene_buttons.append(btn)

    def _on_scene_clicked(self, scene: Optional[Scene]):
        self._current_scene = scene
        self.scene_selected.emit(scene)

    def get_current_scene(self) -> Optional[Scene]:
        return self._current_scene

    def refresh(self):
        current_id = self._current_scene.id if self._current_scene else None
        self.load_scenes()
        if current_id:
            for i, s in enumerate(self._scenes):
                if s.id == current_id:
                    self._scene_buttons[i].setChecked(True)
                    self._current_scene = s
                    break
