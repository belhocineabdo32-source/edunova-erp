from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class SessionsPerWeek(ValueObject):
    count: int

    def __post_init__(self) -> None:
        if self.count < 1:
            raise ValueError("Sessions per week must be at least 1")
        if self.count > 7:
            raise ValueError("Sessions per week must not exceed 7")
