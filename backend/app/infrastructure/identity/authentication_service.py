from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from uuid import uuid4

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.identity.policies import SessionLifetimePolicy
from app.application.identity.services.authentication_service import (
    IAuthenticationService,
    LoginRequest,
    LoginResult,
)
from app.application.identity.services.password_service import (
    IPasswordHasher,
    IPasswordVerifier,
)
from app.application.identity.services.permission_snapshot import (
    PermissionSnapshot,
    PermissionSnapshotService,
)
from app.application.identity.services.token_service import (
    ITokenIssuer,
    ITokenValidator,
    JwtConfig,
    TokenPayload,
)
from app.application.unit_of_work import UnitOfWork
from app.domains.identity.entities.session import Session as IdentitySession
from app.domains.identity.entities.user import User, UserStatus
from app.domains.identity.exceptions.identity_exceptions import CredentialNotFoundError
from app.domains.identity.identifiers import RefreshTokenId, SessionId
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    ISessionRepository,
    IUserRepository,
)
from app.domains.identity.authorization import (
    EffectivePermissionProvider,
    RoleResolver,
)
from app.domains.identity.value_objects.email import Email
from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.current_user import AnonymousIdentity, ICurrentUser
from app.domains.shared.exceptions import UnauthorizedOperation

_ANONYMOUS_USER = AnonymousIdentity()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_refresh(raw_token: str) -> str:
    """Deterministic SHA-256 digest of a refresh token.

    Stored on the Session aggregate instead of the raw token — the sessions
    table never contains a usable refresh token. Lookup by hash on refresh.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthenticationService(IAuthenticationService):
    """Concrete login / logout / refresh orchestration.

    Lives in Infrastructure because it binds the concrete hashing (pwdlib)
    and JWT (python-jose) libraries; it depends only on Identity repository
    ABCs + Shared Kernel/Application abstractions.
    """

    def __init__(
        self,
        user_repository: IUserRepository,
        session_repository: ISessionRepository,
        password_hasher: IPasswordHasher,
        password_verifier: IPasswordVerifier,
        token_issuer: ITokenIssuer,
        token_validator: ITokenValidator,
        config: JwtConfig,
        uow: UnitOfWork,
        publisher: EventPublisher,
        dispatcher: DomainEventDispatcher,
        session_lifetime: SessionLifetimePolicy | None = None,
        current_user: ICurrentUser = _ANONYMOUS_USER,
        role_assignment_repository: IRoleAssignmentRepository | None = None,
        permission_provider: EffectivePermissionProvider | None = None,
        role_resolver: RoleResolver | None = None,
    ) -> None:
        self._user_repository = user_repository
        self._session_repository = session_repository
        self._password_hasher = password_hasher
        self._password_verifier = password_verifier
        self._token_issuer = token_issuer
        self._token_validator = token_validator
        self._config = config
        self._uow = uow
        self._publisher = publisher
        self._dispatcher = dispatcher
        self._session_lifetime = session_lifetime or SessionLifetimePolicy()
        self._current_user = current_user
        self._role_assignment_repository = role_assignment_repository
        self._permission_provider = permission_provider
        self._role_resolver = role_resolver
        self._snapshot_service: PermissionSnapshotService | None = None

    # --- Login ---

    def login(self, request: LoginRequest) -> LoginResult:
        now = _now()
        user = self._authenticate(request, now)

        # TECH-003: resolve the default active tenant (ADR-027 §9.1) and build
        # the per-(user, tenant) permission snapshot at login. The snapshot is
        # carried in the issued tokens — authorization never re-derives
        # membership from Identity on the request path (ADR-027 §10).
        snapshot = self._build_login_snapshot(user)

        # Create a refresh session. The refresh token is a signed JWT; only its
        # SHA-256 digest is persisted (revocable, replay-detectable, and never
        # a usable token if the sessions table leaks).
        refresh_token_id = RefreshTokenId(str(uuid4()))
        refresh_expiry = self._config.refresh_token_expiry(now)
        refresh_payload = TokenPayload(
            sub=str(user.id),
            jti=str(refresh_token_id),
            token_type="refresh",
            iat=now,
            exp=refresh_expiry,
            iss=self._config.issuer,
            aud=self._config.audience,
            tenant_id=snapshot.tenant_id if snapshot else None,
        )
        refresh_token = self._token_issuer.issue_refresh_token(
            refresh_payload, jti=str(refresh_token_id)
        )
        session = IdentitySession.create(
            user_id=user.id,
            refresh_token_id=refresh_token_id,
            refresh_token_hash=_hash_refresh(refresh_token),
            issued_at=now,
            expires_at=refresh_expiry,
            ip_address=request.ip_address,
            user_agent=request.user_agent,
            auth_method="password",
            audit_info=AuditInfo(
                created_at=now, created_by=self._current_user.user_id
            ),
        )
        self._session_repository.add(session)

        access_token = self._issue_access_token(user, session, now, snapshot)

        # Commit + publish SessionCreated.
        self._dispatcher.dispatch(self._uow, self._publisher, session)

        return self._to_login_result(user, access_token, refresh_token, snapshot)

    def _authenticate(self, request: LoginRequest, now: datetime) -> User:
        """Verify credentials and validate the user is usable.

        A single generic failure keeps attackers from distinguishing
        unknown-email from wrong-password.
        """
        try:
            email = Email(value=request.email)
        except Exception:
            raise UnauthorizedOperation("login", "invalid credentials")

        user = self._user_repository.get_by_email(email)
        if user is None:
            raise UnauthorizedOperation("login", "invalid credentials")

        try:
            credential = user.password_credential()
        except CredentialNotFoundError:
            raise UnauthorizedOperation("login", "invalid credentials")

        if credential.is_locked(now):
            raise UnauthorizedOperation("login", "credential is locked")
        if not credential.is_active:
            raise UnauthorizedOperation("login", "credential is inactive")
        if not self._password_verifier.verify(
            request.password, credential.password_hash
        ):
            raise UnauthorizedOperation("login", "invalid credentials")

        # User-state gate: only ACTIVE identities may authenticate.
        if user.status != UserStatus.ACTIVE:
            raise UnauthorizedOperation(
                "login", f"user is not active ({user.status})"
            )
        return user

    def _issue_access_token(
        self,
        user: User,
        session: IdentitySession,
        now: datetime,
        snapshot: PermissionSnapshot | None = None,
    ) -> str:
        if snapshot is not None:
            roles: list[str] = sorted(snapshot.role_names)
            permissions: list[str] = sorted(snapshot.permissions)
            tenant_id = snapshot.tenant_id
        else:
            # Fallback when no resolver stack is wired (service-level tests):
            # role ids, no tenant, no snapshot.
            roles = self._active_role_ids(user)
            permissions = []
            tenant_id = None
        payload = TokenPayload(
            sub=str(user.id),
            sid=str(session.id),
            jti=str(uuid4()),
            roles=roles,
            permissions=permissions,
            username=str(user.username) if user.username else None,
            person_id=str(user.person_id) if user.person_id else None,
            tenant_id=tenant_id,
            snapshot_version=snapshot.version if snapshot else None,
            token_type="access",
            iat=now,
            exp=self._config.access_token_expiry(now),
            iss=self._config.issuer,
            aud=self._config.audience,
        )
        return self._token_issuer.issue_access_token(payload)

    def _build_login_snapshot(
        self, user: User
    ) -> PermissionSnapshot | None:
        """Snapshot for the user's default active tenant at login/refresh."""
        service = self._snapshots()
        if service is None:
            return None
        default_tenant = service.default_tenant_id(user.id)
        return service.build(user.id, default_tenant)

    def _snapshots(self) -> PermissionSnapshotService | None:
        if self._snapshot_service is not None:
            return self._snapshot_service
        if (
            self._role_assignment_repository is None
            or self._permission_provider is None
            or self._role_resolver is None
        ):
            return None
        self._snapshot_service = PermissionSnapshotService(
            assignment_repository=self._role_assignment_repository,
            permission_provider=self._permission_provider,
            role_resolver=self._role_resolver,
        )
        return self._snapshot_service

    def _active_role_ids(self, user: User) -> list[str]:
        if self._role_assignment_repository is None:
            return []
        assignments = self._role_assignment_repository.list_active_by_user(user.id)
        return sorted({str(a.role_id) for a in assignments})

    def _to_login_result(
        self,
        user: User,
        access_token: str,
        refresh_token: str,
        snapshot: PermissionSnapshot | None = None,
    ) -> LoginResult:
        if snapshot is not None:
            roles: list[str] = sorted(snapshot.role_ids)
            permissions: list[str] = sorted(snapshot.permissions)
            tenant_id = snapshot.tenant_id
        else:
            roles = self._active_role_ids(user)
            permissions = []
            tenant_id = None
        return LoginResult(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self._config.access_token_ttl_minutes * 60,
            user_id=str(user.id),
            username=str(user.username) if user.username else None,
            email=str(user.email),
            roles=roles,
            permissions=permissions,
            tenant_id=tenant_id,
            snapshot_version=snapshot.version if snapshot else None,
        )

    # --- Logout ---

    def logout(self, access_token: str) -> None:
        payload = self._token_validator.validate(access_token)
        if payload is None or payload.token_type != "access" or payload.sid is None:
            raise UnauthorizedOperation("logout", "invalid access token")

        session = self._session_repository.get_by_id(SessionId(payload.sid))
        if session is None:
            raise UnauthorizedOperation("logout", "session not found")
        if payload.sub != str(session.user_id):
            raise UnauthorizedOperation("logout", "session belongs to another user")

        now = _now()
        session.revoke(now)
        self._session_repository.update(session)

        # Commit + publish SessionRevoked.
        self._dispatcher.dispatch(self._uow, self._publisher, session)

    # --- Refresh ---

    def refresh(self, refresh_token: str) -> LoginResult:
        now = _now()
        payload = self._token_validator.validate(refresh_token)
        if payload is None or payload.token_type != "refresh":
            raise UnauthorizedOperation("refresh", "invalid refresh token")

        # Locate the session by the digest of the presented token.
        session = self._session_repository.get_by_refresh_token_hash(
            _hash_refresh(refresh_token)
        )
        if session is None:
            raise UnauthorizedOperation("refresh", "session not found")
        if str(session.user_id) != payload.sub:
            raise UnauthorizedOperation("refresh", "session belongs to another user")
        if not session.is_active_at(now):
            raise UnauthorizedOperation("refresh", "session is not active")

        # Replay protection: an already-rotated refresh token maps to a revoked
        # session and is rejected above via is_active_at.
        user = self._user_repository.get_by_id(session.user_id)
        if user is None:
            raise UnauthorizedOperation("refresh", "user not found")
        if user.status != UserStatus.ACTIVE:
            raise UnauthorizedOperation(
                "refresh", f"user is not active ({user.status})"
            )

        # TECH-003: re-snapshot on refresh. Prefer the tenant carried on the
        # refresh token (issued at login) while membership still holds;
        # otherwise fall back to the default active tenant (ADR-027 §9.1).
        snapshot = None
        service = self._snapshots()
        if service is not None:
            carried_tenant: str | None = payload.tenant_id
            if carried_tenant is not None and service.has_active_membership(
                user.id, carried_tenant
            ):
                snapshot = service.build(user.id, carried_tenant)
            else:
                snapshot = self._build_login_snapshot(user)

        # Rotate: revoke the old session, issue a fresh refresh token, and open
        # a new session row — all within the locked aggregate API (revoke +
        # create; no aggregate modification).
        new_refresh_token_id = RefreshTokenId(str(uuid4()))
        refresh_expiry = self._config.refresh_token_expiry(now)
        new_refresh_payload = TokenPayload(
            sub=str(user.id),
            jti=str(new_refresh_token_id),
            token_type="refresh",
            iat=now,
            exp=refresh_expiry,
            iss=self._config.issuer,
            aud=self._config.audience,
            tenant_id=snapshot.tenant_id if snapshot else None,
        )
        new_refresh_token = self._token_issuer.issue_refresh_token(
            new_refresh_payload, jti=str(new_refresh_token_id)
        )
        new_session = IdentitySession.create(
            user_id=user.id,
            refresh_token_id=new_refresh_token_id,
            refresh_token_hash=_hash_refresh(new_refresh_token),
            issued_at=now,
            expires_at=refresh_expiry,
            ip_address=session.ip_address,
            user_agent=session.user_agent,
            auth_method=session.auth_method,
            audit_info=AuditInfo(
                created_at=now, created_by=self._current_user.user_id
            ),
        )

        session.revoke(now)
        self._session_repository.update(session)
        self._session_repository.add(new_session)

        access_token = self._issue_access_token(user, new_session, now, snapshot)

        # Commit + publish SessionRevoked + SessionCreated.
        self._dispatcher.dispatch(self._uow, self._publisher, session, new_session)

        return self._to_login_result(user, access_token, new_refresh_token, snapshot)