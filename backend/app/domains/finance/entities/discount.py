from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domains.finance.value_objects.discount_type import DiscountType
from app.domains.finance.value_objects.money import Money


@dataclass
class Discount:
    description: str
    discount_type: DiscountType
    value: float
    approved_by: str = ""
    fixed_amount: Money | None = None

    def apply_to(self, total: Money) -> Money:
        if self.discount_type == DiscountType.PERCENTAGE:
            return total * (Decimal(1) - Decimal(str(self.value)) / Decimal(100))
        if self.fixed_amount:
            return total - self.fixed_amount
        return total - Money(amount=Decimal(str(self.value)), currency=total.currency)
