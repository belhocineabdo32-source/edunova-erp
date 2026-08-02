from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LevelCompleted(DomainEvent):
    lesson_id: str
    program_code: str
    level_code: str
    completed_at: datetime
