from typing import ClassVar


class EnrollmentStatus:
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    TRANSFERRED = "TRANSFERRED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        ACTIVE: {CANCELLED, COMPLETED, TRANSFERRED},
        CANCELLED: set(),
        COMPLETED: set(),
        TRANSFERRED: {ACTIVE},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())
