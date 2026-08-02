from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CarryForwardCreated(DomainEvent):
    original_session_id: UUID
    carry_forward_session_id: UUID
    schedule_id: str
    reason: str
