from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CarryForwardCreated:
    original_session_id: UUID
    carry_forward_session_id: UUID
    schedule_id: str
    reason: str
