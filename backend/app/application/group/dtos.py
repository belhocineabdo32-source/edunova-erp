from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GroupDTO:
    id: str
    tenant_id: str
    subject_id: str
    program_id: str
    level_id: str
    code: str
    name: str
    branch: str | None
    min_capacity: int
    max_capacity: int
    status: str
    is_active: bool
    version: int
    created_at: datetime | None = None
    created_by: str | None = None
    updated_at: datetime | None = None
    updated_by: str | None = None
