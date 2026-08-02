from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.domains.attendance.value_objects.absence_reason import AbsenceReason
from app.domains.attendance.value_objects.attendance_entry_status import (
    AttendanceEntryStatus,
)
from app.domains.attendance.value_objects.late_minutes import LateMinutes
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AttendanceEntry(Entity[str]):
    student_id: str
    status: str = AttendanceEntryStatus.PRESENT
    minutes_late: LateMinutes | None = None
    reason: AbsenceReason | None = None
    recorded_by: str = ""
    recorded_at: datetime | None = None
    lesson_consumption: str | None = None
    make_up_lesson_id: str | None = None
    note: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    @staticmethod
    def create(
        student_id: str,
        entry_id: str | None = None,
    ) -> AttendanceEntry:
        return AttendanceEntry(
            id=entry_id or str(uuid.uuid4()),
            student_id=student_id,
        )

    def snapshot(self) -> None:
        self.history.append({
            "status": self.status,
            "minutes_late": self.minutes_late,
            "reason": self.reason,
            "recorded_by": self.recorded_by,
            "recorded_at": self.recorded_at,
            "lesson_consumption": self.lesson_consumption,
            "make_up_lesson_id": self.make_up_lesson_id,
            "note": self.note,
        })
