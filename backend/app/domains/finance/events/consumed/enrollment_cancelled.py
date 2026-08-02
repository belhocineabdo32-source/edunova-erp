from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class EnrollmentCancelled(DomainEvent):
    enrollment_id: str
    student_id: str
    cancelled_at: datetime
    reason: str
