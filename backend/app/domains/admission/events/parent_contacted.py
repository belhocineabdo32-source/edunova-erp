from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ParentContacted(DomainEvent):
    request_id: str
    result: str
    contacted_by: str
