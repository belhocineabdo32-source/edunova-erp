from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidLearningSessionConfigurationError(DomainError):
    """Raised for invalid learning-session configuration (ADR-032 §4.3 —
    production column shapes: duration_minutes > 0, room ≤ 100, lesson ≤
    255 (free-text — no identity semantics), homework ≤ 500, notes ≤ 1000)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
