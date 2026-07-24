from dataclasses import dataclass

from app.domains.academic.group.value_objects.session_duration import SessionDuration
from app.domains.academic.group.value_objects.sessions_per_week import SessionsPerWeek


@dataclass
class ScheduleConfiguration:
    days: list[str]
    start_time: str
    end_time: str
    room: str
    session_duration: SessionDuration | None = None
    sessions_per_week: SessionsPerWeek | None = None
