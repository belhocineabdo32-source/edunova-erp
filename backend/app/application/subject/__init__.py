"""Subjects application package (ADR-036 §5).

Ratified surface: CreateSubjectCommand + UpdateSubjectCommand (field
edits + the ``is_active`` lifecycle edge — deactivate replaces delete,
ADR-036 R-1) + ListSubjectsQuery + GetSubjectByIdQuery. The
deactivate-guard (raw COUNT probe over non-terminal enrollments + any
group) enforces the reference-only anchor contract (ADR-036 R-3/R-4) —
Subjects never writes enrollments/groups (single-writer discipline).
"""

from app.application.subject.commands import (
    CreateSubjectCommand,
    UpdateSubjectCommand,
)
from app.application.subject.dtos import SubjectDTO
from app.application.subject.handlers import (
    CreateSubjectHandler,
    GetSubjectByIdHandler,
    ListSubjectsHandler,
    UpdateSubjectHandler,
)
from app.application.subject.queries import (
    GetSubjectByIdQuery,
    ListSubjectsQuery,
)

__all__ = [
    "CreateSubjectCommand",
    "CreateSubjectHandler",
    "GetSubjectByIdHandler",
    "GetSubjectByIdQuery",
    "ListSubjectsHandler",
    "ListSubjectsQuery",
    "SubjectDTO",
    "UpdateSubjectCommand",
    "UpdateSubjectHandler",
]