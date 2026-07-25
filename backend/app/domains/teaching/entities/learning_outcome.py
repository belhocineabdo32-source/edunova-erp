from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.value_objects.outcome_status import OutcomeStatus


@dataclass
class LearningOutcome:
    outcome_id: str
    student_id: str
    objective_id: str
    lesson_number: int
    unit_number: int
    level_number: int
    status: OutcomeStatus
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def update_status(self, status: OutcomeStatus) -> None:
        self.status = status
        self.recorded_at = datetime.now(timezone.utc)
