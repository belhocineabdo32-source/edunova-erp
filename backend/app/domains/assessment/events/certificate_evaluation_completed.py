from __future__ import annotations

from dataclasses import dataclass

from app.domains.shared import DomainEvent


@dataclass(frozen=True, kw_only=True)
class CertificateEvaluationCompleted(DomainEvent):
    student_id: str
    program_id: str
    passed: bool
    certificate_eligible: bool
