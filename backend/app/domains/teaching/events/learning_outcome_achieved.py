from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.teaching.value_objects.outcome_status import OutcomeStatus


@dataclass(frozen=True)
class LearningOutcomeAchieved:
    outcome_id: str
    student_id: str
    objective_id: str
    lesson_number: int
    status: OutcomeStatus
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
