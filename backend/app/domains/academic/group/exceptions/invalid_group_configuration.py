from app.domains.shared.exceptions import ValidationError


class InvalidGroupConfigurationError(ValidationError):
    def __init__(self, message: str) -> None:
        super().__init__(field="group_configuration", reason=message)
