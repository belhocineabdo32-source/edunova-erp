from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.guard import Guard
from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class PasswordHash(ValueObject):
    value: str

    def __post_init__(self) -> None:
        Guard.against_empty(self.value, "PasswordHash")
        if not self.value.startswith("$"):
            raise ValueError("PasswordHash must use an algorithm prefix (e.g. $argon2id$...)")
        if len(self.value) < 20:
            raise ValueError("PasswordHash is too short")
        if any(ch.isspace() for ch in self.value):
            raise ValueError("PasswordHash must not contain whitespace")

    def __str__(self) -> str:
        return self.value
