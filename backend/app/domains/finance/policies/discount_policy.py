from __future__ import annotations

from dataclasses import dataclass


@dataclass(kw_only=True)
class DiscountPolicy:
    max_percentage_discount: float = 50.0
    max_fixed_discount: float = 5000.0
    require_approval_above_threshold: bool = True
    allowed_discount_types: list[str] | None = None

    def __post_init__(self) -> None:
        if self.allowed_discount_types is None:
            self.allowed_discount_types = ["PERCENTAGE", "FIXED"]

    def validate_discount(self, value: float, discount_type: str) -> bool:
        if discount_type not in (self.allowed_discount_types or []):
            return False
        if discount_type == "PERCENTAGE" and value > self.max_percentage_discount:
            return False
        if discount_type == "FIXED" and value > self.max_fixed_discount:
            return self.require_approval_above_threshold
        return True
