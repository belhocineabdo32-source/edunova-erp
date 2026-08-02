from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class PassFail(ValueObject):
    value: str

    PASS = "PASS"
    FAIL = "FAIL"

    def __post_init__(self) -> None:
        if self.value not in {self.PASS, self.FAIL}:
            raise ValueError(f"Invalid PassFail value: {self.value}. Must be PASS or FAIL")

    def is_pass(self) -> bool:
        return self.value == self.PASS

    def is_fail(self) -> bool:
        return self.value == self.FAIL

    @classmethod
    def pass_(cls) -> PassFail:
        return PassFail(value=cls.PASS)

    @classmethod
    def fail(cls) -> PassFail:
        return PassFail(value=cls.FAIL)
