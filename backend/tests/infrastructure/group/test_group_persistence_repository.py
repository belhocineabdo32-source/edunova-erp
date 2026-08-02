"""BCMP-003 (Group BC) — tenant-scoped repository tests (ADR-030 §4/§7, P3/P4).

Covers: tenant isolation on every read/write, unscoped-write refusal, code
uniqueness per tenant, optimistic locking (version guard → ConflictError),
the frozen-identity delete guard (R-3 → 409), commit-free contract, and
zero-translation persistence (school_id == tenant_id, name-token status).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.group.entities.group import Group
from app.domains.group.repositories import GroupRepository
from app.domains.group.value_objects.group_status import GroupStatus
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.group.group_repository import (
    SqlAlchemyGroupRepository,
)


def _group(tenant_id: str = "school-1", code: str = "G-001", name: str = "Alpha") -> Group:
    return Group.create(
        tenant_id=tenant_id,
        subject_id="subject-1",
        program_id="program-1",
        level_id="level-1",
        code=code,
        name=name,
    )


class TestContract:
    def test_implements_repository_contract(self):
        assert issubclass(SqlAlchemyGroupRepository, GroupRepository)

    def test_repository_is_commit_free(self, engine):
        # grep-level contract: no commit/rollback anywhere in the module.
        import inspect

        from app.infrastructure.persistence import group as pkg

        source = inspect.getsource(pkg.group_repository)
        assert "commit(" not in source
        assert "rollback(" not in source

    def test_core_table_only_no_orm_entities(self, engine):
        from app.infrastructure.persistence.group.group_table import group_table

        assert group_table.name == "groups"
        # production column set + additive version/tenant_id
        cols = {c.name for c in group_table.columns}
        assert {
            "id", "school_id", "subject_id", "program_id", "level_id",
            "code", "name", "branch", "min_capacity", "max_capacity",
            "status", "is_active", "created_at", "created_by",
            "updated_at", "updated_by", "tenant_id", "version",
        } <= cols


class TestWrites:
    def test_add_and_reload_roundtrip(self, repo, session):
        group = _group()
        repo.add(group)
        session.commit()
        loaded = repo.get_by_id(group.id)
        assert loaded is not None
        assert loaded.code == "G-001"
        assert loaded.status is GroupStatus.PLANNING
        assert loaded.tenant_id == "school-1"
        assert loaded._base_version == 1

    def test_zero_translation_mapper(self, repo, session, engine):
        group = _group()
        repo.add(group)
        session.commit()
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT tenant_id, school_id, status, version FROM groups WHERE id = :gid"),
                {"gid": str(group.id)},
            ).mappings().first()
        assert row["tenant_id"] == "school-1"
        assert row["school_id"] == "school-1"  # ADR-027 mirror
        assert row["status"] == "PLANNING"  # name-token vocabulary
        assert row["version"] == 1

    def test_unscoped_writes_refused(self, session):
        raw = SqlAlchemyGroupRepository(session)
        group = _group()
        with pytest.raises(ValueError):
            raw.add(group)
        with pytest.raises(ValueError):
            raw.update(group)
        with pytest.raises(ValueError):
            raw.remove(group)
        with pytest.raises(ValueError):
            raw.list_all()

    def test_code_uniqueness_per_tenant(self, repo, session):
        repo.add(_group(code="G-001"))
        session.commit()
        assert repo.exists_code("school-1", "G-001") is True
        assert repo.exists_code("school-2", "G-001") is False  # per-tenant

    def test_optimistic_locking_conflict(self, repo, session):
        repo.add(_group())
        session.commit()
        first = repo.get_by_id(repo.list_all()[0].id)
        second = repo.get_by_id(first.id)
        first.apply_update({"name": "First"})
        repo.update(first)
        session.commit()
        second.apply_update({"name": "Second"})
        with pytest.raises(ConflictError):
            repo.update(second)

    def test_delete_guard_referenced_group(self, repo, session, engine):
        group = _group()
        repo.add(group)
        session.commit()
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO lessons (id, group_id) VALUES ('l1', :gid)"),
                {"gid": str(group.id)},
            )
        with pytest.raises(ConflictError) as exc_info:
            repo.remove(repo.get_by_id(group.id))
        assert "referenced" in str(exc_info.value)

    def test_delete_unreferenced_group(self, repo, session):
        group = _group()
        repo.add(group)
        session.commit()
        repo.remove(repo.get_by_id(group.id))
        session.commit()
        assert repo.get_by_id(group.id) is None

    def test_unreferenced_after_reference_removed(self, repo, session, engine):
        group = _group()
        repo.add(group)
        session.commit()
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO learning_sessions (id, group_id) VALUES ('s1', :gid)"),
                {"gid": str(group.id)},
            )
            conn.execute(text("DELETE FROM learning_sessions WHERE id = 's1'"))
        repo.remove(repo.get_by_id(group.id))
        session.commit()
        assert repo.get_by_id(group.id) is None


class TestTenantIsolation:
    def test_cross_tenant_read_is_none(self, repo, session):
        group = _group()
        repo.add(group)
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        assert other.get_by_id(group.id) is None
        assert other.list_all() == []

    def test_cross_tenant_update_does_not_touch_row(self, repo, session):
        group = _group()
        repo.add(group)
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        with pytest.raises(ConflictError):
            other.update(_group(code="G-999"))  # no row for tenant-2
        loaded = repo.get_by_id(group.id)
        assert loaded.name == "Alpha"

    def test_cross_tenant_remove_does_not_touch_row(self, repo, session):
        group = _group()
        repo.add(group)
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        # tenant-2's remove targets a different id — nothing deleted, no error
        other.remove(_group(code="G-999"))
        session.commit()
        assert repo.get_by_id(group.id) is not None

    def test_list_by_tenant_filters(self, repo, session):
        repo.add(_group(code="G-001", tenant_id="school-1"))
        repo.add(_group(code="G-002", tenant_id="school-1"))
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        other.add(_group(code="G-003", tenant_id="school-2"))
        session.commit()
        assert len(repo.list_all()) == 2
        assert len(other.list_all()) == 1

    def test_get_by_code_is_tenant_scoped(self, repo, session):
        repo.add(_group(code="G-001"))
        session.commit()
        other = SqlAlchemyGroupRepository(session, tenant_id="school-2")
        assert other.get_by_code("school-2", "G-001") is None
