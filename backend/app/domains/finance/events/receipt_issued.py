from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ReceiptIssued(DomainEvent):
    receipt_number: str
    payment_id: str
    billing_account_id: str
    amount: Money
    issued_at: datetime
