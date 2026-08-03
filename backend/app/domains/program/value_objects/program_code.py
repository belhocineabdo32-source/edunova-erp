from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProgramCode:
    """Ratified value object (ADR-031 §4.2) — non-empty, ≤20 chars.

    Matches production ``programs.code`` VARCHAR(20) NOT NULL (zero
    translation; the island's global uniqueness check is rejected — uniqueness
    is per-tenant at the repository/application layer).
    """

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Program code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Program code must be at most 20 characters")