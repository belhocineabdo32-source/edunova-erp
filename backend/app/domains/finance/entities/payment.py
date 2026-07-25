from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod


@dataclass
class Payment:
    payment_id: str
    invoice_id: str
    amount: Money
    payment_method: PaymentMethod
    recorded_by: str = ""
    paid_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
