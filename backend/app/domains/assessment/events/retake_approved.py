from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RetakeApproved(DomainEvent):
    assessment_id: str
    student_id: str
    assessment_type: AssessmentType
    approved_by: str
