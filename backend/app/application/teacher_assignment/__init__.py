"""Teacher Assignment Core — application package (RATIFIED 2026-08-20)."""

from app.application.teacher_assignment.handlers import (
    AssignGroupTeacherHandler,
    EndGroupTeacherAssignmentHandler,
    EndTeacherSubjectCapabilityHandler,
    ListGroupAssignmentsHandler,
    ListTeacherCapabilitiesHandler,
    SetTeacherSubjectCapabilityHandler,
)

__all__ = [
    "AssignGroupTeacherHandler",
    "EndGroupTeacherAssignmentHandler",
    "SetTeacherSubjectCapabilityHandler",
    "EndTeacherSubjectCapabilityHandler",
    "ListGroupAssignmentsHandler",
    "ListTeacherCapabilitiesHandler",
]
