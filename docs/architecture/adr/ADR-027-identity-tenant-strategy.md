# ADR-027 — Identity Tenant Strategy

**Status:** APPROVED
**Date:** 2026-08-01
**Prerequisites:** Shared Kernel v1.1 CERTIFIED · ADR-025 Shared Kernel API Freeze APPROVED · ADR-026 Identity Bounded Context APPROVED · ID-001 IAM Blueprint APPROVED · ID-002 Identity Domain CERTIFIED · ID-003 Identity Persistence CERTIFIED · ID-004 Identity Application CERTIFIED · ID-005 Identity Authentication Core CERTIFIED · ID-006 Identity Presentation Adapter CERTIFIED · ASR-001 Architecture Stabilization Review APPROVED · TECH-002 Legacy Authentication Cleanup CERTIFIED · TECH-003 Repository Hygiene CERTIFIED

**Sprint type:** GOVERNANCE ONLY — no code, no schema changes, no migrations, no repository modifications, no API changes.

---

## Decision Summary

Define the **tenant strategy** for the Identity Bounded Context: what a tenant is, who owns it, how a user belongs to one or more tenants, where role assignments live, whether roles and permissions are global or tenant-scoped, how the active tenant is carried in tokens and resolved by business Bounded Contexts, and how sessions relate to tenants.

**Result:** **Option B — Global users; tenant membership expressed solely by `RoleAssignment(User × Tenant × Role)`.** Tenant = School (mapped 1:1). The platform's Identity Tenant Strategy is **FROZEN** and the platform is **ready for ID-007 (Authorization Engine)**.

## Context

TECH-002 identified a fundamental architectural gap. The 10 live business routers (`students`, `teachers`, `attendance`, `academic_years`, `programs`, `classes`, `levels`, `groups`, `enrollments`, `subjects`) still require `school_id` for tenant scoping, supplied today by the **retained legacy current-user stack** (`app/models/user.py` `school_id` FK, `app/dependencies/auth.py`, `app/core/dependencies.py`, `app/repositories/user_repository.py`). The certified Identity adapter cannot yet supply it: `identity_users` has **no tenant column**, identity login sets `tenant_id=None`, and the identity user-creation endpoint is a 501 stub. Removing the retained stack is **blocked on a tenant-scoped identity capability**.

Identity currently owns `User`, `Role`, `RoleAssignment`, `Session`, `Credential`, and the `PermissionCode` catalog (ADR-026), but has **no tenant model**. The implemented Identity schema reflects a partial, unratified model:

| Table | Tenant presence |
|---|---|
| `identity_users` | **none** — no tenant column; email is **globally unique** (`uq_identity_users_email`); `person_id` nullable |
| `identity_roles` | `tenant_id` nullable (null ⇒ global/system role) — name uniqueness currently **global** (`uq_identity_roles_name`) |
| `identity_role_assignments` | `tenant_id` nullable — the only record of User × Tenant × Role membership |
| `identity_sessions` | none — device metadata only (`ip_address`, `user_agent`) |

The frozen Shared Kernel's `ICurrentUser` already exposes `tenant_id: str | None`, and `InfrastructureCurrentUser.from_claims` already reads a `tenant_id` claim. The platform therefore has a transport for tenant context but **no ratified decision on the tenant model itself**. ADR-027 provides it, resolving the contradictions between ID-001 blueprint decisions (D10/R6 assumed per-tenant email) and the implemented model (global users, globally-unique email, per-tenant roles/assignments).

## Decision — Option B (Ratified)

### 1. What is a Tenant?

A **Tenant** is the unit of data isolation and authorization scoping in EduNova. A Tenant maps **1:1 to a School** (discovery assumption A2 — "Schools are the tenant boundary" — validated and retained). `TenantId` is an opaque identifier; today it equals the legacy `school_id` string. A tenant is the scope within which role definitions, role assignments, all business data, and per-request authorization decisions live.

Within Identity the term **Tenant** is used; the business-facing term remains **School**. `TenantId` and `school_id` refer to the same value.

### 2. Who owns Tenant?

**No existing Bounded Context owns the School/Tenant aggregate.** Identity owns the **tenant reference concept** — the `TenantId` value (an Identity-local ID, not a Shared Kernel export per ADR-025) and the tenant-scoping semantics on `Role` and `RoleAssignment`. The **School record** (name, code, address, contact, SaaS config — `app/models/school.py`) remains a legacy platform record owned by no BC; a future **School/Tenant BC** is deferred and documented as a separate architecture item requiring its own ADR. This mirrors the Person precedent (ADR-021): Identity references `TenantId`; it never owns School data.

### 3. Can one User belong to multiple Tenants?

**YES.** A `User` is a **global principal**. Membership in a tenant is expressed exclusively by `RoleAssignment(UserId × RoleId × TenantId)` — never by an attribute on `User`. A user may hold active role assignments in many tenants (cross-school staff, shared services). Cross-school identity is anchored by `person_id` (BR-ID-009/010 — one person, many users across schools, linked by `PersonId` owned by Admission BC).

Consequently **email is globally unique**: one login identity per person. A person at two schools uses the **same account** and switches tenant context. This ratifies the implemented model (`uq_identity_users_email`; no tenant column on `identity_users`) and **supersedes** ID-001 D10/R6's per-tenant email assumption (that assumption belonged to per-tenant user accounts; with global users, cross-school identity is preserved through `person_id` + tenant-scoped role assignments instead).

### 4. Where are Role Assignments stored?

**In Identity — the `RoleAssignment` aggregate** (already implemented, ID-002/003/004). It is the **only** record of User × Tenant × Role membership. `RoleAssignment.tenant_id` identifies the tenant; for non-global (non-system) roles it is **required** (the non-null enforcement lands with the tenant-scoped implementation). No other BC stores or owns role assignments. Repositories: `IRoleAssignmentRepository` (ADR-026) adds a tenant-aware `list_active_by_user_and_tenant(user_id, tenant_id)` lookup as an authorization prerequisite.

### 5. Should Roles be Global or Tenant-scoped?

**Tenant-scoped by default; global reserved for system roles.**

- A `Role` definition is scoped to exactly **one tenant** (`Role.tenant_id`), matching discovery A3 ("a Teacher at School A is not a Teacher at School B") and BR-AUTHZ-06.
- **Global roles** (`tenant_id = NULL`) are reserved for platform/system roles (`super_admin`, `sys_admin`) per BR-ROLE-02 (system-role protection) and BR-AUTHZ-07 (super-admin bypass spans all tenants).
- Role **name** uniqueness becomes per-tenant — `(tenant_id, name)` — superseding the current global `uq_identity_roles_name` (BR-ROLE-01). The nullable `tenant_id` on the implemented `identity_roles` table already expresses this (null ⇒ global/system).

This is decision D2 option **(b) — per-school role definitions**, which is what is implemented.

### 6. Should Permissions be Global?

**YES.** The `PermissionCode` catalog is **global** — a static, platform-wide configuration (`module.action[.resource][.scope]`), consistent with ID-001 D3 (Permission as a global VO catalog). Permissions are capability codes, not tenant data. Tenant isolation is enforced at **assignment scope** (which roles a user holds in a tenant) and at **authorization scope** (active tenant), never by duplicating permission definitions per tenant.

### 7. Should JWT contain tenant_id?

**Recommendation: Option A (tenant_id claim) with Option C (tenant-switch endpoint) as the operation that rotates the active tenant.**

- The access token carries a **`tenant_id` claim** equal to the **active tenant** (Option A). The frozen `InfrastructureCurrentUser.from_claims` already reads `tenant_id` from claims — no Shared Kernel change (ADR-025).
- The active tenant is changed through a **tenant-switch endpoint** (Option C): `POST /tenants/switch` validates the user holds an active role assignment in the target tenant, then issues a fresh access token with the new `tenant_id` (rotation of the existing refresh session per D12; no new session).
- **Option B (active tenant resolved server-side) is rejected**: it breaks the stateless token model, adds a per-request lookup on the hot path, and contradicts the frozen claims-driven `from_claims` pipeline.

### 8. Should Sessions be tenant-scoped?

**No — sessions are GLOBAL per principal, and tracked per device.** Not per tenant, not per tenant+device.

A session is the authenticated principal's login; the active tenant is a claim on the access token, not a property of the session. Tenant switching re-issues the access token without creating a new session. Revocation and refresh-token rotation are principal-scoped (logout / revoke-all / revoke-device). The `Session` aggregate already carries device metadata (`ip_address`, `user_agent`) for the concurrent-session policy (BR-AUTH-10) and `auth_method`. This is consistent with ADR-026 ownership (Session owned by Identity; references User).

### 9. How is current tenant selected?

The **active tenant** is selected from the user's tenant memberships (active role assignments):

1. At login, the default active tenant is the user's sole or primary membership (deterministic — the first active assignment; an explicit primary-tenancy flag is a v1.1 refinement).
2. `POST /tenants/switch` changes the active tenant: membership is validated, a fresh access token is issued with the new `tenant_id` claim.
3. `ICurrentUser.tenant_id` (frozen SK-004) carries the active tenant through every layer for the remainder of the request.

### 10. How do business BCs resolve tenant context?

Business BCs receive tenant context **ambiently** from `ICurrentUser.tenant_id`, hydrated from the JWT `tenant_id` claim by `InfrastructureCurrentUser.from_claims` at the API boundary. BCs:

- apply `tenant_id` as a scope filter on every data access (the exact pattern the legacy routers already use via `current_user.school_id`), and
- pass the active tenant into authorization scope checks.

BCs **never** resolve or re-derive the tenant, never query Identity for membership on the request path, and treat the active tenant as immutable within a request. This is the direct successor to the retained legacy `school_id` scoping and the unblock for removing the retained legacy current-user stack (TECH-002 §7).

---

## Analyze — Options Evaluated

### Option A — Tenant-local users

Each tenant owns its user records; a person has one user row **per school**; email is unique **within** the tenant; `person_id` links the person's per-tenant users (the shape ID-001 D10 originally assumed).

- **Pros:** Natural data isolation; per-tenant uniqueness is trivial; tenant scoping is implicit (a user *is* tenant-scoped); matches the legacy `User.school_id` (one user per school).
- **Cons:** Cross-school staff need multiple accounts and re-login per school; identity duplication (same person, many rows); `PersonId` becomes a hard join for any unified profile; login is ambiguous when the same email repeats across tenants; session and audit state fragment; more rows.
- **DDD impact:** `User` stops being the single principal — `Person` becomes the de-facto principal, blurring the Identity boundary; `RoleAssignment` loses its tenant dimension but `User` gains one; contradicts the implemented global-user model.
- **Migration complexity:** HIGH — add a tenant column to `identity_users`, change email uniqueness from global to per-tenant, re-key existing users, resolve login ambiguity.
- **Future scalability:** Poor for multi-school staff (a real, growing case); acceptable for pure single-school SaaS; SSO/OIDC (v1.1) maps poorly onto per-tenant accounts.

### Option B — Global users; RoleAssignment(User × Tenant × Role)

One global `User`; tenant membership expressed **only** by `RoleAssignment`; email globally unique; roles per-tenant; cross-school via `person_id` + tenant switching. **This is what is implemented and what this ADR ratifies.**

- **Pros:** One identity per person; cross-school staff use one login + tenant switch; `RoleAssignment` is the single membership record; globally-unique email gives a clean login; SSO/OIDC future-proof; **minimal rework**.
- **Cons:** Requires tenant switching for multi-tenant users; `tenant_id` must be carried per request; authorization must always scope by active tenant; data isolation depends on correct claim handling (a mis-set `tenant_id` is a cross-tenant leak risk — mitigated by server-side membership validation at switch and scope checks); needs a tenant-switch endpoint and a membership listing.
- **DDD impact:** Fully consistent with ADR-026 — `User` = global principal, `RoleAssignment` = membership, `Role` = per-tenant definition, `Session` = per principal. Minimal domain change.
- **Migration complexity:** LOW — the model is already implemented; remaining work is the tenant-switch endpoint, tenant-aware membership/permission queries, per-tenant role-name uniqueness, and re-pointing the 10 routers.
- **Future scalability:** Excellent — multi-school, enterprise rollups, SSO/OIDC; per-tenant data isolation maintained by the active-tenant claim + scope enforcement.

### Option C — Hybrid (global identity + tenant credentials + tenant role assignments)

One global identity; **per-tenant credentials** (password/MFA scoped to a tenant); per-tenant role assignments.

- **Pros:** One identity; per-tenant password policies and MFA possible.
- **Cons:** Two credential sources; login must decide which tenant credential applies; lockout and lifecycle state fragment between global user state and per-tenant credential state; policy matrix explodes; over-engineered for v1.0.
- **DDD impact:** `Credential` gains a tenant scope, splitting credential ownership; session state becomes ambiguous; user lifecycle vs credential lifecycle conflicts.
- **Migration complexity:** HIGH — new per-tenant credential concept, login routing logic, policy rework.
- **Future scalability:** Good for enterprise per-tenant MFA (a v1.1 candidate), but premature now.

### Recommendation

**Option B.** It is what the platform already implements, it satisfies ADR-026 ownership, it supports cross-school staff with a single identity, and it minimizes migration risk. Option C's per-tenant credential capability is explicitly deferred (v1.1) and can be layered on later without changing the tenant model (`AuthenticationMethod` / `LoginProvider` VOs already exist).

---

## Boundary Analysis — Ownership

| Concept | Owned by | Relationship to Identity |
|---|---|---|
| `UserId` | Identity | **Owns** |
| `Role` | Identity | **Owns** (tenant-scoped; null tenant ⇒ system/global) |
| `PermissionCode` | Identity | **Owns** (global catalog) |
| `Session` | Identity | **Owns** (global per principal, per device) |
| `Credential` | Identity | **Owns** (entity of User) |
| `RoleAssignment` | Identity | **Owns** (carries `tenant_id`; the membership record) |
| `TenantId` | Identity | **Owns the reference** (Identity-local ID, ADR-025) |
| **Tenant / School aggregate** | **No current BC** | **References** via `TenantId`; legacy `app/models/school.py`; future School/Tenant BC deferred |
| `PersonId` | Admission BC (ADR-021) | **References** (never owns Person) |
| `Admission` (process) | Admission BC (ADR-021) | References `PersonId`, `UserId` by identifier |

---

## Dependency Analysis

### Allowed (dependence flows downward)

```
Identity
  ↓
School / Tenant BC   (future — consumers of tenant context; depends on Identity)
  ↓
Admission
  ↓
Finance
  ↓
Teaching
  ↓
Workflow
```

`↓` reads "depends on the context above" — consuming via `ICurrentUser`, Identity application queries, and Identity-published domain events through an Anti-Corruption Layer (ADR-026 integration rules). No direct aggregate references. BCs not listed may depend on Identity but must not violate this ordering where it applies.

### Forbidden

```
Identity  ──►  any context              (ADR-026 — Identity is a dependency root)
School/Admission/Finance/Teaching/Workflow ──►  a context ABOVE them  (reverse/upward dependency)
any context  ──►  any context  ⇄  any context   (cycles)
any context  ──►  Identity aggregates directly  (integration via ICurrentUser / queries / events / ACL only)
```

The 8 certified BCs keep their "zero cross-BC code dependencies" property (CORE-001); this chain documents **conceptual/tenant-context dependency ordering**, not code coupling. Communication remains event-driven.

---

## JWT Strategy

| Option | Evaluation |
|---|---|
| **A — `tenant_id` claim** | Stateless; active tenant travels with the token; matches the frozen `from_claims` pipeline (already reads `tenant_id`). Token is bound to one active tenant until re-issued. **Adopted as the transport.** |
| **B — active tenant resolved server-side** | Flexible but breaks statelessness, adds a hot-path lookup, contradicts `from_claims`. **Rejected.** |
| **C — tenant switch endpoint** | Explicit, auditable membership-gated switch that re-issues the token with the new active tenant. **Adopted as the operation that changes the active tenant.** |

**Recommendation: Option A (tenant_id claim) with Option C (tenant-switch endpoint).** The claim is the carrier; the switch endpoint is the lifecycle operation. Server-side resolution (B) is rejected.

---

## Session Strategy

**Sessions are GLOBAL per principal, tracked PER DEVICE.** Not per tenant, not per tenant+device.

Justification: a session is the authenticated principal's login; the active tenant is a token claim, not session state. Tenant switching rotates the access token without creating a session. Revocation and refresh-token rotation are principal-scoped. Device tracking (`ip_address`, `user_agent`) already exists for the concurrent-session policy (BR-AUTH-10). Per-tenant sessions would fragment login state and break tenant switching.

---

## Authorization Impact (ID-007 Authorization Engine)

ADR-027 defines the authorization prerequisites for **ID-007**:

1. **Policy evaluation scope.** `AuthorizationService.evaluate(principal, requirement)` receives `ICurrentUser` whose `tenant_id` is the active tenant; the scope/resource check compares the resource's owning tenant to the active tenant (BR-AUTHZ-06). A resource from another tenant is **DENY** regardless of permissions.
2. **Permission resolution is tenant-aware.** Effective permissions = union over the user's **active role assignments within the active tenant** (BR-AUTHZ-02). The effective-permission snapshot carried in `ICurrentUser` / tokens is computed per (user, active tenant); cross-tenant permission leakage is structurally prevented.
3. **`ICurrentUser`.** `tenant_id` becomes non-null for authenticated interactive principals (null only for anonymous/system identities and global system-role actions). No Shared Kernel change (frozen SK-004).
4. **Current tenant.** The active tenant is ambient per request (JWT claim → `from_claims` → `ICurrentUser.tenant_id`) and immutable within the request.
5. **New authorization contracts.** `GetUserPermissions`/`CheckPermission` queries become tenant-parameterized; `IRoleAssignmentRepository.list_active_by_user_and_tenant`; `POST /tenants/switch`; a tenant-membership query (`ListUserTenants`). Super-admin bypass (BR-AUTHZ-07) remains global.
6. Authorization failures raise the existing `UnauthorizedOperation` domain error (ID-001 §11, Shared Kernel).

---

## Anti-Corruption

Identity references Tenant/School **without owning them**:

- Identity tables store only the opaque `tenant_id` string on `Role` and `RoleAssignment` — **no** school name, code, address, contact, or SaaS configuration in Identity schema (verified: `identity_*` tables contain no school columns). **Zero duplication of School data.**
- Identity never joins to `schools`, never imports the legacy `School` model, and never holds a School aggregate reference.
- This is the same pattern as `PersonId` (Person owned by Admission BC, ADR-021): `TenantId` is an external reference by identifier.
- **No cross-aggregate ownership.** `RoleAssignment` references `TenantId`, `RoleId`, and `UserId` as identifiers only.
- If a future School/Tenant BC provisions or retires tenants, it publishes domain events (e.g., `TenantProvisioned`, `TenantSuspended`); Identity may consume them via ACL to validate `tenant_id` at assignment/switch time (v1.1). No direct coupling.

---

## Consequences

### Positive

- Ratifies the implemented global-user model — zero rework of the Identity domain.
- Unblocks removal of the retained legacy current-user stack (TECH-002 §7): tenant-aware identity supplies `school_id` to the 10 business routers.
- Single identity per person; cross-school staff supported via tenant switching.
- ADR-026 ownership preserved; no School data duplication; no kernel expansion (ADR-025).
- Clear authorization scope: the active tenant is explicit, ambient, and immutable per request.

### Trade-offs

- Tenant switching is required for multi-tenant users (new endpoint + membership query).
- Authorization must always scope by active tenant; a mis-set `tenant_id` claim is a cross-tenant leak risk — mitigated by server-side membership validation at switch time and scope checks in the engine.
- Per-tenant role-name and email uniqueness constraints differ from the current global constraints and are adjusted in the implementation sprint (schema/API work — future, not this sprint).
- School aggregate ownership remains unresolved until a future School/Tenant BC ADR.

---

## Quality Gates

| Gate | Status |
|---|---|
| DDD | ✓ — aggregate ownership, membership model, and scope semantics defined |
| Clean Architecture | ✓ — tenant transport is the frozen `ICurrentUser`; no framework coupling |
| SOLID | ✓ — `RoleAssignment` is the single responsibility for membership |
| CQRS | ✓ — commands (switch tenant) and queries (membership, permissions) separated |
| Dependency Inversion | ✓ — BCs depend on `ICurrentUser` abstraction, not Identity internals |
| Shared Kernel compliance (ADR-025) | ✓ — `TenantId` is Identity-local; no kernel export changes |
| ADR-026 compliance | ✓ — Identity owns User/Role/RoleAssignment/Session/Credential/PermissionCode; references Tenant and Person |
| ADR-025 / ADR-026 / ASR-001 compliance | ✓ — decision only; baseline preserved |
| **Zero code changes** | ✓ |
| **Zero API changes** | ✓ |
| **Zero schema changes** | ✓ |

---

## Success Criteria

| Criterion | Status |
|---|---|
| Tenant ownership decided | ✓ — no BC owns the School aggregate; Identity owns the `TenantId` reference (Q1/Q2) |
| User ownership decided | ✓ — global principal owned by Identity (Q3) |
| RoleAssignment strategy decided | ✓ — Identity-owned membership `RoleAssignment(User × Tenant × Role)` (Q4) |
| JWT strategy decided | ✓ — `tenant_id` claim (A) + tenant-switch endpoint (C) (Q7) |
| Session strategy decided | ✓ — global per principal, per device (Q8) |
| Authorization prerequisites defined | ✓ — tenant-aware scope, permission resolution, membership/switch contracts (ID-007) |
| Dependency rules documented | ✓ — allowed downward chain; upward/cyclic/direct-aggregate forbidden |
| Anti-Corruption documented | ✓ — reference by `TenantId`; zero School data duplication |
| Architecture ready for ID-007 | ✓ — platform ready |

---

## Final Status

```
ADR-027
STATUS: APPROVED
Identity Tenant Strategy
FROZEN
Platform Ready
Next: ID-007 — Authorization Engine
```

No code, schema, migration, repository, or API changes were performed in this sprint.
