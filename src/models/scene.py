from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

from ..database import DatabaseManager


@dataclass
class Scene:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    context_prompt: str = ""
    icon: str = "📍"
    color: str = "#8b5cf6"
    sort_order: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @staticmethod
    def from_dict(data: dict) -> "Scene":
        return Scene(
            id=data.get("id"),
            name=data.get("name", ""),
            description=data.get("description", ""),
            context_prompt=data.get("context_prompt", ""),
            icon=data.get("icon", "📍"),
            color=data.get("color", "#8b5cf6"),
            sort_order=data.get("sort_order", 0),
            created_at=data.get("created_at", datetime.now().isoformat()),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "context_prompt": self.context_prompt,
            "icon": self.icon,
            "color": self.color,
            "sort_order": self.sort_order,
            "created_at": self.created_at,
        }

    @staticmethod
    def get_all() -> List["Scene"]:
        db = DatabaseManager()
        rows = db.fetch_all("SELECT * FROM scenes ORDER BY sort_order ASC, id ASC")
        return [Scene.from_dict(row) for row in rows]

    @staticmethod
    def get_by_id(scene_id: int) -> Optional["Scene"]:
        db = DatabaseManager()
        row = db.fetch_one("SELECT * FROM scenes WHERE id = ?", (scene_id,))
        return Scene.from_dict(row) if row else None

    def save(self) -> bool:
        db = DatabaseManager()
        data = self.to_dict()
        del data["id"]
        
        if self.id:
            rows_affected = db.update("scenes", data, "id = ?", (self.id,))
            return rows_affected > 0
        else:
            self.id = db.insert("scenes", data)
            return self.id is not None

    def delete(self) -> bool:
        if not self.id:
            return False
        db = DatabaseManager()
        rows_deleted = db.delete("scenes", "id = ?", (self.id,))
        return rows_deleted > 0
