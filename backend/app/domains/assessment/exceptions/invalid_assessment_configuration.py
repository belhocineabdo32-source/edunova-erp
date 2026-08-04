from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAssessmentConfigurationError(DomainError):
    """Raised for invalid assessment-note configuration (ADR-034 §5.4 —
    ratified column shapes: content required and <= 2000 chars)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
