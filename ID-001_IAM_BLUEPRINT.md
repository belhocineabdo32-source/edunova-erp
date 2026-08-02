# ID-001 — Identity & Access Management (IAM) Architecture Blueprint

**Status:** BLUEPRINT READY FOR REVIEW
**Date:** 2026-07-31
**Program:** Identity & Access Management (IAM) — Platform Domain
**Prerequisites:** Shared Kernel v1.1 CERTIFIED · ADR-025 Shared Kernel API Freeze APPROVED · ADR-021 Core Domain Freeze ACCEPTED

---

## 1. Objective

Design the complete Identity & Access Management (IAM) architecture for EduNova ERP.

This is an **architecture sprint only** — no implementation, no code changes. The output is a review-ready blueprint covering repository audit, domain analysis, aggregate boundaries, value objects, domain events, repository interfaces, application layer, authentication, authorization, Shared Kernel reuse, lifecycle design, migration strategy, risks, and rejected alternatives.

**Scope:** Platform Domain (Identity & RBAC per `backend/spec/02-identity/AUTH_*.md` discovery, dated 2026-07-30). Not in scope: SSO, OAuth2/OIDC provider, MFA, LDAP/AD, passwordless — deferred to v1.1 (per AUTH_CONTEXT_BOUNDARY out-of-scope table).

---

## 2. Governance Compliance

| Governance | Execution |
|---|---|
| **GOV-001** Master Prompt | Task understood: architecture-only sprint; deliverable is a blueprint document; zero code changes. |
| **GOV-002** Context Preservation | Pre-existing AUTH-001 discovery specs (`backend/spec/02-identity/`), SK-004/SK-006 blueprints, ADR-021, ADR-025, legacy auth stack all audited and preserved as context; decision log records which prior OPEN questions this blueprint resolves. |
| **GOV-003** Repository First | Complete repository audit performed before any design work (Section 3). Repository interfaces (Section 8) contain only methods justified by the audit. |
| **GOV-004** Lifecycle | Audit → Design → Blueprint → (next: ADR → Architecture Review → Implementation → Regression → Documentation → Certification). |

---

## 3. Repository Audit

### 3.1 Legacy Authentication / Authorization Stack (to be replaced)

| Area | Location | Inventory |
|---|---|---|
| **User model** | `backend/app/models/user.py` | `User` ORM → `users` table: `id` (UUID str PK), `school_id` FK, `first_name`, `last_name`, `email` (unique, login identifier), `phone`, `password_hash`, `is_active`, `is_superuser`, `last_login`, `created_at`, `updated_at`. Relationships: `school`, `roles` (via `UserRole`), `teacher`. **No username column, no verification/lockout/expiry fields.** |
| **Role model** | `backend/app/models/role.py` | `Role` ORM → `roles` table: `id`, `name` (unique), `description`, `created_at`. Relationships: `users` (`UserRole`), `permissions` (`RolePermission`). |
| **Permission model** | `backend/app/models/permission.py` | `Permission` ORM → `permissions` table: `id`, `name` (unique, `module.action` style), `description`, `created_at`. |
| **Join tables** | `backend/app/models/user_role.py`, `role_permission.py` | `UserRole` (`user_id`, `role_id` composite PK), `RolePermission` (`role_id`, `permission_id`). |
| **Password / JWT** | `backend/app/core/security.py` | `pwdlib.PasswordHash.recommended()` (`hash_password` / `verify_password`); JWT `_create_token` (HS256, `iat`, `exp`, `iss`, `aud`, `jti`), `create_access_token`, `create_refresh_token`, `decode_token`, `decode_access_token`, `decode_refresh_token`. |
| **JWT config** | `backend/app/core/config.py` | `SECRET_KEY`, `ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=30`, `REFRESH_TOKEN_EXPIRE_DAYS=7`, `JWT_ISSUER="EduNova"`, `JWT_AUDIENCE="EduNovaAPI"`. |
| **Auth dependency #1** | `backend/app/core/dependencies.py` | `oauth2_scheme` (`OAuth2PasswordBearer tokenUrl=/auth/login`), `get_current_user` (decode + `type=access` + `UserRepository.get_with_roles` + `is_active`), `require_permission("module.action")` (union over role permissions), `require_role(name)` (superuser bypass), `require_super_admin`. |
| **Auth dependency #2 (duplicate)** | `backend/app/dependencies/auth.py` | Second `get_current_user` (decode_access_token + `UserRepository.get`). Parallel to `app/core/dependencies.py` — duplicated auth surface. |
| **OAuth2 scheme** | `backend/app/dependencies/oauth2.py` | `oauth2_scheme` (second instance). |
| **Auth routes** | `backend/app/api/v1/auth.py` | Login/token routes (target `/auth/login`). |
| **User routes** | `backend/app/api/v1/users.py` | CRUD user routes. |
| **User creation** | `backend/app/services/teacher_service.py` | Creates `User` with `password_hash = hash_password(...)`, assigns `UserRole`. |
| **User repository** | `backend/app/repositories/user_repository.py` | `get_by_id`, `get_with_roles` (joinedload `roles→permissions`), `get_by_email`, `get_active_by_email`, `exists_email`, `list_by_school`. |
| **Schemas** | `backend/app/schemas/user.py` | `UserBase` / `UserCreate` (+password) / `UserUpdate` / `UserResponse`. |
| **Exceptions** | `backend/app/exceptions/auth.py`, `users.py`, `permissions.py`, `roles.py` | `InvalidCredentialsException`, `InvalidTokenException`, `InactiveUserException`, `UserNotFoundException`, etc. |
| **Legacy "session"** | `backend/app/models/learning_session.py` | `LearningSession` → `learning_sessions` — a **teaching/learning** session, NOT an auth session. No legacy auth-session/refresh-token model exists. |

### 3.2 Modern DDD Identity Surface (frozen, to be reused)

| Component | Location | Inventory |
|---|---|---|
| **StronglyTypedId** | `backend/app/domains/shared/identifier.py` | `Identifier[T]` base; concrete IDs include `UserId`, `PersonId`, `RoleId`, `PermissionId` (plus 14 others). **No `SessionId`, `RoleAssignmentId`, `CredentialId`, `RefreshTokenId`.** |
| **ICurrentUser** | `backend/app/domains/shared/current_user.py` | ABC (11 members): `user_id: UserId\|None`, `person_id: PersonId\|None`, `username: str\|None`, `roles: frozenset[RoleId]`, `permissions: frozenset[str]`, `tenant_id: str\|None`, `is_authenticated`, `is_system`, `has_permission(str)`, `has_role(str)`. Implementations: `AnonymousIdentity`, `SystemIdentity` (frozen dataclasses). |
| **InfrastructureCurrentUser** | `backend/app/infrastructure/current_user.py` | Frozen dataclass implementing `ICurrentUser`; maps framework claims → typed `UserId`/`PersonId`/`RoleId` at the infra boundary; factories `anonymous()` / `system()` / `from_claims(claims)`. |
| **DI** | `backend/app/infrastructure/di/__init__.py` | `CompositionRoot` (register/resolve, `ICurrentUser` pre-bound to anonymous) + `provide_current_user(claims)`. |
| **AuditInfo** | `backend/app/domains/shared/audit_info.py` | Frozen VO: `created_at`, `updated_at`, `created_by: UserId\|None`, `updated_by: UserId\|None`, `deleted_at`, `deleted_by: UserId\|None`; `touch()` / `mark_deleted()`. |
| **ConcurrencyToken** | `backend/app/domains/shared/concurrency_token.py` | Frozen VO: `initial()`, `increment()`, `is_compatible_with(other)`. |
| **IReadRepository** | `backend/app/domains/shared/read_repository.py` | `get_by_id(id)`, `exists_by_id(id)`. All 13 existing repositories extend it. |
| **IIdGenerator** | `backend/app/domains/shared/id_generator.py` | `IIdGenerator.new_id(type)` + `UuidIdGenerator`. |
| **Guard** | `backend/app/domains/shared/guard.py` | Static validation: `against_null`, `against_empty`, `against_negative`, `against_zero_or_negative`, `against_null_or_empty`, `against`, `against_invariant`. |
| **DomainEventDispatcher** | `backend/app/application/domain_event_dispatcher.py` | Commit → pull events → publish orchestration. |
| **UnauthorizedOperation** | `backend/app/domains/shared/exceptions.py` | Domain error **defined but currently unused** — IAM is the first consumer. |

### 3.3 Actor / Current-User Usage in the Application & Domain Layers

| Surface | Inventory |
|---|---|
| **SK-004B handler injection** | `backend/app/application/finance/handlers.py` — 7 finance handlers accept `current_user: ICurrentUser = _ANONYMOUS_USER`; `_actor()` resolves `received_by`, `recorded_by`, `authorized_by`, `audited_by`, `reconciled_by` — explicit command value wins, else derived from identity, anonymous → `""`. |
| **Legacy actor fields** | `created_by`, `updated_by`, `authorized_by`, `audited_by` exist as `str` across legacy entities (per SK-006 blueprint, lines 21–62). Finance `issue_refund()` / `apply_discount()` / `transfer_credit()` enforce **non-empty `authorized_by`** — migration MUST preserve the non-empty check. |
| **Person entity** | `Person` is a domain **entity owned by Admission BC** (Core Domain, frozen by ADR-021) — NOT owned by IAM. |

### 3.4 Audit Findings Summary

1. There is **no modern IAM/Identity domain** — only legacy CRUD auth (models + security + two dependency files).
2. There is **no auth session / refresh-token persistence** — JWT-only stateless auth today; revocation impossible.
3. Two **duplicated** `get_current_user` dependencies must collapse into one.
4. `ICurrentUser` / `InfrastructureCurrentUser` / DI plumbing exist (SK-004 / SK-004B) and are **ready to replace** the legacy auth dependencies.
5. `AuditInfo` with `UserId`-typed actor fields exists (SK-006) — legacy `str` actor fields migrate toward it.
6. The frozen Shared Kernel has **no** `SessionId`, `RoleAssignmentId`, `CredentialId`, or `RefreshTokenId` — IAM must define these locally (ADR-025) rather than extend the kernel.
7. Person is owned by Admission BC — IAM references `PersonId`, never duplicates Person.
8. Pre-existing `AUTH-001` discovery specs provide validated business rules, events, policies, stakeholders, glossary, and open questions — the blueprint resolves their OPEN decisions (D1–D5, Q1–Q12).

---

## 4. Domain Analysis — Aggregate Determination

### 4.1 Classification Table

| Candidate | Determination | Rationale |
|---|---|---|
| **User** | **Aggregate Root** | Core identity aggregate. Owns credentials and profile fields; enforces lifecycle state machine (BR-ID-006); uniqueness within tenant (BR-ID-002). |
| **Person** | **External reference** (owned by Admission BC — frozen) | Person is a Core Domain entity owned by Admission (ADR-021). IAM holds only `person_id: PersonId \| None` to support multi-identity (BR-ID-009/010). No IAM Person aggregate, no duplication. |
| **Role** | **Aggregate Root** | Owns `RolePermission` child entities (`PermissionCode` set); enforces unique name within school (BR-ROLE-01), system-role protection (BR-ROLE-02), school scoping (BR-AUTHZ-06). |
| **Permission** | **Value Object (`PermissionCode`)** | Static system-defined catalog (`module.action[.resource][.scope]`). No independent lifecycle, no user-editable state → catalog is configuration, not an aggregate. |
| **RoleAssignment** | **Aggregate Root** | Own lifecycle (assign/revoke/delegate/expire — BR-AUTHZ-09/10); hottest authorization read path ("who has role X"); separate aggregate avoids User write contention and enables independent optimistic locking. |
| **Session** | **Aggregate Root** (optional-but-recommended) | Persists refresh-token sessions for revocation/rotation (Q4/A4 resolution); owns `issued_at`, `expires_at`, `revoked_at`, device/IP metadata, idle tracking (BR-AUTH-10/11/12). |
| **Credential** | **Entity (owned by User)** | `PasswordHash` + `password_changed_at` + `failed_attempts` + `locked_until` (+ password history for BR-AUTH-05). Lifetime tied to User; not independently addressable. |

### 4.2 Aggregates Summary

```
Identity BC (Platform Domain) — owned aggregates
├── User            (Aggregate Root, AggregateRoot[UserId])
│   ├── Credential  (Entity)             — password hash, expiry, lockout state, history
│   ├── DisplayName / EmailAddress / ... (Value Objects)
│   └── AuditInfo   (Value Object)       — created_by/updated_by: UserId
├── Role            (Aggregate Root, AggregateRoot[RoleId])
│   └── RolePermission (Entity)          — set of PermissionCode
├── RoleAssignment  (Aggregate Root, AggregateRoot[RoleAssignmentId])
│   └── (references UserId + RoleId + tenant scope + optional expiry/delegation)
└── Session         (Aggregate Root, AggregateRoot[SessionId])
    └── RefreshTokenId (Value Object)    — opaque refresh token (stored hashed)

External references (no IAM ownership)
└── Person          → person_id: PersonId   (owned by Admission BC, ADR-021)
```

---

## 5. Relationships & Ownership Boundaries

```
                    OWNERSHIP BOUNDARIES
  ┌──────────────────────────────────────────────────────────────┐
  │                  Identity BC (IAM — Platform)                │
  │                                                              │
  │   User 1 ──── * RoleAssignment ──── 1 Role 1 ──── * PermissionCode
  │    │                          │        (RolePermission)
  │    │                          │
  │    │                          └─ * (a User holds many assignments;
  │    │                               a Role has many assignees)
  │    │
  │    ├──── 1 ──── * Credential        (owned entities)
  │    └──── 1 ──── * Session           (refresh-token sessions)
  │                 └── 1 ──── 1 RefreshTokenId (VO)
  │    │
  │    └──── person_id: PersonId ──────────────┐
  └────────────────────────────────────────────│──────────────────┘
                                               ▼
             Admission BC (Core Domain, FROZEN — ADR-021)
                     Person 1 ───── 1 PersonProfile
```

| Relationship | Cardinality | Ownership | Notes |
|---|---|---|---|
| Person ↔ User | 1 ─ 0..* | Person: Admission BC; User: IAM | BR-ID-009: one person, many users across schools. Referenced by `PersonId` only. |
| User ↔ RoleAssignment | 1 ─ 0..* | IAM | Role assignments are child-like but a separate aggregate (Section 4.1). |
| RoleAssignment ↔ Role | * ─ 1 | IAM | Assignment references `RoleId`; role definition shared across assignees. |
| Role ↔ PermissionCode | 1 ─ * | IAM | Via `RolePermission` child entities; union → effective permissions (BR-AUTHZ-02). |
| User ↔ Credential | 1 ─ 0..* | IAM | Multiple credentials support future auth methods (MFA/SSO v1.1); one primary password credential. |
| User ↔ Session | 1 ─ 0..* | IAM | Concurrent sessions limited by policy (BR-AUTH-10). |
| User ↔ AuditInfo | 1 ─ 1 | IAM | `created_by`/`updated_by` typed `UserId` (SK-006). |

**Ownership boundary rules** (from AUTH_CONTEXT_BOUNDARY, retained):
- IAM BC must NOT import from any other domain BC.
- Other BCs must NOT access IAM tables — only IAM queries/events.
- Other BCs consume IAM events via ACL.
- IAM must be available for every authenticated request; authorization checks < 10 ms cacheable.

---

## 6. Value Objects

| Value Object | Type | Validation / Semantics | Audit Evidence |
|---|---|---|---|
| `EmailAddress` | VO (frozen) | Valid email; **unique within tenant** (BR-ID-002); primary login identifier (A1). Replaces legacy `email` string. | `users.email` unique col; `get_by_email`/`get_active_by_email`. |
| `Username` | VO (frozen, optional) | Non-empty, guarded (Guard.against_empty); reserved for CLI/system accounts. Legacy has none — additive. | — |
| `PasswordHash` | VO (frozen) | Opaque; algorithm-tagged string (e.g., `argon2id$...`); **never** constructed from plaintext in domain; `Guard.against_null_or_empty`. | `users.password_hash`; `security.py` pwdlib. |
| `PermissionCode` | VO (frozen) | Format `module.action[.resource][.scope]` (BR-AUTHZ-03); dot-separated; validated segments. Replaces `permissions.name`. | `permissions.name` unique; `require_permission`. |
| `RoleName` | VO (frozen) | Unique within school (BR-ROLE-01); guarded. Replaces `roles.name`. | `roles.name` unique. |
| `DisplayName` | VO (frozen) | Human display string (first+last); used by other BCs for UI (GetUserProfile). | `users.first_name`/`last_name`. |
| `AuthenticationMethod` | VO (frozen enum-like) | `PASSWORD`, `REFRESH`, `SYSTEM`, `CLI`; extensible for `SSO`, `OAUTH2`, `OIDC`, `MFA` (v1.1). | `UserLoggedIn.auth_method` (AUTH_EVENT_STORMING). |
| `LoginProvider` | VO (frozen, v1.1) | External provider name (`GOOGLE`, `AZURE_AD`, `LOCAL`, `SYSTEM`); enables future SSO/OIDC. | AUTH_OPEN_QUESTIONS D3. |
| `SessionId` | **IAM-local ID** (VO over UUID) | Identity of the Session aggregate. **Not** a Shared Kernel type (ADR-025). | No legacy equivalent. |
| `RefreshTokenId` | **IAM-local ID** (VO over UUID) | Identity of a stored (hashed) refresh token; enables revocation/rotation. | No legacy equivalent (JWT refresh is stateless today). |
| `RoleAssignmentId` | **IAM-local ID** (VO over UUID) | Identity of the RoleAssignment aggregate. | No legacy equivalent. |
| `CredentialId` | **IAM-local ID** (VO over UUID) | Identity of a Credential entity. | No legacy equivalent. |

> **Note on IAM-local IDs:** ADR-025 freezes the Shared Kernel public API. Adding `SessionId`, `RoleAssignmentId`, `CredentialId`, `RefreshTokenId` to `app/domains/shared/identifier.py` would be a public export change requiring the 5-condition gate. These IDs are therefore defined **inside the Identity BC** as local value objects wrapping a UUID (with the same equality/hash/str contract as `Identifier[T]`), not exported from the kernel. The frozen kernel IDs `UserId`, `PersonId`, `RoleId`, `PermissionId` are reused directly.

---

## 7. Domain Events

All extend `DomainEvent` (Shared Kernel) and carry `entity_id`, `occurred_at` metadata (per ADR-022-N6).

| Event | Trigger | Consumers | Audit Evidence |
|---|---|---|---|
| `UserCreated` | Registration/provisioning | Notifications (future), AuditLog | AUTH_EVENT_STORMING |
| `UserVerified` | Email/phone verification | Notifications | AUTH_EVENT_STORMING |
| `UserActivated` | Account enabled | Notifications, AuditLog | AUTH_EVENT_STORMING |
| `UserDisabled` (≡ `UserSuspended`) | Admin suspension | All BCs (invalidate authz cache) | AUTH_EVENT_STORMING (`UserSuspended`) |
| `UserReactivated` | Admin restores account | Notifications | AUTH_EVENT_STORMING |
| `UserLocked` / `UserUnlocked` | Auto-lock / manual unlock | Notifications, AuditLog | AUTH_EVENT_STORMING |
| `UserTerminated` | Permanent deletion | All BCs (GDPR cleanup) | AUTH_EVENT_STORMING |
| `PasswordChanged` | User changes password | Notifications (security alert), AuditLog | AUTH_EVENT_STORMING |
| `PasswordReset` | Reset flow completes | Notifications | AUTH_EVENT_STORMING |
| `PasswordPolicyBreached` | Expiry/lockout policy triggers | AuditLog | BR-AUTH-02/06 |
| `RoleAssigned` / `RoleRevoked` | Assignment changes | AuditLog; (future) permissions cache invalidation | AUTH_EVENT_STORMING |
| `PermissionGranted` / `PermissionRevoked` | Direct permission override | AuditLog | AUTH_EVENT_STORMING (permission-based overrides) |
| `TemporaryRoleExpired` | Auto-expiry | AuditLog | BR-AUTHZ-09, AUTH_EVENT_STORMING |
| `DelegatedRoleAssigned` / `DelegatedRoleRevoked` | Role delegation | AuditLog | BR-AUTHZ-10, AUTH_EVENT_STORMING |
| `UserLoggedIn` | Successful authentication | AuditLog | AUTH_EVENT_STORMING |
| `UserLoggedOut` | Logout | AuditLog | AUTH_EVENT_STORMING |
| `SessionExpired` | TTL reached | AuditLog | AUTH_EVENT_STORMING |
| `SessionRevoked` | Force logout | AuditLog | AUTH_EVENT_STORMING |
| `LoginFailed` | Failed attempt | AuditLog | AUTH_EVENT_STORMING |
| `BruteForceDetected` | Rate-limit breach | AuditLog, Sys Admin | AUTH_EVENT_STORMING |

---

## 8. Repository Interfaces

**Convention (SK-008):** every IAM repository ABC extends `Repository["T"]` + `IReadRepository[T, IdT]` and declares `get_by_id` / `exists_by_id`. New in-memory and SQLAlchemy implementations follow the existing 13-repository pattern.

| Interface | Required methods (audit-justified) | Audit justification |
|---|---|---|
| `IUserRepository` | `get_by_id`, `exists_by_id`, `get_by_email(email)`, `get_active_by_email(email)`, `exists_email(email, tenant)`, `list_by_school(tenant)`, `find_by_person_id(person_id)`, `save(user)` | `user_repository.py`: get_by_id, get_by_email, get_active_by_email, exists_email, list_by_school. `find_by_person_id` ← BR-ID-009/010 (multi-identity). |
| `IRoleRepository` | `get_by_id`, `exists_by_id`, `get_by_name(name, tenant)`, `list_by_school(tenant)`, `save(role)` | Legacy Role name unique + school scoping (BR-ROLE-01, BR-AUTHZ-06). |
| `IRoleAssignmentRepository` | `get_by_id`, `exists_by_id`, `list_by_user(user_id)`, `list_by_role(role_id)`, `list_active_by_user(user_id)`, `list_expired(now)`, `save(assignment)` | `get_with_roles` joinedload (authz reads); `list_expired` ← BR-AUTHZ-09 (TemporaryRoleExpiryPolicy). |
| `ISessionRepository` | `get_by_id`, `exists_by_id`, `get_by_refresh_token_id(token_id)`, `list_active_by_user(user_id)`, `revoke(id, at)`, `save(session)` | Revocation (Q4/A4); BR-AUTH-10/11/12; Logout/RevokeSession commands. |
| `IPermissionRepository` | **Not created** | Permission is a `PermissionCode` VO (static catalog). Catalog lookup is a read-model/configuration query, not a domain repository. |
| `IPersonRepository` | **Not created** | Person owned by Admission BC (ADR-021). IAM consumes Admission read model / events via `PersonId`; no IAM repository. |

**Deliberately omitted** (audit shows no caller, no rule, no legacy equivalent): password-reset-token repository (tokens are short-lived, policy-owned), MFA repository (v1.1), brute-force/rate-limit store (infrastructure concern, not domain aggregate), direct permission repository (see above).

---

## 9. Application Layer

### 9.1 Commands

| Command | Handler | Events |
|---|---|---|
| `RegisterUser` | `RegisterUserHandler` | `UserCreated` |
| `VerifyUser` | `VerifyUserHandler` | `UserVerified` |
| `ActivateUser` | `ActivateUserHandler` | `UserActivated` |
| `SuspendUser` | `SuspendUserHandler` | `UserDisabled` |
| `ReactivateUser` | `ReactivateUserHandler` | `UserReactivated` |
| `TerminateUser` | `TerminateUserHandler` | `UserTerminated` |
| `LockUser` (auto) | `LockUserHandler` | `UserLocked` |
| `UnlockUser` | `UnlockUserHandler` | `UserUnlocked` |
| `ChangePassword` | `ChangePasswordHandler` | `PasswordChanged` |
| `ResetPassword` | `ResetPasswordHandler` | `PasswordReset` |
| `AuthenticateUser` (service) | `AuthenticateUserService` | `UserLoggedIn` / `LoginFailed` |
| `Logout` | `LogoutHandler` | `UserLoggedOut` |
| `RevokeSession` | `RevokeSessionHandler` | `SessionRevoked` |
| `AssignRole` | `AssignRoleHandler` | `RoleAssigned` |
| `RevokeRole` | `RevokeRoleHandler` | `RoleRevoked` |
| `DelegateRole` | `DelegateRoleHandler` | `DelegatedRoleAssigned` |
| `CreateRole` / `UpdateRole` / `DeleteRole` | Role handlers | (audit events) |
| `GrantPermission` / `RevokePermission` | Permission handlers (direct overrides) | `PermissionGranted` / `PermissionRevoked` |

### 9.2 Queries

| Query | Purpose | Evidence |
|---|---|---|
| `GetUserPermissions` | Effective permission set for a principal | AUTH_CONTEXT_BOUNDARY; authz read hot path |
| `CheckPermission` | Module+Action+Resource+Scope evaluation | BR-AUTHZ-03/04 |
| `ValidateSession` | Session/token validation for other BCs | AUTH_CONTEXT_BOUNDARY |
| `GetUserProfile` | Display info for other BCs | AUTH_CONTEXT_BOUNDARY |
| `ListUsersByRole` | Admin user management | AUTH_CONTEXT_BOUNDARY |

### 9.3 Policies

| Policy | Trigger | Action | Evidence |
|---|---|---|---|
| `AccountLockoutPolicy` | failed attempts > N | raise `LockUser`; `locked_until = now + M min` | BR-AUTH-02 |
| `PasswordExpiryPolicy` | password age > D days | require change on next login | BR-AUTH-06 |
| `PasswordComplexityPolicy` | create/change | enforce min length + char classes | BR-AUTH-07 |
| `PasswordReusePolicy` | change | reject last K passwords | BR-AUTH-05 |
| `TemporaryRoleExpiryPolicy` | assignment age > duration | raise `TemporaryRoleExpired` | BR-AUTHZ-09 |
| `DelegationPolicy` | delegator role changes | revoke delegated assignments | BR-AUTHZ-10 |
| `SessionTimeoutPolicy` | idle > M min | raise `SessionExpired` | BR-AUTH-11 |
| `SessionLifetimePolicy` | age > L hours | raise `SessionExpired` | BR-AUTH-12 |
| `BruteForcePolicy` | rate-limit breach | raise `BruteForceDetected` | BR-AUTH-13 |
| `AuditLogPolicy` | any identity event | append to audit log | BR-AUDIT-01/02 |

### 9.4 Authorization Services

| Service | Responsibility | Evidence |
|---|---|---|
| `PermissionEvaluator` | Effective permissions = **union** of all role permissions (+ direct grants) | BR-AUTHZ-02/05 |
| `AuthorizationService` | Evaluate `Module + Action + Resource + Scope`; **AND** logic for multi-permission requirements; school-scope enforcement | BR-AUTHZ-03/04/06 |
| `SuperAdminBypass` | Super-admin role spans all schools, bypasses checks | BR-AUTHZ-07 |
| `RoleInheritanceResolver` (v1.1) | Inherited role permissions | BR-AUTHZ-08 |
| `CurrentUserFactory` | Build `ICurrentUser` from `InfrastructureCurrentUser` / claims | SK-004B; legacy `get_current_user` replacement |

---

## 10. Authentication Architecture

**Principle:** authentication *mechanism* lives **outside the Domain** (infrastructure/API). The Domain owns identity state and lifecycle; infrastructure owns password hashing, JWT signing, and (future) external provider flows.

### 10.1 Mechanisms (v1.0)

| Mechanism | Support | Where |
|---|---|---|
| Username/password | **v1.0** (email + password) | `AuthenticateUserService` (app) + `PasswordVerifier` (infra, pwdlib) |
| JWT access token | **v1.0** (stateless, HS256, 30 min) | `JwtTokenService` (infra) — reuses `app/core/security.py` patterns |
| Refresh token | **v1.0** (opaque, stored **hashed** in Session aggregate, 7 days, rotation) | `ISessionRepository` + `JwtTokenService` |
| CLI | **v1.0** (system/service account) | `InfrastructureCurrentUser.from_claims`; `Username` VO; `SYSTEM` auth method |
| System account | **v1.0** | `SystemIdentity` (Shared Kernel) |
| SSO | v1.1 | `LoginProvider` VO |
| OAuth2 / OIDC | v1.1 | `LoginProvider` + `AuthenticationMethod` |
| MFA / TOTP | v1.1 | Deferred (AUTH_CONTEXT_BOUNDARY) |

### 10.2 Authentication Flow (v1.0)

```
 Client                     API (infra)               Application                   Domain
   │   POST /auth/login        │                          │                          │
   │──────────────────────────►│  AuthenticateUserService │                          │
   │                           │─────────────────────────►│  User.load(email)        │
   │                           │                          │─────────────────────────►│
   │                           │                          │  state check (BR-ID-007) │◄─ locked/suspended/pending → reject
   │                           │                          │  PasswordVerifier.verify │  (infra, outside domain)
   │                           │                          │  (match?)                │
   │                           │                          │  User.record_login(now)  │  on success
   │                           │                          │  User.record_failed(now) │  on failure (lockout policy)
   │                           │  Session.create           │  (new Session aggregate)│
   │                           │  JwtTokenService.issue    │                          │
   │  access + refresh ◄───────│                          │                          │
```

- **Domain invariants** (enforced inside User aggregate): locked/suspended/terminated/pending cannot authenticate (BR-ID-006/007); failed-attempt counters and lockout (`locked_until`) updated on failure; `password_changed_at` tracked for expiry (BR-AUTH-06).
- **Infrastructure**: password hashing (pwdlib `argon2id` recommended — D4 resolution), JWT sign/verify (HS256), token type checks, refresh-token hashing before storage.
- **Revocation**: refresh tokens are stored (hashed) in the Session aggregate → `RevokeSession` / `Logout` / `SessionExpired` are enforceable (resolves A4 token-revocation gap).

---

## 11. Authorization Architecture

**Model:** Hybrid — **RBAC + permission-based + policy-based + resource (scope) authorization**, ABAC-ready.

| Mechanism | v1.0 | Design |
|---|---|---|
| **RBAC** | ✓ | Roles → permissions; school-scoped roles (BR-AUTHZ-06); system roles protected (BR-ROLE-02); super-admin global bypass (BR-AUTHZ-07). |
| **Permission-based** | ✓ | `PermissionCode` (`module.action[.resource][.scope]`); direct grants on User (PermissionGranted/Revoked) in addition to role grants. |
| **Policy-based** | ✓ | `AuthorizationService` AND-logic for multi-permission requirements (BR-AUTHZ-04). |
| **Resource authorization** | ✓ | Scope dimension: tenant (school) scoping; resource-specific checks (e.g., "own records only"). |
| **ABAC compatibility** | v1.1 | Attribute-based rules mapped onto the same `Resource + Scope` evaluation point; `AuthenticationMethod`/attributes carried in the authorization context. |

### 11.1 Evaluation Pipeline

```
AuthorizationService.evaluate(principal: ICurrentUser, requirement: ResourceAction):
  1. super_admin?                              → ALLOW          (BR-AUTHZ-07)
  2. effective = union(role.permissions)       → PermissionEvaluator (BR-AUTHZ-02/05)
                  + direct grants
  3. requirement.parts ⊆ effective?            → Module+Action match (BR-AUTHZ-03)
  4. scope check (tenant/resource) matches?    → ALLOW / DENY   (BR-AUTHZ-06)
  5. all requirements satisfied (AND)?         → ALLOW          (BR-AUTHZ-04)
```

- `ICurrentUser` (Shared Kernel, SK-004) is the carrier: `permissions: frozenset[str]`, `roles: frozenset[RoleId]`, `tenant_id`. `has_permission`/`has_role` reuse.
- Authz checks are cacheable (< 10 ms constraint) — the effective-permission snapshot feeds `InfrastructureCurrentUser.from_claims`.
- Domain authorization failures raise the existing (currently unused) `UnauthorizedOperation` domain error.

---

## 12. Shared Kernel Usage (Reuse Matrix)

| Shared Kernel Component | IAM Usage | Duplication risk | Gate |
|---|---|---|---|
| `Identifier[T]` + `UserId`/`PersonId`/`RoleId`/`PermissionId` | Aggregate identity + cross-BC references | IAM-local IDs defined **inside** the BC, not in the kernel | ADR-025 — no kernel export changes |
| `ICurrentUser` (+ `AnonymousIdentity`, `SystemIdentity`) | Current-principal contract; `has_permission`/`has_role` | None — reused directly | SK-004 |
| `InfrastructureCurrentUser` + `from_claims` | Claims → typed identity at the API boundary; replaces legacy `get_current_user` | None — reused directly | SK-004B |
| `AuditInfo` | `created_by`/`updated_by` (`UserId`) on User/Role/RoleAssignment/Session | Legacy `str` actor fields migrate to it | SK-006 |
| `ConcurrencyToken` | Optimistic locking on User, Role, RoleAssignment, Session | None | SK-005 |
| `IReadRepository` | All 4 IAM repository ABCs extend it | None | SK-008 |
| `IIdGenerator` (`UuidIdGenerator`) | ID generation for IAM aggregates/VOs | None | SK-007 |
| `Guard` | All VO/aggregate input validation | None | SK-002 |
| `DomainEventDispatcher` | Commit → publish all IAM events; AuditLogPolicy consumer | None | SK-001 |
| `UnauthorizedOperation` | Authorization failures in domain | First real consumer (currently unused) | Shared kernel exceptions |

**No duplication:** the blueprint reuses all 8 frozen components; IAM introduces no new kernel types, no kernel interface changes, and no framework imports in `app/domains/identity/` (enforced by the existing 431-scan framework-independence test — one scan per `app/domains/` module).

---

## 13. Architectural Decisions (Decision Log)

| # | Decision | Resolution | Rejected Alternatives |
|---|---|---|---|
| **D1** | Person ownership | Person stays in **Admission BC** (frozen). IAM references `PersonId` only. | IAM-owned Person aggregate (duplicates Core Domain aggregate, violates ADR-021). |
| **D2** | RoleAssignment model | **Separate aggregate** (`RoleAssignmentId`). | Child entity inside User (write contention; hot authz reads; delegation/expiry lifecycle). |
| **D3** | Permission model | **Value Object `PermissionCode`**; system-defined catalog (configuration). | Permission aggregate (static catalog, no lifecycle, over-engineering). |
| **D4** | Session model | **Session aggregate** storing hashed refresh tokens (rotation/revocation). | Pure stateless JWT (no revocation — A4 risk); OAuth2 as primary token (deferred v1.1). |
| **D5** | Credential model | **Entity owned by User** (password hash, history, lockout state). | Separate Credential aggregate (splits atomic auth state). |
| **D6** | New ID types | IAM-local VOs (`SessionId`, `RoleAssignmentId`, `CredentialId`, `RefreshTokenId`) inside `app/domains/identity/`. | Adding them to the frozen Shared Kernel (ADR-025 5-condition gate). |
| **D7** | Token format / password storage | JWT (HS256) access + opaque hashed refresh; pwdlib **Argon2id** for passwords (D4 Q from AUTH spec). | bcrypt/passlib re-introduction; custom signed tokens. |
| **D8** | Multi-tenancy & role scoping | School = tenant (A2); roles school-scoped (BR-AUTHZ-06); `super_admin` global (BR-AUTHZ-07). Cross-school identity via `PersonId`. | Global role definitions (Q3) — rejected; discovery assumptions already validated. |
| **D9** | Audit storage | Append-only DB table fed by `DomainEventDispatcher` (`AuditLogPolicy`); 365-day retention (BR-AUDIT-05). | External event store/ELK (v1.1 candidate). |
| **D10** | Login identifier | Email primary within tenant (A1, BR-ID-002); `Username` for CLI/system accounts. | Global email uniqueness (breaks cross-school identity). |
| **D11** | Duplicate auth deps | Collapse both `get_current_user` (core + dependencies) into `provide_current_user(claims)` + `CompositionRoot`. | Keeping two parallel dependency chains (audit finding 4). |
| **D12** | Access-token strategy | Short-lived stateless access tokens (30 min) + revocable refresh sessions; no access-token blacklist in v1.0. | Blacklist-based revocation (per-request DB write on hot path). |

---

## 14. Lifecycle Diagrams

### 14.1 User Lifecycle (BR-ID-006)

```
          RegisterUser
          ──────────► PENDING ──VerifyUser──► ACTIVE ──SuspendUser──► SUSPENDED
                        │                      │  │                      │
                        │                      │  │──LockUser(auto)──► LOCKED
                        │                      │  │                      │
                        │                      │  └──UnlockUser──────────┘
                        │                      │
                        │                      └──TerminateUser──► TERMINATED ──(anonymize after GDPR grace, BR-ID-008)
                        └──(expiry policy)─────┘
```

### 14.2 Session Lifecycle

```
  AuthenticateUser ──► ACTIVE ──Logout/RevokeSession──► REVOKED
                          │
                          ├── idle > M (SessionTimeoutPolicy) ──► EXPIRED
                          └── age > L (SessionLifetimePolicy) ──► EXPIRED
```

### 14.3 Role Lifecycle

```
  CreateRole ──► ACTIVE ──(system role)──► NEVER DELETED (BR-ROLE-02)
                  │
                  └── UpdateRole (rename prohibited if assigned; permission set evolves)
                  └── DeleteRole (only if no active assignments; non-system)
```

### 14.4 Credential Lifecycle

```
  Set (RegisterUser/ResetPassword) ──► CURRENT ──PasswordChanged──► CURRENT (previous → HISTORY, last K retained, BR-AUTH-05)
                                          │
                                          ├── age > D (PasswordExpiryPolicy) ──► REQUIRES_CHANGE
                                          ├── attempts ≥ N (AccountLockoutPolicy) ──► LOCKED (until M min)
                                          └── UserTerminated ──► DESTROYED
```

### 14.5 Permission Lifecycle

```
  Catalog definition (system/config) ──► SEEDED ──► referenced by Role/RolePermission ──► deprecated (never deleted, audit continuity)
```

---

## 15. Architecture Diagrams

### 15.1 Context (Platform Domain)

```
                        ┌──────────────────────────────────────────┐
                        │            Identity BC (IAM)             │
                        │  User · Role · RoleAssignment · Session  │
                        │  PermissionCode (VO catalog)             │
                        └───────▲───────────────────▲──────────────┘
                                │ events            │ queries
            UserRegistered      │                   │ GetUserPermissions
            UserDisabled        │                   │ ValidateSession
            UserTerminated      │                   │ GetUserProfile
            PasswordChanged     │                   │ ListUsersByRole
            RoleAssigned ...    │                   │
                        ┌───────┴───────────────────┴──────────────┐
                        │   All Other BCs (Core Domain + future)   │
                        │  Program · Admission · Group · Enrollment│
                        │  Assessment · Teaching · Attendance · Fin│
                        └──────────────────────────────────────────┘
```

### 15.2 Layered Architecture

```
┌────────────────────────────────────────────────────────────────┐
│ API / CompositionRoot (infrastructure/API)                     │
│   JwtTokenService · PasswordVerifier · InfrastructureCurrentUser│
│   from_claims() · provide_current_user(claims) · oauth2_scheme │
├────────────────────────────────────────────────────────────────┤
│ Application (CQRS)                                             │
│   Commands · Queries · Handlers · Policies · AuthorizationService│
│   PermissionEvaluator · AuthenticateUserService                │
├────────────────────────────────────────────────────────────────┤
│ Domain (app/domains/identity — framework-independent)          │
│   User · Role · RoleAssignment · Session (aggregates)          │
│   Credential · RolePermission (entities) · VOs                 │
│   Domain events · Policies                                     │
├────────────────────────────────────────────────────────────────┤
│ Shared Kernel (frozen — reused, never modified)                │
│   Identifier[T] · ICurrentUser · AuditInfo · ConcurrencyToken  │
│   IReadRepository · IIdGenerator · Guard · DomainEventDispatcher│
└────────────────────────────────────────────────────────────────┘
```

---

## 16. Migration Strategy

Phased, zero-downtime (pattern from AUTH_CONTEXT_BOUNDARY + SK blueprints). Existing legacy auth remains operational until its replacement is certified.

| Phase | Task | Scope | Exit |
|---|---|---|---|
| **ID-002** | Identity BC Domain Layer | Aggregates, entities, VOs, events, policies (`app/domains/identity/`) — no API | Domain tests green |
| **ID-003** | Application Layer | Commands/queries/handlers/services/policies (`app/application/identity/`) | App tests green |
| **ID-004** | Infrastructure Layer | SQLAlchemy tables/mappers/repos; `JwtTokenService`, `PasswordVerifier` (reuse/refactor `app/core/security.py`); session persistence | Infra tests green |
| **ID-005** | API + auth replacement | `/auth/*` routes; `get_current_user` → `provide_current_user(claims)`; retire both legacy deps; actor fields → `AuditInfo`/`UserId` | API tests green; legacy deps deprecated |
| **ID-006** | Legacy removal | Delete `app/models/user.py`, `role.py`, `permission.py`, `user_role.py`, `role_permission.py`, `app/core/security.py` usage, `app/core/dependencies.py`, `app/dependencies/auth.py`; update `require_permission` consumers to `AuthorizationService` | Full regression green; legacy gone |
| **Cross-cutting** | ADR + Review + Certification | ADR-026 (Identity BC) via 8-step process; architectural review; certification report | ID-001 → ID-006 certified |

**Backward-compatibility obligations (audit-verified):**
- Finance `authorized_by` non-empty semantics preserved during `str` → `UserId` migration (SK-006 risk table).
- `require_permission("module.action")` call sites migrate to `PermissionCode` + `AuthorizationService` with equivalent semantics.
- Token format stays JWT HS256 with the same issuer/audience claims → existing issued tokens remain verifiable through the transition.

---

## 17. Risks

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| R1 | **ADR-021** — Person owned by frozen Admission BC | IAM must not duplicate Person; drift risk | Reference `PersonId` only; consume Admission read model/events |
| R2 | **ADR-025** — Shared Kernel frozen | Cannot add ID types/interfaces | IAM-local VOs; framework-independence scans enforce no kernel edit |
| R3 | Duplicate legacy auth deps | Route/dependency drift | Single `provide_current_user` path (D11); deprecation in ID-005 |
| R4 | Finance `authorized_by` non-empty semantics | Behavior regression on UserId migration | Preserve non-empty check in handlers (SK-006 risk table) |
| R5 | Refresh-token revocation gap (current JWT-only) | Stolen tokens unrecoverable | Session aggregate + hashed refresh rotation (D4) |
| R6 | Multi-tenant email uniqueness | Cross-school identity collision | Unique `(school_id, email)`; PersonId link (BR-ID-002/009) |
| R7 | GDPR / audit compliance | Terminated-user data; 365-day retention | BR-ID-008 anonymization; append-only audit (BR-AUDIT-03/05) |
| R8 | Authz performance (< 10 ms) | Hot-path latency | Effective-permission snapshot in `ICurrentUser`; caching (permission cache v1.1) |
| R9 | Security: brute force, lockout, rate limiting | Account takeover | Policies at API/infra boundary (BR-AUTH-02/13) |
| R10 | Legacy `app/models` import-order failures (pre-existing) | CI noise during migration | IAM ships independently; legacy errors remain pre-existing and untangled |
| R11 | JWT secret rotation / algorithm downgrade | Token forgery | Config hardening; issuer/audience verified; type check on decode |
| R12 | Scope creep into v1.1 features | Delay | SSO/OAuth/MFA/ABAC/LDAP explicitly out of v1.0 (AUTH_CONTEXT_BOUNDARY) |

---

## 18. Rejected Alternatives

| Alternative | Why rejected |
|---|---|
| IAM-owned `Person` aggregate | Duplicates Admission BC aggregate (ADR-021 frozen Core Domain); violates single-owner principle. |
| `RoleAssignment` as child entity of `User` | Write contention on User; authorization read hot path would traverse the aggregate; temporary/delegated role lifecycle (BR-AUTHZ-09/10) needs its own transaction boundary. |
| `Permission` as aggregate | Static system catalog; no independent lifecycle; adds persistence/query cost with zero behavioral gain. |
| Pure stateless JWT (no Session aggregate) | No revocation — refresh tokens would be un-revocable; fails BR-AUTH-11/12 and Logout/RevokeSession. |
| OAuth2 as primary v1.0 token mechanism | External-provider protocol complexity deferred to v1.1; JWT+refresh satisfies v1.0 needs. |
| Adding `SessionId`/`RoleAssignmentId`/`CredentialId`/`RefreshTokenId` to the Shared Kernel | Public export change on a frozen kernel — violates ADR-025 (5-condition gate). |
| RBAC-only authorization (no permission-based/policy layer) | Discovery confirmed hybrid model; `require_permission("module.action")` already permission-based; ABAC-ready scope needed. |
| bcrypt / passlib for password hashing | Current stack is pwdlib `recommended()` (Argon2id) — modern, audited; no change needed (D7). |
| Access-token blacklist for revocation | Per-request DB write on the hot path; refresh-session revocation is sufficient for v1.0 (D12). |

---

## 19. Quality Gates

| Gate | Status |
|---|---|
| **DDD** | Aggregates, entities, VOs, domain events, policies, repositories, domain services — each candidate explicitly classified (Section 4.1). |
| **Clean Architecture** | Domain has no framework imports; auth mechanisms (JWT, hashing) live in infrastructure/API. |
| **SOLID / ISP / DIP** | Four repository ABCs, each minimal; IAM depends on Shared Kernel abstractions, DI supplies concretes. |
| **CQRS** | Commands and queries separated in the application layer (Section 9). |
| **Framework Independence** | `app/domains/identity/` enforced free of fastapi/jose/starlette/contextvars/sqlalchemy/flask (existing 431-scan test pattern). |
| **Shared Kernel reuse** | All 8 frozen components reused; zero kernel modifications (Section 12). |
| **Backward compatibility** | Phased migration; legacy auth operational until certified replacement; finance actor semantics preserved. |
| **Repository-first** | Every repository method traceable to an audit finding (Section 8). |

---

## 20. Success Criteria

| Criterion | Status |
|---|---|
| Repository audit completed | ✓ Section 3 (full inventory, legacy + modern + actor usage) |
| Aggregate boundaries defined | ✓ Section 4 (User, Role, RoleAssignment, Session + external Person) |
| Repository interfaces identified | ✓ Section 8 (4 ABCs, audit-justified methods only) |
| Authentication architecture documented | ✓ Section 10 (password/JWT/refresh/CLI/system + SSO/OAuth roadmap) |
| Authorization architecture documented | ✓ Section 11 (hybrid RBAC + permission + policy + scope, ABAC-ready) |
| Shared Kernel reuse verified | ✓ Section 12 (reuse matrix, zero duplication, no kernel edits) |
| Risks documented | ✓ Section 17 (R1–R12) |
| Migration strategy defined | ✓ Section 16 (ID-002 → ID-006 phased, zero-downtime) |

---

## 21. Status

**ID-001 — BLUEPRINT READY FOR REVIEW**

Next steps (governance lifecycle, GOV-004):
1. **ADR-026** — Identity BC Architecture Decision Record (per ADR-025 8-step process).
2. **Architecture Review** of this blueprint.
3. On approval → **ID-002** (Identity BC Domain Layer) implementation.

No implementation, no code changes were performed during this sprint.
