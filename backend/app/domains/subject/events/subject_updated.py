from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SubjectUpdated(DomainEvent):
    """ADR-036 §7 v1 — ratified payload. Field edits on an existing
    subject (code/name/description/display metadata) — posted post-commit
    by the UpdateSubjectHandler. ``is_active`` transitions are their own
    events (SubjectActivated / SubjectDeactivated)."""

    subject_id: str
    tenant_id: str
    code: str
    name: str
    description: str | None
    display_order: int
    color: str | None
    icon: str | None
    is_active: bool