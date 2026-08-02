from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class PricePolicy(Entity[UUID]):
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
