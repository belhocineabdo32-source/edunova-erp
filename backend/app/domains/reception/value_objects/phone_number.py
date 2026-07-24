from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PhoneNumber:
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Phone number must not be empty")
        if not re.match(r"^\+?[1-9]\d{6,14}$", self.value):
            raise ValueError(
                "Phone number must be a valid international format (6-15 digits)"
            )

    def __str__(self) -> str:
        return self.value
