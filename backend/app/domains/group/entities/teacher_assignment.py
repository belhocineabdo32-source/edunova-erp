from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class TeacherAssignment(Entity[UUID]):
    teacher_id: str = ""
    teacher_name: str = ""
    from_lesson: int = 1
    assigned_at: datetime | None = None
    assigned_by: str = ""
