from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RecommendationGenerated(DomainEvent):
    request_id: str
    recommended_by: str
    notes: str
