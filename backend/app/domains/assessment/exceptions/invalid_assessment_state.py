from app.domains.shared.exceptions import InvariantViolation


class InvalidAssessmentStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="assessment_state", detail=message)
