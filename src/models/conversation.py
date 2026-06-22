from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

from ..database import DatabaseManager


@dataclass
class Conversation:
    id: Optional[int] = None
    original_text: str = ""
    polished_text: str = ""
    persona_id: Optional[int] = None
    scene_id: Optional[int] = None
    target_audience: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @staticmethod
    def from_dict(data: dict) -> "Conversation":
        return Conversation(
            id=data.get("id"),
            original_text=data.get("original_text", ""),
            polished_text=data.get("polished_text", ""),
            persona_id=data.get("persona_id"),
            scene_id=data.get("scene_id"),
            target_audience=data.get("target_audience", ""),
            created_at=data.get("created_at", datetime.now().isoformat()),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "original_text": self.original_text,
            "polished_text": self.polished_text,
            "persona_id": self.persona_id,
            "scene_id": self.scene_id,
            "target_audience": self.target_audience,
            "created_at": self.created_at,
        }

    @staticmethod
    def get_recent(limit: int = 50) -> List["Conversation"]:
        db = DatabaseManager()
        rows = db.fetch_all(
            "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ?",
            (limit,)
        )
        return [Conversation.from_dict(row) for row in rows]

    @staticmethod
    def get_by_id(conversation_id: int) -> Optional["Conversation"]:
        db = DatabaseManager()
        row = db.fetch_one("SELECT * FROM conversations WHERE id = ?", (conversation_id,))
        return Conversation.from_dict(row) if row else None

    def save(self) -> bool:
        db = DatabaseManager()
        data = self.to_dict()
        del data["id"]
        self.id = db.insert("conversations", data)
        return self.id is not None

    @staticmethod
    def delete_old(days: int = 30) -> int:
        db = DatabaseManager()
        return db.delete(
            "conversations",
            f"created_at < datetime('now', '-{days} days')"
        )
