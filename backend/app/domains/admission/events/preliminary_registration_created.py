from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PreliminaryRegistrationCreated(DomainEvent):
    request_id: str
    student_name: str
    program_code: str
