from app.domains.shared.exceptions import InvariantViolation


class InvalidLevelSequenceError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="level_sequence", detail=message)
