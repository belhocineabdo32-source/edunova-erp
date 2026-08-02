from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRequestOverdue(DomainEvent):
    payment_request_id: str
    due_date: datetime
    outstanding_balance: Money
    overdue_at: datetime
