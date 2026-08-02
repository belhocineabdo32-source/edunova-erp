from __future__ import annotations

from decimal import Decimal

import pytest

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.value_objects.grade import Grade
from app.domains.shared.exceptions import ConflictError


class TestSqlAlchemyAssessmentRepository:
    def test_add_and_get_by_id(self, repo):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1", "s2"],
        )
        assessment.pull_events()
        repo.add(assessment)

        loaded = repo.get_by_id(assessment.id)
        assert loaded is not None
        assert loaded.assessment_type == "UNIT_TEST"
        assert loaded.program_id == "p1"
        assert loaded.level_id == "l1"
        assert loaded.status == "SCHEDULED"
        assert len(loaded.results) == 2

    def test_get_by_id_returns_none_when_not_found(self, repo):
        loaded = repo.get_by_id("not-found")
        assert loaded is None

    def test_update_scalar_fields(self, repo, session):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        session.flush()

        loaded = repo.get_by_id(assessment.id)
        assert loaded is not None
        loaded.start(started_by="teacher1")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(assessment.id)
        assert reloaded is not None
        assert reloaded.status == "IN_PROGRESS"
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, repo, session):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        session.flush()

        a1 = repo.get_by_id(assessment.id)
        a2 = repo.get_by_id(assessment.id)
        a1.start(started_by="teacher1")
        a1.pull_events()
        repo.update(a1)
        session.flush()

        with pytest.raises(ConflictError):
            a2.start(started_by="teacher2")
            a2.pull_events()
            repo.update(a2)

    def test_persists_results_and_skill_results(self, repo, session):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.start(started_by="teacher1")
        assessment.pull_events()
        assessment.record_result(
            student_id="s1",
            score=Decimal(85),
            grade=Grade(value="B"),
            recorded_by="teacher1",
        )
        repo.add(assessment)
        session.flush()

        loaded = repo.get_by_id(assessment.id)
        assert loaded is not None
        assert len(loaded.results) == 1
        assert loaded.results[0].overall_score == Decimal(85)
        assert loaded.results[0].overall_grade == Grade(value="B")
        assert loaded.results[0].recorded_by == "teacher1"

    def test_persists_notes(self, repo, session):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        assessment.add_note(
            author="teacher1",
            content="Great work",
            category="feedback",
        )
        repo.add(assessment)
        session.flush()

        loaded = repo.get_by_id(assessment.id)
        assert loaded is not None
        assert len(loaded.notes) == 1
        assert loaded.notes[0].author == "teacher1"
        assert loaded.notes[0].content == "Great work"
        assert loaded.notes[0].category == "feedback"

    def test_list_by_status(self, repo):
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        a1.start(started_by="teacher1")
        a1.pull_events()
        repo.add(a1)
        repo.add(a2)

        scheduled = repo.list_by_status("SCHEDULED")
        assert len(scheduled) == 1
        assert scheduled[0].id == a2.id

    def test_list_by_type(self, repo):
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        result = repo.list_by_type("UNIT_TEST")
        assert len(result) == 1
        assert result[0].id == a1.id

    def test_list_by_group(self, repo):
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            group_id="g1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            group_id="g2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        result = repo.list_by_group("g1")
        assert len(result) == 1
        assert result[0].id == a1.id

    def test_list_by_student(self, repo):
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        result = repo.list_by_student("s1")
        assert len(result) == 1
        assert result[0].id == a1.id

    def test_list_all(self, repo):
        a1 = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        a1.pull_events()
        a2 = Assessment.create(
            assessment_type="PROGRESS_TEST",
            program_id="p1",
            level_id="l2",
            student_ids=["s2"],
        )
        a2.pull_events()
        repo.add(a1)
        repo.add(a2)

        all_items = repo.list_all()
        assert len(all_items) == 2

    def test_remove(self, repo):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        assert repo.get_by_id(assessment.id) is not None

        repo.remove(assessment)
        assert repo.get_by_id(assessment.id) is None

    def test_next_id_returns_uuid_string(self, repo):
        next_id = repo.next_id()
        assert isinstance(next_id, str)
        assert len(next_id) == 36

    def test_exists(self, repo):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)

        assert repo.exists(id=assessment.id) is True
        assert repo.exists(id="not-found") is False

    def test_exists_by_id(self, repo):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)

        assert repo.exists_by_id(assessment.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_get(self, repo):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)

        loaded = repo.get(assessment.id)
        assert loaded is not None
        assert loaded.id == assessment.id

    def test_full_lifecycle_persistence(self, repo, session):
        assessment = Assessment.create(
            assessment_type="UNIT_TEST",
            program_id="p1",
            level_id="l1",
            student_ids=["s1"],
        )
        assessment.pull_events()
        repo.add(assessment)
        session.flush()

        loaded = repo.get_by_id(assessment.id)
        assert loaded is not None
        loaded.start(started_by="teacher1")
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        loaded2 = repo.get_by_id(assessment.id)
        assert loaded2 is not None
        loaded2.record_result(
            student_id="s1",
            score=Decimal(90),
            grade=Grade(value="A"),
            recorded_by="teacher1",
        )
        repo.update(loaded2)
        session.flush()

        loaded3 = repo.get_by_id(assessment.id)
        assert loaded3 is not None
        loaded3.complete(completed_by="teacher1")
        loaded3.pull_events()
        repo.update(loaded3)
        session.flush()

        reloaded = repo.get_by_id(assessment.id)
        assert reloaded is not None
        assert reloaded.status == "COMPLETED"
        assert reloaded.version == 3
        assert len(reloaded.results) == 1
        assert reloaded.results[0].overall_grade == Grade(value="A")
