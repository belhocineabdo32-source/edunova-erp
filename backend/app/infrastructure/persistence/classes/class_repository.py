from __future__ import annotations

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.classes.entities.classes import Class
from app.domains.classes.identifiers import ClassId
from app.domains.classes.repositories import ClassRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.academic_year.academic_year_tables import (
    academic_years_table,
)
from app.infrastructure.persistence.classes.class_mapper import (
    class_to_row,
    row_to_class,
)
from app.infrastructure.persistence.classes.class_tables import (
    classes_table,
)
from app.infrastructure.persistence.program.program_table import (
    program_table,
)

# Identity-anchor reference tables (ADR-039 §8/R-9 — read-only count
# probes): the parity probes check Program / Academic Year existence in
# the SAME tenant WITHOUT writing them (single-writer discipline;
# Program and Academic Years BCs own their tables). The Program core
# table (``program_table``) and the Academic Years core table
# (``academic_years_table``) mirror the modernized shapes (both carry
# ``tenant_id`` — BCMP-004/011 additive).

# Class close-guard registry (ADR-039 R-1/§8 — STRUCTURAL): the live
# schema carries 0 tables with a ``class_id`` column (E-2/E-10), so the
# registry is EMPTY today; any future consumer is only legal via a
# ratified ADR (Constitution §2.3) that extends this list. ``count
# _references`` sums over the (empty) registry.


class SqlAlchemyClassRepository(ClassRepository):
    """Tenant-scoped Class repository (ADR-039 §8, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base -> ConflictError
      (P4 — the ``version`` column is additive, ADR-039 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - parity probes (``program_exists`` / ``academic_year_exists``):
      same-tenant COUNT over the identity-anchor tables -> the
      application layer maps a miss to 404 (R-02/R-03; cross-tenant
      anchor -> 404/403, no disclosure)
    - delete-guard (``count_references``): structural probe over the
      EMPTY registry (E-2/E-10) -> always 0 today; future consumer
      tables are added only via a ratified ADR
    - uniqueness: ``find_by_code`` (application layer 409) AND the
      pre-existing live PG unique ``uq_class_code_per_school`` (R-01 —
      dual enforcement, DB half pre-solved)
    - single writer: Classes only writes ``classes`` — the legacy
      ``school_id`` column is written from the aggregate tenant (ADR-027
      mirror — no drift; BCMP-004/008/009/010/011 precedent)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(classes_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: ClassId) -> Class | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(classes_table).where(
                        classes_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_class(row) if row is not None else None

    def exists_by_id(self, id: ClassId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[Class]:
        rows = (
            self._session.execute(
                select(classes_table)
                .where(classes_table.c.tenant_id == tenant_id)
                .order_by(
                    classes_table.c.display_order,
                    classes_table.c.created_at.desc(),
                )
            )
            .mappings()
            .all()
        )
        return [row_to_class(r) for r in rows]

    def find_by_code(self, tenant_id: str, code: str) -> Class | None:
        row = (
            self._session.execute(
                select(classes_table)
                .where(classes_table.c.tenant_id == tenant_id)
                .where(classes_table.c.code == code)
            )
            .mappings()
            .first()
        )
        return row_to_class(row) if row is not None else None

    # ---- parent parity probes (R-02/R-03 — read-only, 404 contract) ------

    def program_exists(self, tenant_id: str, program_id: str) -> bool:
        return (
            self._session.execute(
                select(program_table.c.id)
                .where(program_table.c.tenant_id == tenant_id)
                .where(program_table.c.id == program_id)
                .limit(1)
            ).first()
            is not None
        )

    def academic_year_exists(
        self, tenant_id: str, academic_year_id: str
    ) -> bool:
        return (
            self._session.execute(
                select(academic_years_table.c.id)
                .where(academic_years_table.c.tenant_id == tenant_id)
                .where(academic_years_table.c.id == academic_year_id)
                .limit(1)
            ).first()
            is not None
        )

    # ---- delete-guard (structural — registry empty, E-2/E-10) ------------

    def count_references(self, tenant_id: str, class_id: str) -> int:
        """ADR-039 R-1 — delete-guard probe over the STRUCTURAL
        registry. Schema-wide verification (E-2/E-10): 0 tables carry a
        ``class_id`` column, so the registry is empty and this returns
        0 always today. A future consumer is only legal via a ratified
        ADR (Constitution §2.3) which adds its table to this probe."""
        del tenant_id, class_id  # future-registry extension point
        return 0

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, entity: Class) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(classes_table).values(
                **class_to_row(entity, tenant_id=self._tenant_id)
            )
        )

    def update(self, entity: Class) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = entity._base_version
        result = self._session.execute(
            self._scoped(
                update(classes_table)
                .where(classes_table.c.id == str(entity.id))
                .where(classes_table.c.version == expected_version)
            ).values(
                **class_to_row(entity, tenant_id=self._tenant_id)
            )
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Class",
                detail=(
                    f"Class {entity.id} was modified by another "
                    "transaction"
                ),
            )
        entity._base_version = entity.version