from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class UnitTestPassed(DomainEvent):
    group_id: str
    unit_number: int
    level_number: int
    passed_at: datetime
