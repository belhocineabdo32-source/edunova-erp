from fastapi import status

from app.exceptions.base import EduNovaException


class AcademicYearNotFoundError(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Academic year not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="ACADEMIC_YEAR_NOT_FOUND",
        )


class AcademicYearOverlapError(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Academic year overlaps with an existing academic year.",
            error_code="ACADEMIC_YEAR_OVERLAP",
        )


class AcademicYearDateError(EduNovaException):
    def __init__(self):
        super().__init__(
            message="Start date must be before end date.",
            error_code="ACADEMIC_YEAR_INVALID_DATES",
        )
