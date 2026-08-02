from __future__ import annotations

from dataclasses import dataclass

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RefundProcessed(DomainEvent):
    refund_id: str
    enrollment_id: str
    amount: Money
    type: str
