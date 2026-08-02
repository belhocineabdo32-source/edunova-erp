from app.domains.shared.exceptions import InvariantViolation


class InvalidEnrollmentStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="enrollment_state", detail=message)
