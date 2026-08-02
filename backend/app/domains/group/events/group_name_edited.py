from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GroupNameEdited(DomainEvent):
    group_id: str
    old_name: str
    new_name: str
