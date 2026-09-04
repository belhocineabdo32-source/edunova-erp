from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class GroupTeacherAssignmentId(Identifier[str]):
    """Strongly typed identifier for a Teacher -> Group assignment."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "GroupTeacherAssignmentId")
        super().__init__(value)


class TeacherSubjectCapabilityId(Identifier[str]):
    """Strongly typed identifier for a Teacher -> Subject capability."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "TeacherSubjectCapabilityId")
        super().__init__(value)
