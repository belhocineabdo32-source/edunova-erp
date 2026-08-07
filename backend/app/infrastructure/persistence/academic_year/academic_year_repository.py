from __future__ import annotations

from datetime import date

from sqlalchemy import and_, func, insert, select, update
from sqlalchemy.orm import Session

from app.domains.academic_year.entities.academic_year import AcademicYear
from app.domains.academic_year.identifiers import AcademicYearId
from app.domains.academic_year.repositories import AcademicYearRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.academic_year.academic_year_mapper import (
    academic_year_to_row,
    row_to_academic_year,
)
from app.infrastructure.persistence.academic_year.academic_year_tables import (
    academic_years_table,
)
from app.models.class_model import Class

# Certified-consumer / legacy-consumer reference tables (ADR-038 §6 —
# read-only probe): the deactivate-guard counts live references from the
# legacy Classes BC (its only FK child) WITHOUT writing it
# (single-writer discipline; Classes owns classes; Academic Years never
# writes it). ``classes`` is a hardened-legacy table with no
# ``tenant_id`` — the probe scopes by ``school_id`` (school_id IS
# tenant_id, ADR-027 mirror — the frozen legacy ClassRepository reader
# precedent).


class SqlAlchemyAcademicYearRepository(AcademicYearRepository):
    """Tenant-scoped AcademicYear repository (ADR-038 §8, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4 — the ``version`` column is additive, ADR-038 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - deactivate-guard (``count_references``): raw COUNT probe over the
      legacy Classes consumer — ANY tenant-scoped Class row referencing
      the year (ADR-038 R-3)
    - uniqueness/overlap probes: ``find_by_name`` (application layer 409,
      dual-enforced by the live PG unique ``uq_school_academic_year``,
      R-2) + ``find_overlapping`` (date-range intersection — app-level
      guarantee, PG cannot express range exclusion — recorded non-goal)
    - single writer: Academic Years only writes ``academic_years`` — the
      legacy ``school_id`` column is written from the aggregate tenant
      (ADR-027 mirror — no drift; BCMP-004/008/009/010 precedent)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                academic_years_table.c.tenant_id == self._tenant_id
            )
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: AcademicYearId) -> AcademicYear | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(academic_years_table).where(
                        academic_years_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_academic_year(row) if row is not None else None

    def exists_by_id(self, id: AcademicYearId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[AcademicYear]:
        rows = (
            self._session.execute(
                select(academic_years_table)
                .where(academic_years_table.c.tenant_id == tenant_id)
                .order_by(academic_years_table.c.start_date.desc())
            )
            .mappings()
            .all()
        )
        return [row_to_academic_year(r) for r in rows]

    def get_current(self, tenant_id: str) -> AcademicYear | None:
        row = (
            self._session.execute(
                select(academic_years_table)
                .where(academic_years_table.c.tenant_id == tenant_id)
                .where(academic_years_table.c.is_current.is_(True))
            )
            .mappings()
            .first()
        )
        return row_to_academic_year(row) if row is not None else None

    def find_by_name(
        self, tenant_id: str, name: str
    ) -> AcademicYear | None:
        row = (
            self._session.execute(
                select(academic_years_table)
                .where(academic_years_table.c.tenant_id == tenant_id)
                .where(academic_years_table.c.name == name)
            )
            .mappings()
            .first()
        )
        return row_to_academic_year(row) if row is not None else None

    def find_overlapping(
        self,
        tenant_id: str,
        start_date: date,
        end_date: date,
        exclude_id: AcademicYearId | None = None,
    ) -> AcademicYear | None:
        """Date-range intersection (legacy ``find_overlapping`` parity —
        app-level guarantee; PG cannot express range exclusion, ADR-038
        §13 non-goal)."""
        stmt = select(academic_years_table).where(
            academic_years_table.c.tenant_id == tenant_id,
            and_(
                academic_years_table.c.start_date <= end_date,
                academic_years_table.c.end_date >= start_date,
            ),
        )
        if exclude_id is not None:
            stmt = stmt.where(
                academic_years_table.c.id != str(exclude_id)
            )
        row = (
            self._session.execute(stmt).mappings().first()
        )
        return row_to_academic_year(row) if row is not None else None

    def count_references(
        self, tenant_id: str, academic_year_id: str
    ) -> int:
        """ADR-038 R-3 — deactivate-guard probe: live references from
        the legacy Classes consumer (read-only, reference-anchor
        contract). ANY tenant-scoped Class row referencing the year.
        The legacy ``classes`` table has no ``tenant_id`` — scoped by
        ``school_id`` (== tenant_id, ADR-027)."""

        class_count = (
            self._session.execute(
                select(func.count())
                .select_from(Class.__table__)
                .where(Class.__table__.c.school_id == tenant_id)
                .where(
                    Class.__table__.c.academic_year_id == academic_year_id
                )
            ).scalar_one()
        )
        return int(class_count)

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, year: AcademicYear) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(academic_years_table).values(
                **academic_year_to_row(year, tenant_id=self._tenant_id)
            )
        )

    def update(self, year: AcademicYear) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = year._base_version
        result = self._session.execute(
            self._scoped(
                update(academic_years_table)
                .where(academic_years_table.c.id == str(year.id))
                .where(academic_years_table.c.version == expected_version)
            ).values(
                **academic_year_to_row(year, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="AcademicYear",
                detail=(
                    f"Academic year {year.id} was modified by another "
                    "transaction"
                ),
            )
        year._base_version = year.version