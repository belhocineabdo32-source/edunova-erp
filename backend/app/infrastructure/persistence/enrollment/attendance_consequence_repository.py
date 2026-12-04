"""SqlAlchemy AttendanceConsequenceRepository — I-003.

Tenant-scoped repository for the AttendanceConsequence entity. Every query
is filtered by ``tenant_id`` (ID-008A F4 pattern). ``add()`` refuses
unscoped writes (lesson_entitlement_repository precedent).
"""

from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.domains.enrollment.entities.attendance_consequence import (
    AttendanceConsequence,
)
from app.domains.enrollment.repositories.attendance_consequence_repository import (
    AttendanceConsequenceRepository,
)
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.enrollment.attendance_consequence_mapper import (
    consequence_to_row,
    row_to_consequence,
)
from app.infrastructure.persistence.enrollment.attendance_consequence_table import (
    attendance_consequence_table,
)


class SqlAlchemyAttendanceConsequenceRepository(AttendanceConsequenceRepository):
    """Tenant-scoped attendance consequence repository.

    Every query is filtered by ``tenant_id`` (ID-008A F4 pattern). ``add()``
    refuses unscoped writes.

    I-003: One consequence per attendance record per tenant (enforced by
    unique constraint ``uq_attendance_consequences_tenant_attendance``).
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query: Any) -> Any:
        if self._tenant_id is not None:
            return query.where(
                attendance_consequence_table.c.tenant_id == self._tenant_id,
            )
        return query

    def add(self, consequence: AttendanceConsequence) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(attendance_consequence_table).values(
                **consequence_to_row(consequence, tenant_id=self._tenant_id),
            ),
        )

    def get_by_attendance_id(
        self, attendance_id: str,
    ) -> AttendanceConsequence | None:
        """Return the consequence for the given attendance_id, or None."""
        row = (
            self._session.execute(
                self._scoped(
                    select(attendance_consequence_table).where(
                        attendance_consequence_table.c.attendance_id
                        == attendance_id,
                    ),
                ),
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_consequence(row)

    def update(self, consequence: AttendanceConsequence) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        result = self._session.execute(
            self._scoped(
                update(attendance_consequence_table)
                .where(
                    attendance_consequence_table.c.id == str(consequence.id),
                )
                .where(
                    attendance_consequence_table.c.last_version
                    == consequence.last_version - 1,
                ),
            ).values(
                **consequence_to_row(consequence, tenant_id=self._tenant_id),
            ),
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="AttendanceConsequence",
                detail=(
                    f"AttendanceConsequence {consequence.id} was modified "
                    f"by another transaction"
                ),
            )

    def list_by_enrollment(
        self, enrollment_id: str,
    ) -> list[AttendanceConsequence]:
        """List all consequences for an enrollment."""
        rows = (
            self._session.execute(
                self._scoped(
                    select(attendance_consequence_table)
                    .where(
                        attendance_consequence_table.c.enrollment_id
                        == enrollment_id,
                    )
                    .order_by(attendance_consequence_table.c.created_at),
                ),
            )
            .mappings()
            .all()
        )
        return [row_to_consequence(r) for r in rows]

    def get(self, object_id: str) -> AttendanceConsequence | None:
        row = (
            self._session.execute(
                self._scoped(
                    select(attendance_consequence_table).where(
                        attendance_consequence_table.c.id == object_id,
                    ),
                ),
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        return row_to_consequence(row)

    def remove(self, consequence: AttendanceConsequence) -> None:
        # Not needed for I-003 minimum scope
        raise NotImplementedError

    def exists(self, **filters: object) -> bool:
        query = select(attendance_consequence_table)
        for col_name, val in filters.items():
            if hasattr(attendance_consequence_table.c, col_name):
                query = query.where(
                    getattr(attendance_consequence_table.c, col_name) == val,
                )
        row = self._session.execute(self._scoped(query)).mappings().one_or_none()
        return row is not None
