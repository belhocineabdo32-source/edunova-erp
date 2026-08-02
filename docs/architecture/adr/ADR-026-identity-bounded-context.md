# ADR-026 — Identity Bounded Context

**Status:** APPROVED
**Date:** 2026-07-31
**Prerequisites:** Shared Kernel v1.1 CERTIFIED · ADR-025 Shared Kernel API Freeze APPROVED · ID-001 Identity Blueprint APPROVED

---

## Decision Summary

Define the architectural boundaries of the **Identity Bounded Context** — ownership, dependencies, integration contracts, and anti-corruption rules. Identity becomes a **Core Domain** in the platform. Other Bounded Contexts consume identity information but never own it.

**Result:** Identity Bounded Context — **FROZEN** at these boundaries.

## Context

The platform now contains multiple Bounded Contexts:

- **Identity** (Core Domain — this ADR)
- Admissions
- Finance
- Teaching
- Assessment
- Attendance
- Scheduling
- Workflow

Identity is the platform's single source of truth for user identity, authentication, and authorization. Every other context depends on Identity for access control, while Identity depends on none of them.

## Decision

### Identity owns

| Owned concept | Notes |
|---|---|
| **User** | Identity aggregate root (per ID-001 blueprint) |
| **Role** | Identity aggregate root |
| **RoleAssignment** | Identity aggregate root |
| **Session** | Identity aggregate root |
| **Credential** | Entity owned by the User aggregate |
| **Authentication** | Mechanism lives in infrastructure/API; identity state in the domain |
| **Authorization** | RBAC + permission-based + policy-based + resource/scope evaluation |
| **Permission policies** | `PermissionCode` catalog and evaluation rules |
| **Identity lifecycle** | PENDING → ACTIVE → SUSPENDED/LOCKED → TERMINATED |

### Identity does NOT own

Person, Student, Teacher, Parent, Employee, Registrar, Cashier, Guardian.

These concepts belong to their respective business contexts (e.g., Person is owned by the Admissions context per ADR-021). Identity references them through identifiers only.

## Ownership Rules

| Concept | Relationship to Identity |
|---|---|
| `UserId` | **Owns** |
| `Credential` | **Owns** |
| `Session` | **Owns** |
| `RoleAssignment` | **Owns** |
| `Role` | **Owns** |
| `PermissionCode` | **Owns** |
| `PersonId` | **References** (never owns the Person aggregate) |

## Dependency Rules

### Allowed

```
Admissions  ──►  Identity
Finance     ──►  Identity
Teaching    ──►  Identity
Assessment  ──►  Identity
Workflow    ──►  Identity
```

Other contexts (Core Domain BCs and future contexts) may depend on Identity.

### Forbidden

```
Identity  ──►  Admissions
Identity  ──►  Finance
Identity  ──►  Teaching
Identity  ──►  Assessment
Identity  ──►  Workflow
```

Identity must never depend on any other Bounded Context. This prevents cyclic dependencies and keeps Identity a platform root.

## Integration Rules

Cross-context communication shall use:

1. **Identifiers** — typed ID references (e.g., `UserId`, `PersonId`) across context boundaries.
2. **Domain Events** — asynchronous, published by Identity and consumed by other contexts (via ACL).
3. **Application Services** — query/command boundaries (e.g., `GetUserPermissions`, `ValidateSession`).

**Never direct Aggregate references.** No context imports or instantiates another context's aggregates.

## Anti-Corruption

If a BC requires identity information, it may **consume**:

- `UserId`
- `Role`
- `Permission`
- Authentication state

It must **never import Identity aggregates directly**. Consumption occurs through the Shared Kernel's `ICurrentUser` abstraction, Identity application services (queries), and Identity-published domain events consumed via an Anti-Corruption Layer (ACL).

## Domain Events

Identity may publish:

- `UserCreated`
- `UserActivated`
- `UserDisabled`
- `RoleAssigned`
- `RoleRevoked`
- `PasswordChanged`
- `SessionCreated`
- `SessionExpired`

Other BCs consume these events. **Identity consumes no business events from other BCs** — it remains a dependency root with no inbound event coupling.

## Repositories

Identity owns:

- `IUserRepository`
- `IRoleRepository`
- `IRoleAssignmentRepository`
- `ISessionRepository`

Other BCs never implement them. Repository interfaces follow the Shared Kernel contract (`Repository` + `IReadRepository`, per SK-008).

## Shared Kernel

Identity shall reuse **only** the frozen Shared Kernel components:

- StronglyTypedId (`Identifier[T]` + `UserId`/`PersonId`/`RoleId`)
- AuditInfo
- ConcurrencyToken
- ICurrentUser
- IReadRepository
- IIdGenerator
- Guard
- DomainEventDispatcher

**No Shared Kernel expansion.** Per ADR-025, Identity-specific identifiers (e.g., `SessionId`, `RoleAssignmentId`, `CredentialId`, `RefreshTokenId`) are defined locally inside the Identity context — never added to the frozen kernel.

## Future Features

Future Identity features must remain **inside** the Identity context:

- OAuth2
- OIDC
- MFA
- Device Trust
- External Login Providers

These extend the identity surface without moving ownership outside Identity.

## Non-Goals

Identity shall never become:

- CRM
- HR
- Student Information
- Personnel Management
- Admissions

**Identity manages identities only.** Business role concepts (Student, Teacher, Parent, Employee, etc.) belong to their business contexts; Identity references them by identifier.

## Consequences

### Positive

- Clear ownership
- No cyclic dependencies
- Independent evolution
- Simple integration
- Low coupling

### Trade-offs

- Cross-context event choreography
- Additional integration contracts

---

## Next Step

```
ADR-026 APPROVED
        │
        ▼
     ID-002
Identity Domain Foundation
```
