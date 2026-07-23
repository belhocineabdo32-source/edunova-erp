from fastapi import HTTPException
from starlette.status import HTTP_404_NOT_FOUND


class SchoolNotFoundException(HTTPException):
    def __init__(self):

        super().__init__(
            status_code=HTTP_404_NOT_FOUND,
            detail="School not found",
        )
