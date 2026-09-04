"""Teacher Assignment Core — persistence (RATIFIED 2026-08-20)."""

from app.infrastructure.persistence.teacher_assignment.repositories import (
    SqlAlchemyGroupTeacherAssignmentRepository,
    SqlAlchemyTeacherSubjectCapabilityRepository,
)

__all__ = [
    "SqlAlchemyGroupTeacherAssignmentRepository",
    "SqlAlchemyTeacherSubjectCapabilityRepository",
]
