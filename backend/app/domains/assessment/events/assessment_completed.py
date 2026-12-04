from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentCompleted(DomainEvent):
    """ADR-034 §10 v1 — ratified payload. Published post-commit by the
    CompleteAssessment handler (IN_PROGRESS -> COMPLETED, ADR-034 §7).
    ``result_count`` is the number of per-student result rows on the
    assessment at completion."""

    assessment_id: str
    tenant_id: str
    # D2-C — subject_id is the Subject-only academic anchor (additive, NULL
    # for existing program/level assessments); program_id/level_id optional.
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    group_id: str | None = None
    student_id: str | None = None
    completed_by: str | None = None
    result_count: int = 0