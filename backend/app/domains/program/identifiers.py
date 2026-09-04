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


class CurriculumId(Identifier[str]):
    """ADR-044 Phase 1 (Q1) — strongly typed curriculum identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "CurriculumId")
        super().__init__(value)


class ScopeId(Identifier[str]):
    """ADR-044 Phase 1 (Q3) — strongly typed scope identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "ScopeId")
        super().__init__(value)


class BookSourceBookId(Identifier[str]):
    """ADR-044 Phase 2 — strongly typed publisher source-book identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BookSourceBookId")
        super().__init__(value)


class BookProductId(Identifier[str]):
    """ADR-044 Phase 2 — operational book-product VERSION identifier (the
    stable logical product is ``entity_id``; versions are the rows)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BookProductId")
        super().__init__(value)


class BookPackageId(Identifier[str]):
    """ADR-044 Phase 2 — book-package VERSION identifier."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "BookPackageId")
        super().__init__(value)
