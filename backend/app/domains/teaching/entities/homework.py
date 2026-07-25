from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.exceptions.invalid_progress import InvalidProgressError
from app.domains.teaching.value_objects.homework_status import HomeworkStatus


@dataclass
class Homework:
    homework_id: str
    session_id: str
    group_id: str
    description: str
    due_date: datetime
    student_statuses: dict[str, HomeworkStatus] = field(default_factory=dict)
    assigned_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def record_submission(self, student_id: str) -> None:
        self.student_statuses[student_id] = HomeworkStatus.SUBMITTED

    def mark_completed(self, student_id: str) -> None:
        current = self.student_statuses.get(student_id)
        if current != HomeworkStatus.SUBMITTED:
            raise InvalidProgressError(
                f"Cannot mark homework as completed before submission for student {student_id}"
            )
        self.student_statuses[student_id] = HomeworkStatus.COMPLETED
