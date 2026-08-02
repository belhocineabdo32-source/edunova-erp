from __future__ import annotations

from abc import abstractmethod
from enum import Enum

from app.domains.identity.authorization.context import AuthorizationContext
from app.domains.identity.authorization.decision import AuthorizationDecision
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.guard import Guard
from app.domains.shared.policy import Policy


class AuthorizationPolicy(Policy):
    """Base class for authorization policies (RBAC / permission / tenant).

    Policies are pure: they decide ALLOW/DENY from the resolved
    :class:`AuthorizationContext` and never touch repositories or business
    bounded contexts. The only global bypass is ``context.is_super_admin``
    (BR-AUTHZ-07); ``principal.is_system`` never bypasses.
    """

    @abstractmethod
    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision: ...

    @abstractmethod
    def failure_code(self) -> str: ...


class RequireRole(AuthorizationPolicy):
    """ALLOW when the principal holds any of the named roles."""

    def __init__(self, *role_names: str) -> None:
        Guard.against_null_or_empty(role_names, "role_names")
        self._role_names = frozenset(role_names)

    def policy_name(self) -> str:
        return "RequireRole"

    def description(self) -> str:
        return f"requires one of roles: {', '.join(sorted(self._role_names))}"

    def failure_code(self) -> str:
        return "ROLE_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.is_super_admin or (context.roles & self._role_names):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY


class RequirePermission(AuthorizationPolicy):
    """ALLOW when the principal holds *all* the named permissions."""

    def __init__(self, *codes: PermissionCode) -> None:
        Guard.against_null_or_empty(codes, "codes")
        self._codes = frozenset(codes)

    def policy_name(self) -> str:
        return "RequirePermission"

    def description(self) -> str:
        return f"requires all permissions: {', '.join(sorted(str(c) for c in self._codes))}"

    def failure_code(self) -> str:
        return "PERMISSION_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.is_super_admin or (self._codes <= context.permissions):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY


class RequireAnyPermission(AuthorizationPolicy):
    """ALLOW when the principal holds at least one of the named permissions."""

    def __init__(self, *codes: PermissionCode) -> None:
        Guard.against_null_or_empty(codes, "codes")
        self._codes = frozenset(codes)

    def policy_name(self) -> str:
        return "RequireAnyPermission"

    def description(self) -> str:
        return f"requires any of permissions: {', '.join(sorted(str(c) for c in self._codes))}"

    def failure_code(self) -> str:
        return "ANY_PERMISSION_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.is_super_admin or (self._codes & context.permissions):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY


class RequireAllPermissions(AuthorizationPolicy):
    """ALLOW when the principal holds every named permission (alias of
    ``RequirePermission`` kept for explicit policy-matrix documentation)."""

    def __init__(self, *codes: PermissionCode) -> None:
        Guard.against_null_or_empty(codes, "codes")
        self._codes = frozenset(codes)

    def policy_name(self) -> str:
        return "RequireAllPermissions"

    def description(self) -> str:
        return f"requires all permissions: {', '.join(sorted(str(c) for c in self._codes))}"

    def failure_code(self) -> str:
        return "ALL_PERMISSIONS_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.is_super_admin or (self._codes <= context.permissions):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY


class RequireTenant(AuthorizationPolicy):
    """ALLOW when the active tenant matches and the resource, when present, is
    owned by that tenant (BR-AUTHZ-06 scope check).

    The active-tenant match is exact — even a super admin acts within their
    ambient active tenant. The *resource ownership* check is waived for super
    admins (BR-AUTHZ-07 spans all tenants).
    """

    def __init__(self, tenant_id: str) -> None:
        Guard.against_empty(tenant_id, "tenant_id")
        self._tenant_id = tenant_id

    def policy_name(self) -> str:
        return "RequireTenant"

    def description(self) -> str:
        return f"requires active tenant {self._tenant_id}"

    def failure_code(self) -> str:
        return "TENANT_MISMATCH"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.tenant_id != self._tenant_id:
            return AuthorizationDecision.DENY
        if (
            context.resource_owner_tenant_id is not None
            and context.resource_owner_tenant_id != self._tenant_id
            and not context.is_super_admin
        ):
            return AuthorizationDecision.DENY
        return AuthorizationDecision.ALLOW


class RequireSystemRole(AuthorizationPolicy):
    """ALLOW when the principal is a super admin or holds a named system role.

    ``RequireSystemRole("sys_admin")`` gates privileged operations for
    operators; super admin bypasses it (BR-AUTHZ-07).
    """

    def __init__(self, *role_names: str) -> None:
        Guard.against_null_or_empty(role_names, "role_names")
        self._role_names = frozenset(role_names)

    def policy_name(self) -> str:
        return "RequireSystemRole"

    def description(self) -> str:
        return f"requires system role: {', '.join(sorted(self._role_names))}"

    def failure_code(self) -> str:
        return "SYSTEM_ROLE_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if context.is_super_admin or (context.roles & self._role_names):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY


class CompositeOperator(Enum):
    AND = "and"
    OR = "or"


class CompositePolicy(AuthorizationPolicy):
    """Combines child policies with AND / OR semantics.

    Evaluates children left to right, short-circuiting on AND-DENY / OR-ALLOW.
    """

    def __init__(
        self, operator: CompositeOperator, *policies: AuthorizationPolicy
    ) -> None:
        Guard.against_null_or_empty(policies, "policies")
        self._operator = operator
        self._policies = policies

    def policy_name(self) -> str:
        return f"CompositePolicy({self._operator.value})"

    def description(self) -> str:
        joiner = " AND " if self._operator is CompositeOperator.AND else " OR "
        return joiner.join(p.policy_name() for p in self._policies)

    def failure_code(self) -> str:
        return "COMPOSITE_POLICY_REQUIRED"

    def evaluate(self, context: AuthorizationContext) -> AuthorizationDecision:
        if self._operator is CompositeOperator.AND:
            if all(
                p.evaluate(context) is AuthorizationDecision.ALLOW
                for p in self._policies
            ):
                return AuthorizationDecision.ALLOW
            return AuthorizationDecision.DENY
        if any(
            p.evaluate(context) is AuthorizationDecision.ALLOW
            for p in self._policies
        ):
            return AuthorizationDecision.ALLOW
        return AuthorizationDecision.DENY
