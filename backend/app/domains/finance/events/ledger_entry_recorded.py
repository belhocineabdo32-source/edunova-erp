from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.balance import Balance
from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class LedgerEntryRecorded(DomainEvent):
    entry_id: str
    billing_account_id: str
    entry_type: str
    amount: Money
    description: str
    reference_id: str | None = None
    reference_type: str | None = None
    recorded_at: datetime | None = None
    balance_after: Balance | None = None
