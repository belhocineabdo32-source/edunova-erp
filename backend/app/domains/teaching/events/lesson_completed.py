from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class LessonCompleted:
    group_id: str
    lesson_number: int
    unit_number: int
    level_number: int
    session_ids: tuple[str, ...]
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
