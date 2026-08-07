from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AcademicYearClosed(DomainEvent):
    """ADR-038 §7 v1 — soft-terminal deactivation (ADR-038 R-1: delete
    REJECTED; deactivation is the replacement). Guarded at the
    application/repository layer: 409 ConflictError while any
    tenant-scoped Class row references the year (R-3, explicit PUT
    status path). Also emitted by the ratified current-switch rule when
    the previous current year is auto-closed (ADR-038 R-7 — no separate
    guard on the switch, legacy parity). Published post-commit."""

    academic_year_id: str
    tenant_id: str
    status: str
