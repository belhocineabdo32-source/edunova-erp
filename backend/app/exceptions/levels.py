from fastapi import status

from app.exceptions.base import EduNovaException


class LevelNotFoundException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            message="Level not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="LEVEL_NOT_FOUND",
        )


class LevelAlreadyExistsException(EduNovaException):
    def __init__(self) -> None:
        super().__init__(
            message="A level with this code already exists in the program.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="LEVEL_ALREADY_EXISTS",
        )
