from fastapi import status

from app.exceptions.base import EduNovaException


class ProgramNotFoundException(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Program not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PROGRAM_NOT_FOUND",
        )


class ProgramAlreadyExistsException(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Program already exists.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="PROGRAM_ALREADY_EXISTS",
        )
