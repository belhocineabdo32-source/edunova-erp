from dataclasses import dataclass
from datetime import date


@dataclass
class AcademicYear:
    id: str
    code: str
    name: str
    start_date: date
    end_date: date
    is_active: bool = True
