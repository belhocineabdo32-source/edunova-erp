from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AcademicYearReactivated(DomainEvent):
    """ADR-038 §7 v1 — any soft-terminal state -> ACTIVE (restore,
    unrestrained — ADR-038 §5). Published post-commit."""

    academic_year_id: str
    tenant_id: str
