from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.entities.lesson_progress import LessonProgress
from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.value_objects.progress_status import ProgressStatus


@dataclass
class UnitProgress:
    unit_number: int
    lessons: list[LessonProgress] = field(default_factory=list)
    status: ProgressStatus = ProgressStatus.NOT_STARTED
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def consume_session(self, lesson_number: int, session_id: str) -> LessonProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Unit is already completed")
        lesson = self._get_or_create_lesson(lesson_number)
        lesson.add_session(session_id)
        if self.status == ProgressStatus.NOT_STARTED:
            self.status = ProgressStatus.IN_PROGRESS
            self.started_at = datetime.now(timezone.utc)
        return lesson

    def complete_lesson(self, lesson_number: int, session_ids: list[str]) -> LessonProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Unit is already completed")
        lesson = self._get_or_create_lesson(lesson_number)
        for sid in session_ids:
            lesson.add_session(sid)
        lesson.mark_completed()
        return lesson

    def complete(self) -> UnitProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("Unit is already completed")
        if not self.lessons:
            raise InvalidProgressError("Cannot complete unit with no lessons")
        if not all(l.status == ProgressStatus.COMPLETED for l in self.lessons):
            raise InvalidProgressError("All lessons must be completed before unit can be completed")
        self.status = ProgressStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
        return self

    def _get_or_create_lesson(self, lesson_number: int) -> LessonProgress:
        for l in self.lessons:
            if l.lesson_number == lesson_number:
                return l
        lesson = LessonProgress(lesson_number=lesson_number)
        self.lessons.append(lesson)
        return lesson
