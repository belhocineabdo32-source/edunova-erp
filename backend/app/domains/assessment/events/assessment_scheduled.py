from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentScheduled(DomainEvent):
    """ADR-034 §10 v1 — ratified payload. Published post-commit by the
    CreateAssessment and RescheduleAssessment handlers (no phantom events
    on failed operations). ``program_id``/``level_id`` are the FK identity
    anchors (R-2 — no snapshots); ``group_id`` is empty-safe (program/
    level-wide assessments); ``student_ids`` is the roster — the students
    the assessment is scheduled for (persisted as per-student result rows
    at create, ADR-034 §5.2)."""

    assessment_id: str
    tenant_id: str
    # D2-C — subject_id is the Subject-only academic anchor (additive,
    # NULL for existing program/level assessments); program_id/level_id are
    # the optional FK identity anchors (R-2 — no snapshots); group_id is
    # empty-safe.
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    group_id: str | None = None
    student_ids: tuple[str, ...] = ()
    scheduled_date: date | None = None
