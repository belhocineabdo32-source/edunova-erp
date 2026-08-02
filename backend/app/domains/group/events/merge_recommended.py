from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class MergeRecommended(DomainEvent):
    group_id: str
    reason: str
