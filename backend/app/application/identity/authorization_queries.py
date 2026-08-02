from __future__ import annotations

from app.application.query import Query


class GetUserPermissionsQuery(Query):
    """Resolve the effective permissions of *user_id* within *tenant_id*.

    ``tenant_id`` is the authorization scope (ADR-027 §2): when provided, only
    assignments within that tenant (plus global ones) contribute.
    """

    def __init__(self, user_id: str, tenant_id: str | None = None) -> None:
        super().__init__()
        self.user_id = user_id
        self.tenant_id = tenant_id


class CheckPermissionQuery(Query):
    """Check a single permission for *user_id* within *tenant_id*.

    ``resource_owner_tenant_id``, when set, applies the BR-AUTHZ-06 scope check:
    a resource owned by another tenant is denied unless the user is a super
    admin (BR-AUTHZ-07).
    """

    def __init__(
        self,
        user_id: str,
        permission_code: str,
        tenant_id: str | None = None,
        resource_owner_tenant_id: str | None = None,
    ) -> None:
        super().__init__()
        self.user_id = user_id
        self.permission_code = permission_code
        self.tenant_id = tenant_id
        self.resource_owner_tenant_id = resource_owner_tenant_id


class ListUserTenantsQuery(Query):
    """List the tenants the user belongs to (via active role assignments)."""

    def __init__(self, user_id: str) -> None:
        super().__init__()
        self.user_id = user_id
