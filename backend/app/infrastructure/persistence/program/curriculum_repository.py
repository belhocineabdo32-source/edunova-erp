from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.program.entities.curriculum import Curriculum
from app.domains.program.identifiers import CurriculumId
from app.domains.program.repositories import CurriculumRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.curriculum_mapper import (
    curriculum_to_row,
    row_to_curriculum,
)
from app.infrastructure.persistence.program.curriculum_table import (
    curriculum_table,
)

# Reference tables whose rows freeze ``curricula.id`` identity (ADR-044
# Phase 1 Q1): deletion of a curriculum with levels → ConflictError → 409.
REFERENCE_TABLES = ("levels",)
_REFERENCE_COLUMN = {"levels": "curriculum_id"}


class SqlAlchemyCurriculumRepository(CurriculumRepository):
    """Tenant-scoped Curriculum repository (ADR-044 Phase 1 Q1)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(curriculum_table.c.tenant_id == self._tenant_id)
        return query

    def tenant_scope_required(self) -> str:
        """Parent-filtered listings need a tenant (ADR-028 §9)."""
        if self._tenant_id is None:
            raise ValueError("tenant-scoped query requires a tenant_id")
        return self._tenant_id

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: CurriculumId) -> Curriculum | None:
        row = self._session.execute(
            self._scoped(
                select(curriculum_table).where(curriculum_table.c.id == str(id))
            )
        ).mappings().first()
        return row_to_curriculum(row) if row else None

    def exists_by_id(self, id: CurriculumId) -> bool:
        return self.get_by_id(id) is not None

    def list_all(self) -> list[Curriculum]:
        if self._tenant_id is None:
            raise ValueError("list_all() requires a tenant_id")
        return self.list_by_tenant(self._tenant_id)

    def list_by_tenant(self, tenant_id: str) -> list[Curriculum]:
        rows = self._session.execute(
            select(curriculum_table)
            .where(curriculum_table.c.tenant_id == tenant_id)
            .order_by(
                curriculum_table.c.display_order, curriculum_table.c.name
            )
        ).mappings().all()
        return [row_to_curriculum(r) for r in rows]

    def list_by_program(
        self, tenant_id: str, program_id: str,
    ) -> list[Curriculum]:
        rows = self._session.execute(
            select(curriculum_table)
            .where(
                curriculum_table.c.tenant_id == tenant_id,
                curriculum_table.c.program_id == program_id,
            )
            .order_by(
                curriculum_table.c.display_order, curriculum_table.c.name
            )
        ).mappings().all()
        return [row_to_curriculum(r) for r in rows]

    def get_by_code(
        self, tenant_id: str, program_id: str, code: str,
    ) -> Curriculum | None:
        query = select(curriculum_table).where(
            curriculum_table.c.tenant_id == tenant_id,
            curriculum_table.c.program_id == program_id,
            curriculum_table.c.code == code,
        )
        row = self._session.execute(query).mappings().first()
        return row_to_curriculum(row) if row else None

    def exists_code(
        self, tenant_id: str, program_id: str, code: str,
    ) -> bool:
        return self.get_by_code(tenant_id, program_id, code) is not None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, curriculum: Curriculum) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(curriculum_table).values(
                **curriculum_to_row(curriculum, tenant_id=self._tenant_id)
            )
        )

    def update(self, curriculum: Curriculum) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = curriculum._base_version
        result = self._session.execute(
            self._scoped(
                update(curriculum_table)
                .where(curriculum_table.c.id == str(curriculum.id))
                .where(curriculum_table.c.version == expected_version)
            ).values(**curriculum_to_row(curriculum, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Curriculum",
                detail=(
                    f"Curriculum {curriculum.id} was modified by another "
                    "transaction"
                ),
            )
        curriculum._base_version = curriculum.version

    def remove(self, curriculum: Curriculum) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._assert_not_referenced(curriculum.id)
        self._session.execute(
            self._scoped(
                delete(curriculum_table).where(
                    curriculum_table.c.id == str(curriculum.id)
                )
            )
        )

    def _assert_not_referenced(self, curriculum_id: CurriculumId) -> None:
        """Frozen identity guard (ADR-044 Phase 1 Q1): any level referencing
        this curriculum blocks deletion (409)."""
        from sqlalchemy import text

        for table_name in REFERENCE_TABLES:
            column_name = _REFERENCE_COLUMN[table_name]
            count = self._session.execute(
                text(
                    f"SELECT COUNT(*) FROM {table_name} "
                    f"WHERE {column_name} = :cid"
                ),
                {"cid": str(curriculum_id)},
            ).scalar()
            if count:
                raise ConflictError(
                    entity_type="Curriculum",
                    detail=(
                        f"Curriculum {curriculum_id} is referenced by "
                        f"{count} row(s) in `{table_name}` — deletion refused"
                    ),
                )
