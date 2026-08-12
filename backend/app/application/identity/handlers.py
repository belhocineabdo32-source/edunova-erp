from __future__ import annotations

from datetime import datetime, timezone

from app.application.command import CommandHandler
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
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
    ReactivateUserCommand,
    RevokeRoleCommand,
    RevokeSessionCommand,
)
from app.application.identity.dtos import (
    RoleAssignmentDTO,
    RoleDTO,
    SessionDTO,
    UserDTO,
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
from app.application.query import QueryHandler
from app.application.unit_of_work import UnitOfWork
from app.domains.identity.entities.role import Role
from app.domains.identity.entities.role_assignment import RoleAssignment
from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User
from app.domains.identity.exceptions.identity_exceptions import (
    CredentialInactiveError,
    CredentialNotFoundError,
    InvalidRoleAssignmentWindowError,
    InvalidSessionWindowError,
    InvalidUserStateError,
    RoleAssignmentAlreadyRevokedError,
    SessionAlreadyRevokedError,
    SystemRoleProtectedError,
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
from app.domains.shared.current_user import AnonymousIdentity, ICurrentUser
from app.domains.shared.exceptions import (
    BusinessRuleViolation,
    ConflictError,
    InvariantViolation,
    NotFoundError,
    UnauthorizedOperation,
    ValidationError,
)
from app.domains.shared.identifier import PersonId, RoleId, UserId
from app.domains.shared.result import Failure, Result

_ANONYMOUS_USER = AnonymousIdentity()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _actor_id(command_value: str, current_user: ICurrentUser) -> UserId | None:
    """Resolve the creating actor for an AuditInfo field.

    The command value wins when explicitly provided; otherwise the actor is
    derived from the injected ICurrentUser. Falls back to ``None`` for
    anonymous access.
    """
    if command_value:
        return UserId(command_value)
    return current_user.user_id


def _handle_domain_error(e: Exception) -> Failure:
    if isinstance(e, UnauthorizedOperation):
        return Failure(code="UNAUTHORIZED", message=str(e))
    if isinstance(e, ConflictError):
        return Failure(code="CONFLICT", message=str(e))
    if isinstance(e, NotFoundError):
        return Failure(code="NOT_FOUND", message=str(e))
    if isinstance(e, ValidationError):
        return Failure(code="VALIDATION", message=str(e))
    if isinstance(e, BusinessRuleViolation):
        return Failure(code="BUSINESS_RULE", message=str(e))
    if isinstance(e, InvariantViolation):
        return Failure(code="INVARIANT_VIOLATION", message=str(e))
    if isinstance(e, ValueError):
        return Failure(code="VALIDATION", message=str(e))
    return Failure(code="UNKNOWN", message=str(e))


def _user_to_dto(user: User) -> UserDTO:
    password_version = 0
    for credential in user.credentials:
        if credential.credential_type == "password":
            password_version = credential.password_version
            break
    return UserDTO(
        id=str(user.id),
        email=str(user.email),
        status=user.status,
        username=str(user.username) if user.username else None,
        person_id=str(user.person_id) if user.person_id else None,
        password_version=password_version,
        created_at=user.audit_info.created_at,
        updated_at=user.audit_info.updated_at,
    )


def _role_to_dto(role: Role) -> RoleDTO:
    return RoleDTO(
        id=str(role.id),
        name=role.name,
        is_system=role.is_system,
        tenant_id=role.tenant_id,
        description=role.description,
        permissions=[str(code) for code in role.permissions],
        created_at=role.audit_info.created_at,
    )


def _assignment_to_dto(
    assignment: RoleAssignment, now: datetime | None = None
) -> RoleAssignmentDTO:
    now = now or _now()
    return RoleAssignmentDTO(
        id=str(assignment.id),
        user_id=str(assignment.user_id),
        role_id=str(assignment.role_id),
        is_active=assignment.is_active_at(now),
        tenant_id=assignment.tenant_id,
        valid_from=assignment.valid_from,
        valid_until=assignment.valid_until,
        revoked_at=assignment.revoked_at,
        created_at=assignment.audit_info.created_at,
    )


def _session_to_dto(
    session: IdentitySession, now: datetime | None = None
) -> SessionDTO:
    now = now or _now()
    return SessionDTO(
        id=str(session.id),
        user_id=str(session.user_id),
        issued_at=session.issued_at,
        expires_at=session.expires_at,
        is_active=session.is_active_at(now),
        last_seen_at=session.last_seen_at,
        revoked_at=session.revoked_at,
        ip_address=session.ip_address,
        user_agent=session.user_agent,
        auth_method=session.auth_method,
    )


def _load_user(
    repository: IUserRepository, user_id_value: str
) -> tuple[User | None, Failure | None]:
    try:
        user_id = UserId(user_id_value)
    except ValidationError as e:
        return None, _handle_domain_error(e)
    user = repository.get_by_id(user_id)
    if user is None:
        return None, Failure(
            code="NOT_FOUND", message=f"User {user_id_value} not found"
        )
    return user, None


# --- User Command Handlers ---


class CreateUserHandler(
    CommandHandler[CreateUserCommand, Result[UserDTO, Failure]]
):
    def __init__(
        self,
        repository: IUserRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._current_user = current_user

    def handle(self, command: CreateUserCommand) -> Result[UserDTO, Failure]:
        try:
            email = Email(value=command.email)
        except (ValueError, ValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        username: Username | None = None
        if command.username is not None:
            try:
                username = Username(value=command.username)
            except (ValueError, ValidationError) as e:
                return Result.failure(_handle_domain_error(e))
        password_hash: PasswordHash | None = None
        if command.password_hash is not None:
            try:
                password_hash = PasswordHash(value=command.password_hash)
            except (ValueError, ValidationError) as e:
                return Result.failure(_handle_domain_error(e))
        if self._repository.exists_by_email(email):
            return Result.failure(
                Failure(
                    code="DUPLICATE_EMAIL",
                    message=f"Email {email} is already registered",
                )
            )
        if username is not None and self._repository.exists_by_username(username):
            return Result.failure(
                Failure(
                    code="DUPLICATE_USERNAME",
                    message=f"Username {username} is already taken",
                )
            )
        try:
            user_id = (
                UserId(command.user_id)
                if command.user_id
                else self._repository.next_id()
            )
            person_id = PersonId(command.person_id) if command.person_id else None
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        now = _now()
        user = User.create(
            email=email,
            username=username,
            person_id=person_id,
            password_hash=password_hash,
            audit_info=AuditInfo(
                created_at=now, created_by=_actor_id("", self._current_user)
            ),
            user_id=user_id,
            now=now,
        )
        self._repository.add(user)
        self._dispatcher.dispatch(self._uow, self._event_publisher, user)
        return Result.success(_user_to_dto(user))


class ActivateUserHandler(
    CommandHandler[ActivateUserCommand, Result[UserDTO, Failure]]
):
    def __init__(
        self,
        repository: IUserRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: ActivateUserCommand) -> Result[UserDTO, Failure]:
        user, failure = _load_user(self._repository, command.user_id)
        if failure:
            return Result.failure(failure)
        assert user is not None
        try:
            user.activate(_now())
        except InvalidUserStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(user)
        self._dispatcher.dispatch(self._uow, self._event_publisher, user)
        return Result.success(_user_to_dto(user))


class DeactivateUserHandler(
    CommandHandler[DeactivateUserCommand, Result[UserDTO, Failure]]
):
    def __init__(
        self,
        repository: IUserRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: DeactivateUserCommand) -> Result[UserDTO, Failure]:
        user, failure = _load_user(self._repository, command.user_id)
        if failure:
            return Result.failure(failure)
        assert user is not None
        try:
            user.disable(_now(), command.reason)
        except InvalidUserStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(user)
        self._dispatcher.dispatch(self._uow, self._event_publisher, user)
        return Result.success(_user_to_dto(user))


class ReactivateUserHandler(
    CommandHandler[ReactivateUserCommand, Result[UserDTO, Failure]]
):
    """BCMP-015 (ADR-041 RT-5) — same-record reactivation.

    Invokes the existing domain ``User.reactivate()``: SUSPENDED ->
    ACTIVE + all credentials re-activated + UserReactivated event. This
    is the symmetric counterpart of DeactivateUserHandler (the domain
    method already existed; only the application wiring is added).
    Idempotency is the caller's contract: the Teacher lifecycle skips
    this command when the principal is already ACTIVE.
    """

    def __init__(
        self,
        repository: IUserRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: ReactivateUserCommand) -> Result[UserDTO, Failure]:
        user, failure = _load_user(self._repository, command.user_id)
        if failure:
            return Result.failure(failure)
        assert user is not None
        try:
            user.reactivate(_now())
        except InvalidUserStateError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(user)
        self._dispatcher.dispatch(self._uow, self._event_publisher, user)
        return Result.success(_user_to_dto(user))


class ChangePasswordHandler(
    CommandHandler[ChangePasswordCommand, Result[UserDTO, Failure]]
):
    def __init__(
        self,
        repository: IUserRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: ChangePasswordCommand) -> Result[UserDTO, Failure]:
        user, failure = _load_user(self._repository, command.user_id)
        if failure:
            return Result.failure(failure)
        assert user is not None
        try:
            new_hash = PasswordHash(value=command.new_password_hash)
        except (ValueError, ValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        try:
            user.change_password(new_hash, _now())
        except (
            InvalidUserStateError,
            CredentialNotFoundError,
            CredentialInactiveError,
        ) as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(user)
        self._dispatcher.dispatch(self._uow, self._event_publisher, user)
        return Result.success(_user_to_dto(user))


# --- Role Command Handlers ---


class CreateRoleHandler(
    CommandHandler[CreateRoleCommand, Result[RoleDTO, Failure]]
):
    def __init__(
        self,
        repository: IRoleRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._current_user = current_user

    def handle(self, command: CreateRoleCommand) -> Result[RoleDTO, Failure]:
        if self._repository.exists_by_name(command.name):
            return Result.failure(
                Failure(
                    code="DUPLICATE_ROLE_NAME",
                    message=f"Role name '{command.name}' already exists",
                )
            )
        try:
            role_id = (
                RoleId(command.role_id)
                if command.role_id
                else self._repository.next_id()
            )
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        now = _now()
        try:
            role = Role.create(
                name=command.name,
                tenant_id=command.tenant_id,
                description=command.description,
                is_system=command.is_system,
                audit_info=AuditInfo(
                    created_at=now, created_by=_actor_id("", self._current_user)
                ),
                role_id=role_id,
                now=now,
            )
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.add(role)
        self._dispatcher.dispatch(self._uow, self._event_publisher, role)
        return Result.success(_role_to_dto(role))


class DeleteRoleHandler(
    CommandHandler[DeleteRoleCommand, Result[None, Failure]]
):
    def __init__(
        self,
        repository: IRoleRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: DeleteRoleCommand) -> Result[None, Failure]:
        try:
            role_id = RoleId(command.role_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        role = self._repository.get_by_id(role_id)
        if role is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Role {command.role_id} not found")
            )
        try:
            role.delete()
        except SystemRoleProtectedError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.remove(role)
        self._dispatcher.dispatch(self._uow, self._event_publisher, role)
        return Result.success(None)


# --- RoleAssignment Command Handlers ---


class AssignRoleHandler(
    CommandHandler[AssignRoleCommand, Result[RoleAssignmentDTO, Failure]]
):
    def __init__(
        self,
        user_repository: IUserRepository,
        role_repository: IRoleRepository,
        assignment_repository: IRoleAssignmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._user_repository = user_repository
        self._role_repository = role_repository
        self._assignment_repository = assignment_repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._current_user = current_user

    def handle(self, command: AssignRoleCommand) -> Result[RoleAssignmentDTO, Failure]:
        try:
            user_id = UserId(command.user_id)
            role_id = RoleId(command.role_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        if not self._user_repository.exists_by_id(user_id):
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"User {command.user_id} not found")
            )
        if not self._role_repository.exists_by_id(role_id):
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Role {command.role_id} not found")
            )
        # BR-ROLE-02 / ID-008A F5: system roles (super_admin, sys_admin) are
        # protected — they cannot be granted through the assignment API. Grant
        # flows for system roles use the bootstrap scripts (repo-level).
        role = self._role_repository.get_by_id(role_id)
        if role is not None and role.is_system:
            return Result.failure(
                Failure(
                    code="SYSTEM_ROLE_PROTECTED",
                    message=f"System role '{role.name}' cannot be assigned",
                )
            )
        if self._assignment_repository.exists_active_by_user_and_role(
            user_id, role_id
        ):
            return Result.failure(
                Failure(
                    code="DUPLICATE_ASSIGNMENT",
                    message=(
                        f"User {command.user_id} already has an active assignment "
                        f"for role {command.role_id}"
                    ),
                )
            )
        try:
            assignment_id = (
                RoleAssignmentId(command.assignment_id)
                if command.assignment_id
                else self._assignment_repository.next_id()
            )
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        now = _now()
        try:
            assignment = RoleAssignment.create(
                user_id=user_id,
                role_id=role_id,
                tenant_id=command.tenant_id,
                valid_from=command.valid_from,
                valid_until=command.valid_until,
                audit_info=AuditInfo(
                    created_at=now, created_by=_actor_id("", self._current_user)
                ),
                assignment_id=assignment_id,
                now=now,
            )
        except (InvalidRoleAssignmentWindowError, ValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        self._assignment_repository.add(assignment)
        self._dispatcher.dispatch(self._uow, self._event_publisher, assignment)
        return Result.success(_assignment_to_dto(assignment, now))


class RevokeRoleHandler(
    CommandHandler[RevokeRoleCommand, Result[RoleAssignmentDTO, Failure]]
):
    def __init__(
        self,
        repository: IRoleAssignmentRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: RevokeRoleCommand) -> Result[RoleAssignmentDTO, Failure]:
        try:
            assignment_id = RoleAssignmentId(command.assignment_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        assignment = self._repository.get_by_id(assignment_id)
        if assignment is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"RoleAssignment {command.assignment_id} not found",
                )
            )
        try:
            assignment.revoke(_now())
        except RoleAssignmentAlreadyRevokedError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(assignment)
        self._dispatcher.dispatch(self._uow, self._event_publisher, assignment)
        return Result.success(_assignment_to_dto(assignment))


# --- Session Command Handlers ---


class CreateSessionHandler(
    CommandHandler[CreateSessionCommand, Result[SessionDTO, Failure]]
):
    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        lifetime_policy: SessionLifetimePolicy | None = None,
        current_user: ICurrentUser = _ANONYMOUS_USER,
    ) -> None:
        self._user_repository = user_repository
        self._session_repository = session_repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher
        self._lifetime_policy = lifetime_policy or SessionLifetimePolicy()
        self._current_user = current_user

    def handle(
        self, command: CreateSessionCommand
    ) -> Result[SessionDTO, Failure]:
        try:
            user_id = UserId(command.user_id)
            refresh_token_id = RefreshTokenId(command.refresh_token_id)
            session_id = (
                SessionId(command.session_id) if command.session_id else None
            )
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        if not self._user_repository.exists_by_id(user_id):
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"User {command.user_id} not found")
            )
        now = _now()
        issued_at = command.issued_at or now
        expires_at = command.expires_at or self._lifetime_policy.expiry_for(issued_at)
        try:
            session = IdentitySession.create(
                user_id=user_id,
                refresh_token_id=refresh_token_id,
                refresh_token_hash=command.refresh_token_hash,
                issued_at=issued_at,
                expires_at=expires_at,
                ip_address=command.ip_address,
                user_agent=command.user_agent,
                auth_method=command.auth_method,
                audit_info=AuditInfo(
                    created_at=now, created_by=_actor_id("", self._current_user)
                ),
                session_id=session_id,
            )
        except (InvalidSessionWindowError, ValidationError, ValueError) as e:
            return Result.failure(_handle_domain_error(e))
        self._session_repository.add(session)
        self._dispatcher.dispatch(self._uow, self._event_publisher, session)
        return Result.success(_session_to_dto(session, now))


class RevokeSessionHandler(
    CommandHandler[RevokeSessionCommand, Result[SessionDTO, Failure]]
):
    def __init__(
        self,
        repository: ISessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: RevokeSessionCommand) -> Result[SessionDTO, Failure]:
        try:
            session_id = SessionId(command.session_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        session = self._repository.get_by_id(session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Session {command.session_id} not found",
                )
            )
        try:
            session.revoke(_now())
        except SessionAlreadyRevokedError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._dispatcher.dispatch(self._uow, self._event_publisher, session)
        return Result.success(_session_to_dto(session))


class ExpireSessionHandler(
    CommandHandler[ExpireSessionCommand, Result[SessionDTO, Failure]]
):
    def __init__(
        self,
        repository: ISessionRepository,
        uow: UnitOfWork,
        event_publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
    ) -> None:
        self._repository = repository
        self._uow = uow
        self._event_publisher = event_publisher
        self._dispatcher = dispatcher

    def handle(self, command: ExpireSessionCommand) -> Result[SessionDTO, Failure]:
        try:
            session_id = SessionId(command.session_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        session = self._repository.get_by_id(session_id)
        if session is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"Session {command.session_id} not found",
                )
            )
        try:
            session.expire(_now())
        except SessionAlreadyRevokedError as e:
            return Result.failure(_handle_domain_error(e))
        self._repository.update(session)
        self._dispatcher.dispatch(self._uow, self._event_publisher, session)
        return Result.success(_session_to_dto(session))


# --- Query Handlers ---


class GetUserHandler(QueryHandler[GetUserQuery, Result[UserDTO, Failure]]):
    def __init__(self, repository: IUserRepository) -> None:
        self._repository = repository

    def handle(self, query: GetUserQuery) -> Result[UserDTO, Failure]:
        user, failure = _load_user(self._repository, query.user_id)
        if failure:
            return Result.failure(failure)
        assert user is not None
        return Result.success(_user_to_dto(user))


class GetUserByEmailHandler(
    QueryHandler[GetUserByEmailQuery, Result[UserDTO, Failure]]
):
    def __init__(self, repository: IUserRepository) -> None:
        self._repository = repository

    def handle(self, query: GetUserByEmailQuery) -> Result[UserDTO, Failure]:
        try:
            email = Email(value=query.email)
        except (ValueError, ValidationError) as e:
            return Result.failure(_handle_domain_error(e))
        user = self._repository.get_by_email(email)
        if user is None:
            return Result.failure(
                Failure(
                    code="NOT_FOUND",
                    message=f"User with email {query.email} not found",
                )
            )
        return Result.success(_user_to_dto(user))


class GetRoleHandler(QueryHandler[GetRoleQuery, Result[RoleDTO, Failure]]):
    def __init__(self, repository: IRoleRepository) -> None:
        self._repository = repository

    def handle(self, query: GetRoleQuery) -> Result[RoleDTO, Failure]:
        try:
            role_id = RoleId(query.role_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        role = self._repository.get_by_id(role_id)
        if role is None:
            return Result.failure(
                Failure(code="NOT_FOUND", message=f"Role {query.role_id} not found")
            )
        return Result.success(_role_to_dto(role))


class ListRolesHandler(
    QueryHandler[ListRolesQuery, Result[list[RoleDTO], Failure]]
):
    def __init__(self, repository: IRoleRepository) -> None:
        self._repository = repository

    def handle(self, query: ListRolesQuery) -> Result[list[RoleDTO], Failure]:
        return Result.success(
            [_role_to_dto(role) for role in self._repository.list_all()]
        )


class ListUserRolesHandler(
    QueryHandler[ListUserRolesQuery, Result[list[RoleAssignmentDTO], Failure]]
):
    def __init__(self, repository: IRoleAssignmentRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListUserRolesQuery
    ) -> Result[list[RoleAssignmentDTO], Failure]:
        try:
            user_id = UserId(query.user_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        assignments = self._repository.list_by_user(user_id)
        return Result.success(
            [_assignment_to_dto(assignment) for assignment in assignments]
        )


class ListUserSessionsHandler(
    QueryHandler[ListUserSessionsQuery, Result[list[SessionDTO], Failure]]
):
    def __init__(self, repository: ISessionRepository) -> None:
        self._repository = repository

    def handle(
        self, query: ListUserSessionsQuery
    ) -> Result[list[SessionDTO], Failure]:
        try:
            user_id = UserId(query.user_id)
        except ValidationError as e:
            return Result.failure(_handle_domain_error(e))
        sessions = self._repository.list_by_user(user_id)
        return Result.success([_session_to_dto(session) for session in sessions])
