from __future__ import annotations

from typing import ClassVar


class OutstandingStatus:
    BALANCE_DUE = "BALANCE_DUE"
    OVERDUE = "OVERDUE"
    DELINQUENT = "DELINQUENT"
    ATTENDANCE_FREEZE = "ATTENDANCE_FREEZE"
    ENROLLMENT_HOLD = "ENROLLMENT_HOLD"
    WRITTEN_OFF = "WRITTEN_OFF"

    _transitions: ClassVar[dict[str, set[str]]] = {
        BALANCE_DUE: {OVERDUE},
        OVERDUE: {DELINQUENT},
        DELINQUENT: {ATTENDANCE_FREEZE, ENROLLMENT_HOLD, WRITTEN_OFF},
    }

    _terminal: ClassVar[set[str]] = {WRITTEN_OFF}

    @classmethod
    def can_transition(cls, current: str, target: str) -> bool:
        return target in cls._transitions.get(current, set())

    @classmethod
    def is_terminal(cls, status: str) -> bool:
        return status in cls._terminal
