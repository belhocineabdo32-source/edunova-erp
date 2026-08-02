from dataclasses import dataclass, field
from datetime import datetime

from app.domains.shared.entity import Entity
from app.domains.shared.identifier import EnrollmentId


@dataclass(kw_only=True)
class GroupAssignment(Entity[str]):
    enrollment_id: EnrollmentId = field(default_factory=lambda: EnrollmentId(""))
    group_id: str = ""
    assigned_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
