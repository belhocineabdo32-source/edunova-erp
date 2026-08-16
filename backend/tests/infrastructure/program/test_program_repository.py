"""BCMP-004 (Program BC) — persistence tests for SqlAlchemyProgramRepository
and SqlAlchemyLevelRepository (ADR-031 §4/§5/§7).

Covers: tenant scoping (reads, lists, unscoped-write refusal), optimistic
locking (ConflictError on stale version), the R-3 delete guards (referenced
programs/levels → ConflictError), mapper roundtrip (version + base_version
restore), per-tenant program-code uniqueness and per-program level-code
uniqueness.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.program.entities.level import Level
from app.domains.program.entities.program import Program
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import ProgramId
from app.infrastructure.persistence.program.level_repository import (
    SqlAlchemyLevelRepository,
)
from app.infrastructure.persistence.program.program_repository import (
    SqlAlchemyProgramRepository,
)


def _program(**kw) -> Program:
    defaults = dict(tenant_id="school-1", code="P-1", name="Alpha")
    defaults.update(kw)
    return Program.create(**defaults)


def _level(**kw) -> Level:
    # ADR-044 Phase 1 (Q2): Level is Curriculum-scoped.
    defaults = dict(tenant_id="school-1", curriculum_id="cur-1", code="L-1", name="One")
    defaults.update(kw)
    return Level.create(**defaults)


class TestProgramRepository:
    def test_add_and_get_by_id(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        assert loaded.code.value == "P-1"
        assert loaded.tenant_id == "school-1"
        assert loaded.is_active is True

    def test_mapper_restores_version_and_base_version(
        self, session, program_repo,
    ) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        assert loaded.version == 1
        assert loaded._base_version == 1  # both restored (P4)

    def test_get_by_id_returns_none_when_not_found(self, program_repo) -> None:
        assert program_repo.get_by_id(ProgramId("nope")) is None

    def test_exists_by_id(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        assert program_repo.exists_by_id(p.id) is True
        assert program_repo.exists_by_id(ProgramId("nope")) is False

    def test_list_by_tenant_orders_by_name(self, session, program_repo) -> None:
        program_repo.add(_program(code="P-2", name="Zulu"))
        program_repo.add(_program(code="P-1", name="Alpha"))
        session.commit()
        names = [p.name for p in program_repo.list_by_tenant("school-1")]
        assert names == ["Alpha", "Zulu"]

    def test_get_by_code_is_tenant_scoped(self, session, program_repo) -> None:
        program_repo.add(_program(code="P-1"))
        session.commit()
        assert program_repo.get_by_code("school-1", "P-1") is not None
        assert program_repo.get_by_code("school-2", "P-1") is None

    def test_exists_code(self, session, program_repo) -> None:
        program_repo.add(_program(code="P-1"))
        session.commit()
        assert program_repo.exists_code("school-1", "P-1") is True
        assert program_repo.exists_code("school-1", "P-2") is False

    def test_cross_tenant_read_is_invisible(self, engine, session) -> None:
        program_repo = SqlAlchemyProgramRepository(session, tenant_id="school-1")
        program_repo.add(_program(code="P-1"))
        session.commit()
        other = SqlAlchemyProgramRepository(session, tenant_id="school-2")
        assert other.get_by_id(ProgramId(str(_program().id))) is None
        assert other.list_all() == []

    def test_add_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyProgramRepository(session)
        with pytest.raises(ValueError):
            repo.add(_program())

    def test_update_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyProgramRepository(session)
        with pytest.raises(ValueError):
            repo.update(_program())

    def test_update_conflict_on_stale_version(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        other = SqlAlchemyProgramRepository(session, tenant_id="school-1")
        # both readers observe version 1 BEFORE any write
        p1 = program_repo.get_by_id(p.id)
        stale = other.get_by_id(p.id)
        assert p1 is not None and stale is not None
        p1.apply_update({"name": "First"})
        program_repo.update(p1)
        session.commit()
        stale.apply_update({"name": "Stale"})
        with pytest.raises(ConflictError):
            other.update(stale)
        session.rollback()

    def test_update_advances_base_version(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        loaded.apply_update({"name": "Beta"})
        program_repo.update(loaded)
        session.commit()
        again = program_repo.get_by_id(p.id)
        assert again is not None
        assert again.version == 2
        assert again._base_version == 2

    def test_update_is_tenant_scoped(self, engine, session) -> None:
        repo_a = SqlAlchemyProgramRepository(session, tenant_id="school-1")
        p = _program()
        repo_a.add(p)
        session.commit()
        repo_b = SqlAlchemyProgramRepository(session, tenant_id="school-2")
        loaded = repo_b.get_by_id(p.id)
        assert loaded is None

    def test_remove_unreferenced_program(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        program_repo.remove(loaded)
        session.commit()
        assert program_repo.get_by_id(p.id) is None

    def test_remove_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyProgramRepository(session)
        with pytest.raises(ValueError):
            repo.remove(_program())

    def test_delete_guard_referenced_by_curriculum(
        self, session, program_repo,
    ) -> None:
        # ADR-044 Phase 1 (Q2): programs are referenced by curricula now.
        p = _program()
        program_repo.add(p)
        session.commit()
        session.execute(
            text(
                "INSERT INTO curricula (id, school_id, program_id, code, name, "
                "display_order, is_active, created_at, updated_at, tenant_id, "
                "version) VALUES ('cur-1', 'school-1', :pid, 'X', 'X', 1, 1, "
                "'2026-01-01 00:00:00', '2026-01-01 00:00:00', 'school-1', 1)"
            ),
            {"pid": str(p.id)},
        )
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        loaded.mark_deleted()
        with pytest.raises(ConflictError):
            program_repo.remove(loaded)
        session.rollback()

    def test_delete_guard_referenced_by_enrollment(
        self, session, program_repo,
    ) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        session.execute(
            text(
                "INSERT INTO enrollments (id, program_id) VALUES ('e-1', :pid)"
            ),
            {"pid": str(p.id)},
        )
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        loaded.mark_deleted()
        with pytest.raises(ConflictError):
            program_repo.remove(loaded)
        session.rollback()

    def test_delete_guard_referenced_by_group(self, session, program_repo) -> None:
        p = _program()
        program_repo.add(p)
        session.commit()
        session.execute(
            text(
                "INSERT INTO groups (id, program_id) VALUES ('g-1', :pid)"
            ),
            {"pid": str(p.id)},
        )
        session.commit()
        loaded = program_repo.get_by_id(p.id)
        assert loaded is not None
        loaded.mark_deleted()
        with pytest.raises(ConflictError):
            program_repo.remove(loaded)
        session.rollback()


class TestLevelRepository:
    def test_add_and_get_by_id(self, session, level_repo) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        assert loaded.code.value == "L-1"
        assert loaded.curriculum_id == "cur-1"
        assert loaded.tenant_id == "school-1"

    def test_mapper_restores_version_and_base_version(
        self, session, level_repo,
    ) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        assert loaded.version == 1
        assert loaded._base_version == 1

    def test_list_by_curriculum_filters_and_orders(
        self, session, level_repo,
    ) -> None:
        level_repo.add(_level(code="L-2", display_order=2, name="Two"))
        level_repo.add(_level(code="L-1", display_order=1, name="One"))
        level_repo.add(_level(code="L-3", curriculum_id="cur-2", display_order=1, name="Other"))
        session.commit()
        rows = level_repo.list_by_curriculum("school-1", "cur-1")
        assert [row.code.value for row in rows] == ["L-1", "L-2"]

    def test_get_by_code_is_curriculum_scoped(
        self, session, level_repo,
    ) -> None:
        level_repo.add(_level(code="L-1", curriculum_id="cur-1"))
        session.commit()
        assert level_repo.get_by_code("cur-1", "L-1") is not None
        assert level_repo.get_by_code("cur-2", "L-1") is None

    def test_get_by_code_is_tenant_scoped(self, engine, session) -> None:
        repo_a = SqlAlchemyLevelRepository(session, tenant_id="school-1")
        repo_a.add(_level(code="L-1", curriculum_id="cur-1"))
        session.commit()
        repo_b = SqlAlchemyLevelRepository(session, tenant_id="school-2")
        assert repo_b.get_by_code("cur-1", "L-1") is None

    def test_exists_code(self, session, level_repo) -> None:
        level_repo.add(_level(code="L-1"))
        session.commit()
        assert level_repo.exists_code("cur-1", "L-1") is True
        assert level_repo.exists_code("cur-1", "L-2") is False

    def test_update_conflict_on_stale_version(self, session, level_repo) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        other = SqlAlchemyLevelRepository(session, tenant_id="school-1")
        # both readers observe version 1 BEFORE any write
        l1 = level_repo.get_by_id(lvl.id)
        stale = other.get_by_id(lvl.id)
        assert l1 is not None and stale is not None
        l1.apply_update({"name": "First"})
        level_repo.update(l1)
        session.commit()
        stale.apply_update({"name": "Stale"})
        with pytest.raises(ConflictError):
            other.update(stale)
        session.rollback()

    def test_update_advances_base_version(self, session, level_repo) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        loaded.apply_update({"name": "Beta"})
        level_repo.update(loaded)
        session.commit()
        again = level_repo.get_by_id(lvl.id)
        assert again is not None
        assert again.version == 2
        assert again._base_version == 2

    def test_add_requires_tenant(self, engine, session) -> None:
        repo = SqlAlchemyLevelRepository(session)
        with pytest.raises(ValueError):
            repo.add(_level())

    def test_remove_unreferenced_level(self, session, level_repo) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        level_repo.remove(loaded)
        session.commit()
        assert level_repo.get_by_id(lvl.id) is None

    def test_delete_guard_referenced_by_enrollment(
        self, session, level_repo,
    ) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        session.execute(
            text(
                "INSERT INTO enrollments (id, level_id) VALUES ('e-1', :lid)"
            ),
            {"lid": str(lvl.id)},
        )
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        loaded.mark_deleted()
        with pytest.raises(ConflictError):
            level_repo.remove(loaded)
        session.rollback()

    def test_delete_guard_referenced_by_group(self, session, level_repo) -> None:
        lvl = _level()
        level_repo.add(lvl)
        session.commit()
        session.execute(
            text(
                "INSERT INTO groups (id, level_id) VALUES ('g-1', :lid)"
            ),
            {"lid": str(lvl.id)},
        )
        session.commit()
        loaded = level_repo.get_by_id(lvl.id)
        assert loaded is not None
        loaded.mark_deleted()
        with pytest.raises(ConflictError):
            level_repo.remove(loaded)
        session.rollback()

    def test_cross_tenant_level_invisible(self, engine, session) -> None:
        repo_a = SqlAlchemyLevelRepository(session, tenant_id="school-1")
        lvl = _level()
        repo_a.add(lvl)
        session.commit()
        repo_b = SqlAlchemyLevelRepository(session, tenant_id="school-2")
        assert repo_b.get_by_id(lvl.id) is None
        assert repo_b.list_all() == []