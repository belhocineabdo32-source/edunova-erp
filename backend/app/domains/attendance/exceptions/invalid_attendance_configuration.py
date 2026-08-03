from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAttendanceConfigurationError(DomainError):
    """Raised for invalid attendance-record configuration (ADR-032 §4.2 —
    production column shapes: notes ≤ 500; status = PG name-token only; no
    lifecycle, no invented fields)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
