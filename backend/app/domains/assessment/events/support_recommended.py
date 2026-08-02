from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SupportRecommended(DomainEvent):
    student_id: str
    group_id: str
    recommendation_type: str
    notes: str
