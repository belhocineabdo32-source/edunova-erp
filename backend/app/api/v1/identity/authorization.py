from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.identity.dependencies import (
    get_check_permission_handler,
    get_current_user_required,
    get_get_user_permissions_handler,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP, ValidationErrorHTTP
from app.api.v1.identity.schemas import (
    EffectivePermissionsResponse,
    PermissionCheckRequest,
    PermissionCheckResponse,
)
from app.application.identity.authorization_handlers import (
    CheckPermissionHandler,
    GetUserPermissionsHandler,
)
from app.application.identity.authorization_queries import (
    CheckPermissionQuery,
    GetUserPermissionsQuery,
)
from app.domains.shared.current_user import ICurrentUser

router = APIRouter(prefix="/permissions", tags=["Authorization"])


@router.get(
    "",
    response_model=EffectivePermissionsResponse,
    status_code=status.HTTP_200_OK,
    summary="List the current user's effective permissions",
    description="""
Resolve the effective permission codes for the current user within the active tenant.

Permissions are the union over the user's active role assignments within the
active tenant (plus global system-role assignments), per ADR-027.
    """,
    responses={
        200: {"description": "Effective permissions resolved"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        500: {"description": "Internal server error"},
    },
)
async def get_effective_permissions(
    current_user: ICurrentUser = Depends(get_current_user_required),
    handler: GetUserPermissionsHandler = Depends(get_get_user_permissions_handler),
) -> EffectivePermissionsResponse:
    """Return the current principal's effective permissions for the active tenant."""
    result = handler.handle(
        GetUserPermissionsQuery(
            user_id=str(current_user.user_id),
            tenant_id=current_user.tenant_id,
        )
    )
    if result.is_failure:
        failure = result.error_or_none()
        raise ForbiddenHTTP(
            failure.message if failure else "Failed to resolve permissions"
        )
    dto = result.unwrap()
    return EffectivePermissionsResponse(
        user_id=dto.user_id,
        tenant_id=dto.tenant_id,
        permissions=dto.permissions,
    )


@router.post(
    "/check",
    response_model=PermissionCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="Check whether the current user holds a permission",
    description="""
Check a single permission for the current user within the active tenant.

When ``resource_owner_tenant_id`` is provided, the BR-AUTHZ-06 scope check
applies: a resource owned by another tenant is denied unless the user is a
super admin (BR-AUTHZ-07).
    """,
    responses={
        200: {"description": "Permission decision returned"},
        400: {"description": "Invalid permission code"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def check_permission(
    request: PermissionCheckRequest,
    current_user: ICurrentUser = Depends(get_current_user_required),
    handler: CheckPermissionHandler = Depends(get_check_permission_handler),
) -> PermissionCheckResponse:
    """Decide whether the current principal holds the requested permission."""
    result = handler.handle(
        CheckPermissionQuery(
            user_id=str(current_user.user_id),
            permission_code=request.code,
            tenant_id=current_user.tenant_id,
            resource_owner_tenant_id=request.resource_owner_tenant_id,
        )
    )
    if result.is_failure:
        failure = result.error_or_none()
        if failure is not None and failure.code == "VALIDATION":
            raise ValidationErrorHTTP(failure.message)
        raise ForbiddenHTTP(
            failure.message if failure else "Failed to check permission"
        )
    dto = result.unwrap()
    return PermissionCheckResponse(
        code=dto.code,
        allowed=dto.allowed,
        tenant_id=dto.tenant_id,
        reason=dto.reason,
    )
