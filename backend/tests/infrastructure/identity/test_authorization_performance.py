from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

import pytest
from sqlalchemy import event

from app.domains.identity.authorization import RequirePermission
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.audit_info import AuditInfo
from app.infrastructure.current_user import InfrastructureCurrentUser
from app.infrastructure.identity import (
    AuthorizationService,
    ClaimTenantResolver,
    RepositoryEffectivePermissionProvider,
    RepositoryRoleResolver,
)

# Query budget per resolution: 1 assignment query + 2 batched role queries.
MAX_RESOLUTION_QUERIES = 4
# service.authorize resolves roles AND permissions -> ~6 queries.
MAX_AUTHORIZE_QUERIES = 8


def seed_user_with_roles(
    user_repo, role_repo, role_assignment_repo, session, n_roles: int
) -> User:
    now = datetime.now(timezone.utc)
    audit = AuditInfo(created_at=now)
    user = User.create(email=Email(value="perf@example.com"), audit_info=audit)
    user_repo.add(user)
    for i in range(n_roles):
        role = Role.create(name=f"role-{i}", tenant_id="school-a", audit_info=audit)
        role.add_permission(PermissionCode(value=f"module.perm_{i}_1"))
        role.add_permission(PermissionCode(value=f"module.perm_{i}_2"))
        role.add_permission(PermissionCode(value=f"module.perm_{i}_3"))
        role_repo.add(role)
        role_assignment_repo.add(
            RoleAssignment.create(
                user_id=user.id, role_id=role.id, tenant_id="school-a", audit_info=audit
            )
        )
    session.flush()
    return user


def count_queries(engine, fn: Callable[[], object]) -> int:
    counter = {"n": 0}

    def before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        del conn, cursor, statement, parameters, context, executemany
        counter["n"] += 1

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        fn()
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    return counter["n"]


class TestAuthorizationQueryBudget:
    """Proves authorization resolution has NO N+1 behavior: the query count is
    bounded and constant in the number of role assignments."""

    @pytest.mark.parametrize("n_roles", [1, 12])
    def test_effective_permissions_is_bounded(
        self, engine, session, user_repo, role_repo, role_assignment_repo, n_roles
    ):
        user = seed_user_with_roles(
            user_repo, role_repo, role_assignment_repo, session, n_roles
        )
        provider = RepositoryEffectivePermissionProvider(role_assignment_repo, role_repo)

        queries = count_queries(
            engine, lambda: provider.effective_permissions(user.id, "school-a")
        )

        assert queries <= MAX_RESOLUTION_QUERIES

    @pytest.mark.parametrize("n_roles", [1, 12])
    def test_resolve_role_names_is_bounded(
        self, engine, session, user_repo, role_repo, role_assignment_repo, n_roles
    ):
        user = seed_user_with_roles(
            user_repo, role_repo, role_assignment_repo, session, n_roles
        )
        resolver = RepositoryRoleResolver(role_assignment_repo, role_repo)

        queries = count_queries(
            engine, lambda: resolver.resolve_role_names(user.id, "school-a")
        )

        assert queries <= MAX_RESOLUTION_QUERIES

    @pytest.mark.parametrize("n_roles", [1, 12])
    def test_authorization_service_authorize_is_bounded(
        self, engine, session, user_repo, role_repo, role_assignment_repo, n_roles
    ):
        user = seed_user_with_roles(
            user_repo, role_repo, role_assignment_repo, session, n_roles
        )
        service = AuthorizationService(
            RepositoryEffectivePermissionProvider(role_assignment_repo, role_repo),
            RepositoryRoleResolver(role_assignment_repo, role_repo),
            ClaimTenantResolver(),
        )
        principal = InfrastructureCurrentUser.from_claims(
            {"sub": str(user.id), "tenant_id": "school-a"}
        )
        code = PermissionCode(value="module.perm_0_1")

        queries = count_queries(
            engine,
            lambda: service.authorize(principal, RequirePermission(code)),
        )

        assert queries <= MAX_AUTHORIZE_QUERIES
