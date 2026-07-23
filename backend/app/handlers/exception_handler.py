from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exceptions.base import EduNovaException


def register_exception_handlers(app: FastAPI):

    @app.exception_handler(EduNovaException)
    async def edunova_exception_handler(
        request: Request,
        exc: EduNovaException,
    ):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                },
            },
        )
