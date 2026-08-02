from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.identity.authorization.decision import AuthorizationResult
from app.domains.identity.authorization.policies import AuthorizationPolicy
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser


class AuthorizationService(ABC):
    """Contract for the Authorization Engine.

    The concrete implementation lives in Infrastructure (repo-backed) and
    depends on :class:`EffectivePermissionProvider` / :class:`RoleResolver` /
    :class:`TenantResolver` / :class:`PolicyEvaluator` — never on repositories
    directly. It resolves roles and permissions fresh for the active tenant,
    builds an :class:`AuthorizationContext`, and evaluates the requested policy.
    """

    @abstractmethod
    def authorize(
        self,
        principal: ICurrentUser,
        policy: AuthorizationPolicy,
        *,
        resource_id: str | None = None,
        resource_type: str | None = None,
        resource_owner_tenant_id: str | None = None,
    ) -> AuthorizationResult: ...

    @abstractmethod
    def check_permission(
        self,
        principal: ICurrentUser,
        code: PermissionCode,
        *,
        resource_owner_tenant_id: str | None = None,
    ) -> bool: ...

    @abstractmethod
    def has_role(self, principal: ICurrentUser, role_name: str) -> bool: ...

    @abstractmethod
    def effective_permissions(
        self, principal: ICurrentUser
    ) -> frozenset[PermissionCode]: ...
