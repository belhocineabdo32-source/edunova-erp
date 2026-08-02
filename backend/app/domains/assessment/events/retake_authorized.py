from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RetakeAuthorized(DomainEvent):
    original_assessment_id: str
    retake_assessment_id: str
    authorized_by: str
    assessment_type: AssessmentType
