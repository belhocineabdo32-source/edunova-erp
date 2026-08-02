from dataclasses import dataclass
from datetime import date

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Holiday(Entity[str]):
    schedule_id: str = ""
    date: date | None = None
    name: str = ""
    is_recurring_yearly: bool = False
