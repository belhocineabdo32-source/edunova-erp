from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class LessonCompletion:
    lesson_number: int
    unit_number: int
    level_number: int
    completed_at: datetime
    session_ids: tuple[str, ...]

    @classmethod
    def create(
        cls,
        lesson_number: int,
        unit_number: int,
        level_number: int,
        session_ids: list[str],
    ) -> LessonCompletion:
        return cls(
            lesson_number=lesson_number,
            unit_number=unit_number,
            level_number=level_number,
            completed_at=datetime.now(timezone.utc),
            session_ids=tuple(session_ids),
        )
