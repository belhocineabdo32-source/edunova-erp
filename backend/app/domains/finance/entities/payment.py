from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Payment(Entity[str]):
    amount: Money
    method: PaymentMethod = PaymentMethod.CASH
    cash_session_id: str | None = None
    received_by: str = ""
    received_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    receipt_number: str = ""
