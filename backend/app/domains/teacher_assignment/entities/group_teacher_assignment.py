from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from app.domains.teacher_assignment.identifiers import GroupTeacherAssignmentId
from app.domains.teacher_assignment.value_objects import AssignmentRole


@dataclass(kw_only=True)
class GroupTeacherAssignment:
    """RATIFIED Teacher -> Group canonical planning/assignment (R2/R3/R4).

    Interval-based (``effective_from``/``effective_to``; NULL ``effective_to``
    = current/open). Historical preservation: a teacher change closes the
    current interval (``close()``) and a new row is created — a closed
    assignment is never mutated or deleted. Roles are exactly PRIMARY /
    CO_TEACHER / SUBSTITUTE (R3). Tenant-owned (R14).
    """

    id: GroupTeacherAssignmentId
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
    _base_version: int = field(default=0, repr=False)

    @staticmethod
    def create(
        *,
        tenant_id: str,
        group_id: str,
        teacher_id: str,
        role: AssignmentRole,
        effective_from: date,
        effective_to: date | None = None,
        notes: str | None = None,
        assignment_id: GroupTeacherAssignmentId | None = None,
    ) -> "GroupTeacherAssignment":
        """Create an assignment. ``effective_to`` (when present) must be in
        the future of ``effective_from``."""
        role = AssignmentRole(role)
        if effective_to is not None and effective_to < effective_from:
            raise ValueError("effective_to cannot precede effective_from")
        now = datetime.now(UTC)
        return GroupTeacherAssignment(
            id=assignment_id or GroupTeacherAssignmentId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            group_id=group_id,
            teacher_id=teacher_id,
            role=role,
            effective_from=effective_from,
            effective_to=effective_to,
            notes=notes,
            created_at=now,
            updated_at=now,
            version=1,
            _base_version=0,
        )

    def close(self, effective_to: date) -> None:
        """Close an OPEN interval (R4). Never closes/mutates history."""
        if self.effective_to is not None:
            raise ValueError("assignment is already closed (historical)")
        if effective_to < self.effective_from:
            raise ValueError("effective_to cannot precede effective_from")
        self.effective_to = effective_to
        self.updated_at = datetime.now(UTC)
        self.version += 1

    def is_open(self) -> bool:
        return self.effective_to is None
