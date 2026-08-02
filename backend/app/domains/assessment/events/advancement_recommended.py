from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdvancementRecommended(DomainEvent):
    student_id: str
    group_id: str
    recommended_next_unit: int | None = None
    recommended_next_level: int | None = None
