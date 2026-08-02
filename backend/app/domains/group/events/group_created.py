from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GroupCreated(DomainEvent):
    group_id: str
    name: str
    program_code: str
    level_code: str
