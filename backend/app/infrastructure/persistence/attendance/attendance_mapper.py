from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.engine import RowMapping

from app.domains.attendance.entities.attendance_entry import AttendanceEntry
from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.shared.concurrency_token import ConcurrencyToken


def session_to_row(session: SessionAttendance) -> dict:
    return {
        "id": session.id,
        "lesson_id": session.lesson_id,
        "group_id": session.group_id,
        "date": session.date,
        "status": session.status,
        "published_at": session.published_at,
        "corrected_at": session.corrected_at,
        "correction_reason": session.correction_reason,
        "corrected_by": session.corrected_by,
        "locked": session.is_locked,
        "version": session.version,
        "updated_at": datetime.now(timezone.utc),
    }


def entry_to_row(entry: AttendanceEntry, session_id: str) -> dict:
    return {
        "id": entry.id,
        "session_id": session_id,
        "student_id": entry.student_id,
        "status": entry.status,
        "minutes_late": entry.minutes_late.minutes if entry.minutes_late else None,
        "reason": entry.reason.reason if entry.reason else None,
        "recorded_by": entry.recorded_by,
        "recorded_at": entry.recorded_at,
        "lesson_consumption": entry.lesson_consumption,
        "make_up_lesson_id": entry.make_up_lesson_id,
        "note": entry.note,
    }


def history_to_row(entry_id: str, snapshot: dict[str, Any]) -> dict:
    return {
        "entry_id": entry_id,
        "status": snapshot.get("status", ""),
        "minutes_late": snapshot["minutes_late"].minutes if snapshot.get("minutes_late") else None,
        "reason": snapshot["reason"].reason if snapshot.get("reason") else None,
        "recorded_by": snapshot.get("recorded_by"),
        "recorded_at": snapshot.get("recorded_at"),
        "lesson_consumption": snapshot.get("lesson_consumption"),
        "make_up_lesson_id": snapshot.get("make_up_lesson_id"),
        "note": snapshot.get("note"),
    }


def row_to_session(row: RowMapping) -> SessionAttendance:
    session = SessionAttendance(
        id=row["id"],
        lesson_id=row.get("lesson_id", ""),
        group_id=row.get("group_id", ""),
        date=row["date"],
        status=row.get("status", "RECORDING"),
        published_at=row.get("published_at"),
        corrected_at=row.get("corrected_at"),
        correction_reason=row.get("correction_reason"),
        corrected_by=row.get("corrected_by"),
    )
    _set_version(session, row)
    object.__setattr__(session, "_locked", row.get("locked", False))
    return session


def row_to_entry(row: RowMapping) -> AttendanceEntry:
    entry = AttendanceEntry(
        id=row["id"],
        student_id=row.get("student_id", ""),
        status=row.get("status", "PRESENT"),
        recorded_by=row.get("recorded_by", ""),
        recorded_at=row.get("recorded_at"),
        lesson_consumption=row.get("lesson_consumption"),
        make_up_lesson_id=row.get("make_up_lesson_id"),
        note=row.get("note"),
    )
    minutes_late_val = row.get("minutes_late")
    if minutes_late_val is not None:
        from app.domains.attendance.value_objects.late_minutes import LateMinutes
        object.__setattr__(entry, "minutes_late", LateMinutes(minutes=minutes_late_val))
    reason_val = row.get("reason")
    if reason_val:
        from app.domains.attendance.value_objects.absence_reason import AbsenceReason
        object.__setattr__(entry, "reason", AbsenceReason(reason=reason_val))
    return entry


def row_to_history(row: RowMapping) -> dict[str, Any]:
    return {
        "status": row.get("status", ""),
        "minutes_late": row.get("minutes_late"),
        "reason": row.get("reason"),
        "recorded_by": row.get("recorded_by"),
        "recorded_at": row.get("recorded_at"),
        "lesson_consumption": row.get("lesson_consumption"),
        "make_up_lesson_id": row.get("make_up_lesson_id"),
        "note": row.get("note"),
    }


def _set_version(session: SessionAttendance, row: RowMapping) -> None:
    object.__setattr__(session, "_concurrency_token", ConcurrencyToken(version=row["version"]))
    object.__setattr__(session, "_base_token", ConcurrencyToken(version=row["version"]))
