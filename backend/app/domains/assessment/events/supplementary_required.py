from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SupplementaryRequired(DomainEvent):
    assessment_id: str
    student_id: str
    original_assessment_type: str
    reason: str
    retake_sequence: int
