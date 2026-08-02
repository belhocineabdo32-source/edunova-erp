from __future__ import annotations

import re
from dataclasses import dataclass

from app.domains.shared.guard import Guard
from app.domains.shared.value_object import ValueObject

_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


@dataclass(frozen=True, kw_only=True)
class Email(ValueObject):
    value: str

    def __post_init__(self) -> None:
        Guard.against_empty(self.value, "Email")
        if len(self.value) > 254:
            raise ValueError(f"Email exceeds 254 characters: {self.value!r}")
        if not _EMAIL_PATTERN.match(self.value):
            raise ValueError(f"Invalid email address: {self.value!r}")

    def __str__(self) -> str:
        return self.value
