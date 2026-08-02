# PSR-PRE-001 — Independent Certification Review of ID-008

**Review Type:** Independent Architecture & Quality Review Board (pre-certification gate)
**Subject:** ID-008 — Identity Integration & Legacy Migration (`verification/ID-008_IMPLEMENTATION_REPORT.md`, dated 2026-08-02)
**Reviewer:** Independent Review Board (automated, read-only)
**Date:** 2026-08-02
**Method:** Live-repository verification only. No documentation trusted; every claim checked against source code, tests, imports, runtime configuration, and executed quality gates.
**Constraint compliance:** No source code modified. No documentation rewritten. One new review artifact created (this file), per review instructions.

---

## Final Decision

# ❌ NOT CERTIFIED

ID-008's *implementation* largely exists and works in the current working tree, but the **certification itself cannot be sustained**: the certified state is **not committed to version control**, multiple explicit certification claims are **contradicted by repository evidence**, and the authorization surface the report claims as verified carries **live cross-tenant and privilege-escalation risks**.

---

## Executive Summary

ID-008 set out to (1) provision teachers through the Identity platform, (2) remove the retained legacy authentication/authorization stack, and (3) prove end-to-end authorization on business routers. An independent execution of the reported verification confirms:

| Claim area | Independent result |
|---|---|
| 19 legacy files removed | ✅ **Verified** (all absent; zero references anywhere) |
| Teacher provisioning through Identity | ✅ **Verified** (create → activate → assign → FK anchor) |
| Legacy hash is sentinel-only, no auth reads it | ✅ **Verified** |
| Argon2-only, refresh tokens hashed at rest, JWT secret in env | ✅ **Verified** |
| Super-admin bypass data-driven; `is_system` never bypasses | ✅ **Verified** |
| 2,356 tests | ✅ **Verified — 2,356 passed** (full suite executed, 27s) |
| mypy clean (694 files) | ✅ **Verified — exactly 694 files** |
| Alembic single head `b7e5c2a94d31` | ✅ **Verified** |
| Compileall / OpenAPI / configure_mappers | ✅ **Verified** |
| Roles create/delete commit bug fix | ✅ **Verified** (in code) |
| **All business endpoints authorize with `require_permission`** | ❌ **FALSE — 9 of 10 business routers have no permission check** |
| **All 10 routers use the identical tenant-propagation pattern** | ❌ **FALSE — teachers read/update/delete paths never pass tenant_id** |
| **Ruff clean** | ❌ **FALSE — 389 errors with ruff 0.16.1, no config in repo** |
| **Certified state reproducible from the repository** | ❌ **FALSE — entire ID-008 (333 files) is uncommitted; Shared Kernel and Identity BC are untracked** |
| **No privilege escalation in the identity API surface** | ❌ **FALSE — any authenticated user can self-assign the `super_admin` role** |

**Board position:** The engineering work is real and largely sound, but a certification is a claim about a *reproducible, controlled, secure* state. Three of those properties fail on live evidence. Re-certification is possible after committing the work, applying permission checks to the remaining business routers, closing the teacher tenant leak, and gating role-assignment endpoints.

---

## Findings Register

| ID | Severity | Finding | Evidence | Location | Recommendation |
|---|---|---|---|---|---|
| F1 | **CRITICAL** | Certified state is not committed. Working tree has 333 changed files (65 deletions, 231 modifications, 102 untracked), 0 staged; last commit `eadecfd` 2026-08-01 16:34; branch `chore/tech-003-repository-hygiene`. No commit references ID-008. A fresh clone does not contain the deliverable. | `git status --short` (333), `git log --oneline --all \| grep -i id-008` (empty), `git log -1` | repo root | Commit the ID-008 change-set (or release branch) before any certification. Re-run certification against the commit SHA. |
| F2 | **CRITICAL** | Shared Kernel (`app/domains/shared/`) and the Identity implementation are **untracked** in VCS (0 tracked files; not gitignored). The frozen SK (ADR-025) and Identity BC (ADR-026) that ID-008 builds on exist only in the working tree. | `git ls-files backend/app/domains/shared \| wc -l` → 0; `git status --short` → `?? backend/app/domains/shared/` | repo root | Track and commit Shared Kernel + Identity BC; verify against ADR-025/026 freeze baselines. |
| F3 | **HIGH** | Report claim "All business endpoints authorize with `require_permission`" is false. Only `students.py` uses `require_permission`. `teachers`, `attendance`, `academic_years`, `programs`, `classes`, `levels`, `groups`, `enrollments`, `subjects` use only `get_current_user_required` + `get_current_tenant`. | grep of every `app/api/v1/*.py` router dependency (see Authorization Integration Matrix) | `app/api/v1/{teachers,attendance,academic_years,programs,classes,levels,groups,enrollments,subjects}.py` | Add `require_permission("<module>.<action>")` to every business endpoint; extend e2e suite beyond `/students`. |
| F4 | **HIGH** | Cross-tenant data exposure + modification on teacher endpoints. `GET/PUT/DELETE /teachers/{id}` and `GET /teachers/` never pass `tenant_id` to `TeacherService`/`TeacherRepository`; the repository queries unfiltered by school. Any authenticated user of any tenant can list/read/update/delete any teacher (incl. PII + `salary`). | `teachers.py` service calls (no tenant arg on read paths); `teacher_service.py:get/list/update/delete` (no school_id); `teacher_repository.py:get/paginate` (no school_id filter) | `app/api/v1/teachers.py`, `app/services/teacher_service.py`, `app/repositories/teacher_repository.py` | Thread `school_id` into all teacher read/update/delete paths, matching `students.py`/`academic_years.py`. |
| F5 | **HIGH** | Privilege escalation via Identity roles API: `POST /api/v1/roles/assign` and `/revoke` use only `get_current_user_required`; `AssignRoleHandler` performs no `is_system` guard on the target role. Any authenticated user can assign the seeded `super_admin` role (a system role) to themselves → full platform takeover. Role create/delete endpoints likewise have no system/permission gate. | `app/api/v1/identity/roles.py:190-285` (deps = `get_current_user_required`); `handlers.py AssignRoleHandler.handle` (no role.is_system check); `roles.py create_role` accepts `is_system` | `app/api/v1/identity/roles.py`, `app/application/identity/handlers.py` | Gate role management with `require_system_role`/`require_permission`; block assignment of `is_system` roles in `AssignRoleHandler` (BR-ROLE-02). *Note: predates ID-008 (ID-006/007), but contradicts the "authorization verified" posture and fails Section 10 review scope.* |
| F6 | **MEDIUM** | Report claim "Ruff clean" is false under the current toolchain: `ruff check app/` → **389 errors** (241 B008, 68 I001, 39 UP045, 11 DTZ005, 7 FURB157, 5 BLE001, 5 RUF022, others). No `pyproject.toml`/`ruff.toml` config exists in the repo to define the accepted baseline. `ruff format --check` also panics (tool bug, not counted as code finding). | `ruff check app/ --statistics` (ruff 0.16.1) | `backend/` | Add a ruff config; either fix B008 via `extend-immutable-calls` for FastAPI `Depends` (standard practice) or fix violations; re-run lint at the certified ruff version. |
| F7 | **MEDIUM** | `backend/requirements.txt` is **UTF-16 encoded** and contains invalid pins (`pydantic-2.13.4` bare entry, `mypy-2.3.0`, `ruff-0.15.22`). `pip install -r requirements.txt` **fails** ("No matching distribution"). README quick-start cannot be followed; CI installs latest unpinned ruff/mypy, so lint results drift per date. | `file requirements.txt` → UTF-16; `pip install -r requirements.txt` → ERROR; README.md Quick Start | `backend/requirements.txt` | Re-encode to UTF-8; remove junk entries; pin tooling to certified versions (or use `requirements-dev`). |
| F8 | **MEDIUM** | Seed creates global non-system roles: `School Admin` and `Teacher` are seeded with `tenant_id=NULL` while `is_system=False`. Per ADR-027 §5, global (`tenant_id IS NULL`) roles are reserved for system roles; non-system roles must be tenant-scoped. `identity_roles` name uniqueness remains global (`uq_identity_roles_name`), not `(tenant_id, name)` as ratified. | `seed_identity_roles.py` (no tenant_id on non-system roles); `tables.py:109` (`UniqueConstraint("name")`); ADR-027 §5 | `scripts/seed_identity_roles.py`, `app/infrastructure/persistence/identity/tables.py` | Scope seeded business roles per tenant or ratify the deviation explicitly in ADR-027. |
| F9 | **MEDIUM** | End-to-end authorization evidence is narrower than claimed: the 4 business e2e tests exercise **only `/students`** — the sole router with `require_permission`. The other 9 business routers' authorization is untested end-to-end. CI (`ci.yml`) runs only `tests/domains/ tests/application/` plus `tests/integration/` with `continue-on-error: true`, so CI does not gate the full 2,356 suite. | `tests/api/business/test_business_authorization.py` (all 4 tests hit `/students/` or `/teachers/`); `.github/workflows/ci.yml` | `tests/api/business/`, `.github/workflows/ci.yml` | Add e2e permission tests for every business router; make integration tests mandatory. |
| F10 | **LOW** | Dead code: `app/exceptions/roles.py`, `app/exceptions/permissions.py` (zero consumers in app+tests); `get_current_user_admin` dependency (zero consumers); `app/api/v1/billing.py` router unregistered (commented out in `main.py`). | grep consumers (none); `main.py` comment `# Legacy billing has model issues` | `app/exceptions/roles.py`, `app/exceptions/permissions.py`, `app/api/v1/identity/dependencies.py:200`, `app/api/v1/billing.py` | Remove dead files or wire them; register or delete the billing router. |
| F11 | **LOW** | `InfrastructureCurrentUser.has_permission()` returns `True` for `is_system` principals — a latent bypass if any future code path calls `ICurrentUser.has_permission` instead of the `AuthorizationService` (current paths use the service; verified). | `app/infrastructure/current_user.py` (`if self._is_system: return True`); no callers on business auth paths | `app/infrastructure/current_user.py` | Document the rule (never bypass via `ICurrentUser`) or remove the shortcut; keep authorization single-sourced through `AuthorizationService`. |
| F12 | **LOW** | Inert legacy columns on `app/models/user.py`: `password_hash` (sentinel-only, enforced at write sites) and `is_superuser` (defined, never read). Confusion risk for future maintenance. | `app/models/user.py:72,83`; grep `is_superuser` readers → none | `app/models/user.py` | Drop columns when the FK-anchor legacy table is finally retired. |

---

## Evidence Matrix

Every numbered claim from the ID-008 Implementation Report, with independent evidence and result.

| # | Report claim | Independent evidence | Result |
|---|---|---|---|
| 1 | Teacher provisioning via Identity (`POST /teachers`) | `app/api/v1/teachers.py:create_teacher` — Argon2 at boundary (`get_password_hasher().hash`), `CreateUserCommand`, `ActivateUserCommand`, `AssignRoleCommand(tenant_id=...)`, then `TeacherService.create(tenant_id, data)` | ✅ VERIFIED |
| 2 | Identity user created PENDING then ACTIVE | `CreateUserHandler` → `User.create` (PENDING), `ActivateUserHandler` → `user.activate` | ✅ VERIFIED |
| 3 | Credential created with hashed password | `User.create` appends `Credential` (`entities/user.py:103`); `password_credential()` at :122; auth verifies against `identity_credentials` only | ✅ VERIFIED |
| 4 | Argon2 hashing | `app/infrastructure/identity/argon2_hasher.py` — pwdlib Argon2id; no bcrypt/passlib/sha1/md5 password paths anywhere | ✅ VERIFIED |
| 5 | RoleAssignment + tenant membership (ADR-027 §4) | `RoleAssignment` entity has `tenant_id`; `AssignRoleHandler` passes `command.tenant_id`; ADR-027 ratified Option B (membership = RoleAssignment) | ✅ VERIFIED |
| 6 | AuditInfo stamped | `CreateUserHandler`/`ActivateUserHandler`/`AssignRoleHandler` all build `AuditInfo(created_at, created_by=_actor_id(...))` | ✅ VERIFIED |
| 7 | Legacy `users` row = FK anchor with sentinel `!legacy-auth-disabled` | `teacher_service.py:LEGACY_AUTH_DISABLED_HASH = "!legacy-auth-disabled"`, written at `User(...)` creation; `create_admin.py` uses same pattern | ✅ VERIFIED |
| 8 | No authentication path reads legacy hash | All reads of `password_hash` are writes (provisioning/sentinel) or column def; `AuthenticationService._authenticate` verifies `user.password_credential()` from Identity; legacy modules deleted | ✅ VERIFIED |
| 9 | 19 legacy files deleted | All 19 absent from working tree (see Legacy Removal Matrix) | ✅ VERIFIED |
| 10 | Zero consumers (import audit) | Full-repo grep: no imports, dynamic imports, string refs, or DI refs to any deleted module (see Import Audit) | ✅ VERIFIED |
| 11 | All business routers scoped via `get_current_tenant` | All 10 routers take `Depends(get_current_tenant)` | ✅ VERIFIED (but see F3/F4 — this only proves tenant presence, not permission or propagation) |
| 12 | All business endpoints authorize with `require_permission` | **Only `students.py`** (5 of 5 endpoints). 9 routers: none. | ❌ **FALSE (F3)** |
| 13 | Tenant propagation matrix — identical pattern in all 10 routers | `students`/`academic_years`/`attendance`/`programs`/`classes`/`levels`/`groups`/`enrollments`/`subjects` pass `tenant_id` into services; **`teachers` does NOT on read/update/delete** | ❌ **FALSE (F4)** |
| 14 | `seed_identity_roles.py` (super_admin, School Admin, Teacher; idempotent) | Script verified: 3 roles, permission lists, `if role is None` + `if not role.has_permission` guards → re-runnable | ✅ VERIFIED (with F8 caveat on tenant scoping) |
| 15 | Roles create/delete commit bug fix | `db.commit()` present after `role_repo.add` (roles.py:91) and after `role_repo.remove` (roles.py:187) | ✅ VERIFIED |
| 16 | 2,356 tests passing | **Executed: 2,356 collected → 2,356 passed** (27s, full `tests/` including API + integration against live Postgres :5433) | ✅ VERIFIED |
| 17 | Ruff clean | `ruff check app/` → **389 errors** (ruff 0.16.1) | ❌ **FALSE (F6)** |
| 18 | Mypy clean (694 files) | `mypy app/` → Success, no issues in **694** source files | ✅ VERIFIED |
| 19 | Compileall clean | `python -m compileall -q app tests scripts` → clean | ✅ VERIFIED |
| 20 | Alembic single head `b7e5c2a94d31` | `alembic heads` → `b7e5c2a94d31 (head)` (only head; file is untracked — see F2) | ✅ VERIFIED (head), ⚠️ migration untracked |
| 21 | OpenAPI OK | `app.openapi()` → 48 paths, no errors | ✅ VERIFIED |
| 22 | configure_mappers OK | `configure_mappers()` → OK | ✅ VERIFIED |
| 23 | No DB schema changes | `db/base.py` modified (legacy model imports dropped — declared scope); identity migration `b7e5c2a94d31` added | ⚠️ PARTIAL — schema additions are ID-006/007 identity tables; no changes to the 8 frozen BCs observed |
| 24 | No Shared Kernel changes | SK directory untracked in git (0 tracked files); no working diff vs commit is meaningful | ⚠️ **NOT MEANINGFULLY VERIFIABLE (F2)** |

---

## Legacy Removal Matrix (Section 2 — all 19 claimed files)

| # | File | Deleted | Consumers (pre-deletion, per report) | Status |
|---|---|---|---|---|
| 1 | `app/dependencies/auth.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 2 | `app/dependencies/oauth2.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 3 | `app/core/security.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 4 | `app/core/dependencies.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 5 | `app/repositories/user_repository.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 6 | `app/repositories/role_repository.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 7 | `app/repositories/permission_repository.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 8 | `app/repositories/role_permission_repository.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 9 | `app/models/user_role.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 10 | `app/models/role.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 11 | `app/models/permission.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 12 | `app/models/role_permission.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 13 | `app/exceptions/auth.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 14 | `app/exceptions/users.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 15 | `tests/repositories/test_user_repository.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 16 | `scripts/seed_admin.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 17 | `scripts/seed_permissions.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 18 | `scripts/seed_roles.py` | ✅ absent | 0 | REMOVED — CLEAN |
| 19 | `scripts/seed_role_permissions.py` | ✅ absent | 0 | REMOVED — CLEAN |

**All 19 deletions confirmed in the working tree.** ⚠️ *But these deletions exist only as uncommitted working-tree changes (`git status`: 65 total `D` entries; 0 staged) — see F1.*

---

## Import Audit (Section 3)

Scope: entire `backend/` (`app/`, `tests/`, `scripts/`) plus config files.

| Check | Result |
|---|---|
| Static imports of any deleted module (`dependencies.auth`, `dependencies.oauth2`, `core.security`, `core.dependencies`, `repositories.{user,role,permission,role_permission}_repository`, `models.{user_role,role,permission,role_permission}`, `exceptions.{auth,users}`) | ✅ **0 matches** |
| Legacy symbols (`oauth2_scheme`, `create_access_token`, `decode_token`, `hash_password`, `verify_password`, `require_super_admin`, `require_role`, `UserRole`, legacy seed names) | ✅ **0 matches** in `app/`, `tests/`, `scripts/` |
| Dynamic imports (`importlib`, `__import__`, `import_module`) of legacy modules | ✅ none (only test-local `__import__("datetime")` / `app.infrastructure.identity` — new Identity code) |
| String/config references (`.toml`, `.yaml`, `.yml`, `.cfg`, `.ini`, `.txt`, `.json`) | ✅ **0 matches** |
| Dependency-injection references (`app/infrastructure/di/`) | ✅ none reference legacy modules |

**Result: PASS — no import/DI/string path to any removed legacy module exists.**

---

## Regression Verification (Section 7 — executed, not trusted)

Executed in the live environment: Python 3.14.6 (project venv), Postgres 17 on `localhost:5433` (docker `edunova-postgres`), `.env` present.

| Gate | Claim | Executed result | Verdict |
|---|---|---|---|
| Full test suite | 2,356 tests | `pytest tests/` → **2356 passed** (18 warnings, 27s) | ✅ **VERIFIED** |
| Test collection | — | 2,356 collected (0 errors) | ✅ **VERIFIED** |
| Ruff lint | clean | **389 errors** (B008×241, I001×68, UP045×39, DTZ005×11, FURB157×7, BLE001×5, RUF022×5, PLR1711×2, PYI041×2, RET501×2, PYI034×1, RUF012×1) | ❌ **NOT VERIFIED — claim false (F6)** |
| Ruff format | — | `ruff format app/ --check` → **tool panic** (ruff 0.16.1 bug, annotation range beyond buffer) | ⚠️ **CANNOT VERIFY** (tool defect; not a code finding) |
| Mypy | clean, 694 files | `mypy app/` → Success, no issues in **694** source files | ✅ **VERIFIED** |
| Compileall | clean | `compileall -q app tests scripts` → clean | ✅ **VERIFIED** |
| Alembic heads | 1 (`b7e5c2a94d31`) | `alembic heads` → `b7e5c2a94d31 (head)` — single | ✅ **VERIFIED** |
| OpenAPI | OK | `app.openapi()` → 48 paths, imports clean | ✅ **VERIFIED** |
| configure_mappers | OK | `configure_mappers()` → OK | ✅ **VERIFIED** |
| Identity API tests | 50 + 3 provisioning + 20 auth | `test_identity_endpoints.py` + `test_business_authorization.py` → 34 passed (sub-groups; provisioning class = exactly 3 tests, business e2e = exactly 4 tests as claimed) | ✅ **VERIFIED** |
| CI parity | — | CI runs only `tests/domains/ tests/application/` + `tests/integration/` (continue-on-error); **CI would not fail on the lint state** and does not gate the full suite | ⚠️ noted (F9) |

Note: the reported "2,356" and "694" match execution exactly — strong evidence the report's numeric claims were generated from this working tree.

---

## Authorization Integration Matrix (Section 4)

Business router → `get_current_tenant` / `require_permission` / `ICurrentUser` usage (live grep):

| Router (file) | Registered in `main.py` | `get_current_tenant` | `require_permission` | Service receives tenant_id | Verdict |
|---|---|---|---|---|---|
| `students.py` | ✅ | ✅ | ✅ all 5 endpoints | ✅ | ✅ compliant |
| `teachers.py` | ✅ | ✅ | ❌ none | ⚠️ create only; read/update/delete **not** scoped | ❌ **F3/F4** |
| `attendance.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `academic_years.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `programs.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `classes.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `levels.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `groups.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `enrollments.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `subjects.py` | ✅ | ✅ | ❌ none | ✅ | ⚠️ auth only |
| `billing.py` | ❌ (commented out) | ✅ | ❌ | — | ⚠️ dead router (F10) |

Review-requested BCs without an API router (no auth surface to verify): **Finance** (billing unregistered), **Teaching**, **Admission**, **Assessment**, **Workflow**, **Scheduling** — consistent with ID-008 §10 "next steps" (FIN-008, DWP-PROGRAM-005, Teaching/Assessment/Group API layers).

`AuthorizationService` (`app/infrastructure/identity/authorization_service.py`) is the live engine: resolves effective permissions per `(user, active tenant)` from repositories, computes `is_super_admin` from the `super_admin` role name — **never** from `principal.is_system`. No legacy authorization path exists (modules deleted).

---

## Tenant Propagation (Section 5)

### Verified chain (for the 9 routers that pass tenant_id)

```
JWT access token (tenant_id claim — ADR-027 §7, issued at login; rotated by POST /tenants/switch)
  │  (jose_token.py:74-75 — claims["tenant_id"] = payload.tenant_id)
  ▼
get_current_user_dependency → InfrastructureCurrentUser.from_claims (reads tenant_id claim)
  ▼
get_current_tenant → 403 "No active tenant" if tenant_id is None (identity/dependencies.py)
  ▼
Router parameter tenant_id: str = Depends(get_current_tenant)
  ▼
Service call service.*(school_id=tenant_id)  (academic_years/programs/subjects/classes/levels/
  groups/enrollments/attendance/students)
  ▼
Repository query filter(school_id=tenant_id) / ownership check (e.g. attendance_service
  asserts group.school_id != school_id → reject)
  ▼
Business handlers (permission evaluation via AuthorizationService where required_permission
  is applied — currently only students)
```

Verified components: `PyJwtTokenIssuer._build_claims` carries `tenant_id`; `SwitchTenantHandler` is membership-gated (`list_active_by_user_and_tenant`, 403 on no assignment); `InfrastructureCurrentUser.tenant_id` frozen SK contract.

### ⚠️ Broken link — teachers

```
GET/PUT/DELETE /teachers/{id}  and  GET /teachers/
  └─ service.get(teacher_id) / service.list() / service.update() / service.delete()
       └─ TeacherRepository.get()/paginate() — NO school_id filter → ALL TENANTS
```

Any authenticated user with an active tenant can read/list/modify/delete teachers in **any** tenant (including `salary`, names, email). **Cross-tenant integrity + PII exposure — F4.**

---

## Role Seeding (Section 6)

`scripts/seed_identity_roles.py` — verified:
- ✅ Creates `super_admin` (`is_system=True`), `School Admin` (`is_system=False`), `Teacher` (`is_system=False`)
- ✅ Permission sets: super_admin/School Admin = students CRUD + `teaching.record_attendance`; Teacher = `students.view`, `students.update`, `teaching.record_attendance`
- ✅ Idempotent: `if role is None` guard on creation; `if not role.has_permission(code)` guard before `add_permission`; safe to re-run
- ⚠️ **F8**: non-system roles seeded with `tenant_id=NULL` (global) — contradicts ADR-027 §5 (global roles reserved for system roles)
- ⚠️ Permissions seeded (e.g. `teaching.record_attendance`) exceed what any current business router enforces — the only enforced code is `students.*` (F3)

---

## Architecture Matrix (Section 9)

| Reference | Status | Evidence | Compliance |
|---|---|---|---|
| ADR-025 Shared Kernel API Freeze | APPROVED | `docs/architecture/adr/ADR-025-shared-kernel-api-freeze.md`; SK untouched by ID-008 (untracked — F2) | ✅ (docs); ⚠️ SK untracked |
| ADR-026 Identity Bounded Context | APPROVED | `ADR-026-identity-bounded-context.md`; identity implementation matches (User/Role/RoleAssignment/Session/Credential/PermissionCode) | ✅ |
| ADR-027 Identity Tenant Strategy (Option B) | Ratified, FROZEN | Global users; membership solely via `RoleAssignment(User×Tenant×Role)`; `tenant_id` claim; membership-gated switch — all implemented | ✅ with **F8** deviation (global non-system seeded roles; global name uniqueness not yet per-tenant) |
| ASR-001 Architecture Stabilization Review | APPROVED (8/8 PASS) | `verification/ASR-001_ARCHITECTURE_REVIEW.md` | ✅ (baseline doc) |
| DDD / Clean Architecture | ✅ | api → application (handlers/UoW/event publisher) → domain (entities/aggregates/VOs/events) → infrastructure (repos/mappers); domain imports no framework | ✅ |
| CQRS | ✅ | `CommandHandler`/`QueryHandler` base classes; commands vs. queries separated | ✅ |
| Dependency Inversion | ✅ | Handlers depend on `IUserRepository`/`IRoleRepository` interfaces; wiring in `dependencies.py` | ✅ |
| Repository First | ✅ | Repositories behind interfaces; SK-008 IReadRepository rollout present | ✅ |
| SOLID | ⚠️ | ISP/DIP strong; **SRP/O** weakened by `app/services/*` legacy service layer alongside application handlers (dual write paths: teachers.py orchestrates handlers + `TeacherService`); OCP fine | ⚠️ mixed |

---

## Security Matrix (Section 10)

| Requirement | Result | Evidence |
|---|---|---|
| Argon2 only | ✅ | `pwdlib` Argon2id (`argon2_hasher.py`); no bcrypt/passlib/sha1/md5 password paths |
| No password leakage | ✅ | Passwords never logged; `PasswordHash` VO wraps; exceptions generic ("invalid credentials"); hashing at API boundary before persistence |
| No refresh-token leakage | ✅ | Refresh tokens stored **hashed** (SHA-256, `authentication_service._hash_refresh`); raw token only in client; sessions revoked on logout |
| No JWT secret leakage | ✅ | `SECRET_KEY` from `.env` (pydantic-settings); `.env` gitignored (`.gitignore:29`) and untracked |
| No legacy auth path | ✅ | Legacy modules deleted; zero refs (Import Audit); legacy `users.password_hash` write-only sentinel |
| No privilege escalation | ❌ | **F5** — `/roles/assign` open to any authenticated user; `super_admin` assignable; no system-role guard in `AssignRoleHandler` |
| Super-admin bypass scoped | ✅ | Bypass = `is_super_admin` (data-driven role) only (policies.py, authorization_service.py:124); super admin still acts within ambient active tenant (`RequireTenant` exact match) |
| System ≠ Super Admin | ✅ | `is_system` and `is_super_admin` are independent context fields; `principal.is_system` never bypasses policies (explicit comments + code); `get_current_user_admin` (admin gate) unused (F10) |
| Tenant isolation | ❌ | **F4** — teachers read/update/delete not tenant-scoped |

---

## Repository Audit (Section 8)

| Check | Result |
|---|---|
| No orphan identity code | ⚠️ Mostly clean; dead `get_current_user_admin` (F10); identity is untracked in git (F2) |
| No duplicate auth code | ✅ No legacy duplicate auth modules; single identity auth stack |
| No dead routers | ⚠️ `billing.py` unregistered (F10); Teaching/Admission/Assessment/Workflow/Scheduling have no routers (documented next steps) |
| No unused services | ⚠️ `billing_service.py` (its router is unregistered) — effectively dead; others consumed |
| No duplicate decorators | ✅ No duplicated route handlers found; OpenAPI builds with 48 unique paths |
| VCS hygiene | ❌ **333 uncommitted changes, 0 staged, 102 untracked files; Shared Kernel + Identity BC untracked; alembic migration untracked** (F1/F2) |

---

## Open Risks

1. **Reproducibility (critical):** nothing certified is in git. Reset/branch switch/CI checkout loses ID-008 entirely, including the identity tables migration (`b7e5c2a94d31` untracked).
2. **Cross-tenant teacher access (high):** PII (name, email, phone, **salary**) and modification rights span tenants.
3. **Privilege escalation (high):** any authenticated user can self-assign `super_admin`; immediate exploitation path.
4. **Authorization drift (high):** 9 business routers authenticate but never authorize; new BC API layers (Teaching, Assessment, Group, Finance) risk inheriting the pattern.
5. **Toolchain drift (medium):** unpinned ruff/mypy in CI + broken `requirements.txt` make "clean" claims environment-dependent and unverifiable by third parties.
6. **Ratified-model debt (medium):** global non-system seed roles vs. ADR-027 §5; per-tenant role-name uniqueness unimplemented.

---

## Final Decision

# ❌ NOT CERTIFIED

**Rationale:** The deliverable's core engineering (legacy removal, Identity provisioning, bug fix, test evidence) is real and independently confirmed, and the executed regression (2,356/2,356, mypy 694, single alembic head, OpenAPI/compileall/configure_mappers) matches the report exactly. However, certification is a claim about a controlled, reproducible, secure state, and the repository fails on all three:

- **F1/F2 — Controlled & reproducible:** the entire certified state is uncommitted; Shared Kernel and Identity BC are untracked; a fresh checkout does not contain ID-008.
- **F3/F4 — Secure:** the report's headline "all business endpoints authorize with `require_permission`" is false for 9 of 10 routers, and the teacher endpoints expose cross-tenant PII/mutation.
- **F5 — Privilege posture:** the identity API surface allows any authenticated user to self-assign the super-admin role.

**Conditions for re-certification (all required):**
1. Commit the ID-008 change-set (including identity migration) and re-run this review against the commit SHA.
2. Add `require_permission` to every business endpoint; add e2e coverage for each router.
3. Thread `tenant_id` through teachers read/update/delete (and repository filters).
4. Gate `/roles/*` endpoints (system-role protection per BR-ROLE-02) and block `is_system` role assignment.
5. Fix `requirements.txt` (UTF-8, valid pins) and resolve the 389 ruff findings or ratify a lint baseline.

---

*Review generated: 2026-08-02 · PSR-PRE-001 · Independent review board · Read-only — no source modified.*
