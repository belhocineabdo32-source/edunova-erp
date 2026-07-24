from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class TeacherReplaced:
    session_id: UUID
    schedule_id: str
    previous_teacher_id: str
    new_teacher_id: str
