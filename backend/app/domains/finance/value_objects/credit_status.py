from __future__ import annotations

from typing import ClassVar


class CreditStatus:
    CREATED = "CREATED"
    APPLIED_TO_PAYMENT_REQUEST = "APPLIED_TO_PAYMENT_REQUEST"
    TRANSFERRED = "TRANSFERRED"
    CONSUMED = "CONSUMED"
    EXPIRED = "EXPIRED"

    _transitions: ClassVar[dict[str, set[str]]] = {
        CREATED: {APPLIED_TO_PAYMENT_REQUEST, TRANSFERRED, EXPIRED},
        APPLIED_TO_PAYMENT_REQUEST: {CONSUMED},
        TRANSFERRED: {CONSUMED},
    }

    _terminal: ClassVar[set[str]] = {CONSUMED, EXPIRED}

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        return target in cls._transitions.get(current, set())

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls._terminal
