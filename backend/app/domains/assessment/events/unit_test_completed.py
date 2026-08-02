from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class UnitTestCompleted(DomainEvent):
    assessment_id: str
    group_id: str
    unit_number: int
    level_number: int
