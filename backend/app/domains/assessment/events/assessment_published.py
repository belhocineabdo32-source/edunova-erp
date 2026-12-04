from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentPublished(DomainEvent):
    """ADR-034 §10 v1 — ratified payload. Published post-commit by the
    PublishAssessment handler (COMPLETED -> PUBLISHED — TERMINAL, ADR-034
    §7; results released). pass/fail counts are computed from the recorded
    results at publication."""

    assessment_id: str
    tenant_id: str
    # D2-C — subject_id is the Subject-only academic anchor (additive, NULL
    # for existing program/level assessments); program_id/level_id optional.
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    group_id: str | None = None
    student_id: str | None = None
    published_by: str | None = None
    pass_count: int = 0
    fail_count: int = 0
    total_students: int = 0