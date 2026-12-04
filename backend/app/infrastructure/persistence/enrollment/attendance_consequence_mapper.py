"""AttendanceConsequence persistence mapping — I-003.

Domain <-> storage mapping for the AttendanceConsequence entity.
No status translation needed — the entity uses plain string status
and integer version.
"""

from datetime import UTC, datetime

from sqlalchemy.engine import RowMapping

from app.domains.enrollment.entities.attendance_consequence import (
    AttendanceConsequence,
    AttendanceConsequenceId,
)


def consequence_to_row(
    consequence: AttendanceConsequence, tenant_id: str,
) -> dict:
    return {
        "id": str(consequence.id),
        "tenant_id": tenant_id,
        "attendance_id": consequence.attendance_id,
        "enrollment_id": consequence.enrollment_id,
        "session_id": consequence.session_id,
        "last_applied_status": consequence.last_applied_status,
        "last_version": consequence.last_version,
        "created_at": consequence.created_at or datetime.now(UTC),
        "updated_at": consequence.updated_at or datetime.now(UTC),
    }


def row_to_consequence(row: RowMapping) -> AttendanceConsequence:
    consequence = AttendanceConsequence(
        id=AttendanceConsequenceId(row["id"]),
        attendance_id=row["attendance_id"],
        enrollment_id=row["enrollment_id"],
        session_id=row["session_id"],
        last_applied_status=row["last_applied_status"],
        last_version=row["last_version"],
        created_at=row.get("created_at"),
        updated_at=row.get("updated_at"),
    )
    # Set version directly on the aggregate root (ADR-029 §9 precedent).
    object.__setattr__(consequence, "_version", row.get("version", 1))
    return consequence
