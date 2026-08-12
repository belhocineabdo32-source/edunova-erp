from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.identity.exceptions import ForbiddenHTTP
from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.identity.authorization_handlers import (
    CheckPermissionHandler,
    GetUserPermissionsHandler,
    ListUserTenantsHandler,
    SwitchTenantHandler,
)
from app.application.identity.handlers import (
    ActivateUserHandler,
    AssignRoleHandler,
    CreateUserHandler,
    DeactivateUserHandler,
    ReactivateUserHandler,
    RevokeRoleHandler,
)
from app.application.identity.policies import SessionLifetimePolicy
from app.application.identity.services import (
    IAuthenticationService,
    ITokenIssuer,
    ITokenValidator,
    JwtConfig,
)
from app.application.unit_of_work import UnitOfWork
from app.core.config import settings
from app.db.session import get_db as get_db_session
from app.domains.identity.authorization import (
    AuthorizationService,
    EffectivePermissionProvider,
    RequireAnyPermission,
    RequirePermission,
    RequireRole,
    RequireSystemRole,
    RequireTenant,
    RoleResolver,
    TenantResolver,
)
from app.domains.identity.repositories.identity_repositories import (
    IRoleAssignmentRepository,
    IRoleRepository,
    ISessionRepository,
    IUserRepository,
)
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.shared.current_user import ICurrentUser
from app.infrastructure.current_user import InfrastructureCurrentUser
from app.infrastructure.identity import (
    Argon2Hasher,
    AuthenticationService,
    ClaimAuthorizationService,
    ClaimTenantResolver,
    PyJwtTokenIssuer,
    PyJwtTokenValidator,
    RepositoryEffectivePermissionProvider,
    RepositoryRoleResolver,
)
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.persistence.identity.role_assignment_repository import (
    SqlAlchemyRoleAssignmentRepository,
)
from app.infrastructure.persistence.identity.role_repository import (
    SqlAlchemyRoleRepository,
)
from app.infrastructure.persistence.identity.session_repository import (
    SqlAlchemySessionRepository,
)
from app.infrastructure.persistence.identity.user_repository import (
    SqlAlchemyUserRepository,
)
from app.infrastructure.persistence.unit_of_work import SessionUnitOfWork

# ==========================
# Configuration
# ==========================


def get_jwt_config() -> JwtConfig:
    """Provide JWT configuration from settings."""
    return JwtConfig(
        secret_key=settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
        issuer=settings.JWT_ISSUER,
        audience=settings.JWT_AUDIENCE,
        access_token_ttl_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        refresh_token_ttl_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
    )


# ==========================
# Infrastructure Dependencies
# ==========================


def get_user_repository(db: Session = Depends(get_db_session)) -> IUserRepository:
    return SqlAlchemyUserRepository(db)


def get_role_repository(db: Session = Depends(get_db_session)) -> IRoleRepository:
    return SqlAlchemyRoleRepository(db)


def get_role_assignment_repository(db: Session = Depends(get_db_session)) -> IRoleAssignmentRepository:
    return SqlAlchemyRoleAssignmentRepository(db)


def get_session_repository(db: Session = Depends(get_db_session)) -> ISessionRepository:
    return SqlAlchemySessionRepository(db)


def get_unit_of_work(db: Session = Depends(get_db_session)) -> UnitOfWork:
    return SessionUnitOfWork(db)


def get_event_publisher() -> EventPublisher:
    """In-memory event publisher for development.
    In production, this would be a real message broker publisher.
    """
    return InMemoryEventPublisher()


def get_domain_event_dispatcher() -> DomainEventDispatcher:
    return DomainEventDispatcher()


def get_session_lifetime_policy() -> SessionLifetimePolicy:
    return SessionLifetimePolicy(session_ttl_days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


# ==========================
# Service Dependencies
# ==========================


def get_password_hasher() -> Argon2Hasher:
    return Argon2Hasher()


def get_password_verifier() -> Argon2Hasher:
    return Argon2Hasher()


def get_token_issuer(config: JwtConfig = Depends(get_jwt_config)) -> ITokenIssuer:
    return PyJwtTokenIssuer(config)


def get_token_validator(config: JwtConfig = Depends(get_jwt_config)) -> ITokenValidator:
    return PyJwtTokenValidator(config)


# ==========================
# Current User Dependency (Authentication Middleware) - MUST BE BEFORE get_authentication_service
# ==========================


async def get_current_user_dependency(
    authorization: str | None = Header(None, alias="Authorization"),
    token_validator: ITokenValidator = Depends(get_token_validator),
) -> ICurrentUser:
    """
    Extract and validate bearer token from Authorization header.

    Returns an ICurrentUser implementation (InfrastructureCurrentUser)
    or AnonymousIdentity if no valid token provided.
    """
    if not authorization or not authorization.startswith("Bearer "):
        return InfrastructureCurrentUser.anonymous()

    token = authorization[7:]  # Strip "Bearer "

    payload = token_validator.validate(token)
    if payload is None or payload.token_type != "access":
        return InfrastructureCurrentUser.anonymous()

    # Build claims for InfrastructureCurrentUser.from_claims
    claims: dict[str, object] = {
        "sub": payload.sub,
        "username": payload.username,
        "tenant_id": payload.tenant_id,
        "person_id": payload.person_id,
        "roles": payload.roles,
        "permissions": payload.permissions,
    }

    # Store the raw token for logout
    return InfrastructureCurrentUser.from_claims(claims, raw_token=token)


def get_current_user_required(
    current_user: ICurrentUser = Depends(get_current_user_dependency),
) -> ICurrentUser:
    """Require authenticated user - raises 401 if anonymous."""
    if not current_user.is_authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Authentication required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


def get_current_user_admin(
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> ICurrentUser:
    """Require admin/system user - raises 403 if not admin."""
    if not current_user.has_role("admin") and not current_user.is_system:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Admin access required"},
        )
    return current_user


# ==========================
# Authentication Service - AFTER get_current_user_dependency
# ==========================


def get_permission_provider(
    role_assignment_repo: IRoleAssignmentRepository = Depends(
        get_role_assignment_repository
    ),
    role_repo: IRoleRepository = Depends(get_role_repository),
) -> EffectivePermissionProvider:
    return RepositoryEffectivePermissionProvider(role_assignment_repo, role_repo)


def get_role_resolver(
    role_assignment_repo: IRoleAssignmentRepository = Depends(
        get_role_assignment_repository
    ),
    role_repo: IRoleRepository = Depends(get_role_repository),
) -> RoleResolver:
    return RepositoryRoleResolver(role_assignment_repo, role_repo)


def get_authentication_service(
    user_repo: IUserRepository = Depends(get_user_repository),
    session_repo: ISessionRepository = Depends(get_session_repository),
    role_assignment_repo: IRoleAssignmentRepository = Depends(get_role_assignment_repository),
    permission_provider: EffectivePermissionProvider = Depends(get_permission_provider),
    role_resolver: RoleResolver = Depends(get_role_resolver),
    password_hasher: Argon2Hasher = Depends(get_password_hasher),
    password_verifier: Argon2Hasher = Depends(get_password_verifier),
    token_issuer: ITokenIssuer = Depends(get_token_issuer),
    token_validator: ITokenValidator = Depends(get_token_validator),
    config: JwtConfig = Depends(get_jwt_config),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    session_lifetime: SessionLifetimePolicy = Depends(get_session_lifetime_policy),
    current_user: ICurrentUser = Depends(get_current_user_dependency),
) -> IAuthenticationService:
    """Wire the AuthenticationService with all dependencies.

    TECH-003: the permission provider + role resolver enable the login-time
    permission/tenant snapshot (claims in every issued token).
    """
    return AuthenticationService(
        user_repository=user_repo,
        session_repository=session_repo,
        role_assignment_repository=role_assignment_repo,
        permission_provider=permission_provider,
        role_resolver=role_resolver,
        password_hasher=password_hasher,
        password_verifier=password_verifier,
        token_issuer=token_issuer,
        token_validator=token_validator,
        config=config,
        uow=uow,
        publisher=publisher,
        dispatcher=dispatcher,
        session_lifetime=session_lifetime,
        current_user=current_user,
    )


# ==========================
# Authorization Dependencies (ID-007)
# ==========================


def get_tenant_resolver() -> TenantResolver:
    return ClaimTenantResolver()


def get_authorization_service(
    tenant_resolver: TenantResolver = Depends(get_tenant_resolver),
) -> ClaimAuthorizationService:
    """Request-path authorization engine (TECH-003 P3).

    Claim/snapshot-backed: evaluates ``require_*`` policies from the token
    snapshot (permissions, role names, tenant) with zero Identity lookups
    (ADR-027 §10). The repo-backed engine remains available for explicit
    identity queries (CheckPermission/GetUserPermissions handlers).
    """
    return ClaimAuthorizationService(tenant_resolver=tenant_resolver)


def get_get_user_permissions_handler(
    provider: EffectivePermissionProvider = Depends(get_permission_provider),
) -> GetUserPermissionsHandler:
    return GetUserPermissionsHandler(provider)


def get_check_permission_handler(
    provider: EffectivePermissionProvider = Depends(get_permission_provider),
    role_resolver: RoleResolver = Depends(get_role_resolver),
) -> CheckPermissionHandler:
    return CheckPermissionHandler(provider, role_resolver)


def get_list_user_tenants_handler(
    role_assignment_repo: IRoleAssignmentRepository = Depends(
        get_role_assignment_repository
    ),
    role_repo: IRoleRepository = Depends(get_role_repository),
) -> ListUserTenantsHandler:
    return ListUserTenantsHandler(role_assignment_repo, role_repo)


def get_switch_tenant_handler(
    role_assignment_repo: IRoleAssignmentRepository = Depends(
        get_role_assignment_repository
    ),
    provider: EffectivePermissionProvider = Depends(get_permission_provider),
    role_resolver: RoleResolver = Depends(get_role_resolver),
    token_issuer: ITokenIssuer = Depends(get_token_issuer),
    config: JwtConfig = Depends(get_jwt_config),
) -> SwitchTenantHandler:
    return SwitchTenantHandler(
        assignment_repository=role_assignment_repo,
        provider=provider,
        role_resolver=role_resolver,
        token_issuer=token_issuer,
        config=config,
    )


def get_current_tenant(
    current_user: ICurrentUser = Depends(get_current_user_required),
) -> str:
    """Resolve the ambient active tenant of the request (ADR-027 §9/10).

    Raises 403 when the principal has no active tenant.
    """
    if current_user.tenant_id is None:
        raise ForbiddenHTTP("No active tenant for the current user")
    return current_user.tenant_id


async def get_current_session_id(
    current_user: ICurrentUser = Depends(get_current_user_required),
    token_validator: ITokenValidator = Depends(get_token_validator),
) -> str | None:
    """Carry the current access token's session id forward on tenant switch."""
    raw_token = getattr(current_user, "raw_token", None)
    if not raw_token:
        return None
    payload = token_validator.validate(raw_token)
    if payload is None or payload.token_type != "access":
        return None
    return payload.sid



# ==========================
# Provisioning Handlers (ID-008)
# ==========================


def get_create_user_handler(
    user_repo: IUserRepository = Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    current_user: ICurrentUser = Depends(get_current_user_dependency),
) -> CreateUserHandler:
    """Wire the CreateUser application handler with per-request dependencies."""
    return CreateUserHandler(
        repository=user_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
        current_user=current_user,
    )


def get_activate_user_handler(
    user_repo: IUserRepository = Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ActivateUserHandler:
    """Wire the ActivateUser application handler."""
    return ActivateUserHandler(
        repository=user_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
    )


def get_deactivate_user_handler(
    user_repo: IUserRepository = Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> DeactivateUserHandler:
    """Wire the DeactivateUser application handler (BCMP-015 — Teacher
    termination maps to Identity suspension, ADR-041 RT-2)."""
    return DeactivateUserHandler(
        repository=user_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
    )


def get_reactivate_user_handler(
    user_repo: IUserRepository = Depends(get_user_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> ReactivateUserHandler:
    """Wire the ReactivateUser application handler (BCMP-015 — same-record
    reactivation, ADR-041 RT-5; existing domain machinery)."""
    return ReactivateUserHandler(
        repository=user_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
    )


def get_assign_role_handler(
    user_repo: IUserRepository = Depends(get_user_repository),
    role_repo: IRoleRepository = Depends(get_role_repository),
    assignment_repo: IRoleAssignmentRepository = Depends(get_role_assignment_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
    current_user: ICurrentUser = Depends(get_current_user_dependency),
) -> AssignRoleHandler:
    """Wire the AssignRole application handler (tenant membership)."""
    return AssignRoleHandler(
        user_repository=user_repo,
        role_repository=role_repo,
        assignment_repository=assignment_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
        current_user=current_user,
    )


def get_revoke_role_handler(
    assignment_repo: IRoleAssignmentRepository = Depends(get_role_assignment_repository),
    uow: UnitOfWork = Depends(get_unit_of_work),
    publisher: EventPublisher = Depends(get_event_publisher),
    dispatcher: DomainEventDispatcher = Depends(get_domain_event_dispatcher),
) -> RevokeRoleHandler:
    """Wire the RevokeRole application handler."""
    return RevokeRoleHandler(
        repository=assignment_repo,
        uow=uow,
        event_publisher=publisher,
        dispatcher=dispatcher,
    )

# ==========================
# Authorization Decorators (ID-007)
# ==========================


def require_permission(*codes: str):
    """Dependency factory — ALLOW only when the principal holds every code.

    Usage: ``require_permission("teaching.record_attendance")``. Evaluated
    against the AuthorizationService (super-admin bypass applies) and raises
    ``ForbiddenHTTP`` (403) on DENY.
    """

    permission_codes = tuple(PermissionCode(value=code) for code in codes)

    def dependency(
        current_user: ICurrentUser = Depends(get_current_user_required),
        authorization_service: AuthorizationService = Depends(get_authorization_service),
    ) -> ICurrentUser:
        result = authorization_service.authorize(
            current_user, RequirePermission(*permission_codes)
        )
        if not result.is_allowed:
            raise ForbiddenHTTP(
                f"Permission required: {', '.join(codes)}",
            )
        return current_user

    return dependency


def require_any_permission(*codes: str):
    """Dependency factory — ALLOW when the principal holds any of the codes."""

    permission_codes = tuple(PermissionCode(value=code) for code in codes)

    def dependency(
        current_user: ICurrentUser = Depends(get_current_user_required),
        authorization_service: AuthorizationService = Depends(get_authorization_service),
    ) -> ICurrentUser:
        result = authorization_service.authorize(
            current_user, RequireAnyPermission(*permission_codes)
        )
        if not result.is_allowed:
            raise ForbiddenHTTP(
                f"Any of permissions required: {', '.join(codes)}",
            )
        return current_user

    return dependency


def require_role(*role_names: str):
    """Dependency factory — ALLOW when the principal holds any named role."""

    def dependency(
        current_user: ICurrentUser = Depends(get_current_user_required),
        authorization_service: AuthorizationService = Depends(get_authorization_service),
    ) -> ICurrentUser:
        result = authorization_service.authorize(
            current_user, RequireRole(*role_names)
        )
        if not result.is_allowed:
            raise ForbiddenHTTP(f"Role required: {', '.join(role_names)}")
        return current_user

    return dependency


def require_system_role(*role_names: str):
    """Dependency factory — ALLOW only for super admins or named system roles."""

    def dependency(
        current_user: ICurrentUser = Depends(get_current_user_required),
        authorization_service: AuthorizationService = Depends(get_authorization_service),
    ) -> ICurrentUser:
        result = authorization_service.authorize(
            current_user, RequireSystemRole(*role_names)
        )
        if not result.is_allowed:
            raise ForbiddenHTTP(f"System role required: {', '.join(role_names)}")
        return current_user

    return dependency


def require_tenant(tenant_id: str):
    """Dependency factory — ALLOW only when the active tenant matches.

    ``tenant_id`` is the required tenant. Use ``get_current_tenant`` when the
    target tenant is the ambient active tenant.
    """

    def dependency(
        current_user: ICurrentUser = Depends(get_current_user_required),
        authorization_service: AuthorizationService = Depends(get_authorization_service),
    ) -> ICurrentUser:
        result = authorization_service.authorize(
            current_user, RequireTenant(tenant_id)
        )
        if not result.is_allowed:
            raise ForbiddenHTTP(f"Active tenant must be {tenant_id}")
        return current_user

    return dependency