from fastapi import status

from app.exceptions.base import EduNovaException


class ClassNotFoundException(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Class not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="CLASS_NOT_FOUND",
        )


class ClassAlreadyExistsException(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Class already exists.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="CLASS_ALREADY_EXISTS",
        )
