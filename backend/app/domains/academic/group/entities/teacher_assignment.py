from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class TeacherAssignment:
    id: UUID = field(default_factory=uuid4)
    group_id: str = ""
    teacher_id: str = ""
    assigned_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
