from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class GroupCode(ValueObject):
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("Group code must not be empty")
        if len(self.value) > 30:
            raise ValueError("Group code must not exceed 30 characters")

    def __str__(self) -> str:
        return self.value
