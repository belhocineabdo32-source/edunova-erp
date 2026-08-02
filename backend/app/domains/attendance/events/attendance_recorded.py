from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AttendanceRecorded(DomainEvent):
    student_id: str
    status: str
    recorded_by: str
    recorded_at: datetime
