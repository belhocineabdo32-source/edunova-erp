from __future__ import annotations

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError

from app.api.v1.identity.schemas import ErrorResponse
from app.domains.shared.exceptions import (
    BusinessRuleViolation,
    ConflictError,
    InvariantViolation,
    NotFoundError,
    UnauthorizedOperation,
    ValidationError,
)

# ==========================
# Custom HTTP Exceptions
# ==========================


class ValidationErrorHTTP(HTTPException):
    """400 Bad Request - Input validation failed."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(code="VALIDATION_ERROR", message=message, details=details).model_dump(),
        )


class AuthenticationFailedHTTP(HTTPException):
    """401 Unauthorized - Invalid or missing credentials."""

    def __init__(self, message: str = "Authentication failed", details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ErrorResponse(code="UNAUTHORIZED", message=message, details=details).model_dump(),
            headers={"WWW-Authenticate": "Bearer"},
        )


class ForbiddenHTTP(HTTPException):
    """403 Forbidden - Authenticated but not authorized."""

    def __init__(self, message: str = "Operation not authorized", details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ErrorResponse(code="FORBIDDEN", message=message, details=details).model_dump(),
        )


class NotFoundHTTP(HTTPException):
    """404 Not Found - Entity not found."""

    def __init__(self, message: str = "Resource not found", details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(code="NOT_FOUND", message=message, details=details).model_dump(),
        )


class ConflictHTTP(HTTPException):
    """409 Conflict - Duplicate or conflicting resource."""

    def __init__(self, message: str = "Resource conflict", details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=ErrorResponse(code="CONFLICT", message=message, details=details).model_dump(),
        )


class InternalServerErrorHTTP(HTTPException):
    """500 Internal Server Error - Unexpected error."""

    def __init__(self, message: str = "Internal server error", details: dict | None = None):
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(code="INTERNAL_ERROR", message=message, details=details).model_dump(),
        )


# ==========================
# Exception Mapper
# ==========================


def map_domain_exception(exc: Exception) -> HTTPException:
    """Map domain exceptions to appropriate HTTP exceptions."""

    # Validation errors
    if isinstance(exc, (ValidationError, PydanticValidationError)):
        return ValidationErrorHTTP(str(exc))

    # Unauthorized - authentication failure
    if isinstance(exc, UnauthorizedOperation):
        # Check if it's an auth failure vs authorization failure
        if "login" in str(exc).lower() or "credential" in str(exc).lower() or "token" in str(exc).lower():
            return AuthenticationFailedHTTP(str(exc))
        return ForbiddenHTTP(str(exc))

    # Not found
    if isinstance(exc, NotFoundError):
        return NotFoundHTTP(str(exc))

    # Conflict (duplicate, etc.)
    if isinstance(exc, ConflictError):
        return ConflictHTTP(str(exc))

    # Business rule / invariant violations
    if isinstance(exc, (BusinessRuleViolation, InvariantViolation)):
        return ValidationErrorHTTP(str(exc))

    # Unexpected - don't leak details
    return InternalServerErrorHTTP("An unexpected error occurred")


# ==========================
# FastAPI Exception Handlers
# ==========================


async def domain_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global handler for domain exceptions."""
    http_exc = map_domain_exception(exc)
    return JSONResponse(
        status_code=http_exc.status_code,
        content=http_exc.detail,
        headers=getattr(http_exc, "headers", None),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handler for FastAPI/Pydantic validation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details={"errors": exc.errors()},
        ).model_dump(),
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handler for explicit HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail)},
        headers=exc.headers,
    )


def register_identity_exception_handlers(app) -> None:
    """Register exception handlers for identity API."""
    app.add_exception_handler(ValidationError, domain_exception_handler)
    app.add_exception_handler(UnauthorizedOperation, domain_exception_handler)
    app.add_exception_handler(NotFoundError, domain_exception_handler)
    app.add_exception_handler(ConflictError, domain_exception_handler)
    app.add_exception_handler(BusinessRuleViolation, domain_exception_handler)
    app.add_exception_handler(InvariantViolation, domain_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    # Catch-all for any other exception
    app.add_exception_handler(Exception, domain_exception_handler)