from __future__ import annotations

import re
from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class PhoneNumber(ValueObject):
    value: str

    def __post_init__(self) -> None:
        cleaned = re.sub(r"[\s\-\(\)\.]+", "", self.value)
        if not cleaned:
            raise ValueError("Phone number must not be empty")
        if not re.fullmatch(r"\+?\d{7,15}", cleaned):
            raise ValueError(f"Invalid phone number format: {self.value}")
        object.__setattr__(self, "value", cleaned)

    def __str__(self) -> str:
        return self.value
