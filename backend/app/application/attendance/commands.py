from __future__ import annotations

from datetime import datetime

from app.application.command import Command


class CreateAttendanceSessionCommand(Command):
    def __init__(
        self,
        lesson_id: str,
        group_id: str,
        date: datetime,
        student_ids: list[str],
        session_id: str | None = None,
    ) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.group_id = group_id
        self.date = date
        self.student_ids = student_ids
        self.session_id = session_id


class RecordPresentCommand(Command):
    def __init__(self, session_id: str, student_id: str, recorded_by: str) -> None:
        super().__init__()
        self.session_id = session_id
        self.student_id = student_id
        self.recorded_by = recorded_by


class RecordAbsentCommand(Command):
    def __init__(
        self, session_id: str, student_id: str, recorded_by: str, reason: str | None = None
    ) -> None:
        super().__init__()
        self.session_id = session_id
        self.student_id = student_id
        self.recorded_by = recorded_by
        self.reason = reason


class RecordExcusedCommand(Command):
    def __init__(
        self, session_id: str, student_id: str, reason: str, recorded_by: str
    ) -> None:
        super().__init__()
        self.session_id = session_id
        self.student_id = student_id
        self.reason = reason
        self.recorded_by = recorded_by


class RecordLateCommand(Command):
    def __init__(
        self, session_id: str, student_id: str, minutes_late: int, recorded_by: str
    ) -> None:
        super().__init__()
        self.session_id = session_id
        self.student_id = student_id
        self.minutes_late = minutes_late
        self.recorded_by = recorded_by


class PublishAttendanceCommand(Command):
    def __init__(self, session_id: str, published_by: str) -> None:
        super().__init__()
        self.session_id = session_id
        self.published_by = published_by


class CorrectAttendanceCommand(Command):
    def __init__(self, session_id: str, correction_reason: str, corrected_by: str) -> None:
        super().__init__()
        self.session_id = session_id
        self.correction_reason = correction_reason
        self.corrected_by = corrected_by


class RePublishAttendanceCommand(Command):
    def __init__(self, session_id: str, published_by: str) -> None:
        super().__init__()
        self.session_id = session_id
        self.published_by = published_by


class LockAttendanceCommand(Command):
    def __init__(self, session_id: str) -> None:
        super().__init__()
        self.session_id = session_id


class UnlockAttendanceCommand(Command):
    def __init__(self, session_id: str) -> None:
        super().__init__()
        self.session_id = session_id


class AddAttendanceNoteCommand(Command):
    def __init__(self, session_id: str, student_id: str, note: str) -> None:
        super().__init__()
        self.session_id = session_id
        self.student_id = student_id
        self.note = note
