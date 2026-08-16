from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CurriculumCode:
    """ADR-044 Phase 1 (Q1) — non-empty, ≤20 chars. Matches
    ``curricula.code`` VARCHAR(20) NOT NULL (Program/Level value-object
    convention)."""

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Curriculum code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Curriculum code must be at most 20 characters")
