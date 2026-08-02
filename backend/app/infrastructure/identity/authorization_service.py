from __future__ import annotations

from app.domains.identity.authorization import (
    SUPER_ADMIN_ROLE_NAME,
    AuthorizationContext,
    AuthorizationResult,
    EffectivePermissionProvider,
    PolicyEvaluator,
    RequirePermission,
    RequireRole,
    RequireTenant,
    RoleResolver,
    TenantResolver,
)
from app.domains.identity.authorization import (
    AuthorizationService as AuthorizationServiceContract,
)
from app.domains.identity.authorization.policies import (
    AuthorizationPolicy,
    CompositeOperator,
    CompositePolicy,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser


class AuthorizationService(AuthorizationServiceContract):
    """Concrete, repo-backed Authorization Engine (ID-007).

    Composes :class:`EffectivePermissionProvider` / :class:`RoleResolver` /
    :class:`TenantResolver` / :class:`PolicyEvaluator`. For each evaluation it
    resolves roles and permissions fresh for the active tenant, computes
    ``is_super_admin`` from the resolved role names (data-driven — holding the
    ``super_admin`` system role — **never** ``principal.is_system``), builds an
    :class:`AuthorizationContext`, and evaluates the requested policy.

    Resolution is bounded: roles and permissions each cost 1 assignment query +
    1 batched role query, independent of the number of assignments (no N+1).
    """

    def __init__(
        self,
        provider: EffectivePermissionProvider,
        role_resolver: RoleResolver,
        tenant_resolver: TenantResolver,
        policy_evaluator: PolicyEvaluator | None = None,
    ) -> None:
        self._provider = provider
        self._roles = role_resolver
        self._tenants = tenant_resolver
        self._evaluator = policy_evaluator or PolicyEvaluator()

    def authorize(
        self,
        principal: ICurrentUser,
        policy: AuthorizationPolicy,
        *,
        resource_id: str | None = None,
        resource_type: str | None = None,
        resource_owner_tenant_id: str | None = None,
    ) -> AuthorizationResult:
        context = self._build_context(
            principal,
            resource_id=resource_id,
            resource_type=resource_type,
            resource_owner_tenant_id=resource_owner_tenant_id,
        )
        return self._evaluator.evaluate(policy, context)

    def check_permission(
        self,
        principal: ICurrentUser,
        code: PermissionCode,
        *,
        resource_owner_tenant_id: str | None = None,
    ) -> bool:
        tenant_id = self._tenants.resolve_active_tenant_id(principal)
        policy: AuthorizationPolicy = RequirePermission(code)
        if resource_owner_tenant_id is not None and tenant_id is not None:
            # BR-AUTHZ-06 scope check: the resource owner must be the active
            # tenant (waived for super admins inside RequireTenant).
            policy = CompositePolicy(
                CompositeOperator.AND, policy, RequireTenant(tenant_id)
            )
        result = self.authorize(
            principal, policy, resource_owner_tenant_id=resource_owner_tenant_id
        )
        return result.is_allowed

    def has_role(self, principal: ICurrentUser, role_name: str) -> bool:
        return self.authorize(principal, RequireRole(role_name)).is_allowed

    def effective_permissions(
        self, principal: ICurrentUser
    ) -> frozenset[PermissionCode]:
        user_id = principal.user_id
        if user_id is None:
            return frozenset()
        tenant_id = self._tenants.resolve_active_tenant_id(principal)
        return self._provider.effective_permissions(user_id, tenant_id)

    def _build_context(
        self,
        principal: ICurrentUser,
        *,
        resource_id: str | None,
        resource_type: str | None,
        resource_owner_tenant_id: str | None,
    ) -> AuthorizationContext:
        tenant_id = self._tenants.resolve_active_tenant_id(principal)
        user_id = principal.user_id
        if user_id is None:
            permissions: frozenset[PermissionCode] = frozenset()
            role_names: frozenset[str] = frozenset()
        else:
            permissions = self._provider.effective_permissions(user_id, tenant_id)
            role_names = self._roles.resolve_role_names(user_id, tenant_id)
        return AuthorizationContext(
            principal=principal,
            resource_id=resource_id,
            resource_type=resource_type,
            resource_owner_tenant_id=resource_owner_tenant_id,
            permissions=permissions,
            roles=role_names,
            tenant_id=tenant_id,
            is_system=principal.is_system,
            is_super_admin=SUPER_ADMIN_ROLE_NAME in role_names,
        )
