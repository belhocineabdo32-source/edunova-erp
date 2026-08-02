from __future__ import annotations

from dataclasses import dataclass


@dataclass(kw_only=True)
class RefundPolicy:
    full_refund_period_days: int = 7
    partial_refund_percentage: float = 50.0
    require_approval_above_amount: float = 10000.0
    max_refund_per_enrollment: int = 1

    def calculate_refund_amount(self, paid_amount: float, days_since_enrollment: int) -> float:
        if days_since_enrollment <= self.full_refund_period_days:
            return paid_amount
        return paid_amount * (self.partial_refund_percentage / 100.0)
