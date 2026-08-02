from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudentPassed(DomainEvent):
    assessment_id: str
    student_id: str
    grade: str
    score: Decimal
