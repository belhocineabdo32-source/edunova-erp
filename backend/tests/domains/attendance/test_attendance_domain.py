from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.attendance.entities.attendance_entry import AttendanceEntry
from app.domains.attendance.entities.session_attendance import SessionAttendance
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


def make_session(student_ids: list[str] | None = None) -> SessionAttendance:
    if student_ids is None:
        student_ids = ["student-1", "student-2", "student-3"]
    return SessionAttendance.create(
        lesson_id="lesson-1",
        group_id="group-1",
        date=datetime(2026, 7, 28, 10, 0, 0, tzinfo=timezone.utc),
        student_ids=student_ids,
    )


# ---------------------------------------------------------------------------
# Value Object Tests
# ---------------------------------------------------------------------------


class TestAttendanceStatus:
    def test_valid_transition_recording_to_published(self):
        assert AttendanceStatus.can_transition_to("RECORDING", "PUBLISHED") is True

    def test_valid_transition_published_to_corrected(self):
        assert AttendanceStatus.can_transition_to("PUBLISHED", "CORRECTED") is True

    def test_valid_transition_corrected_to_published(self):
        assert AttendanceStatus.can_transition_to("CORRECTED", "PUBLISHED") is True

    def test_invalid_transition_recording_to_corrected(self):
        assert AttendanceStatus.can_transition_to("RECORDING", "CORRECTED") is False

    def test_invalid_transition_published_to_recording(self):
        assert AttendanceStatus.can_transition_to("PUBLISHED", "RECORDING") is False

    def test_invalid_transition_corrected_to_recording(self):
        assert AttendanceStatus.can_transition_to("CORRECTED", "RECORDING") is False

    def test_valid_statuses(self):
        statuses = AttendanceStatus.valid_statuses()
        assert statuses == {"RECORDING", "PUBLISHED", "CORRECTED"}

    def test_nonexistent_status_returns_empty(self):
        assert AttendanceStatus.can_transition_to("INVALID", "PUBLISHED") is False


class TestAttendanceEntryStatus:
    def test_valid_statuses(self):
        statuses = AttendanceEntryStatus.valid_statuses()
        assert statuses == {"PRESENT", "ABSENT", "EXCUSED", "LATE"}


class TestLateMinutes:
    def test_valid_minutes(self):
        lm = LateMinutes(minutes=10)
        assert lm.minutes == 10

    def test_invalid_zero(self):
        with pytest.raises(ValueError, match="positive"):
            LateMinutes(minutes=0)

    def test_invalid_negative(self):
        with pytest.raises(ValueError, match="positive"):
            LateMinutes(minutes=-5)

    def test_equality(self):
        assert LateMinutes(minutes=5) == LateMinutes(minutes=5)
        assert LateMinutes(minutes=5) != LateMinutes(minutes=10)


class TestAbsenceReason:
    def test_valid_reason(self):
        ar = AbsenceReason(reason="Medical appointment")
        assert ar.reason == "Medical appointment"

    def test_invalid_empty(self):
        with pytest.raises(ValueError, match="non-empty"):
            AbsenceReason(reason="")

    def test_invalid_whitespace(self):
        with pytest.raises(ValueError, match="non-empty"):
            AbsenceReason(reason="   ")

    def test_equality(self):
        assert AbsenceReason(reason="medical") == AbsenceReason(reason="medical")
        assert AbsenceReason(reason="medical") != AbsenceReason(reason="family")


class TestLessonConsumptionDecision:
    def test_valid_decisions(self):
        decisions = LessonConsumptionDecision.valid_decisions()
        assert decisions == {"CONSUMED", "NOT_CONSUMED"}


# ---------------------------------------------------------------------------
# Attendance Entry Tests
# ---------------------------------------------------------------------------


class TestAttendanceEntry:
    def test_create_defaults_to_present(self):
        entry = AttendanceEntry.create(student_id="student-1")
        assert entry.student_id == "student-1"
        assert entry.status == AttendanceEntryStatus.PRESENT
        assert entry.id is not None

    def test_create_with_custom_id(self):
        entry = AttendanceEntry.create(student_id="s1", entry_id="custom-id")
        assert entry.id == "custom-id"

    def test_snapshot_preserves_state(self):
        entry = AttendanceEntry.create(student_id="s1")
        entry.status = AttendanceEntryStatus.ABSENT
        entry.recorded_by = "teacher-1"
        entry.snapshot()
        assert len(entry.history) == 1
        assert entry.history[0]["status"] == AttendanceEntryStatus.ABSENT
        assert entry.history[0]["recorded_by"] == "teacher-1"

    def test_snapshot_accumulates(self):
        entry = AttendanceEntry.create(student_id="s1")
        entry.snapshot()
        entry.snapshot()
        assert len(entry.history) == 2

    def test_entity_equality_by_id(self):
        e1 = AttendanceEntry.create(student_id="s1", entry_id="same-id")
        e2 = AttendanceEntry.create(student_id="s2", entry_id="same-id")
        assert e1.id == e2.id
        assert e1.student_id != e2.student_id


# ---------------------------------------------------------------------------
# Session Attendance Creation Tests
# ---------------------------------------------------------------------------


class TestSessionAttendanceCreation:
    def test_create_with_students(self):
        session = make_session()
        assert session.lesson_id == "lesson-1"
        assert session.group_id == "group-1"
        assert session.status == AttendanceStatus.RECORDING
        assert session.entry_count == 3
        assert session.version == 1

    def test_create_all_students_default_present(self):
        session = make_session()
        for entry in session.entries.values():
            assert entry.status == AttendanceEntryStatus.PRESENT

    def test_create_with_custom_id(self):
        session = SessionAttendance.create(
            lesson_id="l1",
            group_id="g1",
            date=datetime(2026, 7, 28, tzinfo=timezone.utc),
            student_ids=["s1"],
            session_id="custom-id",
        )
        assert session.id == "custom-id"

    def test_create_emits_opened_event(self):
        session = make_session()
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceSessionOpened)
        assert events[0].lesson_id == "lesson-1"
        assert events[0].group_id == "group-1"

    def test_create_with_no_students(self):
        session = make_session(student_ids=[])
        assert session.entry_count == 0

    def test_create_with_single_student(self):
        session = make_session(student_ids=["s1"])
        assert session.entry_count == 1
        assert "s1" in session.entries

    def test_get_entry_exists(self):
        session = make_session()
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.student_id == "student-1"

    def test_get_entry_missing(self):
        session = make_session()
        entry = session.get_entry("nonexistent")
        assert entry is None


# ---------------------------------------------------------------------------
# Recording Tests
# ---------------------------------------------------------------------------


class TestRecordPresent:
    def test_record_present_changes_status(self):
        session = make_session()
        session.pull_events()
        session.record_present("student-1", "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.status == AttendanceEntryStatus.PRESENT

    def test_record_present_clears_late_minutes(self):
        session = make_session()
        session.pull_events()
        session.record_late("student-1", 10, "teacher-1")
        session.pull_events()
        session.record_present("student-1", "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.minutes_late is None

    def test_record_present_emits_event(self):
        session = make_session()
        session.pull_events()
        session.record_present("student-1", "teacher-1")
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceRecorded)
        assert events[0].student_id == "student-1"
        assert events[0].status == AttendanceEntryStatus.PRESENT

    def test_record_present_increments_version(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.record_present("student-1", "teacher-1")
        assert session.version == v + 1

    def test_record_present_nonexistent_student(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(AttendanceValidationError):
            session.record_present("nonexistent", "teacher-1")


class TestRecordAbsent:
    def test_record_absent(self):
        session = make_session()
        session.pull_events()
        session.record_absent("student-1", "No reason", "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.status == AttendanceEntryStatus.ABSENT

    def test_record_absent_with_reason(self):
        session = make_session()
        session.pull_events()
        session.record_absent("student-1", "Sick", "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.reason is not None
        assert entry.reason.reason == "Sick"

    def test_record_absent_without_reason(self):
        session = make_session()
        session.pull_events()
        session.record_absent("student-1", None, "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.reason is None

    def test_record_absent_emits_event(self):
        session = make_session()
        session.pull_events()
        session.record_absent("student-1", "Sick", "teacher-1")
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceRecorded)
        assert events[0].status == AttendanceEntryStatus.ABSENT

    def test_record_absent_increments_version(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.record_absent("student-1", "Sick", "teacher-1")
        assert session.version == v + 1


class TestRecordExcused:
    def test_record_excused(self):
        session = make_session()
        session.pull_events()
        session.record_excused("student-1", "Medical", "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.status == AttendanceEntryStatus.EXCUSED
        assert entry.reason is not None

    def test_record_excused_requires_reason(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(AttendanceValidationError, match="reason"):
            session.record_excused("student-1", "", "teacher-1")

    def test_record_excused_emits_event(self):
        session = make_session()
        session.pull_events()
        session.record_excused("student-1", "Medical", "teacher-1")
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceRecorded)
        assert events[0].status == AttendanceEntryStatus.EXCUSED


class TestRecordLate:
    def test_record_late(self):
        session = make_session()
        session.pull_events()
        session.record_late("student-1", 15, "teacher-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.status == AttendanceEntryStatus.LATE
        assert entry.minutes_late is not None
        assert entry.minutes_late.minutes == 15

    def test_record_late_invalid_minutes(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(AttendanceValidationError, match="positive"):
            session.record_late("student-1", 0, "teacher-1")

    def test_record_late_emits_event(self):
        session = make_session()
        session.pull_events()
        session.record_late("student-1", 10, "teacher-1")
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceRecorded)
        assert events[0].status == AttendanceEntryStatus.LATE


# ---------------------------------------------------------------------------
# State Transition Tests
# ---------------------------------------------------------------------------


class TestPublish:
    def test_publish_transitions_to_published(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        assert session.status == AttendanceStatus.PUBLISHED
        assert session.published_at is not None

    def test_publish_emits_published_event(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        published = [e for e in events if isinstance(e, AttendancePublished)]
        assert len(published) == 1
        assert published[0].published_by == "teacher-1"

    def test_publish_emits_student_events(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        student_events = [
            e
            for e in events
            if isinstance(e, (StudentPresent, StudentAbsent, StudentLate, StudentExcused))
        ]
        assert len(student_events) == 3

    def test_publish_emits_consumption_events(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        consumed = [e for e in events if isinstance(e, LessonConsumed)]
        assert len(consumed) == 3

    def test_publish_sets_consumption_on_entries(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        for entry in session.entries.values():
            assert entry.lesson_consumption == LessonConsumptionDecision.CONSUMED

    def test_publish_from_wrong_state(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.publish("teacher-1")

    def test_publish_empty_session(self):
        session = make_session(student_ids=[])
        session.pull_events()
        with pytest.raises(AttendanceValidationError, match="entries"):
            session.publish("teacher-1")

    def test_publish_increments_version(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.publish("teacher-1")
        assert session.version == v + 1


class TestCorrect:
    def test_correct_transitions_to_corrected(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Wrong status", "admin-1")
        assert session.status == AttendanceStatus.CORRECTED
        assert session.correction_reason == "Wrong status"
        assert session.corrected_by == "admin-1"

    def test_correct_preserves_history(self):
        session = make_session()
        session.pull_events()
        session.record_absent("student-1", "Sick", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Incorrect", "admin-1")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert len(entry.history) == 1
        assert entry.history[0]["status"] == AttendanceEntryStatus.ABSENT

    def test_correct_emits_corrected_event(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceCorrected)
        assert events[0].correction_reason == "Fix"

    def test_correct_from_wrong_state(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.correct("Fix", "admin-1")

    def test_correct_from_recording(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.correct("Fix", "admin-1")

    def test_correct_when_locked(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.lock()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError, match="locked"):
            session.correct("Fix", "admin-1")

    def test_correct_increments_version(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        v = session.version
        session.correct("Fix", "admin-1")
        assert session.version == v + 1


class TestRePublish:
    def test_republish_transitions_to_published(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        session.re_publish("admin-1")
        assert session.status == AttendanceStatus.PUBLISHED

    def test_republish_from_wrong_state(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.re_publish("admin-1")

    def test_republish_emits_published_event(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        session.re_publish("admin-1")
        events = session.pull_events()
        published = [e for e in events if isinstance(e, AttendancePublished)]
        assert len(published) == 1

    def test_republish_recalculates_consumption(self):
        session = make_session()
        session.pull_events()
        session.record_excused("student-1", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        assert session.get_entry("student-1").lesson_consumption == LessonConsumptionDecision.NOT_CONSUMED
        session.correct("Had makeup", "admin-1")
        session.pull_events()
        session.get_entry("student-1").make_up_lesson_id = "makeup-1"
        session.re_publish("admin-1")
        session.pull_events()
        assert session.get_entry("student-1").lesson_consumption == LessonConsumptionDecision.CONSUMED


class TestInvalidTransitions:
    def test_cannot_publish_from_corrected(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.publish("teacher-1")

    def test_cannot_correct_from_recording(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.correct("Fix", "admin-1")

    def test_cannot_correct_from_corrected(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.correct("Fix again", "admin-1")

    def test_cannot_republish_from_recording(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.re_publish("admin-1")

    def test_cannot_republish_from_published(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError):
            session.re_publish("admin-1")

    def test_full_lifecycle_valid(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        session.re_publish("admin-1")
        session.pull_events()
        session.correct("Fix 2", "admin-1")
        session.pull_events()
        session.re_publish("admin-1")
        assert session.status == AttendanceStatus.PUBLISHED


# ---------------------------------------------------------------------------
# Consumption Derivation Tests
# ---------------------------------------------------------------------------


class TestConsumptionDerivation:
    def test_present_is_consumed(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        for entry in session.entries.values():
            assert entry.lesson_consumption == LessonConsumptionDecision.CONSUMED

    def test_late_is_consumed(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_late("s1", 10, "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        entry = session.get_entry("s1")
        assert entry is not None
        assert entry.lesson_consumption == LessonConsumptionDecision.CONSUMED

    def test_absent_is_consumed(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_absent("s1", None, "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        entry = session.get_entry("s1")
        assert entry is not None
        assert entry.lesson_consumption == LessonConsumptionDecision.CONSUMED

    def test_excused_without_makeup_is_not_consumed(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_excused("s1", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        entry = session.get_entry("s1")
        assert entry is not None
        assert entry.lesson_consumption == LessonConsumptionDecision.NOT_CONSUMED

    def test_excused_with_makeup_is_consumed(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_excused("s1", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Had makeup", "admin-1")
        session.pull_events()
        session.get_entry("s1").make_up_lesson_id = "makeup-1"
        session.re_publish("admin-1")
        entry = session.get_entry("s1")
        assert entry is not None
        assert entry.lesson_consumption == LessonConsumptionDecision.CONSUMED

    def test_mixed_statuses_produce_correct_decisions(self):
        session = make_session(student_ids=["s1", "s2", "s3"])
        session.pull_events()
        session.record_late("s1", 5, "teacher-1")
        session.record_absent("s2", None, "teacher-1")
        session.record_excused("s3", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        assert session.get_entry("s1").lesson_consumption == LessonConsumptionDecision.CONSUMED
        assert session.get_entry("s2").lesson_consumption == LessonConsumptionDecision.CONSUMED
        assert session.get_entry("s3").lesson_consumption == LessonConsumptionDecision.NOT_CONSUMED

    def test_emits_lesson_consumed_for_present(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        consumed = [e for e in events if isinstance(e, LessonConsumed)]
        assert len(consumed) == 1

    def test_emits_lesson_not_consumed_for_excused(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_excused("s1", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        not_consumed = [e for e in events if isinstance(e, LessonNotConsumed)]
        assert len(not_consumed) == 1


# ---------------------------------------------------------------------------
# Lock / Unlock Tests
# ---------------------------------------------------------------------------


class TestLock:
    def test_lock_sets_locked_flag(self):
        session = make_session()
        session.pull_events()
        assert session.is_locked is False
        session.lock()
        assert session.is_locked is True

    def test_lock_emits_event(self):
        session = make_session()
        session.pull_events()
        session.lock()
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceLocked)

    def test_unlock_clears_locked_flag(self):
        session = make_session()
        session.pull_events()
        session.lock()
        session.pull_events()
        session.unlock()
        assert session.is_locked is False

    def test_lock_increments_version(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.lock()
        assert session.version == v + 1


# ---------------------------------------------------------------------------
# Note Tests
# ---------------------------------------------------------------------------


class TestNote:
    def test_add_note_to_entry(self):
        session = make_session()
        session.pull_events()
        session.add_note("student-1", "Left early")
        entry = session.get_entry("student-1")
        assert entry is not None
        assert entry.note == "Left early"

    def test_add_note_empty_rejected(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(AttendanceValidationError, match="non-empty"):
            session.add_note("student-1", "")

    def test_add_note_nonexistent_student(self):
        session = make_session()
        session.pull_events()
        with pytest.raises(AttendanceValidationError):
            session.add_note("nonexistent", "Note")


# ---------------------------------------------------------------------------
# Version Increment Tests
# ---------------------------------------------------------------------------


class TestVersionIncrements:
    def test_version_starts_at_one(self):
        session = make_session()
        assert session.version == 1

    def test_version_after_multiple_operations(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.record_present("student-1", "teacher-1")
        session.record_late("student-2", 10, "teacher-1")
        session.publish("teacher-1")
        assert session.version == v + 3

    def test_version_after_full_lifecycle(self):
        session = make_session()
        session.pull_events()
        v = session.version
        session.record_absent("student-1", "Sick", "teacher-1")
        session.publish("teacher-1")
        session.correct("Fix", "admin-1")
        session.re_publish("admin-1")
        assert session.version == v + 4


# ---------------------------------------------------------------------------
# Event Emission Tests
# ---------------------------------------------------------------------------


class TestEventEmission:
    def test_create_emits_only_opened(self):
        session = make_session()
        events = session.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AttendanceSessionOpened)

    def test_publish_emits_multiple_event_types(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        event_types = {type(e).__name__ for e in events}
        assert "AttendancePublished" in event_types
        assert "StudentPresent" in event_types
        assert "LessonConsumed" in event_types

    def test_pull_events_clears(self):
        session = make_session()
        assert len(session.pull_events()) == 1
        assert len(session.pull_events()) == 0

    def test_events_have_aggregate_id(self):
        session = make_session()
        events = session.pull_events()
        for event in events:
            assert event.aggregate_id == session.id

    def test_absent_emits_student_absent_event(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_absent("s1", "Sick", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        absent = [e for e in events if isinstance(e, StudentAbsent)]
        assert len(absent) == 1
        assert absent[0].student_id == "s1"

    def test_late_emits_student_late_event(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_late("s1", 15, "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        late = [e for e in events if isinstance(e, StudentLate)]
        assert len(late) == 1
        assert late[0].minutes_late == 15

    def test_excused_emits_student_excused_event(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_excused("s1", "Medical", "teacher-1")
        session.pull_events()
        session.publish("teacher-1")
        events = session.pull_events()
        excused = [e for e in events if isinstance(e, StudentExcused)]
        assert len(excused) == 1
        assert excused[0].reason == "Medical"


# ---------------------------------------------------------------------------
# Permission / Boundary Tests
# ---------------------------------------------------------------------------


class TestPermissionValidation:
    def test_record_requires_recording_or_corrected_state(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        with pytest.raises(InvalidAttendanceStateError, match="modify"):
            session.record_present("student-1", "teacher-1")

    def test_record_allowed_in_corrected_state(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Fix", "admin-1")
        session.pull_events()
        session.record_present("student-1", "admin-1")
        assert session.get_entry("student-1").status == AttendanceEntryStatus.PRESENT


# ---------------------------------------------------------------------------
# Edge Case Tests
# ---------------------------------------------------------------------------


class TestEdgeCases:
    def test_multiple_students_same_entry_not_allowed(self):
        session = make_session(student_ids=["s1"])
        assert session.entry_count == 1

    def test_consecutive_corrections(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        for i in range(3):
            session.correct(f"Fix {i}", "admin-1")
            session.pull_events()
            session.re_publish("admin-1")
            session.pull_events()
        assert session.status == AttendanceStatus.PUBLISHED

    def test_record_all_fields(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.record_late("s1", 20, "teacher-1")
        entry = session.get_entry("s1")
        assert entry is not None
        assert entry.status == AttendanceEntryStatus.LATE
        assert entry.minutes_late.minutes == 20
        assert entry.recorded_by == "teacher-1"
        assert entry.recorded_at is not None

    def test_modify_in_corrected_state_then_republish(self):
        session = make_session(student_ids=["s1"])
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.correct("Wrong status", "admin-1")
        session.pull_events()
        session.record_excused("s1", "Actually excused", "admin-1")
        session.pull_events()
        session.re_publish("admin-1")
        events = session.pull_events()
        excused_events = [e for e in events if isinstance(e, StudentExcused)]
        assert len(excused_events) == 1
        assert session.get_entry("s1").status == AttendanceEntryStatus.EXCUSED

    def test_pull_events_empty_after_clear(self):
        session = make_session()
        session.pull_events()  # clear
        assert len(session.pull_events()) == 0

    def test_can_record_after_unlock(self):
        session = make_session()
        session.pull_events()
        session.publish("teacher-1")
        session.pull_events()
        session.lock()
        session.pull_events()
        session.unlock()
        session.correct("Fix after unlock", "admin-1")
        assert session.status == AttendanceStatus.CORRECTED
