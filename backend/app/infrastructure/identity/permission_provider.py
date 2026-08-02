from __future__ import annotations

from app.domains.identity.authorization import EffectivePermissionProvider
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.identifier import UserId


class RepositoryEffectivePermissionProvider(EffectivePermissionProvider):
    """Resolves effective permissions from the Identity repositories.

    Query budget per resolution (no N+1 — constant in the number of role
    assignments):
      1. ``IRoleAssignmentRepository.list_active_by_user_and_tenant`` — the
         active assignments within the tenant (plus global ones).
      2. ``IRoleRepository.list_by_ids`` — batched role + permission loading.
    = bounded queries regardless of how many roles the user holds.

    ID-007 does NOT cache; this provider exists behind the
    :class:`EffectivePermissionProvider` seam so a Redis / in-memory cache can be
    added later without changing the authorization API.
    """

    def __init__(
        self,
        assignment_repository: IRoleAssignmentRepository,
        role_repository: IRoleRepository,
    ) -> None:
        self._assignments = assignment_repository
        self._roles = role_repository

    def effective_permissions(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[PermissionCode]:
        assignments = self._load_assignments(user_id, tenant_id)
        role_ids = {assignment.role_id for assignment in assignments}
        roles = self._roles.list_by_ids(role_ids)
        return frozenset(code for role in roles for code in role.permissions)

    def has_permission(
        self, user_id: UserId, code: PermissionCode, tenant_id: str | None
    ) -> bool:
        return code in self.effective_permissions(user_id, tenant_id)

    def _load_assignments(
        self, user_id: UserId, tenant_id: str | None
    ) -> list[RoleAssignment]:
        if tenant_id is None:
            return self._assignments.list_active_by_user(user_id)
        return self._assignments.list_active_by_user_and_tenant(user_id, tenant_id)
