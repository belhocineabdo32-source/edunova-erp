# SK-004 — ICurrentUser Architecture Blueprint

**Status:** Blueprint Approved

**Date:** 2026-07-30

**Version:** 1.0

---

## Repository Audit

### Current Authentication Architecture

The codebase has two parallel `get_current_user` implementations:

| Location | Lines | Approach |
|---|---|---|
| `backend/app/core/dependencies.py` | 15–52 | Decodes JWT, loads user with roles/permissions via `UserRepository.get_with_roles()`, checks `is_active` |
| `backend/app/dependencies/auth.py` | 21–38 | Simpler: uses `decode_access_token`, loads user via `UserRepository.get()` |

Both are coupled to FastAPI's `Depends()` system. Neither is accessible from domain code, background jobs, or CLI.

### Current Audit Fields

| Field | Location | Type |
|---|---|---|
| `created_by` | `AuditMixin` + 7 ORM models | `str \| None` (stored as UUID string) |
| `updated_by` | `AuditMixin` + 7 ORM models | `str \| None` (stored as UUID string) |
| `authorized_by` | 3 Finance entities (Refund, Discount, CreditTransfer) | `str` (not nullable) |
| `audited_by` | CashSession aggregate | `str` |

### Current Security Abstractions

- **`app/core/security.py`**: Password hashing (`pwdlib`), JWT create/decode (`python-jose`), 134 lines
- **`app/core/config.py`**: `SECRET_KEY`, `ALGORITHM`, JWT expiry settings
- **`app/exceptions/auth.py`**: `InvalidCredentialsException`, `InvalidTokenException`, `InactiveUserException`
- **`app/domains/shared/exceptions.py`**: `UnauthorizedOperation(DomainError)` — defined but unused
- **Models**: `User` (with `password_hash`, `is_active`, `is_superuser`), `Role` (with `name`), `Permission` (with `name`), `UserRole`, `RolePermission`
- **API routes**: Permission-based via `require_permission("resource.action")`; role-based via `require_role("RoleName")`

### Key Gaps

1. **No domain abstraction for current user** — domain cannot express "who is acting" without importing a framework
2. **No portable identity** — `PersonId`, `UserId`, `RoleId`, `PermissionId` exist as `Identifier[str]` subclasses but are not wired into any domain code
3. **No background/CLI support** — all user context comes from HTTP request
4. **Duplicate implementations** — two `get_current_user` functions with slight differences
5. **UnauthorizedOperation unused** — defined in shared kernel but never raised

---

## Design Goals

The abstraction must support:

| Scenario | Requirement |
|---|---|
| Authenticated HTTP request | Current user with identity, roles, permissions |
| Anonymous access | Unauthenticated state with no identity |
| System/background job | System identity with all permissions |
| Scheduled task | Pre-configured service identity |
| CLI command | User context from session or flag |
| Integration event consumer | Originator identity from event envelope |
| Multi-role user | Set of roles, effective permission union |
| Permission evaluation | Query `has_permission("resource.action")` |
| Tenant awareness (future) | `school_id` / `tenant_id` field |
| Audit trail | `created_by`/`updated_by` using typed IDs |
| Authorization in domain | `UnauthorizedOperation` from domain policies |

---

## Candidate Designs

### Option A — ICurrentUser Interface + Infrastructure Implementation

**Approach:** Abstract interface in Shared Kernel. Concrete implementation in Infrastructure layer. Factory/adapter in Application layer wired via DI.

```
┌─────────────────────────────────────────────┐
│  Shared Kernel                              │
│  ICurrentUser (ABC)                         │
│  AnonymousIdentity (default impl)           │
│  SystemIdentity (for background jobs)       │
└──────────────────────┬──────────────────────┘
                       │ depends on
┌──────────────────────▼──────────────────────┐
│  Application Layer                          │
│  Uses ICurrentUser in handlers, policies    │
│  No framework import                        │
└──────────────────────┬──────────────────────┘
                       │ implements
┌──────────────────────▼──────────────────────┐
│  Infrastructure Layer                       │
│  AuthenticatedUser (FastAPI adapter)        │
│  Reads from JWT/request context             │
└──────────────────────┬──────────────────────┘
                       │ creates
┌──────────────────────▼──────────────────────┐
│  API Layer (FastAPI)                        │
│  DI: get_current_user → ICurrentUser         │
└─────────────────────────────────────────────┘
```

**Pros:**
- Clean DIP — domain depends on abstraction, not framework
- Testable — mock `ICurrentUser` in unit tests
- Supports any execution context (HTTP, CLI, background, event)
- Framework-swappable (FastAPI → Django REST, etc.)
- No thread-local or global state

**Cons:**
- Requires explicit parameter passing or DI in application handlers
- More verbose than thread-local approach

### Option B — Thread-Local Context

**Approach:** Store current user in a `contextvars.ContextVar` accessible globally within the same execution context.

```python
_current_user: ContextVar[ICurrentUser | None] = ContextVar("_current_user", default=None)

def get_current_user() -> ICurrentUser | None:
    return _current_user.get()
```

**Pros:**
- No explicit parameter passing needed
- Familiar pattern (similar to Flask `g`, ASP.NET `HttpContext`)
- Low ceremony

**Cons:**
- Hidden dependency — function signatures don't declare they need user context
- Difficult to test — requires context setup/teardown
- Breaks with async task spawning if context isn't propagated
- Global mutable state — violates Clean Architecture principles
- Debugging difficulty — implicit flow makes tracing hard
- Not suitable for background workers that lack HTTP context

### Option C — Explicit Context Object Passed Through All Layers

**Approach:** Define a `ExecutionContext` object containing `ICurrentUser` plus correlation ID, causation ID, etc. Pass it through every command, query, and handler.

```python
@dataclass
class ExecutionContext:
    current_user: ICurrentUser | None = None
    correlation_id: UUID | None = None
    causation_id: UUID | None = None
```

**Pros:**
- Fully explicit — no hidden state
- Carries correlation/causation for event tracing
- Easy to test (just construct the context)
- Works in any execution environment

**Cons:**
- High ceremony — every function signature includes context
- Leaks into domain layer if passed to domain services
- Refactoring burden for existing codebase (100+ handlers)

### Option D — Hybrid: Interface + Context Injection

**Approach:** Combine Option A (ICurrentUser interface) with a DI mechanism that injects the implementation into application handlers. Application layer handlers receive `ICurrentUser` via constructor injection. Domain services that need authorization receive `ICurrentUser` as a method parameter.

```
Application Handler
  └─ constructor: ICurrentUser (injected by DI)
  └─ calls domain service with current_user parameter
      └─ Domain Service
          └─ calls policy with current_user parameter
              └─ Policy checks permission → raises UnauthorizedOperation
```

**Pros:**
- Best of both worlds — DIP for app layer, explicit for domain
- Domain layer stays pure (no DI, no hidden state)
- Testable at every boundary
- Backward compatible — can be introduced incrementally
- Thread-safe by design

**Cons:**
- More files to create than single-approach solutions
- Requires DI container or manual wiring

---

## Architecture Decision

### Recommendation: Option D — Hybrid (Interface + Context Injection)

**Rationale:**

1. **Domain Layer Purity**: The domain should not depend on DI or request context. By passing `ICurrentUser` as an explicit parameter to domain services/policies, we keep the domain framework-independent and testable.

2. **Application Layer Efficiency**: Application handlers receive `ICurrentUser` via constructor injection from the DI container. This avoids parameter threading through the handler chain.

3. **Incremental Migration**: Each BC can adopt `ICurrentUser` independently, starting with audit fields (`created_by`) and authorization-sensitive operations (Finance BC).

4. **Future-Proof**: The same abstraction serves HTTP, CLI, background jobs, and event consumers without modification.

5. **Testability**: Domain tests pass any `ICurrentUser` implementation. Application tests mock it. Infrastructure tests use `AnonymousIdentity` or `TestIdentity`.

---

## Recommended Interface

### ICurrentUser (Shared Kernel)

```python
class ICurrentUser(ABC):
    """Abstract representation of the currently authenticated user."""

    @property
    @abstractmethod
    def user_id(self) -> UserId | None:
        """Unique identifier of the authenticated user, or None if anonymous."""

    @property
    @abstractmethod
    def person_id(self) -> PersonId | None:
        """Person record associated with this user, or None if anonymous."""

    @property
    @abstractmethod
    def username(self) -> str | None:
        """Login name, or None if anonymous."""

    @property
    @abstractmethod
    def roles(self) -> frozenset[RoleId]:
        """Roles assigned to the user. Empty set for anonymous/system."""

    @property
    @abstractmethod
    def permissions(self) -> frozenset[str]:
        """Effective permission names (union of all role permissions)."""

    @property
    @abstractmethod
    def tenant_id(self) -> str | None:
        """Tenant/school identifier. None for system-wide operations."""

    @property
    @abstractmethod
    def is_authenticated(self) -> bool:
        """True if a real user is authenticated."""

    @property
    @abstractmethod
    def is_system(self) -> bool:
        """True if this is a system/background execution."""

    @abstractmethod
    def has_permission(self, permission: str) -> bool:
        """Check if the current user has a specific permission."""

    @abstractmethod
    def has_role(self, role: str) -> bool:
        """Check if the current user has a specific role."""
```

### Concrete Implementations

| Implementation | Location | Purpose |
|---|---|---|
| `AnonymousIdentity` | Shared Kernel | Default for unauthenticated access. `is_authenticated=False`, `user_id=None`, empty permissions. |
| `SystemIdentity` | Shared Kernel | For background jobs/scheduled tasks. `is_system=True`, full permissions. |
| `AuthenticatedUser` | Infrastructure | Wraps JWT/DB user data. Created by FastAPI dependency. |
| `TestIdentity` | Tests | Configurable identity for unit tests. Fluent builder. |

### Non-Responsibilities (what does NOT belong in ICurrentUser)

| Concept | Reason | Where it belongs |
|---|---|---|
| Authentication tokens (JWT) | Token validation belongs in the API boundary, not the domain | `app/core/security.py` — stays as FastAPI middleware |
| Password hashing | Infrastructure concern, framework-dependent | `app/core/security.py` — stays unchanged |
| Session management | HTTP concern | FastAPI session/framework |
| Correlation/Causation IDs | Event tracing, not user identity | `ExecutionContext` or event envelope |
| Culture/Locale | UI concern, not domain | API layer / localisation middleware |
| Timezone | UI formatting concern | API layer / response formatting |
| Claims (JWT raw) | JWT implementation detail | `AuthenticatedUser` constructor parses claims into typed fields |

---

## Responsibilities

| Layer | Responsibility |
|---|---|
| **Shared Kernel** | `ICurrentUser` ABC, `AnonymousIdentity`, `SystemIdentity`, `UnauthorizedOperation` |
| **Domain** | Uses `ICurrentUser` in policies that check permissions; domain services accept `ICurrentUser` parameter when authorization is needed |
| **Application** | Injects `ICurrentUser` into handlers via constructor DI; passes to domain services |
| **Infrastructure** | `AuthenticatedUser` implementation; FastAPI adapter that decodes JWT and maps to `ICurrentUser` |
| **API (FastAPI)** | `get_current_user` dependency returns `ICurrentUser` (not ORM `User`) |

---

## Interaction Diagram

```
FastAPI Request
    │
    ▼
get_current_user() dependency
    │  Decodes JWT
    │  Loads User from DB
    │  Constructs AuthenticatedUser(user_id, person_id, roles, permissions)
    ▼
AuthenticatedUser implements ICurrentUser
    │
    ├──► DI injects into Application Handler constructor
    │       │
    │       ├──► Handler._current_user.permissions
    │       │       │
    │       │       ▼
    │       │    authorize_sensitive_operation()
    │       │       │  raises UnauthorizedOperation if missing permission
    │       │       ▼
    │       │    policy.can_execute(current_user)
    │       │
    │       ├──► Handler._current_user.user_id
    │       │       │
    │       │       ▼
    │       │    created_by = current_user.user_id
    │       │
    │       └──► Handler._current_user.tenant_id
    │               │
    │               ▼
    │            repository scope filtering
    │
    └──► Domain Policy
            │  policy.evaluate(current_user)
            │  raises UnauthorizedOperation
            ▼
        Domain Aggregate
            record_event(OperationPerformed(performed_by=current_user.user_id))
```

---

## Migration Strategy

### Phase 1 — Foundation (SK-004)

Create in Shared Kernel:
- `ICurrentUser` ABC
- `AnonymousIdentity` (default)
- `SystemIdentity` (background)
- `UnauthorizedOperation` (already exists, wire into use)

No existing code modified. Zero breaking changes.

### Phase 2 — Infrastructure + DI

Create in Infrastructure:
- `AuthenticatedUser` implementation
- FastAPI adapter in `app/core/dependencies.py`: change `get_current_user` to return `ICurrentUser`

Update application layer:
- Add `ICurrentUser` constructor injection to application handlers
- Start passing `current_user` to domain services that need it

### Phase 3 — Audit Fields Migration

Migrate `created_by`/`updated_by` from `str` to `UserId`:
- Domain entities: add `created_by_user_id: UserId | None`
- Update handlers to pass `current_user.user_id`
- Infrastructure mappers: convert `UserId` ↔ `str` at boundary
- Database: columns remain `String(36)` — no schema change

### Phase 4 — Authorization in Domain

Wire `ICurrentUser` into domain policies:
- Finance BC: replace raw `authorized_by: str` with `current_user` checks via `UnauthorizedOperation`
- Other BCs: add policy-based authorization where sensitive operations exist

### Phase 5 — Background Job Support

Create background execution context:
- `SystemIdentity` for scheduled tasks
- CLI adapter for command-line tools
- Event consumer adapter for integration events

---

## Risk Assessment

| Risk | Severity | Mitigation |
|---|---|---|
| **Security**: ICurrentUser exposes too much information (leakage) | Medium | Segregate `ICurrentUser` (required) from `IUserProfile` (personal data). The interface exposes only identity and permissions, not PII. |
| **Coupling**: BCs couple to Shared Kernel ICurrentUser | Low (accepted) | This is by design — Shared Kernel is the correct home for cross-cutting concerns. |
| **Testing**: Tests must now set up ICurrentUser | Low | `AnonymousIdentity` is the default. Tests that don't need auth use it automatically. `TestIdentity` builder makes setup trivial: `TestIdentity().with_user_id(uid).with_permissions({"students.create"})`. |
| **Migration**: Existing handlers need refactoring | Medium | Phase 2 is incremental — start with one handler, prove the pattern, then bulk update. Backward compatible via default parameter: `current_user: ICurrentUser = AnonymousIdentity()`. |
| **Performance**: Permission lookups per request | Low | Permissions are resolved once when `AuthenticatedUser` is constructed (from DB). Cached for the request lifetime. No per-check DB queries. |
| **Thread Safety**: Shared ICurrentUser mutation | Low | The interface is designed immutable. All implementations use frozen dataclasses or read-only properties. |
| **Async**: Context propagation in async workflows | Medium | `AuthenticatedUser` is created per-request and passed explicitly via DI. No contextvar/threadlocal dependency. Async task spawning requires explicit forwarding. |

---

## Decision

**Blueprint Approved.**

The recommended Option D (Hybrid: ICurrentUser Interface + Context Injection) satisfies all design goals:

- ✅ Framework independent
- ✅ Dependency inversion compliant
- ✅ Testable
- ✅ Immutable
- ✅ Thread-safe
- ✅ Compatible with async execution
- ✅ Suitable for background workers
- ✅ Suitable for future JWT / external identity providers
- ✅ Backward compatible — incremental migration
- ✅ No breaking changes during introduction
