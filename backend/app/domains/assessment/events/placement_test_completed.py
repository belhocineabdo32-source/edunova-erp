from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementTestCompleted(DomainEvent):
    test_id: str
    student_id: str
    recommended_level_number: int
    total_score: float
