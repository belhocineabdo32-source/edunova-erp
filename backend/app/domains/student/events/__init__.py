from __future__ import annotations

from app.domains.student.events.student_activated import StudentActivated
from app.domains.student.events.student_created import StudentCreated
from app.domains.student.events.student_deactivated import StudentDeactivated
from app.domains.student.events.student_updated import StudentUpdated

__all__ = [
    "StudentActivated",
    "StudentCreated",
    "StudentDeactivated",
    "StudentUpdated",
]