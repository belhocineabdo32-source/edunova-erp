from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from app.domains.teacher_assignment.value_objects import AssignmentRole, CapabilityStatus


@dataclass(frozen=True)
class GroupTeacherAssignmentDTO:
    id: str
    tenant_id: str
    group_id: str
    teacher_id: str
    role: AssignmentRole
    effective_from: date
    effective_to: date | None = None
    notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1


@dataclass(frozen=True)
class TeacherSubjectCapabilityDTO:
    id: str
    tenant_id: str
    teacher_id: str
    subject_id: str
    effective_from: date
    effective_to: date | None = None
    status: CapabilityStatus = CapabilityStatus.ACTIVE
    verified_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    version: int = 1
