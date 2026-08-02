from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class Grade(ValueObject):
    value: str

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"

    def __post_init__(self) -> None:
        if self.value not in self.valid_grades():
            raise ValueError(f"Invalid grade: {self.value}. Must be one of {self.valid_grades()}")

    @classmethod
    def valid_grades(cls) -> set[str]:
        return {cls.A, cls.B, cls.C, cls.D, cls.F}

    def is_passing(self) -> bool:
        return self.value in {self.A, self.B, self.C}

    @classmethod
    def a(cls) -> Grade:
        return Grade(value=cls.A)

    @classmethod
    def b(cls) -> Grade:
        return Grade(value=cls.B)

    @classmethod
    def c(cls) -> Grade:
        return Grade(value=cls.C)

    @classmethod
    def d(cls) -> Grade:
        return Grade(value=cls.D)

    @classmethod
    def f(cls) -> Grade:
        return Grade(value=cls.F)
