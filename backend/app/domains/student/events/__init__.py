from __future__ import annotations

from app.domains.student.events.guardian_linked_to_student import (
    GuardianLinkedToStudent,
)
from app.domains.student.events.guardian_registered import GuardianRegistered
from app.domains.student.events.guardian_unlinked_from_student import (
    GuardianUnlinkedFromStudent,
)
from app.domains.student.events.guardian_updated import GuardianUpdated
from app.domains.student.events.student_activated import StudentActivated
from app.domains.student.events.student_created import StudentCreated
from app.domains.student.events.student_deactivated import StudentDeactivated
from app.domains.student.events.student_updated import StudentUpdated

__all__ = [
    "GuardianLinkedToStudent",
    "GuardianRegistered",
    "GuardianUnlinkedFromStudent",
    "GuardianUpdated",
    "StudentActivated",
    "StudentCreated",
    "StudentDeactivated",
    "StudentUpdated",
]
