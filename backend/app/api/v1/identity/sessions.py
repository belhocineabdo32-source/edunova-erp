from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.identity.dependencies import (
    get_current_user_required,
    get_session_repository,
)
from app.api.v1.identity.schemas import (
    SessionResponse,
    UserSessionsResponse,
)
from app.domains.identity.repositories.identity_repositories import ISessionRepository
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.identifier import UserId

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.get(
    "/user/{user_id}",
    response_model=UserSessionsResponse,
    status_code=status.HTTP_200_OK,
    summary="List user's sessions",
    description="Retrieve all sessions for a specific user.",
    responses={
        200: {"description": "Sessions retrieved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def list_user_sessions(
    user_id: str,
    session_repo: ISessionRepository = Depends(get_session_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> UserSessionsResponse:
    """List all sessions for a user."""
    sessions = session_repo.list_by_user(UserId(user_id))
    return UserSessionsResponse(sessions=[_session_to_response(s) for s in sessions])


@router.get(
    "/user/{user_id}/active",
    response_model=UserSessionsResponse,
    status_code=status.HTTP_200_OK,
    summary="List user's active sessions",
    description="Retrieve only active (non-revoked, non-expired) sessions for a user.",
    responses={
        200: {"description": "Active sessions retrieved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def list_user_active_sessions(
    user_id: str,
    session_repo: ISessionRepository = Depends(get_session_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> UserSessionsResponse:
    """List active sessions for a user."""
    sessions = session_repo.list_active_by_user(UserId(user_id))
    return UserSessionsResponse(sessions=[_session_to_response(s) for s in sessions])


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get session by ID",
    description="Retrieve a session by its unique identifier.",
    responses={
        200: {"description": "Session found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "Session not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_session(
    session_id: str,
    session_repo: ISessionRepository = Depends(get_session_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> SessionResponse:
    """Get session by ID."""
    session = session_repo.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Session {session_id} not found"},
        )

    return _session_to_response(session)


def _session_to_response(session) -> SessionResponse:
    """Convert domain Session to HTTP response model."""
    return SessionResponse(
        id=str(session.id),
        user_id=str(session.user_id),
        issued_at=session.issued_at,
        expires_at=session.expires_at,
        is_active=session.is_active_at(datetime.now(timezone.utc)),
        last_seen_at=session.last_seen_at,
        revoked_at=session.revoked_at,
        ip_address=session.ip_address,
        user_agent=session.user_agent,
        auth_method=session.auth_method,
    )


