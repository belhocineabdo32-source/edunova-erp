from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidScopeConfigurationError(DomainError):
    """Raised for unsupported scope update fields (ADR-044 Phase 1 Q3 —
    details update surface only: code, name, description, display_order,
    is_active)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
