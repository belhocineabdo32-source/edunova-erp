from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BookCode:
    """ADR-044 Phase 2 — non-empty, ≤20 chars operational code (Program/
    Level/Curriculum value-object convention). Operational codes belong to
    school products/packages — never to publisher source books."""

    value: str

    def __post_init__(self) -> None:
        if not self.value:
            raise ValueError("Book code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Book code must be at most 20 characters")
