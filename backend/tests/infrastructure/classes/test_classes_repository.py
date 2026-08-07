"""BCMP-012 (Classes BC) — Classes infrastructure repository tests
(ADR-039 §8 — tenant scoping, commit-free, optimistic locking,
structural delete-guard, parent parity probes).

Core table shape approved in discovery (``class_tables`` mirrors the
live 14-column legacy table + ``tenant_id``/``version`` — migration
before a98ef970128f), verified against the students/academic_years
repository precedents.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.classes.identifiers import ClassId
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.classes.class_repository import (
    SqlAlchemyClassRepository,
)


class TestReads:
    def test_get_by_id_roundtrip(self, session, seed) -> None:
        entity = seed()
        loaded = SqlAlchemyClassRepository(
            session, tenant_id="school-1"
        ).get_by_id(entity.id)
        assert loaded is not None
        assert loaded.code == "CLS-01"
        assert loaded.name == "Grade 10 Alpha"
        assert loaded.program_id == "prog-1"
        assert loaded.academic_year_id == "year-1"
        assert loaded.is_active is True
        assert loaded.version == 1
        assert loaded.tenant_id == "school-1"

    def test_get_by_id_missing(self, session, seed) -> None:
        assert (
            SqlAlchemyClassRepository(
                session, tenant_id="school-1"
            ).get_by_id(ClassId("nope"))
            is None
        )

    def test_list_by_tenant_orders_by_display_order(
        self, session, seed
    ) -> None:
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        seed(tenant_id="school-1", code="CLS-A", name="A", display_order=1)
        seed(tenant_id="school-1", code="CLS-B", name="B", display_order=2)
        seed(
            tenant_id="school-2", code="CLS-X", name="X",
            program_id="prog-1", academic_year_id="year-1",
        )
        rows = repos.list_by_tenant("school-1")
        assert [r.code for r in rows] == ["CLS-A", "CLS-B"]

    def test_find_by_code(self, session, seed) -> None:
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        seed(tenant_id="school-1", code="CLS-01", name="A")
        found = repos.find_by_code("school-1", "CLS-01")
        assert found is not None and found.code == "CLS-01"
        assert (
            repos.find_by_code("school-1", "MISSING") is None
        )

    def test_tenant_isolation(self, session, seed) -> None:
        entity = seed(tenant_id="school-1", code="CLS-01", name="A")
        other = SqlAlchemyClassRepository(session, tenant_id="school-2")
        assert other.get_by_id(entity.id) is None
        assert other.list_by_tenant("school-2") == []


class TestAnchors:
    def test_program_exists(self, session, seed) -> None:
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        seed(tenant_id="school-1")
        assert repos.program_exists("school-1", "prog-1") is True
        assert repos.program_exists("school-1", "missing") is False

    def test_academic_year_exists(self, session, seed) -> None:
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        seed(tenant_id="school-1")
        assert repos.academic_year_exists("school-1", "year-1") is True
        assert repos.academic_year_exists("school-1", "missing") is False

    def test_anchors_are_tenant_scoped(self, session, seed) -> None:
        # A row with the same id under another tenant is not "the"
        # anchor (no cross-tenant disclosure).
        repos = SqlAlchemyClassRepository(session, tenant_id="other")
        assert repos.program_exists("other", "prog-1") is False


class TestGuard:
    def test_count_references_empty_registry(self, session, seed) -> None:
        # ADR-039 R-1 structural guard: the registry is EMPTY today
        # (E-2/E-10 — schema-wide 0 class_id columns).
        entity = seed(tenant_id="school-1")
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        assert repos.count_references("school-1", str(entity.id)) == 0


class TestWrites:
    def test_add_requires_tenant(self, session) -> None:
        from app.domains.classes.entities.classes import Class

        entity = Class.create(
            tenant_id="school-1", program_id="prog-1",
            academic_year_id="year-1", code="X", name="X",
        )
        with pytest.raises(ValueError):
            SqlAlchemyClassRepository(session).add(entity)

    def test_update_requires_tenant(self, session, seed) -> None:
        entity = seed(tenant_id="school-1")
        with pytest.raises(ValueError):
            SqlAlchemyClassRepository(session).update(entity)

    def test_update_applies_and_versions(
        self, session, seed
    ) -> None:
        entity = seed(tenant_id="school-1")
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        entity.update(name="Renamed", capacity=25)
        repos.update(entity)
        session.commit()
        loaded = repos.get_by_id(entity.id)
        assert loaded is not None
        assert loaded.name == "Renamed"
        assert loaded.capacity == 25
        assert loaded.version == 2

    def test_stale_version_raises_conflict(self, session, seed) -> None:
        entity = seed(tenant_id="school-1")
        repos = SqlAlchemyClassRepository(session, tenant_id="school-1")
        # Simulate concurrent modification.
        session.execute(
            text("UPDATE classes SET version = 99 WHERE id = :cid"),
            {"cid": str(entity.id)},
        )
        session.commit()
        entity.update(name="Stale")
        with pytest.raises(ConflictError):
            repos.update(entity)

    def test_school_id_mirrors_tenant(self, session, seed) -> None:
        # ADR-027 zero-translation mirror: school_id == tenant_id.
        entity = seed(tenant_id="school-1", code="CLS-01", name="A")
        row = session.execute(
            text("SELECT school_id, tenant_id, version FROM classes "
                 "WHERE id = :cid"),
            {"cid": str(entity.id)},
        ).one()
        assert row.school_id == "school-1"
        assert row.tenant_id == "school-1"
        assert row.version == 1