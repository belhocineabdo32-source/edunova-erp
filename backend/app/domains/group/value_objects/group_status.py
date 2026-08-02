from __future__ import annotations

from typing import ClassVar


class GroupStatus:
    PLANNED = "PLANNED"
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        PLANNED: {ACTIVE, CANCELLED},
        ACTIVE: {INACTIVE, CLOSED},
        INACTIVE: {ACTIVE, CLOSED},
        CLOSED: set(),
        CANCELLED: set(),
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return set(cls._valid_transitions.keys())
