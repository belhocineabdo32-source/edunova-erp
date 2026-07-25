from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.value_objects.progress_status import ProgressStatus


@dataclass
class LessonProgress:
    lesson_number: int
    status: ProgressStatus = ProgressStatus.IN_PROGRESS
    session_ids: list[str] = field(default_factory=list)
    completed_at: datetime | None = None

    def add_session(self, session_id: str) -> None:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError(
                f"Cannot add session to completed lesson {self.lesson_number}"
            )
        if session_id in self.session_ids:
            raise InvalidProgressError(
                f"Session {session_id} already linked to lesson {self.lesson_number}"
            )
        self.session_ids.append(session_id)

    def mark_completed(self) -> None:
        if self.status == ProgressStatus.COMPLETED:
            raise InvalidProgressError(
                f"Lesson {self.lesson_number} is already completed"
            )
        if not self.session_ids:
            raise InvalidProgressError(
                "Lesson cannot be completed without at least one session"
            )
        self.status = ProgressStatus.COMPLETED
        self.completed_at = datetime.now(timezone.utc)
