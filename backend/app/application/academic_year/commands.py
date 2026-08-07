from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.application.command import Command


@dataclass(frozen=True)
class CreateAcademicYearCommand(Command):
    """Ratified command (ADR-038 §5) — POST /academic-years.

    Tenant comes from the ambient ICurrentUser (ADR-027). Duplicate
    ``name`` within the tenant -> CONFLICT 409 (R-2 — dual-enforced by
    the pre-existing live PG unique ``uq_school_academic_year``).
    Date-range overlap -> CONFLICT 409 (app-level; PG cannot express
    range exclusion — recorded non-goal). Created years land PLANNED,
    or ACTIVE when ``is_current=True`` (legacy service parity — the DTO
    carries no ``status`` field). When created as current, the previous
    current year is auto-closed inside the same transaction (ADR-038
    R-7 single rule)."""

    tenant_id: str
    name: str
    start_date: date
    end_date: date
    is_current: bool = False


@dataclass(frozen=True)
class UpdateAcademicYearCommand(Command):
    """Ratified command (ADR-038 §5) — PUT /academic-years/{id}.

    Field edits + the status lifecycle edge (close replaces delete —
    ADR-038 R-1; reactivate restores) + the current-switch rule
    (ADR-038 R-7: ``is_current=True`` -> this year ACTIVE, previous
    current auto-closed). Closing is guarded at the application layer
    (ADR-038 R-3 deactivate-guard): a year referenced by any
    tenant-scoped Class row cannot be closed through the explicit
    status path (raw COUNT probe -> ConflictError -> 409). Lifecycle is
    ACTIVE <-> INACTIVE ONLY — transitions between non-ACTIVE states
    are rejected (400 VALIDATION; no status machine, ADR-038 §5)."""

    tenant_id: str
    academic_year_id: str
    name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: str | None = None
    is_current: bool | None = None