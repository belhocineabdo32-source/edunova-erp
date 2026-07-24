from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class TeacherReplacement:
    id: UUID = field(default_factory=uuid4)
    session_id: UUID | None = None
    schedule_id: str = ""
    original_teacher_id: str = ""
    replacement_teacher_id: str = ""
    reason: str = ""
