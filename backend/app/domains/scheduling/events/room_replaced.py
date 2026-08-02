from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RoomReplaced(DomainEvent):
    session_id: UUID
    schedule_id: str
    previous_room: str
    new_room: str
