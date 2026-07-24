from dataclasses import dataclass


@dataclass(frozen=True)
class SessionsGenerated:
    schedule_id: str
    group_id: str
    session_count: int
    start_date: str
    end_date: str
