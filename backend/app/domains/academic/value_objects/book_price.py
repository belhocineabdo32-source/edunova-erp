from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar

from app.domains.shared.value_object import ValueObject


@dataclass(frozen=True, kw_only=True)
class BookPrice(ValueObject):
    amount: Decimal
    currency: str = "DZD"
    _max_amount: ClassVar[Decimal] = Decimal(1_000_000)

    def __post_init__(self) -> None:
        if self.amount < Decimal(0):
            raise ValueError("Book price must not be negative")
        if self.amount > self._max_amount:
            raise ValueError(
                f"Book price must not exceed {self._max_amount} {self.currency}"
            )
        if not self.currency or not self.currency.strip():
            raise ValueError("Currency must not be empty")

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.currency}"
