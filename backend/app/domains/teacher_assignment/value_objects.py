from __future__ import annotations

from enum import Enum


class AssignmentRole(str, Enum):
    """RATIFIED assignment roles (R3) — exactly PRIMARY/CO_TEACHER/SUBSTITUTE."""

    PRIMARY = "PRIMARY"
    CO_TEACHER = "CO_TEACHER"
    SUBSTITUTE = "SUBSTITUTE"


class CapabilityStatus(str, Enum):
    """Ratified capability status field (R1) — minimal set."""

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
