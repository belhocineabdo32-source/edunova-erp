from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidFinanceResultError(DomainError):
    """Raised on an invalid finance amount/result (ADR-035 §5 —
    production-truth invariants): contract total
    ``base_amount - discount_amount + registration_fee`` must be >= 0
    (legacy ``PaymentAmountException`` parity) and a payment amount must
    not exceed the invoice balance (legacy ``PaymentAmountException``
    parity)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)