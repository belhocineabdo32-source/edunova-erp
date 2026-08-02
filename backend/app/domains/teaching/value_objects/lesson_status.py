from __future__ import annotations

from typing import ClassVar

from app.domains.teaching.exceptions.invalid_lesson_state import InvalidLessonStateError


class LessonStatus:
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    POSTPONED = "POSTPONED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        SCHEDULED: {IN_PROGRESS, CANCELLED, POSTPONED},
        IN_PROGRESS: {COMPLETED, CANCELLED},
        COMPLETED: set(),
        CANCELLED: set(),
        POSTPONED: {SCHEDULED},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())

    @classmethod
    def validate_transition(cls, current: str, target: str) -> None:
        if not cls.can_transition_to(current, target):
            raise InvalidLessonStateError(current, target)

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return set(cls._valid_transitions.keys())

    @classmethod
    def terminal_statuses(cls) -> set[str]:
        return {s for s, targets in cls._valid_transitions.items() if not targets}

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls.terminal_statuses()
