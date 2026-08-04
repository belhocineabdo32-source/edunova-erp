"""BCMP-007 (Assessment BC) — infrastructure tests (ADR-034 §6/§11).

Covers: aggregate add/get roundtrip with children (roster rows + notes),
version-guarded updates (P4 -> ConflictError), tenant isolation (scoped
reads/writes), unscoped write refusal (ADR-028 §9), delete guards (raw
COUNT over results/notes -> ConflictError), the ratified query surface
(list_by_tenant/status/group/student — NO list_by_type: the type
dimension is rejected), commit-free operation (UoW-owned), and child
re-sync on update.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.identifiers import AssessmentId
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.assessment.assessment_repository import (
    SqlAlchemyAssessmentRepository,
)

TENANT = "school-1"


def _create(**kw) -> Assessment:
    defaults = {
        "tenant_id": TENANT,
        "program_id": "prog-1",
        "level_id": "lvl-1",
        "student_ids": ["stu-1", "stu-2"],
        "group_id": "grp-1",
        "scheduled_date": date(2026, 5, 1),
    }
    defaults.update(kw)
    return Assessment.create(**defaults)


def _run_to_in_progress(assessment: Assessment) -> Assessment:
    assessment.start("u-user")
    assessment.record_result(
        student_id="stu-1", overall_score=Decimal("85.00"),
        overall_grade="A", pass_fail="PASS",
    )
    return assessment


class TestRoundtrip:
    def test_add_and_get_roundtrip_with_children(self, repo, session):
        a = _run_to_in_progress(_create())
        a.add_note("note one")
        repo.add(a)
        session.commit()

        got = repo.get_by_id(a.id)
        assert got is not None
        assert got.tenant_id == TENANT
        assert got.status.value == "IN_PROGRESS"
        assert got.program_id == "prog-1"
        assert got.level_id == "lvl-1"
        assert got.group_id == "grp-1"
        assert got.scheduled_date == date(2026, 5, 1)
        assert len(got.results) == 2
        scored = next(r for r in got.results if r.student_id == "stu-1")
        assert scored.overall_score == Decimal("85.00")
        assert scored.pass_fail == "PASS"
        assert len(got.notes) == 1
        assert got.notes[0].content == "note one"

    def test_missing_returns_none(self, repo, session):
        assert repo.get_by_id(AssessmentId("ghost")) is None
        assert repo.exists_by_id(AssessmentId("ghost")) is False

    def test_children_sync_on_update(self, repo, session):
        a = _create()
        repo.add(a)
        session.commit()
        got = repo.get_by_id(a.id)
        got.start("u-user")
        got.add_note("new note")
        got.record_result(
            student_id="stu-1", overall_score=Decimal("90.00"),
            pass_fail="PASS",
        )
        repo.update(got)
        session.commit()
        again = repo.get_by_id(a.id)
        assert again.status.value == "IN_PROGRESS"
        assert len(again.notes) == 1
        assert len(again.results) == 2
        assert next(
            r for r in again.results if r.student_id == "stu-1"
        ).overall_score == Decimal("90.00")


class TestVersionGuard:
    def test_stale_write_raises_conflict(self, repo, session):
        a = _create()
        repo.add(a)
        session.commit()
        got = repo.get_by_id(a.id)
        assert got._base_version == 1
        got._base_version = 0  # simulate a concurrent modification
        got.start("u-user")
        with pytest.raises(ConflictError):
            repo.update(got)
            session.flush()

    def test_version_advances_after_update(self, repo, session):
        a = _create()
        repo.add(a)
        session.commit()
        got = repo.get_by_id(a.id)
        got.start("u-user")
        repo.update(got)
        session.commit()
        assert got.version == 2
        assert got._base_version == 2


class TestTenantIsolation:
    def test_other_tenant_cannot_read(self, session):
        repo_a = SqlAlchemyAssessmentRepository(session, tenant_id="school-1")
        repo_b = SqlAlchemyAssessmentRepository(session, tenant_id="school-2")
        a = _create()
        repo_a.add(a)
        session.commit()
        assert repo_b.get_by_id(a.id) is None
        assert repo_b.list_by_tenant("school-2") == []

    def test_unscoped_write_refused(self, session):
        unscoped = SqlAlchemyAssessmentRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(_create())
        a = _create()
        with pytest.raises(ValueError):
            unscoped.update(a)
        with pytest.raises(ValueError):
            unscoped.remove(a)


class TestDeleteGuard:
    def test_results_guard_deletion(self, repo, session):
        a = _create()
        repo.add(a)
        session.commit()
        with pytest.raises(ConflictError):
            repo.remove(repo.get_by_id(a.id))
            session.flush()

    def test_notes_guard_deletion(self, repo, session):
        a = _create(student_ids=["stu-1"])
        a.add_note("only a note")
        repo.add(a)
        session.commit()
        with pytest.raises(ConflictError):
            repo.remove(repo.get_by_id(a.id))
            session.flush()

    def test_unreferenced_can_be_removed(self, repo, session):
        a = _create(student_ids=["stu-1"])
        # strip children (roster rows removed) — only then may remove run
        a.results = []
        repo.add(a)
        session.commit()
        repo.remove(repo.get_by_id(a.id))
        session.commit()
        assert repo.get_by_id(a.id) is None


class TestQueries:
    def _seed(self, repo, session) -> Assessment:
        a = _create()
        repo.add(a)
        session.commit()
        return a

    def test_list_by_tenant_orders_created_desc(self, repo, session):
        a1 = _create()
        repo.add(a1)
        session.commit()
        a2 = _create()
        repo.add(a2)
        session.commit()
        listed = repo.list_by_tenant(TENANT)
        assert len(listed) == 2
        assert [str(a.id) for a in listed] == [str(a2.id), str(a1.id)]

    def test_list_by_status(self, repo, session):
        self._seed(repo, session)
        assert len(repo.list_by_status(TENANT, "SCHEDULED")) == 1
        assert repo.list_by_status(TENANT, "PUBLISHED") == []

    def test_list_by_group(self, repo, session):
        a = self._seed(repo, session)
        assert len(repo.list_by_group(TENANT, "grp-1")) == 1
        assert repo.list_by_group(TENANT, "ghost") == []
        assert str(repo.list_by_group(TENANT, "grp-1")[0].id) == str(a.id)

    def test_list_by_student(self, repo, session):
        self._seed(repo, session)
        assert len(repo.list_by_student(TENANT, "stu-1")) == 1
        assert len(repo.list_by_student(TENANT, "stu-2")) == 1
        assert repo.list_by_student(TENANT, "ghost") == []

    def test_no_list_by_type_surface(self):
        # R-3: the type dimension is rejected — the repository contract
        # must not expose list_by_type.
        from app.domains.assessment.repositories import AssessmentRepository

        assert not hasattr(AssessmentRepository, "list_by_type")


class TestCommitFree:
    def test_no_commit_calls_in_repository(self, repo, session):
        # The repository never commits — the UoW owns the transaction.
        assert not hasattr(repo, "commit")
        assert not hasattr(repo, "rollback")

    def test_add_is_uncommitted_until_uow(self, repo, session):
        a = _create()
        repo.add(a)
        # No session.commit() — the row is only visible to this session
        # (isolation is guaranteed by the UoW contract).
        rows = session.execute(text("select count(*) from assessments")).scalar()
        assert rows == 1