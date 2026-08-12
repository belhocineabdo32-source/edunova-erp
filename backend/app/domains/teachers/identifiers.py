from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class TeacherId(Identifier[str]):
    """Strongly typed teacher identifier (ADR-041 §6).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-002…011/014 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "TeacherId")
        super().__init__(value)
