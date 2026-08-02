from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.identity.dependencies import (
    get_assign_role_handler,
    get_current_user_required,
    get_db_session,
    get_revoke_role_handler,
    get_role_repository,
    require_system_role,
)
from app.api.v1.identity.schemas import (
    RoleAssignmentResponse,
    RoleAssignRequest,
    RoleCreateRequest,
    RoleListResponse,
    RoleResponse,
    RoleRevokeRequest,
)
from app.application.identity.commands import (
    AssignRoleCommand,
    RevokeRoleCommand,
)
from app.application.identity.dtos import RoleAssignmentDTO
from app.application.identity.handlers import (
    AssignRoleHandler,
    RevokeRoleHandler,
)
from app.domains.identity.entities.role import Role
from app.domains.identity.repositories.identity_repositories import (
    IRoleRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser
from app.domains.shared.identifier import RoleId

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.post(
    "",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new role",
    description="""
Create a new role with optional permissions.

System roles (is_system=true) are immutable and cannot be modified or deleted.
    """,
    responses={
        201: {"description": "Role created"},
        400: {"description": "Invalid request data"},
        409: {"description": "Role name already exists"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def create_role(
    request: RoleCreateRequest,
    db: Session = Depends(get_db_session),
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> RoleResponse:
    """Create a new role (super admin only — ID-008A F5)."""
    if role_repo.exists_by_name(request.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT", "message": f"Role name '{request.name}' already exists"},
        )

    now = datetime.now(timezone.utc)
    role = Role.create(
        name=request.name,
        tenant_id=request.tenant_id,
        description=request.description,
        is_system=request.is_system,
        audit_info=type("AuditInfo", (), {"created_at": now, "updated_at": None, "created_by": None, "updated_by": None, "deleted_at": None, "deleted_by": None})(),
        # Note: This is a simplified approach - full implementation would use proper AuditInfo
    )

    # Add permissions
    for perm_code in request.permissions:
        try:
            role.add_permission(PermissionCode(value=perm_code))
        except Exception:
            continue  # Skip invalid permissions

    role_repo.add(role)
    db.commit()

    return _role_to_response(role)


@router.get(
    "",
    response_model=RoleListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all roles",
    description="Retrieve all roles in the system.",
    responses={
        200: {"description": "Roles retrieved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        500: {"description": "Internal server error"},
    },
)
async def list_roles(
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> RoleListResponse:
    """List all roles."""
    roles = role_repo.list_all()
    return RoleListResponse(roles=[_role_to_response(r) for r in roles])


@router.get(
    "/{role_id}",
    response_model=RoleResponse,
    status_code=status.HTTP_200_OK,
    summary="Get role by ID",
    description="Retrieve a role by its unique identifier.",
    responses={
        200: {"description": "Role found"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "Role not found"},
        500: {"description": "Internal server error"},
    },
)
async def get_role(
    role_id: str,
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> RoleResponse:
    """Get role by ID."""
    role = role_repo.get_by_id(RoleId(role_id))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Role {role_id} not found"},
        )

    return _role_to_response(role)


@router.delete(
    "/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a role",
    description="""
Delete a role.

System roles cannot be deleted.
    """,
    responses={
        204: {"description": "Role deleted"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions or system role"},
        404: {"description": "Role not found"},
        500: {"description": "Internal server error"},
    },
)
async def delete_role(
    role_id: str,
    db: Session = Depends(get_db_session),
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
):
    """Delete a role."""
    role = role_repo.get_by_id(RoleId(role_id))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Role {role_id} not found"},
        )

    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": f"System role '{role.name}' cannot be deleted"},
        )

    role.delete()
    role_repo.remove(role)
    db.commit()


@router.post(
    "/assign",
    response_model=RoleAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign role to user",
    description="""
Assign a role to a user with optional validity window and tenant scope.
    """,
    responses={
        201: {"description": "Role assigned"},
        400: {"description": "Invalid request or duplicate assignment"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "User or role not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def assign_role(
    request: RoleAssignRequest,
    handler: AssignRoleHandler = Depends(get_assign_role_handler),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> RoleAssignmentResponse:
    """Assign a role to a user (super admin only — ID-008A F5)."""
    result = handler.handle(
        AssignRoleCommand(
            user_id=request.user_id,
            role_id=request.role_id,
            tenant_id=request.tenant_id,
            valid_from=request.valid_from,
            valid_until=request.valid_until,
        )
    )
    if result.is_failure:
        failure = result.error_or_none()
        assert failure is not None
        if failure.code == "NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": failure.message},
            )
        if failure.code == "DUPLICATE_ASSIGNMENT":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "CONFLICT", "message": failure.message},
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": failure.code, "message": failure.message},
        )
    return _assignment_dto_to_response(result.unwrap())


@router.post(
    "/revoke",
    response_model=RoleAssignmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke role assignment",
    description="""
Revoke a role assignment by its ID.
    """,
    responses={
        200: {"description": "Role assignment revoked"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        404: {"description": "Assignment not found"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def revoke_role(
    request: RoleRevokeRequest,
    handler: RevokeRoleHandler = Depends(get_revoke_role_handler),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> RoleAssignmentResponse:
    """Revoke a role assignment (super admin only — ID-008A F5)."""
    result = handler.handle(RevokeRoleCommand(assignment_id=request.assignment_id))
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
    return _assignment_dto_to_response(result.unwrap())


def _role_to_response(role: Role) -> RoleResponse:
    """Convert domain Role to HTTP response model."""
    return RoleResponse(
        id=str(role.id),
        name=role.name,
        tenant_id=role.tenant_id,
        description=role.description,
        is_system=role.is_system,
        permissions=[str(p) for p in role.permissions],
        created_at=getattr(role.audit_info, 'created_at', None),
    )

def _assignment_dto_to_response(dto: RoleAssignmentDTO) -> RoleAssignmentResponse:
    """Convert the application RoleAssignmentDTO to the HTTP response model."""
    return RoleAssignmentResponse(
        id=dto.id,
        user_id=dto.user_id,
        role_id=dto.role_id,
        tenant_id=dto.tenant_id,
        is_active=dto.is_active,
        valid_from=dto.valid_from,
        valid_until=dto.valid_until,
        revoked_at=dto.revoked_at,
        created_at=dto.created_at,
    )
