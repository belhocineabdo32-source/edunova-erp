from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.current_user import ICurrentUser


class TenantResolver(ABC):
    """Resolves the active tenant of a request.

    The active tenant is ambient and immutable within a request (ADR-027 §9/10):
    it comes from ``ICurrentUser.tenant_id`` (hydrated from the JWT claim) and is
    never re-derived or re-queried server-side.
    """

    @abstractmethod
    def resolve_active_tenant_id(self, principal: ICurrentUser) -> str | None: ...
