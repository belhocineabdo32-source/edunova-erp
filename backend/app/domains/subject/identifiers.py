from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class SubjectId(Identifier[str]):
    """Strongly typed subject identifier (ADR-036 §4).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-031/032/033/034/035 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "SubjectId")
        super().__init__(value)