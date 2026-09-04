from __future__ import annotations

from datetime import UTC, datetime

from app.domains.teacher_assignment.entities.group_teacher_assignment import (
    GroupTeacherAssignment,
)
from app.domains.teacher_assignment.entities.teacher_subject_capability import (
    TeacherSubjectCapability,
)
from app.domains.teacher_assignment.identifiers import (
    GroupTeacherAssignmentId,
    TeacherSubjectCapabilityId,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole, CapabilityStatus


def row_to_assignment(row) -> GroupTeacherAssignment:
    assignment = GroupTeacherAssignment(
        id=GroupTeacherAssignmentId(row["id"]),
        tenant_id=row["tenant_id"],
        group_id=row["group_id"],
        teacher_id=row["teacher_id"],
        role=AssignmentRole(row["role"]),
        effective_from=row["effective_from"],
        effective_to=row["effective_to"],
        notes=row["notes"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    assignment.version = row["version"]
    assignment._base_version = row["version"]
    return assignment


def assignment_to_row(assignment: GroupTeacherAssignment, *, tenant_id: str) -> dict:
    return {
        "id": str(assignment.id),
        "tenant_id": tenant_id,
        "group_id": assignment.group_id,
        "teacher_id": assignment.teacher_id,
        "role": assignment.role.value,
        "effective_from": assignment.effective_from,
        "effective_to": assignment.effective_to,
        "notes": assignment.notes,
        "version": assignment.version,
        "created_at": assignment.created_at or datetime.now(UTC),
        "updated_at": assignment.updated_at or datetime.now(UTC),
    }


def row_to_capability(row) -> TeacherSubjectCapability:
    capability = TeacherSubjectCapability(
        id=TeacherSubjectCapabilityId(row["id"]),
        tenant_id=row["tenant_id"],
        teacher_id=row["teacher_id"],
        subject_id=row["subject_id"],
        effective_from=row["effective_from"],
        effective_to=row["effective_to"],
        status=CapabilityStatus(row["status"]),
        verified_by=row["verified_by"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
    capability.version = row["version"]
    capability._base_version = row["version"]
    return capability


def capability_to_row(capability: TeacherSubjectCapability, *, tenant_id: str) -> dict:
    return {
        "id": str(capability.id),
        "tenant_id": tenant_id,
        "teacher_id": capability.teacher_id,
        "subject_id": capability.subject_id,
        "effective_from": capability.effective_from,
        "effective_to": capability.effective_to,
        "status": capability.status.value,
        "verified_by": capability.verified_by,
        "version": capability.version,
        "created_at": capability.created_at or datetime.now(UTC),
        "updated_at": capability.updated_at or datetime.now(UTC),
    }
