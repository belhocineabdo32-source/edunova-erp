from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.v1.identity.dependencies import (
    get_current_session_id,
    get_current_user_required,
    get_list_user_tenants_handler,
    get_switch_tenant_handler,
)
from app.api.v1.identity.exceptions import ForbiddenHTTP, ValidationErrorHTTP
from app.api.v1.identity.schemas import (
    SwitchTenantRequest,
    SwitchTenantResponse,
    TenantListResponse,
    TenantMembershipResponse,
)
from app.application.identity.authorization_commands import SwitchTenantCommand
from app.application.identity.authorization_handlers import (
    ListUserTenantsHandler,
    SwitchTenantHandler,
)
from app.application.identity.authorization_queries import ListUserTenantsQuery
from app.domains.shared.current_user import ICurrentUser

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.get(
    "",
    response_model=TenantListResponse,
    status_code=status.HTTP_200_OK,
    summary="List the current user's tenant memberships",
    description="""
List the tenants the current user belongs to (active role assignments), with
the roles held in each (ADR-027 §4/§9).
    """,
    responses={
        200: {"description": "Tenant memberships returned"},
        401: {"description": "Authentication required"},
        403: {"description": "Insufficient permissions"},
        500: {"description": "Internal server error"},
    },
)
async def list_user_tenants(
    current_user: ICurrentUser = Depends(get_current_user_required),
    handler: ListUserTenantsHandler = Depends(get_list_user_tenants_handler),
) -> TenantListResponse:
    """Return the current principal's tenant memberships."""
    result = handler.handle(
        ListUserTenantsQuery(user_id=str(current_user.user_id))
    )
    if result.is_failure:
        failure = result.error_or_none()
        raise ForbiddenHTTP(
            failure.message if failure else "Failed to list tenant memberships"
        )
    memberships = result.unwrap()
    return TenantListResponse(
        tenants=[
            TenantMembershipResponse(
                tenant_id=m.tenant_id,
                role_ids=m.role_ids,
                role_names=m.role_names,
            )
            for m in memberships
        ]
    )


@router.post(
    "/switch",
    response_model=SwitchTenantResponse,
    status_code=status.HTTP_200_OK,
    summary="Switch the active tenant",
    description="""
Validate the current user holds an active role assignment in the target tenant,
then issue a fresh access token carrying the new ``tenant_id`` claim
(ADR-027 §7 Option C). No new session is created; the existing session id is
carried forward so the switched token still supports logout (ADR-027 §8).
    """,
    responses={
        200: {"description": "Active tenant switched; new access token issued"},
        400: {"description": "Invalid request"},
        401: {"description": "Authentication required"},
        403: {"description": "Not a member of the target tenant"},
        422: {"description": "Validation error"},
        500: {"description": "Internal server error"},
    },
)
async def switch_tenant(
    request: SwitchTenantRequest,
    current_user: ICurrentUser = Depends(get_current_user_required),
    session_id: str | None = Depends(get_current_session_id),
    handler: SwitchTenantHandler = Depends(get_switch_tenant_handler),
) -> SwitchTenantResponse:
    """Rotate the active tenant and return a fresh access token."""
    result = handler.handle(
        SwitchTenantCommand(
            user_id=str(current_user.user_id),
            tenant_id=request.tenant_id,
            sid=session_id,
        )
    )
    if result.is_failure:
        failure = result.error_or_none()
        code = failure.code if failure else "UNKNOWN"
        if code == "VALIDATION":
            raise ValidationErrorHTTP(
                failure.message if failure else "Invalid switch request"
            )
        raise ForbiddenHTTP(
            failure.message if failure else "Failed to switch tenant"
        )
    dto = result.unwrap()
    return SwitchTenantResponse(
        access_token=dto.access_token,
        token_type=dto.token_type,
        expires_in=dto.expires_in,
        tenant_id=dto.tenant_id,
        roles=dto.roles,
        permissions=dto.permissions,
    )
