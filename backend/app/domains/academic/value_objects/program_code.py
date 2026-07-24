from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ProgramCode:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Program code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Program code must not exceed 20 characters")
        if not re.match(r"^[A-Za-z0-9_-]+$", self.value):
            raise ValueError(
                "Program code must contain only letters, digits, underscores, and hyphens"
            )

    def __str__(self) -> str:
        return self.value
