from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.engine import RowMapping

from app.domains.assessment.entities.assessment import Assessment
from app.domains.assessment.entities.assessment_note import AssessmentNote
from app.domains.assessment.entities.assessment_result import AssessmentResult
from app.domains.assessment.entities.skill_result import SkillResult
from app.domains.assessment.value_objects.grade import Grade
from app.domains.assessment.value_objects.pass_fail import PassFail
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.concurrency_token import ConcurrencyToken


def assessment_to_row(assessment: Assessment) -> dict:
    return {
        "id": assessment.id,
        "assessment_type": assessment.assessment_type,
        "program_id": assessment.program_id,
        "level_id": assessment.level_id,
        "group_id": assessment.group_id,
        "unit_number": assessment.unit_number,
        "status": assessment.status,
        "scheduled_date": assessment.scheduled_date,
        "completed_date": assessment.completed_date,
        "published_date": assessment.published_date,
        "version": assessment.version,
        "updated_at": datetime.now(timezone.utc),
    }


def result_to_row(result: AssessmentResult, assessment_id: str) -> dict:
    return {
        "id": str(result.id),
        "assessment_id": assessment_id,
        "student_id": result.student_id,
        "overall_score": float(result.overall_score) if result.overall_score else None,
        "overall_grade": result.overall_grade.value if result.overall_grade else None,
        "pass_fail": result.pass_fail.value if result.pass_fail else None,
        "teacher_recommendation": result.teacher_recommendation,
        "teacher_comments": result.teacher_comments,
        "recorded_by": result.recorded_by,
        "recorded_at": result.recorded_at,
    }


def skill_result_to_row(skill_result: SkillResult, result_id: str) -> dict:
    return {
        "id": str(skill_result.id),
        "result_id": result_id,
        "skill": skill_result.skill,
        "score": float(skill_result.score) if skill_result.score else None,
        "grade": skill_result.grade.value if skill_result.grade else None,
        "pass_fail": skill_result.pass_fail.value if skill_result.pass_fail else None,
        "comments": skill_result.comments,
    }


def note_to_row(note: AssessmentNote, assessment_id: str) -> dict:
    audit = note.audit_info or AuditInfo(created_at=datetime.now(timezone.utc))
    return {
        "id": str(note.id),
        "assessment_id": assessment_id,
        "author": note.author,
        "content": note.content,
        "category": note.category,
        "created_at": audit.created_at,
    }


def row_to_assessment(row: RowMapping) -> Assessment:
    assessment = Assessment(
        id=row["id"],
        assessment_type=row.get("assessment_type", ""),
        program_id=row.get("program_id", ""),
        level_id=row.get("level_id", ""),
        group_id=row.get("group_id"),
        unit_number=row.get("unit_number"),
        status=row.get("status", "SCHEDULED"),
        scheduled_date=row.get("scheduled_date"),
        completed_date=row.get("completed_date"),
        published_date=row.get("published_date"),
    )
    _set_version(assessment, row)
    return assessment


def row_to_result(row: RowMapping) -> AssessmentResult:
    grade_str = row.get("overall_grade")
    pass_fail_str = row.get("pass_fail")
    return AssessmentResult(
        id=UUID(row["id"]),
        student_id=row.get("student_id", ""),
        overall_score=Decimal(str(row["overall_score"])) if row.get("overall_score") is not None else None,
                overall_grade=Grade(value=grade_str) if grade_str else None,
                pass_fail=PassFail(value=pass_fail_str) if pass_fail_str else None,
        teacher_recommendation=row.get("teacher_recommendation"),
        teacher_comments=row.get("teacher_comments"),
        recorded_by=row.get("recorded_by"),
        recorded_at=row.get("recorded_at"),
    )


def row_to_skill_result(row: RowMapping) -> SkillResult:
    grade_str = row.get("grade")
    pass_fail_str = row.get("pass_fail")
    return SkillResult(
        id=UUID(row["id"]),
        skill=row.get("skill", ""),
        score=Decimal(str(row["score"])) if row.get("score") is not None else None,
            grade=Grade(value=grade_str) if grade_str else None,
            pass_fail=PassFail(value=pass_fail_str) if pass_fail_str else None,
        comments=row.get("comments"),
    )


def row_to_note(row: RowMapping) -> AssessmentNote:
    return AssessmentNote(
        id=UUID(row["id"]),
        author=row.get("author", ""),
        content=row.get("content", ""),
        category=row.get("category"),
        audit_info=AuditInfo(
            created_at=row.get("created_at") or datetime.now(timezone.utc),
        ),
    )


def _set_version(assessment: Assessment, row: RowMapping) -> None:
    object.__setattr__(assessment, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(assessment, "_base_token", ConcurrencyToken(version=row["version"]))
