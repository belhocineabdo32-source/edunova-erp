from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from app.application.command import CommandHandler
from app.application.identity.authorization_commands import SwitchTenantCommand
from app.application.identity.authorization_dtos import (
    EffectivePermissionsDTO,
    PermissionCheckDTO,
    SwitchTenantResultDTO,
    TenantMembershipDTO,
)
from app.application.identity.authorization_queries import (
    CheckPermissionQuery,
    GetUserPermissionsQuery,
    ListUserTenantsQuery,
)
from app.application.identity.services.permission_snapshot import snapshot_version
from app.application.identity.services.token_service import (
    ITokenIssuer,
    JwtConfig,
    TokenPayload,
)
from app.application.query import QueryHandler
from app.domains.identity.authorization import (
    SUPER_ADMIN_ROLE_NAME,
    EffectivePermissionProvider,
    RoleResolver,
)
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.exceptions import ValidationError
from app.domains.shared.guard import Guard
from app.domains.shared.identifier import RoleId, UserId
from app.domains.shared.result import Failure, Result


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _handle_validation_error(e: Exception) -> Failure:
    if isinstance(e, (ValueError, ValidationError)):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _parse_user_id(value: str) -> tuple[UserId | None, Failure | None]:
    try:
        return UserId(value), None
    except ValidationError as e:
        return None, _handle_validation_error(e)


class GetUserPermissionsHandler(
    QueryHandler[GetUserPermissionsQuery, Result[EffectivePermissionsDTO, Failure]]
):
    def __init__(self, provider: EffectivePermissionProvider) -> None:
        self._provider = provider

    def handle(
        self, query: GetUserPermissionsQuery
    ) -> Result[EffectivePermissionsDTO, Failure]:
        user_id, failure = _parse_user_id(query.user_id)
        if failure:
            return Result.failure(failure)
        assert user_id is not None
        permissions = self._provider.effective_permissions(user_id, query.tenant_id)
        return Result.success(
            EffectivePermissionsDTO(
                user_id=str(user_id),
                tenant_id=query.tenant_id,
                permissions=sorted(str(code) for code in permissions),
            )
        )


class CheckPermissionHandler(
    QueryHandler[CheckPermissionQuery, Result[PermissionCheckDTO, Failure]]
):
    def __init__(
        self,
        provider: EffectivePermissionProvider,
        role_resolver: RoleResolver,
    ) -> None:
        self._provider = provider
        self._role_resolver = role_resolver

    def handle(
        self, query: CheckPermissionQuery
    ) -> Result[PermissionCheckDTO, Failure]:
        user_id, failure = _parse_user_id(query.user_id)
        if failure:
            return Result.failure(failure)
        assert user_id is not None
        try:
            code = PermissionCode(value=query.permission_code)
        except (ValueError, ValidationError) as e:
            return Result.failure(_handle_validation_error(e))

        allowed = self._provider.has_permission(user_id, code, query.tenant_id)
        reason: str | None = None

        # BR-AUTHZ-06 scope check: a resource owned by another tenant is denied
        # unless the user is a super admin (BR-AUTHZ-07).
        if (
            allowed
            and query.resource_owner_tenant_id is not None
            and query.tenant_id is not None
            and query.resource_owner_tenant_id != query.tenant_id
        ):
            role_names = self._role_resolver.resolve_role_names(
                user_id, query.tenant_id
            )
            if SUPER_ADMIN_ROLE_NAME not in role_names:
                allowed = False
                reason = (
                    f"resource owned by tenant {query.resource_owner_tenant_id} "
                    f"is outside active tenant {query.tenant_id}"
                )

        return Result.success(
            PermissionCheckDTO(
                code=str(code),
                allowed=allowed,
                tenant_id=query.tenant_id,
                reason=reason,
            )
        )


class ListUserTenantsHandler(
    QueryHandler[ListUserTenantsQuery, Result[list[TenantMembershipDTO], Failure]]
):
    def __init__(
        self,
        assignment_repository: IRoleAssignmentRepository,
        role_repository: IRoleRepository,
    ) -> None:
        self._assignments = assignment_repository
        self._roles = role_repository

    def handle(
        self, query: ListUserTenantsQuery
    ) -> Result[list[TenantMembershipDTO], Failure]:
        user_id, failure = _parse_user_id(query.user_id)
        if failure:
            return Result.failure(failure)
        assert user_id is not None

        assignments = self._assignments.list_active_by_user(user_id)
        role_ids_by_tenant: dict[str, set[RoleId]] = {}
        for assignment in assignments:
            if assignment.tenant_id is None:
                # Global (system-role) memberships are not a tenant membership.
                continue
            role_ids_by_tenant.setdefault(assignment.tenant_id, set()).add(
                assignment.role_id
            )

        all_role_ids = {
            role_id for role_ids in role_ids_by_tenant.values() for role_id in role_ids
        }
        roles_by_id = {
            role.id: role for role in self._roles.list_by_ids(all_role_ids)
        }

        memberships: list[TenantMembershipDTO] = []
        for tenant_id in sorted(role_ids_by_tenant):
            role_ids = sorted(role_ids_by_tenant[tenant_id], key=str)
            role_names = sorted(
                {
                    roles_by_id[role_id].name
                    for role_id in role_ids
                    if role_id in roles_by_id
                }
            )
            memberships.append(
                TenantMembershipDTO(
                    tenant_id=tenant_id,
                    role_ids=[str(role_id) for role_id in role_ids],
                    role_names=role_names,
                )
            )
        return Result.success(memberships)


class SwitchTenantHandler(
    CommandHandler[SwitchTenantCommand, Result[SwitchTenantResultDTO, Failure]]
):
    """Membership-gated tenant switch (ADR-027 §7 Option C).

    Validates the user holds an active assignment in the target tenant, then
    issues a fresh access token with the new ``tenant_id`` claim. No new session
    is created; ``sid`` is carried forward for logout.
    """

    def __init__(
        self,
        assignment_repository: IRoleAssignmentRepository,
        provider: EffectivePermissionProvider,
        role_resolver: RoleResolver,
        token_issuer: ITokenIssuer,
        config: JwtConfig,
    ) -> None:
        self._assignments = assignment_repository
        self._provider = provider
        self._role_resolver = role_resolver
        self._token_issuer = token_issuer
        self._config = config

    def handle(
        self, command: SwitchTenantCommand
    ) -> Result[SwitchTenantResultDTO, Failure]:
        user_id, failure = _parse_user_id(command.user_id)
        if failure:
            return Result.failure(failure)
        assert user_id is not None
        try:
            Guard.against_empty(command.tenant_id, "tenant_id")
        except ValidationError as e:
            return Result.failure(_handle_validation_error(e))

        assignments = self._assignments.list_active_by_user_and_tenant(
            user_id, command.tenant_id
        )
        if not assignments:
            return Result.failure(
                Failure(
                    code="NOT_MEMBER",
                    message=(
                        f"User {command.user_id} has no active membership in "
                        f"tenant {command.tenant_id}"
                    ),
                )
            )

        role_ids = self._role_resolver.resolve_role_ids(user_id, command.tenant_id)
        role_names = self._role_resolver.resolve_role_names(
            user_id, command.tenant_id
        )
        permissions = self._provider.effective_permissions(
            user_id, command.tenant_id
        )
        now = _now()
        payload = TokenPayload(
            sub=str(user_id),
            sid=command.sid,
            jti=str(uuid4()),
            # TECH-003: claims carry the snapshot (role NAMES + permissions) so
            # token-only policy evaluation works; the DTO below keeps role ids
            # for API parity.
            roles=sorted(str(name) for name in role_names),
            permissions=sorted(str(code) for code in permissions),
            tenant_id=command.tenant_id,
            snapshot_version=snapshot_version(
                command.tenant_id,
                frozenset(str(name) for name in role_names),
                frozenset(str(code) for code in permissions),
            ),
            token_type="access",
            iat=now,
            exp=self._config.access_token_expiry(now),
            iss=self._config.issuer,
            aud=self._config.audience,
        )
        access_token = self._token_issuer.issue_access_token(payload)

        return Result.success(
            SwitchTenantResultDTO(
                access_token=access_token,
                token_type="bearer",
                expires_in=self._config.access_token_ttl_minutes * 60,
                tenant_id=command.tenant_id,
                roles=sorted(str(role_id) for role_id in role_ids),
                permissions=sorted(str(code) for code in permissions),
            )
        )
