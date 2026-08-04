from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAdmissionConfigurationError(DomainError):
    """Raised for invalid admission-request configuration (ADR-033 §5 —
    ratified column shapes: applicant first/last_name required, lengths per
    the production ``students`` columns, note content <= 2000)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)