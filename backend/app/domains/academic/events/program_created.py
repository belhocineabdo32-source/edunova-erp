from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class ProgramCreated(DomainEvent):
    program_id: str
    code: str
    name: str
