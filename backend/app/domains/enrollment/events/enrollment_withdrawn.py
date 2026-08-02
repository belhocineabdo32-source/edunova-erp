from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import EnrollmentId


@dataclass(frozen=True, kw_only=True)
class EnrollmentWithdrawn(DomainEvent):
    enrollment_id: EnrollmentId
    student_id: str
    group_id: str | None
    level_code: str
    reason: str
