from __future__ import annotations

from dataclasses import dataclass

from app.domains.assessment.value_objects.grade import Grade
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class FinalAssessmentFailed(DomainEvent):
    student_id: str
    group_id: str
    level_number: int
    grade: Grade
