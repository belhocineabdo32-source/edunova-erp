from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CreditTransferred(DomainEvent):
    credit_transfer_id: str
    source_billing_account_id: str
    target_billing_account_id: str
    amount: Money
    authorized_by: str
    transferred_at: datetime
