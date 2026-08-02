from __future__ import annotations

from sqlalchemy.engine import RowMapping

from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.teaching.entities.lesson import Lesson


def lesson_to_row(lesson: Lesson, tenant_id: str | None = None) -> dict:
    row = {
        "id": lesson.id,
        "group_id": lesson.group_id,
        "lesson_number": lesson.lesson_number,
        "unit_number": lesson.unit_number,
        "level_code": lesson.level_code,
        "program_code": lesson.program_code,
        "teacher_id": lesson.teacher_id,
        "teacher_name": lesson.teacher_name,
        "date": lesson.date,
        "start_time": lesson.start_time,
        "end_time": lesson.end_time,
        "topic": lesson.topic,
        "materials_covered": lesson.materials_covered,
        "teacher_notes": lesson.teacher_notes,
        "substitute_teacher_id": lesson.substitute_teacher_id,
        "substitute_teacher_name": lesson.substitute_teacher_name,
        "postponement_reason": lesson.postponement_reason,
        "cancellation_reason": lesson.cancellation_reason,
        "status": lesson.status,
        "unit_last_lesson_number": lesson.unit_last_lesson_number,
        "level_last_lesson_number": lesson.level_last_lesson_number,
        "version": lesson.version,
    }
    if tenant_id is not None:
        row["tenant_id"] = tenant_id
    return row


def row_to_lesson(row: RowMapping) -> Lesson:
    lesson = Lesson(
        id=row["id"],
        group_id=row["group_id"],
        lesson_number=row["lesson_number"],
        unit_number=row.get("unit_number"),
        level_code=row.get("level_code", ""),
        program_code=row.get("program_code", ""),
        teacher_id=row.get("teacher_id", ""),
        teacher_name=row.get("teacher_name", ""),
        date=row.get("date"),
        start_time=row.get("start_time"),
        end_time=row.get("end_time"),
        topic=row.get("topic"),
        materials_covered=row.get("materials_covered"),
        teacher_notes=row.get("teacher_notes"),
        substitute_teacher_id=row.get("substitute_teacher_id"),
        substitute_teacher_name=row.get("substitute_teacher_name"),
        postponement_reason=row.get("postponement_reason"),
        cancellation_reason=row.get("cancellation_reason"),
        status=row.get("status", "SCHEDULED"),
        unit_last_lesson_number=row.get("unit_last_lesson_number"),
        level_last_lesson_number=row.get("level_last_lesson_number"),
    )
    _set_version(lesson, row)
    return lesson


def _set_version(lesson: Lesson, row: RowMapping) -> None:
    object.__setattr__(lesson, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(lesson, "_base_token", ConcurrencyToken(version=row["version"]))
