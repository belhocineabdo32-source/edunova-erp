from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ClassActivated(DomainEvent):
    """ADR-039 §7 v1 — reactivation (``is_active`` false -> true). No
    guard — restoring a deactivated class is always permitted (ADR-039
    §5 R-07: reactivate unguarded). Published post-commit."""

    class_id: str
    tenant_id: str