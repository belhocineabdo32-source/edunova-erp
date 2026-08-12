"""BCMP-015 (Teacher BC) — Teacher infrastructure repository tests
(ADR-041 §8 — tenant scoping, commit-free, optimistic locking,
uniqueness probes, paged listing).

Core table shape approved in discovery (``teacher_tables`` mirrors the
live 9-column legacy table + the additive ``tenant_id`` / ``version`` /
``is_active`` + profile carrier columns — migration c2a3b4c5d6e7),
verified against the classes/academic_years repository precedents.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.teachers.identifiers import TeacherId
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.teachers.teacher_repository import (
    SqlAlchemyTeacherRepository,
)


class TestReads:
    def test_get_by_id_roundtrip(self, session, seed) -> None:
        entity = seed()
        loaded = SqlAlchemyTeacherRepository(
            session, tenant_id="school-1"
        ).get_by_id(entity.id)
        assert loaded is not None
        assert loaded.employee_code == "T-001"
        assert loaded.first_name == "First"
        assert loaded.last_name == "Teacher"
        assert loaded.email == "t001@example.com"
        assert loaded.specialization == "Mathematics"
        assert loaded.qualification == "Master"
        assert loaded.is_active is True
        assert loaded.version == 1
        assert loaded.tenant_id == "school-1"
        assert loaded.user_id == "user-T-001"

    def test_get_by_id_missing(self, session, seed) -> None:
        assert (
            SqlAlchemyTeacherRepository(
                session, tenant_id="school-1"
            ).get_by_id(TeacherId("nope"))
            is None
        )

    def test_get_by_id_is_tenant_scoped(self, session, seed) -> None:
        e1 = seed(tenant_id="school-1", employee_code="T-001")
        e2 = seed(tenant_id="school-2", employee_code="T-002", email="t002@example.com")
        scoped = SqlAlchemyTeacherRepository(session, tenant_id="school-1")
        # T-001 lives in school-1; school-2's rows must not be visible.
        assert scoped.get_by_id(e1.id) is not None
        assert scoped.get_by_id(e2.id) is None

    def test_find_by_employee_code(self, session, seed) -> None:
        seed()
        repo = SqlAlchemyTeacherRepository(session, tenant_id="school-1")
        found = repo.find_by_employee_code("school-1", "T-001")
        assert found is not None
        assert repo.find_by_employee_code("school-1", "T-999") is None
        # Cross-tenant probe sees nothing.
        assert repo.find_by_employee_code("school-2", "T-001") is None

    def test_list_by_tenant_paged_and_searched(self, session, seed) -> None:
        for code in ("T-003", "T-001", "T-002"):
            seed(employee_code=code, email=f"{code.lower()}@example.com")
        seed(tenant_id="school-2", employee_code="T-100", email="t100@example.com")
        repo = SqlAlchemyTeacherRepository(session, tenant_id="school-1")

        items, total = repo.list_by_tenant("school-1", page=1, page_size=2)
        assert total == 3
        assert [t.employee_code for t in items] == ["T-001", "T-002"]

        items, total = repo.list_by_tenant("school-1", page=2, page_size=2)
        assert [t.employee_code for t in items] == ["T-003"]

        items, total = repo.list_by_tenant("school-1", search="T-00")
        assert total == 3

        items, total = repo.list_by_tenant("school-1", search="T-99")
        assert total == 0

        items, total = repo.list_by_tenant("school-2")
        assert total == 1


class TestWrites:
    def test_add_then_update_roundtrip(self, session, seed) -> None:
        entity = seed()
        repo = SqlAlchemyTeacherRepository(session, tenant_id="school-1")
        entity.update(
            first_name="Updated",
            salary=__import__("decimal").Decimal("95000.00"),
        )
        repo.update(entity)
        session.commit()

        loaded = repo.get_by_id(entity.id)
        assert loaded is not None
        assert loaded.first_name == "Updated"
        assert loaded.salary == __import__("decimal").Decimal("95000.00")
        assert loaded.version == 2
        assert loaded.is_active is True

    def test_deactivate_reactivate_roundtrip(self, session, seed) -> None:
        entity = seed()
        repo = SqlAlchemyTeacherRepository(session, tenant_id="school-1")
        entity.deactivate()
        repo.update(entity)
        session.commit()
        assert repo.get_by_id(entity.id).is_active is False  # type: ignore[union-attr]

        entity = repo.get_by_id(entity.id)
        assert entity is not None
        entity.reactivate()
        repo.update(entity)
        session.commit()
        assert repo.get_by_id(entity.id).is_active is True  # type: ignore[union-attr]

    def test_stale_version_update_raises_conflict(self, session, seed) -> None:
        """Optimistic locking (P4): UPDATE ... WHERE version = base ->
        ConflictError when another writer moved first."""
        entity = seed()
        repo = SqlAlchemyTeacherRepository(session, tenant_id="school-1")

        # Another writer bumps the version.
        session.execute(
            text("UPDATE teachers SET version = 99 WHERE id = :tid"),
            {"tid": str(entity.id)},
        )
        session.commit()

        entity.update(first_name="Stale")
        with pytest.raises(ConflictError):
            repo.update(entity)

    def test_unscoped_repository_refuses_writes(self, session, seed) -> None:
        entity = seed()
        unscoped = SqlAlchemyTeacherRepository(session)
        with pytest.raises(ValueError):
            unscoped.add(entity)
        with pytest.raises(ValueError):
            unscoped.update(entity)
