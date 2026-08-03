from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class LevelId(Identifier[str]):
    """Strongly typed level identifier (ADR-031 §4.3).

    ``ProgramId`` is reused from the Shared Kernel (already frozen there —
    ADR-024; ADR-031 requires zero Shared Kernel changes, so the Level id is
    defined in-domain, subclassing the Shared Kernel ``Identifier``).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "LevelId")
        super().__init__(value)