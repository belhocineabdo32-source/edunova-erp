from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class PlacementTest(Entity[str]):
    id: str  # was test_id
    student_id: str
    total_score: float = 0.0
    is_passed: bool = False
    administered_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
