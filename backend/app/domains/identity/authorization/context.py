from __future__ import annotations

from dataclasses import dataclass

from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser


@dataclass(frozen=True)
class AuthorizationContext:
    """Immutable evaluation context for authorization policies.

    Carries the principal plus a *generic* resource contract
    (``resource_id`` / ``resource_type`` / ``resource_owner_tenant_id``) and the
    resolved role/permission/tenant snapshot for the principal. The
    AuthorizationService populates the resolved fields; policies are pure and
    never access repositories or business bounded contexts.

    ``is_system`` and ``is_super_admin`` are independent concepts: only
    ``is_super_admin`` grants a global authorization bypass (BR-AUTHZ-07).
    System/background identities are evaluated by their actual roles and
    permissions, never by an automatic bypass.
    """

    principal: ICurrentUser
    resource_id: str | None = None
    resource_type: str | None = None
    resource_owner_tenant_id: str | None = None
    permissions: frozenset[PermissionCode] = frozenset()
    roles: frozenset[str] = frozenset()
    tenant_id: str | None = None
    is_system: bool = False
    is_super_admin: bool = False
