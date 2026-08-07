from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ClassUpdated(DomainEvent):
    """ADR-039 §7 v1 — ratified payload. Field edits on an existing
    class (catalog attributes + program/year re-pointing — R-08) —
    posted post-commit by the UpdateClassHandler. ``is_active``
    transitions are their own events (ClassActivated /
    ClassDeactivated)."""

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