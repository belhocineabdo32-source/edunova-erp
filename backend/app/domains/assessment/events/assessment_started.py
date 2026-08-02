from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentStarted(DomainEvent):
    assessment_id: str
    started_by: str
