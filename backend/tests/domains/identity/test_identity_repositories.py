from __future__ import annotations

import pytest

from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.session import Session
from app.domains.identity.entities.user import User
from app.domains.identity.identifiers import RoleAssignmentId, SessionId
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
    ISessionRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.identifier import RoleId, UserId


class InMemoryUserRepository(IUserRepository):
    def next_id(self) -> UserId:
        return UserId("next-user")

    def add(self, user: User) -> None:
        pass

    def update(self, user: User) -> None:
        pass

    def remove(self, user: User) -> None:
        pass

    def get(self, user_id: str) -> User | None:
        return None

    def get_by_id(self, user_id: UserId) -> User | None:
        return None

    def exists_by_id(self, id: UserId) -> bool:
        return False

    def get_by_email(self, email) -> User | None:
        return None

    def get_by_username(self, username) -> User | None:
        return None

    def exists_by_email(self, email) -> bool:
        return False

    def exists_by_username(self, username) -> bool:
        return False

    def exists(self, **filters) -> bool:
        return False


class InMemoryRoleRepository(IRoleRepository):
    def next_id(self) -> RoleId:
        return RoleId("next-role")

    def add(self, role: Role) -> None:
        pass

    def update(self, role: Role) -> None:
        pass

    def remove(self, role: Role) -> None:
        pass

    def get(self, role_id: str) -> Role | None:
        return None

    def get_by_id(self, role_id: RoleId) -> Role | None:
        return None

    def exists_by_id(self, id: RoleId) -> bool:
        return False

    def get_by_name(self, name: str) -> Role | None:
        return None

    def exists_by_name(self, name: str) -> bool:
        return False

    def list_all(self) -> list[Role]:
        return []

    def list_by_permission(self, code: PermissionCode) -> list[Role]:
        return []

    def list_by_ids(self, role_ids) -> list[Role]:  # type: ignore[override]
        return []

    def exists(self, **filters) -> bool:
        return False


class InMemoryRoleAssignmentRepository(IRoleAssignmentRepository):
    def next_id(self) -> RoleAssignmentId:
        return RoleAssignmentId("next-assign")

    def add(self, assignment: RoleAssignment) -> None:
        pass

    def update(self, assignment: RoleAssignment) -> None:
        pass

    def remove(self, assignment: RoleAssignment) -> None:
        pass

    def get(self, assignment_id: str) -> RoleAssignment | None:
        return None

    def get_by_id(self, assignment_id: RoleAssignmentId) -> RoleAssignment | None:
        return None

    def exists_by_id(self, id: RoleAssignmentId) -> bool:
        return False

    def list_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return []

    def list_active_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return []

    def list_active_by_user_and_tenant(
        self, user_id: UserId, tenant_id: str
    ) -> list[RoleAssignment]:  # type: ignore[override]
        return []

    def exists_active_by_user_and_role(self, user_id: UserId, role_id: RoleId) -> bool:
        return False

    def exists(self, **filters) -> bool:
        return False


class InMemorySessionRepository(ISessionRepository):
    def next_id(self) -> SessionId:
        return SessionId("next-session")

    def add(self, session: Session) -> None:
        pass

    def update(self, session: Session) -> None:
        pass

    def remove(self, session: Session) -> None:
        pass

    def get(self, session_id: str) -> Session | None:
        return None

    def get_by_id(self, session_id: SessionId) -> Session | None:
        return None

    def exists_by_id(self, id: SessionId) -> bool:
        return False

    def get_by_refresh_token_hash(self, refresh_token_hash: str) -> Session | None:
        return None

    def list_by_user(self, user_id: UserId) -> list[Session]:
        return []

    def list_active_by_user(self, user_id: UserId) -> list[Session]:
        return []

    def exists(self, **filters) -> bool:
        return False


class TestIdentityRepositoryInterfaces:
    @pytest.mark.parametrize("repo_cls", [IUserRepository, IRoleRepository, IRoleAssignmentRepository, ISessionRepository])
    def test_interfaces_are_abstract(self, repo_cls):
        with pytest.raises(TypeError):
            repo_cls()

    def test_user_repository_is_concretizable(self):
        assert InMemoryUserRepository() is not None

    def test_role_repository_is_concretizable(self):
        assert InMemoryRoleRepository() is not None

    def test_role_assignment_repository_is_concretizable(self):
        assert InMemoryRoleAssignmentRepository() is not None

    def test_session_repository_is_concretizable(self):
        assert InMemorySessionRepository() is not None

    def test_user_repository_exposes_domain_lookups(self):
        repo = InMemoryUserRepository()
        assert callable(repo.get_by_email)
        assert callable(repo.get_by_username)
        assert callable(repo.exists_by_email)
        assert callable(repo.exists_by_username)
        assert callable(repo.next_id)

    def test_session_repository_exposes_refresh_token_lookup(self):
        repo = InMemorySessionRepository()
        assert callable(repo.get_by_refresh_token_hash)
        assert callable(repo.list_active_by_user)

    def test_role_assignment_repository_exposes_user_lookups(self):
        repo = InMemoryRoleAssignmentRepository()
        assert callable(repo.list_by_user)
        assert callable(repo.list_active_by_user)
        assert callable(repo.exists_active_by_user_and_role)

    def test_role_repository_exposes_name_and_permission_lookups(self):
        repo = InMemoryRoleRepository()
        assert callable(repo.get_by_name)
        assert callable(repo.exists_by_name)
        assert callable(repo.list_by_permission)
