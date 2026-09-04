from __future__ import annotations

from datetime import UTC, datetime

from app.domains.student.entities.student_guardian import StudentGuardian
from app.domains.student.identifiers import StudentGuardianId
from app.domains.student.value_objects.guardian_relationship import (
    GuardianRelationship,
)


def row_to_student_guardian(row) -> StudentGuardian:
    """Zero-translation mapper (ADR-037 §12) — the authorized columns of
    §18.5 table (2) map 1:1. ``relationship`` is the
    ``guardianrelationship`` label verbatim (R-8 — the PG enum stores the
    member names).

    Restores BOTH the current version and the base version the row was read
    at (ConcurrencyToken P4).
    """
    link = StudentGuardian(
        id=StudentGuardianId(row["id"]),
        tenant_id=row["tenant_id"],
        student_id=row["student_id"],
        guardian_id=row["guardian_id"],
        relationship=GuardianRelationship.from_pg(row["relationship"]),
        created_by=row["created_by"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    link._version = row["version"]
    link._base_version = row["version"]
    return link


def student_guardian_to_row(
    link: StudentGuardian, *, tenant_id: str
) -> dict:
    """Aggregate -> storage row.

    **Nine keys, matching the nine authorized columns of §18.5 table (2).**
    A tenth would be a column the amendment does not authorize — in
    particular no ``is_primary``, ``is_emergency_contact``, ``can_pick_up``,
    ``custody_status`` or ordinal (§18.10 item 4), no ``family_id`` or
    ``household``, and no payer, billing, account, balance or discount field
    (§18.7).

    Both sides are stored as **reference identity only**: the student id and
    the guardian id, with no name, phone or other attribute copied from
    either. A caller who wants the person reads the person.
    """
    return {
        "id": str(link.id),
        "tenant_id": tenant_id,
        "student_id": link.student_id,
        "guardian_id": link.guardian_id,
        "relationship": link.relationship.value,
        "version": link.version,
        "created_at": link.created_at or datetime.now(UTC),
        "updated_at": link.updated_at or datetime.now(UTC),
        "created_by": link.created_by,
    }
