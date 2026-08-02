from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.money import Money
from app.domains.shared.entity import Entity


@dataclass(kw_only=True)
class CashMovement(Entity[str]):
    type: CashMovementType
    amount: Money
    payment_id: str | None = None
    recorded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    recorded_by: str = ""
    notes: str | None = None
