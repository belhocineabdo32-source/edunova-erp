from __future__ import annotations

from typing import ClassVar


class EnrollmentStatus:
    """Enrollment lifecycle states — ADR-029 §7 (11 states: 8 certified + 3 ratified).

    Transition table is authoritative per ADR-029 §7.2. Terminal states are
    immutable (PROMOTED, TRANSFERRED, WITHDRAWN, FAILED, CANCELLED, COMPLETED).
    """

    PENDING = "PENDING"
    WAITING_PLACEMENT = "WAITING_PLACEMENT"
    WAITING_PAYMENT = "WAITING_PAYMENT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    PROMOTED = "PROMOTED"
    TRANSFERRED = "TRANSFERRED"
    WITHDRAWN = "WITHDRAWN"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"

    # Initial states ratified by ADR-029 §6.3.
    INITIAL_STATES: ClassVar[frozenset[str]] = frozenset(
        {PENDING, WAITING_PLACEMENT, WAITING_PAYMENT}
    )

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        PENDING: {WAITING_PLACEMENT, WAITING_PAYMENT, ACTIVE, CANCELLED},
        WAITING_PLACEMENT: {ACTIVE, WAITING_PAYMENT, CANCELLED},
        WAITING_PAYMENT: {ACTIVE, CANCELLED},
        ACTIVE: {PAUSED, PROMOTED, TRANSFERRED, WITHDRAWN, FAILED, COMPLETED},
        PAUSED: {ACTIVE, COMPLETED, WITHDRAWN, CANCELLED},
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

    @classmethod
    def is_initial(cls, status: str) -> bool:
        return status in cls.INITIAL_STATES
