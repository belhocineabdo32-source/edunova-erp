from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class AdmissionRequestId(Identifier[str]):
    """Strongly typed admission-request identifier (ADR-033 §5.2).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (ADR-031/032 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionRequestId")
        super().__init__(value)


class AdmissionNoteId(Identifier[str]):
    """Strongly typed admission-note identifier (ADR-033 §5.3)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionNoteId")
        super().__init__(value)