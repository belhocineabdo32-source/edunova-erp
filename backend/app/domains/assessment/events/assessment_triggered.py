from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentTriggered(DomainEvent):
    assessment_id: str
    group_id: str
    assessment_type: AssessmentType
    unit_number: int | None = None
    level_number: int | None = None
