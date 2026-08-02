from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import pytest

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.entities.skill_result import SkillResult
from app.domains.assessment.events.assessment_completed import AssessmentCompleted
from app.domains.assessment.events.assessment_published import AssessmentPublished
from app.domains.assessment.events.assessment_scheduled import AssessmentScheduled
from app.domains.assessment.events.assessment_started import AssessmentStarted
from app.domains.assessment.events.student_failed import StudentFailed
from app.domains.assessment.events.student_passed import StudentPassed
from app.domains.assessment.exceptions import InvalidAssessmentResultError
from app.domains.assessment.exceptions.invalid_assessment_state import (
    InvalidAssessmentStateError,
)
from app.domains.assessment.value_objects.assessment_status import AssessmentStatus
from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail import PassFail
from app.domains.assessment.value_objects.score import Score
from app.domains.assessment.value_objects.skill import Skill


class TestAssessmentStatus:
    def test_scheduled_to_in_progress(self):
        assert AssessmentStatus.can_transition_to("SCHEDULED", "IN_PROGRESS") is True

    def test_in_progress_to_completed(self):
        assert AssessmentStatus.can_transition_to("IN_PROGRESS", "COMPLETED") is True

    def test_in_progress_to_scheduled(self):
        assert AssessmentStatus.can_transition_to("IN_PROGRESS", "SCHEDULED") is True

    def test_completed_to_published(self):
        assert AssessmentStatus.can_transition_to("COMPLETED", "PUBLISHED") is True

    def test_completed_to_in_progress(self):
        assert AssessmentStatus.can_transition_to("COMPLETED", "IN_PROGRESS") is True

    def test_terminal_statuses_have_no_outgoing(self):
        assert AssessmentStatus.can_transition_to("PUBLISHED", "SCHEDULED") is False
        assert AssessmentStatus.can_transition_to("PUBLISHED", "IN_PROGRESS") is False
        assert AssessmentStatus.can_transition_to("PUBLISHED", "COMPLETED") is False

    def test_invalid_transitions(self):
        assert AssessmentStatus.can_transition_to("SCHEDULED", "COMPLETED") is False
        assert AssessmentStatus.can_transition_to("SCHEDULED", "PUBLISHED") is False
        assert AssessmentStatus.can_transition_to("IN_PROGRESS", "PUBLISHED") is False
        assert AssessmentStatus.can_transition_to("COMPLETED", "SCHEDULED") is False

    def test_valid_statuses(self):
        statuses = AssessmentStatus.valid_statuses()
        assert len(statuses) == 4

    def test_terminal_statuses(self):
        terminal = AssessmentStatus.terminal_statuses()
        assert "PUBLISHED" in terminal
        assert "SCHEDULED" not in terminal
        assert "IN_PROGRESS" not in terminal
        assert "COMPLETED" not in terminal


class TestAssessmentType:
    def test_valid_types(self):
        types = AssessmentType.valid_types()
        assert len(types) == 6
        assert "PLACEMENT" in types
        assert "UNIT_TEST" in types
        assert "PROGRESS_TEST" in types
        assert "MID_PROGRAM_REVIEW" in types
        assert "FINAL_ASSESSMENT" in types
        assert "CERTIFICATE_EVALUATION" in types

    def test_is_valid(self):
        assert AssessmentType.is_valid("PLACEMENT") is True
        assert AssessmentType.is_valid("UNIT_TEST") is True
        assert AssessmentType.is_valid("INVALID") is False


class TestGrade:
    def test_valid_grades(self):
        assert Grade.a().value == "A"
        assert Grade.b().value == "B"
        assert Grade.c().value == "C"
        assert Grade.d().value == "D"
        assert Grade.f().value == "F"

    def test_invalid_grade_raises(self):
        with pytest.raises(ValueError):
            Grade(value="X")

    def test_passing_grades(self):
        assert Grade.a().is_passing() is True
        assert Grade.b().is_passing() is True
        assert Grade.c().is_passing() is True
        assert Grade.d().is_passing() is False
        assert Grade.f().is_passing() is False

    def test_grades_are_immutable(self):
        grade = Grade.a()
        with pytest.raises(AttributeError):
            grade.value = "F"  # type: ignore[misc]


class TestPassFail:
    def test_pass_value(self):
        pf = PassFail.pass_()
        assert pf.value == "PASS"
        assert pf.is_pass() is True
        assert pf.is_fail() is False

    def test_fail_value(self):
        pf = PassFail.fail()
        assert pf.value == "FAIL"
        assert pf.is_pass() is False
        assert pf.is_fail() is True

    def test_invalid_raises(self):
        with pytest.raises(ValueError):
            PassFail(value="INVALID")


class TestScore:
    def test_valid_score(self):
        score = Score(value=Decimal("85.50"))
        assert score.value == Decimal("85.50")

    def test_score_zero(self):
        score = Score(value=Decimal("0.00"))
        assert score.value == Decimal("0.00")

    def test_score_hundred(self):
        score = Score(value=Decimal("100.00"))
        assert score.value == Decimal("100.00")

    def test_negative_score_raises(self):
        with pytest.raises(ValueError):
            Score(value=Decimal("-1.00"))

    def test_over_100_raises(self):
        with pytest.raises(ValueError):
            Score(value=Decimal("101.00"))

    def test_score_immutable(self):
        score = Score(value=Decimal("75.00"))
        with pytest.raises(AttributeError):
            score.value = Decimal("80.00")  # type: ignore[misc]


class TestSkill:
    def test_valid_skills(self):
        skills = Skill.valid_skills()
        assert len(skills) == 8
        assert "SPEAKING" in skills
        assert "LISTENING" in skills
        assert "READING" in skills
        assert "WRITING" in skills
        assert "VOCABULARY" in skills
        assert "GRAMMAR" in skills
        assert "PARTICIPATION" in skills
        assert "BEHAVIOR" in skills

    def test_is_valid(self):
        assert Skill.is_valid("SPEAKING") is True
        assert Skill.is_valid("INVALID") is False


class TestAssessmentCreation:
    def test_create_assessment(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="prog-1",
            level_id="lvl-1",
            student_ids=["s1", "s2"],
            group_id="group-1",
            unit_number=5,
        )
        assert assessment.assessment_type == "UNIT_TEST"
        assert assessment.program_id == "prog-1"
        assert assessment.level_id == "lvl-1"
        assert assessment.group_id == "group-1"
        assert assessment.unit_number == 5
        assert assessment.status == AssessmentStatus.SCHEDULED
        assert assessment.version == 1
        assert len(assessment.results) == 2

    def test_create_with_custom_id(self):
        assessment = Assessment.create(
            assessment_type="PLACEMENT",
            program_id="prog-1",
            level_id="lvl-1",
            student_ids=["s1"],
            assessment_id="custom-id",
        )
        assert assessment.id == "custom-id"

    def test_create_emits_scheduled_event(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="prog-1",
            level_id="lvl-1",
            student_ids=["s1", "s2"],
        )
        events = assessment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AssessmentScheduled)
        assert events[0].assessment_id == assessment.id
        assert events[0].assessment_type == "UNIT_TEST"
        assert events[0].program_id == "prog-1"
        assert events[0].level_id == "lvl-1"
        assert events[0].student_ids == ("s1", "s2")

    def test_create_no_students_raises(self):
        with pytest.raises(InvalidAssessmentResultError):
            Assessment.create(
                assessment_type="UNIT_TEST",
                program_id="prog-1",
                level_id="lvl-1",
                student_ids=[],
            )

    def test_create_invalid_type_raises(self):
        with pytest.raises(InvalidAssessmentResultError):
            Assessment.create(
                assessment_type="INVALID",
                program_id="prog-1",
                level_id="lvl-1",
                student_ids=["s1"],
            )

    def test_create_no_program_raises(self):
        with pytest.raises(InvalidAssessmentResultError):
            Assessment.create(
                assessment_type="UNIT_TEST",
                program_id="",
                level_id="lvl-1",
                student_ids=["s1"],
            )

    def test_create_no_level_raises(self):
        with pytest.raises(InvalidAssessmentResultError):
            Assessment.create(
                assessment_type="UNIT_TEST",
                program_id="prog-1",
                level_id="",
                student_ids=["s1"],
            )

    def test_create_sets_student_results(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="prog-1",
            level_id="lvl-1",
            student_ids=["s1", "s2", "s3"],
        )
        student_ids = [r.student_id for r in assessment.results]
        assert sorted(student_ids) == ["s1", "s2", "s3"]
        for r in assessment.results:
            assert isinstance(r.id, UUID)
            assert r.has_score() is False


class TestStart:
    def test_start_transitions_to_in_progress(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assert assessment.status == AssessmentStatus.IN_PROGRESS

    def test_start_emits_event(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        events = assessment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AssessmentStarted)
        assert events[0].started_by == "teacher-1"

    def test_start_increments_version(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assert assessment.version == 2

    def test_cannot_start_from_in_progress(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")

    def test_cannot_start_from_completed(self):
        assessment = self._create_and_complete()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")

    def test_cannot_start_from_published(self):
        assessment = self._create_and_publish()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")

    @staticmethod
    def _create_and_complete() -> Assessment:
        a = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        a.pull_events()
        a.start(started_by="teacher-1")
        a.pull_events()
        a.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        a.complete(completed_by="teacher-1")
        a.pull_events()
        return a

    @staticmethod
    def _create_and_publish() -> Assessment:
        a = TestStart._create_and_complete()
        a.publish(published_by="admin-1")
        a.pull_events()
        return a


class TestRecordResult:
    def test_record_result_sets_score_and_grade(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=Grade.b(),
            recorded_by="teacher-1",
        )
        result = assessment.get_result("s1")
        assert result is not None
        assert result.overall_score == Decimal(85)
        assert result.overall_grade == Grade.b()
        assert result.pass_fail == PassFail.pass_()

    def test_record_result_fail(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(35),
            grade=Grade.f(),
            recorded_by="teacher-1",
        )
        result = assessment.get_result("s1")
        assert result is not None
        assert result.pass_fail == PassFail.fail()

    def test_record_result_with_skills(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(78),
            grade=Grade.c(),
            recorded_by="teacher-1",
            skill_scores=[
                ("SPEAKING", Decimal(80), Grade.b(), None),
                ("LISTENING", Decimal(75), Grade.c(), "needs practice"),
            ],
        )
        result = assessment.get_result("s1")
        assert result is not None
        assert len(result.skill_results) == 2

    def test_record_result_unknown_student_raises(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentResultError):
            assessment.record_result(
                student_id="unknown", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
            )

    def test_record_result_in_published_raises(self):
        assessment = TestStart._create_and_publish()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.record_result(
                student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
            )


class TestComplete:
    def test_complete_transitions_to_completed(self):
        assessment = self._setup_in_progress()
        assessment.complete(completed_by="teacher-1")
        assert assessment.status == AssessmentStatus.COMPLETED

    def test_complete_emits_event(self):
        assessment = self._setup_in_progress()
        assessment.complete(completed_by="teacher-1")
        events = assessment.pull_events()
        assert len(events) == 1
        assert isinstance(events[0], AssessmentCompleted)
        assert events[0].result_count == 1

    def test_complete_increments_version(self):
        assessment = self._setup_in_progress()
        assessment.complete(completed_by="teacher-1")
        assert assessment.version == 3

    def test_cannot_complete_from_scheduled(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.complete(completed_by="teacher-1")

    def test_cannot_complete_without_all_results(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1", "s2"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        with pytest.raises(InvalidAssessmentStateError):
            assessment.complete(completed_by="teacher-1")

    def test_cannot_complete_from_published(self):
        assessment = TestStart._create_and_publish()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.complete(completed_by="teacher-1")

    @staticmethod
    def _setup_in_progress() -> Assessment:
        a = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        a.pull_events()
        a.start(started_by="teacher-1")
        a.pull_events()
        a.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        return a


class TestPublish:
    def test_publish_transitions_to_published(self):
        assessment = self._setup_completed()
        assessment.publish(published_by="admin-1")
        assert assessment.status == AssessmentStatus.PUBLISHED

    def test_publish_emits_events(self):
        assessment = self._setup_completed()
        assessment.publish(published_by="admin-1")
        events = assessment.pull_events()
        assert len(events) == 2
        assert isinstance(events[0], StudentPassed)
        assert isinstance(events[1], AssessmentPublished)

    def test_publish_with_failures(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1", "s2"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        assessment.record_result(
            student_id="s2", score=Decimal(35), grade=Grade.f(), recorded_by="teacher-1"
        )
        assessment.complete(completed_by="teacher-1")
        assessment.pull_events()
        assessment.publish(published_by="admin-1")
        events = assessment.pull_events()
        passed = [e for e in events if isinstance(e, StudentPassed)]
        failed = [e for e in events if isinstance(e, StudentFailed)]
        published = [e for e in events if isinstance(e, AssessmentPublished)]
        assert len(passed) == 1
        assert len(failed) == 1
        assert len(published) == 1
        assert passed[0].student_id == "s1"
        assert failed[0].student_id == "s2"

    def test_publish_increments_version(self):
        assessment = self._setup_completed()
        assessment.publish(published_by="admin-1")
        assert assessment.version == 4

    def test_published_is_terminal(self):
        assessment = self._setup_completed()
        assessment.publish(published_by="admin-1")
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")

    @staticmethod
    def _setup_completed() -> Assessment:
        a = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        a.pull_events()
        a.start(started_by="teacher-1")
        a.pull_events()
        a.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        a.complete(completed_by="teacher-1")
        a.pull_events()
        return a


class TestReschedule:
    def test_reschedule_returns_to_scheduled(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.reschedule()
        assert assessment.status == AssessmentStatus.SCHEDULED

    def test_cannot_reschedule_from_scheduled(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reschedule()

    def test_cannot_reschedule_from_completed(self):
        assessment = TestComplete._setup_in_progress()
        assessment.complete(completed_by="teacher-1")
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reschedule()


class TestReopen:
    def test_reopen_returns_to_in_progress(self):
        assessment = self._setup_completed()
        assessment.reopen(started_by="teacher-1")
        assert assessment.status == AssessmentStatus.IN_PROGRESS

    def test_cannot_reopen_from_scheduled(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reopen(started_by="teacher-1")

    def test_cannot_reopen_from_published(self):
        assessment = TestStart._create_and_publish()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reopen(started_by="teacher-1")

    @staticmethod
    def _setup_completed() -> Assessment:
        a = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        a.pull_events()
        a.start(started_by="teacher-1")
        a.pull_events()
        a.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        a.complete(completed_by="teacher-1")
        a.pull_events()
        return a


class TestNotes:
    def test_add_note(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.add_note(author="teacher-1", content="Students did well", category="general")
        assert len(assessment.notes) == 1
        assert assessment.notes[0].author == "teacher-1"
        assert assessment.notes[0].content == "Students did well"
        assert assessment.notes[0].category == "general"

    def test_add_multiple_notes(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.add_note(author="teacher-1", content="Note 1")
        assessment.add_note(author="admin-1", content="Note 2", category="important")
        assert len(assessment.notes) == 2

    def test_note_has_uuid_id(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.add_note(author="teacher-1", content="Test")
        assert isinstance(assessment.notes[0].id, UUID)


class TestEventCollection:
    def test_pull_events_clears_list(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        events = assessment.pull_events()
        assert len(events) == 1
        assert len(assessment.pull_events()) == 0

    def test_multiple_events_collected(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        events = assessment.pull_events()
        assert len(events) == 1

    def test_events_have_aggregate_id(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        events = assessment.pull_events()
        for event in events:
            assert event.aggregate_id == assessment.id


class TestVersion:
    def test_starts_at_one(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assert assessment.version == 1

    def test_increments_on_each_mutation(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assert assessment.version == 2

    def test_increments_on_full_lifecycle(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        assessment.complete(completed_by="teacher-1")
        assessment.pull_events()
        assessment.publish(published_by="admin-1")
        assert assessment.version == 4


class TestAssessmentResultEntity:
    def test_create_result(self):
        result = AssessmentResult(id=UUID(int=1), student_id="s1")
        assert result.student_id == "s1"
        assert result.has_score() is False

    def test_record_score(self):
        result = AssessmentResult(id=UUID(int=1), student_id="s1")
        result.record_score(
            score=Decimal(85),
            grade=Grade.b(),
            recorded_by="teacher-1",
        )
        assert result.has_score() is True
        assert result.overall_score == Decimal(85)
        assert result.overall_grade == Grade.b()
        assert result.pass_fail == PassFail.pass_()

    def test_record_fail_score(self):
        result = AssessmentResult(id=UUID(int=1), student_id="s1")
        result.record_score(
            score=Decimal(35),
            grade=Grade.f(),
            recorded_by="teacher-1",
        )
        assert result.pass_fail == PassFail.fail()

    def test_add_skill_result(self):
        result = AssessmentResult(id=UUID(int=1), student_id="s1")
        skill = SkillResult(
            id=UUID(int=2),
            skill="SPEAKING",
            score=Decimal(80),
            grade=Grade.b(),
            pass_fail=PassFail.pass_(),
        )
        result.add_skill_result(skill)
        assert len(result.skill_results) == 1

    def test_update_existing_skill_result(self):
        result = AssessmentResult(id=UUID(int=1), student_id="s1")
        skill1 = SkillResult(
            id=UUID(int=2), skill="SPEAKING", score=Decimal(80), grade=Grade.b()
        )
        result.add_skill_result(skill1)
        skill2 = SkillResult(
            id=UUID(int=3), skill="SPEAKING", score=Decimal(90), grade=Grade.a()
        )
        result.add_skill_result(skill2)
        assert len(result.skill_results) == 1
        assert result.skill_results[0].score == Decimal(90)
        assert result.skill_results[0].grade == Grade.a()


class TestSkillResultEntity:
    def test_create_skill_result(self):
        sr = SkillResult(id=UUID(int=1), skill="SPEAKING")
        assert sr.skill == "SPEAKING"
        assert sr.score is None

    def test_record(self):
        sr = SkillResult(id=UUID(int=1), skill="SPEAKING")
        sr.record(score=Decimal(85), grade=Grade.b(), comments="good")
        assert sr.score == Decimal(85)
        assert sr.grade == Grade.b()
        assert sr.pass_fail == PassFail.pass_()
        assert sr.comments == "good"


class TestAssessmentNoteEntity:
    def test_create_note(self):
        note = AssessmentNote(id=UUID(int=1), author="teacher-1", content="Test note")
        assert note.author == "teacher-1"
        assert note.content == "Test note"
        assert note.category is None

    def test_note_with_category(self):
        note = AssessmentNote(
            id=UUID(int=1), author="admin-1", content="Urgent", category="important"
        )
        assert note.category == "important"


class TestHasAllResults:
    def test_all_results_recorded(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1", "s2"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1", score=Decimal(85), grade=Grade.b(), recorded_by="teacher-1"
        )
        assert assessment.has_all_results() is False
        assessment.record_result(
            student_id="s2", score=Decimal(90), grade=Grade.a(), recorded_by="teacher-1"
        )
        assert assessment.has_all_results() is True


class TestInvalidTransitions:
    def test_cannot_start_from_published(self):
        assessment = TestStart._create_and_publish()
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")

    def test_cannot_complete_from_published(self):
        assessment = TestStart._create_and_publish()
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.complete(completed_by="teacher-1")

    def test_cannot_publish_from_scheduled(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.publish(published_by="admin-1")

    def test_cannot_publish_from_in_progress(self):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST", program_id="p1", level_id="l1", student_ids=["s1"]
        )
        assessment.pull_events()
        assessment.start(started_by="teacher-1")
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.publish(published_by="admin-1")

    def test_terminal_rejects_all_operations(self):
        assessment = TestStart._create_and_publish()
        assessment.pull_events()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.start(started_by="teacher-1")
        with pytest.raises(InvalidAssessmentStateError):
            assessment.complete(completed_by="teacher-1")
        with pytest.raises(InvalidAssessmentStateError):
            assessment.publish(published_by="admin-1")
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reschedule()
        with pytest.raises(InvalidAssessmentStateError):
            assessment.reopen(started_by="teacher-1")
