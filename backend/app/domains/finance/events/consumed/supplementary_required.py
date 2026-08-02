from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class SupplementaryRequired(DomainEvent):
    student_id: str
    enrollment_id: str
    assessment_type: str
