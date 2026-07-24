from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class RoomReplacement:
    id: UUID = field(default_factory=uuid4)
    session_id: UUID | None = None
    schedule_id: str = ""
    original_room: str = ""
    replacement_room: str = ""
    reason: str = ""
