from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ClassCreated(DomainEvent):
    """ADR-039 §7 v1 — ratified payload. Published post-commit by the
    CreateClassHandler (no phantom events on failed operations).
    ``code`` uniqueness is enforced at the application layer
    (ConflictError -> 409) and by the pre-existing live PG unique
    constraint ``uq_class_code_per_school`` (R-01 — dual enforcement;
    the DB half pre-exists, R-5 adds nothing). Created classes land
    ``is_active=true`` (legacy schema default). ``program_id`` /
    ``academic_year_id`` are identity-only anchor values (R-9)."""

    class_id: str
    tenant_id: str
    program_id: str
    academic_year_id: str
    code: str
    name: str
    description: str | None
    capacity: int
    display_order: int
    is_active: bool