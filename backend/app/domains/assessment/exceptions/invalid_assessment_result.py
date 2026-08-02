from app.domains.shared.exceptions import ValidationError


class InvalidAssessmentResultError(ValidationError):
    def __init__(self, field: str, reason: str = "") -> None:
        super().__init__(field=field, reason=reason)
