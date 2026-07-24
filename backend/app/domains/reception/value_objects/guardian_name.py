from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GuardianName:
    first_name: str
    last_name: str

    def __post_init__(self) -> None:
        if not self.first_name or not self.first_name.strip():
            raise ValueError("Guardian first name must not be empty")
        if not self.last_name or not self.last_name.strip():
            raise ValueError("Guardian last name must not be empty")
        if len(self.first_name) > 100:
            raise ValueError("Guardian first name must not exceed 100 characters")
        if len(self.last_name) > 100:
            raise ValueError("Guardian last name must not exceed 100 characters")

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def full_name(self) -> str:
        return str(self)
