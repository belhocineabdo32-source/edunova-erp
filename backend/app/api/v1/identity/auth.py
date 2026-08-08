from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.identity.dependencies import (
    get_authentication_service,
    get_current_user_required,
)
from app.api.v1.identity.schemas import (
    LoginRequest as LoginRequestSchema,
)
from app.api.v1.identity.schemas import (
    LoginResponse,
    LogoutResponse,
    RefreshRequest,
    RefreshResponse,
)
from app.application.identity.services import (
    IAuthenticationService,
)
from app.application.identity.services import (
    LoginRequest as AppLoginRequest,
)
from app.domains.shared.current_user import ICurrentUser

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and obtain token pair",
    description="""
Authenticate a user with email and password.

Returns an access token (short-lived, for API authorization) and a refresh token (long-lived, for token rotation).

The access token must be included in the Authorization header as a Bearer token for subsequent requests.
The refresh token is used to obtain a new access token when it expires.
    """,
    responses={
        200: {"description": "Login successful"},
        400: {"description": "Invalid request format"},
        401: {"description": "Invalid credentials"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def login(
    request: LoginRequestSchema,
    auth_service: IAuthenticationService = Depends(get_authentication_service),
) -> LoginResponse:
    """Authenticate credentials and return token pair."""
    login_request = AppLoginRequest(
        email=request.email,
        password=request.password,
    )
    result = auth_service.login(login_request)

    return LoginResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        token_type=result.token_type,
        expires_in=result.expires_in,
        user_id=result.user_id,
        username=result.username,
        email=result.email,
        roles=result.roles,
        permissions=result.permissions,
        tenant_id=result.tenant_id,
        snapshot_version=result.snapshot_version,
    )


@router.post(
    "/refresh",
    response_model=RefreshResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token using refresh token",
    description="""
Exchange a valid refresh token for a new access token and a new refresh token (rotation).

The old refresh token is invalidated after use (replay protection).
    """,
    responses={
        200: {"description": "Token refreshed successfully"},
        400: {"description": "Invalid request format"},
        401: {"description": "Invalid or expired refresh token"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def refresh(
    request: RefreshRequest,
    auth_service: IAuthenticationService = Depends(get_authentication_service),
) -> RefreshResponse:
    """Rotate refresh token and issue new access token."""
    result = auth_service.refresh(request.refresh_token)

    return RefreshResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        token_type=result.token_type,
        expires_in=result.expires_in,
        user_id=result.user_id,
        username=result.username,
        email=result.email,
        roles=result.roles,
        permissions=result.permissions,
        tenant_id=result.tenant_id,
        snapshot_version=result.snapshot_version,
    )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke current session",
    description="""
Revoke the session associated with the current access token.

Requires a valid access token in the Authorization header.
    """,
    responses={
        200: {"description": "Logout successful"},
        401: {"description": "Invalid or missing access token"},
        500: {"description": "Internal server error"},
    },
)
async def logout(
    current_user: ICurrentUser = Depends(get_current_user_required),
    auth_service: IAuthenticationService = Depends(get_authentication_service),
) -> LogoutResponse:
    """Revoke the current user's session."""
    # Extract the raw access token from the current user
    if hasattr(current_user, 'raw_token') and current_user.raw_token:
        auth_service.logout(current_user.raw_token)
    else:
        # Fallback: try to get from Authorization header
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "No valid access token for logout"},
        )

    return LogoutResponse(success=True)