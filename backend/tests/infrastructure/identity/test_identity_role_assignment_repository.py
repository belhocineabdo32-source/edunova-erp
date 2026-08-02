from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.user import User
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.shared.exceptions import ConflictError
from app.domains.shared.identifier import UserId


def create_user_and_role(user_repo, role_repo) -> tuple[User, Role]:
    user = User.create(email=Email(value="assignment@example.com"))
    role = Role.create(name="teacher")
    user_repo.add(user)
    role_repo.add(role)
    return user, role


class TestSqlAlchemyRoleAssignmentRepository:
    def test_implements_repository_contract(self, role_assignment_repo):
        assert isinstance(role_assignment_repo, IRoleAssignmentRepository)

    def test_add_load_and_active_queries(self, user_repo, role_repo, role_assignment_repo, session):
        user, role = create_user_and_role(user_repo, role_repo)
        assignment = RoleAssignment.create(user_id=user.id, role_id=role.id)
        role_assignment_repo.add(assignment)
        session.flush()

        loaded = role_assignment_repo.get_by_id(assignment.id)
        assert loaded is not None
        assert loaded.user_id == user.id
        assert role_assignment_repo.get(str(assignment.id)).id == assignment.id
        assert role_assignment_repo.exists_by_id(assignment.id) is True
        assert role_assignment_repo.exists(user_id=str(user.id)) is True
        assert [item.id for item in role_assignment_repo.list_by_user(user.id)] == [assignment.id]
        assert [item.id for item in role_assignment_repo.list_active_by_user(user.id)] == [assignment.id]
        assert role_assignment_repo.exists_active_by_user_and_role(user.id, role.id) is True

    def test_active_query_excludes_future_expired_and_revoked_assignments(
        self, user_repo, role_repo, role_assignment_repo, session
    ):
        user, role = create_user_and_role(user_repo, role_repo)
        now = datetime.now(timezone.utc)
        future = RoleAssignment.create(
            user_id=user.id, role_id=role.id, valid_from=now + timedelta(days=1)
        )
        expired = RoleAssignment.create(
            user_id=user.id,
            role_id=role.id,
            valid_from=now - timedelta(days=2),
            valid_until=now - timedelta(days=1),
        )
        revoked = RoleAssignment.create(user_id=user.id, role_id=role.id)
        revoked.revoke(now)
        for assignment in (future, expired, revoked):
            role_assignment_repo.add(assignment)
        session.flush()

        assert role_assignment_repo.list_active_by_user(user.id) == []
        assert role_assignment_repo.exists_active_by_user_and_role(user.id, role.id) is False

    def test_update_concurrency_and_remove(self, user_repo, role_repo, role_assignment_repo, session):
        user, role = create_user_and_role(user_repo, role_repo)
        assignment = RoleAssignment.create(user_id=user.id, role_id=role.id)
        role_assignment_repo.add(assignment)
        session.flush()

        first = role_assignment_repo.get_by_id(assignment.id)
        second = role_assignment_repo.get_by_id(assignment.id)
        assert first is not None and second is not None
        first.revoke(datetime.now(timezone.utc))
        role_assignment_repo.update(first)
        session.flush()
        assert role_assignment_repo.get_by_id(assignment.id).version == 2

        second.revoke(datetime.now(timezone.utc))
        with pytest.raises(ConflictError):
            role_assignment_repo.update(second)

        role_assignment_repo.remove(first)
        session.flush()
        assert role_assignment_repo.get_by_id(assignment.id) is None


class TestListActiveByUserAndTenant:
    """ADR-027 §4: tenant-aware active assignments (global included)."""

    def test_returns_only_matching_tenant(
        self, user_repo, role_repo, role_assignment_repo, session
    ):
        user, role = create_user_and_role(user_repo, role_repo)
        tenant_a = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id="school-a"
        )
        tenant_b = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id="school-b"
        )
        for assignment in (tenant_a, tenant_b):
            role_assignment_repo.add(assignment)
        session.flush()

        result = role_assignment_repo.list_active_by_user_and_tenant(
            user.id, "school-a"
        )
        assert [assignment.id for assignment in result] == [tenant_a.id]

    def test_includes_global_assignments(
        self, user_repo, role_repo, role_assignment_repo, session
    ):
        user, role = create_user_and_role(user_repo, role_repo)
        global_assignment = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id=None
        )
        tenant_assignment = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id="school-a"
        )
        for assignment in (global_assignment, tenant_assignment):
            role_assignment_repo.add(assignment)
        session.flush()

        result = role_assignment_repo.list_active_by_user_and_tenant(
            user.id, "school-a"
        )
        assert {assignment.id for assignment in result} == {
            global_assignment.id,
            tenant_assignment.id,
        }

    def test_excludes_other_tenant_and_inactive(
        self, user_repo, role_repo, role_assignment_repo, session
    ):
        user, role = create_user_and_role(user_repo, role_repo)
        now = datetime.now(timezone.utc)
        other_tenant = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id="school-b"
        )
        revoked = RoleAssignment.create(
            user_id=user.id, role_id=role.id, tenant_id="school-a"
        )
        revoked.revoke(now)
        future = RoleAssignment.create(
            user_id=user.id,
            role_id=role.id,
            tenant_id="school-a",
            valid_from=now + timedelta(days=1),
        )
        for assignment in (other_tenant, revoked, future):
            role_assignment_repo.add(assignment)
        session.flush()

        assert (
            role_assignment_repo.list_active_by_user_and_tenant(user.id, "school-a")
            == []
        )

    def test_empty_when_no_user_assignments(self, role_assignment_repo):
        assert (
            role_assignment_repo.list_active_by_user_and_tenant(
                UserId("nobody"), "school-a"
            )
            == []
        )
