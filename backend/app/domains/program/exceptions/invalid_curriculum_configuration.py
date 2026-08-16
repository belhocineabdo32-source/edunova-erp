from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidCurriculumConfigurationError(DomainError):
    """Raised for unsupported curriculum update fields (ADR-044 Phase 1 Q1 —
    details update surface only: code, name, description, display_order,
    is_active)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
