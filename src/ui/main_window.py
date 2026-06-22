from typing import Optional
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QStatusBar,
    QMessageBox, QSystemTrayIcon, QMenu, QApplication
)
from PySide6.QtCore import Qt, Slot, QTimer
from PySide6.QtGui import QIcon, QAction, QGuiApplication

from ..config import Config
from ..services import GenerationService, HotkeyService
from ..models import Persona, Scene
from .sidebar_widget import PersonaListWidget
from .scene_bar import SceneBar
from .main_panel import MainPanel
from .persona_dialog import PersonaDialog
from .floating_window import FloatingWindow


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{Config.APP_NAME} v{Config.APP_VERSION}")
        self.resize(Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT)
        self.setMinimumSize(800, 600)

        self._generation_service = GenerationService(self)
        self._hotkey_service = HotkeyService(self)
        self._floating_window: Optional[FloatingWindow] = None
        self._tray_icon: Optional[QSystemTrayIcon] = None

        self._init_ui()
        self._init_tray()
        self._init_hotkey()
        self._connect_signals()
        self._load_style()
        self._check_api_config()

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = PersonaListWidget()
        main_layout.addWidget(self.sidebar)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.scene_bar = SceneBar()
        right_layout.addWidget(self.scene_bar)

        self.main_panel = MainPanel(self._generation_service)
        right_layout.addWidget(self.main_panel, 1)

        main_layout.addLayout(right_layout, 1)

        status_bar = QStatusBar()
        status_bar.setObjectName("statusBar")
        self.setStatusBar(status_bar)
        self._update_status_bar()

    def _init_tray(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray_icon = QSystemTrayIcon(self)
            self._tray_icon.setIcon(self.style().standardIcon(QApplication.Style.SP_ComputerIcon))
            
            tray_menu = QMenu()
            
            show_action = QAction("显示主窗口", self)
            show_action.triggered.connect(self.show_and_activate)
            tray_menu.addAction(show_action)
            
            float_action = QAction("快捷悬浮窗", self)
            float_action.triggered.connect(self.toggle_floating_window)
            tray_menu.addAction(float_action)
            
            tray_menu.addSeparator()
            
            quit_action = QAction("退出", self)
            quit_action.triggered.connect(QApplication.quit)
            tray_menu.addAction(quit_action)
            
            self._tray_icon.setContextMenu(tray_menu)
            self._tray_icon.setToolTip(Config.APP_NAME)
            self._tray_icon.activated.connect(self._on_tray_activated)
            self._tray_icon.show()

    def _init_hotkey(self):
        if self._hotkey_service.is_available():
            self._hotkey_service.hotkey_triggered.connect(self.toggle_floating_window)
            if not self._hotkey_service.start():
                self.statusBar().showMessage("全局快捷键启动失败，可在设置中手动配置", 5000)
            else:
                self.statusBar().showMessage(
                    f"全局快捷键已启动：{self._hotkey_service.get_hotkey()} 呼出悬浮窗",
                    5000
                )

    def _connect_signals(self):
        self.sidebar.persona_selected.connect(self._on_persona_selected)
        self.sidebar.add_persona_clicked.connect(self._on_add_persona)
        self.sidebar.edit_persona_clicked.connect(self._on_edit_persona)
        
        self.scene_bar.scene_selected.connect(self._on_scene_selected)
        
        self.main_panel.generate_clicked.connect(self._on_generate_clicked)
        self.main_panel.cancel_clicked.connect(self._on_cancel_clicked)
        self.main_panel.copy_clicked.connect(lambda: self.statusBar().showMessage("已复制到剪贴板", 2000))

    def _load_style(self):
        style_path = Config.BASE_DIR / "resources" / "styles" / "style.qss"
        if style_path.exists():
            with open(style_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    def _check_api_config(self):
        if not self._generation_service.is_api_configured():
            QMessageBox.warning(
                self,
                "API 配置提示",
                "未检测到有效的 API 密钥。\n\n"
                "请在项目根目录创建 .env 文件，添加：\n"
                "DASHSCOPE_API_KEY=sk-your-key-here\n\n"
                "密钥可从 https://platform.qianwenai.com/home/api-keys 获取。\n"
                "注意：需要使用标准 sk- 开头的密钥，而非 sk-sp- 团队版密钥。"
            )

    def _update_status_bar(self):
        persona = self._generation_service.get_current_persona()
        scene = self._generation_service.get_current_scene()
        
        status_parts = []
        if persona:
            status_parts.append(f"人格：{persona.icon} {persona.name}")
        if scene:
            status_parts.append(f"场景：{scene.icon} {scene.name}")
        
        if status_parts:
            self.statusBar().showMessage("  |  ".join(status_parts))

    @Slot(object)
    def _on_persona_selected(self, persona: Persona):
        self._generation_service.set_persona(persona)
        self._update_status_bar()

    @Slot(object)
    def _on_scene_selected(self, scene: Optional[Scene]):
        self._generation_service.set_scene(scene)
        self._update_status_bar()

    @Slot()
    def _on_add_persona(self):
        dialog = PersonaDialog(parent=self)
        if dialog.exec():
            self.sidebar.refresh()
            self.statusBar().showMessage("人格创建成功", 3000)

    @Slot(object)
    def _on_edit_persona(self, persona: Persona):
        dialog = PersonaDialog(persona, parent=self)
        if dialog.exec():
            self.sidebar.refresh()
            self.statusBar().showMessage("人格已更新", 3000)

    @Slot(str)
    def _on_generate_clicked(self, text: str):
        self._generation_service.generate(text, use_streaming=True)

    @Slot()
    def _on_cancel_clicked(self):
        self._generation_service.cancel()
        self.statusBar().showMessage("已取消生成", 2000)

    @Slot()
    def toggle_floating_window(self):
        if not self._floating_window:
            self._floating_window = FloatingWindow(self._generation_service)
            self._floating_window.show_main_window.connect(self.show_and_activate)
            self._floating_window.generate_clicked.connect(self._on_generate_clicked)
            self._floating_window.cancel_clicked.connect(self._on_cancel_clicked)
        
        if self._floating_window.isVisible():
            self._floating_window.hide()
        else:
            self._floating_window.show()
            self._floating_window.raise_()
            self._floating_window.activateWindow()

    def show_and_activate(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.main_panel.focus_input()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.show_and_activate()

    def closeEvent(self, event):
        if self._tray_icon and self._tray_icon.isVisible():
            event.ignore()
            self.hide()
            self._tray_icon.showMessage(
                Config.APP_NAME,
                "程序已最小化到系统托盘",
                QSystemTrayIcon.Information,
                2000
            )
        else:
            if self._floating_window:
                self._floating_window.close()
            self._hotkey_service.stop()
            event.accept()
