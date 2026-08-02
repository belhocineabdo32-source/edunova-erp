from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ScheduleUpdated(DomainEvent):
    group_id: str
    days: list[str]
    start_time: str
    end_time: str
    room: str
