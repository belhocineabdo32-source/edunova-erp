from app.domains.shared.exceptions import ValidationError


class InvalidScheduleError(ValidationError):
    def __init__(self, message: str) -> None:
        super().__init__(field="schedule", reason=message)
