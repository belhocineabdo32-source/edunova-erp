from dataclasses import dataclass
from decimal import Decimal


@dataclass
class PricePolicy:
    monthly_price: Decimal
    book_price: Decimal
    currency: str = "DZD"

    def __post_init__(self) -> None:
        if self.monthly_price < Decimal(0):
            raise ValueError("Monthly price must not be negative")
        if self.book_price < Decimal(0):
            raise ValueError("Book price must not be negative")
        if not self.currency or not self.currency.strip():
            raise ValueError("Currency must not be empty")
