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
    RolePermissionGrantRequest,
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
from app.domains.identity.exceptions.identity_exceptions import (
    DuplicatePermissionError,
    PermissionNotFoundError,
)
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
    "/{role_id}/permissions",
    response_model=RoleResponse,
    status_code=status.HTTP_200_OK,
    summary="Grant a permission to an existing role",
    description="""
Grant one permission code to an existing role.

This is the role/permission administration mechanism for capabilities that are
granted after a role is created. Any well-formed `<module>.<action>` code may be
granted: permissions are stored as grant rows, not as rows of a catalogue table,
so no schema change is required to make a capability configurable for a role.

System roles are managed by the canonical RBAC seed
(`backend/scripts/seed_identity_roles.py`) and reject permission mutation: the
seed's convergence pass would prune anything granted here on its next run, so
allowing the write would report a durable grant that is not durable.
    """,
    responses={
        200: {"description": "Permission granted; the updated role is returned"},
        400: {"description": "Malformed permission code"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions or system role"},
        404: {"description": "Role not found"},
        409: {"description": "Role already holds the permission"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def grant_role_permission(
    role_id: str,
    request: RolePermissionGrantRequest,
    db: Session = Depends(get_db_session),
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> RoleResponse:
    """Grant a permission to a role (super admin only — ID-008A F5)."""
    role = _require_mutable_role(role_repo, role_id)
    code = _parse_permission_code(request.permission_code)

    try:
        role.add_permission(code)
    except DuplicatePermissionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONFLICT",
                "message": f"Role '{role.name}' already holds permission '{code}'",
            },
        ) from None

    role_repo.update(role)
    db.commit()

    return _role_to_response(role)


@router.delete(
    "/{role_id}/permissions/{permission_code}",
    response_model=RoleResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke a permission from an existing role",
    description="""
Revoke one permission code from an existing role.

Symmetric with the grant endpoint: revocation is how a capability granted to a
role is withdrawn without deleting the role. System roles reject the mutation
for the same reason they reject grants.
    """,
    responses={
        200: {"description": "Permission revoked; the updated role is returned"},
        400: {"description": "Malformed permission code"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions or system role"},
        404: {"description": "Role not found, or the role does not hold the permission"},
        500: {"description": "Internal server error"},
    },
)
async def revoke_role_permission(
    role_id: str,
    permission_code: str,
    db: Session = Depends(get_db_session),
    role_repo: IRoleRepository = Depends(get_role_repository),
    current_user: ICurrentUser = Depends(require_system_role("super_admin")),
) -> RoleResponse:
    """Revoke a permission from a role (super admin only — ID-008A F5)."""
    role = _require_mutable_role(role_repo, role_id)
    code = _parse_permission_code(permission_code)

    try:
        role.remove_permission(code)
    except PermissionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "NOT_FOUND",
                "message": f"Role '{role.name}' does not hold permission '{code}'",
            },
        ) from None

    role_repo.update(role)
    db.commit()

    return _role_to_response(role)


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


def _require_mutable_role(role_repo: IRoleRepository, role_id: str) -> Role:
    """Load a role whose permission set may be mutated over HTTP.

    404 when the role does not exist; 403 when it is a system role. The
    ``is_system`` guard lives here rather than on the entity because
    ``Role.add_permission``/``remove_permission`` are deliberately unguarded —
    the canonical seed mutates system roles through them.
    """
    role = role_repo.get_by_id(RoleId(role_id))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": f"Role {role_id} not found"},
        )
    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": (
                    f"System role '{role.name}' is managed by the canonical RBAC seed; "
                    "its permissions cannot be changed over the API"
                ),
            },
        )
    return role


def _parse_permission_code(raw: str) -> PermissionCode:
    """Validate a client-supplied permission code, 400 on a malformed value."""
    try:
        return PermissionCode(value=raw)
    except (ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "VALIDATION_ERROR", "message": str(exc)},
        ) from exc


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
