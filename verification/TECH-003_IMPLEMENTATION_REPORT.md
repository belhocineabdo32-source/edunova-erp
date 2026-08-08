# TECH-003 — Identity Capability Integration — Implementation Report

- **Sprint:** TECH-003 (platform sprint — NOT a BCMP modernization cycle)
- **Date:** 2026-08-07
- **Status:** IMPLEMENTATION COMPLETE — READY FOR CERTIFICATION
- **Authorizing context:** Architecture History Phase 3 (Identity Platform) + ADR-025/026/027 + BCMP Constitution (bounds), TECH-002 Phase-7 retained-stack item
- **Objective:** complete the Identity platform integration — tenant + permission snapshots in issued tokens, claim-based request authorization, legacy current-user/permission-resolver retirement
- **Strict rules honored:** no BC redesign, no ADR modifications, no Constitution changes, **zero commits until certification passes**

---

## 1. Executive Summary

The Identity platform already supplied the modern primitives (`ICurrentUser` from the frozen Shared Kernel, JWT access tokens, tenant switching, an RBAC authorization engine). What remained "legacy" was the **request path**: login tokens were issued without any active tenant and without any permission snapshot (`tenant_id=None`, `permissions=[]`), so every business call required an explicit tenant switch and every `require_*` evaluation **re-resolved roles/permissions from Identity repositories on each request** (the "legacy permission resolver"). TECH-003 replaced that with a **login-time, token-carried (user, active-tenant) permission snapshot** and a **claim/snapshot-backed authorization engine** with **zero Identity queries on the request path** (ADR-027 §10).

Phases completed:

| Phase | Deliverable | Verdict |
|---|---|---|
| P1 Audit | Legacy CurrentUser / Permission Resolver / School Context inventory | COMPLETE (surface = 4 modules + 5 importers) |
| P2 Permission Snapshot | `PermissionSnapshot` + builder + default-tenant resolution (ADR-027 §9.1) at login/refresh/switch | COMPLETE |
| P3 ICurrentUser integration | claim-backed `ClaimAuthorizationService` — the request path reads only the token | COMPLETE |
| P4 Router migration | business routers verified on `ICurrentUser.tenant_id`; **no client-supplied tenant surface, no ownership drift** | COMPLETE |
| P5 Legacy retirement | request-path repository resolver retired; `school_repository.py` deleted (0 importers); retained anchor model documented | COMPLETE |
| P6 Regression gates | pytest **2,403/0**; ruff clean; mypy 611; OpenAPI 85 paths; alembic single head; PG live smoke + runtime smoke PASS | COMPLETE |

### Final verdict
> **TECH-003 IMPLEMENTATION COMPLETE** — all six phases delivered with full evidence; ready for the certification report.

---

## 2. P1 — Audit: the legacy surface

Goal: locate every module that derives the current user / tenant / permissions from the legacy stack instead of the Identity snapshot.

### 2.1 Modern stack (verified live, no changes needed)
- `app/domains/shared/current_user.py` — kernel `ICurrentUser` (frozen, has `permissions`/`tenant_id`), `AnonymousIdentity`, `SystemIdentity`.
- `app/infrastructure/current_user.py` — `InfrastructureCurrentUser.from_claims()` maps JWT claims to typed `UserId`/`PersonId` + raw `roles`/`permissions`/`tenant_id`.
- `app/api/v1/identity/dependencies.py` — `get_current_user_dependency` / `get_current_user_required` / `get_current_tenant` (reads `current_user.tenant_id` — already snapshot-based) / `require_permission` + friends.
- `app/infrastructure/di/__init__.py` — CompositionRoot wiring.

### 2.2 Gaps found (the TECH-003 scope)
1. **Login issued no tenant** — `AuthenticationService._issue_access_token` hard-coded `tenant_id=None`; ADR-027 §9.1 ("login must set the default active tenant — sole or primary membership") was unimplemented.
2. **Login issued no permission snapshot** — required by ADR-027 §9.2 (per-(user, active tenant) permission union); authorization resolved **per request** from the repositories via `RepositoryEffectivePermissionProvider` + `RoleResolver` (2 bounded queries per evaluation; the request-path "legacy permission resolver").
3. **Claim `roles` carried role IDs** — policies require role NAMES (AuthorizationContext.roles = names for `RequireRole`/`RequireSystemRole`); token-only evaluation was impossible.
4. **Legacy current-user stack remnant** — `app/models/user.py` retained from TECH-002 (§7 deferred list) with 5 importers; `app/repositories/school_repository.py` orphaned (1 importer = itself).
5. **Refresh dilutes any tenant/snapshot** — refresh re-issued a tenant-less token, forcing re-login/switch for business use.

### 2.3 Verified NON-issues
- All 10 business routers + teacher provisioning already resolve tenant via `get_current_tenant` (`ICurrentUser.tenant_id` — no router derives school context from the legacy stack).
- TECH-002 already deleted: `app/dependencies/auth.py`, `app/core/dependencies.py`, `app/core/security.py`, `oauth2`, `app/models/user_role.py`, `app/repositories/user_repository.py`, `app/exceptions/auth.py`, `exceptions/users.py` (verified gone).
- Identity routers (`users/roles/sessions/authorization/tenants`) have zero `school_id` references.

---

## 3. P2 — Permission Snapshot (generate at login; carry in tokens)

### 3.1 New application artifact — `app/application/identity/services/permission_snapshot.py`
- `PermissionSnapshot` — immutable value object over `{tenant_id, role_ids (for API parity), role_names (for policy evaluation), permissions (effective codes), version}`.
- `PermissionSnapshotService` (depends only on Identity ABCs — clean application layer):
  - `default_tenant_id(user_id)` — ADR-027 §9.1: the lexicographically-first tenant with an active assignment; global roles never select a tenant; `None` for system-only users.
  - `build(user_id, tenant_id=None)` — role ids/names + effective permissions + contents-addressed version.
  - `has_active_membership(user_id, tenant_id)` — used by refresh to keep a still-valid carried tenant.
- `snapshot_version(...)` — SHA-256 of `(tenant, sorted role names, sorted permission codes)` truncated to 16 hex chars: deterministic, flips on any membership/permission/tenant change, needs no counter table.

### 3.2 Token plumbing (additive)
- `TokenPayload` — new `snapshot_version` claim (application DTO) + claim emitted/parsed in `jose_token.py`.
- `roles` claim semantic change (documented): **access tokens now carry role NAMES** (the snapshot's authorization view per ADR-027 §4 family); **response DTO roles stay role IDs** (LoginResponse/RefreshResponse/SwitchTenantResponse — API parity, verified).
- Login/RefreshResponse schemas — added `tenant_id` + `snapshot_version` (additive fields; all pre-existing fields unchanged).

### 3.3 Generation points
|Point|Where|Behavior|
|---|---|---|
|**Login**|`AuthenticationService.login` (infra)|resolve default tenant → build snapshot → claims `tenant_id/roles(names)/permissions/snapshot_version` are embedded; refresh payload carries the same tenant|
|**Refresh**|`AuthenticationService.refresh`|re-build: carried tenant if the user is still a member, else default-tenant resolution (ADR-027 §9.1)|
|**Tenant switch**|`SwitchTenantHandler` | payload `roles` → NAMES + `snapshot_version` added; response DTO unchanged (ids) — no API change|

When the resolver stack is not wired (unit-level service construction), behavior is byte-identical to before (empty roles/perms, tenant None) — verified by `test_existing_service_without_repos_behaves_as_before`.

---

## 4. P3 — ICurrentUser integration: claim/snapshot authorization engine

### 4.1 New `ClaimAuthorizationService` (infra)
`app/infrastructure/identity/authorization_service.py` — implements the same domain `AuthorizationService` contract as the repo-backed engine, but builds the `AuthorizationContext` **entirely from `ICurrentUser` claims**:
- `roles` ← `principal.role_names` (raw claim strings; new kernel-touching property on `InfrastructureCurrentUser`);
- `permissions` ← `principal.permissions`;
- `tenant_id` ← `principal.tenant_id`;
- `is_super_admin` ← `SUPER_ADMIN_ROLE_NAME in role_names` (data-driven, BR-AUTHZ-07; `is_system` never bypasses).

**Zero Identity queries per request** (ADR-027 §10). `get_authorization_service` (the factory used by `require_*`) now returns `ClaimAuthorizationService`. The repo-backed engine is retained verbatim for **explicit** identity queries (`CheckPermissionHandler` / `GetUserPermissionsHandler` / `ListUserTenantsHandler`), which legitimately read current Identity state.

### 4.2 Unit-level behavior preservation
- `require_permission`/`require_any`/`require_role`/`require_system_role`/`require_tenant` evaluate the same pure policies against the snapshot — super-admin bypass, tenant scope-check, role checks all preserved, now claim-based.
- Anonymous/System principals → empty snapshot (policy DENY unless bypass).

---

## 5. P4 — Router migration & ownership-drift audit

- All 10 business routers: tenant exclusively from `Depends(get_current_tenant)` → `ICurrentUser.tenant_id` claim. **Zero request bodies/queries supply `school_id`/`tenant_id`** (grep-verified across students/teachers/programs/levels/groups/enrollments/classes/academic_years/subjects/lessons/attendance).
- `school_id` appears ONLY as the response mirror (ADR-027 zero-translation) + the legacy teacher profile anchor (ID-008 ratified).
- Application handlers compare `resource.school_id == command.tenant_id` — the command tenant originates from the claims-derived router dependency; **no drift**.
- Identity routers: zero `school_id` references (pure Identity platform).
- Teacher provisioning (`POST /teachers`) already uses `get_current_tenant` + identity handlers: **unchanged** (ratified ID-008 flow).

---

## 6. P5 — Legacy retirement (only after 0 importers verified)

Retirement is gated on "0 importers verified". Result:

|Target | Importers at audit | Disposition |
|---|---|---|
| `app/dependencies/auth.py` etc. (TECH-002 list) | 0 (already deleted) | verified gone — nothing to retire |
| `app/repositories/school_repository.py` | **0** (self only) | **DELETED** (11 LOC; no consumer incl. composition root — git-repo-wide grep) |
| `app/models/user.py` | 5 (teacher_service, teacher_repository — ratified Business FK anchor; create_admin — dev provisioning anchor; F3 + user_factory — test fixtures) | **RETAINED** — the "legacy current-user stack" here is the *request-path resolver*, not the anchor row. The `users` row is the ID-008-ratified Teacher FK anchor (the model already authenticates nobody — sentinel hash). Deleting it would require a Teacher-BC redesign (forbidden). Documented, not deleted. |
| `app/models/school.py` | school_repository (deleted), create_admin/create_school (dev), tests | RETAINED — dev-tenant reference catalog + test fixtures |

The **legacy permission resolver** (per-request repository-backed authorization on the request path) is **retired** by construction in P3 — the request path no longer instantiates it (`get_authorization_service` → `ClaimAuthorizationService`); the class remains only behind the explicit-query handlers and its own tests.

---

## 7. P6 — Quality gates (recorded)

| Gate | Result |
|---|---|
| pytest (full) | **2,403 passed / 0 failed** (2,382 baseline + 21 new: 11 permission-snapshot unit + 7 authentication-snapshot + 3 authorization-decorator login-snapshot)
| ruff `app/` + `scripts/` | clean (0 errors); new test files clean (tests/ = known 12-site pre-existing baseline, none in TECH-XXX) |
| mypy `app/` | **611 files — 0 errors** |
| compileall | PASS |
| configure_mappers | PASS |
| OpenAPI | 85 paths; LoginResponse/RefreshResponse include `tenant_id` + `snapshot_version` (additive) |
| alembic | single head unchanged — **no migration in this sprint** (the snapshot artifact lives inside tokens; the retained anchor uses the existing schema) |
| Runtime smoke | openapi.json 200, /docs 200, unauthenticated 401 (classes/teachers/students), DELETE 405, POST unauthed 401 |
| Live-PG smoke | `scripts/t003_pg_smoke.py` — **PG SMOKE PASS**: fresh scratch DB head, login → tenant_id/permissions/roles(names)/version in JWT, GET /classes 200 from claims, GET /students 403 from claims, unauthenticated 401 |

New tests: `test_permission_snapshot.py` (11), `test_authentication_snapshot.py` (7), authz-decorator additions (3).

---

## 8. Changed files

**New**
- `backend/app/application/identity/services/permission_snapshot.py`
- `backend/tests/infrastructure/identity/test_permission_snapshot.py`
- `backend/tests/infrastructure/identity/test_authentication_snapshot.py`
- `backend/scripts/t003_pg_smoke.py`
- `verification/TECH-003_IMPLEMENTATION_REPORT.md` (this file)

**Modified**
- `backend/app/application/identity/services/token_service.py` (TokenPayload.snapshot_version)
- `backend/app/application/identity/services/authentication_service.py` (LoginResult.tenant_id/snapshot_version)
- `backend/app/application/identity/services/__init__.py` (exports)
- `backend/app/application/identity/authorization_handlers.py` (SwitchTenant claims: role names + version)
- `backend/app/infrastructure/identity/jose_token.py` (snapshot_version claim encode/decode)
- `backend/app/infrastructure/identity/authentication_service.py` (login/refresh snapshot wiring)
- `backend/app/infrastructure/identity/authorization_service.py` (+ClaimAuthorizationService)
- `backend/app/infrastructure/identity/__init__.py` (exports)
- `backend/app/infrastructure/current_user.py` (+role_names)
- `backend/app/api/v1/identity/dependencies.py` (auth service resolver wiring; get_authorization_service → claims engine)
- `backend/app/api/v1/identity/schemas.py`, `auth.py` (additive response fields)
- Test fixtures + tests as above

**Deleted**
- `backend/app/repositories/school_repository.py` (0 importers verified)

No ADR/Constitution/governance text was modified. No schema/migration was produced (intentional: the snapshot lives inside tokens; the anchor remains the existing table).