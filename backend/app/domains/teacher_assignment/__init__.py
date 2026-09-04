"""Teacher Assignment Core — bound (RATIFIED 2026-08-20). Notation:
`group_teacher_assignment` (R2/R3/R4) and `teacher_subject_capability` (R1)."""

from app.domains.teacher_assignment.entities import GroupTeacherAssignment, TeacherSubjectCapability
from app.domains.teacher_assignment.identifiers import (
    GroupTeacherAssignmentId,
    TeacherSubjectCapabilityId,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole, CapabilityStatus

__all__ = [
    "GroupTeacherAssignment",
    "TeacherSubjectCapability",
    "GroupTeacherAssignmentId",
    "TeacherSubjectCapabilityId",
    "AssignmentRole",
    "CapabilityStatus",
]
