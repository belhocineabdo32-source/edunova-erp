from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class SessionCancelled:
    session_id: UUID
    schedule_id: str
    reason: str
