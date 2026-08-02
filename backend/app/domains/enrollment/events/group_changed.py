from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import EnrollmentId


@dataclass(frozen=True, kw_only=True)
class GroupChanged(DomainEvent):
    enrollment_id: EnrollmentId
    previous_group_id: str
    new_group_id: str
