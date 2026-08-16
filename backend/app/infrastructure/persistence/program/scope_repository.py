from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.program.entities.scope import Scope
from app.domains.program.identifiers import ScopeId
from app.domains.program.repositories import ScopeRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.program.scope_mapper import (
    row_to_scope,
    scope_to_row,
)
from app.infrastructure.persistence.program.scope_table import scope_table


class SqlAlchemyScopeRepository(ScopeRepository):
    """Tenant-scoped Scope repository (ADR-044 Phase 1 Q3). Scopes have no
    children — no reference gate on delete."""

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(scope_table.c.tenant_id == self._tenant_id)
        return query

    def tenant_scope_required(self) -> str:
        """Parent-filtered listings need a tenant (ADR-028 §9)."""
        if self._tenant_id is None:
            raise ValueError("tenant-scoped query requires a tenant_id")
        return self._tenant_id

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: ScopeId) -> Scope | None:
        row = self._session.execute(
            self._scoped(
                select(scope_table).where(scope_table.c.id == str(id))
            )
        ).mappings().first()
        return row_to_scope(row) if row else None

    def exists_by_id(self, id: ScopeId) -> bool:
        return self.get_by_id(id) is not None

    def list_all(self) -> list[Scope]:
        if self._tenant_id is None:
            raise ValueError("list_all() requires a tenant_id")
        return self.list_by_tenant(self._tenant_id)

    def list_by_tenant(self, tenant_id: str) -> list[Scope]:
        rows = self._session.execute(
            select(scope_table)
            .where(scope_table.c.tenant_id == tenant_id)
            .order_by(scope_table.c.display_order, scope_table.c.name)
        ).mappings().all()
        return [row_to_scope(r) for r in rows]

    def list_by_level(self, tenant_id: str, level_id: str) -> list[Scope]:
        rows = self._session.execute(
            select(scope_table)
            .where(
                scope_table.c.tenant_id == tenant_id,
                scope_table.c.level_id == level_id,
            )
            .order_by(scope_table.c.display_order, scope_table.c.name)
        ).mappings().all()
        return [row_to_scope(r) for r in rows]

    def get_by_code(self, level_id: str, code: str) -> Scope | None:
        query = select(scope_table).where(
            scope_table.c.level_id == level_id,
            scope_table.c.code == code,
        )
        if self._tenant_id is not None:
            query = query.where(scope_table.c.tenant_id == self._tenant_id)
        row = self._session.execute(query).mappings().first()
        return row_to_scope(row) if row else None

    def exists_code(self, level_id: str, code: str) -> bool:
        return self.get_by_code(level_id, code) is not None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, scope: Scope) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(scope_table).values(
                **scope_to_row(scope, tenant_id=self._tenant_id)
            )
        )

    def update(self, scope: Scope) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = scope._base_version
        result = self._session.execute(
            self._scoped(
                update(scope_table)
                .where(scope_table.c.id == str(scope.id))
                .where(scope_table.c.version == expected_version)
            ).values(**scope_to_row(scope, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Scope",
                detail=(
                    f"Scope {scope.id} was modified by another transaction"
                ),
            )
        scope._base_version = scope.version

    def remove(self, scope: Scope) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            self._scoped(
                delete(scope_table).where(scope_table.c.id == str(scope.id))
            )
        )
