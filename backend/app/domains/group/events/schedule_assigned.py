from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ScheduleAssigned(DomainEvent):
    group_id: str
    days: tuple[str, ...]
    time_slot: str
    room: str
