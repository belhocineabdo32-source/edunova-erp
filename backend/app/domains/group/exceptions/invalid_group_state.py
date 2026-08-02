from app.domains.shared.exceptions import InvariantViolation


class InvalidGroupStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="group_state", detail=message)
