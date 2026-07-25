from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.entities.lesson_progress import LessonProgress
from app.domains.teaching.entities.level_progress import LevelProgress
from app.domains.teaching.entities.unit_progress import UnitProgress
from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.value_objects.progress_status import ProgressStatus


@dataclass
class TeachingProgress:
    group_id: str
    levels: list[LevelProgress] = field(default_factory=list)
    status: ProgressStatus = ProgressStatus.NOT_STARTED
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def add_level(self, level_number: int) -> LevelProgress:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError("TeachingProgress is already completed")
        existing = [l for l in self.levels if l.level_number == level_number]
        if existing:
            raise InvalidProgressError(f"Level {level_number} already exists")
        level = LevelProgress(level_number=level_number)
        self.levels.append(level)
        if self.status == ProgressStatus.NOT_STARTED:
            self.status = ProgressStatus.IN_PROGRESS
            self.started_at = datetime.now(timezone.utc)
        return level

    def consume_session(self, level_number: int, unit_number: int, lesson_number: int, session_id: str) -> LessonProgress:
        level = self._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        unit = level.get_unit(unit_number)
        if not unit:
            raise InvalidProgressError(f"Unit {unit_number} not found in level {level_number}")
        lesson = unit.consume_session(lesson_number, session_id)
        return lesson

    def complete_lesson(self, level_number: int, unit_number: int, lesson_number: int, session_ids: list[str]) -> LessonProgress:
        level = self._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        unit = level.get_unit(unit_number)
        if not unit:
            raise InvalidProgressError(f"Unit {unit_number} not found in level {level_number}")
        if not session_ids:
            raise InvalidProgressError("Lesson must have at least one session to be completed")
        lesson = unit.complete_lesson(lesson_number, session_ids)
        return lesson

    def complete_unit(self, level_number: int, unit_number: int) -> UnitProgress:
        level = self._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        return level.complete_unit(unit_number)

    def signal_level_ready(self, level_number: int) -> LevelProgress:
        level = self._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        level.signal_ready()
        return level

    def complete_level(self, level_number: int) -> LevelProgress:
        level = self._get_level(level_number)
        if not level:
            raise InvalidProgressError(f"Level {level_number} not found")
        result = level.complete()
        if self._all_levels_completed():
            self.status = ProgressStatus.COMPLETED
            self.completed_at = datetime.now(timezone.utc)
        return result

    def _get_level(self, level_number: int) -> LevelProgress | None:
        for l in self.levels:
            if l.level_number == level_number:
                return l
        return None

    def _all_levels_completed(self) -> bool:
        if not self.levels:
            return False
        return all(l.status == ProgressStatus.COMPLETED for l in self.levels)
