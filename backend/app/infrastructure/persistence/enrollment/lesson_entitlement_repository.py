"""SqlAlchemy LessonEntitlementRepository — ADR-046 (RATIFIED), I-002.

Tenant-scoped repository for the LessonEntitlement aggregate. Every query
is filtered by ``tenant_id`` (ID-008A F4 pattern). ``add()`` refuses
unscoped writes (enrollment_repository precedent).
"""

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import LessonEntitlementId
from app.infrastructure.persistence.enrollment.lesson_entitlement_mapper import (
    entitlement_to_row,
    row_to_entitlement,
)
from app.infrastructure.persistence.enrollment.lesson_entitlement_table import (
    lesson_entitlement_table,
)


class SqlAlchemyLessonEntitlementRepository(LessonEntitlementRepository):
    """Tenant-scoped lesson entitlement repository.

    Every query is filtered by ``tenant_id`` (ID-008A F4 pattern). ``add()``
    refuses unscoped writes.

    SD-013 / SD-014: at most one entitlement per enrollment (enforced by
    unique constraint ``uq_lesson_entitlements_enrollment_id``).
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(
                lesson_entitlement_table.c.tenant_id == self._tenant_id,
            )
        return query

    def add(self, entitlement: LessonEntitlement) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(lesson_entitlement_table).values(
                **entitlement_to_row(entitlement, tenant_id=self._tenant_id),
            ),
        )

    def get_by_id(
        self, entitlement_id: LessonEntitlementId,
    ) -> LessonEntitlement | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(lesson_entitlement_table).where(
                        lesson_entitlement_table.c.id == str(entitlement_id),
                    ),
                ),
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_entitlement(row)

    def get_by_enrollment_id(
        self, enrollment_id: str,
    ) -> LessonEntitlement | None:
        """SD-013 / SD-014 — return the single entitlement for an enrollment."""
        row = (
            self._session.execute(
                self._scoped(
                    select(lesson_entitlement_table).where(
                        lesson_entitlement_table.c.enrollment_id == enrollment_id,
                    ),
                ),
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_entitlement(row)

    def update(self, entitlement: LessonEntitlement) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        result = self._session.execute(
            self._scoped(
                update(lesson_entitlement_table)
                .where(lesson_entitlement_table.c.id == str(entitlement.id))
                .where(
                    lesson_entitlement_table.c.version == entitlement._version,
                ),
            ).values(
                **entitlement_to_row(entitlement, tenant_id=self._tenant_id),
            ),
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="LessonEntitlement",
                detail=(
                    f"LessonEntitlement {entitlement.id} was modified "
                    f"by another transaction"
                ),
            )

    def list_by_enrollment(self, enrollment_id: str) -> list[LessonEntitlement]:
        rows = (
            self._session.execute(
                self._scoped(
                    select(lesson_entitlement_table)
                    .where(
                        lesson_entitlement_table.c.enrollment_id == enrollment_id,
                    )
                    .order_by(lesson_entitlement_table.c.created_at),
                ),
            )
            .mappings()
            .all()
        )
        return [row_to_entitlement(r) for r in rows]

    def get(self, object_id: str) -> LessonEntitlement | None:
        eid = (
            LessonEntitlementId(object_id)
            if not isinstance(object_id, LessonEntitlementId)
            else object_id
        )
        return self.get_by_id(eid)

    def remove(self, entitlement: LessonEntitlement) -> None:
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            self._scoped(
                delete(lesson_entitlement_table).where(
                    lesson_entitlement_table.c.id == str(entitlement.id),
                ),
            ),
        )

    def exists(self, **filters: object) -> bool:
        query = select(lesson_entitlement_table)
        for col, val in filters.items():
            if hasattr(lesson_entitlement_table.c, col):
                if isinstance(val, LessonEntitlementId):
                    val = str(val)
                query = query.where(
                    getattr(lesson_entitlement_table.c, col) == val,
                )
        row = self._session.execute(self._scoped(query)).mappings().one_or_none()
        return row is not None
