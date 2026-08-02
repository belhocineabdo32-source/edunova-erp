from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRequestCreated(DomainEvent):
    payment_request_id: str
    billing_account_id: str
    enrollment_id: str
    group_id: str
    period_start: datetime
    period_end: datetime
    due_date: datetime
    subtotal: Money
    status: str = "DRAFT"
