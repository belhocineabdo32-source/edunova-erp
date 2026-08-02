from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LessonPostponed(DomainEvent):
    lesson_id: str
    group_id: str
    lesson_number: int
    reason: str | None = None
