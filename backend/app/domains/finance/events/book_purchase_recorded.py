from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared import DomainEvent


@dataclass(frozen=True)
class BookPurchaseRecorded(DomainEvent):
    student_id: str
    group_id: str
    book_title: str
    amount: float
    currency: str
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
