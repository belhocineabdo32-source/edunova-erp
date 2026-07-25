from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.domains.shared import DomainEvent


@dataclass(frozen=True)
class ContractTerminated(DomainEvent):
    contract_id: str
    student_id: str
    reason: str
    terminated_at: datetime
    event_id: uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
