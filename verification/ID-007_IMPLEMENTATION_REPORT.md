# ID-007 — Authorization Engine Implementation Report

**Status**: CERTIFIED
**Date**: 2026-08-01
**Program**: Identity & Access Management
**Sprint Type**: Core Capability
**Architecture Baseline**: LOCKED (ASR-001)

---

## 1. Executive Summary

ID-007 delivers the **Authorization Engine** for the Identity Bounded Context. It answers *WHAT the user can do*: RBAC, policy evaluation, permission resolution, and tenant-aware authorization, integrated into the Identity API — layered directly on the ratified ADR-027 tenant strategy (Option B — global users, `RoleAssignment(User × Tenant × Role)` membership) and the frozen Shared Kernel (`ICurrentUser`, `Policy`, `Repository`/`IReadRepository`).

Authentication (ID-005/006) is deliberately untouched: **no** changes to `AuthenticationService`, `jose_token`, `Session`, or token-issuance internals. Permissions are resolved **fresh from the repositories per request** (repository-first, ADR-027 §2), so the engine is correct independent of the (still `tenant_id=None`) login token snapshot.

Four architectural refinements were incorporated at design time:

1. **Typed permissions** — the domain models permissions as `frozenset[PermissionCode]`; strings appear only at DTO/API serialization boundaries.
2. **`EffectivePermissionProvider` abstraction** — `AuthorizationService` depends on the provider ABC, never on repositories; the infrastructure `RepositoryEffectivePermissionProvider` keeps using repos. **No caching** — the seam exists for a future Redis/in-memory cache without API change.
3. **Infrastructure-agnostic context** — `AuthorizationContext` carries generic `resource_id` / `resource_type` / `resource_owner_tenant_id`; policies know nothing of Finance/Teaching/Workflow.
4. **System identity ≠ super admin** — policies never bypass on `principal.is_system`. The only global bypass (BR-AUTHZ-07) is a resolved `is_super_admin` flag, data-driven by holding the `super_admin` system role.

---

## 2. Scope Delivered

| Component | Location | Description |
|-----------|----------|-------------|
| `AuthorizationDecision` / `AuthorizationFailure` / `AuthorizationResult` | `app/domains/identity/authorization/decision.py` | ALLOW/DENY outcome + structured failure |
| `AuthorizationContext` | `app/domains/identity/authorization/context.py` | Immutable, generic, resolved evaluation context |
| 7 policies | `app/domains/identity/authorization/policies.py` | `RequireRole`, `RequirePermission`, `RequireAnyPermission`, `RequireAllPermissions`, `RequireTenant`, `RequireSystemRole`, `CompositePolicy` |
| `PolicyEvaluator` | `app/domains/identity/authorization/policy_evaluator.py` | Pure policy → decision evaluation |
| `EffectivePermissionProvider` (ABC) | `app/domains/identity/authorization/permission_provider.py` | Permission-resolution seam (no caching) |
| `RoleResolver` / `TenantResolver` (ABCs) | `app/domains/identity/authorization/` | Role + ambient-tenant resolution contracts |
| `AuthorizationService` (ABC) | `app/domains/identity/authorization/authorization_service.py` | Engine contract (domain-owned) |
| Queries / Commands / DTOs / Handlers | `app/application/identity/authorization_*.py` | `GetUserPermissions`, `CheckPermission`, `ListUserTenants`, `SwitchTenant` |
| Concrete `AuthorizationService` + provider/resolvers | `app/infrastructure/identity/` | Repo-backed engine |
| Repository contracts | `IRoleAssignmentRepository.list_active_by_user_and_tenant`, `IRoleRepository.list_by_ids` | ADR-027 §4 + batched loading |
| API | `app/api/v1/identity/authorization.py`, `tenants.py`, `dependencies.py` | `/permissions`, `/tenants`, decorators, `get_current_tenant` |

---

## 3. Permission Matrix

The `PermissionCode` catalog is **global** (ID-001 D3, ADR-027 §6): `module.action[.resource][.scope]`. Permissions are capability codes, never tenant data; tenant isolation is enforced at assignment scope and authorization scope. Examples used and documented by this sprint:

| Module | Action (sample) | Meaning |
|--------|-----------------|---------|
| `teaching` | `record_attendance`, `update_lesson` | Teaching capability codes |
| `finance` | `pay_invoice`, `view_invoice` | Finance capability codes |
| `admission` | `read`, `update`, `delete` | Admission capability codes |
| … | `module.perm_*` (test fixtures) | Arbitrary codes for bounded-resolution verification |

A permission is **effective** for a user in a tenant iff it appears on a role the user holds through an **active** `RoleAssignment` within that tenant (or a **global** assignment — `tenant_id IS NULL`, system-role memberships spanning all tenants, ADR-027 §4). See `verification/ID-007` test `TestEffectivePermissions`.

---

## 4. Policy Matrix

| Policy | Decision condition (ALLOW) | Failure code |
|--------|----------------------------|--------------|
| `RequireRole(*names)` | any resolved role name present **or** super admin | `ROLE_REQUIRED` |
| `RequirePermission(*codes)` | **all** codes present **or** super admin | `PERMISSION_REQUIRED` |
| `RequireAnyPermission(*codes)` | **any** code present **or** super admin | `ANY_PERMISSION_REQUIRED` |
| `RequireAllPermissions(*codes)` | **all** codes present **or** super admin | `ALL_PERMISSIONS_REQUIRED` |
| `RequireTenant(tenant_id)` | active tenant equals required tenant AND (`resource_owner_tenant_id` absent, equals it, or super admin — BR-AUTHZ-06/07) | `TENANT_MISMATCH` |
| `RequireSystemRole(*names)` | super admin **or** a named system role present | `SYSTEM_ROLE_REQUIRED` |
| `CompositePolicy(AND\|OR, *policies)` | all / any child ALLOW | `COMPOSITE_POLICY_REQUIRED` |

**Global bypass (BR-AUTHZ-07)** is granted **only** by `context.is_super_admin` — resolved from holding the `super_admin` system role, never from `principal.is_system`. Anonymous principals always DENY.

---

## 5. Authorization Flow

```
Request
   ↓
ICurrentUser (claims → InfrastructureCurrentUser.from_claims)
   ↓
TenantResolver.resolve_active_tenant_id(principal)   # ambient, immutable (ADR-027 §9/10)
   ↓
RoleResolver.resolve_role_names(user, tenant)         # active assignments in tenant + global
   ↓
EffectivePermissionProvider.effective_permissions(user, tenant)   # union over roles
   ↓
AuthorizationService.build_context()                 # permissions, roles, tenant, is_super_admin
   ↓
PolicyEvaluator.evaluate(policy, context)            # policy decides ALLOW / DENY
   ↓
AuthorizationResult (ALLOW | DENY + AuthorizationFailure)
```

Resolution is **bounded** (see §7): roles and permissions each cost 1 assignment query + 2 batched role queries — constant in the number of assignments (no N+1).

---

## 6. Tenant Resolution

- The **active tenant** is ambient per request: JWT `tenant_id` claim → `ICurrentUser.tenant_id` (frozen SK-004) → `ClaimTenantResolver`. It is **never re-derived or re-queried** (ADR-027 rejects server-side tenant resolution — Option B).
- Effective permissions = union over active assignments **within the active tenant**, plus global (`tenant_id IS NULL`) system-role assignments (ADR-027 §2/§4).
- **`POST /api/v1/tenants/switch`** validates membership in the target tenant (`IRoleAssignmentRepository.list_active_by_user_and_tenant`), then issues a fresh access token with the new `tenant_id` claim — **no new session** (ADR-027 §7/§8); the existing `sid` is carried forward so the switched token still supports logout.
- `GET /api/v1/tenants` lists the user's tenants via `ListUserTenants` (distinct tenant memberships with roles; global memberships excluded — they are not a tenant).

---

## 7. Decision Pipeline & Performance

One authorization request performs a **bounded** number of repository queries:

| Resolution | SQL statements (12 roles) |
|-----------|---------------------------|
| `effective_permissions(user, tenant)` | **3** — 1 assignment query + 2 batched role queries |
| `resolve_role_names(user, tenant)` | **3** |
| `AuthorizationService.authorize(...)` (roles + permissions) | **6** |

Measured with a `before_cursor_execute` engine listener in `tests/infrastructure/identity/test_authorization_performance.py` for `n_roles ∈ {1, 12}` — the count is **constant in the number of role assignments**, proving **no N+1 behavior**. The budget is guaranteed by `IRoleRepository.list_by_ids` (batched `WHERE id IN (...)`, 1 role query + 1 permission query for the batch) — the abstraction that later admits a caching `EffectivePermissionProvider` without changing the engine API.

---

## 8. Test Summary

| Test Suite | Tests | Status |
|------------|-------|--------|
| `test_identity_authorization.py` (domain: decisions, 7 policies, composites, system-vs-super-admin) | 43 | ✅ PASS |
| `test_authorization_application.py` (queries/commands/DTOs/handlers) | 14 | ✅ PASS |
| `test_authorization_service.py` (infra engine, tenant-aware, policy evaluation) | 17 | ✅ PASS |
| `test_authorization_performance.py` (query budget, no N+1) | 6 | ✅ PASS |
| `test_authorization_endpoints.py` (API: 401/403, permissions, check, tenants, switch, decorators) | 20 | ✅ PASS |
| `test_identity_role_assignment_repository.py` (+ `list_active_by_user_and_tenant`) | +5 | ✅ PASS |
| `test_identity_role_repository.py` (+ `list_by_ids`) | +3 | ✅ PASS |
| **New authorization tests** | **108** | **✅ ALL PASS** |
| Identity regression (domains + application + infrastructure) | 396 | ✅ PASS |
| Full regression (excluding pre-existing Postgres-dependent/collection-broken files) | 2,197 | ✅ PASS |

**Zero new failures.** The only suite errors are pre-existing environment conditions: PostgreSQL-dependent tests (`tests/repositories/*`, `tests/integration/*`, `tests/test_environment.py`, `tests/api/identity/test_identity_endpoints.py` need `localhost:5433`) and 6 legacy-finance metadata collection conflicts (`Table 'payments' is already defined`) — both present before ID-007.

---

## 9. Architecture Compliance

| Quality Gate | Status |
|--------------|--------|
| DDD | ✅ Policies/evaluators in Domain; repos behind ABCs; `PermissionCode` typed throughout |
| Clean Architecture | ✅ Application depends only on Domain ABCs; Infrastructure implements them; no framework leakage |
| SOLID | ✅ SRP per policy; OCP via `AuthorizationPolicy`; ISP minimal ABCs; DIP (provider/resolver injection) |
| CQRS | ✅ `GetUserPermissions`/`CheckPermission`/`ListUserTenants` queries; `SwitchTenant` command |
| Repository First | ✅ `list_active_by_user_and_tenant` + `list_by_ids` added before any engine code |
| ADR-025 | ✅ Shared Kernel frozen — zero kernel changes; `AuthorizationPolicy` reuses `Policy` |
| ADR-026 | ✅ All authorization concepts owned by Identity; no business-BC dependency |
| ADR-027 | ✅ Active-tenant scope, per-(user, tenant) resolution, super-admin global bypass, tenant switch, membership listing |
| No Domain leakage | ✅ `app/domains/identity/authorization` is pure (no SQLAlchemy/FastAPI) |
| No SQLAlchemy leakage | ✅ infra providers only |
| No FastAPI leakage | ✅ API layer only |

---

## 10. Files Created

```
app/domains/identity/authorization/          # ID-007 domain package
├── __init__.py
├── decision.py                              # AuthorizationDecision / Failure / Result
├── context.py                               # AuthorizationContext (generic resource)
├── permission_catalog.py                    # SUPER_ADMIN_ROLE_NAME, SYSTEM_ROLES
├── policies.py                              # AuthorizationPolicy + 7 policies
├── policy_evaluator.py                      # PolicyEvaluator
├── permission_provider.py                   # EffectivePermissionProvider (ABC)
├── role_resolver.py                         # RoleResolver (ABC)
├── tenant_resolver.py                       # TenantResolver (ABC)
├── authorization_service.py                 # AuthorizationService (ABC)
└── tenant_membership.py                     # TenantMembership

app/application/identity/
├── authorization_queries.py
├── authorization_commands.py
├── authorization_dtos.py
└── authorization_handlers.py

app/infrastructure/identity/
├── permission_provider.py                   # RepositoryEffectivePermissionProvider
├── role_resolver.py                         # RepositoryRoleResolver
├── tenant_resolver.py                       # ClaimTenantResolver
└── authorization_service.py                 # AuthorizationService (concrete)

app/api/v1/identity/
├── authorization.py                         # GET /permissions, POST /permissions/check
├── tenants.py                               # GET /tenants, POST /tenants/switch
└── dependencies.py                          # get_authorization_service, decorators, get_current_tenant

tests/
├── domains/identity/test_identity_authorization.py
├── application/identity/test_authorization_application.py
├── infrastructure/identity/test_authorization_service.py
├── infrastructure/identity/test_authorization_performance.py
└── api/identity/test_authorization_endpoints.py

verification/ID-007_IMPLEMENTATION_REPORT.md  (this file)
```

Modified: `IRoleAssignmentRepository` + `SqlAlchemyRoleAssignmentRepository` (`list_active_by_user_and_tenant`), `IRoleRepository` + `SqlAlchemyRoleRepository` (`list_by_ids`), `app/domains/identity/__init__.py`, `app/infrastructure/identity/__init__.py`, `app/api/v1/identity/__init__.py`, `app/main.py`, `app/api/v1/identity/schemas.py`, plus in-memory test repositories implementing the extended contracts.

---

## 11. Next Milestone

**ID-007 CERTIFIED** — Authorization Engine complete.

**Next**: tenant-scoped identity capability (PROJECT_STATUS `next`) — `tenant_id` on identity users, per-tenant permission snapshot in issued tokens, migrate the 10 business routers and teacher provisioning, remove the retained legacy current-user stack (TECH-002 unblock). A future **School/Tenant BC** owns the School aggregate (requires its own ADR).
