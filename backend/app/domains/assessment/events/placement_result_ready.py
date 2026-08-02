from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementResultReady(DomainEvent):
    student_id: str
    suggested_level_id: str
    scores: dict[str, float]
