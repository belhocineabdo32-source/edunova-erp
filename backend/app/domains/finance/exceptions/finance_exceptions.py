from __future__ import annotations

from app.domains.shared.exceptions import DomainError


class InvalidStateTransitionError(DomainError):
    def __init__(self, entity: str, current: str, target: str) -> None:
        super().__init__(f"Cannot transition {entity} from {current} to {target}")
        self.entity = entity
        self.current = current
        self.target = target


class InvalidPaymentAllocationError(DomainError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Invalid payment allocation: {detail}")


class RefundLimitExceededError(DomainError):
    def __init__(self, requested: object, available: object) -> None:
        super().__init__(f"Refund amount {requested} exceeds available {available}")
        self.requested = requested
        self.available = available


class LedgerInvariantViolationError(DomainError):
    def __init__(self, invariant: str, detail: str) -> None:
        super().__init__(f"Ledger invariant violated: {invariant} - {detail}")
        self.invariant = invariant


class CashSessionClosedError(DomainError):
    def __init__(self, session_id: str) -> None:
        super().__init__(f"Cash session {session_id} is closed")
        self.session_id = session_id


class OutstandingNegativeError(DomainError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Outstanding balance cannot be negative: {detail}")


class CreditTransferMismatchError(DomainError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"Credit transfer mismatch: {detail}")
