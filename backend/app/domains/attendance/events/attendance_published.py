from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AttendancePublished(DomainEvent):
    lesson_id: str
    group_id: str
    date: datetime
    published_at: datetime
    published_by: str
