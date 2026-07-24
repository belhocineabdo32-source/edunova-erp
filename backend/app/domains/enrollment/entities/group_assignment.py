from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4


@dataclass
class GroupAssignment:
    id: UUID = field(default_factory=uuid4)
    enrollment_id: str = ""
    group_id: str = ""
    assigned_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True
