from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GroupClosed(DomainEvent):
    group_id: str
    reason: str
