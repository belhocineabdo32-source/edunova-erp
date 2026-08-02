from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class RegistrationConfirmed(DomainEvent):
    request_id: str
    confirmed_by: str
