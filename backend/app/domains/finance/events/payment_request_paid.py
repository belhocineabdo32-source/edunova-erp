from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRequestPaid(DomainEvent):
    payment_request_id: str
    paid_at: datetime
    paid_amount: Money
    method: str
