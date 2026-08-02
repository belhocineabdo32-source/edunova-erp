from app.domains.shared.exceptions import InvariantViolation


class InvalidAdmissionStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="admission_state", detail=message)
