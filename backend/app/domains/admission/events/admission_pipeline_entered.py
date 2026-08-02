from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AdmissionPipelineEntered(DomainEvent):
    request_id: str
    person_id: str
