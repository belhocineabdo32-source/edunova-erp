from app.domains.shared.exceptions import InvariantViolation


class InvalidTransferError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="Invalid transfer", detail=message)
