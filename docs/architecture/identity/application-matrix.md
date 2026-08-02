# Identity Bounded Context — Application Layer Matrix

**Version:** 1.0  
**Date:** 2026-07-31  
**Status:** FROZEN (part of ASR-001 Architecture Baseline)

---

## Commands (11)

| # | Command | Handler | Repository Dependencies | Policy | Events Dispatched | Returns |
|---|---------|---------|------------------------|--------|-------------------|---------|
| 1 | `CreateUserCommand` | `CreateUserHandler` | `IUserRepository` | — | `UserCreated` | `Result[UserDTO, Failure]` |
| 2 | `ActivateUserCommand` | `ActivateUserHandler` | `IUserRepository` | — | `UserActivated` | `Result[UserDTO, Failure]` |
| 3 | `DeactivateUserCommand` | `DeactivateUserHandler` | `IUserRepository` | — | `UserDisabled` | `Result[UserDTO, Failure]` |
| 4 | `ChangePasswordCommand` | `ChangePasswordHandler` | `IUserRepository` | — | `PasswordChanged` | `Result[UserDTO, Failure]` |
| 5 | `CreateRoleCommand` | `CreateRoleHandler` | `IRoleRepository` | — | (none) | `Result[RoleDTO, Failure]` |
| 6 | `DeleteRoleCommand` | `DeleteRoleHandler` | `IRoleRepository` | — | (none) | `Result[None, Failure]` |
| 7 | `AssignRoleCommand` | `AssignRoleHandler` | `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository` | — | `RoleAssigned` | `Result[RoleAssignmentDTO, Failure]` |
| 8 | `RevokeRoleCommand` | `RevokeRoleHandler` | `IRoleAssignmentRepository` | — | `RoleRevoked` | `Result[RoleAssignmentDTO, Failure]` |
| 9 | `CreateSessionCommand` | `CreateSessionHandler` | `IUserRepository`, `ISessionRepository` | `SessionLifetimePolicy` | `SessionCreated` | `Result[SessionDTO, Failure]` |
| 10 | `RevokeSessionCommand` | `RevokeSessionHandler` | `ISessionRepository` | — | `SessionRevoked` | `Result[SessionDTO, Failure]` |
| 11 | `ExpireSessionCommand` | `ExpireSessionHandler` | `ISessionRepository` | — | `SessionExpired` | `Result[SessionDTO, Failure]` |

**One handler per command: ✅ VERIFIED (11:11)**

---

## Queries (6)

| # | Query | Handler | Repository Dependencies | Returns |
|---|-------|---------|------------------------|---------|
| 1 | `GetUserQuery` | `GetUserHandler` | `IUserRepository` | `Result[UserDTO, Failure]` |
| 2 | `GetUserByEmailQuery` | `GetUserByEmailHandler` | `IUserRepository` | `Result[UserDTO, Failure]` |
| 3 | `GetRoleQuery` | `GetRoleHandler` | `IRoleRepository` | `Result[RoleDTO, Failure]` |
| 4 | `ListRolesQuery` | `ListRolesHandler` | `IRoleRepository` | `Result[list[RoleDTO], Failure]` |
| 5 | `ListUserRolesQuery` | `ListUserRolesHandler` | `IRoleAssignmentRepository` | `Result[list[RoleAssignmentDTO], Failure]` |
| 6 | `ListUserSessionsQuery` | `ListUserSessionsHandler` | `ISessionRepository` | `Result[list[SessionDTO], Failure]` |

**One handler per query: ✅ VERIFIED (6:6)**

---

## DTOs (4) — Read Models (Primitives Only)

### UserDTO
```python
@dataclass(frozen=True)
class UserDTO:
    id: str
    email: str
    status: str
    username: str | None = None
    person_id: str | None = None
    password_version: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
```

### RoleDTO
```python
@dataclass(frozen=True)
class RoleDTO:
    id: str
    name: str
    is_system: bool = False
    tenant_id: str | None = None
    description: str | None = None
    permissions: list[str] = field(default_factory=list)
    created_at: datetime | None = None
```

### RoleAssignmentDTO
```python
@dataclass(frozen=True)
class RoleAssignmentDTO:
    id: str
    user_id: str
    role_id: str
    is_active: bool = True
    tenant_id: str | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime | None = None
```

### SessionDTO
```python
@dataclass(frozen=True)
class SessionDTO:
    """refresh_token_hash is intentionally never exposed through a read model."""
    id: str
    user_id: str
    issued_at: datetime
    expires_at: datetime
    is_active: bool = True
    last_seen_at: datetime | None = None
    revoked_at: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    auth_method: str = "password"
```

**Security: ✅ No password hash, no refresh_token_hash, no secrets in any DTO**

---

## Policies (1)

| Policy | Type | Parameters | Consumed By |
|--------|------|------------|-------------|
| `SessionLifetimePolicy` | Config (dataclass) | `session_ttl_days: int = 7` | `CreateSessionHandler` |

**Note:** Consistent with Teaching/Assessment BCs — policies are config parameters, not polymorphic ABCs.

---

## Handler Contract Verification

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Repository abstraction only | ✅ PASS | Zero SQLAlchemy imports in `app/application/identity/` |
| UnitOfWork usage | ✅ PASS | All 11 command handlers inject `UnitOfWork` |
| DomainEventDispatcher usage | ✅ PASS | All 11 command handlers call `dispatcher.dispatch(uow, publisher, aggregate)` |
| Result<T, Failure> returns | ✅ PASS | All handlers return `Result[DTO, Failure]` |
| No SQLAlchemy | ✅ PASS | Verified by import scan |
| No HTTP | ✅ PASS | Zero FastAPI/Starlette imports |
| No JWT | ✅ PASS | Zero `jose`/`jwt` imports |
| No FastAPI | ✅ PASS | Zero FastAPI imports |
| Input validation at boundary | ✅ PASS | VO construction (`Email`, `Username`, `PasswordHash`, typed IDs) in handlers |
| Domain invariants in aggregates | ✅ PASS | No business logic in handlers |
| ICurrentUser for actor capture | ✅ PASS | Injected into 3 create handlers (`CreateUser`, `CreateRole`, `CreateSession`) |

---

## Repository Contract Additions (Repository-First Justified)

| Repository | Method Added | Justification |
|------------|--------------|---------------|
| `IRoleRepository` | `list_all()` | Required by `ListRolesQuery`; Program BC convention |
| `ISessionRepository` | `list_by_user(user_id)` | Required by `ListUserSessionsQuery` |
| All 4 ABCs | `update(aggregate)` | Mutation persistence; all 4 concrete repos (ID-003) pre-implemented it |

---

## Test Coverage

| Layer | Tests | Status |
|-------|-------|--------|
| Application | 57/57 | ✅ PASS |
| Handler coverage | 100% | 17/17 handlers tested |
| DTO mapping | ✅ | All 4 DTOs verified |
| Validation | ✅ | Email/Username/PasswordHash/IDs |
| Duplicate detection | ✅ | Email, username, role name, assignment |
| Event dispatch | ✅ | All 11 command handlers |
| UoW commit behavior | ✅ | Success + failure paths |
| Repository mocking | ✅ | In-memory repos used |
| Commit failure → no events | ✅ | Verified |

---

## Governance

- This matrix is **FROZEN** as part of ASR-001 Architecture Baseline.
- New commands/queries require: Repository Audit → Architecture Proposal → ADR → Architecture Review → Implementation → Regression → Documentation → Certification.
- Per ADR-025, no Shared Kernel expansion — Application layer evolves independently.
- Per ADR-026, Application layer depends only on Identity Domain + Shared Kernel.

---

*Generated as part of ASR-001 Architecture Stabilization Review — Review 4: Application Layer Audit*