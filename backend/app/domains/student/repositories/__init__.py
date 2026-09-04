from __future__ import annotations

from app.domains.student.repositories.guardian_repository import (
    GuardianRepository,
)
from app.domains.student.repositories.student_guardian_repository import (
    StudentGuardianRepository,
)
from app.domains.student.repositories.student_repository import (
    StudentRepository,
)
from app.domains.student.repositories.student_search_repository import (
    StudentSearchRepository,
)

__all__ = [
    "GuardianRepository",
    "StudentGuardianRepository",
    "StudentRepository",
    "StudentSearchRepository",
]
