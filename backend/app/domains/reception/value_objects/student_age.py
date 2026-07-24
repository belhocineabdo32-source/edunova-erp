from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StudentAge:
    years: int

    def __post_init__(self) -> None:
        if self.years < 2:
            raise ValueError("Student age must be at least 2 years")
        if self.years > 20:
            raise ValueError("Student age must not exceed 20 years")

    def __str__(self) -> str:
        return f"{self.years} years"
