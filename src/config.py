import os
from pathlib import Path
from dotenv import load_dotenv


class Config:
    BASE_DIR = Path(__file__).resolve().parent.parent
    
    APP_NAME = "Persona Mirror"
    APP_VERSION = "1.0.0"
    
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
    QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen3.6-plus")
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    
    DB_PATH = BASE_DIR / "data" / "persona_mirror.db"
    
    HOTKEY = "<ctrl>+<alt>+p"
    
    WINDOW_WIDTH = 1000
    WINDOW_HEIGHT = 700
    FLOATING_WIDTH = 600
    FLOATING_HEIGHT = 400

    @classmethod
    def ensure_data_dir(cls):
        (cls.BASE_DIR / "data").mkdir(exist_ok=True)
        (cls.BASE_DIR / "output").mkdir(exist_ok=True)


load_dotenv(Config.BASE_DIR / ".env")
