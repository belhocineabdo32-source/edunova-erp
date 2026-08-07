from __future__ import annotations

from dataclasses import dataclass

from app.application.command import Command


@dataclass(frozen=True)
class CreateClassCommand(Command):
    """Ratified command (ADR-039 §5) — POST /classes.

    Tenant comes from the ambient ICurrentUser (ADR-027). Duplicate
    ``code`` within the tenant -> CONFLICT 409 (R-01 — dual-enforced by
    the pre-existing live PG unique ``uq_class_code_per_school``). The
    ``program_id`` / ``academic_year_id`` same-tenant existence probes
    -> 404 (R-02/R-03 parity, no data disclosure). Created classes land
    ``is_active=true`` (legacy schema default — the DTO carries no
    ``is_active`` field)."""

    tenant_id: str
    program_id: str
    academic_year_id: str
    code: str
    name: str
    description: str | None = None
    capacity: int = 30
    display_order: int = 1


@dataclass(frozen=True)
class UpdateClassCommand(Command):
    """Ratified command (ADR-039 §5) — PUT /classes/{id}.

    Field edits + the ``is_active`` lifecycle edge (deactivate replaces
    delete — ADR-039 R-1; guard structural — empty registry today).
    ``inactive -> inactive`` edits are rejected (400 VALIDATION — the
    lifecycle is ACTIVE <-> INACTIVE ONLY, R-07 no status machine).
    Re-pointing ``program_id``/``academic_year_id`` re-probes existence
    (R-08 -> 404)."""

    tenant_id: str
    class_id: str
    program_id: str | None = None
    academic_year_id: str | None = None
    code: str | None = None
    name: str | None = None
    description: str | None = None
    capacity: int | None = None
    display_order: int | None = None
    is_active: bool | None = None