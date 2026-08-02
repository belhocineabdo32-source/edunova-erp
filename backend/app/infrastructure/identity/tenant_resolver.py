from __future__ import annotations

from app.domains.identity.authorization import TenantResolver
from app.domains.shared.current_user import ICurrentUser


class ClaimTenantResolver(TenantResolver):
    """Returns the ambient active tenant from the principal's claims.

    The active tenant is never re-derived or re-queried server-side
    (ADR-027 §9/10): it travels on the JWT ``tenant_id`` claim and is hydrated
    into ``ICurrentUser.tenant_id`` by ``InfrastructureCurrentUser.from_claims``
    at the API boundary. It is immutable for the remainder of the request.
    """

    def resolve_active_tenant_id(self, principal: ICurrentUser) -> str | None:
        return principal.tenant_id
