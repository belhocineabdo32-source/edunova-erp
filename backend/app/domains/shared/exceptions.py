from __future__ import annotations


class DomainError(Exception):
    """Base exception for all domain-level errors."""

    def __init__(self, message: str = "") -> None:
        self.message = message
        super().__init__(message)


class BusinessRuleViolation(DomainError):
    """Raised when a business rule is violated."""

    def __init__(self, rule: str, detail: str = "") -> None:
        message = f"Business rule violated: {rule}"
        if detail:
            message = f"{message} — {detail}"
        self.rule = rule
        super().__init__(message)


class ValidationError(DomainError):
    """Raised when a domain validation fails."""

    def __init__(self, field: str, reason: str = "") -> None:
        message = f"Validation failed for '{field}'"
        if reason:
            message = f"{message}: {reason}"
        self.field = field
        super().__init__(message)


class InvariantViolation(DomainError):
    """Raised when a domain invariant is violated."""

    def __init__(self, invariant: str, detail: str = "") -> None:
        message = f"Invariant violated: {invariant}"
        if detail:
            message = f"{message} — {detail}"
        self.invariant = invariant
        super().__init__(message)


class NotFoundError(DomainError):
    """Raised when a domain entity is not found."""

    def __init__(self, entity_type: str, entity_id: str = "") -> None:
        message = f"{entity_type} not found"
        if entity_id:
            message = f"{message}: {entity_id}"
        self.entity_type = entity_type
        self.entity_id = entity_id
        super().__init__(message)


class ConflictError(DomainError):
    """Raised when a domain conflict occurs (e.g. duplicate)."""

    def __init__(self, entity_type: str, detail: str = "") -> None:
        message = f"{entity_type} conflict"
        if detail:
            message = f"{message}: {detail}"
        self.entity_type = entity_type
        super().__init__(message)


class UnauthorizedOperation(DomainError):
    """Raised when an operation is not authorized."""

    def __init__(self, operation: str, reason: str = "") -> None:
        message = f"Operation not authorized: {operation}"
        if reason:
            message = f"{message} — {reason}"
        self.operation = operation
        super().__init__(message)
