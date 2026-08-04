from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidAdmissionStateError(DomainError):
    """Raised on an illegal lifecycle transition (ADR-033 §7 — only
    NEW->ENROLLED and NEW->CANCELLED exist; the island's 9-state pipeline
    is rejected)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)