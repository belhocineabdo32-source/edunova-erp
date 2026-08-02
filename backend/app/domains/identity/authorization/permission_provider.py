from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.identifier import UserId


class EffectivePermissionProvider(ABC):
    """Resolves the effective permission set of a user within a tenant.

    The AuthorizationService depends on this abstraction — never on repository
    resolution directly — so a caching implementation (Redis / in-memory) can be
    introduced later without changing the authorization API. ID-007 does NOT
    implement caching; it only establishes the seam.

    Resolution is keyed on the identity primitives (``UserId``, ``tenant_id``),
    mirroring ADR-027's per-(user, tenant) permission model. Global (system-role)
    assignments are included.
    """

    @abstractmethod
    def effective_permissions(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[PermissionCode]:
        """Union of permission codes over the user's active role assignments
        within *tenant_id* (global assignments included)."""

    @abstractmethod
    def has_permission(
        self, user_id: UserId, code: PermissionCode, tenant_id: str | None
    ) -> bool: ...
