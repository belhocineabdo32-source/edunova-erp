from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentStarted(DomainEvent):
    """ADR-034 §10 v1 — ratified payload. Published post-commit by the
    StartAssessment and ReopenAssessment handlers (SCHEDULED -> IN_PROGRESS
    and COMPLETED -> IN_PROGRESS, ADR-034 §7). ``student_id``/``group_id``
    are empty-safe on this group-level lifecycle event (mission mandate —
    every event carries tenant_id + assessment_id + student_id + group_id)."""

    assessment_id: str
    tenant_id: str
    program_id: str
    level_id: str
    group_id: str | None = None
    student_id: str | None = None
    started_by: str | None = None