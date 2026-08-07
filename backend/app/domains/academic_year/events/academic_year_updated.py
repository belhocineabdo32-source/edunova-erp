from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AcademicYearUpdated(DomainEvent):
    """ADR-038 §7 v1 — field edits (name/start_date/end_date) and the
    current-switch bookkeeping edges. Published post-commit. The status
    lifecycle has its own events (Closed/Reactivated)."""

    academic_year_id: str
    tenant_id: str
    name: str
    start_date: object
    end_date: object
    status: str
    is_current: bool
