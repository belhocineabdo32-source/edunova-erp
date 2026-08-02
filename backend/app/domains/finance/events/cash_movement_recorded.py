from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CashMovementRecorded(DomainEvent):
    movement_id: str
    session_id: str
    type: str
    amount: Money
    payment_id: str | None = None
    recorded_at: datetime | None = None
    recorded_by: str = ""
