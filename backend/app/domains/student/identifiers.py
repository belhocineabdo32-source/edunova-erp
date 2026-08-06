from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class StudentId(Identifier[str]):
    """Strongly typed student identifier (ADR-037 §4).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-006/007/008/009 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "StudentId")
        super().__init__(value)
