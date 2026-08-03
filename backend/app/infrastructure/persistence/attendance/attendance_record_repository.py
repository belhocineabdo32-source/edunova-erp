from __future__ import annotations

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.identifiers import AttendanceRecordId
from app.domains.attendance.repositories import AttendanceRecordRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.attendance.attendance_record_mapper import (
    attendance_record_to_row,
    row_to_attendance_record,
)
from app.infrastructure.persistence.attendance.attendance_record_table import (
    attendance_record_table,
)


class SqlAlchemyAttendanceRecordRepository(AttendanceRecordRepository):
    """Tenant-scoped AttendanceRecord repository (ADR-032 §4/§8, P3).

    - every query/write filtered by ``tenant_id`` (``_scoped``); unscoped
      writes refused
    - optimistic locking: UPDATE ... WHERE version = base → ConflictError (P4)
    - commit-free: no commit/rollback here — UoW owns transactions
    - leaf delete: ``attendance_records`` has an empty reference inventory
      (nothing FKs into it — ADR-032 §4.5); no cascade in the DDD layer
    """

    def __init__(self, session: Session, tenant_id: str | None = None) -> None:
        self._session = session
        self._tenant_id = tenant_id

    def _scoped(self, query):
        if self._tenant_id is not None:
            return query.where(attendance_record_table.c.tenant_id == self._tenant_id)
        return query

    # ---- reads -----------------------------------------------------------

    def get_by_id(self, id: AttendanceRecordId) -> AttendanceRecord | None:
        row = self._session.execute(
            self._scoped(
                select(attendance_record_table).where(
                    attendance_record_table.c.id == str(id)
                )
            )
        ).mappings().first()
        return row_to_attendance_record(row) if row else None

    def exists_by_id(self, id: AttendanceRecordId) -> bool:
        return self.get_by_id(id) is not None

    def list_by_tenant(self, tenant_id: str) -> list[AttendanceRecord]:
        rows = self._session.execute(
            select(attendance_record_table)
            .where(attendance_record_table.c.tenant_id == tenant_id)
            .order_by(attendance_record_table.c.recorded_at.desc())
        ).mappings().all()
        return [row_to_attendance_record(r) for r in rows]

    def list_by_enrollment(
        self, tenant_id: str, enrollment_id: str
    ) -> list[AttendanceRecord]:
        """Tenant-scoped enrollment attendance list (ListEnrollmentAttendance
        — legacy parity: ordered ``recorded_at`` desc)."""
        rows = self._session.execute(
            select(attendance_record_table)
            .where(
                attendance_record_table.c.tenant_id == tenant_id,
                attendance_record_table.c.enrollment_id == enrollment_id,
            )
            .order_by(attendance_record_table.c.recorded_at.desc())
        ).mappings().all()
        return [row_to_attendance_record(r) for r in rows]

    def get_by_enrollment_session(
        self, tenant_id: str, enrollment_id: str, session_id: str
    ) -> AttendanceRecord | None:
        """Duplicate probe (ADR-032 §4.4 invariant 5 — application-level
        duplicate check, dual-enforced with
        ``uq_attendance_per_enrollment_session``)."""
        row = self._session.execute(
            select(attendance_record_table)
            .where(
                attendance_record_table.c.tenant_id == tenant_id,
                attendance_record_table.c.enrollment_id == enrollment_id,
                attendance_record_table.c.session_id == session_id,
            )
        ).mappings().first()
        return row_to_attendance_record(row) if row else None

    # ---- writes (all refuse unscoped repositories — ADR-028 §9) ----------

    def add(self, record: AttendanceRecord) -> None:
        if self._tenant_id is None:
            raise ValueError("add() requires a tenant_id")
        self._session.execute(
            insert(attendance_record_table).values(
                **attendance_record_to_row(record, tenant_id=self._tenant_id)
            )
        )

    def update(self, record: AttendanceRecord) -> None:
        if self._tenant_id is None:
            raise ValueError("update() requires a tenant_id")
        expected_version = record._base_version
        result = self._session.execute(
            self._scoped(
                update(attendance_record_table)
                .where(attendance_record_table.c.id == str(record.id))
                .where(attendance_record_table.c.version == expected_version)
            ).values(**attendance_record_to_row(record, tenant_id=self._tenant_id))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="AttendanceRecord",
                detail=(
                    f"AttendanceRecord {record.id} was modified by another "
                    "transaction"
                ),
            )
        record._base_version = record.version

    def remove(self, record: AttendanceRecord) -> None:
        """Leaf delete (ADR-032 §4.5): ``attendance_records`` has an empty
        reference inventory — nothing references it; no cascade in the DDD
        layer. No DELETE endpoint exists in the legacy surface — capability
        only."""
        if self._tenant_id is None:
            raise ValueError("remove() requires a tenant_id")
        self._session.execute(
            self._scoped(
                delete(attendance_record_table).where(
                    attendance_record_table.c.id == str(record.id)
                )
            )
        )
