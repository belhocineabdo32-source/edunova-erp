from __future__ import annotations

from typing import ClassVar


class EnrollmentStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    PROMOTED = "PROMOTED"
    TRANSFERRED = "TRANSFERRED"
    WITHDRAWN = "WITHDRAWN"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        PENDING: {ACTIVE, CANCELLED},
        ACTIVE: {PROMOTED, TRANSFERRED, WITHDRAWN, FAILED, COMPLETED},
        PROMOTED: set(),
        TRANSFERRED: set(),
        WITHDRAWN: set(),
        FAILED: set(),
        CANCELLED: set(),
        COMPLETED: set(),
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
