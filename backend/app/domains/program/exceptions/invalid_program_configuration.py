from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidProgramConfigurationError(DomainError):
    """Raised for unsupported program update fields (ADR-031 §4.2 — details
    update surface only: code/name/description/display_order/is_active; no
    lifecycle, no invented fields)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)