from __future__ import annotations

from typing import ClassVar


class ProgramStatus:
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        DRAFT: {ACTIVE},
        ACTIVE: {ARCHIVED},
        ARCHIVED: {ACTIVE},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())
