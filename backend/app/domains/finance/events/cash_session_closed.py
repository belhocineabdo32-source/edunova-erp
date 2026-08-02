from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CashSessionClosed(DomainEvent):
    session_id: str
    closing_balance: Money
    expected_balance: Money
    variance: Money
    closed_at: datetime
