from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import EnrollmentId


@dataclass(frozen=True, kw_only=True)
class EnrollmentCreated(DomainEvent):
    enrollment_id: EnrollmentId
    student_id: str
    group_id: str | None
    level_code: str
    # ADR-029 additive fields (BCMP-002). D2 optional academic depth: NULL
    # means the real structure has no Program/Level; defaults keep legacy
    # instantiations/consumers compatible.
    subject_id: str = ""
    program_id: str | None = None
    level_id: str | None = None
    level_name: str = ""
    tenant_id: str = ""
    # RATIFIED identifier system: ENR-YYYY-NNNNNN (additive default).
    enrollment_number: str | None = None
