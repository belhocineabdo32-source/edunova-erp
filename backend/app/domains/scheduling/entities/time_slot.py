from dataclasses import dataclass

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class TimeSlot(Entity[str]):
    day: str = ""
    start_time: str = ""
    end_time: str = ""
