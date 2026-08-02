from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentAssessmentSummaryUpdated(DomainEvent):
    student_id: str
    group_id: str
    latest_assessment_id: str
