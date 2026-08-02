from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CashSessionAudited(DomainEvent):
    session_id: str
    audited_by: str
    audited_at: datetime
