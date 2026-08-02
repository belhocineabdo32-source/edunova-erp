from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.shared.identifier import RoleId, UserId


class RoleResolver(ABC):
    """Resolves the roles a user holds within a tenant.

    Resolution is scoped to the tenant plus global (system-role) assignments,
    per ADR-027 §4, and is keyed on identity primitives (``UserId``, tenant).
    """

    @abstractmethod
    def resolve_role_ids(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[RoleId]: ...

    @abstractmethod
    def resolve_role_names(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[str]: ...
