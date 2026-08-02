from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentPublished(DomainEvent):
    assessment_id: str
    published_by: str
    pass_count: int
    fail_count: int
    total_students: int
