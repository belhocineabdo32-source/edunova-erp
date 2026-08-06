from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentActivated(DomainEvent):
    """ADR-037 §7 v1 — reactivation (soft-terminal state -> ACTIVE). No
    guard — restoring a soft-terminated student is always permitted
    (ADR-037 §5). Published post-commit."""

    student_id: str
    tenant_id: str