from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared import ValueObject


@dataclass(frozen=True, kw_only=True)
class Balance(ValueObject):
    amount: Decimal
    currency: str = "DZD"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))
        if not self.currency.strip():
            raise ValueError("Currency cannot be empty")

    def is_zero(self) -> bool:
        return self.amount == 0

    def is_positive(self) -> bool:
        return self.amount > 0

    def is_negative(self) -> bool:
        return self.amount < 0
