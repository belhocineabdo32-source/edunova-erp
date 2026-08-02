from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class Score(ValueObject):
    value: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.value, Decimal):
            raise ValueError(f"Score must be a Decimal, got {type(self.value)}")
        if self.value < Decimal("0.00") or self.value > Decimal("100.00"):
            raise ValueError(f"Score must be between 0.00 and 100.00, got {self.value}")
