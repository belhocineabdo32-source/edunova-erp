from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class MakeupSessionCreated:
    original_session_id: UUID
    makeup_session_id: UUID
    schedule_id: str
    new_date: str
