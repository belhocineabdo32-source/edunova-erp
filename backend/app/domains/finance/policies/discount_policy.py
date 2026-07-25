from __future__ import annotations

from app.domains.finance.value_objects.discount_type import DiscountType


class DiscountPolicy:
    def validate_discount(self, value: float, discount_type: DiscountType) -> bool:
        if discount_type == DiscountType.PERCENTAGE:
            return 0 <= value <= 100
        if discount_type == DiscountType.FIXED:
            return value >= 0
        return False

    def requires_approval(self, value: float, discount_type: DiscountType) -> bool:
        return discount_type == DiscountType.PERCENTAGE and value > 50
