from __future__ import annotations

from app.domains.shared.value_object import ValueObject


class LessonNumber(ValueObject):
    value: int

    def __post_init__(self) -> None:
        if self.value < 1:
            raise ValueError(f"Lesson number must be positive, got {self.value}")

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, LessonNumber):
            return NotImplemented
        return self.value < other.value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, LessonNumber):
            return NotImplemented
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __int__(self) -> int:
        return self.value

    def __str__(self) -> str:
        return str(self.value)
