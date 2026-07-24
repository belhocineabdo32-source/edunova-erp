from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RoomReplaced:
    session_id: UUID
    schedule_id: str
    previous_room: str
    new_room: str
