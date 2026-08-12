from __future__ import annotations

from app.domains.teachers.events.teacher_created import TeacherCreated
from app.domains.teachers.events.teacher_deactivated import (
    TeacherDeactivated,
)
from app.domains.teachers.events.teacher_reactivated import (
    TeacherReactivated,
)
from app.domains.teachers.events.teacher_updated import TeacherUpdated

__all__ = [
    "TeacherCreated",
    "TeacherDeactivated",
    "TeacherReactivated",
    "TeacherUpdated",
]
