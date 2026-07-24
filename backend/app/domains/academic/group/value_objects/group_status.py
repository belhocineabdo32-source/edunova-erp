from typing import ClassVar


class GroupStatus:
    PENDING_TEACHER = "PENDING_TEACHER"
    PENDING_SCHEDULE = "PENDING_SCHEDULE"
    OPEN = "OPEN"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        PENDING_TEACHER: {PENDING_SCHEDULE, OPEN},
        PENDING_SCHEDULE: {OPEN, PENDING_TEACHER},
        OPEN: {ACTIVE, ARCHIVED},
        ACTIVE: {COMPLETED, ARCHIVED},
        COMPLETED: {ARCHIVED},
        ARCHIVED: set(),
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())
