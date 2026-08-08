from __future__ import annotations

from datetime import datetime, timezone

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.identity.policies import SessionLifetimePolicy
from app.application.identity.services import JwtConfig
from app.application.unit_of_work import UnitOfWork
from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User
from app.domains.identity.entities.role import Role
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
    ISessionRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.username import Username
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.current_user import AnonymousIdentity
from app.domains.shared.identifier import UserId
from app.infrastructure.identity import (
    Argon2Hasher,
    AuthenticationService,
    PyJwtTokenIssuer,
    PyJwtTokenValidator,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher


class InMemoryUserRepository(IUserRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, User] = {}
        self._by_email: dict[str, User] = {}
        self._by_username: dict[str, User] = {}

    def next_id(self):
        import uuid
        return UserId(str(uuid.uuid4()))

    def add(self, user: User) -> None:
        self._by_id[str(user.id)] = user
        self._by_email[str(user.email)] = user
        if user.username:
            self._by_username[str(user.username)] = user

    def update(self, user: User) -> None:
        self._by_id[str(user.id)] = user
        self._by_email[str(user.email)] = user
        if user.username:
            self._by_username[str(user.username)] = user

    def remove(self, user: User) -> None:
        self._by_id.pop(str(user.id), None)
        self._by_email.pop(str(user.email), None)
        if user.username:
            self._by_username.pop(str(user.username), None)

    def get(self, user_id: str) -> User | None:
        return self._by_id.get(user_id)

    def get_by_id(self, user_id) -> User | None:
        return self._by_id.get(str(user_id))

    def exists_by_id(self, id) -> bool:
        return str(id) in self._by_id

    def get_by_email(self, email: Email) -> User | None:
        return self._by_email.get(str(email))

    def get_by_username(self, username: Username) -> User | None:
        return self._by_username.get(str(username))

    def exists_by_email(self, email: Email) -> bool:
        return str(email) in self._by_email

    def exists_by_username(self, username: Username) -> bool:
        return str(username) in self._by_username

    def exists(self, **filters: object) -> bool:
        if "email" in filters:
            return str(filters["email"]) in self._by_email
        if "username" in filters:
            return str(filters["username"]) in self._by_username
        return False


class InMemorySessionRepository(ISessionRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, IdentitySession] = {}
        self._by_hash: dict[str, IdentitySession] = {}

    def next_id(self):
        import uuid

        from app.domains.identity.identifiers import SessionId
        return SessionId(str(uuid.uuid4()))

    def add(self, session: IdentitySession) -> None:
        self._by_id[str(session.id)] = session
        self._by_hash[session.refresh_token_hash] = session

    def update(self, session: IdentitySession) -> None:
        self._by_id[str(session.id)] = session
        self._by_hash[session.refresh_token_hash] = session

    def remove(self, session: IdentitySession) -> None:
        self._by_id.pop(str(session.id), None)
        self._by_hash.pop(session.refresh_token_hash, None)

    def get(self, session_id: str) -> IdentitySession | None:
        return self._by_id.get(session_id)

    def get_by_id(self, session_id) -> IdentitySession | None:
        return self._by_id.get(str(session_id))

    def exists_by_id(self, id) -> bool:
        return str(id) in self._by_id

    def get_by_refresh_token_hash(self, refresh_token_hash: str) -> IdentitySession | None:
        return self._by_hash.get(refresh_token_hash)

    def list_by_user(self, user_id) -> list[IdentitySession]:
        return [s for s in self._by_id.values() if str(s.user_id) == str(user_id)]

    def list_active_by_user(self, user_id) -> list[IdentitySession]:
        now = datetime.now(timezone.utc)
        return [
            s
            for s in self._by_id.values()
            if str(s.user_id) == str(user_id) and s.is_active_at(now)
        ]

    def exists(self, **filters: object) -> bool:
        if "refresh_token_hash" in filters:
            return str(filters["refresh_token_hash"]) in self._by_hash
        return False


class InMemoryUnitOfWork(UnitOfWork):
    def __init__(self) -> None:
        self._committed = False

    def commit(self) -> None:
        self._committed = True

    def rollback(self) -> None:
        self._committed = False

    def flush(self) -> None:
        pass

    def was_committed(self) -> bool:
        return self._committed


class InMemoryRoleRepository(IRoleRepository):
    def __init__(self) -> None:
        self._by_id: dict[str, Role] = {}
        self._by_name: dict[str, Role] = {}

    def next_id(self):
        import uuid

        from app.domains.shared.identifier import RoleId
        return RoleId(str(uuid.uuid4()))

    def add(self, role) -> None:
        self._by_id[str(role.id)] = role
        self._by_name[role.name] = role

    def update(self, role) -> None:
        self.add(role)

    def remove(self, role) -> None:
        self._by_id.pop(str(role.id), None)
        self._by_name.pop(role.name, None)

    def get(self, role_id: str):
        return self._by_id.get(role_id)

    def get_by_id(self, role_id):
        return self._by_id.get(str(role_id))

    def exists_by_id(self, id) -> bool:
        return str(id) in self._by_id

    def get_by_name(self, name: str):
        return self._by_name.get(name)

    def exists_by_name(self, name: str) -> bool:
        return name in self._by_name

    def list_all(self) -> list[Role]:
        return list(self._by_id.values())

    def list_by_permission(self, code) -> list[Role]:
        return [r for r in self._by_id.values() if any(p == code for p in r.permissions)]

    def list_by_ids(self, role_ids) -> list[Role]:
        return [r for rid in role_ids if (r := self._by_id.get(str(rid))) is not None]

    def exists(self, **filters: object) -> bool:
        if "name" in filters:
            return str(filters["name"]) in self._by_name
        return False


class InMemoryRoleAssignmentRepository(IRoleAssignmentRepository):
    def __init__(self) -> None:
        self._data: dict[str, list] = {}

    def next_id(self):
        import uuid

        from app.domains.identity.identifiers import RoleAssignmentId
        return RoleAssignmentId(str(uuid.uuid4()))

    def add(self, assignment) -> None:
        key = str(assignment.user_id)
        self._data.setdefault(key, []).append(assignment)

    def update(self, assignment) -> None:
        self.add(assignment)

    def remove(self, assignment) -> None:
        key = str(assignment.user_id)
        if key in self._data:
            self._data[key] = [a for a in self._data[key] if a.id != assignment.id]

    def get(self, assignment_id: str):
        return None

    def get_by_id(self, assignment_id):
        return None

    def exists_by_id(self, id) -> bool:
        return False

    def list_by_user(self, user_id):
        return self._data.get(str(user_id), [])

    def list_active_by_user(self, user_id):
        now = datetime.now(timezone.utc)
        return [a for a in self._data.get(str(user_id), []) if a.is_active_at(now)]

    def list_active_by_user_and_tenant(self, user_id, tenant_id):
        return [
            a
            for a in self.list_active_by_user(user_id)
            if a.tenant_id is None or a.tenant_id == tenant_id
        ]

    def exists_active_by_user_and_role(self, user_id, role_id) -> bool:
        return False

    def exists(self, **filters: object) -> bool:
        return False


def make_user_repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()


def make_session_repo() -> InMemorySessionRepository:
    return InMemorySessionRepository()


def make_role_repo() -> InMemoryRoleRepository:
    return InMemoryRoleRepository()


def make_role_assignment_repo() -> InMemoryRoleAssignmentRepository:
    return InMemoryRoleAssignmentRepository()


def make_uow() -> InMemoryUnitOfWork:
    return InMemoryUnitOfWork()


def make_publisher() -> InMemoryEventPublisher:
    return InMemoryEventPublisher()


def make_dispatcher() -> DomainEventDispatcher:
    return DomainEventDispatcher()


def make_config() -> JwtConfig:
    return JwtConfig(
        secret_key="test-secret",
        algorithm="HS256",
        issuer="edunova-iam",
        audience="edunova-app",
        access_token_ttl_minutes=30,
        refresh_token_ttl_days=7,
    )


def make_hasher() -> Argon2Hasher:
    return Argon2Hasher()


def make_token_issuer(config: JwtConfig) -> PyJwtTokenIssuer:
    return PyJwtTokenIssuer(config)


def make_token_validator(config: JwtConfig) -> PyJwtTokenValidator:
    return PyJwtTokenValidator(config)


def make_service(
    user_repo: IUserRepository,
    session_repo: ISessionRepository,
    role_assignment_repo: IRoleAssignmentRepository | None = None,
    role_repo: InMemoryRoleRepository | None = None,
) -> AuthenticationService:
    """Build the service; when role repos are supplied the snapshot stack is
    wired (login/refresh issue permission/tenant snapshots)."""
    provider = resolver = None
    if role_assignment_repo is not None and role_repo is not None:
        from app.infrastructure.identity.permission_provider import (
            RepositoryEffectivePermissionProvider,
        )
        from app.infrastructure.identity.role_resolver import (
            RepositoryRoleResolver,
        )

        provider = RepositoryEffectivePermissionProvider(
            role_assignment_repo, role_repo
        )
        resolver = RepositoryRoleResolver(role_assignment_repo, role_repo)
    return AuthenticationService(
        user_repository=user_repo,
        session_repository=session_repo,
        password_hasher=make_hasher(),
        password_verifier=make_hasher(),
        token_issuer=make_token_issuer(make_config()),
        token_validator=make_token_validator(make_config()),
        config=make_config(),
        uow=make_uow(),
        publisher=make_publisher(),
        dispatcher=make_dispatcher(),
        session_lifetime=SessionLifetimePolicy(),
        current_user=AnonymousIdentity(),
        role_assignment_repository=role_assignment_repo,
        permission_provider=provider,
        role_resolver=resolver,
    )


def seed_user_with_password(
    user_repo: InMemoryUserRepository,
    email: str = "test@example.com",
    password: str = "correct horse battery staple",
) -> User:
    """Create a User aggregate with a credential for the given password."""
    now = datetime.now(timezone.utc)
    user = User.create(
        email=Email(value=email),
        password_hash=make_hasher().hash(password),
        audit_info=AuditInfo(created_at=now),
    )
    user.activate(now)  # must be ACTIVE to login
    user_repo.add(user)
    return user