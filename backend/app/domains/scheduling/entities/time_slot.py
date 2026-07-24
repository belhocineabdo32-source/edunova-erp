from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class TimeSlot:
    id: UUID = field(default_factory=uuid4)
    day: str = ""
    start_time: str = ""
    end_time: str = ""
