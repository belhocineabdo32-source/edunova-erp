from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidFinanceStateError(DomainError):
    """Raised on an illegal finance lifecycle transition (ADR-035 §5 —
    only the ratified edges exist: ACTIVE->CANCELLED for contracts;
    PENDING/PARTIALLY_PAID -> PARTIALLY_PAID/PAID for invoices driven by
    payment application; PAID and CANCELLED are terminal)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)