from app.domains.shared.exceptions import DomainError


class InvalidBindingError(DomainError):
    """Raised for schema/payload binding violations (ADR-045 T0)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)


class InvalidDataSourceDefinitionError(DomainError):
    """Raised for malformed data source definitions (ADR-045 T0)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)


class ArtifactAlreadyExistsError(DomainError):
    """Raised when storing over an existing artifact — immutable
    final-artifact semantics (ADR-045 TQ8/Q14)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)


class DuplicateGenerationError(DomainError):
    """Raised when a generation request with the same idempotency key is
    already in flight (ADR-045 T0 idempotency foundation)."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)


class InvalidGenerationStateError(DomainError):
    """Raised for illegal generation-request state transitions."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)


class DataSourceNotFoundError(DomainError):
    """Raised when a data source retrieval reference is not registered."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
