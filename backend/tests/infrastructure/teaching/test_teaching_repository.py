from datetime import datetime, timezone

import pytest

from app.domains.shared.exceptions import ConflictError
from app.domains.teaching.entities.lesson import Lesson
from app.infrastructure.persistence.teaching.lesson_repository import (
    SqlAlchemyLessonRepository,
)


class TestSqlAlchemyLessonRepository:
    def test_tenant_scoped_reads_are_isolated(self, session):
        """BCMP-001 / ADR-028 §9: rows written by tenant A are invisible and
        unmodifiable from tenant B at the persistence layer."""
        repo_a = SqlAlchemyLessonRepository(session, tenant_id="tenant-a")
        repo_b = SqlAlchemyLessonRepository(session, tenant_id="tenant-b")

        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo_a.add(lesson)
        session.flush()

        assert repo_a.get_by_id(lesson.id) is not None
        assert repo_b.get_by_id(lesson.id) is None
        assert repo_b.exists_by_id(lesson.id) is False
        assert repo_b.list_all() == []
        assert repo_b.list_by_group("g1") == []

    def test_add_requires_tenant(self, session):
        """Unscoped writes are refused outright (no orphaned rows)."""
        unscoped = SqlAlchemyLessonRepository(session)
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        with pytest.raises(ValueError):
            unscoped.add(lesson)

    def test_add_and_get_by_id(self, repo):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="Teacher One",
        )
        lesson.pull_events()
        repo.add(lesson)

        loaded = repo.get_by_id(lesson.id)
        assert loaded is not None
        assert loaded.group_id == "g1"
        assert loaded.lesson_number == 1
        assert loaded.level_code == "L1"
        assert loaded.program_code == "P1"
        assert loaded.teacher_id == "t1"
        assert loaded.teacher_name == "Teacher One"
        assert loaded.status == "SCHEDULED"

    def test_get_by_id_returns_none_when_not_found(self, repo):
        loaded = repo.get_by_id("not-found")
        assert loaded is None

    def test_update_scalar_fields(self, repo, session):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        session.flush()

        loaded = repo.get_by_id(lesson.id)
        assert loaded is not None
        loaded.begin()
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        reloaded = repo.get_by_id(lesson.id)
        assert reloaded is not None
        assert reloaded.status == "IN_PROGRESS"
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, repo, session):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        session.flush()

        l1 = repo.get_by_id(lesson.id)
        l2 = repo.get_by_id(lesson.id)
        l1.begin()
        l1.pull_events()
        repo.update(l1)
        session.flush()

        with pytest.raises(ConflictError):
            l2.begin()
            l2.pull_events()
            repo.update(l2)

    def test_list_by_group(self, repo):
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)

        result = repo.list_by_group("g1")
        assert len(result) == 1
        assert result[0].id == l1.id

    def test_list_by_group_returns_empty(self, repo):
        result = repo.list_by_group("not-found")
        assert len(result) == 0

    def test_list_by_teacher(self, repo):
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)

        result = repo.list_by_teacher("t1")
        assert len(result) == 1
        assert result[0].id == l1.id

    def test_list_by_teacher_returns_empty(self, repo):
        result = repo.list_by_teacher("not-found")
        assert len(result) == 0

    def test_list_by_status(self, repo):
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        l1.begin()
        l1.pull_events()
        repo.add(l1)
        repo.add(l2)

        result = repo.list_by_status("IN_PROGRESS")
        assert len(result) == 1
        assert result[0].id == l1.id

    def test_list_by_status_returns_empty(self, repo):
        result = repo.list_by_status("IN_PROGRESS")
        assert len(result) == 0

    def test_count_completed_in_level(self, repo, session):
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l1.begin()
        l1.complete(topic="T", materials_covered="M", teacher_id="t1")
        l1.pull_events()
        repo.add(l1)
        session.flush()

        result = repo.count_completed_in_level(program_code="P1", level_code="L1")
        assert result == 1

        result2 = repo.count_completed_in_level(program_code="P1", level_code="L2")
        assert result2 == 0

    def test_list_all(self, repo):
        l1 = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        l1.pull_events()
        l2 = Lesson.create(
            group_id="g2", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t2", teacher_name="T2",
        )
        l2.pull_events()
        repo.add(l1)
        repo.add(l2)

        all_items = repo.list_all()
        assert len(all_items) == 2

    def test_list_all_returns_empty(self, repo):
        result = repo.list_all()
        assert len(result) == 0

    def test_remove(self, repo):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        assert repo.get_by_id(lesson.id) is not None

        repo.remove(lesson)
        assert repo.get_by_id(lesson.id) is None

    def test_next_id_returns_uuid_string(self, repo):
        next_id = repo.next_id()
        assert isinstance(next_id, str)
        assert len(next_id) == 36

    def test_exists_by_id(self, repo):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)

        assert repo.exists(id=lesson.id) is True
        assert repo.exists(id="not-found") is False
        assert repo.exists_by_id(lesson.id) is True
        assert repo.exists_by_id("not-found") is False

    def test_get(self, repo):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)

        loaded = repo.get(lesson.id)
        assert loaded is not None
        assert loaded.id == lesson.id

    def test_full_lifecycle_persistence(self, repo, session):
        lesson = Lesson.create(
            group_id="g1", lesson_number=1, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="T1",
        )
        lesson.pull_events()
        repo.add(lesson)
        session.flush()

        loaded = repo.get_by_id(lesson.id)
        assert loaded is not None
        loaded.begin()
        loaded.pull_events()
        repo.update(loaded)
        session.flush()

        loaded2 = repo.get_by_id(lesson.id)
        assert loaded2 is not None
        loaded2.complete(topic="Algebra", materials_covered="Book1", teacher_id="t1")
        loaded2.pull_events()
        repo.update(loaded2)
        session.flush()

        reloaded = repo.get_by_id(lesson.id)
        assert reloaded is not None
        assert reloaded.status == "COMPLETED"
        assert reloaded.version == 3
        assert reloaded.topic == "Algebra"
        assert reloaded.materials_covered == "Book1"

    def test_persists_all_fields(self, repo, session):
        now = datetime.now(timezone.utc)
        lesson = Lesson.create(
            group_id="g1", lesson_number=5, unit_number=2, level_code="L1",
            program_code="P1", teacher_id="t1", teacher_name="Teacher One",
            date=now, start_time=now, unit_last_lesson_number=10,
            level_last_lesson_number=30, lesson_id="custom-id",
        )
        lesson.pull_events()
        lesson.begin()
        lesson.complete(
            topic="Algebra", materials_covered="Book1",
            end_time=now, teacher_id="t1",
        )
        lesson.pull_events()
        lesson.teacher_notes = "Good session"
        repo.add(lesson)
        session.flush()

        loaded = repo.get_by_id(lesson.id)
        assert loaded is not None
        assert loaded.id == "custom-id"
        assert loaded.group_id == "g1"
        assert loaded.lesson_number == 5
        assert loaded.unit_number == 2
        assert loaded.level_code == "L1"
        assert loaded.program_code == "P1"
        assert loaded.teacher_id == "t1"
        assert loaded.teacher_name == "Teacher One"
        assert loaded.status == "COMPLETED"
        assert loaded.topic == "Algebra"
        assert loaded.materials_covered == "Book1"
        assert loaded.teacher_notes == "Good session"
        assert loaded.unit_last_lesson_number == 10
        assert loaded.level_last_lesson_number == 30
        assert loaded.version == 3
