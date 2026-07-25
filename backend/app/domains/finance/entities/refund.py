from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money


@dataclass
class Refund:
    refund_id: str
    invoice_id: str
    amount: Money
    reason: str = ""
    approved_by: str = ""
    issued_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
