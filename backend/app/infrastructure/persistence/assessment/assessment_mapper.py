from __future__ import annotations

from datetime import UTC, datetime

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.identifiers import (
    AssessmentId,
    AssessmentNoteId,
    AssessmentResultId,
)
from app.domains.assessment.value_objects.assessment_status import AssessmentStatus


def row_to_assessment(row) -> Assessment:
    assessment = Assessment(
        id=AssessmentId(row["id"]),
        tenant_id=row["tenant_id"],
        subject_id=row["subject_id"],
        program_id=row["program_id"],
        level_id=row["level_id"],
        group_id=row["group_id"],
        status=AssessmentStatus(row["status"]),
        scheduled_date=row["scheduled_date"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    # ConcurrencyToken (P4): restore BOTH the current version and the base
    # version the row was read at (BCMP-002/003/004/005/006 mapper
    # precedent).
    assessment._version = row["version"]
    assessment._base_version = row["version"]
    return assessment


def row_to_assessment_result(row) -> AssessmentResult:
    return AssessmentResult(
        id=AssessmentResultId(row["id"]),
        tenant_id=row["tenant_id"],
        assessment_id=row["assessment_id"],
        student_id=row["student_id"],
        overall_score=row["overall_score"],
        overall_grade=row["overall_grade"],
        pass_fail=row["pass_fail"],
        teacher_comments=row["teacher_comments"],
        recorded_by=row["recorded_by"],
        recorded_at=row["recorded_at"],
    )


def row_to_assessment_note(row) -> AssessmentNote:
    return AssessmentNote(
        id=AssessmentNoteId(row["id"]),
        tenant_id=row["tenant_id"],
        assessment_id=row["assessment_id"],
        content=row["content"],
        created_by=row["created_by"],
        created_at=row["created_at"],
    )


def assessment_to_row(assessment: Assessment, *, tenant_id: str) -> dict:
    """Aggregate -> storage row. Zero-translation mapper (ADR-034 §12):
    ``tenant_id`` is written from the aggregate's tenant (ADR-027); status
    is the ``assessmentstatus`` name-token verbatim; reference columns are
    identity only (no snapshots — R-2); no type/unit dimension (R-3).
    D2-C: ``subject_id`` is the Subject-only academic anchor."""
    return {
        "id": str(assessment.id),
        "tenant_id": tenant_id,
        "subject_id": assessment.subject_id,
        "program_id": assessment.program_id,
        "level_id": assessment.level_id,
        "group_id": assessment.group_id,
        "status": assessment.status.value,
        "scheduled_date": assessment.scheduled_date,
        "version": assessment.version,
        "created_at": assessment.created_at or datetime.now(UTC),
        "updated_at": assessment.updated_at or datetime.now(UTC),
    }


def assessment_result_to_row(result: AssessmentResult, *, tenant_id: str) -> dict:
    return {
        "id": str(result.id),
        "tenant_id": tenant_id,
        "assessment_id": result.assessment_id,
        "student_id": result.student_id,
        "overall_score": result.overall_score,
        "overall_grade": result.overall_grade,
        "pass_fail": result.pass_fail,
        "teacher_comments": result.teacher_comments,
        "recorded_by": result.recorded_by,
        "recorded_at": result.recorded_at,
    }


def assessment_note_to_row(note: AssessmentNote, *, tenant_id: str) -> dict:
    return {
        "id": str(note.id),
        "tenant_id": tenant_id,
        "assessment_id": note.assessment_id,
        "content": note.content,
        "created_by": note.created_by,
        "created_at": note.created_at or datetime.now(UTC),
    }