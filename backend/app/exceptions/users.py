from fastapi import HTTPException
from starlette.status import (
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
)


class UserNotFoundException(HTTPException):
    def __init__(self):

        super().__init__(
            status_code=HTTP_404_NOT_FOUND,
            detail="User not found",
        )


class UserAlreadyExistsException(HTTPException):
    def __init__(self):

        super().__init__(
            status_code=HTTP_409_CONFLICT,
            detail="Email already exists",
        )
