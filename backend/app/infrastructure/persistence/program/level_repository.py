from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.program.entities.level import Level
from app.domains.program.identifiers import LevelId
from app.domains.program.repositories import LevelRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.level_mapper import (
    level_to_row,
    row_to_level,
)
from app.infrastructure.persistence.program.level_table import level_table

# Reference tables whose rows freeze ``levels.id`` identity (ADR-031 R-3;
# BCMP-004 Discovery D2): deletion of a referenced level → ConflictError →
# 409. Unchanged by ADR-044 Phase 1.
REFERENCE_TABLES = (
    "enrollments",
    "groups",
)
_REFERENCE_COLUMN = {
    "enrollments": "level_id",
    "groups": "level_id",
}


class SqlAlchemyLevelRepository(LevelRepository):
    """Tenant-scoped Level repository (ADR-044 Phase 1 Q2 — Curriculum is
    the authoritative parent; ADR-031 §4.3/§5 P3/P4 patterns preserved)."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(level_table.c.tenant_id == self._tenant_id)
        return query

    def tenant_scope_required(self) -> str:
        """Parent-filtered listings need a tenant (ADR-028 §9)."""
        if self._tenant_id is None:
            raise ValueError("tenant-scoped query requires a tenant_id")
        return self._tenant_id

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: LevelId) -> Level | None:
        row = self._session.execute(
            self._scoped(
                select(level_table).where(level_table.c.id == str(id))
            )
        ).mappings().first()
        return row_to_level(row) if row else None

    def exists_by_id(self, id: LevelId) -> bool:
        return self.get_by_id(id) is not None

    def list_all(self) -> list[Level]:
        if self._tenant_id is None:
            raise ValueError("list_all() requires a tenant_id")
        return self.list_by_tenant(self._tenant_id)

    def list_by_tenant(self, tenant_id: str) -> list[Level]:
        rows = self._session.execute(
            select(level_table)
            .where(level_table.c.tenant_id == tenant_id)
            .order_by(level_table.c.display_order, level_table.c.name)
        ).mappings().all()
        return [row_to_level(r) for r in rows]

    def list_by_curriculum(
        self, tenant_id: str, curriculum_id: str,
    ) -> list[Level]:
        rows = self._session.execute(
            select(level_table)
            .where(
                level_table.c.tenant_id == tenant_id,
                level_table.c.curriculum_id == curriculum_id,
            )
            .order_by(level_table.c.display_order, level_table.c.name)
        ).mappings().all()
        return [row_to_level(r) for r in rows]

    def get_by_code(self, curriculum_id: str, code: str) -> Level | None:
        query = select(level_table).where(
            level_table.c.curriculum_id == curriculum_id,
            level_table.c.code == code,
        )
        # also scope by tenant when the repository is tenant-bound
        if self._tenant_id is not None:
            query = query.where(level_table.c.tenant_id == self._tenant_id)
        row = self._session.execute(query).mappings().first()
        return row_to_level(row) if row else None

    def exists_code(self, curriculum_id: str, code: str) -> bool:
        return self.get_by_code(curriculum_id, code) is not None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, level: Level) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(level_table).values(
                **level_to_row(level, tenant_id=self._tenant_id)
            )
        )

    def update(self, level: Level) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = level._base_version
        result = self._session.execute(
            self._scoped(
                update(level_table)
                .where(level_table.c.id == str(level.id))
                .where(level_table.c.version == expected_version)
            ).values(**level_to_row(level, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Level",
                detail=f"Level {level.id} was modified by another transaction",
            )
        level._base_version = level.version

    def remove(self, level: Level) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._assert_not_referenced(level.id)
        self._session.execute(
            self._scoped(
                delete(level_table).where(level_table.c.id == str(level.id))
            )
        )

    def _assert_not_referenced(self, level_id: LevelId) -> None:
        """Frozen identity guard (ADR-031 R-3): any consumer row referencing
        this level blocks deletion (409)."""
        from sqlalchemy import text

        for table_name in REFERENCE_TABLES:
            column_name = _REFERENCE_COLUMN[table_name]
            count = self._session.execute(
                text(
                    f"SELECT COUNT(*) FROM {table_name} "
                    f"WHERE {column_name} = :lid"
                ),
                {"lid": str(level_id)},
            ).scalar()
            if count:
                raise ConflictError(
                    entity_type="Level",
                    detail=(
                        f"Level {level_id} is referenced by {count} row(s) in "
                        f"`{table_name}` — identity frozen (ADR-031 R-6); "
                        "deletion refused"
                    ),
                )
