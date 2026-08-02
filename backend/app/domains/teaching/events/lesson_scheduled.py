from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LessonScheduled(DomainEvent):
    lesson_id: str
    group_id: str
    lesson_number: int
    level_code: str
    program_code: str
    teacher_id: str
    date: datetime | None = None
    start_time: datetime | None = None
