from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LearningSessionCreated(DomainEvent):
    """ADR-032 §7 v1 — ratified payload (session_id + tenant_id ambient
    context). ``group_id`` is FK identity to the Group BC (ADR-030 R-6
    freeze — read-only reference). Published post-commit by the
    CreateLearningSession handler."""

    session_id: str
    tenant_id: str
    group_id: str
    starts_at: str
    duration_minutes: int
