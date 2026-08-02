from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from app.domains.finance.value_objects.discount_type import DiscountType
from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class FinancialDiscount(Entity[str]):
    type: DiscountType
    value: Money | float
    reason: str
    authorized_by: str
    applied_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def calculate_discount_amount(self, subtotal: Money) -> Money:
        if self.type == DiscountType.PERCENTAGE and isinstance(self.value, (int, float)):
            factor = Decimal(str(self.value / 100.0))
            return Money(amount=subtotal.amount * factor)
        if isinstance(self.value, Money):
            return self.value
        return self.value  # type: ignore
