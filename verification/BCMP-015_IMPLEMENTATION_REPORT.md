# BCMP-015 — Teacher Domain Modernization: Implementation Report

**Sprint:** BCMP-015 (Business Context Modernization Program)
**Context:** Teachers
**Mode:** IMPLEMENTATION — ADR-041 (FROZEN 2026-08-11, RT-1…RT-9 ratified) exactly; no redesign, no ADR modifications, no new permissions/policy/architecture
**Repository:** `C:/Users/abdos/OneDrive/Desktop/EduNova/edunova-erp` — branch `chore/tech-003-repository-hygiene`
**Baseline:** HEAD `a7672b66fc85657e89cc757c9b51be06ec5cfc1b` (BCMP-014 STAGE-7 complete, registers 10.69.0 uncommitted) · ADR-041 FROZEN · BCMP Constitution v1.0
**Date:** 2026-08-11
**Status:** COMPLETE — ready for BCMP-015R independent certification review (ADR-041 §20)
**Commits:** **NONE** — deferred until BCMP-015 certification (STRICT RULES; zero commits before independent certification)

---

## 1. Executive Summary

ADR-041 implemented **exactly** — the Teacher bounded context is
modernized onto the certified stack (DDD aggregate + additive persistence
+ ratified lifecycle) with the live `teachers` table as the **canonical
catalog, 1:1 verbatim** (9 legacy columns + additive
`tenant_id`/`version`/`is_active` + profile carrier columns; nothing
invented, nothing dropped, nothing renamed):

- **RT-1** — hard DELETE **retired**: no DELETE route (405 verified at
  the API layer, authenticated) and `teachers.delete` **removed from the
  seed** (canonical RBAC 94 → 92: super_admin 29→28, School Admin
  57→56, Teacher 8 unchanged); the seed's convergence mechanism now
  **prunes** stale `teachers.delete` rows from legacy DBs (test-pinned).
  Replacement = **soft-terminal deactivation** via `PUT is_active=false`.
- **RT-2** — deactivation **coordinates the existing Identity suspension
  machinery**: `DeactivateUserCommand` → `User.disable()` → principal
  SUSPENDED + **ALL credentials deactivated** + `UserDisabled` — login
  gate blocked **immediately** (verified end-to-end: 401 on the
  teacher's own login). Zero new Identity domain logic.
- **RT-3** — role/membership rows **preserved and inert** while SUSPENDED
  (the Identity status gate precedes authorization — certified
  behavior; the lifecycle never touches assignments; verified: the
  membership row count is unchanged across deactivation).
- **RT-4** — Teacher BC owns the business/profile representation (the
  additive profile carriers are authoritative and mirrored from the
  anchor at provisioning); the legacy `users` row is **retained
  verbatim** as the IDENTITY/LEGACY ANCHOR (no retirement; the
  `teachers.user_id` FK and the sentinel `!legacy-auth-disabled` hash
  unchanged).
- **RT-5** — reactivation is **SAME-RECORD**: `PUT is_active=true` →
  `User.reactivate()` (the **existing symmetric domain method** —
  SUSPENDED→ACTIVE + all credentials re-activated + `UserReactivated`)
  with **no re-provisioning, no forced password reset** — the original
  credential authenticates again (verified end-to-end: same principal
  id, same teacher row, same anchor row, 1+1+1 counts unchanged).
- **RT-6** — `Teacher.is_active` is the **authoritative reporting
  source** (all reads come from the teachers table); `users.is_active`
  retired from reporting (the anchor's profile/is_active columns are
  inert legacy mirrors — INFO-01/INFO-02); single-writer mapping:
  Teacher writes teachers, Identity writes identity, the anchor is
  written only at provisioning.
- **RT-8** — `inactive -> inactive` edits rejected (400 VALIDATION — no
  status machine, no enum); `active -> active` is a no-op.
- **RT-9** — additive-only architecture discipline (ADR-028 §12):
  single new Alembic head `c2a3b4c5d6e7`, zero tables/enums/FKs/drops/
  renames, zero BCMP-013 usage, zero new permissions, zero API paths
  added (89 paths unchanged; methods 118 → 117 — the DELETE method is
  the ONLY surface delta).

**Certified-state impact:** pytest 2,478 → **2,528** (0 failures, +50
new); ruff app/scripts/alembic clean (tests/ stays at the 21-item
baseline, zero teacher-file findings); mypy 627 files clean;
compileall + configure_mappers clean; alembic **single head**
`c2a3b4c5d6e7`; OpenAPI **89 paths / 117 methods** (exactly the
ratified −1 delta); **fresh-PG roundtrip PASS** (upgrade → seed legacy
9-column row → upgrade → backfill verified → downgrade → row intact →
re-upgrade → re-backfill verified); **live-PG lifecycle smoke PASS**
(27 checks); **runtime uvicorn smoke PASS** (15 probes).

---

## 2. Governance Scope — nothing beyond ADR-041

This implementation is bounded by the frozen ADR-041 and the ratified
Board decisions RT-1…RT-9 (recorded in
`verification/ADR_041_BOARD_RATIFICATION.md`):

| Item | Act |
|---|---|
| Scope | Teacher BC modernization, Option A (in-place) — ADR-041 §10 |
| Lifecycle | deactivation ↔ SUSPENDED ↔ preserved inert role ↔ same-record reactivation ↔ business-boolean reporting (RT-1…RT-6) |
| Additive-only | ADR-028 §12 — one migration, one head, no drops/renames |
| Identity coordination | EXISTING machinery only (`DeactivateUserCommand` / `User.reactivate()`); no new Identity domain logic, no direct credential/status table writes from Teacher infrastructure |
| Non-goals (untouched) | Scheduling (BCMP-013 — reservation intact, NOT AUTHORIZED), Workflow, Universal Person, teaching-advisor stack, Finance v1.2, GroupPriceSet, ledger, gateway, arbitrary redesigns, destructive anchor removal, new status machinery |
| Frozen artifacts | ADR-041, ADR-040, Constitution, registers (10.69.0 working-tree state), all certified BCs — **zero modifications** (verified: git diff shows no ADR/register changes from this phase) |

---

## 3. Phase 1 — Identity additions (minimal additive wiring only)

The ratified termination tuple (RT-2/RT-5) is served by **existing
domain machinery** — the discovery-verified finding that
`User.reactivate()` already exists (SUSPENDED→ACTIVE + credential
re-activation + `UserReactivated`) was confirmed during implementation:

1. **`ReactivateUserCommand`** (`app/application/identity/commands.py`)
   — application-layer command, **not API-exposed** (DeactivateUserCommand
   parity; the Teacher lifecycle coordinates it).
2. **`ReactivateUserHandler`** (`app/application/identity/handlers.py`) —
   mirrors `DeactivateUserHandler` exactly: `_load_user` →
   `user.reactivate(_now())` → `repository.update(user)` (persists the
   credential reactivation via the existing delete+save path) →
   post-commit dispatch (`UserReactivated`). Zero new domain logic.
3. **Dependency getters** (`app/api/v1/identity/dependencies.py`) —
   `get_deactivate_user_handler` (previously missing — the handler
   existed but had no getter) + `get_reactivate_user_handler`, both
   wired on the per-request session/uow/publisher/dispatcher.

No Identity API surface changed (no new routes, no OpenAPI delta from
Identity). The existing login gate (status ACTIVE AND credential
active) is untouched.

---

## 4. Phase 2 — Additive migration `c2a3b4c5d6e7` (ADR-041 §8)

Single new Alembic head on `b14c2d3e4f5a` (BCMP-014). Adds to
`teachers`:

| Column | Shape | Backfill |
|---|---|---|
| `tenant_id` | VARCHAR(36) NOT NULL server_default `''` | **deterministic join**: `UPDATE teachers SET tenant_id = u.school_id FROM users u WHERE teachers.user_id = u.id` (ADR-027 — the legacy table has NO `school_id`; the anchor join IS the tenant) |
| `version` | INTEGER NOT NULL server_default `1` | (default) |
| `is_active` | BOOLEAN NOT NULL server_default `true` | `u.is_active` (legacy mirror — authoritative thereafter, RT-6) |
| `first_name` / `last_name` | VARCHAR(100) NOT NULL server_default `''` | `u.first_name` / `u.last_name` |
| `email` | VARCHAR(255) NOT NULL server_default `''` | `u.email` — **NOT unique** (uniqueness stays Identity's authority, RT-6/R-02) |
| `phone` | VARCHAR(20) nullable | `u.phone` (the anchor is the only legacy profile source) |
| `ix_teachers_tenant_id` | non-unique index | — |

No unique constraint added — `ix_teachers_employee_code` /
`ix_teachers_user_id` (unique) **pre-exist** in the live PG schema
(dual enforcement, DB half pre-solved). Downgrade drops exactly the
additive index + 7 columns.

**Fresh-PG roundtrip (throwaway `edunova_015`, dropped after):**
upgrade to `b14c2d3e4f5a` (9-column shape verified) → seed a legacy
9-column teacher row + users anchor → upgrade to head → backfill
verified column-by-column (tenant, version, is_active, profile,
phone) + index present → downgrade → additive columns gone, **legacy
row intact** → re-upgrade → re-backfill verified. **ROUNDTRIP PASS.**

---

## 5. Phase 3 — Teacher aggregate (ADR-041 §6/§10)

`app/domains/teachers/` — certified classes pattern (BCMP-012):

- **`Teacher`** (`entities/teacher.py`) — `dataclass(kw_only=True)`
  extending `AggregateRoot[TeacherId]`; 1:1 with the storage row (zero
  translation, D1). Fields: `tenant_id`, `user_id` (anchor FK),
  `employee_code`, profile carriers (`first_name`, `last_name`,
  `email` immutable via the API — Identity authority, `phone`,
  `specialization`, `qualification`, `hire_date`, `salary`),
  `is_active` (boolean ONLY — no status machine, no enum, RT-8),
  `created_at`/`updated_at`.
- **Lifecycle methods** — `create()` (lands `is_active=true`, legacy
  parity), `update()` (profile/business edits only; email has no
  mutator), `deactivate()` (soft-terminal, RT-1), `reactivate()`
  (same-record, RT-5). The Identity coordination lives at the
  **application layer** — this aggregate never touches Identity
  (single-writer discipline, RT-6).
- **Events v1** (ADR-041 §17, certified convention — tenant-aware,
  post-commit, catalog-only, zero subscribers): `TeacherCreated`,
  `TeacherUpdated`, `TeacherDeactivated`, `TeacherReactivated`.
- **`TeacherId`** (`identifiers.py`) — Shared-Kernel `Identifier`
  subclass with `Guard.against_empty` (zero Shared Kernel changes).
- **`TeacherRepository`** (port) — `get_by_id`/`exists_by_id`/paged
  `list_by_tenant` (page/page_size/search — legacy list parity)/
  `find_by_employee_code`/`add`/`update`; commit-free by contract.

---

## 6. Phase 4 — Infrastructure (ADR-041 §8/§12)

- **`teacher_tables.py`** — Core `teachers_table`, 16 columns, 1:1
  with the live table + additive columns (FKs and unique indexes live
  in PG — the core mirrors the shape only, BCMP-002…012 precedent).
- **`teacher_mapper.py`** — zero-translation `row_to_teacher` /
  `teacher_to_row`; restores `_version` AND `_base_version`
  (ConcurrencyToken P4); the tenant is written from the aggregate's
  `tenant_id` (never client-supplied).
- **`teacher_repository.py`** — `SqlAlchemyTeacherRepository`:
  tenant-scoped (`_scoped`), unscoped writes refused (ADR-028 §9),
  **optimistic locking** (`UPDATE … WHERE version = base` →
  `ConflictError`), paged count+ilike listing, commit-free (UoW owns
  transactions), employee-code probe.

---

## 7. Phase 5 — Application (ADR-041 §11)

- **Commands** — `CreateTeacherCommand` (tenant from the ambient
  `ICurrentUser`, never client-supplied; `user_id` = the anchor FK;
  employee-code dup → 409, dual-enforced by the pre-existing PG unique)
  and `UpdateTeacherCommand` (field edits + the `is_active` lifecycle
  edge).
- **Handlers** —
  - `CreateTeacherHandler`: tenant-scoped dup probe → `Teacher.create`
    → add → commit → publish `TeacherCreated`. Persists ONLY the
    Teacher row (the router already ran the certified ID-008 Identity
    chain + the anchor adapter — single commit for anchor + teacher).
  - `UpdateTeacherHandler`: 404 on missing/cross-tenant; **400
    `inactive -> inactive`** (RT-8); deactivate → **Identity FIRST**
    (`_suspend_identity`: load principal by the Identity-owned email →
    skip if already SUSPENDED (idempotent, retry-safe) → existing
    `DeactivateUserHandler` → then `entity.deactivate()`); reactivate →
    **business FIRST then Identity** (`entity.reactivate()` →
    `_reactivate_identity`: skip if already ACTIVE → existing
    `ReactivateUserHandler`). **Fail-closed ordering**: a mid-request
    failure always leaves the principal suspended (never
    active-with-business-gone — the R-01 direction); a missing
    principal is a 409 CONFLICT (provisioning invariant).
  - `GetTeacherByIdHandler` / `ListTeachersHandler` — tenant-scoped
    reads (404 parity, no disclosure; paged list preserves the legacy
    page/page_size/search/total/pages contract).
- **Queries / DTOs** — `ListTeachersQuery`, `GetTeacherByIdQuery`;
  `TeacherDTO` carries `tenant_id` + the anchor `user_id`, never
  `version` (ADR-028 P4).

---

## 8. Phase 6 — API (ADR-041 §9/§10; `app/api/v1/teachers.py`)

The router is modernized onto the certified pattern (the file-scoped
`_TeacherAnchor` shrinks to the **anchor adapter only**: `users` row
creation + the legacy-only anchor-email dup guard):

| Endpoint | Permission | Behavior |
|---|---|---|
| `POST /teachers/` | `teachers.create` | certified ID-008 chain (CreateUser → Activate → AssignRole('Teacher', tenant)) — **exactly ONE identity principal**; identity email gate (409 DUPLICATE_EMAIL); tenant-scoped employee-code gate BEFORE any provisioning (409 DUPLICATE_EMPLOYEE_CODE, zero identity rows); anchor row (sentinel, RT-4); `CreateTeacherCommand` — **ONE commit** for anchor + teacher. Response 200 (legacy parity — the ratified delta is DELETE retirement only) |
| `GET /teachers/` | `teachers.view` | tenant-scoped paged list (legacy page/page_size/search/total/pages contract preserved) |
| `GET /teachers/{id}` | `teachers.view` + ownership probe | cross-tenant 403 FORBIDDEN (ID-008A F4), missing 404 |
| `PUT /teachers/{id}` | `teachers.update` + ownership probe | field edits + lifecycle edge (RT-1…RT-6); 400 `inactive -> inactive`; 409 stale version; response 200 |
| `DELETE /teachers/{id}` | — | **un-routed → 405** (RT-1; no `teachers.delete` permission exists) |

Response contract: profile/business fields now come from the **teacher
row** (RT-4/RT-6); `user_id` stays the anchor FK; `is_active` = the
authoritative boolean; `salary` normalized to the legacy 2-decimal
display; unknown request fields rejected (422, `extra="forbid"`).

---

## 9. Authorization (ADR-041 RT-1 / §10)

- `teachers.delete` **removed** from `super_admin` and `School Admin`
  in `scripts/seed_identity_roles.py` (canonical matrix **94 → 92**:
  28/56/8). The Teacher role is unchanged (8 codes).
- The seed's convergence mechanism now **prunes** stale
  `teachers.delete` rows from legacy DBs on the next run
  (test-pinned: `test_seed_prunes_stale_teachers_delete`).
- RBAC tests updated: canonical 92; the legacy-preservation test
  retired with the code.

---

## 10. Empirical reconciliation — OpenAPI estimate vs live

| Metric | Baseline (certified) | Estimate | Live |
|---|---|---|---|
| Paths | 89 | 89 (unchanged) | **89** |
| Methods | 118 | 117 (−1: teachers DELETE) | **117** |
| Teachers surface | 5 methods | 4 (GET/POST/GET{id}/PUT) | **4** |

The identity additions are NOT API-exposed — zero OpenAPI delta from
Identity. The DELETE method is the **only** surface delta (the ratified
contract change).

---

## 11. Tests (new + updated; +50 net)

| Suite | Coverage |
|---|---|
| `tests/domains/teachers/test_teacher_domain.py` (9) | aggregate: create lands active; events (Created/Updated/Deactivated/Reactivated) with mandatory `tenant_id`; email immutability; version increments; same-record reactivation |
| `tests/application/teachers/test_teacher_application.py` (19) | handlers: dup employee-code 409; 404/cross-tenant NOT_FOUND; 400 `inactive -> inactive`; deactivation identity coordination (call order + reason); idempotent skip on SUSPENDED/ACTIVE; identity-failure propagation (fail-closed — business boolean NOT flipped); missing-principal CONFLICT; reactivation restore + skip + failure; paged/search queries |
| `tests/infrastructure/teachers/` (conftest + 10) | repository: roundtrip; tenant scoping (get/list/probe); paging+search; add/update; deactivate/reactivate roundtrip; **stale-version ConflictError**; unscoped-write refusal |
| `tests/api/business/test_teacher_anchor.py` (rewritten, 14) | provisioning invariant (1 identity + 1 anchor + 1 teacher, sentinel, additive tenant carrier); dup code 409 with zero identity rows; **DELETE 405**; update contract; 422 unknown field; cross-tenant 403; **lifecycle e2e**: deactivation → SUSPENDED + credentials deactivated + login 401 + membership preserved; reactivation → ACTIVE + credential restored + same principal/record + login restored; 400 re-affirmation; active→active no-op |
| `tests/api/business/test_business_authorization.py` (updated) | teachers migration-shape fixture; seeded teachers carry the additive carrier; `teachers.delete` pruned from the admin fixture; DELETE test → 405 |
| `tests/infrastructure/identity/test_seed_identity_roles.py` (updated) | canonical 92 (28/56/8); stale `teachers.delete` pruned |

---

## 12. INFO items

- **INFO-01 — anchor profile columns now inert mirrors.** After
  modernization, nothing reads `users.first_name/last_name/email/phone/
  is_active` for Teachers (the router reads the teacher row; Identity
  owns auth; verified zero live readers). They remain legacy mirror
  columns, written once at provisioning. `users.is_active` is **retired
  from reporting** (RT-6). Anchor retirement remains a **future
  implementation-evidence-gated act** (RT-4/RT-8 — not exercised here;
  zero retirement in this implementation).
- **INFO-02 — anchor email drift is benign.** A teacher's business
  email is immutable via the API (Identity authority), so the anchor
  mirror cannot drift in practice; the identity email gate runs before
  every provisioning (the legacy-only anchor dup guard remains as a
  raw-IntegrityError shield).
- **INFO-03 — existing access tokens remain valid until expiry.**
  RT-2 blocks NEW authentication immediately (verified 401). Already
  issued JWTs carry the claim snapshot and expire per the certified
  token policy; session revocation is Identity's separate machinery
  (out of scope — no ratified requirement).
- **INFO-04 — `t004_pg_smoke.py` is a historical runbook.** Its R-02
  DELETE assertions document the pre-ratification contract; the
  ratified lifecycle supersedes it (no live code depends on it).
- **INFO-05 — sqlite lacks PG's Numeric scale**, so `salary` is
  re-quantized to the legacy 2-decimal display at the schema boundary
  (PG native `Numeric(10,2)` parity).

---

## 13. Quality gates (final, live re-run 2026-08-11)

| Gate | Result |
|---|---|
| pytest (full suite) | **2,528 passed / 0 failed** (baseline 2,478 + 50 new) |
| ruff `app` + `scripts` + `alembic` | **clean** (tests/ unchanged at the 21-item baseline; zero teacher-file findings) |
| mypy `app` | **clean — 627 source files** |
| compileall | clean |
| `configure_mappers` | clean |
| Alembic | **single head `c2a3b4c5d6e7`** (`current == head` on the scratch) |
| OpenAPI | 89 paths / 117 methods (exact ratified delta) |
| Fresh-PG roundtrip (throwaway `edunova_015`) | **PASS** — upgrade → legacy 9-col row seeded → upgrade+backfill verified → downgrade (row intact) → re-upgrade+re-backfill verified; **scratch dropped** |
| Live-PG lifecycle smoke (`scripts/smoke_teachers_lifecycle_pg.py`) | **SMOKE PASS — 27 checks** (provisioning invariant, dup 409, tenant join, isolation, RT-1/RT-2/RT-3/RT-5/RT-8, concurrency) |
| Runtime smoke (`scripts/smoke_teachers_lifecycle_runtime.py`, real uvicorn) | **RUNTIME SMOKE PASS — 15 probes** (health/openapi, 401 unauth, admin login+switch, POST invariant, dup 409, reads, pre-login 200, deactivate → login 401, DELETE 405, re-affirm 400, reactivate → login 200, no re-provisioning) |
| Dev DB | untouched (remains at `a98ef970128f` — deployment is a separate runbook act) |
| Registers / ADR-041 / ADR-040 / Constitution | **untouched** (10.69.0 working-tree state preserved; zero commits — HEAD `a7672b6` throughout) |

---

## 14. Evidence inventory

- Migration: `backend/alembic/versions/c2a3b4c5d6e7_bcmp015_teacher_modernization.py`
- Domain: `backend/app/domains/teachers/` (aggregate, identifiers, 4 events, repository port)
- Application: `backend/app/application/teachers/` (commands, handlers, dtos, queries)
- Infrastructure: `backend/app/infrastructure/persistence/teachers/` (tables, mapper, repository)
- API: `backend/app/api/v1/teachers.py` (rewritten), `backend/app/schemas/teacher.py` (extra="forbid")
- Identity additions: `commands.py` (`ReactivateUserCommand`), `handlers.py` (`ReactivateUserHandler`), `dependencies.py` (2 getters)
- Seed: `backend/scripts/seed_identity_roles.py` (canonical 92)
- Tests: 3 new suites + 3 updated suites (see §11)
- Smokes: `backend/scripts/smoke_teachers_lifecycle_pg.py`, `backend/scripts/smoke_teachers_lifecycle_runtime.py`
- This report: `verification/BCMP-015_IMPLEMENTATION_REPORT.md`

---

## 15. Regression

Full pytest 2,528/0 covers the certified vertical (Identity/tenant-auth/
business routers) plus every certified BC (finance, classes, students,
academic years, programs, subjects, groups, enrollment, attendance,
admission, assessment, teaching, levels, sessions) — zero failures.
OpenAPI unchanged except the ratified −1 method. Alembic single head.
RBAC canonical 92 with convergence pinned. Registers/ADRs untouched.

---

## 16. Remaining findings

- BCMP-013 (Scheduling) remains **NOT AUTHORIZED** (reservation intact).
- Dev DB deployment is a separate runbook act (not performed — zero
  migrations applied to dev).
- Anchor retirement (RT-4 "retirement only if implementation evidence
  proves safe") is a future act — NOT exercised (zero retirement here,
  per the authorization).
- FROZEN-state register finalization (10.69.0 → 10.70.0 with BCMP-015
  rows) is the STAGE-7 release act — deferred until certification.

---

## 17. Verdict

**IMPLEMENTATION COMPLETE — READY FOR INDEPENDENT CERTIFICATION**

The frozen ADR-041 (RT-1…RT-9) is implemented exactly: additive
tenant-bound modernization of the Teacher catalog, soft-terminal
deactivation coordinating the existing Identity suspension machinery,
same-record reactivation through the existing symmetric domain method,
business-boolean authoritative reporting, DELETE retired (405 +
permission pruned, canonical 92), single additive Alembic head,
API surface preserved except the ratified delta. All quality gates
green, including the fresh-PG migration roundtrip and both live smokes
(handler-level and real-uvicorn HTTP). Zero commits — the tree is left
uncommitted for BCMP-015R independent certification.

✓ **BCMP-015 IMPLEMENTATION COMPLETE — certification NOT YET PERFORMED**
