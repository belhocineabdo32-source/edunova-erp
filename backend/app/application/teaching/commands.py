from __future__ import annotations

from datetime import datetime

from app.application.command import Command


class CreateLessonCommand(Command):
    def __init__(
        self,
        group_id: str,
        lesson_number: int,
        level_code: str,
        program_code: str,
        teacher_id: str,
        teacher_name: str,
        unit_number: int | None = None,
        date: datetime | None = None,
        start_time: datetime | None = None,
        unit_last_lesson_number: int | None = None,
        level_last_lesson_number: int | None = None,
        lesson_id: str | None = None,
    ) -> None:
        super().__init__()
        self.group_id = group_id
        self.lesson_number = lesson_number
        self.level_code = level_code
        self.program_code = program_code
        self.teacher_id = teacher_id
        self.teacher_name = teacher_name
        self.unit_number = unit_number
        self.date = date
        self.start_time = start_time
        self.unit_last_lesson_number = unit_last_lesson_number
        self.level_last_lesson_number = level_last_lesson_number
        self.lesson_id = lesson_id


class StartLessonCommand(Command):
    def __init__(self, lesson_id: str) -> None:
        super().__init__()
        self.lesson_id = lesson_id


class CompleteLessonCommand(Command):
    def __init__(
        self,
        lesson_id: str,
        topic: str,
        materials_covered: str,
        end_time: datetime | None = None,
        teacher_id: str = "",
    ) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.topic = topic
        self.materials_covered = materials_covered
        self.end_time = end_time
        self.teacher_id = teacher_id


class CancelLessonCommand(Command):
    def __init__(self, lesson_id: str, reason: str | None = None) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.reason = reason


class PostponeLessonCommand(Command):
    def __init__(self, lesson_id: str, reason: str | None = None) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.reason = reason


class RescheduleLessonCommand(Command):
    def __init__(self, lesson_id: str, date: datetime, start_time: datetime) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.date = date
        self.start_time = start_time


class ReplaceTeacherCommand(Command):
    def __init__(
        self,
        lesson_id: str,
        substitute_teacher_id: str,
        substitute_teacher_name: str,
    ) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.substitute_teacher_id = substitute_teacher_id
        self.substitute_teacher_name = substitute_teacher_name


class AddLessonNoteCommand(Command):
    def __init__(self, lesson_id: str, note: str) -> None:
        super().__init__()
        self.lesson_id = lesson_id
        self.note = note
