from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LevelCode:
    """Ratified value object (ADR-031 §4.3) — non-empty, ≤20 chars.

    Production ``levels.code`` is VARCHAR(20) NOT NULL — the island's nullable
    ``LevelCode`` is rejected (ADR-031 §9 forbidden vocabulary).
    """

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Level code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Level code must be at most 20 characters")