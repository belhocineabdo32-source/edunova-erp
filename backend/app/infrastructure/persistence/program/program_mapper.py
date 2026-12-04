from __future__ import annotations

from datetime import datetime, timezone

from app.domains.program.entities.program import Program
from app.domains.program.value_objects.program_code import ProgramCode
from app.domains.shared.identifier import ProgramId


def _now() -> datetime:
    return datetime.now(timezone.utc)


def row_to_program(row) -> Program:
    program = Program(
        id=ProgramId(row["id"]),
        tenant_id=row["tenant_id"],
        code=ProgramCode(row["code"]),
        name=row["name"],
        description=row["description"],
        display_order=row["display_order"],
        is_active=row["is_active"],
        # ACT-23: the DB column is NOT NULL, so ``bool()`` here only normalizes
        # SQLite's 0/1 storage — it is not a nullable-column fallback.
        requires_placement_test=bool(row["requires_placement_test"]),
        # R-2.2: nullable by design. Read through unchanged — no coercion of
        # NULL to "" and no fallback to any other column, because "no Subject
        # recorded" and "Subject X" must stay distinguishable end to end.
        subject_id=row["subject_id"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        updated_at=row["updated_at"],
        updated_by=row["updated_by"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002 enrollment-mapper precedent).
    program._version = row["version"]
    program._base_version = row["version"]
    return program


def program_to_row(program: Program, *, tenant_id: str) -> dict:
    """Aggregate → storage row. Zero-translation mapper (ADR-031 §8):
    ``tenant_id`` and ``school_id`` are both written from the aggregate's
    tenant (ADR-027 — school_id IS tenant_id; single writer ⇒ no drift)."""
    now = _now()
    return {
        "id": str(program.id),
        "tenant_id": tenant_id,
        "school_id": tenant_id,
        "code": program.code.value,
        "name": program.name,
        "description": program.description,
        "display_order": program.display_order,
        "is_active": program.is_active,
        # ACT-23 (ADR-033 §20.6) — written on every insert and update, so the
        # column is never left to its server default by this writer.
        "requires_placement_test": program.requires_placement_test,
        # R-2.2 — likewise written on every insert and update, ``None``
        # included: an explicit NULL is how an assignment is retracted.
        "subject_id": program.subject_id,
        "created_at": program.created_at or now,
        "created_by": program.created_by,
        "updated_at": program.updated_at or now,
        "updated_by": program.updated_by,
        "version": program.version,
    }