from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PaymentAllocationRecorded(DomainEvent):
    allocation_id: str
    payment_id: str
    payment_request_id: str
    amount: Money
    allocated_at: datetime
