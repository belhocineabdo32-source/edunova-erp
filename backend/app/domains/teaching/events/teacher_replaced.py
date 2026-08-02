from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class TeacherReplaced(DomainEvent):
    lesson_id: str
    group_id: str
    lesson_number: int
    original_teacher_id: str
    substitute_teacher_id: str
