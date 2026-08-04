from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class AssessmentId(Identifier[str]):
    """Strongly typed assessment identifier (ADR-034 §5.2).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (ADR-031/032/033 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AssessmentId")
        super().__init__(value)


class AssessmentResultId(Identifier[str]):
    """Strongly typed assessment-result identifier (ADR-034 §5.3)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AssessmentResultId")
        super().__init__(value)


class AssessmentNoteId(Identifier[str]):
    """Strongly typed assessment-note identifier (ADR-034 §5.4)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AssessmentNoteId")
        super().__init__(value)
