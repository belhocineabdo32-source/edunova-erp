from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class LessonDTO:
    id: str
    group_id: str
    lesson_number: int
    unit_number: int | None = None
    level_code: str = ""
    program_code: str = ""
    teacher_id: str = ""
    teacher_name: str = ""
    date: datetime | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    topic: str | None = None
    materials_covered: str | None = None
    teacher_notes: str | None = None
    substitute_teacher_id: str | None = None
    substitute_teacher_name: str | None = None
    postponement_reason: str | None = None
    cancellation_reason: str | None = None
    status: str = "SCHEDULED"
    version: int = 1
