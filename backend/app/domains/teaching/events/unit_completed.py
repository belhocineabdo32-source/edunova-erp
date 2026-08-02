from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class UnitCompleted(DomainEvent):
    lesson_id: str
    program_code: str
    level_code: str
    unit_number: int
    completed_at: datetime
