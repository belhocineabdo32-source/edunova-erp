from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.group.entities.group import Group
from app.domains.group.repositories import GroupRepository
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import GroupId
from app.infrastructure.persistence.group.group_mapper import (
    group_to_row,
    row_to_group,
)
from app.infrastructure.persistence.group.group_table import group_table

# Reference tables whose rows freeze `groups.id` identity (ADR-030 R-3/R-6;
# BCMP-003 Discovery D2): deletion of a referenced group → ConflictError → 409.
# ``enrollments`` references groups via ``current_group_id`` (legacy column).
REFERENCE_TABLES = (
    "enrollment_group_assignments",
    "lessons",
    "learning_sessions",
    "enrollments",
)
_REFERENCE_COLUMN = {
    "enrollments": "current_group_id",
}


class SqlAlchemyGroupRepository(GroupRepository):
    """Tenant-scoped Group repository (ADR-030 §4, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused
    - optimistic locking: UPDATE ... WHERE version = base → ConflictError (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - ``remove()`` guards the frozen identity (R-3): referenced groups cannot
      be deleted (409)
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(group_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: GroupId) -> Group | None:
        row = self._session.execute(
            self._scoped(
                select(group_table).where(group_table.c.id == str(id))
            )
        ).mappings().first()
        return row_to_group(row) if row else None

    def exists_by_id(self, id: GroupId) -> bool:
        return self.get_by_id(id) is not None

    def list_all(self) -> list[Group]:
        if self._tenant_id is None:
            raise ValueError("list_all() requires a tenant_id")
        return self.list_by_tenant(self._tenant_id)

    def list_by_tenant(self, tenant_id: str) -> list[Group]:
        rows = self._session.execute(
            select(group_table)
            .where(group_table.c.tenant_id == tenant_id)
            .order_by(group_table.c.name)
        ).mappings().all()
        return [row_to_group(r) for r in rows]

    def get_by_code(self, tenant_id: str, code: str) -> Group | None:
        row = self._session.execute(
            select(group_table).where(
                group_table.c.tenant_id == tenant_id,
                group_table.c.code == code,
            )
        ).mappings().first()
        return row_to_group(row) if row else None

    def exists_code(self, tenant_id: str, code: str) -> bool:
        return self.get_by_code(tenant_id, code) is not None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, group: Group) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(group_table).values(
                **group_to_row(group, tenant_id=self._tenant_id)
            )
        )

    def update(self, group: Group) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = group._base_version
        result = self._session.execute(
            self._scoped(
                update(group_table)
                .where(group_table.c.id == str(group.id))
                .where(group_table.c.version == expected_version)
            ).values(**group_to_row(group, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="Group",
                detail=f"Group {group.id} was modified by another transaction",
            )
        group._base_version = group.version

    def remove(self, group: Group) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._assert_not_referenced(group.id)
        self._session.execute(
            self._scoped(
                delete(group_table).where(group_table.c.id == str(group.id))
            )
        )

    def _assert_not_referenced(self, group_id: GroupId) -> None:
        """Frozen identity guard (ADR-030 R-3): any consumer row referencing
        this group blocks deletion (409)."""
        from sqlalchemy import text

        for table_name in REFERENCE_TABLES:
            column_name = _REFERENCE_COLUMN.get(table_name, "group_id")
            count = self._session.execute(
                text(
                    f"SELECT COUNT(*) FROM {table_name} "
                    f"WHERE {column_name} = :gid"
                ),
                {"gid": str(group_id)},
            ).scalar()
            if count:
                raise ConflictError(
                    entity_type="Group",
                    detail=(
                        f"Group {group_id} is referenced by {count} row(s) in "
                        f"`{table_name}` — identity frozen (ADR-030 R-6); "
                        "deletion refused"
                    ),
                )
