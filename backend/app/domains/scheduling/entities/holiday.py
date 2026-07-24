from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4


@dataclass
class Holiday:
    id: UUID = field(default_factory=uuid4)
    schedule_id: str = ""
    date: date | None = None
    name: str = ""
    is_recurring_yearly: bool = False
