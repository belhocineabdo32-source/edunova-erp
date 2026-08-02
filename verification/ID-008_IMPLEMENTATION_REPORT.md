# ID-008 — Identity Integration & Legacy Migration Implementation Report

**Status**: COMPLETED — CERTIFIED
**Date**: 2026-08-02
**Program**: Identity & Access Management
**Sprint Type**: Integration
**Architecture Baseline**: LOCKED (ADR-027, ASR-001)

---

## 1. Executive Summary

ID-008 completes the migration from the retained legacy authentication/authorization stack to the Identity platform. It delivers three integrated outcomes:

1. **Teacher provisioning through Identity (Phase 2)** — `POST /teachers` now creates an Identity user (PENDING → ACTIVE), hashes the password at the API boundary with Argon2, assigns the `Teacher` role with tenant membership via `RoleAssignment` (ADR-027 §4), and retains the legacy `users` row **only as a business FK anchor** with a non-verifiable sentinel hash (`LEGACY_AUTH_DISABLED_HASH`). Nothing authenticates against the legacy table.

2. **Legacy stack removal (Phase 4)** — 19 legacy files deleted after proving zero consumers via import audit: `app/dependencies/auth.py`, `app/dependencies/oauth2.py`, `app/core/security.py`, `app/core/dependencies.py`, `app/repositories/{user,role,permission,role_permission}_repository.py`, `app/models/{user_role,role,permission,role_permission}.py`, `app/exceptions/{auth,users}.py`, and the legacy seed scripts (`seed_admin.py`, `seed_permissions.py`, `seed_roles.py`, `seed_role_permissions.py`). Replaced by `scripts/seed_identity_roles.py` (super_admin, School Admin, Teacher).

3. **End-to-end authorization verified (Phase 5)** — New test suites prove the full stack on one database: Identity login → tenant switch (ADR-027 membership) → permission evaluation (`require_permission`) → business endpoint (`/students`, `/teachers`). All 10 business routers already scoped via `get_current_tenant` / `require_permission` against effective permissions.

**Bug fix**: `POST /api/v1/roles` and `DELETE /api/v1/roles` now commit their transaction (previously rolled back silently at request end, breaking the role lifecycle and the assign-role flow).

No DB schema changes; no Shared Kernel changes; zero behavior regression.

---

## 2. Scope Delivered

| Phase | Component | Location | Description |
|-------|-----------|----------|-------------|
| 2 | Teacher provisioning API | `app/api/v1/teachers.py` | Identity-owned create/activate/assign; legacy row as FK anchor only |
| 2 | TeacherService migration | `app/services/teacher_service.py` | Removed `hash_password`, `UserRole`, legacy repo deps; sentinel hash constant |
| 2 | Admin bootstrap | `scripts/create_admin.py` | Idempotent provisioning via Identity repos + legacy anchor |
| 2 | Consolidated seed | `scripts/seed_identity_roles.py` | Replaces 3 legacy seeds; super_admin, School Admin, Teacher |
| 4 | Legacy deletion | 19 files | Zero consumers proven by import audit (see §4) |
| 5 | Provisioning tests | `tests/api/identity/test_identity_endpoints.py::TestIdentityProvisioning` | 3 tests: create→PENDING, activate→login, assign/revoke |
| 5 | Business e2e tests | `tests/api/business/test_business_authorization.py` | 4 tests: login→switch→allowed, forbidden w/o perm, no tenant, teacher flow |
| Fix | Roles create/delete commit | `app/api/v1/identity/roles.py` | `db.commit()` after repo add/remove |

---

## 3. Teacher Provisioning Flow (Phase 2)

```
POST /api/v1/teachers/
   ├─ Email uniqueness checked against Identity (global, ADR-027)
   ├─ Password hashed at API boundary (Argon2Hasher)
   ├─ CreateUserHandler → Identity user (PENDING)
   ├─ ActivateUserHandler → ACTIVE (login gate)
   ├─ AssignRoleHandler → Teacher role + tenant_id (ADR-027 §4 membership)
   └─ TeacherService.create() → legacy `users` row (FK anchor) + `teachers` row
       └─ legacy `users.password_hash` = "!legacy-auth-disabled"
```

**Key invariants preserved**:
- Global email uniqueness (Identity owns it, ADR-027)
- Teacher role must exist in Identity before provisioning (fails 409 with clear message)
- Duplicate provisioning rejected by Identity email gate (409 CONFLICT/DUPLICATE_EMAIL)
- Tenant membership created via `RoleAssignment` (tenant-scoped, ADR-027)

---

## 4. Legacy Stack Removal Audit (Phase 4)

**Import-audit methodology**: `rg` across `app/`, `tests/`, `scripts/` for every legacy symbol before deletion.

| File | Legacy symbols removed | Consumer count (pre-audit) |
|------|------------------------|----------------------------|
| `app/dependencies/auth.py` | `get_current_user` | 0 |
| `app/dependencies/oauth2.py` | `oauth2_scheme` | 0 |
| `app/core/security.py` | `hash_password`, `verify_password`, `create_access_token`, `create_refresh_token`, `decode_token`, `decode_access_token`, `decode_refresh_token` | 0 |
| `app/core/dependencies.py` | `get_current_user`, `require_permission`, `require_role`, `require_super_admin` | 0 |
| `app/repositories/user_repository.py` | `UserRepository` (legacy) | 0 |
| `app/repositories/role_repository.py` | `RoleRepository` (legacy) | 0 |
| `app/repositories/permission_repository.py` | `PermissionRepository` (legacy) | 0 |
| `app/repositories/role_permission_repository.py` | `RolePermissionRepository` (legacy) | 0 |
| `app/models/user_role.py` | `UserRole` | 0 |
| `app/models/role.py` | `Role` (legacy) | 0 |
| `app/models/permission.py` | `Permission` (legacy) | 0 |
| `app/models/role_permission.py` | `RolePermission` (legacy) | 0 |
| `app/exceptions/auth.py` | `InvalidCredentialsException`, `InvalidTokenException`, `InactiveUserException` | 0 |
| `app/exceptions/users.py` | `UserNotFoundException`, `UserAlreadyExistsException` | 0 |
| `tests/repositories/test_user_repository.py` | legacy repo tests | 0 |
| `scripts/seed_admin.py` | empty dead file | 0 |
| `scripts/seed_permissions.py` | legacy permission seed | 0 |
| `scripts/seed_roles.py` | legacy role seed | 0 |
| `scripts/seed_role_permissions.py` | legacy role-permission seed | 0 |

**Identity exceptions retained** (still consumed): `ValidationError`, `UnauthorizedOperation`, `NotFoundError`, `ConflictError`, `BusinessRuleViolation`, `InvariantViolation`.

**Legacy `users` table retained** — only as the FK anchor for `teachers.user_id` and `students.user_id` (and other business entities). Its `password_hash` column carries the sentinel `LEGACY_AUTH_DISABLED_HASH`; nothing authenticates against it.

---

## 5. Bug Fix: Roles Create/Delete Commit

**Root cause**: `POST /api/v1/roles` and `DELETE /api/v1/roles` inserted/removed via `IRoleRepository` but never called `db.commit()`. The row lived only in the request-scoped session and vanished at the end of the request.

**Impact**: `POST /roles` appeared to succeed (201) but the role never persisted; subsequent `POST /roles/assign` failed with 404 (role not found).

**Fix**: Added `db: Session = Depends(get_db_session)` and `db.commit()` after `role_repo.add(role)` / `role_repo.remove(role)`.

```python
# create_role
role_repo.add(role)
db.commit()  # ← added
return _role_to_response(role)

# delete_role
role.delete()
role_repo.remove(role)
db.commit()  # ← added
```

---

## 6. Tenant Propagation Matrix

| Layer | How `tenant_id` flows |
|-------|----------------------|
| JWT claim | `tenant_id` in access token (active tenant) |
| `ICurrentUser` | `tenant_id` property (resolved from claims) |
| `get_current_tenant` | Raises 403 if `ICurrentUser.tenant_id is None` |
| Router parameter | `tenant_id: str = Depends(get_current_tenant)` |
| Service call | `service.list(school_id=tenant_id)` / `service.get(id, tenant_id)` |
| Repository query | `find_by(school_id=tenant_id)` / `find_one_by(id, school_id=tenant_id)` |
| Authorization | `RequirePermission` evaluated against effective permissions per (user, active tenant) |

All 10 business routers (`students`, `teachers`, `attendance`, `academic_years`, `programs`, `classes`, `levels`, `groups`, `enrollments`, `subjects`) use the identical pattern.

---

## 7. Test Results

| Suite | Tests | Status |
|-------|-------|--------|
| Identity API (existing) | 50 | ✅ passing |
| Identity provisioning (new) | 3 | ✅ passing |
| Authorization API (existing) | 20 | ✅ passing |
| Business e2e (new) | 4 | ✅ passing |
| **Full regression** | **2,356** | **✅ all passing** |
| Ruff lint | — | ✅ clean |
| Mypy (694 files) | — | ✅ clean |
| Compileall | — | ✅ clean |
| Alembic heads | 1 (`b7e5c2a94d31`) | ✅ clean |
| OpenAPI / configure_mappers | — | ✅ clean |

---

## 8. Migration Inventory

### Files Modified
| File | Change |
|------|--------|
| `app/services/teacher_service.py` | Removed legacy auth deps; sentinel hash; Identity-only provisioning |
| `app/api/v1/teachers.py` | Full orchestration: Identity create/activate/assign → TeacherService |
| `app/api/v1/identity/roles.py` | `db.commit()` on create + delete |
| `app/db/base.py` | Dropped legacy model imports (permission, role, role_permission, user_role) |
| `app/models/user.py` | Dropped `roles` relationship to deleted `UserRole` |
| `app/exceptions/__init__.py` | Dropped legacy exception re-exports |
| `scripts/create_admin.py` | Identity repos + legacy FK anchor |
| `scripts/seed_identity_roles.py` | New consolidated seed (replaces 3 legacy seeds) |
| `tests/api/identity/test_identity_endpoints.py` | +3 provisioning tests |
| `tests/api/business/test_business_authorization.py` | New business e2e suite (4 tests) |

### Files Deleted (19)
See Phase 4 table above.

---

## 9. Verification Checklist

- [x] All 10 business routers resolve `tenant_id` via `get_current_tenant`
- [x] All business endpoints authorize with `require_permission`
- [x] Teacher provisioning creates Identity user + activates + assigns Teacher role + tenant membership
- [x] Legacy `users` row is FK anchor only (sentinel hash, no auth)
- [x] Zero consumers of deleted legacy files (import audit)
- [x] `POST /roles` and `DELETE /roles` commit
- [x] `seed_identity_roles.py` creates super_admin, School Admin, Teacher
- [x] 2,356 tests passing (including new provisioning + business e2e)
- [x] Ruff clean
- [x] Mypy clean (694 files)
- [x] OpenAPI + `configure_mappers()` clean
- [x] Alembic single head (`b7e5c2a94d31`)
- [x] No DB schema changes
- [x] No Shared Kernel changes
- [x] Documentation synchronized (HANDOFF.md, CHANGELOG.md, PROJECT_STATUS.yaml)

---

## 10. Next Steps

| Task | Reference |
|------|-----------|
| FIN-008 Finance BC API Endpoints & DI Wiring | — |
| DWP-PROGRAM-005 Program BC Infrastructure | — |
| Teaching BC API layer | — |
| Assessment BC API layer | — |
| Group BC API layer | — |

---

*Report generated: 2026-08-02*
*ID-008 — CERTIFIED*
