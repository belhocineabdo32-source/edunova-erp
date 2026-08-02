from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import EnrollmentId


@dataclass(frozen=True, kw_only=True)
class EnrollmentResumed(DomainEvent):
    """Ratified by ADR-029 §6.2 — PAUSED -> ACTIVE.

    Carries ``tenant_id`` (ADR-027 ambient context) per ADR-029 §7.3.
    """

    enrollment_id: EnrollmentId
    student_id: str
    tenant_id: str
    group_id: str | None
    level_code: str
