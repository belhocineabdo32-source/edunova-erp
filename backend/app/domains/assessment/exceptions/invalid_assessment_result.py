from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAssessmentResultError(DomainError):
    """Raised for invalid assessment-result configuration (ADR-034 §5.3 —
    ratified outcome fields: roster of at least one student, per-student
    score/grade/pass_fail validation, one result per (assessment,
    student))."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
