from app.exceptions.base import EduNovaException


class SubjectException(EduNovaException):
    """Base Subject Exception"""


class SubjectNotFoundException(SubjectException):
    def __init__(self):
        super().__init__(
            message="Subject not found.",
            status_code=404,
        )


class SubjectAlreadyExistsException(SubjectException):
    def __init__(
        self,
        message: str = "Subject already exists.",
    ):
        super().__init__(
            message=message,
            status_code=409,
        )


class SubjectInUseException(SubjectException):
    def __init__(self):
        super().__init__(
            message="Subject cannot be deleted because it is in use.",
            status_code=409,
        )
