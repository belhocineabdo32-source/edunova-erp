from fastapi import status

from app.exceptions.base import EduNovaException


class GroupNotFoundException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Group not found.", status.HTTP_404_NOT_FOUND, "GROUP_NOT_FOUND"
        )


class GroupAlreadyExistsException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "A group with this code already exists.",
            status.HTTP_409_CONFLICT,
            "GROUP_ALREADY_EXISTS",
        )


class GroupLevelProgramMismatchException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "The level does not belong to the selected program.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "GROUP_LEVEL_PROGRAM_MISMATCH",
        )


class GroupCapacityException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            "Minimum capacity cannot exceed maximum capacity.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "GROUP_INVALID_CAPACITY",
        )
