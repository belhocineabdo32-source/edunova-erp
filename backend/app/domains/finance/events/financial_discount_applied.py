from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class FinancialDiscountApplied(DomainEvent):
    discount_id: str
    payment_request_id: str
    type: str
    value: Money | float
    reason: str
    authorized_by: str
    applied_at: datetime
