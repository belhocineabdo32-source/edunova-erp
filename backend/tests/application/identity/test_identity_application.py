from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.identity.commands import (
    ActivateUserCommand,
    AssignRoleCommand,
    ChangePasswordCommand,
    CreateRoleCommand,
    CreateSessionCommand,
    CreateUserCommand,
    DeactivateUserCommand,
    DeleteRoleCommand,
    ExpireSessionCommand,
    RevokeRoleCommand,
    RevokeSessionCommand,
)
from app.application.identity.dtos import (
    RoleAssignmentDTO,
    RoleDTO,
    SessionDTO,
    UserDTO,
)
from app.application.identity.handlers import (
    ActivateUserHandler,
    AssignRoleHandler,
    ChangePasswordHandler,
    CreateRoleHandler,
    CreateSessionHandler,
    CreateUserHandler,
    DeactivateUserHandler,
    DeleteRoleHandler,
    ExpireSessionHandler,
    GetRoleHandler,
    GetUserByEmailHandler,
    GetUserHandler,
    ListRolesHandler,
    ListUserRolesHandler,
    ListUserSessionsHandler,
    RevokeRoleHandler,
    RevokeSessionHandler,
)
from app.application.identity.policies import SessionLifetimePolicy
from app.application.identity.queries import (
    GetRoleQuery,
    GetUserByEmailQuery,
    GetUserQuery,
    ListRolesQuery,
    ListUserRolesQuery,
    ListUserSessionsQuery,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User, UserStatus
from app.domains.identity.events.identity_events import (
    PasswordChanged,
    RoleAssigned,
    RoleRevoked,
    SessionCreated,
    SessionExpired,
    SessionRevoked,
    UserActivated,
    UserCreated,
    UserDisabled,
)
from app.domains.identity.identifiers import (
    RefreshTokenId,
    RoleAssignmentId,
    SessionId,
)
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
    ISessionRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.username import Username
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import RoleId, UserId

PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$abcdefghijklmnopqrstuvwxyz0123456789"
)
TOKEN_HASH = "token-hash-1234567890"

FIXED_NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _now() -> datetime:
    return FIXED_NOW


# --- In-memory repositories (implement the Identity ABCs only) ---


class InMemoryUserRepository(IUserRepository):
    def __init__(self) -> None:
        self._store: dict[UserId, User] = {}
        self._seq = 0

    def next_id(self) -> UserId:
        self._seq += 1
        return UserId(f"user-{self._seq}")

    def add(self, user: User) -> None:
        self._store[user.id] = user

    def update(self, user: User) -> None:
        self._store[user.id] = user

    def remove(self, user: User) -> None:
        self._store.pop(user.id, None)

    def get(self, user_id: str) -> User | None:
        return self._store.get(UserId(user_id))

    def get_by_id(self, user_id: UserId) -> User | None:
        return self._store.get(user_id)

    def exists_by_id(self, id: UserId) -> bool:
        return id in self._store

    def get_by_email(self, email: Email) -> User | None:
        for user in self._store.values():
            if user.email == email:
                return user
        return None

    def get_by_username(self, username: Username) -> User | None:
        for user in self._store.values():
            if user.username == username:
                return user
        return None

    def exists_by_email(self, email: Email) -> bool:
        return self.get_by_email(email) is not None

    def exists_by_username(self, username: Username) -> bool:
        return self.get_by_username(username) is not None

    def exists(self, **filters: object) -> bool:
        for user in self._store.values():
            if all(getattr(user, key, None) == value for key, value in filters.items()):
                return True
        return False


class InMemoryRoleRepository(IRoleRepository):
    def __init__(self) -> None:
        self._store: dict[RoleId, Role] = {}
        self._seq = 0

    def next_id(self) -> RoleId:
        self._seq += 1
        return RoleId(f"role-{self._seq}")

    def add(self, role: Role) -> None:
        self._store[role.id] = role

    def update(self, role: Role) -> None:
        self._store[role.id] = role

    def remove(self, role: Role) -> None:
        self._store.pop(role.id, None)

    def get(self, role_id: str) -> Role | None:
        return self._store.get(RoleId(role_id))

    def get_by_id(self, role_id: RoleId) -> Role | None:
        return self._store.get(role_id)

    def exists_by_id(self, id: RoleId) -> bool:
        return id in self._store

    def get_by_name(self, name: str) -> Role | None:
        for role in self._store.values():
            if role.name == name:
                return role
        return None

    def exists_by_name(self, name: str) -> bool:
        return self.get_by_name(name) is not None

    def list_all(self) -> list[Role]:
        return list(self._store.values())

    def list_by_permission(self, code) -> list[Role]:  # type: ignore[override]
        return [role for role in self._store.values() if role.has_permission(code)]

    def list_by_ids(self, role_ids) -> list[Role]:  # type: ignore[override]
        return [self._store[role_id] for role_id in role_ids if role_id in self._store]

    def exists(self, **filters: object) -> bool:
        for role in self._store.values():
            if all(getattr(role, key, None) == value for key, value in filters.items()):
                return True
        return False


class InMemoryRoleAssignmentRepository(IRoleAssignmentRepository):
    def __init__(self) -> None:
        self._store: dict[RoleAssignmentId, RoleAssignment] = {}
        self._seq = 0

    def next_id(self) -> RoleAssignmentId:
        self._seq += 1
        return RoleAssignmentId(f"assignment-{self._seq}")

    def add(self, assignment: RoleAssignment) -> None:
        self._store[assignment.id] = assignment

    def update(self, assignment: RoleAssignment) -> None:
        self._store[assignment.id] = assignment

    def remove(self, assignment: RoleAssignment) -> None:
        self._store.pop(assignment.id, None)

    def get(self, assignment_id: str) -> RoleAssignment | None:
        return self._store.get(RoleAssignmentId(assignment_id))

    def get_by_id(self, assignment_id: RoleAssignmentId) -> RoleAssignment | None:
        return self._store.get(assignment_id)

    def exists_by_id(self, id: RoleAssignmentId) -> bool:
        return id in self._store

    def list_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return [a for a in self._store.values() if a.user_id == user_id]

    def list_active_by_user(self, user_id: UserId) -> list[RoleAssignment]:
        return [a for a in self.list_by_user(user_id) if a.is_active_at(_now())]

    def list_active_by_user_and_tenant(
        self, user_id: UserId, tenant_id: str
    ) -> list[RoleAssignment]:
        return [
            a
            for a in self.list_active_by_user(user_id)
            if a.tenant_id is None or a.tenant_id == tenant_id
        ]

    def exists_active_by_user_and_role(self, user_id: UserId, role_id: RoleId) -> bool:
        return any(
            a.user_id == user_id and a.role_id == role_id and a.is_active_at(_now())
            for a in self._store.values()
        )

    def exists(self, **filters: object) -> bool:
        for assignment in self._store.values():
            if all(
                getattr(assignment, key, None) == value
                for key, value in filters.items()
            ):
                return True
        return False


class InMemorySessionRepository(ISessionRepository):
    def __init__(self) -> None:
        self._store: dict[SessionId, IdentitySession] = {}
        self._seq = 0

    def next_id(self) -> SessionId:
        self._seq += 1
        return SessionId(f"session-{self._seq}")

    def add(self, session: IdentitySession) -> None:
        self._store[session.id] = session

    def update(self, session: IdentitySession) -> None:
        self._store[session.id] = session

    def remove(self, session: IdentitySession) -> None:
        self._store.pop(session.id, None)

    def get(self, session_id: str) -> IdentitySession | None:
        return self._store.get(SessionId(session_id))

    def get_by_id(self, session_id: SessionId) -> IdentitySession | None:
        return self._store.get(session_id)

    def exists_by_id(self, id: SessionId) -> bool:
        return id in self._store

    def get_by_refresh_token_hash(self, refresh_token_hash: str) -> IdentitySession | None:
        for session in self._store.values():
            if session.refresh_token_hash == refresh_token_hash:
                return session
        return None

    def list_by_user(self, user_id: UserId) -> list[IdentitySession]:
        return [s for s in self._store.values() if s.user_id == user_id]

    def list_active_by_user(self, user_id: UserId) -> list[IdentitySession]:
        return [
            s for s in self.list_by_user(user_id) if s.is_active_at(_now())
        ]

    def exists(self, **filters: object) -> bool:
        for session in self._store.values():
            if all(getattr(session, key, None) == value for key, value in filters.items()):
                return True
        return False


# --- Fakes ---


class FakeUnitOfWork(UnitOfWork):
    def __init__(self) -> None:
        self.committed = False
        self._fail_on_commit = False

    def fail_on_commit(self) -> None:
        self._fail_on_commit = True

    def commit(self) -> None:
        if self._fail_on_commit:
            raise RuntimeError("simulated commit failure")
        self.committed = True

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class FakeEventPublisher:
    def __init__(self) -> None:
        self.published_events: list = []

    def publish(self, event: object) -> None:
        self.published_events.append(event)

    def publish_many(self, events: list) -> None:
        self.published_events.extend(events)

    def subscribe(self, event_type: type, handler: object) -> None:
        pass


# --- Seeds ---


def _seed_user(
    repo: InMemoryUserRepository,
    email: str = "user@example.com",
    username: str | None = None,
    status: str = UserStatus.ACTIVE,
) -> User:
    user = User.create(
        email=Email(value=email),
        username=Username(value=username) if username else None,
        password_hash=PasswordHash(value=PASSWORD_HASH),
        audit_info=AuditInfo(created_at=_now()),
        now=_now(),
    )
    if status == UserStatus.ACTIVE:
        user.activate(_now())
    elif status == UserStatus.SUSPENDED:
        user.activate(_now())
        user.disable(_now())
    elif status == UserStatus.LOCKED:
        user.activate(_now())
        user.lock(_now())
    elif status == UserStatus.TERMINATED:
        user.terminate(_now())
    repo.add(user)
    user.pull_events()
    return user


def _seed_role(repo: InMemoryRoleRepository, name: str = "registrar") -> Role:
    role = Role.create(name=name, description="Registrar role", now=_now())
    repo.add(role)
    role.pull_events()
    return role


def _seed_assignment(
    repo: InMemoryRoleAssignmentRepository,
    user_id: UserId,
    role_id: RoleId,
) -> RoleAssignment:
    assignment = RoleAssignment.create(
        user_id=user_id, role_id=role_id, now=_now()
    )
    repo.add(assignment)
    assignment.pull_events()
    return assignment


def _seed_session(
    repo: InMemorySessionRepository, user_id: UserId
) -> IdentitySession:
    session = IdentitySession.create(
        user_id=user_id,
        refresh_token_id=RefreshTokenId(str(uuid4())),
        refresh_token_hash=TOKEN_HASH,
        issued_at=_now(),
        expires_at=_now() + timedelta(days=7),
    )
    repo.add(session)
    session.pull_events()
    return session


def _dispatcher() -> DomainEventDispatcher:
    return DomainEventDispatcher()


# --- CreateUser ---


class TestCreateUserHandler:
    def test_creates_user_and_dispatches_event(self):
        repo = InMemoryUserRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateUserHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(
            CreateUserCommand(email="new@example.com", password_hash=PASSWORD_HASH)
        )

        assert result.is_success
        dto = result.unwrap()
        assert isinstance(dto, UserDTO)
        assert dto.email == "new@example.com"
        assert dto.status == UserStatus.PENDING
        assert dto.password_version == 1
        assert uow.committed
        assert len(publisher.published_events) == 1
        assert isinstance(publisher.published_events[0], UserCreated)
        assert publisher.published_events[0].email == "new@example.com"

    def test_creates_with_username_person_and_explicit_id(self):
        repo = InMemoryUserRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateUserHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(
            CreateUserCommand(
                email="full@example.com",
                username="cli.admin",
                person_id="person-1",
                password_hash=PASSWORD_HASH,
                user_id="user-explicit",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.username == "cli.admin"
        assert dto.person_id == "person-1"
        assert dto.id == "user-explicit"
        assert repo.exists_by_id(UserId("user-explicit"))

    def test_duplicate_email_rejected(self):
        repo = InMemoryUserRepository()
        _seed_user(repo, email="dup@example.com")
        handler = CreateUserHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(CreateUserCommand(email="dup@example.com"))

        assert result.is_failure
        assert result.error_or_none().code == "DUPLICATE_EMAIL"

    def test_duplicate_username_rejected(self):
        repo = InMemoryUserRepository()
        _seed_user(repo, email="one@example.com", username="taken")
        handler = CreateUserHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(
            CreateUserCommand(email="two@example.com", username="taken")
        )

        assert result.is_failure
        assert result.error_or_none().code == "DUPLICATE_USERNAME"

    def test_invalid_email_rejected(self):
        handler = CreateUserHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(CreateUserCommand(email="not-an-email"))

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_invalid_username_rejected(self):
        handler = CreateUserHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(CreateUserCommand(email="u@example.com", username="ab"))

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_invalid_password_hash_rejected(self):
        handler = CreateUserHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(
            CreateUserCommand(email="u@example.com", password_hash="plaintext")
        )

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_events_not_published_when_commit_fails(self):
        repo = InMemoryUserRepository()
        uow = FakeUnitOfWork()
        uow.fail_on_commit()
        publisher = FakeEventPublisher()
        handler = CreateUserHandler(repo, uow, publisher, _dispatcher())

        with pytest.raises(RuntimeError):
            handler.handle(CreateUserCommand(email="rollback@example.com"))

        assert publisher.published_events == []
        assert not uow.committed


# --- Activate / Deactivate / ChangePassword ---


class TestActivateUserHandler:
    def test_activates_user(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo, status=UserStatus.PENDING)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ActivateUserHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(ActivateUserCommand(user_id=str(user.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == UserStatus.ACTIVE
        assert uow.committed
        assert isinstance(publisher.published_events[0], UserActivated)

    def test_not_found(self):
        handler = ActivateUserHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(ActivateUserCommand(user_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_invalid_transition(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo, status=UserStatus.ACTIVE)
        handler = ActivateUserHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(ActivateUserCommand(user_id=str(user.id)))

        assert result.is_failure
        assert result.error_or_none().code == "BUSINESS_RULE"


class TestDeactivateUserHandler:
    def test_deactivates_user(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = DeactivateUserHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(
            DeactivateUserCommand(user_id=str(user.id), reason="compliance")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == UserStatus.SUSPENDED
        assert isinstance(publisher.published_events[0], UserDisabled)
        assert publisher.published_events[0].reason == "compliance"

    def test_not_found(self):
        handler = DeactivateUserHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(DeactivateUserCommand(user_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_invalid_transition(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo, status=UserStatus.PENDING)
        handler = DeactivateUserHandler(
            repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(DeactivateUserCommand(user_id=str(user.id)))

        assert result.is_failure
        assert result.error_or_none().code == "BUSINESS_RULE"


class TestChangePasswordHandler:
    def test_changes_password(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ChangePasswordHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(
            ChangePasswordCommand(
                user_id=str(user.id), new_password_hash=PASSWORD_HASH
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.password_version == 2
        assert uow.committed
        assert isinstance(publisher.published_events[0], PasswordChanged)

    def test_not_found(self):
        handler = ChangePasswordHandler(
            InMemoryUserRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(
            ChangePasswordCommand(user_id="missing", new_password_hash=PASSWORD_HASH)
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_invalid_hash_rejected(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo)
        handler = ChangePasswordHandler(
            repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(
            ChangePasswordCommand(user_id=str(user.id), new_password_hash="bad")
        )

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_terminated_user_rejected(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo, status=UserStatus.TERMINATED)
        handler = ChangePasswordHandler(
            repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(
            ChangePasswordCommand(user_id=str(user.id), new_password_hash=PASSWORD_HASH)
        )

        assert result.is_failure
        assert result.error_or_none().code == "BUSINESS_RULE"


# --- Create / Delete Role ---


class TestCreateRoleHandler:
    def test_creates_role(self):
        repo = InMemoryRoleRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateRoleHandler(repo, uow, publisher, _dispatcher())

        result = handler.handle(CreateRoleCommand(name="registrar"))

        assert result.is_success
        dto = result.unwrap()
        assert isinstance(dto, RoleDTO)
        assert dto.name == "registrar"
        assert dto.is_system is False
        assert uow.committed
        # Role.create records no creation event — nothing is published.
        assert publisher.published_events == []

    def test_duplicate_name_rejected(self):
        repo = InMemoryRoleRepository()
        _seed_role(repo, name="registrar")
        handler = CreateRoleHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(CreateRoleCommand(name="registrar"))

        assert result.is_failure
        assert result.error_or_none().code == "DUPLICATE_ROLE_NAME"

    def test_empty_name_rejected(self):
        handler = CreateRoleHandler(
            InMemoryRoleRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(CreateRoleCommand(name="   "))

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"

    def test_creates_system_role_with_explicit_id(self):
        repo = InMemoryRoleRepository()
        handler = CreateRoleHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(
            CreateRoleCommand(name="super_admin", is_system=True, role_id="role-sys")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == "role-sys"
        assert dto.is_system is True


class TestDeleteRoleHandler:
    def test_deletes_role(self):
        repo = InMemoryRoleRepository()
        role = _seed_role(repo)
        uow = FakeUnitOfWork()
        handler = DeleteRoleHandler(repo, uow, FakeEventPublisher(), _dispatcher())

        result = handler.handle(DeleteRoleCommand(role_id=str(role.id)))

        assert result.is_success
        assert uow.committed
        assert repo.exists_by_id(role.id) is False

    def test_not_found(self):
        handler = DeleteRoleHandler(
            InMemoryRoleRepository(), FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )

        result = handler.handle(DeleteRoleCommand(role_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_system_role_protected(self):
        repo = InMemoryRoleRepository()
        role = Role.create(name="system_admin", is_system=True, now=_now())
        repo.add(role)
        role.pull_events()
        handler = DeleteRoleHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())

        result = handler.handle(DeleteRoleCommand(role_id=str(role.id)))

        assert result.is_failure
        assert result.error_or_none().code == "INVARIANT_VIOLATION"
        assert repo.exists_by_id(role.id) is True


# --- Assign / Revoke Role ---


class TestAssignRoleHandler:
    def _handler(self, user_repo, role_repo, assignment_repo, uow=None, publisher=None):
        return AssignRoleHandler(
            user_repo,
            role_repo,
            assignment_repo,
            uow or FakeUnitOfWork(),
            publisher or FakeEventPublisher(),
            _dispatcher(),
        )

    def test_assigns_role(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        assignment_repo = InMemoryRoleAssignmentRepository()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = self._handler(user_repo, role_repo, assignment_repo, uow, publisher)

        result = handler.handle(
            AssignRoleCommand(user_id=str(user.id), role_id=str(role.id))
        )

        assert result.is_success
        dto = result.unwrap()
        assert isinstance(dto, RoleAssignmentDTO)
        assert dto.user_id == str(user.id)
        assert dto.role_id == str(role.id)
        assert dto.is_active is True
        assert uow.committed
        assert isinstance(publisher.published_events[0], RoleAssigned)

    def test_user_not_found(self):
        role_repo = InMemoryRoleRepository()
        role = _seed_role(role_repo)
        handler = self._handler(
            InMemoryUserRepository(), role_repo, InMemoryRoleAssignmentRepository()
        )

        result = handler.handle(
            AssignRoleCommand(user_id="missing", role_id=str(role.id))
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_role_not_found(self):
        user_repo = InMemoryUserRepository()
        user = _seed_user(user_repo)
        handler = self._handler(
            user_repo, InMemoryRoleRepository(), InMemoryRoleAssignmentRepository()
        )

        result = handler.handle(
            AssignRoleCommand(user_id=str(user.id), role_id="missing")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_duplicate_active_assignment_rejected(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        assignment_repo = InMemoryRoleAssignmentRepository()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo)
        _seed_assignment(assignment_repo, user.id, role.id)
        handler = self._handler(user_repo, role_repo, assignment_repo)

        result = handler.handle(
            AssignRoleCommand(user_id=str(user.id), role_id=str(role.id))
        )

        assert result.is_failure
        assert result.error_or_none().code == "DUPLICATE_ASSIGNMENT"

    def test_invalid_window_rejected(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo)
        handler = self._handler(
            user_repo, role_repo, InMemoryRoleAssignmentRepository()
        )

        result = handler.handle(
            AssignRoleCommand(
                user_id=str(user.id),
                role_id=str(role.id),
                valid_from=FIXED_NOW,
                valid_until=FIXED_NOW - timedelta(days=1),
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "INVARIANT_VIOLATION"

    def test_system_role_assignment_rejected(self):
        """System roles (super_admin) cannot be granted through the API
        (BR-ROLE-02, ID-008A F5)."""
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        user = _seed_user(user_repo)
        role = Role.create(name="super_admin", is_system=True, now=_now())
        role_repo.add(role)
        handler = self._handler(
            user_repo, role_repo, InMemoryRoleAssignmentRepository()
        )

        result = handler.handle(
            AssignRoleCommand(user_id=str(user.id), role_id=str(role.id))
        )

        assert result.is_failure
        assert result.error_or_none().code == "SYSTEM_ROLE_PROTECTED"


class TestRevokeRoleHandler:
    def test_revokes_assignment(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        assignment_repo = InMemoryRoleAssignmentRepository()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo)
        assignment = _seed_assignment(assignment_repo, user.id, role.id)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RevokeRoleHandler(assignment_repo, uow, publisher, _dispatcher())

        result = handler.handle(RevokeRoleCommand(assignment_id=str(assignment.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.is_active is False
        assert uow.committed
        assert isinstance(publisher.published_events[0], RoleRevoked)

    def test_not_found(self):
        handler = RevokeRoleHandler(
            InMemoryRoleAssignmentRepository(),
            FakeUnitOfWork(),
            FakeEventPublisher(),
            _dispatcher(),
        )

        result = handler.handle(RevokeRoleCommand(assignment_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_already_revoked_rejected(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        assignment_repo = InMemoryRoleAssignmentRepository()
        user = _seed_user(user_repo)
        role = _seed_role(role_repo)
        assignment = _seed_assignment(assignment_repo, user.id, role.id)
        handler = RevokeRoleHandler(
            assignment_repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )
        handler.handle(RevokeRoleCommand(assignment_id=str(assignment.id)))

        result = handler.handle(RevokeRoleCommand(assignment_id=str(assignment.id)))

        assert result.is_failure
        assert result.error_or_none().code == "BUSINESS_RULE"


# --- Create / Revoke / Expire Session ---


class TestCreateSessionHandler:
    def _handler(self, user_repo, session_repo, uow=None, publisher=None, policy=None):
        return CreateSessionHandler(
            user_repo,
            session_repo,
            uow or FakeUnitOfWork(),
            publisher or FakeEventPublisher(),
            _dispatcher(),
            lifetime_policy=policy,
        )

    def test_creates_session_with_policy_expiry(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        policy = SessionLifetimePolicy(session_ttl_days=7)
        handler = self._handler(user_repo, session_repo, uow, publisher, policy)

        result = handler.handle(
            CreateSessionCommand(
                user_id=str(user.id),
                refresh_token_id="rt-1",
                refresh_token_hash=TOKEN_HASH,
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert isinstance(dto, SessionDTO)
        assert dto.user_id == str(user.id)
        assert dto.expires_at - dto.issued_at == timedelta(days=7)
        assert dto.is_active is True
        assert uow.committed
        assert isinstance(publisher.published_events[0], SessionCreated)

    def test_explicit_expiry_respected(self):
        user_repo = InMemoryUserRepository()
        user = _seed_user(user_repo)
        handler = self._handler(user_repo, InMemorySessionRepository())

        result = handler.handle(
            CreateSessionCommand(
                user_id=str(user.id),
                refresh_token_id="rt-1",
                refresh_token_hash=TOKEN_HASH,
                issued_at=FIXED_NOW,
                expires_at=FIXED_NOW + timedelta(hours=1),
            )
        )

        assert result.is_success
        assert result.unwrap().expires_at == FIXED_NOW + timedelta(hours=1)

    def test_user_not_found(self):
        handler = self._handler(InMemoryUserRepository(), InMemorySessionRepository())

        result = handler.handle(
            CreateSessionCommand(
                user_id="missing",
                refresh_token_id="rt-1",
                refresh_token_hash=TOKEN_HASH,
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_invalid_window_rejected(self):
        user_repo = InMemoryUserRepository()
        user = _seed_user(user_repo)
        handler = self._handler(user_repo, InMemorySessionRepository())

        result = handler.handle(
            CreateSessionCommand(
                user_id=str(user.id),
                refresh_token_id="rt-1",
                refresh_token_hash=TOKEN_HASH,
                issued_at=FIXED_NOW + timedelta(days=1),
                expires_at=FIXED_NOW,
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "INVARIANT_VIOLATION"

    def test_empty_refresh_token_hash_rejected(self):
        user_repo = InMemoryUserRepository()
        user = _seed_user(user_repo)
        handler = self._handler(user_repo, InMemorySessionRepository())

        result = handler.handle(
            CreateSessionCommand(
                user_id=str(user.id),
                refresh_token_id="rt-1",
                refresh_token_hash="  ",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestRevokeSessionHandler:
    def test_revokes_session(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        session = _seed_session(session_repo, user.id)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RevokeSessionHandler(session_repo, uow, publisher, _dispatcher())

        result = handler.handle(RevokeSessionCommand(session_id=str(session.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.is_active is False
        assert uow.committed
        assert isinstance(publisher.published_events[0], SessionRevoked)

    def test_not_found(self):
        handler = RevokeSessionHandler(
            InMemorySessionRepository(),
            FakeUnitOfWork(),
            FakeEventPublisher(),
            _dispatcher(),
        )

        result = handler.handle(RevokeSessionCommand(session_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_already_revoked_rejected(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        session = _seed_session(session_repo, user.id)
        handler = RevokeSessionHandler(
            session_repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )
        handler.handle(RevokeSessionCommand(session_id=str(session.id)))

        result = handler.handle(RevokeSessionCommand(session_id=str(session.id)))

        assert result.is_failure
        assert result.error_or_none().code == "BUSINESS_RULE"


class TestExpireSessionHandler:
    def test_expires_session(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        session = _seed_session(session_repo, user.id)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ExpireSessionHandler(session_repo, uow, publisher, _dispatcher())

        result = handler.handle(ExpireSessionCommand(session_id=str(session.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.is_active is False
        assert uow.committed
        assert isinstance(publisher.published_events[0], SessionExpired)

    def test_not_found(self):
        handler = ExpireSessionHandler(
            InMemorySessionRepository(),
            FakeUnitOfWork(),
            FakeEventPublisher(),
            _dispatcher(),
        )

        result = handler.handle(ExpireSessionCommand(session_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


# --- Query handlers ---


class TestGetUserHandler:
    def test_returns_user(self):
        repo = InMemoryUserRepository()
        user = _seed_user(repo)
        handler = GetUserHandler(repo)

        result = handler.handle(GetUserQuery(user_id=str(user.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == str(user.id)
        assert dto.email == "user@example.com"

    def test_not_found(self):
        handler = GetUserHandler(InMemoryUserRepository())

        result = handler.handle(GetUserQuery(user_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetUserByEmailHandler:
    def test_returns_user(self):
        repo = InMemoryUserRepository()
        _seed_user(repo, email="by-email@example.com")
        handler = GetUserByEmailHandler(repo)

        result = handler.handle(
            GetUserByEmailQuery(email="by-email@example.com")
        )

        assert result.is_success
        assert result.unwrap().email == "by-email@example.com"

    def test_not_found(self):
        handler = GetUserByEmailHandler(InMemoryUserRepository())

        result = handler.handle(GetUserByEmailQuery(email="ghost@example.com"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_invalid_email_rejected(self):
        handler = GetUserByEmailHandler(InMemoryUserRepository())

        result = handler.handle(GetUserByEmailQuery(email="nope"))

        assert result.is_failure
        assert result.error_or_none().code == "VALIDATION"


class TestGetRoleHandler:
    def test_returns_role(self):
        repo = InMemoryRoleRepository()
        role = _seed_role(repo, name="cashier")
        handler = GetRoleHandler(repo)

        result = handler.handle(GetRoleQuery(role_id=str(role.id)))

        assert result.is_success
        dto = result.unwrap()
        assert dto.name == "cashier"

    def test_not_found(self):
        handler = GetRoleHandler(InMemoryRoleRepository())

        result = handler.handle(GetRoleQuery(role_id="missing"))

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestListRolesHandler:
    def test_lists_roles(self):
        repo = InMemoryRoleRepository()
        _seed_role(repo, name="registrar")
        _seed_role(repo, name="cashier")
        handler = ListRolesHandler(repo)

        result = handler.handle(ListRolesQuery())

        assert result.is_success
        roles = result.unwrap()
        assert {role.name for role in roles} == {"registrar", "cashier"}

    def test_lists_empty(self):
        handler = ListRolesHandler(InMemoryRoleRepository())

        result = handler.handle(ListRolesQuery())

        assert result.is_success
        assert result.unwrap() == []


class TestListUserRolesHandler:
    def test_lists_all_user_assignments(self):
        user_repo = InMemoryUserRepository()
        role_repo = InMemoryRoleRepository()
        assignment_repo = InMemoryRoleAssignmentRepository()
        user = _seed_user(user_repo)
        role_a = _seed_role(role_repo, name="registrar")
        role_b = _seed_role(role_repo, name="cashier")
        _seed_assignment(assignment_repo, user.id, role_a.id)
        active = _seed_assignment(assignment_repo, user.id, role_b.id)
        active.revoke(FIXED_NOW + timedelta(hours=1))
        assignment_repo.update(active)
        handler = ListUserRolesHandler(assignment_repo)

        result = handler.handle(ListUserRolesQuery(user_id=str(user.id)))

        assert result.is_success
        assignments = result.unwrap()
        assert len(assignments) == 2
        assert all(a.user_id == str(user.id) for a in assignments)


class TestListUserSessionsHandler:
    def test_lists_all_user_sessions(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        _seed_session(session_repo, user.id)
        session = _seed_session(session_repo, user.id)
        session.revoke(FIXED_NOW + timedelta(hours=1))
        session_repo.update(session)
        handler = ListUserSessionsHandler(session_repo)

        result = handler.handle(ListUserSessionsQuery(user_id=str(user.id)))

        assert result.is_success
        sessions = result.unwrap()
        assert len(sessions) == 2
        assert all(s.user_id == str(user.id) for s in sessions)


# --- DTO primitives-only contract ---


class TestDTOContract:
    def test_user_dto_exposes_only_primitives(self):
        repo = InMemoryUserRepository()
        handler = CreateUserHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())
        dto = handler.handle(
            CreateUserCommand(
                email="dto@example.com",
                username="dto.user",
                person_id="person-1",
                password_hash=PASSWORD_HASH,
            )
        ).unwrap()

        assert isinstance(dto.id, str)
        assert isinstance(dto.email, str)
        assert isinstance(dto.username, str)
        assert isinstance(dto.person_id, str)
        assert isinstance(dto.status, str)
        assert isinstance(dto.password_version, int)
        assert isinstance(dto.created_at, datetime)

    def test_role_dto_exposes_only_primitives(self):
        repo = InMemoryRoleRepository()
        handler = CreateRoleHandler(repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher())
        dto = handler.handle(CreateRoleCommand(name="registrar")).unwrap()

        assert isinstance(dto.id, str)
        assert isinstance(dto.name, str)
        assert isinstance(dto.is_system, bool)
        assert isinstance(dto.permissions, list)
        assert all(isinstance(code, str) for code in dto.permissions)

    def test_session_dto_never_exposes_refresh_token_hash(self):
        user_repo = InMemoryUserRepository()
        session_repo = InMemorySessionRepository()
        user = _seed_user(user_repo)
        handler = CreateSessionHandler(
            user_repo, session_repo, FakeUnitOfWork(), FakeEventPublisher(), _dispatcher()
        )
        dto = handler.handle(
            CreateSessionCommand(
                user_id=str(user.id),
                refresh_token_id="rt-1",
                refresh_token_hash=TOKEN_HASH,
                issued_at=FIXED_NOW,
            )
        ).unwrap()

        assert isinstance(dto.id, str)
        assert isinstance(dto.user_id, str)
        assert isinstance(dto.auth_method, str)
        assert not hasattr(dto, "refresh_token_hash")
