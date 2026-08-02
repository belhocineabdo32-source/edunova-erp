from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class TeacherReplacement(Entity[str]):
    session_id: UUID | None = None
    schedule_id: str = ""
    original_teacher_id: str = ""
    replacement_teacher_id: str = ""
    reason: str = ""
