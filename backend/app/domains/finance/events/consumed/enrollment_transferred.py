from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class EnrollmentTransferred(DomainEvent):
    enrollment_id: str
    student_id: str
    previous_group_id: str
    new_group_id: str
