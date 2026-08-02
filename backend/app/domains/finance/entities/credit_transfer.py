from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class CreditTransfer(Entity[str]):
    target_billing_account_id: str
    amount: Money
    authorized_by: str
    transferred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
