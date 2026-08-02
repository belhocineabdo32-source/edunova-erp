from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class ProgramCode(ValueObject):
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Program code must not be empty")
        if len(self.value) > 20:
            raise ValueError("Program code must not exceed 20 characters")

    def __str__(self) -> str:
        return self.value
