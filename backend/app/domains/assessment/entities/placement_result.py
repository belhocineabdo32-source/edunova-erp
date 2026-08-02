from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class PlacementResult(Entity[str]):
    placement_test_id: str
    student_id: str
    recommended_level_number: int
    total_score: float
    is_placed: bool = False
    placed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
