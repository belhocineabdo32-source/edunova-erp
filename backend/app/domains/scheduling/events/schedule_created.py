from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduleCreated:
    schedule_id: str
    group_id: str
