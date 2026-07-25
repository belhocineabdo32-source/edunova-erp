from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.shared import DomainEvent


@dataclass(frozen=True)
class PaymentRecorded(DomainEvent):
    payment_id: str
    invoice_id: str
    amount: float
    payment_method: PaymentMethod
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
