from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SubjectCreated(DomainEvent):
    """ADR-036 §7 v1 — ratified payload. Published post-commit by the
    CreateSubjectHandler (no phantom events on failed operations).
    ``code``/``name`` uniqueness is enforced at the application layer
    (ConflictError -> 409) and by the live PG unique constraints."""

    subject_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    color: str | None
    icon: str | None
    is_active: bool