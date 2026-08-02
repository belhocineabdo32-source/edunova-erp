from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class PaymentAllocation(Entity[str]):
    payment_id: str
    amount: Money
    allocated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
