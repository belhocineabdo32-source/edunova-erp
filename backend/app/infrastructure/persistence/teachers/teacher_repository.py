from __future__ import annotations

from sqlalchemy import func, insert, or_, select, update
from sqlalchemy.orm import Session

from app.domains.shared.exceptions import ConflictError
from app.domains.teachers.entities.teacher import Teacher
from app.domains.teachers.identifiers import TeacherId
from app.domains.teachers.repositories import TeacherRepository
from app.infrastructure.persistence.teachers.teacher_mapper import (
    row_to_teacher,
    teacher_to_row,
)
from app.infrastructure.persistence.teachers.teacher_tables import (
    teachers_table,
)


class SqlAlchemyTeacherRepository(TeacherRepository):
    """Tenant-scoped Teacher repository (ADR-041 §8, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``);
      unscoped writes refused (ADR-028 §9)
    - optimistic locking: UPDATE ... WHERE version = base ->
      ConflictError (P4 — the ``version`` column is additive,
      ADR-041 §8)
    - commit-free: no commit/rollback here — UoW owns transactions
    - tenant derivation: the additive ``tenant_id`` IS the tenant
      carrier (the legacy table has no ``school_id``; backfilled from
      ``users.school_id`` via the ``user_id`` join — ADR-041 §8)
    - uniqueness: ``find_by_employee_code`` (application layer 409)
      AND the pre-existing live PG unique ``ix_teachers_employee_code``
      (dual enforcement, DB half pre-solved)
    - single writer: Teachers only writes ``teachers`` — Identity
      writes identity tables, the legacy ``users`` anchor row is
      written by the provisioning adapter at the API boundary
      (RT-4/RT-6 — single-writer mapping)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(teachers_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: TeacherId) -> Teacher | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(teachers_table).where(
                        teachers_table.c.id == str(id)
                    )
                )
            )
            .mappings()
            .first()
        )
        return row_to_teacher(row) if row is not None else None

    def exists_by_id(self, id: TeacherId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(
        self,
        tenant_id: str,
        *,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
    ) -> tuple[list[Teacher], int]:
        filters = [teachers_table.c.tenant_id == tenant_id]
        if search:
            filters.append(
                or_(
                    teachers_table.c.employee_code.ilike(
                        f"%{search}%"
                    ),
                    teachers_table.c.email.ilike(f"%{search}%"),
                )
            )
        total = self._session.execute(
            select(func.count()).select_from(teachers_table).where(*filters)
        ).scalar_one()
        rows = (
            self._session.execute(
                select(teachers_table)
                .where(*filters)
                .order_by(teachers_table.c.employee_code)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .mappings()
            .all()
        )
        return [row_to_teacher(r) for r in rows], int(total)

    def find_by_employee_code(
        self, tenant_id: str, employee_code: str
    ) -> Teacher | None:
        row = (
            self._session.execute(
                select(teachers_table)
                .where(teachers_table.c.tenant_id == tenant_id)
                .where(teachers_table.c.employee_code == employee_code)
            )
            .mappings()
            .first()
        )
        return row_to_teacher(row) if row is not None else None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, entity: Teacher) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(teachers_table).values(**teacher_to_row(entity))
        )

    def update(self, entity: Teacher) -> None:
        """Version-guarded aggregate UPDATE (P4)."""
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = entity._base_version
        result = self._session.execute(
            self._scoped(
                update(teachers_table)
                .where(teachers_table.c.id == str(entity.id))
                .where(teachers_table.c.version == expected_version)
            ).values(**teacher_to_row(entity))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Teacher",
                detail=(
                    f"Teacher {entity.id} was modified by another "
                    "transaction"
                ),
            )
        entity._base_version = entity.version
