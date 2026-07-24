from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class BookPrice:
    amount: Decimal
    currency: str = "DZD"

    def __post_init__(self) -> None:
        if self.amount < Decimal(0):
            raise ValueError("Book price must not be negative")
        if not self.currency or not self.currency.strip():
            raise ValueError("Currency must not be empty")

    def __str__(self) -> str:
        return f"{self.amount:.2f} {self.currency}"
