from __future__ import annotations

from dataclasses import dataclass

from app.application.command import Command


@dataclass(frozen=True)
class CreateSubjectCommand(Command):
    """Ratified command (ADR-036 §5) — POST /subjects.

    Tenant comes from the ambient ICurrentUser (ADR-027). Duplicate
    ``code``/``name`` within the tenant -> CONFLICT 409 (legacy
    ``SubjectAlreadyExistsException`` parity; dual-enforced by the live
    PG unique constraints). Created subjects land ``is_active=true``
    (legacy schema default)."""

    tenant_id: str
    code: str
    name: str
    description: str | None = None
    display_order: int = 1
    color: str | None = None
    icon: str | None = None


@dataclass(frozen=True)
class UpdateSubjectCommand(Command):
    """Ratified command (ADR-036 §5) — PUT /subjects/{id}.

    Field edits + the ``is_active`` lifecycle edge (deactivate replaces
    delete — ADR-036 R-1; reactivate restores). Deactivation is guarded
    at the application layer (ADR-036 R-3/R-4 deactivate-guard): a
    subject referenced by any non-terminal Enrollment or any Group
    cannot be deactivated (raw COUNT probe -> ConflictError -> 409)."""

    tenant_id: str
    subject_id: str
    code: str | None = None
    name: str | None = None
    description: str | None = None
    display_order: int | None = None
    color: str | None = None
    icon: str | None = None
    is_active: bool | None = None