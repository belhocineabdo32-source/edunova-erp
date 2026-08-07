from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AcademicYearCreated(DomainEvent):
    """ADR-038 §7 v1 — ratified payload. Published post-commit by the
    CreateAcademicYearHandler (no phantom events on failed operations).
    ``name`` uniqueness is enforced at the application layer
    (ConflictError -> 409) and by the live PG unique constraint
    ``uq_school_academic_year (school_id, name)`` (ADR-038 R-2 — dual
    enforcement; the DB unique pre-exists). Created years land PLANNED,
    or ACTIVE when created as current (legacy service parity)."""

    academic_year_id: str
    tenant_id: str
    name: str
    start_date: object
    end_date: object
    status: str
    is_current: bool
