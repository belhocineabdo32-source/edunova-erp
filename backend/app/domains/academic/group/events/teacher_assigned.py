from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TeacherAssigned:
    group_id: str
    teacher_id: str
    assigned_at: datetime
