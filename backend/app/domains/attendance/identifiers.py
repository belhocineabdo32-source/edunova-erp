from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class AttendanceRecordId(Identifier[str]):
    """Strongly typed attendance-record identifier (ADR-032 §4.2).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (ADR-031 §15 precedent: ``LevelId`` in-domain).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AttendanceRecordId")
        super().__init__(value)


class LearningSessionId(Identifier[str]):
    """Strongly typed learning-session identifier (ADR-032 §4.3)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "LearningSessionId")
        super().__init__(value)
