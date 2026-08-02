from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentRecorded(DomainEvent):
    payment_id: str
    billing_account_id: str
    amount: Money
    method: str
    cash_session_id: str | None = None
    received_by: str = ""
    received_at: datetime | None = None
