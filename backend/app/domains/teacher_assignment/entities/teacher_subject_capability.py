from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from app.domains.teacher_assignment.identifiers import TeacherSubjectCapabilityId
from app.domains.teacher_assignment.value_objects import CapabilityStatus


@dataclass(kw_only=True)
class TeacherSubjectCapability:
    """RATIFIED Teacher -> Subject capability (R1).

    Whether a teacher is academically capable/authorized to teach a Subject.
    Interval-based and historical (no destructive overwrite); tenant-owned
    (R14). This does NOT by itself grant the teacher any Group access.
    """

    id: TeacherSubjectCapabilityId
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
    _base_version: int = field(default=0, repr=False)

    @staticmethod
    def create(
        *,
        tenant_id: str,
        teacher_id: str,
        subject_id: str,
        effective_from: date,
        effective_to: date | None = None,
        status: CapabilityStatus = CapabilityStatus.ACTIVE,
        verified_by: str | None = None,
        capability_id: TeacherSubjectCapabilityId | None = None,
    ) -> "TeacherSubjectCapability":
        if effective_to is not None and effective_to < effective_from:
            raise ValueError("effective_to cannot precede effective_from")
        now = datetime.now(UTC)
        return TeacherSubjectCapability(
            id=capability_id or TeacherSubjectCapabilityId(str(uuid.uuid4())),
            tenant_id=tenant_id,
            teacher_id=teacher_id,
            subject_id=subject_id,
            effective_from=effective_from,
            effective_to=effective_to,
            status=CapabilityStatus(status),
            verified_by=verified_by,
            created_at=now,
            updated_at=now,
            version=1,
            _base_version=0,
        )

    def close(self, effective_to: date) -> None:
        if self.effective_to is not None:
            raise ValueError("capability is already closed (historical)")
        if effective_to < self.effective_from:
            raise ValueError("effective_to cannot precede effective_from")
        self.effective_to = effective_to
        self.updated_at = datetime.now(UTC)
        self.version += 1

    def is_open(self) -> bool:
        return self.effective_to is None
