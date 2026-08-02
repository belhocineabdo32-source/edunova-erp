from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class AssessmentScheduled(DomainEvent):
    assessment_id: str
    assessment_type: str
    program_id: str
    level_id: str
    group_id: str | None
    unit_number: int | None
    student_ids: tuple[str, ...]
    scheduled_date: str | None
