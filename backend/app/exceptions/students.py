from fastapi import status

from app.exceptions.base import EduNovaException


class StudentNotFoundException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            message="Student not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="STUDENT_NOT_FOUND",
        )
