from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ScheduleCreated(DomainEvent):
    schedule_id: str
    group_id: str
