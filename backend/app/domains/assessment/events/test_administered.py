from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TestAdministered(DomainEvent):
    assessment_id: str
    teacher_id: str
    assessment_type: AssessmentType
    administered_at: datetime
    student_ids: tuple[str, ...]
