from __future__ import annotations

from typing import ClassVar


class AdmissionStatus:
    NEW = "NEW"
    WAITING = "WAITING"
    CONTACT_SCHEDULED = "CONTACT_SCHEDULED"
    CONTACTED = "CONTACTED"
    CONFIRMED = "CONFIRMED"
    DEFERRED = "DEFERRED"
    DECLINED = "DECLINED"
    CANCELLED = "CANCELLED"
    ENROLLED = "ENROLLED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        NEW: {WAITING, CANCELLED},
        WAITING: {CONTACT_SCHEDULED, CANCELLED},
        CONTACT_SCHEDULED: {CONTACTED, WAITING, CANCELLED},
        CONTACTED: {CONFIRMED, DEFERRED, DECLINED, WAITING, CANCELLED},
        DEFERRED: {WAITING, CANCELLED},
        CONFIRMED: {ENROLLED, CANCELLED},
        DECLINED: set(),
        CANCELLED: set(),
        ENROLLED: set(),
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())

    @classmethod
    def valid_statuses(cls) -> set[str]:
        return set(cls._valid_transitions.keys())
