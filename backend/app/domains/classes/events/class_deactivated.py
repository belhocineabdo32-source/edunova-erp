from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ClassDeactivated(DomainEvent):
    """ADR-039 §7 v1 — soft-terminal deactivation (ADR-039 R-1: delete
    REJECTED; deactivation is the replacement). Guarded structurally at
    the repository layer: the close-guard registry is EMPTY today
    (E-2/E-10 — no consumer table carries a ``class_id`` column) and
    only a ratified future ADR can extend it (Constitution §2.3);
    ``count_references`` returns 0 -> deactivation always proceeds
    today. Published post-commit."""

    class_id: str
    tenant_id: str