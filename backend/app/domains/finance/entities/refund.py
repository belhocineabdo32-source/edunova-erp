from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.refund_type import RefundType
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class Refund(Entity[str]):
    amount: Money
    type: RefundType
    reason: str
    authorized_by: str
    processed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
