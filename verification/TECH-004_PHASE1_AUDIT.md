# TECH-004 — Teachers Legacy Runtime Retirement — Phase 1 Audit (READ ONLY)

- **Date:** 2026-08-07
- **Mode:** READ ONLY — zero code/test/schema/migration/API/ADR/register changes, zero commits
- **Authorized by:** Roadmap Reset 10.62.1 (next milestone = TECH-004; BCMP-013 NOT authorized)
- **Evidence style:** every conclusion cites file/line/importer or executable repo evidence; nothing is assumed dead "because it looks legacy"

---

## 1. Importer Audit

### 1.1 `app/services/teacher_service.py`

| Importer | Kind | Evidence |
|---|---|---|
| `app/api/v1/teachers.py:37` (`from app.services.teacher_service import TeacherService`) | production runtime (router) | grep `from app.services` → only teacher_service matched in `app/` |
| `scripts/create_admin.py:35` (`from app.services.teacher_service import LEGACY_AUTH_DISABLED_HASH`) | dev/ops script (constant only, not the class) | import line verified |

No test imports `TeacherService` (grep `TeacherService` in tests = 0 hits).

### 1.2 `app/repositories/teacher_repository.py`

| Importer | File | Evidence |
|---|---|---|
| `app/services/teacher_service.py:6,26` | production runtime (service instantiation) | constructor `self.teacher_repo = TeacherRepository(db)` |

No other production/test importer exists (grep `TeacherRepository` across `app/scripts/tests` = 2 hits, both inside teacher_service.py).

### 1.3 `app/models/user.py` (users table) importers

| Importer | Class | Kind |
|---|---|---|
| `app/repositories/teacher_repository.py` | User (join/scope) | production (via TeacherService) |
| `app/services/teacher_service.py` | User (create/update/delete) | production |
| `scripts/create_admin.py` | User (legacy anchor row for admin) | dev/ops |
| `tests/api/business/test_business_authorization.py` | User (F3 seed) | test fixture |
| `tests/factories/user_factory.py` | User | factory — **0 consumers** |

### 1.4 `app/models/teacher.py` importers

- `app/repositories/teacher_repository.py`, `app/services/teacher_service.py` (runtime), `tests/api/business/test_business_authorization.py` (fixture). **No certified BC imports it.**

### 1.5 `app/models/school.py` importers

- `scripts/create_admin.py`, `scripts/create_school.py` (dev), `tests/api/business/test_business_authorization.py`, `tests/factories/school_factory.py`. Plus 12 FK consumers schema-wide (see §5). Schools model/table is load-bearing — **not a retirement candidate**.

### 1.6 Classification summary

- **Production runtime (legacy):** teacher_service.py (1 router), teacher_repository.py (1 service). Only via the Teachers API.
- **Tests/fixtures:** test_business_authorization.py (F3 seed + tenant-isolation suite), tests/factories/user_factory.py (orphan — zero importers).
- **Scripts:** create_admin.py (imports only the sentinel constant), create_school.py.
- **Dead/unreferenced (no production importer), observed but OUT of TECH-004 mandate:** `app/services/{base,attendance,group,level,program}_service.py` — all 0 production importers (legacy-service residue from in-place replacements BCMP-003/004/005; `base_service` is imported only by those dead siblings). Listed as evidence; **not in TECH-004 scope** (charter is Teachers only).

---

## 2. Runtime Trace — Teachers API

`app/main.py:63` → `app.include_router(teachers_router)`; prefix `/teachers` (business routers have no `/api/v1` prefix).

| Op | Router fn | Service method | Repository | ORM | Table(s) |
|---|---|---|---|---|---|
| `POST /teachers/` | `create_teacher` | `TeacherService.create` (legacy anchor) + identity handlers (modern path) | `TeacherRepository.get_by_employee_code` | `User`, `Teacher` (+ `identity_users` etc. via handlers) | `users`, `teachers` |
| `GET /teachers/` | `list_teachers` → `service.list` | `teacher_repo.paginate` (joinedload user; join user scope `User.school_id == tenant_id`) | — | `users`, `teachers` |
| `GET /teachers/{id}` | `get_teacher` → `service.get_owned` | `teacher_repo.get` (join scope; cross-tenant → ForbiddenHTTP 403) | — | `users`, `teachers` |
| `PUT /teachers/{id}` | `update_teacher` → `service.update` | get_owned + attribute split (user fields vs teacher fields) | — | `users`, `teachers` |
| `DELETE /teachers/{id}` | `delete_teacher` → `service.delete` | deletes Teacher row + legacy `users` row (NOT the identity user) | `teachers.delete` | `users`, `teachers` |

All ops gated by `require_permission("teachers.{view,create,update,delete}")` + `Depends(get_current_tenant)` (snapshot `ICurrentUser.tenant_id`, TECH-003). Tenant isolation on read/update/delete uses `users.school_id` join scope (ID-008A F4; cartesian-product guard documented in teacher_repository.get).

Note: `DELETE /teachers/{id}` is the **only hard DELETE remaining in the platform** (BCMP-001..012 removed all other deletes → 405 pattern).

---

## 3. CREATE PATH — duplicate provisioning VERIFIED

`POST /teachers/` (teachers.py:55–155) executes **BOTH** paths:

1. **Modern Identity provisioning** (`create_user_handler` → `CreateUserHandler`, app/application/identity/handlers.py:199): identity user created in `identity_users` (email unique-checked via UI, ar testified `person_id` NOT passed → `person_id=None`; no Person row created; name fields do NOT exist in Identity — verified `identity_users_table` columns: id/email/username/person_id/status/version/timestamps). Then `ActivateUserCommand` (ACTIVE) then `AssignRoleCommand` with `tenant_id` (Teacher role by NAME via `role_repo.get_by_name("Teacher")`).
2. **Legacy** `service.create(tenant_id, data)` (teacher_service.py:56–95) — creates a **second, independent user dtype**: `User(school_id, first_name, last_name, email, phone, password_hash=LEGACY_AUTH_DISABLED_HASH, is_active=True)` in the legacy `users` table (UUID2, different id), flushes, then `Teacher(user_id=<legacy user id>, ...)` and commits.

**Verified duplicate provisioning:** one request ⇒ two user rows in two tables (`identity_users` + `users`), different UUIDs, same email. Uniqueness is per-table: identity dup checked first (`user_repo.exists_by_email`, 409); the legacy `db.query(User).filter(email)` re-check in `service.create` is unreachable-in-practice defense (different table than the identity check).

- UUID: each row generated independently (`str(uuid.uuid4())` defaults).
- Email lookup: identity table first; legacy re-check second.
- Password: `Argon2` hash **at the API boundary only for identity** (get_password_hasher().hash in router); legacy row gets the non-verifiable sentinel `LEGACY_AUTH_DISABLED_HASH = "!legacy-auth-disabled"`.
- School relationship: legacy `users.school_id` → schools.id; Teacher row FK → users.id (unique).
- Teacher relationship: `Teacher.user_id` (unique, NOT NULL) `ForeignKey("users.id")`.

**Conclusion:** the legacy row is the *ratified business FK anchor* (ADR bootstrap / ID-008; `users` table NOT NULL `password_hash` satisfied by sentinel); nothing authenticates against `users.password_hash` anywhere (no verifier exists in the codebase — legacy auth stack removed by TECH-002; grep `password_hash` in app → writers/readers only in legacy anchor paths).

---

## 4. Identity Integration — modern provisioning

- **User creation owner:** Identity — `CreateUserHandler` + `SqlAlchemyUserRepository` (`identity_users`).
- **Person creation owner:** Identity Persons are referenced by `person_id`, but `POST /teachers` does not materialize a person (`person_id=None`; no persons table in identity persistence — verified `tables.py`).
- **Teacher → Identity relation:** `assign_role(Teacher, tenant_id)` on the identity user = the membership; the identity user carries no business naming.
- **Legacy duplication:** `TeacherService.create` duplicates the identity responsibility of user creation for the anchor; `TeacherService.update` maintains profile fields (first/last/phone/is_active) that **have no identity carrier**; `TeacherService.delete` deletes the anchor while leaving the identity user ACTIVE with a Tenant role — asymmetric (see R-02).

---

## 5. User / School anchors

- FK graph (executable evidence — grep `ForeignKey("users.id"|"schools.id")` in `app/models`):
  - `users` children: **only** `teachers.user_id` → `users.id` (unique). No other FK into `users` (students/enrollments reference `schools.id`, not users).
  - `schools.id` children: 12 — academic_year, attendance, billing×3, class_model, enrollment, group, learning_session, level, program, student, subject, user. **Schools is structural; never removable.**
- **Frozen readers:** 7 legacy repositories remain as certified frozen readers for other routers (`admission/assessment/attendance/finance/groups/levels` import `enrollment/level/program/student/subject/group` repositories; BCMP-006/007/010 frozen-reader precedents). **None reads `users` or `teachers`** (importers of `models.teacher`/`models.user` = only teacher service/repo + fixtures/scripts as tabled in §1).
- **Dev data:** `teachers` 0 rows, `users` 1 row (create_admin admin anchor), `identity_users` 1 row — zero-data retirement surface; schema constraints (users.password_hash NOT NULL, teachers.user_id NOT NULL UNIQUE FK) remain the contract.
- Both ORMs (`models/user.py`, `models/teacher.py`, `models/school.py`) are **required anchors** — out of retirement scope; only the service/repository layer is a retirement candidate.

---

## 6. Legacy Artifact Inventory (TECH-004 scope)

| Artifact | Purpose | Production importers | Test importers | Frozen readers | Retirement candidate? | Reason |
|---|---|---|---|---|---|---|
| `app/services/teacher_service.py` | legacy CRUD + tenant gating + response mapping + sentinel constant | 1 (teachers.py) + create_admin (constant only) | 0 | 0 | **YES** (after router re-point) | last live legacy service runtime |
| `app/repositories/teacher_repository.py` | legacy repo (joinedload user, scoped paginate) | 1 (teacher_service) | 0 | 0 | **YES** (with service) | sole importer is the retired service |
| `app/api/v1/teachers.py` (router) | API contract (5 ops) | 1 (main.py) | 0 (tests hit endpoints, not module) | n/a | NO — **re-pointed in place**, contract kept | API compatibility; F3 rows |
| `app/schemas/teacher.py` | DTOs (Create/Update/Response/List) | teachers.py, teacher_service.py | 0 | n/a | NO | API contract |
| `app/models/teacher.py` | ORM `teachers` (business data) | service+repo, F3 fixture | F3 | n/a | **NO — retained** | business FK anchor; API fields |
| `app/models/user.py` | ORM `users` (anchor + NOT NULL password_hash) | service, repo, create_admin, F3, user_factory | F3 | n/a | **NO — retained** | FK anchor (teachers.user_id); sentinel hash documented |
| `LEGACY_AUTH_DISABLED_HASH` | sentinel for NOT NULL | teacher_service, create_admin | 0 | n/a | retained while `users` exists | schema constraint satisfied |
| `tests/factories/user_factory.py` | factory | **0 (itself only)** | 0 | n/a | **YES — orphan** (deletion candidate at implementation) | verified: grep `UserFactory` imports = the file itself |
| `scripts/create_admin.py` legacy-anchor block | admin anchor row | dev/ops | — | — | **retain** (dev provisioning) | ID-008 bootstrapping documented |
| dead legacy services (`base/attendance/group/level/program`) | legacy services left by BCMP-003/004/005 in-place replacement | **0 production** | 0 | 0 | OUT OF SCOPE (documented) | TECH-004 = Teachers only |

**Counts:** artifacts tracked = 9 (2 service-lite candidates + 1 orphan factory + 5 retained + sentinel); 0-importer candidates *today* = 1 (`user_factory.py`); service/repo = 1 importer each (retirement = router re-point first ⇒ then 0).

---

## 7. Test / Fixture Audit

| Test set | Dependency | Classification | Evidence |
|---|---|---|---|
| `test_business_authorization.py` `TestTeacherTenantIsolation` (F3) `_seed_teacher` seeds School+User+Teacher rows; `_admin_token` = identity provision + login + switch; asserts cross-tenant list/get/update/delete → 403/404/200 semantics | legacy models/rows + identity | **must retain** (API contract tests; keep green after re-point; legacy seed supports them — `users`/`teachers` tables retained) | file lines 429–560 |
| F3 frozen rows (POST /teachers/ 401/403 promiscuity, lines 314–366) | router only | **must retain** | — |
| `tests/factories/user_factory.py` | legacy User | **delete candidate** (0 importers) | grep |
| Identity authz tests (`test_identity_*`, teaching domain tests) | no `teachers`/`users` tables | untouched | — |
| **No test imports `TeacherService`** | — | retirement breaks 0 tests directly | grep |

Full suite: 2,403/0 baseline; the 3 F3 groups are the sole contact points and survive unchanged (tables/models retained).

---

## 8. Boundary Audit (evidence-based classification)

- **A existing modernizable BC?** No — Teacher data has no DDD aggregate/application layer; certified neighbors (Teaching BC, Assessment) reference teacher_id / teacher_name as **plain strings** (`app/domains/teaching/entities/lesson.py:35-36`; no FK; no `teacher_id` column in any model beside `teachers.user_id`) — evidence that Teachers outsourcing Identity is already the ratifiable architecture (ADR-027/ID-008).
- **B platform integration concern?** Partial — provisioning is Identity-owned (ID-008 ratified, verified §3/§4).
- **C new BC requiring BCMP?** No (option-D exhausted; Teacher legacy anchor ratified).
- **D narrow legacy-runtime retirement?** **YES** — the searchable, single legacy runtime = service/repository classes behind one router; data tables + models + API contract retained; no schema migration; no BC redesign.

**Conclusion: D — narrow legacy-runtime retirement → vehicle = TECH-004 as chartered.**

---

## 8. Risk Register

| ID | Finding | Evidence | Risk | Impact | Recommended disposition (implementation, NOT this phase) |
|---|---|---|---|---|---|
| R-01 | Duplicate user rows: identity_users + users both created per teacher (different UUID, same email) | §3 verified | LOW (division of roles ratified: identity=credentials, users=FK anchor) | split-brain on email2 (identity-only uniqueness live) | Retention as-is; document anchor contract in retirement checklist; no change |
| R-02 | DELETE removes legacy anchor user but leaves identity user ACTIVE + Teacher role + valid credentials (can login: Teacher role has students/attendance/classes view perms) | teacher_service.delete vs router delete (no identity call) | MEDIUM-HIGH (behavioral) | orphan principal with live perms | TECH-004 must align semantics: either deactivate identity user on teacher delete (additive) or F3-documented limitation — decision deferred to implementation ADR-free note |
| R-03 | Profile fields (first/last/email/phone) exist ONLY in legacy users | identity_users has no name cols (§3) | MEDIUM | API response to get empty/stale if anchor | Keep anchor mapping (TeacherResponse from teacher.user) — no data migration path exists yet; contractual |
| R-04 | Legacy `users.password_hash` NOT NULL with sentinel | model + schema | LOW | none (nothing authenticates; TECH-002 removed legacy auth) | keep sentinel; do not "fix" |
| R-05 | `Teacher.user_id` FK (UNIQUE) blocks users-table removal without re-pointing | models/teacher.py | HIGH if data migration attempted | schema change forbidden in race | none — tables retained; doc anchor as ratified consumer |
| R-06 | API contract (5 ops incl. hard DELETE; response DTO) must not change shape | schemas/teacher.py | MEDIUM | client breakage | re-point router in place; OpenAPI paths/methods unchanged
| R-07 | F3 tenant-isolation suite + frozen rows depend on legacy seed | §7 | LOW | test regressions | keep seed; re-run 2,403 suite + focused F3 |
| R-08 | 409 dual-email semantics (identity check precedes; legacy re-check 2nd) | router 131-144 | LOW | behavior drift if rechecks removed | verify identity 409 kept on re-point |
| R-09 | `teachers` table is a **0-row** model; deleting teacher rows never touched paths; unit is_active semantics topline vs identity | dev count 0 | LOW | — | re-verify at implementation; document |

Total risks: 9 (1 HIGH, 2 MEDIUM-HIGH/MEDIUM+, 6 LOW). None of them BLOCK retirement of the service/repository layer.

---

## 9. Decision Matrix (evidence done — selection deferred to implementation approval)

| Criterion | Option A retire legacy runtime (TECH-004) | Option B full Teachers BC (BCMP) | Option C platform integration only (no retirement) |
|---|---|---|---|
|---|---|---|---|
| DDD ownership | keep ratified (Identity provisioning) | would re-own teacher to new aggregate (BC redesign) | status quo (keeps legacy layer) |
| Clean Architecture | service layer drops legacy; router → ratified seams | bigger build | legacy dependency persists |
| Migration risk | low (no schema, empty table, anchor/stay) | high (new aggregate, migrations) | none |
| Backward compatibility | contract preserved | breaks contract surface | preserved |
| Identity compatibility | YES (provisioning stays) | requires identity split | partial |
| Tenant isolation | preserved (users.school_id join) | new tenant mapping (needs work) | preserved |
| Certification impact | F3 re-run of routine + focused | full BCMP lifecycle (Council) | none |
| Implementation scope | narrow (service+repo+factory + tests) | B+C+Δ+ADR+) | none |

**Every criterion weights Option A** for the chartered intent (retire runtime, no BC rewrite, no schema, no ADR). Option B is explicitly not authorized (BCMP-013 not authorized; no BCMP charter). Option C preserves the legacy layer — it contradicts the mandated milestone (retire legacy runtime) and leaves the last legacy service live.

---

## 10. STOP-CONDITION CHECK

| Condition | Status |
|---|---|
| ownership unclear? | NO — Identity owns provisioning (ID-008); legacy layer is anchor+retirement |
| modern identity path incomplete? | NO for users/roles; profile names intentionally without identity carrier (retained anchor); no blocker for service-layer retirement |
| deleting legacy runtime requires BC redesign? | NO — re-point router in place, retain tables/models/contract |
| certified BC depends on the runtime? | NO — certified BCs use teacher_id as strings or frozen repos NOT involving teachers/users tables |
| Teacher/User relationship understood? | YES — unique FK anchor, sentinel hash, tenant via users.school_id |
| ADR decision required? | NO for retirement itself (no ADR-040; decision matrix A is chartered by the roadmap decision); R-02 delete-semantics choice is an implementation decision, not an ADR |

---

## 11. Required Output — this file only

`verification/TECH-004_PHASE1_AUDIT.md` (this report). No registers changed, no ADR, no code, no tests, no commits. Read-only compliance verified (git status unchanged except governance files pre-existing).

---

# FINAL REPORT

| Field | Result |
|---|---|
| Production legacy runtime | `app/api/v1/teachers.py` (+ main.py) → `app/services/teacher_service.py` → `app/repositories/teacher_repository.py` (+ legacy `users`/`teachers` tables) — the **only live legacy service runtime** in the platform; 5 ops / 2 paths |
| Legacy artifacts (TECH-004 scope) | 9 tracked (service, repository, router, schema, 2 models, sentinel, factory, scripts) |
| 0-importer candidates | 1 today (`tests/factories/user_factory.py`); +2 after router re-point (teacher_service/teacher_repository) |
| Frozen artifacts | 7 legacy repositories as certified frozen readers for other BCs (attendance/enrollment/group/level/program/student/subject) — not part of TECH-004 |
| Duplicate provisioning risk | **VERIFIED** — one POST /teachers creates identity user + legacy anchor user (different UUIDs, same email; sentinel hash) — ratified split, documented |
| Teacher/User relationship | `teachers.user_id → users.id` UNIQUE FK; tenant scoping via `users.school_id`; profile fields live only in legacy `users` |
| Identity integration | Identity owns users (identity_users) + credentials (Argon2) + roles (Teacher role w/ tenant) — onboarding complete; anchor row is the load-bearing business holder |
| Risk count | 9 (R-01…R-09; 1 HIGH — orphan identity principal on teacher DELETE, implementation-time decision) |
| Recommended vehicle | **TECH-004 (Option A) — narrow legacy-runtime retirement** (re-point router in place; retain tables/ORMs/DTOs/API contract; delete service/repository/factory; no migration, no ADR) |
| Decision | **GO** — no STOP condition triggered (all 6 conditions resolved by evidence); data = 0 rows; certified BCs untouched; F3 known; implementation begins only after this audit is verified |

**Final Verdict:**

# ✓ TECH-004 PHASE 1 AUDIT COMPLETE

Blocked conditions: none. Next (when directed): TECH-004 Phase 2 (implementation) — router re-point to ratified seams, retirement of service/repository/factory, DELETE-semantics decision (R-02), F3 re-run, full regression certification.