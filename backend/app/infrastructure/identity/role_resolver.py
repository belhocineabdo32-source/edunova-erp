from __future__ import annotations

from app.domains.identity.authorization import RoleResolver
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
)
from app.domains.shared.identifier import RoleId, UserId


class RepositoryRoleResolver(RoleResolver):
    """Resolves the roles a user holds within a tenant from the repositories.

    Same bounded query budget as :class:`RepositoryEffectivePermissionProvider`
    (1 assignment query + 1 batched role query — no N+1).
    """

    def __init__(
        self,
        assignment_repository: IRoleAssignmentRepository,
        role_repository: IRoleRepository,
    ) -> None:
        self._assignments = assignment_repository
        self._roles = role_repository

    def resolve_role_ids(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[RoleId]:
        assignments = self._load_assignments(user_id, tenant_id)
        return frozenset(assignment.role_id for assignment in assignments)

    def resolve_role_names(
        self, user_id: UserId, tenant_id: str | None
    ) -> frozenset[str]:
        assignments = self._load_assignments(user_id, tenant_id)
        role_ids = {assignment.role_id for assignment in assignments}
        roles = self._roles.list_by_ids(role_ids)
        return frozenset(role.name for role in roles)

    def _load_assignments(
        self, user_id: UserId, tenant_id: str | None
    ) -> list[RoleAssignment]:
        if tenant_id is None:
            return self._assignments.list_active_by_user(user_id)
        return self._assignments.list_active_by_user_and_tenant(user_id, tenant_id)
