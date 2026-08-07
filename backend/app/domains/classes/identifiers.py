from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class ClassId(Identifier[str]):
    """Strongly typed class identifier (ADR-039 §6).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-002/003/004/005/006/007/008/009/010/011
    precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "ClassId")
        super().__init__(value)