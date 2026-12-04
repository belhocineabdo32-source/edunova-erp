from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.domains.assessment.value_objects.assessment_status import (
    AssessmentStatus,
)


@dataclass(frozen=True)
class AssessmentDTO:
    """Ratified read model (ADR-034 §5.2 — no version exposed at the API
    boundary, ADR-028 P4; tenant_id carried on every DTO, ADR-27).
    Carries the per-student roster (``results``) and lifecycle-neutral
    annotations (``notes``) — island read-model parity (BCMP-007,
    Discovery §3.4). D2-C adds ``subject_id`` as the Subject-only
    academic anchor; ``program_id``/``level_id`` are optional.
    """

    id: str
    tenant_id: str
    subject_id: str | None
    program_id: str | None
    level_id: str | None
    status: AssessmentStatus
    group_id: str | None = None
    scheduled_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1
    results: tuple[AssessmentResultDTO, ...] = ()
    notes: tuple[AssessmentNoteDTO, ...] = ()


@dataclass(frozen=True)
class AssessmentResultDTO:
    """Ratified read model (ADR-034 §5.3 — per-student roster row)."""

    id: str
    tenant_id: str
    assessment_id: str
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: str | None = None
    pass_fail: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None


@dataclass(frozen=True)
class AssessmentNoteDTO:
    """Ratified read model (ADR-034 §5.4)."""

    id: str
    tenant_id: str
    assessment_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None