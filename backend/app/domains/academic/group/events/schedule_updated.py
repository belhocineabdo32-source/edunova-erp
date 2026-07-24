from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduleUpdated:
    group_id: str
    days: list[str]
    start_time: str
    end_time: str
    room: str
