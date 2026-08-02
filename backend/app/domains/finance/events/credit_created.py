from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CreditCreated(DomainEvent):
    billing_account_id: str
    amount: Money
    source: str
    created_at: datetime
