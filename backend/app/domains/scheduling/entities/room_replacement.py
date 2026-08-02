from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class RoomReplacement(Entity[str]):
    session_id: UUID | None = None
    schedule_id: str = ""
    original_room: str = ""
    replacement_room: str = ""
    reason: str = ""
