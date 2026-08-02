from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ProgressTestCompleted(DomainEvent):
    assessment_id: str
    group_id: str
    unit_range: str
    completed_at: datetime
