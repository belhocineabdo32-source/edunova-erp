from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class StudyContractRequested(DomainEvent):
    study_contract_id: str
    enrollment_id: str
    student_id: str
    group_id: str
