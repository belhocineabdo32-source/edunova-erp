from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

# BCMP-007 Assessment schemas (ADR-034 §5.2/§5.3/§5.4).
#
# * ``tenant_id`` is written by the server from the ambient ICurrentUser
#   (ADR-027) — never accepted from the client.
# * The ``version`` ConcurrencyToken is never exposed at the API boundary
#   (ADR-028 P4; attendance/admission precedent).
# * Ratified shapes only: no assessment_type, no unit_number, no skill
#   fields (R-3 — the type dimension and the skill machinery are
#   rejected, ADR-034 §5.2).


class AssessmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # D2-C optional academic depth: Subject-only assessments store
    # ``subject_id``; existing program/level assessments keep their anchors.
    # At least one of ``subject_id`` or ``program_id`` is required.
    subject_id: str | None = Field(default=None, max_length=36)
    program_id: str | None = Field(default=None, max_length=36)
    level_id: str | None = Field(default=None, max_length=36)
    student_ids: list[str] = Field(min_length=1)
    group_id: str | None = None
    scheduled_date: date | None = None


class AssessmentResultRecord(BaseModel):
    """Per-student outcome (ADR-034 §5.3/§7 RecordResult). pass_fail is a
    ratified PASS|FAIL token; overall_grade <= 2 chars (VARCHAR(2)
    parity); overall_score is Decimal(6,2)."""

    model_config = ConfigDict(extra="forbid")

    student_id: str
    overall_score: Decimal | None = Field(default=None, max_digits=6, decimal_places=2)
    overall_grade: str | None = Field(default=None, max_length=2)
    pass_fail: str | None = Field(default=None, max_length=5, pattern="^(PASS|FAIL)$")
    teacher_comments: str | None = None


class AssessmentReschedule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled_date: date | None = None


class AssessmentNoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=2000)


class AssessmentResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    assessment_id: str
    student_id: str
    overall_score: Decimal | None = None
    overall_grade: str | None = None
    pass_fail: str | None = None
    teacher_comments: str | None = None
    recorded_by: str | None = None
    recorded_at: datetime | None = None


class AssessmentNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    assessment_id: str
    content: str
    created_by: str | None = None
    created_at: datetime | None = None


class AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    school_id: str  # mirrors tenant_id — zero translation (ADR-027)
    # D2-C optional academic depth.
    subject_id: str | None = None
    program_id: str | None = None
    level_id: str | None = None
    status: str
    group_id: str | None = None
    scheduled_date: date | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    results: list[AssessmentResultResponse] = []
    notes: list[AssessmentNoteResponse] = []