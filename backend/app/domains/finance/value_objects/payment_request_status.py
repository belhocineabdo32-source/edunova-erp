from __future__ import annotations

from typing import ClassVar


class PaymentRequestStatus:
    DRAFT = "DRAFT"
    SENT = "SENT"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"

    _transitions: ClassVar[dict[str, set[str]]] = {
        DRAFT: {SENT, CANCELLED},
        SENT: {PARTIALLY_PAID, PAID, OVERDUE, CANCELLED},
        PARTIALLY_PAID: {PAID, OVERDUE, CANCELLED},
        PAID: {REFUNDED, CANCELLED},
        OVERDUE: {PAID},
    }

    _terminal: ClassVar[set[str]] = {CANCELLED, REFUNDED}

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        return target in cls._transitions.get(current, set())

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls._terminal

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return {cls.DRAFT, cls.SENT, cls.PARTIALLY_PAID, cls.PAID, cls.OVERDUE, cls.CANCELLED, cls.REFUNDED}
