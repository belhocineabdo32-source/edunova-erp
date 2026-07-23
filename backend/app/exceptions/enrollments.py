from fastapi import status

from app.exceptions.base import EduNovaException


class EnrollmentNotFoundException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Enrollment not found.", status.HTTP_404_NOT_FOUND, "ENROLLMENT_NOT_FOUND"
        )


class ActiveEnrollmentExistsException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "The student already has an open enrollment for this subject.",
            status.HTTP_409_CONFLICT,
            "ACTIVE_ENROLLMENT_EXISTS",
        )


class EnrollmentGroupRequiredException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "A group is required for this enrollment status.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "ENROLLMENT_GROUP_REQUIRED",
        )


class EnrollmentGroupMismatchException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "The group must match the enrollment subject, program, and level.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "ENROLLMENT_GROUP_MISMATCH",
        )


class EnrollmentInvalidStateException(EduNovaException):
    def __init__(self, message: str) -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "ENROLLMENT_INVALID_STATE")
