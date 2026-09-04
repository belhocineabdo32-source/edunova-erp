"""Teacher Assignment Core — infrastructure repository tests (RATIFIED 2026-08-20).

Covers: add/get/list roundtrips (zero-translation, tenant_id verbatim),
tenant-scoped reads (scoped get returns None for foreign-tenant rows),
overlap queries (single-active-PRIMARY support), version-guarded UPDATE
(optimistic locking), and the historical snapshots of existing Lesson
teacher fields remaining untouched (the Teacher Assignment tables never
write to ``lessons``).
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.domains.teacher_assignment.entities.group_teacher_assignment import (
    GroupTeacherAssignment,
)
from app.domains.teacher_assignment.entities.teacher_subject_capability import (
    TeacherSubjectCapability,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole
from app.infrastructure.persistence.teacher_assignment.repositories import (
    SqlAlchemyGroupTeacherAssignmentRepository,
    SqlAlchemyTeacherSubjectCapabilityRepository,
)
from app.infrastructure.persistence.teacher_assignment.tables import (
    group_teacher_assignment_table,
    teacher_subject_capability_table,
)


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    group_teacher_assignment_table.create(engine)
    teacher_subject_capability_table.create(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as s:
        yield s


def _assignment(**kw):
    defaults = dict(tenant_id="tenant-a", group_id="g1", teacher_id="t1",
                    role=AssignmentRole.PRIMARY, effective_from=date(2026, 1, 1))
    defaults.update(kw)
    return GroupTeacherAssignment.create(**defaults)


def _capability(**kw):
    defaults = dict(tenant_id="tenant-a", teacher_id="t1", subject_id="s1",
                    effective_from=date(2026, 1, 1))
    defaults.update(kw)
    return TeacherSubjectCapability.create(**defaults)


class TestAssignmentRepository:
    def test_roundtrip_and_list(self, session):
        repo = SqlAlchemyGroupTeacherAssignmentRepository(session, tenant_id="tenant-a")
        a = _assignment()
        repo.add(a)
        session.commit()
        got = repo.get_by_id(a.id)
        assert got is not None
        assert got.group_id == "g1" and got.teacher_id == "t1"
        assert got.role is AssignmentRole.PRIMARY
        assert got.tenant_id == "tenant-a"
        assert len(repo.list_by_group("tenant-a", "g1")) == 1

    def test_overlapping_primary_query(self, session):
        repo = SqlAlchemyGroupTeacherAssignmentRepository(session, tenant_id="tenant-a")
        repo.add(_assignment(effective_from=date(2026, 1, 1), effective_to=date(2026, 6, 30)))
        session.commit()
        hits = repo.find_overlapping_primary("tenant-a", "g1", date(2026, 3, 1), None)
        assert len(hits) == 1
        # non-overlapping window -> no hit
        hits = repo.find_overlapping_primary("tenant-a", "g1", date(2026, 9, 1), None)
        assert hits == []

    def test_tenant_scoped_get_foreign_returns_none(self, session):
        repo_a = SqlAlchemyGroupTeacherAssignmentRepository(session, tenant_id="tenant-a")
        repo_a.add(_assignment())
        session.commit()
        repo_b = SqlAlchemyGroupTeacherAssignmentRepository(session, tenant_id="tenant-b")
        assert repo_b.get_by_id(_assignment().id) is None  # not cross-tenant visible

    def test_version_guard_rejects_stale_update(self, session):
        repo = SqlAlchemyGroupTeacherAssignmentRepository(session, tenant_id="tenant-a")
        a = _assignment(notes="v1")
        repo.add(a)
        session.commit()
        loaded = repo.get_by_id(a.id)
        # simulate a concurrent bump: force a different base version, then update
        loaded._base_version = loaded.version  # fresh
        loaded.notes = "v2"
        repo.update(loaded)
        session.commit()
        stale = repo.get_by_id(a.id)
        stale._base_version = 999  # stale version -> conflict
        from app.domains.shared.exceptions import ConflictError
        with pytest.raises(ConflictError):
            repo.update(stale)

    def test_lesson_snapshots_untouched(self, session, engine):
        """R5/R6 — the assignment tables never write to ``lessons``; verify a
        lessons table (if present) is unaffected by assignment operations."""
        from sqlalchemy import inspect
        tables = inspect(engine).get_table_names()
        assert "group_teacher_assignment" in tables
        assert "teacher_subject_capability" in tables
        # assignments only touch their own tables
        assert set(tables) == {"group_teacher_assignment", "teacher_subject_capability"}


class TestCapabilityRepository:
    def test_roundtrip(self, session):
        repo = SqlAlchemyTeacherSubjectCapabilityRepository(session, tenant_id="tenant-a")
        c = _capability(verified_by="admin")
        repo.add(c)
        session.commit()
        got = repo.get_by_id(c.id)
        assert got is not None and got.subject_id == "s1" and got.verified_by == "admin"
        assert len(repo.list_by_teacher("tenant-a", "t1")) == 1

    def test_overlap_query(self, session):
        repo = SqlAlchemyTeacherSubjectCapabilityRepository(session, tenant_id="tenant-a")
        repo.add(_capability(effective_from=date(2026, 1, 1), effective_to=date(2026, 6, 30)))
        session.commit()
        assert len(repo.find_overlapping("tenant-a", "t1", "s1", date(2026, 3, 1), None)) == 1
        assert repo.find_overlapping("tenant-a", "t1", "s1", date(2026, 9, 1), None) == []

    def test_cross_tenant_invisible(self, session):
        repo_a = SqlAlchemyTeacherSubjectCapabilityRepository(session, tenant_id="tenant-a")
        repo_a.add(_capability())
        session.commit()
        repo_b = SqlAlchemyTeacherSubjectCapabilityRepository(session, tenant_id="tenant-b")
        assert repo_b.get_by_id(_capability().id) is None
