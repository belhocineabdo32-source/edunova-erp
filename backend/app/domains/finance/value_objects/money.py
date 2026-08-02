from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared import ValueObject

Number = int | float | Decimal


@dataclass(frozen=True, kw_only=True)
class Money(ValueObject):
    amount: Decimal
    currency: str = "DZD"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))
        if self.amount < 0:
            raise ValueError(f"Money amount cannot be negative, got {self.amount}")
        if not self.currency.strip():
            raise ValueError("Currency cannot be empty")

    def __add__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} to {other.currency}")
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __sub__(self, other: Money) -> Money:
        if self.currency != other.currency:
            raise ValueError(f"Cannot subtract {self.currency} from {other.currency}")
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def __mul__(self, factor: Number) -> Money:
        return Money(amount=self.amount * Decimal(str(factor)), currency=self.currency)

    def is_zero(self) -> bool:
        return self.amount == 0

    def is_positive(self) -> bool:
        return self.amount > 0

    @staticmethod
    def zero() -> Money:
        return Money(amount=Decimal(0))
