from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LessonConsumed(DomainEvent):
    lesson_id: str
    group_id: str
    student_id: str
    lesson_date: datetime
    consumed_at: datetime
