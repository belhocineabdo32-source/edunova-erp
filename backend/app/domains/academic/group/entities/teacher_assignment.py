from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class TeacherAssignment(Entity[UUID]):
    group_id: str = ""
    teacher_id: str = ""
    assigned_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
