from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CapacityAdjusted(DomainEvent):
    group_id: str
    new_capacity: int
    reason: str
