from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidLevelConfigurationError(DomainError):
    """Raised for unsupported level update fields (ADR-031 §4.3 — details
    update surface only: program_id, code, name, description, display_order,
    is_active)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)