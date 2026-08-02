from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class GraduationApproved(DomainEvent):
    assessment_id: str
    student_id: str
    program_id: str
    final_grade: str
