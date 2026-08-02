from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class AttendanceEntryDTO:
    id: str
    student_id: str
    status: str = "PRESENT"
    minutes_late: int | None = None
    reason: str | None = None
    recorded_by: str = ""
    recorded_at: datetime | None = None
    lesson_consumption: str | None = None
    make_up_lesson_id: str | None = None
    note: str | None = None


@dataclass(frozen=True)
class AttendanceHistoryDTO:
    status: str
    minutes_late: int | None = None
    reason: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None
    lesson_consumption: str | None = None
    make_up_lesson_id: str | None = None
    note: str | None = None


@dataclass(frozen=True)
class AttendanceDTO:
    id: str
    lesson_id: str
    group_id: str
    date: datetime
    status: str = "RECORDING"
    published_at: datetime | None = None
    corrected_at: datetime | None = None
    correction_reason: str | None = None
    corrected_by: str | None = None
    is_locked: bool = False
    version: int = 1
    entries: tuple[AttendanceEntryDTO, ...] = field(default_factory=tuple)
