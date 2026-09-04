"""BCMP-009 (Subjects BC) — infrastructure tests (ADR-036 §8/§9).

Covers: the additive core-table shape (tenant_id + version), the
tenant-scoped repository (reads/writes filtered by tenant; unscoped
writes refused), optimistic locking (stale UPDATE -> ConflictError),
the code/name uniqueness reads, the deactivate-guard probe
(count_references — non-terminal enrollments + any group), and the
zero-translation mapper (school_id == tenant_id on every write).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.domains.shared.exceptions import ConflictError
from app.domains.subject.entities.subject import Subject
from app.infrastructure.persistence.subject.subject_repository import (
    SqlAlchemySubjectRepository,
)


class TestRepositoryReads:
    def test_add_and_get_roundtrip(self, session, seed) -> None:
        subject = seed(code="MATH", name="Mathematics")
        assert subject is not None
        assert subject.code == "MATH"
        assert subject.is_active is True
        assert subject.version == 1
        assert subject.tenant_id == "school-1"

    def test_row_writes_both_tenant_columns(self, session, seed) -> None:
        subject = seed()
        row = session.execute(
            text(
                "SELECT school_id, tenant_id, version FROM subjects "
                "WHERE id = :id"
            ),
            {"id": str(subject.id)},
        ).mappings().one()
        # ADR-027 zero-translation mirror — school_id IS tenant_id.
        assert row["school_id"] == "school-1"
        assert row["tenant_id"] == "school-1"
        assert row["version"] == 1

    def test_find_by_code_and_name(self, session, seed) -> None:
        seed(code="MATH", name="Mathematics")
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.find_by_code("school-1", "MATH") is not None
        assert repo.find_by_name("school-1", "Mathematics") is not None
        assert repo.find_by_code("school-1", "PHY") is None
        assert repo.find_by_code("school-2", "MATH") is None

    def test_list_by_tenant_isolates(self, session, seed) -> None:
        seed(code="MATH", name="Mathematics")
        seed(tenant_id="school-2", code="PHY", name="Physics")
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        codes = {s.code for s in repo.list_by_tenant("school-1")}
        assert codes == {"MATH"}
        codes_b = {s.code for s in repo.list_by_tenant("school-2")}
        assert codes_b == {"PHY"}

    def test_tenant_scoped_get_never_leaks(self, session, seed) -> None:
        subject = seed()
        repo_a = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        repo_b = SqlAlchemySubjectRepository(session, tenant_id="school-2")
        assert repo_a.get_by_id(subject.id) is not None
        assert repo_b.get_by_id(subject.id) is None


class TestOptimisticLocking:
    def test_stale_update_raises_conflict(self, session, seed) -> None:
        subject = seed()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        # Simulate a concurrent modification: bump version behind the
        # aggregate's back.
        session.execute(
            text("UPDATE subjects SET version = 99 WHERE id = :id"),
            {"id": str(subject.id)},
        )
        session.commit()
        subject.update(name="Renamed")
        with pytest.raises(ConflictError):
            repo.update(subject)

    def test_successful_update_advances_base_version(
        self, session, seed
    ) -> None:
        subject = seed()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        subject.update(name="Applied Mathematics")
        repo.update(subject)
        session.commit()
        reloaded = repo.get_by_id(subject.id)
        assert reloaded.name == "Applied Mathematics"
        assert reloaded.version == 2
        # Second update on the reloaded aggregate works (base advanced).
        reloaded.update(display_order=5)
        repo.update(reloaded)
        session.commit()
        final = repo.get_by_id(subject.id)
        assert final.display_order == 5
        assert final.version == 3


class TestUnscopedWritesRefused:
    def test_add_requires_tenant(self, session) -> None:
        repo = SqlAlchemySubjectRepository(session)
        subject = Subject.create(
            tenant_id="school-1", code="MATH", name="Mathematics"
        )
        with pytest.raises(ValueError):
            repo.add(subject)

    def test_update_requires_tenant(self, session, seed) -> None:
        subject = seed()
        repo = SqlAlchemySubjectRepository(session)
        with pytest.raises(ValueError):
            repo.update(subject)


class TestDeactivateGuardProbe:
    def test_no_references_allows_deactivate(self, session, seed) -> None:
        subject = seed()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(subject.id)) == 0

    def test_non_terminal_enrollment_counts(self, session, seed) -> None:
        subject = seed()
        session.execute(
            text(
                "INSERT INTO enrollments (id, school_id, tenant_id, "
                "student_id, subject_id, program_id, level_id, level_code, "
                "level_name, status, version, created_at, updated_at) "
                "VALUES (:id, 'school-1', 'school-1', 'stu-1', :sid, "
                "'prog-1', 'lvl-1', 'L1', 'Level One', 'ACTIVE', 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"id": "enr-live", "sid": str(subject.id)},
        )
        session.commit()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(subject.id)) == 1

    def test_terminal_enrollment_does_not_count(
        self, session, seed
    ) -> None:
        subject = seed()
        session.execute(
            text(
                "INSERT INTO enrollments (id, school_id, tenant_id, "
                "student_id, subject_id, program_id, level_id, level_code, "
                "level_name, status, version, created_at, updated_at) "
                "VALUES (:id, 'school-1', 'school-1', 'stu-1', :sid, "
                "'prog-1', 'lvl-1', 'L1', 'Level One', 'COMPLETED', 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"id": "enr-done", "sid": str(subject.id)},
        )
        session.commit()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(subject.id)) == 0

    def test_any_group_counts(self, session, seed) -> None:
        subject = seed()
        session.execute(
            text(
                "INSERT INTO groups (id, school_id, tenant_id, code, name, "
                "subject_id, program_id, level_id, min_capacity, "
                "max_capacity, status, is_active, version, created_at, "
                "updated_at) VALUES (:id, 'school-1', 'school-1', 'G-1', "
                "'Alpha', :sid, 'prog-1', 'lvl-1', 1, 10, 'PLANNING', 1, 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"id": "grp-1", "sid": str(subject.id)},
        )
        session.commit()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(subject.id)) == 1

    def test_other_tenant_references_do_not_count(
        self, session, seed
    ) -> None:
        subject = seed()
        session.execute(
            text(
                "INSERT INTO groups (id, school_id, tenant_id, code, name, "
                "subject_id, program_id, level_id, min_capacity, "
                "max_capacity, status, is_active, version, created_at, "
                "updated_at) VALUES (:id, 'school-2', 'school-2', 'G-2', "
                "'Beta', :sid, 'prog-1', 'lvl-1', 1, 10, 'PLANNING', 1, 1, "
                "'2026-01-01', '2026-01-01')"
            ),
            {"id": "grp-2", "sid": str(subject.id)},
        )
        session.commit()
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(subject.id)) == 0

class TestCanonicalToken:
    """RATIFIED canonical Group-code Subject token (2026-08-19) — a
    system-managed field distinct from ``code``/``name``; updating
    code/name must never change it, and unratified Subjects default to
    unresolved (NULL)."""

    def test_token_roundtrip_and_update_preserves(self, session) -> None:
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        subject = Subject.create(
            tenant_id="school-1", code="Eng", name="English", token="EN",
        )
        repo.add(subject)
        session.commit()

        loaded = repo.get_by_id(subject.id)
        assert loaded is not None
        assert loaded.token == "EN"

        loaded.update(code="EG1", name="English Advanced")
        repo.update(loaded)
        session.commit()

        refreshed = repo.get_by_id(subject.id)
        assert refreshed is not None
        assert refreshed.code == "EG1"
        assert refreshed.name == "English Advanced"
        assert refreshed.token == "EN"

    def test_token_defaults_to_unresolved(self, session) -> None:
        repo = SqlAlchemySubjectRepository(session, tenant_id="school-1")
        subject = Subject.create(
            tenant_id="school-1", code="MATH", name="Mathematics",
        )
        repo.add(subject)
        session.commit()
        loaded = repo.get_by_id(subject.id)
        assert loaded is not None
        assert loaded.token is None
