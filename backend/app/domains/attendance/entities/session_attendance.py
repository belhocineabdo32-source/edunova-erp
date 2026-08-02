from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.attendance.entities.attendance_entry import AttendanceEntry
from app.domains.attendance.events.attendance_corrected import AttendanceCorrected
from app.domains.attendance.events.attendance_locked import AttendanceLocked
from app.domains.attendance.events.attendance_published import AttendancePublished
from app.domains.attendance.events.attendance_recorded import AttendanceRecorded
from app.domains.attendance.events.attendance_session_opened import (
    AttendanceSessionOpened,
)
from app.domains.attendance.events.lesson_consumed import LessonConsumed
from app.domains.attendance.events.lesson_not_consumed import LessonNotConsumed
from app.domains.attendance.events.student_absent import StudentAbsent
from app.domains.attendance.events.student_excused import StudentExcused
from app.domains.attendance.events.student_late import StudentLate
from app.domains.attendance.events.student_present import StudentPresent
from app.domains.attendance.exceptions import (
    AttendanceValidationError,
    InvalidAttendanceStateError,
)
from app.domains.attendance.value_objects.absence_reason import AbsenceReason
from app.domains.attendance.value_objects.attendance_entry_status import (
    AttendanceEntryStatus,
)
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus
from app.domains.attendance.value_objects.late_minutes import LateMinutes
from app.domains.attendance.value_objects.lesson_consumption_decision import (
    LessonConsumptionDecision,
)
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.concurrency_token import ConcurrencyToken


@dataclass(kw_only=True)
class SessionAttendance(AggregateRoot[str]):
    _concurrency_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    _base_token: ConcurrencyToken = field(
        default_factory=ConcurrencyToken.initial, repr=False,
    )
    lesson_id: str
    group_id: str
    date: datetime
    status: str = AttendanceStatus.RECORDING
    published_at: datetime | None = None
    corrected_at: datetime | None = None
    correction_reason: str | None = None
    corrected_by: str | None = None
    _locked: bool = False
    entries: dict[str, AttendanceEntry] = field(default_factory=dict)

    @property
    def version(self) -> int:
        return self._concurrency_token.version

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    @staticmethod
    def create(
        lesson_id: str,
        group_id: str,
        date: datetime,
        student_ids: list[str],
        session_id: str | None = None,
    ) -> SessionAttendance:
        session = SessionAttendance(
            id=session_id or str(uuid.uuid4()),
            lesson_id=lesson_id,
            group_id=group_id,
            date=date,
        )
        for student_id in student_ids:
            entry = AttendanceEntry.create(student_id=student_id)
            session.entries[student_id] = entry
        session.record_event(
            AttendanceSessionOpened(
                aggregate_id=session.id,
                aggregate_type="SessionAttendance",
                lesson_id=lesson_id,
                group_id=group_id,
                date=date,
                opened_at=datetime.now(timezone.utc),
            )
        )
        return session

    def _get_entry(self, student_id: str) -> AttendanceEntry:
        if student_id not in self.entries:
            raise AttendanceValidationError(
                "student_id",
                f"Student {student_id} not found in session attendance",
            )
        return self.entries[student_id]

    def _assert_can_modify(self) -> None:
        if self.status not in (AttendanceStatus.RECORDING, AttendanceStatus.CORRECTED):
            raise InvalidAttendanceStateError(
                f"Cannot modify entries in status {self.status}. "
                f"Must be RECORDING or CORRECTED."
            )

    def record_present(self, student_id: str, recorded_by: str) -> None:
        self._assert_can_modify()
        entry = self._get_entry(student_id)
        entry.status = AttendanceEntryStatus.PRESENT
        entry.minutes_late = None
        entry.reason = None
        entry.recorded_by = recorded_by
        entry.recorded_at = datetime.now(timezone.utc)
        self._increment_version()
        self.record_event(
            AttendanceRecorded(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                student_id=student_id,
                status=AttendanceEntryStatus.PRESENT,
                recorded_by=recorded_by,
                recorded_at=entry.recorded_at,
            )
        )

    def record_absent(
        self, student_id: str, reason: str | None, recorded_by: str
    ) -> None:
        self._assert_can_modify()
        entry = self._get_entry(student_id)
        entry.status = AttendanceEntryStatus.ABSENT
        entry.reason = AbsenceReason(reason=reason) if reason else None
        entry.minutes_late = None
        entry.recorded_by = recorded_by
        entry.recorded_at = datetime.now(timezone.utc)
        self._increment_version()
        self.record_event(
            AttendanceRecorded(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                student_id=student_id,
                status=AttendanceEntryStatus.ABSENT,
                recorded_by=recorded_by,
                recorded_at=entry.recorded_at,
            )
        )

    def record_excused(self, student_id: str, reason: str, recorded_by: str) -> None:
        self._assert_can_modify()
        if not reason or not reason.strip():
            raise AttendanceValidationError(
                "reason", "Excused absence requires a reason"
            )
        entry = self._get_entry(student_id)
        entry.status = AttendanceEntryStatus.EXCUSED
        entry.reason = AbsenceReason(reason=reason)
        entry.minutes_late = None
        entry.recorded_by = recorded_by
        entry.recorded_at = datetime.now(timezone.utc)
        self._increment_version()
        self.record_event(
            AttendanceRecorded(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                student_id=student_id,
                status=AttendanceEntryStatus.EXCUSED,
                recorded_by=recorded_by,
                recorded_at=entry.recorded_at,
            )
        )

    def record_late(
        self, student_id: str, minutes_late: int, recorded_by: str
    ) -> None:
        self._assert_can_modify()
        if minutes_late < 1:
            raise AttendanceValidationError(
                "minutes_late", "Minutes late must be positive"
            )
        entry = self._get_entry(student_id)
        entry.status = AttendanceEntryStatus.LATE
        entry.minutes_late = LateMinutes(minutes=minutes_late)
        entry.reason = None
        entry.recorded_by = recorded_by
        entry.recorded_at = datetime.now(timezone.utc)
        self._increment_version()
        self.record_event(
            AttendanceRecorded(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                student_id=student_id,
                status=AttendanceEntryStatus.LATE,
                recorded_by=recorded_by,
                recorded_at=entry.recorded_at,
            )
        )

    def publish(self, published_by: str) -> None:
        if self.status != AttendanceStatus.RECORDING:
            raise InvalidAttendanceStateError(
                f"Cannot publish from status {self.status}. Must be RECORDING."
            )
        if not self.entries:
            raise AttendanceValidationError("entries", "No entries to publish")

        self.status = AttendanceStatus.PUBLISHED
        self.published_at = datetime.now(timezone.utc)
        self._increment_version()

        self.record_event(
            AttendancePublished(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                lesson_id=self.lesson_id,
                group_id=self.group_id,
                date=self.date,
                published_at=self.published_at,
                published_by=published_by,
            )
        )

        for entry in self.entries.values():
            self._derive_and_emit(entry)

    def _derive_and_emit(self, entry: AttendanceEntry) -> None:
        decision = self._derive_consumption(entry)
        entry.lesson_consumption = decision

        if entry.status == AttendanceEntryStatus.PRESENT:
            self.record_event(
                StudentPresent(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                )
            )
        elif entry.status == AttendanceEntryStatus.ABSENT:
            self.record_event(
                StudentAbsent(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                    reason=entry.reason.reason if entry.reason else "",
                )
            )
        elif entry.status == AttendanceEntryStatus.EXCUSED:
            self.record_event(
                StudentExcused(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                    reason=entry.reason.reason if entry.reason else "",
                )
            )
        elif entry.status == AttendanceEntryStatus.LATE:
            self.record_event(
                StudentLate(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                    minutes_late=entry.minutes_late.minutes
                    if entry.minutes_late
                    else 0,
                )
            )

        if decision == LessonConsumptionDecision.CONSUMED:
            self.record_event(
                LessonConsumed(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                    consumed_at=datetime.now(timezone.utc),
                )
            )
        else:
            self.record_event(
                LessonNotConsumed(
                    aggregate_id=self.id,
                    aggregate_type="SessionAttendance",
                    lesson_id=self.lesson_id,
                    group_id=self.group_id,
                    student_id=entry.student_id,
                    lesson_date=self.date,
                    reason="excused_no_makeup",
                )
            )

    def _derive_consumption(self, entry: AttendanceEntry) -> str:
        if entry.status in (
            AttendanceEntryStatus.PRESENT,
            AttendanceEntryStatus.LATE,
        ):
            return LessonConsumptionDecision.CONSUMED
        if entry.status == AttendanceEntryStatus.ABSENT:
            return LessonConsumptionDecision.CONSUMED
        if entry.status == AttendanceEntryStatus.EXCUSED:
            if entry.make_up_lesson_id:
                return LessonConsumptionDecision.CONSUMED
            return LessonConsumptionDecision.NOT_CONSUMED
        return LessonConsumptionDecision.NOT_CONSUMED

    def correct(self, correction_reason: str, corrected_by: str) -> None:
        if self.status != AttendanceStatus.PUBLISHED:
            raise InvalidAttendanceStateError(
                f"Cannot correct from status {self.status}. Must be PUBLISHED."
            )
        if self._locked:
            raise InvalidAttendanceStateError(
                "Session is locked. Use unlock() before correcting."
            )

        for entry in self.entries.values():
            entry.snapshot()

        self.status = AttendanceStatus.CORRECTED
        self.corrected_at = datetime.now(timezone.utc)
        self.correction_reason = correction_reason
        self.corrected_by = corrected_by
        self._increment_version()

        self.record_event(
            AttendanceCorrected(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                correction_reason=correction_reason,
                corrected_by=corrected_by,
                corrected_at=self.corrected_at,
            )
        )

    def re_publish(self, published_by: str) -> None:
        if self.status != AttendanceStatus.CORRECTED:
            raise InvalidAttendanceStateError(
                f"Cannot re-publish from status {self.status}. Must be CORRECTED."
            )

        self.status = AttendanceStatus.PUBLISHED
        self.published_at = datetime.now(timezone.utc)
        self._increment_version()

        self.record_event(
            AttendancePublished(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                lesson_id=self.lesson_id,
                group_id=self.group_id,
                date=self.date,
                published_at=self.published_at,
                published_by=published_by,
            )
        )

        for entry in self.entries.values():
            self._derive_and_emit(entry)

    def lock(self) -> None:
        self._locked = True
        self._increment_version()
        self.record_event(
            AttendanceLocked(
                aggregate_id=self.id,
                aggregate_type="SessionAttendance",
                lesson_id=self.lesson_id,
                group_id=self.group_id,
                locked_at=datetime.now(timezone.utc),
            )
        )

    def unlock(self) -> None:
        self._locked = False
        self._increment_version()

    def add_note(self, student_id: str, note: str) -> None:
        if not note or not note.strip():
            raise AttendanceValidationError("note", "Note must be non-empty")
        entry = self._get_entry(student_id)
        entry.note = note.strip()

    def get_entry(self, student_id: str) -> AttendanceEntry | None:
        return self.entries.get(student_id)

    @property
    def is_locked(self) -> bool:
        return self._locked

    @property
    def entry_count(self) -> int:
        return len(self.entries)
