from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentCompleted(DomainEvent):
    assessment_id: str
    completed_by: str
    result_count: int
