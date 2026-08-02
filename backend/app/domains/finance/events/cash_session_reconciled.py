from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.finance.value_objects.money import Money
from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CashSessionReconciled(DomainEvent):
    session_id: str
    reconciled_by: str
    reconciled_at: datetime
    final_variance: Money
