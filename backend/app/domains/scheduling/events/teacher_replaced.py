from dataclasses import dataclass
from uuid import UUID

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherReplaced(DomainEvent):
    session_id: UUID
    schedule_id: str
    previous_teacher_id: str
    new_teacher_id: str
