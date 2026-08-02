from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SessionsGenerated(DomainEvent):
    schedule_id: str
    group_id: str
    session_count: int
    start_date: str
    end_date: str
