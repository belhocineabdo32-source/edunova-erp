from __future__ import annotations

from typing import ClassVar


class SessionStatus:
    OPEN = "OPEN"
    RECEIVING_PAYMENTS = "RECEIVING_PAYMENTS"
    CLOSED = "CLOSED"
    AUDITED = "AUDITED"
    NEEDS_INVESTIGATION = "NEEDS_INVESTIGATION"
    RECONCILED = "RECONCILED"

    _transitions: ClassVar[dict[str, set[str]]] = {
        OPEN: {RECEIVING_PAYMENTS},
        RECEIVING_PAYMENTS: {CLOSED},
        CLOSED: {AUDITED, NEEDS_INVESTIGATION},
        AUDITED: {RECONCILED},
        NEEDS_INVESTIGATION: {RECONCILED},
    }

    _terminal: ClassVar[set[str]] = {RECONCILED}

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        return target in cls._transitions.get(current, set())

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls._terminal
