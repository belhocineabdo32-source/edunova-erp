from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class AcademicYearId(Identifier[str]):
    """Strongly typed academic-year identifier (ADR-038 §4).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (BCMP-006/007/008/009/010 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AcademicYearId")
        super().__init__(value)
