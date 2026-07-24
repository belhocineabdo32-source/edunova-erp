from typing import ClassVar


class SessionStatus:
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    MAKEUP = "MAKEUP"
    CARRIED_FORWARD = "CARRIED_FORWARD"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        SCHEDULED: {COMPLETED, CANCELLED, MAKEUP, CARRIED_FORWARD},
        COMPLETED: set(),
        CANCELLED: {MAKEUP, CARRIED_FORWARD},
        MAKEUP: {COMPLETED, CANCELLED},
        CARRIED_FORWARD: {COMPLETED, CANCELLED},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())
