from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(kw_only=True)
class BillingPolicy:
    billing_period_days: int = 30
    payment_due_days: int = 15
    pro_rate_on_activation: bool = True
    auto_send_payment_request: bool = True

    def calculate_due_date(self, from_date: datetime | None = None) -> datetime:
        base = from_date or datetime.now()
        return base + timedelta(days=self.payment_due_days)

    def calculate_pro_rated(self, full_amount: object, remaining_days: int) -> float:
        return remaining_days / self.billing_period_days
