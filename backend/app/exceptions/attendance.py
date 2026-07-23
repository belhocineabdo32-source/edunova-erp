from fastapi import status

from app.exceptions.base import EduNovaException


class LearningSessionNotFoundException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Learning session not found.",
            status.HTTP_404_NOT_FOUND,
            "SESSION_NOT_FOUND",
        )


class AttendanceAlreadyRecordedException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Attendance has already been recorded for this enrollment and session.",
            status.HTTP_409_CONFLICT,
            "ATTENDANCE_ALREADY_RECORDED",
        )


class AttendanceEnrollmentMismatchException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "The enrollment is not assigned to the session group.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "ATTENDANCE_ENROLLMENT_MISMATCH",
        )


class AttendanceInvalidEnrollmentStateException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Attendance can only be recorded for an active enrollment.",
            status.HTTP_409_CONFLICT,
            "ATTENDANCE_INVALID_ENROLLMENT_STATE",
        )
