from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LessonCompleted(DomainEvent):
    lesson_id: str
    group_id: str
    lesson_number: int
    level_code: str
    program_code: str
    unit_number: int | None = None
    teacher_id: str = ""
    topic: str = ""
    materials_covered: str = ""
    completed_at: datetime | None = None
