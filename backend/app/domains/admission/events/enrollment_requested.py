from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class EnrollmentRequested(DomainEvent):
    request_id: str
    enrolled_by: str
    target_date: datetime | None = None
