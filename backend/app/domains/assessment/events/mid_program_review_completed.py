from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class MidProgramReviewCompleted(DomainEvent):
    assessment_id: str
    group_id: str
    level_number: int
    overall_status: str
