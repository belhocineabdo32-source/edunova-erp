from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.program.entities.program import Program
from app.domains.program.repositories import ProgramRepository
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import ProgramId
from app.infrastructure.persistence.program.program_mapper import (
    program_to_row,
    row_to_program,
)
from app.infrastructure.persistence.program.program_table import program_table

# Reference tables whose rows freeze `programs.id` identity (ADR-031 R-3/R-6;
# BCMP-004 Discovery D2): deletion of a referenced program → ConflictError →
# 409. ``lessons`` references programs only via denormalized strings
# (program_code) — NOT part of the id-based guard per the ratified inventory.
# ADR-044 Phase 1 (Q2): levels now reference curricula, not programs — a
# program with a curriculum cannot be deleted (Program → Curriculum → Level).
REFERENCE_TABLES = (
    "curricula",
    "enrollments",
    "groups",
)
_REFERENCE_COLUMN = {
    "curricula": "program_id",
    "enrollments": "program_id",
    "groups": "program_id",
}


class SqlAlchemyProgramRepository(ProgramRepository):
    """Tenant-scoped Program repository (ADR-031 §4/§5, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused
    - optimistic locking: UPDATE ... WHERE version = base → ConflictError (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - ``remove()`` guards the frozen identity (R-3): referenced programs
      cannot be deleted (409)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(program_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: ProgramId) -> Program | None:
        row = self._session.execute(
            self._scoped(
                select(program_table).where(program_table.c.id == str(id))
            )
        ).mappings().first()
        return row_to_program(row) if row else None

    def exists_by_id(self, id: ProgramId) -> bool:
        return self.get_by_id(id) is not None

    def list_all(self) -> list[Program]:
        if self._tenant_id is None:
            raise ValueError("list_all() requires a tenant_id")
        return self.list_by_tenant(self._tenant_id)

    def list_by_tenant(self, tenant_id: str) -> list[Program]:
        rows = self._session.execute(
            select(program_table)
            .where(program_table.c.tenant_id == tenant_id)
            .order_by(program_table.c.name)
        ).mappings().all()
        return [row_to_program(r) for r in rows]

    def get_by_code(self, tenant_id: str, code: str) -> Program | None:
        row = self._session.execute(
            select(program_table).where(
                program_table.c.tenant_id == tenant_id,
                program_table.c.code == code,
            )
        ).mappings().first()
        return row_to_program(row) if row else None

    def exists_code(self, tenant_id: str, code: str) -> bool:
        return self.get_by_code(tenant_id, code) is not None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, program: Program) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(program_table).values(
                **program_to_row(program, tenant_id=self._tenant_id)
            )
        )

    def update(self, program: Program) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = program._base_version
        result = self._session.execute(
            self._scoped(
                update(program_table)
                .where(program_table.c.id == str(program.id))
                .where(program_table.c.version == expected_version)
            ).values(**program_to_row(program, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Program",
                detail=f"Program {program.id} was modified by another transaction",
            )
        program._base_version = program.version

    def remove(self, program: Program) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._assert_not_referenced(program.id)
        self._session.execute(
            self._scoped(
                delete(program_table).where(program_table.c.id == str(program.id))
            )
        )

    def _assert_not_referenced(self, program_id: ProgramId) -> None:
        """Frozen identity guard (ADR-031 R-3): any consumer row referencing
        this program blocks deletion (409)."""
        from sqlalchemy import text

        for table_name in REFERENCE_TABLES:
            column_name = _REFERENCE_COLUMN[table_name]
            count = self._session.execute(
                text(
                    f"SELECT COUNT(*) FROM {table_name} "
                    f"WHERE {column_name} = :pid"
                ),
                {"pid": str(program_id)},
            ).scalar()
            if count:
                raise ConflictError(
                    entity_type="Program",
                    detail=(
                        f"Program {program_id} is referenced by {count} row(s) "
                        f"in `{table_name}` — identity frozen (ADR-031 R-6); "
                        "deletion refused"
                    ),
                )