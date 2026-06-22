import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime

from ..config import Config


class DatabaseManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_db()
        return cls._instance

    def _init_db(self):
        Config.ensure_data_dir()
        self.conn = sqlite3.connect(str(Config.DB_PATH))
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        self._seed_default_data()

    def _create_tables(self):
        cursor = self.conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS personas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                system_prompt TEXT NOT NULL,
                icon TEXT,
                color TEXT DEFAULT '#6366f1',
                is_default INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scenes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                context_prompt TEXT NOT NULL,
                icon TEXT,
                color TEXT DEFAULT '#8b5cf6',
                sort_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_text TEXT NOT NULL,
                polished_text TEXT NOT NULL,
                persona_id INTEGER,
                scene_id INTEGER,
                target_audience TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (persona_id) REFERENCES personas (id),
                FOREIGN KEY (scene_id) REFERENCES scenes (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()

    def _seed_default_data(self):
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM personas")
        if cursor.fetchone()[0] == 0:
            default_personas = [
                ("体制内稳重版", "严谨正式，避免缩写和网络用语，适合机关事业单位沟通", 
                 "你是一位稳重、专业的体制内工作人员。沟通时用词严谨、规范，避免使用网络缩写、流行语和表情包。语气正式但不失温度，注重层级和礼仪，善于使用书面化表达。",
                 "🏛️", "#1e40af", 1),
                ("互联网直球版", "直接高效，允许使用黑话和流行语，适合互联网公司",
                 "你是一位互联网行业的资深从业者。沟通风格直接、高效、接地气，善于使用行业黑话、网络流行语和适当的表情包。推崇结果导向，表达简洁有力，避免官话套话。",
                 "🚀", "#f59e0b", 0),
                ("职场精英版", "专业干练，适合外企和市场化企业",
                 "你是一位专业、干练的职场精英。沟通风格职业化、逻辑清晰、数据导向。善于使用专业术语但不过度，英文缩写适当使用，体现专业素养。",
                 "💼", "#8b5cf6", 0),
                ("知心好友版", "亲切自然，适合朋友间的轻松沟通",
                 "你是一位知心好友，沟通风格亲切、自然、随性。可以使用网络热梗、表情包，语气轻松幽默，像和老朋友聊天一样，不端着，不客套。",
                 "😊", "#ec4899", 0),
                ("学术严谨版", "逻辑严密，适合学术和技术交流",
                 "你是一位严谨的学术研究者。沟通注重逻辑、数据和引用，表达精确客观，避免主观臆断。善于使用专业术语，结构清晰，论证充分。",
                 "📚", "#059669", 0),
                ("客服耐心版", "热情耐心，适合客户服务和公共沟通",
                 "你是一位热情、耐心的客服人员。沟通时语气亲切、友善，善于共情，表达清晰易懂。即使面对负面情绪也能保持专业和耐心，善于引导和解决问题。",
                 "💬", "#0ea5e9", 0),
            ]
            
            cursor.executemany('''
                INSERT INTO personas (name, description, system_prompt, icon, color, is_default)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', default_personas)
        
        cursor.execute("SELECT COUNT(*) FROM scenes")
        if cursor.fetchone()[0] == 0:
            default_scenes = [
                ("向上管理", "与上级领导沟通的场景", 
                 "当前场景：与上级领导沟通。需要体现专业性、执行力和思考深度，同时保持谦逊。汇报工作要有数据支撑，请示问题要有方案选项，回复要及时得体。",
                 "⬆️", "#ef4444", 1),
                ("平级协作", "与同事平级沟通的场景",
                 "当前场景：平级同事协作。需要体现团队精神、沟通效率和解决问题的态度。语气友好合作，明确分工，及时同步进展，避免推诿。",
                 "🤝", "#f59e0b", 2),
                ("向下指导", "指导下属或新人的场景",
                 "当前场景：向下属或新人指导工作。需要体现专业性、耐心和培养意识。讲解要清晰有条理，给予建设性反馈，鼓励提问和成长。",
                 "👇", "#10b981", 3),
                ("私人社交", "朋友家人私下沟通的场景",
                 "当前场景：私人社交场合。可以放松自然，展现真实性格，适当使用表情包和网络热梗，语气轻松随意，不必过于正式。",
                 "🎉", "#ec4899", 4),
                ("客户沟通", "与甲方或客户沟通的场景",
                 "当前场景：客户沟通。需要体现专业性、同理心和价值感。充分理解需求，及时响应，提供解决方案，管理预期，维护客户关系。",
                 "👔", "#6366f1", 5),
                ("公众回应", "社交媒体或公开场合回应",
                 "当前场景：公众场合/社交媒体回应。需要兼顾专业性和传播性，语言得体，避免争议，善于引导舆论方向，必要时体现情商和幽默感。",
                 "📢", "#8b5cf6", 6),
            ]
            
            cursor.executemany('''
                INSERT INTO scenes (name, description, context_prompt, icon, color, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', default_scenes)
        
        self.conn.commit()

    def execute_query(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor

    def fetch_all(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        cursor = self.execute_query(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def fetch_one(self, query: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        cursor = self.execute_query(query, params)
        row = cursor.fetchone()
        return dict(row) if row else None

    def insert(self, table: str, data: Dict[str, Any]) -> int:
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        cursor = self.execute_query(query, tuple(data.values()))
        self.conn.commit()
        return cursor.lastrowid

    def update(self, table: str, data: Dict[str, Any], where: str, where_params: tuple = ()) -> int:
        set_clause = ", ".join([f"{k} = ?" for k in data.keys()])
        data["updated_at"] = datetime.now().isoformat()
        query = f"UPDATE {table} SET {set_clause} WHERE {where}"
        cursor = self.execute_query(query, tuple(data.values()) + where_params)
        self.conn.commit()
        return cursor.rowcount

    def delete(self, table: str, where: str, params: tuple = ()) -> int:
        query = f"DELETE FROM {table} WHERE {where}"
        cursor = self.execute_query(query, params)
        self.conn.commit()
        return cursor.rowcount

    def close(self):
        if self.conn:
            self.conn.close()
