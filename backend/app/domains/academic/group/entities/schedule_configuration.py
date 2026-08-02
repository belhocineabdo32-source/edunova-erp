from dataclasses import dataclass
from uuid import UUID

from app.domains.academic.group.value_objects.session_duration import SessionDuration
from app.domains.academic.group.value_objects.sessions_per_week import SessionsPerWeek
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class ScheduleConfiguration(Entity[UUID]):
    days: list[str]
    start_time: str
    end_time: str
    room: str
    session_duration: SessionDuration | None = None
    sessions_per_week: SessionsPerWeek | None = None
