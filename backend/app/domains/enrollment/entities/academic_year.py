from dataclasses import dataclass
from datetime import date

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class AcademicYear(Entity[str]):
    code: str
    name: str
    start_date: date
    end_date: date
    is_active: bool = True
