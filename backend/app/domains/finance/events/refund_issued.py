from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RefundIssued(DomainEvent):
    refund_id: str
    billing_account_id: str
    payment_request_id: str
    amount: Money
    type: str
    reason: str
    authorized_by: str
    processed_at: datetime
