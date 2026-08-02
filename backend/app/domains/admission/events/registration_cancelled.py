from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RegistrationCancelled(DomainEvent):
    request_id: str
    reason: str
