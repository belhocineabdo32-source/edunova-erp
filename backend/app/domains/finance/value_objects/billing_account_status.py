from __future__ import annotations

from typing import ClassVar


class BillingAccountStatus:
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    CLOSED = "CLOSED"

    _transitions: ClassVar[dict[str, set[str]]] = {
        ACTIVE: {INACTIVE},
        INACTIVE: {ACTIVE, CLOSED},
    }

    _terminal: ClassVar[set[str]] = {CLOSED}

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        return target in cls._transitions.get(current, set())

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls._terminal
