from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.attendance.value_objects.attendance_status import AttendanceStatus


@dataclass(frozen=True)
class LearningSessionDTO:
    id: str
    tenant_id: str
    group_id: str
    starts_at: datetime
    duration_minutes: int
    room: str | None = None
    lesson: str | None = None
    homework: str | None = None
    notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class AttendanceRecordDTO:
    id: str
    tenant_id: str
    enrollment_id: str
    session_id: str
    status: AttendanceStatus
    notes: str | None = None
    recorded_at: datetime | None = None
    version: int = 1
