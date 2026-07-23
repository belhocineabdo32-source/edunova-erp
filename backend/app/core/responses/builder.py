from app.core.responses.api_response import (
    ApiResponse,
    ErrorResponse,
)


def success_response(data=None):

    return ApiResponse(
        success=True,
        data=data,
    )


def error_response(
    code: str,
    message: str,
):

    return ApiResponse(
        success=False,
        error=ErrorResponse(
            code=code,
            message=message,
        ),
    )
