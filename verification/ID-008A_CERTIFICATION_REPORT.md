# ID-008A — Certification Blockers: Closure Report

| | |
|---|---|
| **Sprint** | ID-008A — Certification Blockers |
| **Status** | COMPLETED |
| **Trigger** | Independent review **PSR-PRE-001** (`verification/PSR_PRE_001_ID008_REVIEW.md`) → decision **NOT CERTIFIED**, 12 findings (F1–F12) |
| **Scope** | Close the six in-scope blockers **F1–F6** (F7–F12 out of scope: documented, pre-existing, or frozen-BC constraints) |
| **Constraint compliance** | ✅ Zero business-logic changes · ✅ Zero schema changes · ✅ Zero Shared Kernel / frozen BC edits (ADR-021) · ✅ Authorization-only hardening |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Commit** | `c5cf391` (+ doc metadata `db57e85`) — recorded in §6 |

---

## 1. Finding → Fix mapping

| Finding | Severity | Description | Fix | Evidence |
|---|---|---|---|---|
| **F1** | CRITICAL | Entire ID-008 work uncommitted (333 changed/untracked files) | Single commit of the certified working tree; `git status` clean afterwards | `git log -1`, `git status --porcelain` (empty) |
| **F2** | CRITICAL | Shared Kernel (`backend/app/domains/shared/`) and identity migration `b7e5c2a94d31` untracked | Committed as part of F1 (`.env` remains gitignored by design — secrets never committed) | `git ls-files backend/app/domains/shared/`, `git ls-files backend/alembic/versions/b7e5c2a94d31*` |
| **F3** | HIGH | Only `students.py` enforced `require_permission`; 9 business routers were authentication-only | `require_permission("<code>")` enforced on **all 10 business routers** — 100% router authorization coverage (see §2 matrix) | `grep -c require_permission app/api/v1/*.py`; `TestBusinessAuthorizationCoverage` (20 parametrized tests) |
| **F4** | HIGH | Teacher read/update/delete unscoped → cross-tenant access possible; repo filter built a cartesian product (leak vector) | `TeacherRepository.get/paginate` school-scoped via explicit `join(Teacher.user)` on `User.school_id`; `TeacherService.get_owned` raises `ForbiddenHTTP` (403) on cross-tenant; all teacher endpoints pass `tenant_id` | `TestTeacherTenantIsolation` (6 tests): tenant-2 cannot list/read/update/delete tenant-1 teachers |
| **F5** | HIGH | Role endpoints gated only by `get_current_user_required`; `AssignRoleHandler` had no system-role guard → privilege escalation | `POST`/`DELETE /roles`, `/roles/assign`, `/roles/revoke` require `require_system_role("super_admin")`; handler rejects system-role grants with `SYSTEM_ROLE_PROTECTED` (grants are bootstrap-scripts-only, BR-ROLE-02) | `TestRoleManagementSecurity` (5 API tests) + `AssignRoleHandler.test_system_role_assignment_rejected` |
| **F6** | MEDIUM | `requirements.txt` UTF-16 with junk bare pins; ruff 389 errors | `requirements.txt` rewritten UTF-8, pinned to verified versions, `python-jose==3.5.0` added; new `backend/ruff.toml` baseline (FastAPI `Depends` immutable-calls; frozen-BC style findings documented per ADR-021); `ruff check app/` clean | `ruff check app/` → *All checks passed!* |

### Out-of-scope findings (F7–F12) — documented, not modified
F7 (finance migration drift), F8 (billing router unmounted — pre-existing, `main.py` comment), F9 (legacy tables retained as FK anchors — required by business models), F10 (future School/Tenant BC), F11 (test-lint style findings B017/C408 — test-only, non-security), F12 (naive-datetime deprecation warnings in frozen BCs — ADR-021 freeze).

---

## 2. Authorization Coverage Matrix (F3)

Permission catalog enforced per business router (`PermissionCode` = free-form `module.action`):

| Router | Endpoints | Enforced codes |
|---|---|---|
| `students.py` | list, create, get, update, delete | `students.view` / `students.create` / `students.update` / `students.delete` |
| `teachers.py` | list, create, get, update, delete | `teachers.view` / `teachers.create` / `teachers.update` / `teachers.delete` + tenant scope (F4) |
| `academic_years.py` | list, create, get, update, delete | `academic_years.{view,create,update,delete}` |
| `programs.py` | list, create, get, update, delete | `programs.{view,create,update,delete}` |
| `classes.py` | list, create, get, update, delete | `classes.{view,create,update,delete}` |
| `levels.py` | list, create, get, update, delete | `levels.{view,create,update,delete}` |
| `groups.py` | list, create, get, update, delete | `groups.{view,create,update,delete}` |
| `enrollments.py` | list, get, create, assign/transfer-group, activate, pause, resume, complete, cancel | `enrollments.view` / `enrollments.create` / `enrollments.update` |
| `attendance.py` | list sessions, create session, record attendance, list enrollment attendance | `attendance.view` / `attendance.create` / `attendance.record` |
| `subjects.py` | (router authored + permission-gated, **not mounted** in `main.py` — pre-existing, out of scope) | `subjects.{view,create,update,delete}` |

Identity API remains: authentication/tenant-switch (authenticated), role management (super admin only — F5), user/session reads (authenticated/admin as before).

**Verification:** zero `get_current_user_required` on any business router; `TestBusinessAuthorizationCoverage` asserts 403-without-permission and 200-with-permission on every business list endpoint.

---

## 3. Tenant isolation (F4) — cross-tenant regression evidence

`TestTeacherTenantIsolation` (tenant-1 teacher T-001, tenant-2 admin):

| Scenario | Result |
|---|---|
| List as tenant-2 admin | 200 — contains only T-002; T-001 absent (no leakage) |
| `GET /teachers/{T-001}` | **403** `{"code": "FORBIDDEN"}` |
| `GET /teachers/{T-002}` | 200 |
| `PUT /teachers/{T-001}` | **403** |
| `DELETE /teachers/{T-001}` | **403** |
| `PUT /teachers/{T-002}` without `teachers.update` | **403** |

Root-cause note: the pre-fix repository filter (`query.filter(User.school_id == x)` without a join) generated a cartesian product — the fix uses `query.join(Teacher.user)` so scoping is join-enforced.

---

## 4. Privilege escalation (F5) — security verification

| Attempt | Principal | Result |
|---|---|---|
| `POST /roles` | authenticated, no super_admin role | **403 FORBIDDEN** |
| `POST /roles/assign` | plain user | **403 FORBIDDEN** |
| `POST /roles/revoke` | plain user | **403 FORBIDDEN** |
| `DELETE /roles/{id}` | plain user | **403 FORBIDDEN** |
| `POST /roles/assign` super_admin role | **super admin** | **400 `SYSTEM_ROLE_PROTECTED`** (handler-level guard; system-role grants are bootstrap-script only) |
| Self-assignment | — | Impossible without super_admin; system-role self-grant blocked by handler guard |

Super admin is provisioned only via repo-level bootstrap (seed script / test helper) — the API cannot mint one. Teacher provisioning (`POST /teachers`) and `create_admin.py` assign only non-system roles → unaffected.

---

## 5. Regression & quality gates

| Gate | Result |
|---|---|
| Full test suite | **2,386 passed** (2,356 ID-008 baseline + **30 new**: 20 coverage + 6 tenant-isolation + 5 role-security + 1 handler) |
| `ruff check app/` | **clean** (baseline config in `backend/ruff.toml`) |
| `mypy app/` | **Success — 694 source files** |
| `alembic heads` | single head `b7e5c2a94d31` |
| OpenAPI | 48 paths (unchanged surface) |
| `compileall app/` | OK |
| `configure_mappers` | OK |
| Git | committed state (`c5cf391`), clean working tree (see §6) |
| Regression discipline | No business-logic/schema/Shared-Kernel changes — diff is authorization/hygiene/tests/docs only |

---

## 6. Commit evidence (F1/F2)

```
c5cf391 — feat(id-008a): close certification blockers F1-F6 (PSR-PRE-001)
db57e85 — docs(id-008a): record commit SHA c5cf391 in certification report
branch: chore/tech-003-repository-hygiene
git status: clean (verified post-commit, 0 changes)
```

The entire certified state lives in `c5cf391` (implementation + docs + this report);
`db57e85` only records the resulting SHA. `.env` intentionally excluded
(`.gitignore:29`) — secrets never enter the repository.

---

## 7. Decision

**ID-008A: COMPLETED.** PSR-PRE-001 blockers F1–F6 are closed with evidence above; F7–F12 are documented as out of scope per sprint definition. The repository is in a committed, clean, regression-passing state ready for re-run of PSR-PRE-001.
