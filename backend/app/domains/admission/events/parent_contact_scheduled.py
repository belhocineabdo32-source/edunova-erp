from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ParentContactScheduled(DomainEvent):
    request_id: str
    scheduled_at: datetime
    scheduled_by: str
