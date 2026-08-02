from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherAssigned(DomainEvent):
    group_id: str
    teacher_id: str
    assigned_at: datetime
