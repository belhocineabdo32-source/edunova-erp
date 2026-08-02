from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.assessment.value_objects.assessment_type import AssessmentType
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Retake(Entity[str]):
    assessment_id: str
    student_id: str
    assessment_type: AssessmentType
    reason: str = ""
    approved_by: str = ""
    retake_date: datetime | None = None
    is_approved: bool = False
    requested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
