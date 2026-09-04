from __future__ import annotations

from datetime import UTC, datetime

from app.domains.student.entities.guardian import Guardian
from app.domains.student.identifiers import GuardianId


def row_to_guardian(row) -> Guardian:
    """Zero-translation mapper (ADR-037 §12) — the authorized columns of
    §18.5 table (1) map 1:1.

    ``school_id`` is not part of the aggregate (ADR-027 mirror — tenant_id
    is authoritative), exactly as in ``row_to_student``. Restores BOTH the
    current version and the base version the row was read at
    (ConcurrencyToken P4 — BCMP-002..009 mapper precedent).
    """
    guardian = Guardian(
        id=GuardianId(row["id"]),
        tenant_id=row["tenant_id"],
        full_name=row["full_name"],
        full_name_ar=row["full_name_ar"],
        phone=row["phone"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    guardian._version = row["version"]
    guardian._base_version = row["version"]
    return guardian


def guardian_to_row(guardian: Guardian, *, tenant_id: str) -> dict:
    """Aggregate -> storage row.

    ``tenant_id`` AND the legacy-shaped ``school_id`` are both written from
    the aggregate's tenant (ADR-027 — school_id IS tenant_id; single
    writer, no drift; the ``students`` mapper does the same).

    **Nine keys, matching the nine authorized columns of §18.5 table (1).**
    A tenth would be a column the amendment does not authorize; in
    particular there is no ``email`` (R-9 names it), no ``address``,
    ``national_id``, ``occupation``, ``notes``, ``status`` or
    ``is_active``, and no ``payer_id``, ``is_payer``, ``billing_*``,
    ``account_*``, ``balance`` or ``discount_*`` (§18.7).

    **Nothing is written to ``students.guardian_name`` or
    ``students.guardian_phone`` here or anywhere else.** §18.6: "no code
    may synchronise the two in either direction — neither a trigger, nor a
    mapper side effect, nor a backfill". This function is exactly the
    "mapper side effect" that sentence forbids, and it has none.
    """
    return {
        "id": str(guardian.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "full_name": guardian.full_name,
        "full_name_ar": guardian.full_name_ar,
        "phone": guardian.phone,
        "version": guardian.version,
        "created_at": guardian.created_at or datetime.now(UTC),
        "updated_at": guardian.updated_at or datetime.now(UTC),
    }
