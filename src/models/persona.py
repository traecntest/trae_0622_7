from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime

from ..database import DatabaseManager


@dataclass
class Persona:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    system_prompt: str = ""
    icon: str = "🎭"
    color: str = "#6366f1"
    is_default: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @staticmethod
    def from_dict(data: dict) -> "Persona":
        return Persona(
            id=data.get("id"),
            name=data.get("name", ""),
            description=data.get("description", ""),
            system_prompt=data.get("system_prompt", ""),
            icon=data.get("icon", "🎭"),
            color=data.get("color", "#6366f1"),
            is_default=bool(data.get("is_default", 0)),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "system_prompt": self.system_prompt,
            "icon": self.icon,
            "color": self.color,
            "is_default": 1 if self.is_default else 0,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @staticmethod
    def get_all() -> List["Persona"]:
        db = DatabaseManager()
        rows = db.fetch_all("SELECT * FROM personas ORDER BY is_default DESC, id ASC")
        return [Persona.from_dict(row) for row in rows]

    @staticmethod
    def get_by_id(persona_id: int) -> Optional["Persona"]:
        db = DatabaseManager()
        row = db.fetch_one("SELECT * FROM personas WHERE id = ?", (persona_id,))
        return Persona.from_dict(row) if row else None

    @staticmethod
    def get_default() -> Optional["Persona"]:
        db = DatabaseManager()
        row = db.fetch_one("SELECT * FROM personas WHERE is_default = 1 LIMIT 1")
        return Persona.from_dict(row) if row else None

    def save(self) -> bool:
        db = DatabaseManager()
        data = self.to_dict()
        del data["id"]
        
        if self.id:
            rows_affected = db.update("personas", data, "id = ?", (self.id,))
            return rows_affected > 0
        else:
            self.id = db.insert("personas", data)
            return self.id is not None

    def delete(self) -> bool:
        if not self.id:
            return False
        db = DatabaseManager()
        rows_deleted = db.delete("personas", "id = ?", (self.id,))
        return rows_deleted > 0

    def set_as_default(self) -> bool:
        db = DatabaseManager()
        db.update("personas", {"is_default": 0}, "is_default = 1")
        rows_affected = db.update("personas", {"is_default": 1}, "id = ?", (self.id,))
        self.is_default = True
        return rows_affected > 0
