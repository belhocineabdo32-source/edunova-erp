from __future__ import annotations

from typing import ClassVar


class AttendanceStatus:
    RECORDING = "RECORDING"
    PUBLISHED = "PUBLISHED"
    CORRECTED = "CORRECTED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        RECORDING: {PUBLISHED},
        PUBLISHED: {CORRECTED},
        CORRECTED: {PUBLISHED},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return set(cls._valid_transitions.keys())
