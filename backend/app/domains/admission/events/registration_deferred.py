from dataclasses import dataclass
from datetime import datetime

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RegistrationDeferred(DomainEvent):
    request_id: str
    reason: str
    defer_until: datetime | None = None
