from __future__ import annotations

import re
from dataclasses import dataclass

from app.domains.shared.guard import Guard
from app.domains.shared.value_object import ValueObject

_USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")


@dataclass(frozen=True, kw_only=True)
class Username(ValueObject):
    value: str

    def __post_init__(self) -> None:
        Guard.against_empty(self.value, "Username")
        if not 3 <= len(self.value) <= 50:
            raise ValueError("Username must be between 3 and 50 characters")
        if not _USERNAME_PATTERN.match(self.value):
            raise ValueError(f"Username contains invalid characters: {self.value!r}")

    def __str__(self) -> str:
        return self.value
