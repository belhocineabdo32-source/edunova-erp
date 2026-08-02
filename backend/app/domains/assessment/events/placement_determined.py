from dataclasses import dataclass
from decimal import Decimal

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class PlacementDetermined(DomainEvent):
    assessment_id: str
    student_id: str
    program_id: str
    level_id: str
    score: Decimal
