from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.identity.dependencies import (
    get_activate_user_handler,
    get_authorization_service,
    get_create_user_handler,
    get_current_user_required,
    get_password_hasher,
    get_user_repository,
    require_system_role,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.api.v1.identity.schemas import (
    UserCreateRequest,
    UserResponse,
)
from app.application.identity.commands import (
    ActivateUserCommand,
    CreateUserCommand,
)
from app.application.identity.dtos import UserDTO
from app.application.identity.handlers import (
    ActivateUserHandler,
    CreateUserHandler,
)
from app.domains.identity.authorization import AuthorizationService, RequireSystemRole
from app.domains.identity.repositories.identity_repositories import IUserRepository
from app.domains.identity.value_objects.email import Email
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.identifier import UserId
from pydantic import BaseModel, Field

router = APIRouter(prefix="/users", tags=["Users"])


class CurrentUserResponse(BaseModel):
    """GET /users/me response — authenticated identity/context for the pilot.

    Additive endpoint (ADR-043). Uses the existing ICurrentUser claims
    (JWT-derived); no new identity model. Tenant and permissions remain
    server-resolved."""

    user_id: str = Field(..., description="Authenticated user ID")
    username: str | None = Field(None, description="Username if set")
    roles: list[str] = Field(default_factory=list, description="Role ids/names from claims")
    permissions: list[str] = Field(default_factory=list, description="Effective permission codes")
    tenant_id: str | None = Field(None, description="Active tenant (server-resolved from JWT claim)")


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    summary="Current authenticated user",
    description="""
Return the authenticated user's identity/context from the existing JWT
claims (ICurrentUser). Respects the existing tenant and authorization
model — no new identity model. 401 when unauthenticated.
""",
)
def get_current_user_me(
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> CurrentUserResponse:
    return CurrentUserResponse(
        user_id=str(current_user.user_id) if current_user.user_id else "",
        username=current_user.username,
        roles=sorted(str(r) for r in current_user.roles),
        permissions=sorted(current_user.permissions),
        tenant_id=current_user.tenant_id,
    )


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
    description="""
Create a new user identity.

If password is provided, it will be hashed and stored.
The user starts in PENDING status and must be activated.
    """,
    responses={
        201: {"description": "User created"},
        400: {"description": "Invalid request data"},
        409: {"description": "Email or username already exists"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def create_user(
    request: UserCreateRequest,
    handler: CreateUserHandler = Depends(get_create_user_handler),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> UserResponse:
    """Create a new user identity (Person → Identity User provisioning).

    Identity-plane administration — super_admin only (same boundary as role
    management; BR-AUTHZ-07 super-admin bypass). Ordinary authenticated users
    must not provision identities.

    The plaintext ``password`` (when provided) is hashed at the API boundary
    with the identity Argon2Hasher; the application layer only ever sees an
    opaque ``password_hash``. The user starts in PENDING status and must be
    activated before it can authenticate.
    """
    password_hash = None
    if request.password:
        password_hash = str(get_password_hasher().hash(request.password))

    result = handler.handle(
        CreateUserCommand(
            email=request.email,
            username=request.username,
            person_id=request.person_id,
            password_hash=password_hash,
        )
    )

    if result.is_failure:
        failure = result.error_or_none()
        assert failure is not None
        if failure.code in ("DUPLICATE_EMAIL", "DUPLICATE_USERNAME"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "CONFLICT", "message": failure.message},
            )
        if failure.code == "VALIDATION_ERROR":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "VALIDATION_ERROR", "message": failure.message},
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": failure.code, "message": failure.message},
        )

    return _user_dto_to_response(result.unwrap())


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user by ID",
    description="Retrieve a user by their unique identifier.",
    responses={
        200: {"description": "User found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_user(
    user_id: str,
    user_repo: IUserRepository = Depends(get_user_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> UserResponse:
    """Get user by ID."""
    user = user_repo.get_by_id(UserId(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"User {user_id} not found"},
        )

    return _user_to_response(user)


@router.get(
    "/by-email/{email}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user by email",
    description="Retrieve a user by their email address.",
    responses={
        200: {"description": "User found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_user_by_email(
    email: str,
    user_repo: IUserRepository = Depends(get_user_repository),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> UserResponse:
    """Get user by email.

    Email-address enumeration is an identity-administration concern —
    super_admin only (ordinary users resolve themselves via /users/me).
    """
    user = user_repo.get_by_email(Email(value=email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"User with email {email} not found"},
        )

    return _user_to_response(user)



@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Activate a user",
    description="""
Activate a PENDING or SUSPENDED user identity.

Activation is required before the user can authenticate (login gate).
Identity-plane administration — super_admin only.
    """,
    responses={
        200: {"description": "User activated"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions (super_admin required)"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def activate_user(
    user_id: str,
    handler: ActivateUserHandler = Depends(get_activate_user_handler),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> UserResponse:
    """Activate a user identity via the application handler."""
    result = handler.handle(ActivateUserCommand(user_id=user_id))
    if result.is_failure:
        failure = result.error_or_none()
        assert failure is not None
        if failure.code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": failure.message},
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": failure.code, "message": failure.message},
        )
    return _user_dto_to_response(result.unwrap())

@router.get(
    "/{user_id}/roles",
    status_code=status.HTTP_200_OK,
    summary="List user's role assignments",
    description="Retrieve all role assignments for a user.",
    responses={
        200: {"description": "Role assignments retrieved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_user_roles(
    user_id: str,
    user_repo: IUserRepository = Depends(get_user_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
):
    """List user's role assignments."""
    user = user_repo.get_by_id(UserId(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"User {user_id} not found"},
        )

    # Return raw list for now - would use proper schema in full implementation
    return {"user_id": user_id, "roles": []}


@router.get(
    "/{user_id}/sessions",
    status_code=status.HTTP_200_OK,
    summary="List user's sessions",
    description="Retrieve all sessions for a user.",
    responses={
        200: {"description": "Sessions retrieved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_user_sessions(
    user_id: str,
    user_repo: IUserRepository = Depends(get_user_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
    authorization_service: AuthorizationService = Depends(get_authorization_service),
):
    """List user's sessions.

    Session listing is owner-scoped: a user may list only their own
    sessions; anyone else's requires the super_admin system role.
    """
    if str(current_user.user_id) != user_id:
        decision = authorization_service.authorize(
            current_user, RequireSystemRole("super_admin"),
        )
        if not decision.is_allowed:
            raise ForbiddenHTTP("Sessions can only be listed by their owner or a super admin")

    user = user_repo.get_by_id(UserId(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"User {user_id} not found"},
        )

    return {"user_id": user_id, "sessions": []}


def _user_to_response(user) -> UserResponse:
    """Convert domain User to HTTP response model."""
    # Get password version from credentials
    password_version = 0
    for cred in user.credentials:
        if cred.credential_type == "password":
            password_version = cred.password_version
            break

    return UserResponse(
        id=str(user.id),
        email=str(user.email),
        username=str(user.username) if user.username else None,
        person_id=str(user.person_id) if user.person_id else None,
        status=user.status,
        password_version=password_version,
        created_at=user.audit_info.created_at,
        updated_at=user.audit_info.updated_at,
    )

def _user_dto_to_response(dto: UserDTO) -> UserResponse:
    """Convert the application UserDTO to the HTTP response model."""
    return UserResponse(
        id=dto.id,
        email=dto.email,
        username=dto.username,
        person_id=dto.person_id,
        status=dto.status,
        password_version=dto.password_version,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )