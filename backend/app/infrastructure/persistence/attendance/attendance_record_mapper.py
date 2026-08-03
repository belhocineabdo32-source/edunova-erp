from __future__ import annotations

from datetime import UTC, datetime

from app.domains.attendance.entities.attendance_record import AttendanceRecord
from app.domains.attendance.identifiers import AttendanceRecordId
from app.domains.attendance.value_objects.attendance_status import AttendanceStatus


def row_to_attendance_record(row) -> AttendanceRecord:
    record = AttendanceRecord(
        id=AttendanceRecordId(row["id"]),
        tenant_id=row["tenant_id"],
        enrollment_id=row["enrollment_id"],
        session_id=row["session_id"],
        status=AttendanceStatus(row["status"]),
        notes=row["notes"],
        recorded_at=row["recorded_at"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002/003/004 mapper precedent).
    record._version = row["version"]
    record._base_version = row["version"]
    return record


def attendance_record_to_row(record: AttendanceRecord, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation mapper (ADR-032 §10):
    ``tenant_id`` and ``school_id`` are both written from the aggregate's
    tenant (ADR-027 — school_id IS tenant_id; single writer ⇒ no drift).
    Status is the PG ``attendancestatus`` name-token verbatim."""
    return {
        "id": str(record.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "enrollment_id": record.enrollment_id,
        "session_id": record.session_id,
        "status": record.status.value,
        "notes": record.notes,
        "recorded_at": record.recorded_at or datetime.now(UTC),
        "version": record.version,
    }
