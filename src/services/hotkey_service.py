import threading
from typing import Optional, Callable
from PySide6.QtCore import QObject, Signal

try:
    from pynput import keyboard
    PYNPUT_AVAILABLE = True
except ImportError:
    PYNPUT_AVAILABLE = False

from ..config import Config


class HotkeyService(QObject):
    hotkey_triggered = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener: Optional[keyboard.GlobalHotKeys] = None
        self._hotkey = Config.HOTKEY
        self._running = False

    def is_available(self) -> bool:
        return PYNPUT_AVAILABLE

    def set_hotkey(self, hotkey: str):
        self._hotkey = hotkey
        if self._running:
            self.stop()
            self.start()

    def get_hotkey(self) -> str:
        return self._hotkey

    def start(self) -> bool:
        if not PYNPUT_AVAILABLE:
            return False
        
        try:
            self._listener = keyboard.GlobalHotKeys({
                self._hotkey: self._on_hotkey,
            })
            self._listener.start()
            self._running = True
            return True
        except Exception as e:
            print(f"Failed to start hotkey listener: {e}")
            return False

    def stop(self):
        if self._listener:
            self._listener.stop()
            self._listener = None
        self._running = False

    def _on_hotkey(self):
        self.hotkey_triggered.emit()

    def __del__(self):
        self.stop()
