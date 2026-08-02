from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ResultsPublished(DomainEvent):
    assessment_id: str
    group_id: str
    assessment_type: AssessmentType
    published_at: datetime
