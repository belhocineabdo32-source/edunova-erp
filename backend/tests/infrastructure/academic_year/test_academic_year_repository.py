"""BCMP-011 (Academic Years BC) — infrastructure tests (ADR-038 §8).

Covers: the additive core-table schema (tenant_id + version + the
pre-existing inlined unique ``uq_school_academic_year`` — R-5/R-2),
the tenant-scoped repository (reads/writes filtered by tenant; unscoped
writes refused — ADR-028 §9/P3), optimistic locking (stale UPDATE ->
ConflictError, P4), the name-uniqueness probe (R-2), the overlap
probe, the current-year probe, the close-guard probe
(``count_references`` — ANY tenant-scoped Class row referencing the
year, ADR-038 R-3; the legacy ``classes`` table has no ``tenant_id`` —
the probe scopes by ``school_id``, ADR-027), and the zero-translation
mapper (``school_id`` == ``tenant_id`` mirror on every write —
single-writer, no drift).
"""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.domains.academic_year.entities.academic_year import (
    AcademicYear,
    AcademicYearStatus,
)
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.academic_year.academic_year_repository import (
    SqlAlchemyAcademicYearRepository,
)

D = date


def _make(**kw) -> AcademicYear:
    return AcademicYear.create(
        tenant_id=kw.pop("tenant_id", "school-1"),
        name=kw.pop("name", "2025-2026"),
        start_date=kw.pop("start_date", D(2025, 9, 1)),
        end_date=kw.pop("end_date", D(2026, 6, 30)),
        **kw,
    )


@pytest.fixture
def seed(session):
    def _seed(**kw) -> AcademicYear:
        year = _make(**kw)
        repo = SqlAlchemyAcademicYearRepository(
            session, tenant_id=year.tenant_id
        )
        repo.add(year)
        session.commit()
        # Re-read so the aggregate carries the row's version as its
        # base version (optimistic-locking parity with the live
        # read-path; fresh aggregates have base_version=0).
        return repo.get_by_id(year.id)

    return _seed


class TestBasicCrud:
    def test_add_and_get_roundtrip(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        row = repo.get_by_id(year.id)
        assert row is not None
        assert row.name == "2025-2026"
        assert row.start_date == D(2025, 9, 1)
        assert row.end_date == D(2026, 6, 30)
        assert row.tenant_id == "school-1"
        assert row.status is AcademicYearStatus.PLANNED
        assert row.version == 1

    def test_exists_by_id(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.exists_by_id(year.id) is True
        assert (
            repo.exists_by_id(AcademicYearId("year-missing")) is False
        )

    def test_mapper_writes_school_id_mirror(self, session, seed) -> None:
        year = seed()
        school_id = session.execute(
            text("SELECT school_id FROM academic_years WHERE id = :id"),
            {"id": str(year.id)},
        ).scalar_one()
        assert school_id == "school-1"

    def test_update_roundtrip(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        year.update(name="2025-2026 v2")
        repo.update(year)
        session.commit()
        row = repo.get_by_id(year.id)
        assert row.name == "2025-2026 v2"
        assert row.version == 2


class TestUniquenessInvariant:
    def test_duplicate_name_raises_integrity(self, session, seed) -> None:
        seed(name="2025-2026")
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        dup = _make(name="2025-2026")
        with pytest.raises(IntegrityError):
            repo.add(dup)
            session.commit()

    def test_same_name_other_tenant_allowed(self, session, seed) -> None:
        seed(name="2025-2026")
        seed(tenant_id="school-2", name="2025-2026")
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.find_by_name("school-1", "2025-2026") is not None

    def test_find_by_name_isolates_tenant(self, session, seed) -> None:
        seed(name="2025-2026")
        seed(tenant_id="school-2", name="2030-2031")
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.find_by_name("school-1", "2030-2031") is None
        assert repo.find_by_name("school-2", "2030-2031") is not None


class TestDateOverlapProbe:
    def test_find_overlapping(self, session, seed) -> None:
        seed()  # 2025-09-01 .. 2026-06-30
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        hit = repo.find_overlapping(
            "school-1", D(2026, 6, 1), D(2027, 6, 30)
        )
        assert hit is not None
        miss = repo.find_overlapping(
            "school-1", D(2026, 7, 1), D(2027, 6, 30)
        )
        assert miss is None

    def test_find_overlapping_excludes_self(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        hit = repo.find_overlapping(
            "school-1",
            D(2025, 9, 1),
            D(2026, 6, 30),
            exclude_id=year.id,
        )
        assert hit is None

    def test_find_overlapping_tenant_scoped(self, session, seed) -> None:
        seed(tenant_id="school-2", name="2026-2027",
             start_date=D(2026, 9, 1), end_date=D(2027, 6, 30))
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert (
            repo.find_overlapping("school-1", D(2026, 9, 1), D(2027, 6, 30))
            is None
        )


class TestCurrentProbe:
    def test_get_current(self, session, seed) -> None:
        seed(name="2024-2025")
        current = seed(name="2025-2026", is_current=True)
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        row = repo.get_current("school-1")
        assert row is not None and str(row.id) == str(current.id)
        assert repo.get_current("school-2") is None


class TestTenantScoping:
    def test_list_by_tenant_isolates(self, session, seed) -> None:
        seed(name="2025-2026")
        seed(tenant_id="school-2", name="2030-2031")
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        names = {y.name for y in repo.list_by_tenant("school-1")}
        assert names == {"2025-2026"}
        names_b = {y.name for y in repo.list_by_tenant("school-2")}
        assert names_b == {"2030-2031"}

    def test_tenant_scoped_get_never_leaks(self, session, seed) -> None:
        year = seed()
        repo_a = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        repo_b = SqlAlchemyAcademicYearRepository(session, tenant_id="school-2")
        assert repo_a.get_by_id(year.id) is not None
        assert repo_b.get_by_id(year.id) is None


class TestOptimisticLocking:
    def test_stale_update_raises_conflict(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        session.execute(
            text("UPDATE academic_years SET version = 99 WHERE id = :id"),
            {"id": str(year.id)},
        )
        session.commit()
        year.update(name="stale")
        with pytest.raises(ConflictError):
            repo.update(year)

    def test_successful_update_advances_base_version(
        self, session, seed
    ) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        year.update(name="v2")
        repo.update(year)
        session.commit()
        reloaded = repo.get_by_id(year.id)
        assert reloaded.name == "v2"
        assert reloaded.version == 2
        reloaded.update(name="v3")
        repo.update(reloaded)
        session.commit()
        final = repo.get_by_id(year.id)
        assert final.name == "v3"
        assert final.version == 3


class TestUnscopedWritesRefused:
    def test_add_requires_tenant(self, session) -> None:
        repo = SqlAlchemyAcademicYearRepository(session)
        year = _make()
        with pytest.raises(ValueError):
            repo.add(year)

    def test_update_requires_tenant(self, session, seed) -> None:
        year = seed()
        repo = SqlAlchemyAcademicYearRepository(session)
        with pytest.raises(ValueError):
            repo.update(year)


_CLASS_INSERT = (
    "INSERT INTO classes (id, school_id, program_id, academic_year_id, "
    "code, name, capacity, display_order, is_active, created_at, "
    "updated_at) VALUES (:cid, 'school-1', 'prog-1', :yid, 'CLS-A', "
    "'Class A', 30, 1, 1, '2026-01-01', '2026-01-01')"
)


class TestClose_GuardProbe:
    def test_no_references_allows_deactivation(self, session, seed) -> None:
        year = seed(is_current=True)
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(year.id)) == 0

    def test_tenant_scoped_class_reference_counts(self, session, seed) -> None:
        year = seed(is_current=True)
        session.execute(
            text(_CLASS_INSERT),
            {"cid": "cls-1", "yid": str(year.id)},
        )
        session.commit()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(year.id)) == 1

    def test_other_tenant_class_reference_not_counted(
        self, session, seed
    ) -> None:
        year = seed(is_current=True)
        session.execute(
            text(
                _CLASS_INSERT.replace("'school-1'", "'school-2'")
            ),
            {"cid": "cls-2", "yid": str(year.id)},
        )
        session.commit()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        assert repo.count_references("school-1", str(year.id)) == 0

    def test_other_year_reference_not_counted(self, session, seed) -> None:
        year = seed(is_current=True)
        other = seed(name="2024-2025", start_date=D(2024, 9, 1),
                     end_date=D(2025, 6, 30))
        session.execute(
            text(_CLASS_INSERT),
            {"cid": "cls-3", "yid": str(other.id)},
        )
        session.commit()
        repo = SqlAlchemyAcademicYearRepository(session, tenant_id="school-1")
        # A class row in ANOTHER year never counts against this year.
        assert repo.count_references("school-1", str(year.id)) == 0