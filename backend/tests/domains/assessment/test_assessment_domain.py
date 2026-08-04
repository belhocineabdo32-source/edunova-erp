"""BCMP-007 (Assessment BC) — domain tests (ADR-034 §5/§7/§9/§10).

Covers: the ratified lifecycle (SCHEDULED -> IN_PROGRESS -> COMPLETED ->
PUBLISHED terminal | IN_PROGRESS -> SCHEDULED | COMPLETED -> IN_PROGRESS;
terminal rejects transitions), roster invariants (>= 1 student; one
result per (assessment, student); unknown students rejected), the 6
ratified events (payloads carry tenant_id + assessment_id + student_id +
group_id + program_id + level_id; note lifecycle-neutrality), outcome
field shapes (pass_fail PASS|FAIL tokens; overall_grade <= 2 chars),
note bounds (<= 2000), tenant-by-construction, version increments on
transitions (P4), and the ABSENCE of rejected island concepts (no type
dimension, no unit_number, no skill machinery — R-3).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.events import (
    AssessmentCompleted,
    AssessmentPublished,
    AssessmentScheduled,
    AssessmentStarted,
    StudentFailed,
    StudentPassed,
)
from app.domains.assessment.exceptions import (
    InvalidAssessmentConfigurationError,
    InvalidAssessmentResultError,
    InvalidAssessmentStateError,
)
from app.domains.assessment.identifiers import (
    AssessmentId,
    AssessmentResultId,
)
from app.domains.assessment.value_objects import AssessmentStatus

TENANT = "tenant-a"


def _create(**kw) -> Assessment:
    defaults = {
        "tenant_id": TENANT,
        "program_id": "prog-1",
        "level_id": "lvl-1",
        "student_ids": ["stu-1", "stu-2"],
    }
    defaults.update(kw)
    return Assessment.create(**defaults)


def _run_to_published(**kw) -> Assessment:
    a = _create(**kw)
    a.start("u-user")
    a.record_result(
        student_id="stu-1", overall_score=Decimal("85.00"),
        overall_grade="A", pass_fail="PASS",
    )
    a.record_result(
        student_id="stu-2", overall_score=Decimal("40.00"),
        overall_grade="F", pass_fail="FAIL",
    )
    a.complete("u-user")
    a.publish("u-user")
    return a


class TestCreate:
    def test_creates_scheduled_with_roster(self) -> None:
        a = _create(group_id="grp-1", scheduled_date=date(2026, 5, 1))
        assert a.status is AssessmentStatus.SCHEDULED
        assert a.tenant_id == TENANT
        assert a.group_id == "grp-1"
        assert a.scheduled_date == date(2026, 5, 1)
        assert len(a.results) == 2
        assert {r.student_id for r in a.results} == {"stu-1", "stu-2"}
        assert all(r.assessment_id == str(a.id) for r in a.results)

    def test_requires_roster(self) -> None:
        with pytest.raises(InvalidAssessmentResultError):
            _create(student_ids=[])

    def test_duplicate_students_are_rejected(self) -> None:
        with pytest.raises(InvalidAssessmentResultError):
            Assessment.create(
                tenant_id=TENANT, program_id="prog-1", level_id="lvl-1",
                student_ids=["stu-1", "stu-1"],
            )

    def test_emits_assessment_scheduled(self) -> None:
        a = _create()
        events = a.pull_events()
        assert len(events) == 1
        ev = events[0]
        assert isinstance(ev, AssessmentScheduled)
        assert ev.assessment_id == str(a.id)
        assert ev.tenant_id == TENANT
        assert ev.program_id == "prog-1"
        assert ev.level_id == "lvl-1"
        assert ev.student_ids == ("stu-1", "stu-2")
        assert ev.group_id is None

    def test_no_type_dimension(self) -> None:
        # R-3: the aggregate has no assessment_type attribute — the 6
        # island types are rejected.
        a = _create()
        assert not hasattr(a, "assessment_type")
        assert not hasattr(a, "unit_number")
        assert not hasattr(a, "skills")

    def test_assignable_id(self) -> None:
        a = Assessment.create(
            tenant_id=TENANT, program_id="prog-1", level_id="lvl-1",
            student_ids=["stu-1"], assessment_id=AssessmentId("asm-1"),
        )
        assert str(a.id) == "asm-1"


class TestLifecycle:
    def test_happy_path_to_published_terminal(self) -> None:
        a = _create()
        assert a.version == 1
        a.start("u-user")
        assert a.status is AssessmentStatus.IN_PROGRESS
        assert a.version == 2
        a.complete("u-user")
        assert a.status is AssessmentStatus.COMPLETED
        assert a.version == 3
        a.publish("u-user")
        assert a.status is AssessmentStatus.PUBLISHED
        assert a.version == 4

    def test_published_is_terminal(self) -> None:
        a = _run_to_published()
        with pytest.raises(InvalidAssessmentStateError):
            a.reopen("u-user")
        with pytest.raises(InvalidAssessmentStateError):
            a.reschedule(None)
        with pytest.raises(InvalidAssessmentStateError):
            a.start("u-user")

    def test_reschedule_in_progress_to_scheduled(self) -> None:
        a = _create()
        a.pull_events()  # consume the create AssessmentScheduled
        a.start("u-user")
        a.reschedule(date(2026, 6, 1))
        assert a.status is AssessmentStatus.SCHEDULED
        assert a.scheduled_date == date(2026, 6, 1)
        events = a.pull_events()
        scheduled = [e for e in events if isinstance(e, AssessmentScheduled)]
        assert len(scheduled) == 1
        assert scheduled[0].scheduled_date == date(2026, 6, 1)
        assert scheduled[0].student_ids == ("stu-1", "stu-2")

    def test_reopen_completed_to_in_progress(self) -> None:
        a = _create()
        a.start("u-user")
        a.complete("u-user")
        a.reopen("u-user")
        assert a.status is AssessmentStatus.IN_PROGRESS
        events = a.pull_events()
        started = [e for e in events if isinstance(e, AssessmentStarted)]
        # one from the original start, one from the reopen (island
        # behavior — re-emits AssessmentStarted).
        assert len(started) == 2
        assert started[-1].started_by == "u-user"

    def test_illegal_transition_rejected(self) -> None:
        a = _create()
        with pytest.raises(InvalidAssessmentStateError):
            a.complete("u-user")  # SCHEDULED -> COMPLETED is not an edge
        with pytest.raises(InvalidAssessmentStateError):
            a.publish("u-user")  # SCHEDULED -> PUBLISHED is not an edge
        a.start("u-user")
        with pytest.raises(InvalidAssessmentStateError):
            a.start("u-user")  # IN_PROGRESS -> IN_PROGRESS is not an edge

    def test_single_student_group_event_carries_student_id(self) -> None:
        a = Assessment.create(
            tenant_id=TENANT, program_id="prog-1", level_id="lvl-1",
            student_ids=["stu-1"],
        )
        a.start("u-user")
        events = a.pull_events()
        scheduled, started = events[0], events[1]
        assert scheduled.student_ids == ("stu-1",)
        assert started.student_id == "stu-1"
        assert started.group_id is None


class TestResults:
    def test_record_result_fills_outcome(self) -> None:
        a = _create()
        a.start("u-user")
        a.record_result(
            student_id="stu-1", overall_score=Decimal("92.50"),
            overall_grade="A+", pass_fail="PASS",
            teacher_comments="Excellent",
        )
        result = a.results[0]
        assert result.overall_score == Decimal("92.50")
        assert result.overall_grade == "A+"
        assert result.pass_fail == "PASS"
        assert result.teacher_comments == "Excellent"
        assert result.recorded_at is not None

    def test_unknown_student_rejected(self) -> None:
        a = _create()
        with pytest.raises(InvalidAssessmentResultError):
            a.record_result(student_id="ghost", pass_fail="PASS")

    def test_pass_fail_token_validated(self) -> None:
        a = _create()
        with pytest.raises(InvalidAssessmentResultError):
            a.record_result(
                student_id="stu-1", pass_fail="MAYBE",
            )

    def test_grade_length_validated(self) -> None:
        a = _create()
        with pytest.raises(InvalidAssessmentResultError):
            a.record_result(
                student_id="stu-1", overall_grade="AAA",
            )

    def test_terminal_blocks_result_recording(self) -> None:
        a = _run_to_published()
        with pytest.raises(InvalidAssessmentStateError):
            a.record_result(student_id="stu-1", pass_fail="PASS")

    def test_publish_counts_pass_fail(self) -> None:
        a = _run_to_published()
        published = [e for e in a.pull_events() if isinstance(e, AssessmentPublished)]
        assert len(published) == 1
        assert published[0].pass_count == 1
        assert published[0].fail_count == 1
        assert published[0].total_students == 2


class TestEvents:
    def test_started_payload(self) -> None:
        a = _create()
        a.start("u-user")
        started = [e for e in a.pull_events() if isinstance(e, AssessmentStarted)]
        ev = started[0]
        assert ev.assessment_id == str(a.id)
        assert ev.tenant_id == TENANT
        assert ev.program_id == "prog-1"
        assert ev.level_id == "lvl-1"
        assert ev.started_by == "u-user"

    def test_completed_payload(self) -> None:
        a = _create()
        a.start("u-user")
        a.complete("u-user")
        completed = [
            e for e in a.pull_events() if isinstance(e, AssessmentCompleted)
        ]
        assert completed[0].result_count == 2
        assert completed[0].completed_by == "u-user"

    def test_student_passed_and_failed_payloads(self) -> None:
        a = _create()
        a.start("u-user")
        a.record_result(
            student_id="stu-1", overall_score=Decimal("85.00"),
            overall_grade="A", pass_fail="PASS",
        )
        events = a.pull_events()
        assert any(isinstance(e, StudentPassed) for e in events)
        passed = next(e for e in events if isinstance(e, StudentPassed))
        assert passed.student_id == "stu-1"
        assert passed.grade == "A"
        assert passed.score == Decimal("85.00")
        assert passed.assessment_id == str(a.id)
        assert passed.tenant_id == TENANT

        a.record_result(
            student_id="stu-2", overall_score=Decimal("40.00"),
            overall_grade="F", pass_fail="FAIL",
        )
        failed = next(e for e in a.pull_events() if isinstance(e, StudentFailed))
        assert failed.student_id == "stu-2"

    def test_events_carry_tenant_and_identifiers(self) -> None:
        a = _run_to_published()
        for ev in a.pull_events():
            assert ev.tenant_id == TENANT
            assert ev.assessment_id == str(a.id)
            assert ev.program_id == "prog-1"
            assert ev.level_id == "lvl-1"
            # group_id present (empty-safe) on every event (mission
            # mandate).
            assert "group_id" in ev.__dataclass_fields__

    def test_no_event_for_notes(self) -> None:
        a = _create()
        a.pull_events()  # consume the AssessmentScheduled create event
        a.add_note("a note")
        assert a.pull_events() == []  # notes are lifecycle-neutral


class TestNotes:
    def test_add_note_is_lifecycle_neutral(self) -> None:
        a = _create()
        a.add_note("first", created_by="u-user")
        a.add_note("second")
        assert a.status is AssessmentStatus.SCHEDULED
        assert len(a.notes) == 2
        assert a.notes[0].content == "first"
        assert a.notes[0].created_by == "u-user"
        assert a.notes[1].content == "second"

    def test_note_content_bounded(self) -> None:
        a = _create()
        with pytest.raises(InvalidAssessmentConfigurationError):
            a.add_note("")
        with pytest.raises(InvalidAssessmentConfigurationError):
            a.add_note("   ")
        with pytest.raises(InvalidAssessmentConfigurationError):
            a.add_note("x" * 2001)
        a.add_note("x" * 2000)  # boundary is allowed

    def test_note_has_no_category_or_author(self) -> None:
        # R-3: the rejected island note dimensions are absent.
        note = AssessmentNote.create(
            tenant_id=TENANT, assessment_id="asm-1", content="x",
        )
        assert not hasattr(note, "category")
        assert not hasattr(note, "author")


class TestTenant:
    def test_tenant_by_construction(self) -> None:
        a = _create(tenant_id="tenant-b")
        assert a.tenant_id == "tenant-b"
        assert all(r.tenant_id == "tenant-b" for r in a.results)


class TestResultEntity:
    def test_create_roster_row(self) -> None:
        r = AssessmentResult.create(
            tenant_id=TENANT, assessment_id="asm-1", student_id="stu-1",
        )
        assert isinstance(r.id, AssessmentResultId)
        assert r.overall_score is None
        assert r.pass_fail is None

    def test_record_bounds(self) -> None:
        r = AssessmentResult.create(
            tenant_id=TENANT, assessment_id="asm-1", student_id="stu-1",
        )
        with pytest.raises(InvalidAssessmentResultError):
            r.record(pass_fail="NA")
        r.record(overall_score=Decimal("10.00"), pass_fail="FAIL")
        assert r.is_passing is False