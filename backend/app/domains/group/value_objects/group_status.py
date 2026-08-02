from __future__ import annotations

from enum import Enum


class GroupStatus(str, Enum):
    """Production status vocabulary — exact PG enum ``groupstatus`` NAME tokens
    (ADR-030 §4/§5, zero translation; storage vocabulary freeze RR-2).

    Note: Python enum members ARE the storage tokens (value == name), so the
    mapper stores ``status.value`` directly — no translation layer.
    """

    PLANNING = "PLANNING"
    OPEN = "OPEN"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"

    @classmethod
    def can_transition_to(cls, current: GroupStatus, target: GroupStatus) -> bool:
        """Ratified transition matrix (ADR-030 §5)."""
        matrix: dict[GroupStatus, frozenset[GroupStatus]] = {
            cls.PLANNING: frozenset({cls.OPEN}),
            cls.OPEN: frozenset({cls.ACTIVE, cls.COMPLETED}),
            cls.ACTIVE: frozenset({cls.PAUSED, cls.COMPLETED}),
            cls.PAUSED: frozenset({cls.ACTIVE, cls.COMPLETED}),
            cls.COMPLETED: frozenset({cls.ARCHIVED}),
            cls.ARCHIVED: frozenset(),  # terminal
        }
        return target in matrix.get(current, frozenset())
