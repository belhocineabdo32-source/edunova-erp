from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.teaching.entities.lesson import Lesson
from app.domains.teaching.events.lesson_cancelled import LessonCancelled
from app.domains.teaching.events.lesson_completed import LessonCompleted
from app.domains.teaching.events.lesson_postponed import LessonPostponed
from app.domains.teaching.events.lesson_scheduled import LessonScheduled
from app.domains.teaching.events.lesson_started import LessonStarted
from app.domains.teaching.events.level_completed import LevelCompleted
from app.domains.teaching.events.level_midpoint import LevelMidpoint
from app.domains.teaching.events.teacher_replaced import TeacherReplaced
from app.domains.teaching.events.unit_completed import UnitCompleted
from app.domains.teaching.exceptions.invalid_lesson_state import InvalidLessonStateError
from app.domains.teaching.value_objects.lesson_status import LessonStatus


def make_lesson(**kwargs: object) -> Lesson:
    defaults = {
        "group_id": "group-1",
        "lesson_number": 1,
        "level_code": "L1",
        "program_code": "P1",
        "teacher_id": "teacher-1",
        "teacher_name": "John Smith",
    }
    merged = {**defaults, **kwargs}
    return Lesson.create(**merged)


class TestLessonStatus:
    def test_valid_transitions(self):
        assert LessonStatus.can_transition_to("SCHEDULED", "IN_PROGRESS") is True
        assert LessonStatus.can_transition_to("SCHEDULED", "CANCELLED") is True
        assert LessonStatus.can_transition_to("SCHEDULED", "POSTPONED") is True
        assert LessonStatus.can_transition_to("IN_PROGRESS", "COMPLETED") is True
        assert LessonStatus.can_transition_to("IN_PROGRESS", "CANCELLED") is True
        assert LessonStatus.can_transition_to("POSTPONED", "SCHEDULED") is True

    def test_forbidden_transitions(self):
        assert LessonStatus.can_transition_to("SCHEDULED", "COMPLETED") is False
        assert LessonStatus.can_transition_to("IN_PROGRESS", "SCHEDULED") is False
        assert LessonStatus.can_transition_to("IN_PROGRESS", "POSTPONED") is False
        assert LessonStatus.can_transition_to("COMPLETED", "SCHEDULED") is False
        assert LessonStatus.can_transition_to("COMPLETED", "IN_PROGRESS") is False
        assert LessonStatus.can_transition_to("COMPLETED", "CANCELLED") is False
        assert LessonStatus.can_transition_to("COMPLETED", "POSTPONED") is False
        assert LessonStatus.can_transition_to("CANCELLED", "SCHEDULED") is False
        assert LessonStatus.can_transition_to("CANCELLED", "IN_PROGRESS") is False
        assert LessonStatus.can_transition_to("CANCELLED", "COMPLETED") is False
        assert LessonStatus.can_transition_to("POSTPONED", "IN_PROGRESS") is False
        assert LessonStatus.can_transition_to("POSTPONED", "COMPLETED") is False
        assert LessonStatus.can_transition_to("POSTPONED", "CANCELLED") is False

    def test_terminal_statuses(self):
        terminal = LessonStatus.terminal_statuses()
        assert "COMPLETED" in terminal
        assert "CANCELLED" in terminal
        assert "SCHEDULED" not in terminal
        assert "IN_PROGRESS" not in terminal
        assert "POSTPONED" not in terminal

    def test_valid_statuses(self):
        all_statuses = LessonStatus.valid_statuses()
        assert len(all_statuses) == 5

    def test_is_terminal(self):
        assert LessonStatus.is_terminal("COMPLETED") is True
        assert LessonStatus.is_terminal("CANCELLED") is True
        assert LessonStatus.is_terminal("SCHEDULED") is False

    def test_validate_transition_raises(self):
        with pytest.raises(InvalidLessonStateError):
            LessonStatus.validate_transition("SCHEDULED", "COMPLETED")

    def test_validate_transition_ok(self):
        LessonStatus.validate_transition("SCHEDULED", "IN_PROGRESS")


class TestLessonCreate:
    def test_create_scheduled_lesson(self):
        lesson = make_lesson()
        assert lesson.status == "SCHEDULED"
        assert lesson.lesson_number == 1
        assert lesson.group_id == "group-1"
        assert lesson.level_code == "L1"
        assert lesson.program_code == "P1"
        assert lesson.teacher_id == "teacher-1"

    def test_create_raises_on_empty_level_code(self):
        with pytest.raises(ValueError, match="Level code is required"):
            make_lesson(level_code="")

    def test_create_raises_on_empty_program_code(self):
        with pytest.raises(ValueError, match="Program code is required"):
            make_lesson(program_code="")

    def test_create_raises_on_zero_lesson_number(self):
        with pytest.raises(ValueError, match="positive"):
            make_lesson(lesson_number=0)

    def test_create_raises_on_negative_lesson_number(self):
        with pytest.raises(ValueError, match="positive"):
            make_lesson(lesson_number=-1)

    def test_create_emits_lesson_scheduled_event(self):
        lesson = make_lesson()
        events = lesson.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, LessonScheduled)
        assert event.lesson_id == lesson.id
        assert event.group_id == "group-1"
        assert event.lesson_number == 1
        assert event.level_code == "L1"
        assert event.program_code == "P1"

    def test_create_with_unit_number(self):
        lesson = make_lesson(unit_number=3)
        assert lesson.unit_number == 3

    def test_create_with_total_lessons(self):
        lesson = make_lesson(level_last_lesson_number=20, unit_last_lesson_number=5)
        assert lesson.level_last_lesson_number == 20
        assert lesson.unit_last_lesson_number == 5

    def test_create_with_dates(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson(date=now, start_time=now)
        assert lesson.date == now
        assert lesson.start_time == now

    def test_create_increments_version(self):
        lesson = make_lesson()
        assert lesson.version == 1

    def test_create_with_custom_id(self):
        lesson = make_lesson(lesson_id="custom-id")
        assert lesson.id == "custom-id"


class TestLessonBegin:
    def test_begin_transitions_to_in_progress(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        assert lesson.status == "IN_PROGRESS"

    def test_begin_emits_lesson_started(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        events = lesson.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, LessonStarted)
        assert event.lesson_id == lesson.id
        assert event.group_id == lesson.group_id
        assert event.teacher_id == lesson.teacher_id

    def test_begin_from_in_progress_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(InvalidLessonStateError):
            lesson.begin()

    def test_begin_from_completed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.begin()

    def test_begin_from_cancelled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.begin()

    def test_begin_from_postponed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        with pytest.raises(InvalidLessonStateError):
            lesson.begin()

    def test_begin_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        v0 = lesson.version
        lesson.begin()
        assert lesson.version == v0 + 1


class TestLessonComplete:
    def test_complete_transitions_to_completed(self):
        lesson = make_lesson(unit_number=1)
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        assert lesson.status == "COMPLETED"
        assert lesson.topic == "Algebra"
        assert lesson.materials_covered == "Book1"

    def test_complete_emits_lesson_completed(self):
        lesson = make_lesson(unit_number=1)
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        events = lesson.pull_events()
        completed_events = [e for e in events if isinstance(e, LessonCompleted)]
        assert len(completed_events) == 1
        event = completed_events[0]
        assert event.lesson_id == lesson.id
        assert event.topic == "Algebra"
        assert event.materials_covered == "Book1"

    def test_complete_from_scheduled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        with pytest.raises(InvalidLessonStateError):
            lesson.complete(topic="Algebra", materials_covered="Book1")

    def test_complete_from_cancelled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.complete(topic="Algebra", materials_covered="Book1")

    def test_complete_from_postponed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        with pytest.raises(InvalidLessonStateError):
            lesson.complete(topic="Algebra", materials_covered="Book1")

    def test_complete_from_completed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.complete(topic="Geometry", materials_covered="Book2", teacher_id="teacher-1")

    def test_complete_requires_topic(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(ValueError, match="Topic is required"):
            lesson.complete(topic="", materials_covered="Book1", teacher_id="teacher-1")

    def test_complete_requires_materials_covered(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(ValueError, match="Materials covered is required"):
            lesson.complete(topic="Algebra", materials_covered="", teacher_id="teacher-1")

    def test_complete_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        v0 = lesson.version
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        assert lesson.version == v0 + 1

    def test_complete_with_wrong_teacher_raises(self):
        lesson = make_lesson(teacher_id="teacher-1")
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(InvalidLessonStateError):
            lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-2")

    def test_complete_with_substitute(self):
        lesson = make_lesson(teacher_id="teacher-1")
        lesson.pull_events()
        lesson.begin()
        lesson.replace_teacher("teacher-2", "Jane Doe")
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-2")
        assert lesson.status == "COMPLETED"

    def test_is_completed_true(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        assert lesson.is_completed() is True

    def test_is_completed_false(self):
        lesson = make_lesson()
        assert lesson.is_completed() is False


class TestLessonCancel:
    def test_cancel_from_scheduled(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel(reason="No teacher available")
        assert lesson.status == "CANCELLED"
        assert lesson.cancellation_reason == "No teacher available"

    def test_cancel_from_in_progress(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.cancel()
        assert lesson.status == "CANCELLED"

    def test_cancel_from_completed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.cancel()

    def test_cancel_from_cancelled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.cancel()

    def test_cancel_from_postponed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        with pytest.raises(InvalidLessonStateError):
            lesson.cancel()

    def test_cancel_emits_lesson_cancelled(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel(reason="Sick")
        events = lesson.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, LessonCancelled)
        assert event.reason == "Sick"
        assert event.lesson_id == lesson.id

    def test_cancel_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        v0 = lesson.version
        lesson.cancel()
        assert lesson.version == v0 + 1

    def test_is_cancelled(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        assert lesson.is_cancelled() is True


class TestLessonPostpone:
    def test_postpone_from_scheduled(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone(reason="Holiday")
        assert lesson.status == "POSTPONED"
        assert lesson.postponement_reason == "Holiday"

    def test_postpone_from_in_progress_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(InvalidLessonStateError):
            lesson.postpone()

    def test_postpone_from_completed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.postpone()

    def test_postpone_from_cancelled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.postpone()

    def test_postpone_from_postponed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        with pytest.raises(InvalidLessonStateError):
            lesson.postpone()

    def test_postpone_emits_lesson_postponed(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone(reason="Training")
        events = lesson.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, LessonPostponed)
        assert event.reason == "Training"
        assert event.lesson_id == lesson.id

    def test_postpone_preserves_lesson_number(self):
        lesson = make_lesson(lesson_number=5)
        lesson.pull_events()
        lesson.postpone()
        assert lesson.lesson_number == 5

    def test_postpone_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        v0 = lesson.version
        lesson.postpone()
        assert lesson.version == v0 + 1


class TestLessonReschedule:
    def test_reschedule_from_postponed(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        lesson.reschedule(date=now, start_time=now)
        assert lesson.status == "SCHEDULED"
        assert lesson.date == now
        assert lesson.start_time == now

    def test_reschedule_from_scheduled_raises(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        with pytest.raises(InvalidLessonStateError):
            lesson.reschedule(date=now, start_time=now)

    def test_reschedule_from_in_progress_raises(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        with pytest.raises(InvalidLessonStateError):
            lesson.reschedule(date=now, start_time=now)

    def test_reschedule_from_completed_raises(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.reschedule(date=now, start_time=now)

    def test_reschedule_from_cancelled_raises(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.reschedule(date=now, start_time=now)

    def test_reschedule_emits_lesson_scheduled(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        lesson.reschedule(date=now, start_time=now)
        events = lesson.pull_events()
        scheduled_events = [e for e in events if isinstance(e, LessonScheduled)]
        assert len(scheduled_events) == 1
        event = scheduled_events[0]
        assert event.date == now
        assert event.start_time == now

    def test_reschedule_preserves_lesson_number(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson(lesson_number=7)
        lesson.pull_events()
        lesson.postpone()
        lesson.reschedule(date=now, start_time=now)
        assert lesson.lesson_number == 7

    def test_reschedule_increments_version(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        v0 = lesson.version
        lesson.reschedule(date=now, start_time=now)
        assert lesson.version == v0 + 1


class TestTeacherReplacement:
    def test_replace_teacher(self):
        lesson = make_lesson(teacher_id="teacher-1")
        lesson.pull_events()
        lesson.replace_teacher("teacher-2", "Jane Doe")
        assert lesson.substitute_teacher_id == "teacher-2"
        assert lesson.substitute_teacher_name == "Jane Doe"

    def test_replace_teacher_emits_teacher_replaced(self):
        lesson = make_lesson(teacher_id="teacher-1")
        lesson.pull_events()
        lesson.replace_teacher("teacher-2", "Jane Doe")
        events = lesson.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, TeacherReplaced)
        assert event.original_teacher_id == "teacher-1"
        assert event.substitute_teacher_id == "teacher-2"
        assert event.lesson_id == lesson.id

    def test_replace_teacher_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        v0 = lesson.version
        lesson.replace_teacher("teacher-2", "Jane Doe")
        assert lesson.version == v0 + 1

    def test_replace_teacher_from_completed_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        with pytest.raises(InvalidLessonStateError):
            lesson.replace_teacher("teacher-2", "Jane Doe")

    def test_replace_teacher_from_cancelled_raises(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        with pytest.raises(InvalidLessonStateError):
            lesson.replace_teacher("teacher-2", "Jane Doe")

    def test_replace_teacher_preserves_lesson_number(self):
        lesson = make_lesson(lesson_number=3)
        lesson.pull_events()
        lesson.replace_teacher("teacher-2", "Jane Doe")
        assert lesson.lesson_number == 3


class TestMilestoneEvents:
    def test_complete_unit_emits_unit_completed(self):
        lesson = make_lesson(
            lesson_number=10,
            unit_number=2,
            unit_last_lesson_number=10,
            level_last_lesson_number=30,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Final Unit", materials_covered="Book5", teacher_id="teacher-1")
        events = lesson.pull_events()
        unit_events = [e for e in events if isinstance(e, UnitCompleted)]
        assert len(unit_events) == 1
        event = unit_events[0]
        assert event.unit_number == 2
        assert event.program_code == "P1"
        assert event.level_code == "L1"

    def test_complete_midpoint_emits_level_midpoint(self):
        lesson = make_lesson(
            lesson_number=15,
            unit_number=3,
            unit_last_lesson_number=10,
            level_last_lesson_number=30,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Mid", materials_covered="Book3", teacher_id="teacher-1")
        events = lesson.pull_events()
        midpoint_events = [e for e in events if isinstance(e, LevelMidpoint)]
        assert len(midpoint_events) == 1
        event = midpoint_events[0]
        assert event.program_code == "P1"
        assert event.level_code == "L1"

    def test_complete_level_emits_level_completed(self):
        lesson = make_lesson(
            lesson_number=30,
            unit_number=6,
            unit_last_lesson_number=30,
            level_last_lesson_number=30,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Final Lesson", materials_covered="Book6", teacher_id="teacher-1")
        events = lesson.pull_events()
        level_events = [e for e in events if isinstance(e, LevelCompleted)]
        assert len(level_events) == 1
        event = level_events[0]
        assert event.program_code == "P1"
        assert event.level_code == "L1"

    def test_complete_all_milestones_at_last_lesson(self):
        lesson = make_lesson(
            lesson_number=30,
            unit_number=6,
            unit_last_lesson_number=30,
            level_last_lesson_number=30,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.pull_events()
        lesson.complete(topic="Final", materials_covered="Book6", teacher_id="teacher-1")
        events = lesson.pull_events()
        event_types = {type(e) for e in events}
        assert LessonCompleted in event_types
        assert UnitCompleted in event_types
        assert LevelCompleted in event_types
        assert len(events) == 3

    def test_no_milestones_for_first_lesson(self):
        lesson = make_lesson(
            lesson_number=1,
            unit_number=1,
            unit_last_lesson_number=10,
            level_last_lesson_number=30,
        )
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="First", materials_covered="Book1", teacher_id="teacher-1")
        events = lesson.pull_events()
        milestone_types = {UnitCompleted, LevelMidpoint, LevelCompleted}
        milestone_events = [e for e in events if type(e) in milestone_types]
        assert len(milestone_events) == 0

    def test_no_milestones_without_total_info(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="Topic", materials_covered="Book", teacher_id="teacher-1")
        events = lesson.pull_events()
        milestone_types = {UnitCompleted, LevelMidpoint, LevelCompleted}
        milestone_events = [e for e in events if type(e) in milestone_types]
        assert len(milestone_events) == 0


class TestLessonFullLifecycle:
    def test_schedule_then_begin_then_complete(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        assert lesson.status == "IN_PROGRESS"
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        assert lesson.status == "COMPLETED"

    def test_schedule_then_cancel(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.cancel()
        assert lesson.status == "CANCELLED"

    def test_schedule_then_postpone_then_reschedule_then_begin_then_complete(self):
        now = datetime.now(timezone.utc)
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone(reason="Holiday")
        assert lesson.status == "POSTPONED"
        lesson.reschedule(date=now, start_time=now)
        assert lesson.status == "SCHEDULED"
        lesson.begin()
        assert lesson.status == "IN_PROGRESS"
        lesson.complete(topic="Algebra", materials_covered="Book1", teacher_id="teacher-1")
        assert lesson.status == "COMPLETED"

    def test_begin_cancel_is_terminal(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.cancel()
        assert lesson.is_terminal() is True

    def test_terminal_is_false_for_scheduled(self):
        lesson = make_lesson()
        assert lesson.is_terminal() is False

    def test_terminal_is_false_for_in_progress(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        assert lesson.is_terminal() is False

    def test_terminal_is_false_for_postponed(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.postpone()
        assert lesson.is_terminal() is False

    def test_terminal_is_true_for_completed(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="T", materials_covered="M", teacher_id="teacher-1")
        assert lesson.is_terminal() is True


class TestLessonEvents:
    def test_pull_events_clears_events(self):
        lesson = make_lesson()
        events1 = lesson.pull_events()
        assert len(events1) == 1
        events2 = lesson.pull_events()
        assert len(events2) == 0

    def test_multiple_operations_accumulate_events(self):
        lesson = make_lesson()
        lesson.pull_events()
        lesson.begin()
        lesson.complete(topic="T", materials_covered="M", teacher_id="teacher-1")
        events = lesson.pull_events()
        assert len(events) == 2
        assert isinstance(events[0], LessonStarted)
        assert isinstance(events[1], LessonCompleted)

    def test_event_has_aggregate_id(self):
        lesson = make_lesson()
        events = lesson.pull_events()
        assert events[0].aggregate_id == lesson.id

    def test_event_has_aggregate_type(self):
        lesson = make_lesson()
        events = lesson.pull_events()
        assert events[0].aggregate_type == "Lesson"


class TestLessonVersion:
    def test_initial_version_is_1(self):
        lesson = make_lesson()
        assert lesson.version == 1

    def test_each_operation_increments_version(self):
        lesson = make_lesson()
        lesson.pull_events()
        v1 = lesson.version
        lesson.begin()
        assert lesson.version == v1 + 1
        lesson.complete(topic="T", materials_covered="M", teacher_id="teacher-1")
        assert lesson.version == v1 + 2

    def test_pull_events_does_not_affect_version(self):
        lesson = make_lesson()
        v0 = lesson.version
        lesson.pull_events()
        assert lesson.version == v0


class TestLessonFieldAccess:
    def test_teacher_name_stored(self):
        lesson = make_lesson(teacher_name="John Smith")
        assert lesson.teacher_name == "John Smith"

    def test_teacher_notes(self):
        lesson = make_lesson()
        lesson.teacher_notes = "Good progress"
        assert lesson.teacher_notes == "Good progress"

    def test_substitute_fields(self):
        lesson = make_lesson()
        lesson.replace_teacher("sub-1", "Sub Teacher")
        assert lesson.substitute_teacher_id == "sub-1"
        assert lesson.substitute_teacher_name == "Sub Teacher"
