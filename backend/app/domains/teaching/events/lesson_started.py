from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LessonStarted(DomainEvent):
    lesson_id: str
    group_id: str
    lesson_number: int
    teacher_id: str
    started_at: datetime
