from __future__ import annotations

from typing import ClassVar


class AssessmentStatus:
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    PUBLISHED = "PUBLISHED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        SCHEDULED: {IN_PROGRESS},
        IN_PROGRESS: {COMPLETED, SCHEDULED},
        COMPLETED: {PUBLISHED, IN_PROGRESS},
        PUBLISHED: set(),
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return set(cls._valid_transitions.keys())

    @classmethod
    def terminal_statuses(cls) -> set[str]:
        return {s for s, targets in cls._valid_transitions.items() if not targets}
