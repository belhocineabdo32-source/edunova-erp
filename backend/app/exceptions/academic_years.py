from fastapi import status

from app.exceptions.base import EduNovaException


class AcademicYearNotFoundException(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Academic year not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="ACADEMIC_YEAR_NOT_FOUND",
        )
