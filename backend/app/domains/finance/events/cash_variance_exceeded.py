from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CashVarianceExceeded(DomainEvent):
    session_id: str
    cashier_id: str
    expected_amount: Money
    actual_amount: Money
    variance: Money
    threshold: float
    closed_at: datetime
