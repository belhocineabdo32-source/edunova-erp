from __future__ import annotations

from abc import abstractmethod
from collections.abc import Collection

from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.session import Session
from app.domains.identity.entities.user import User
from app.domains.identity.identifiers import RoleAssignmentId, SessionId
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.identity.value_objects.username import Username
from app.domains.shared.identifier import RoleId, UserId
from app.domains.shared.read_repository import IReadRepository
from app.domains.shared.repository import Repository


class IUserRepository(Repository[User], IReadRepository[User, UserId]):
    @abstractmethod
    def next_id(self) -> UserId: ...

    @abstractmethod
    def add(self, user: User) -> None: ...

    @abstractmethod
    def update(self, user: User) -> None: ...

    @abstractmethod
    def remove(self, user: User) -> None: ...

    @abstractmethod
    def get(self, user_id: str) -> User | None: ...

    @abstractmethod
    def get_by_id(self, user_id: UserId) -> User | None: ...

    @abstractmethod
    def exists_by_id(self, id: UserId) -> bool: ...

    @abstractmethod
    def get_by_email(self, email: Email) -> User | None: ...

    @abstractmethod
    def get_by_username(self, username: Username) -> User | None: ...

    @abstractmethod
    def exists_by_email(self, email: Email) -> bool: ...

    @abstractmethod
    def exists_by_username(self, username: Username) -> bool: ...


class IRoleRepository(Repository[Role], IReadRepository[Role, RoleId]):
    @abstractmethod
    def next_id(self) -> RoleId: ...

    @abstractmethod
    def add(self, role: Role) -> None: ...

    @abstractmethod
    def update(self, role: Role) -> None: ...

    @abstractmethod
    def remove(self, role: Role) -> None: ...

    @abstractmethod
    def get(self, role_id: str) -> Role | None: ...

    @abstractmethod
    def get_by_id(self, role_id: RoleId) -> Role | None: ...

    @abstractmethod
    def exists_by_id(self, id: RoleId) -> bool: ...

    @abstractmethod
    def get_by_name(self, name: str) -> Role | None: ...

    @abstractmethod
    def exists_by_name(self, name: str) -> bool: ...

    @abstractmethod
    def list_all(self) -> list[Role]: ...

    @abstractmethod
    def list_by_permission(self, code: PermissionCode) -> list[Role]: ...

    @abstractmethod
    def list_by_ids(self, role_ids: Collection[RoleId]) -> list[Role]:
        """Batch-load roles (with their permissions) in bounded queries.

        Implementations must avoid N+1 loading: a single ``WHERE id IN (...)"
        query for the roles and one more for their permissions, independent of
        the number of role ids. Authorization resolution depends on this bound.
        """


class IRoleAssignmentRepository(
    Repository[RoleAssignment], IReadRepository[RoleAssignment, RoleAssignmentId]
):
    @abstractmethod
    def next_id(self) -> RoleAssignmentId: ...

    @abstractmethod
    def add(self, assignment: RoleAssignment) -> None: ...

    @abstractmethod
    def update(self, assignment: RoleAssignment) -> None: ...

    @abstractmethod
    def remove(self, assignment: RoleAssignment) -> None: ...

    @abstractmethod
    def get(self, assignment_id: str) -> RoleAssignment | None: ...

    @abstractmethod
    def get_by_id(self, assignment_id: RoleAssignmentId) -> RoleAssignment | None: ...

    @abstractmethod
    def exists_by_id(self, id: RoleAssignmentId) -> bool: ...

    @abstractmethod
    def list_by_user(self, user_id: UserId) -> list[RoleAssignment]: ...

    @abstractmethod
    def list_active_by_user(self, user_id: UserId) -> list[RoleAssignment]: ...

    @abstractmethod
    def list_active_by_user_and_tenant(
        self, user_id: UserId, tenant_id: str
    ) -> list[RoleAssignment]:
        """Active assignments for *user_id* scoped to *tenant_id*.

        Includes both assignments whose ``tenant_id`` equals *tenant_id* and
        global assignments (``tenant_id IS NULL``), because system/global-role
        memberships span all tenants (ADR-027 §4, BR-AUTHZ-07).
        """

    @abstractmethod
    def exists_active_by_user_and_role(
        self, user_id: UserId, role_id: RoleId
    ) -> bool: ...


class ISessionRepository(Repository[Session], IReadRepository[Session, SessionId]):
    @abstractmethod
    def next_id(self) -> SessionId: ...

    @abstractmethod
    def add(self, session: Session) -> None: ...

    @abstractmethod
    def update(self, session: Session) -> None: ...

    @abstractmethod
    def remove(self, session: Session) -> None: ...

    @abstractmethod
    def get(self, session_id: str) -> Session | None: ...

    @abstractmethod
    def get_by_id(self, session_id: SessionId) -> Session | None: ...

    @abstractmethod
    def exists_by_id(self, id: SessionId) -> bool: ...

    @abstractmethod
    def get_by_refresh_token_hash(self, refresh_token_hash: str) -> Session | None: ...

    @abstractmethod
    def list_by_user(self, user_id: UserId) -> list[Session]: ...

    @abstractmethod
    def list_active_by_user(self, user_id: UserId) -> list[Session]: ...
