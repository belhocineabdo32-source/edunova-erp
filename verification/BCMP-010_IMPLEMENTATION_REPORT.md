# BCMP-010 — Students Domain Modernization: Implementation Report

**Sprint:** BCMP-010 (Business Context Modernization Program)
**Context:** Students
**Mode:** IMPLEMENTATION — ADR-037 (APPROVED → FROZEN) exactly; no redesign, no ADR modifications
**Repository:** `~/OneDrive/Desktop/EduNova/edunova-erp` — branch `chore/tech-003-repository-hygiene`
**Baseline:** BCMP-PC-002 · BCMP-010 Discovery (STOP GATE HIT / GO GATE MET) · ADR-037
**Date:** 2026-08-05
**Status:** COMPLETE — ready for BCMP-010R independent certification review
**Commits:** **NONE** — deferred until BCMP-010 certification (STRICT RULES)

---

## 1. Executive Summary

ADR-037 implemented **exactly** — the Students bounded context is modernized
onto the certified stack (DDD catalog + additive persistence + ratified API)
with the live `students` table as the **canonical catalog, 1:1 verbatim**
(16 legacy columns; nothing invented, nothing dropped, nothing renamed):

- **R-1** — physical DELETE **rejected**: no DELETE route (405 verified live),
  no `students.delete` permission (seed scrubbed), replacement = **guarded
  deactivation** via `PUT /students/{id}` status change to a soft-terminal
  state (SUSPENDED | GRADUATED | TRANSFERRED).
- **R-2** — `student_code` uniqueness **dual-enforced**: application probe
  (409) **+ DB unique** `uq_students_school_id_student_code` created by the
  additive migration (today service-level only — race → 500; closed).
- **R-3** — deactivate-guard **409** protecting all 3 certified FK children:
  non-terminal enrollments (BCMP-002), **any** admission request (BCMP-006),
  **any** assessment roster row (BCMP-007) — raw COUNT probe → ConflictError.
- **R-4** — frozen legacy `app/repositories/student_repository.py` **retained
  read-only** for the certified admission/assessment validators — zero
  certified-code changes (ADR-029/033/034 untouched).
- **R-5** — **additive-only migration** `e4f8a1b2c9d6`: `tenant_id`
  (backfill = `school_id`), `version` (server_default 1), `ix_students_tenant_id`,
  `uq_students_school_id_student_code`. No drops, no renames, no data rewrite,
  single head. **Full PG roundtrip verified on throwaway DB.**
- **R-6** — permission family = `students.view/create/update` exactly;
  `students.delete` removed from super_admin + School Admin seed families
  (Teacher keeps view/update).
- **R-7** — reference contracts **identity-only**; aggregate never navigates
  consumers.
- **R-8** — enums ratified PG-verbatim (`gender` MALE/FEMALE, `studentstatus`
  ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED — member names ARE the PG labels;
  zero translation; DTO casing is display mapping at the schema boundary).
- **R-9** — guardian/address/email/phone stored legacy-parity attributes —
  no guardian machinery.
- **R-10** — `classes`/`academic_years`/`teachers` out of scope (recorded).

Legacy runtime retired: `app/services/student_service.py` **deleted**
(113 LOC — Discovery E-4 single-writer service; verified zero importers
after cut-over); the legacy router (114 LOC, 5 endpoints) + schemas
(74 LOC) **replaced** in place. Frozen `StudentRepository` +
`app/models/student.py` retained for the certified readers.

**Quality gates (final, live):** pytest **2,187/0** (2,097 baseline + **90** new:
15 domain + 19 application + 18 infrastructure + 23 API + 4 read-repository
contract row + 11 framework-independence walk); ruff app/scripts clean;
mypy **578 files** (app/ — 559 baseline + 19); compileall OK;
configure_mappers OK; **OpenAPI 85 paths / 116 methods**
(no students DELETE); alembic **single head `e4f8a1b2c9d6`**, dev PG at head
(`students` = 0 rows); live PG smoke PASS on throwaway DB.

---

## 2. Governance Scope — nothing beyond ADR-037

| Constraint | Compliance |
|---|---|
| No ADR modifications | ✅ ADR-037 untouched (frozen) |
| No architecture changes | ✅ Certified stack patterns only (BCMP-002…009 precedents) |
| No new ADR | ✅ |
| No commits | ✅ `git log` HEAD still `d80d560` (docs(bcmp-009)) |
| No extra functionality | ✅ 4 endpoints / 4 events / 1 table / 1 migration — exactly the ratified catalog |
| Source of truth only | ✅ ADR-037 + BCMP-010 Discovery + ADRs 025–037 + live repo/PG/git |

---

## 3. Phase 1 — Legacy Students runtime retired

**Retired (replaced/deleted):**
- `app/services/student_service.py` — **DELETED** (5-endpoint service incl.
  physical delete; the legacy runtime's only writer). Importers pre-deletion:
  `app/api/v1/students.py` only → zero consumers after cut-over (verified:
  `grep -r "services.student_service" app/ tests/ scripts/` → empty).
- `app/api/v1/students.py` — **replaced** by the ratified router (Phase 6).
- `app/schemas/student.py` — **replaced** by the ratified schemas
  (extra="forbid", PG-verbatim enums R-8, no `status` on create).

**Retained (frozen — R-4):**
- `app/repositories/student_repository.py` — frozen `StudentRepository`,
  read-only for the certified readers: `api/v1/admission.py`,
  `api/v1/assessment.py`, `application/admission/handlers.py`,
  `application/assessment/handlers.py` (same-tenant probe → 404). **Zero
  certified-code changes** (git shows no diffs in those files).
- `app/models/student.py` — frozen ORM model (used by the frozen reader +
  School relationship); **not modified** — the additive columns are applied
  by the migration only.

**Legacy tests retired:** the students surface had **zero dedicated legacy
tests** (Discovery E-13) — nothing to retire. The legacy-auth coverage tests
in `tests/api/business/test_business_authorization.py` were updated to the
ratified surface (`/students/` → `/students`; `items` → plain list) — the
frozen ID-008A F3 coverage now exercises the mounted replacement.

---

## 4. Phase 2 — Additive migration (ADR-037 R-5 / §8)

`backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py`
— revision **`e4f8a1b2c9d6`**, `down_revision = "d7a1b2c3e4f5"` (**single
head**, linear chain 9c4a7e2f6b10 → … → d7a1b2c3e4f5 → e4f8a1b2c9d6).

Upgrade adds **exactly**:
1. `students.version` INTEGER NOT NULL server_default '1' (ConcurrencyToken, ADR-028 P4)
2. `students.tenant_id` VARCHAR(36) NOT NULL server_default '' — **backfilled**
   `UPDATE students SET tenant_id = school_id WHERE tenant_id = ''` (ADR-027 mirror)
3. `ix_students_tenant_id` (non-unique)
4. `uq_students_school_id_student_code (school_id, student_code)` — R-2
   (created via alembic **batch mode**: native ALTER on PG, copy-and-move on
   sqlite — required by the shared sqlite chain test `test_identity_migration`)

**NOT created:** no tables, no enums (gender/studentstatus are the legacy PG
enums — untouched), no FKs (the 3 certified student anchors stay), no
changes to existing constraints except the added unique, no drops.

**Roundtrip verified on throwaway PG `edunova_010`** (created → exercised →
dropped):
- upgrade → `d7a1b2c3e4f5`; seeded legacy school + legacy student row
  (16-col shape, pre-modernization)
- upgrade → head: row intact, `tenant_id = 'sch-legacy'` (= school_id),
  `version = 1`; indexes = pkey + ix_school_id + ix_student_code +
  **ix_tenant_id**; constraints = pkey + school FK + **unique** ✅
- downgrade → `d7a1b2c3e4f5`: tenant_id/version columns dropped, index gone,
  unique gone, **legacy row intact** (additive-only reversal, no data loss)
- re-upgrade → head: backfill re-applied (`tenant_id = 'sch-legacy'`,
  version 1), index + unique recreated ✅
- `edunova_010` **dropped**.

**Dev PG upgraded** to `e4f8a1b2c9d6` (BCMP-009 precedent): `students` =
0 rows; `tenant_id` + `version` columns live; `ix_students_tenant_id` +
`uq_students_school_id_student_code` present; `alembic current` == head.

---

## 5. Phase 3 — Student aggregate (ADR-037 §4/§5)

`app/domains/student/` — package, `identifiers.py` (StudentId, Shared Kernel
Identifier subclass — zero Shared Kernel changes), `entities/student.py`,
`events/` (4 v1 events), `repositories/` (ABC).

**Shape:** 1:1 with the live table — 16 ratified fields + `tenant_id` +
`version`; `StudentStatus`/`Gender` = PG name-token enums verbatim (R-8,
`from_pg` name-token mapping; zero translation).

**Lifecycle — ACTIVE ↔ INACTIVE ONLY (ADR-037 §5, no status machine):**
- `Student.create(...)` → **ACTIVE** (legacy model default; the StudentCreate
  DTO carries no `status` — verified live)
- `deactivate(target)` — ACTIVE → one of SUSPENDED/GRADUATED/TRANSFERRED
  (soft-terminal; target validation `ValueError`); **idempotent** when
  already inactive; guard (R-3) enforced at application/repository layer
- `activate()` — any soft-terminal → ACTIVE; unrestrained; idempotent
- `is_active` property — the lifecycle projection (no separate column; the
  students table has NO boolean flag — Discovery §4)
- no `delete()`, no status machine, no invented transitions
- `update(...)` — field edits only; `status` is NOT an update edge
  (deactivate/activate have their own events)

**Events (ADR-037 §7):** `StudentCreated` / `StudentUpdated` /
`StudentDeactivated` / `StudentActivated` — `tenant_id` **mandatory** on all,
post-commit-only (publish after `uow.commit()`; no phantom events on
failure), catalog-only (0 subscribers today — certified consumers are repo
readers). Payloads carry PG name-tokens (`status: str`, `gender: str`).

**Anchor contract (R-7):** aggregate carries no relationship/navigation into
enrollments/admission/assessment (asserted in the domain tests).

---

## 6. Phase 4 — Infrastructure (ADR-037 §8/§9)

`app/infrastructure/persistence/student/`:

- **`student_tables.py`** — core `students_table` mirroring the PG shape
  verbatim (16 cols) + additive `tenant_id`/`version` + **inlined
  `UniqueConstraint(school_id, student_code)`** for the sqlite test schema
  (BCMP-006 precedent; the live PG constraint is created by the migration);
  `gender`/`studentstatus` via `PgEnum(..., create_type=False)` — sqlite
  compiles to VARCHAR.
- **`student_mapper.py`** — **zero translation**: `tenant_id` AND legacy
  `school_id` both written from the aggregate tenant (ADR-027 mirror —
  single writer, no drift); enums write their PG member-name verbatim;
  restores `_version` + `_base_version` (ConcurrencyToken P4).
- **`student_repository.py`** — `SqlAlchemyStudentRepository`:
  - **tenant-scoped** `_scoped()` on every query; unscoped writes → ValueError
  - **commit-free** (UoW owns transactions)
  - **version-guarded** UPDATE (`WHERE version = base` → rowcount 0 →
    `ConflictError` → 409)
  - **deactivate-guard** `count_references(tenant_id, student_id)` — raw
    read-only COUNT over **non-terminal enrollments** (`status NOT IN
    EnrollmentStatus.terminal_statuses()`, BCMP-002 value object) + **ANY
    admission_request row** + **ANY assessment_results row**, all
    tenant-filtered (cross-tenant rows never count — verified live)
  - **single writer**: only this repo writes `students`
  - `find_by_student_code` (R-2 application probe)

---

## 7. Phase 5 — Application (ADR-037 §5)

`app/application/student/` — `commands.py` (CreateStudentCommand /
UpdateStudentCommand), `queries.py` (ListStudentsQuery / GetStudentByIdQuery),
`dtos.py` (StudentDTO — no version at the boundary, ADR-028 P4), `handlers.py`.

| Requirement | Behavior |
|---|---|
| 404 tenant isolation | handler-level: `get_by_id` + `tenant_id != command.tenant_id` → NOT_FOUND (cross-tenant read/write never leaks) |
| 409 duplicate student_code | `find_by_student_code` probe on create + on update (only when code changes) → CONFLICT |
| 409 deactivate guard | ACTIVE → soft-terminal with `count_references > 0` → CONFLICT (message names all 3 consumer families) |
| 409 stale version | repo UPDATE rowcount 0 → `ConflictError` → 409 (identity exception handler) |
| 400 validation | ACTIVE → ACTIVE noop; soft-terminal → different soft-terminal → VALIDATION (no status machine) |
| Reference-only contracts | no cross-BC writes anywhere in the handlers |

Event publication: create → StudentCreated; update with fields →
StudentUpdated (+ StudentDeactivated/StudentActivated for the lifecycle
edge — both events when combined, matching the 009 precedent).

---

## 8. Phase 6 — API (ADR-037 §5/§10)

`app/api/v1/students.py` — replaced the legacy router **in place**
(`app/main.py` import unchanged — zero wiring changes):

| Endpoint | Permission | Notes |
|---|---|---|
| `GET /students` | `students.view` | tenant-scoped list, `created_at` desc |
| `POST /students` | `students.create` | 201; ACTIVE default; duplicate code → 409; extra fields → 422 |
| `GET /students/{student_id}` | `students.view` | ownership probe → **403** cross-tenant; 404 missing |
| `PUT /students/{student_id}` | `students.update` | field edits + status lifecycle edge; 409 guard; 400 inactive→inactive |
| `DELETE /students/{student_id}` | — | **NOT ROUTED → 405** (verified live, unauthenticated: 405 at routing level — no auth-first shadowing) |

**No `students.delete` permission exists anywhere** (seed scrubbed + asserted
in the API tests: `test_no_delete_permission_code_in_seed`).

Error mapping: NOT_FOUND→404, CONFLICT→409, VALIDATION→400, FORBIDDEN→403
(identity restyle), 422 (schema). `school_id` mirrors `tenant_id` in every
response (ADR-027 zero translation); ConcurrencyToken `version` never
exposed; `status`/`gender` = PG name-tokens (R-8).

---

## 9. Authorization (ADR-037 §10)

- Permission-gated endpoints via `require_permission("students.view/create/update")`
  — no others.
- **Ownership probes** (ID-008A pattern): cross-tenant get/put → 403, never
  404, never data (tested for both verbs).
- Seed (`scripts/seed_identity_roles.py`): `students.delete` **removed** from
  super_admin + School Admin; families now exactly
  `students.view/create/update` (super_admin + School Admin) and
  `students.view/update` (Teacher — unchanged). Dev-DB seed lag = INFO-1
  pattern (live DB family superseded at deployment idempotent re-run;
  recorded in PROJECT_STATUS `next:`).

---

## 10. Empirical reconciliation — OpenAPI estimate vs live

**ADR-037 §14 estimated 85 → 87 paths / 117 → 121 methods.** Live measurement
after implementation: **85 paths / 116 methods** (no students DELETE).

| Surface | Before (BCMP-009) | After (BCMP-010) |
|---|---|---|
| students | `/students/` + `/students/{id}` = 2 paths / 5 methods | `/students` + `/students/{id}` = 2 paths / **4** methods |
| totals | 85 paths / 117 methods | **85 paths / 116 methods** |

The ADR estimate counted the students surface as net-new from the pre-009
baseline (83 paths / 113 methods + 2 paths + 4 methods); in reality only the
legacy 5-method surface was **replaced** (2 paths unchanged, −1 method for
the removed DELETE). Same reconciliation pattern as ADR-036 §14 → 85/117
(INFO-2 precedent — ADR file frozen untouched; note appended to ADR_INDEX).

---

## 11. INFO items

- **INFO-1 (dev-DB seed lag — pre-existing accepted pattern):** the live dev
  DB still carries the 4-code students family (incl. `students.delete` on
  School Admin/super_admin rows) from the old seed; the ratified 3-code
  family is in the seed script and supersedes at deployment idempotent
  re-run (BCMP-PC-001 seeding practice). Recorded in PROJECT_STATUS `next:`.
- **INFO-2 (OpenAPI estimate):** see §10 — 87/121 estimate vs 85/116 live
  (ADR-036 INFO-2 precedent; ADR file frozen).
- **INFO-3 (mapper writes `created_by`/`updated_by`-style nulls):** the
  students table has no actor columns — nothing written; consistent with the
  certified Group/Subject mappers (no actor params).

---

## 12. Remaining findings

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| F-1 | LOW | `test_business_authorization` /students entries updated to the ratified surface — the frozen ID-008A F3 coverage list still contains the legacy trailing-slash siblings for OTHER unmodernized routers (`/teachers/`, `/classes/`, …) — out of scope | Future BCs retire them (Classes BC etc.) |
| F-2 | LOW | `scripts/seed_identity_roles.py` carries 5 pre-existing mypy findings (object-typed spec access, lines 169–183) — **pre-existing** (verified identical at baseline via git stash), not introduced by BCMP-010 | Out of scope; recorded |
| F-3 | INFO | `app/services/` other legacy services (academic_year/class/group/level/program/teacher/base) remain mounted for the future BCs — students' `student_service.py` was the only retirement here | Program roadmap |

---

## 13. Quality gates (final, live re-run 2026-08-05)

| Gate | Result |
|---|---|
| pytest | **2,187 passed / 0 failed** (294 warnings — same warning profile) — 2,097 baseline + 90 new |
| ruff | app/ scripts/ clean; new tests clean (frozen 11-site baseline untouched) |
| mypy | **app/ = 578 source files, 0 errors** (559 baseline + 19) |
| compileall | OK (app/, scripts/, tests/) |
| configure_mappers | OK |
| OpenAPI | **85 paths / 116 methods**; students = 2 paths / 4 methods; **no DELETE** |
| Alembic | **single head `e4f8a1b2c9d6`**; `current` == `head` (dev PG) |
| Live PG | dev DB `students` = 0 rows; additive columns/unique/index live; **throwaway roundtrip PASS** (upgrade→backfill→downgrade→re-upgrade, row intact) |
| Runtime smoke | openapi 200 / docs 200 / unauthenticated /students 401 / **DELETE 405** |

**Test decomposition (+90):** domain 15 · application 19 (create 3, update 5,
deactivate-guard 7, queries 4) · infrastructure
18 · API 23 · read-repository contract row +4 · framework-independence
walk +11 (the new `app/domains/student/` package is discovered by
`test_framework_independence` — 11 files).

---

## 14. Evidence inventory

| # | Evidence |
|---|---|
| E-1 | ADR-037 (`docs/architecture/adr/ADR-037-students-domain-modernization.md`) — FROZEN, untouched |
| E-2 | Migration `backend/alembic/versions/e4f8a1b2c9d6_bcmp010_student_modernization.py` |
| E-3 | `alembic heads` → single `e4f8a1b2c9d6`; `alembic current` on dev PG → `e4f8a1b2c9d6 (head)` |
| E-4 | Throwaway PG roundtrip transcript (upgrade/downgrade/re-upgrade; row intact) — §4 |
| E-5 | `\d students` dev PG: tenant_id + version + ix_students_tenant_id + uq_students_school_id_student_code; 0 rows |
| E-6 | `scripts/smoke_students_pg.py` — full live PG smoke runbook (SMOKE PASS: create/duplicate/update/get/list/deactivate/reactivate/3× guard 409/terminal-allowed/stale ConflictError/isolation) |
| E-7 | `app/domains/student/` (13 files) + `app/application/student/` (6) + `app/infrastructure/persistence/student/` (4) |
| E-8 | `app/api/v1/students.py` + `app/schemas/student.py` (replaced) |
| E-9 | `git status`: `D backend/app/services/student_service.py`; frozen `app/repositories/student_repository.py` + `app/models/student.py` unmodified; certified admission/assessment files zero-diff |
| E-10 | Seed `scripts/seed_identity_roles.py` — 3-code students families; no `students.delete` |
| E-11 | Tests: `tests/domains/student/test_student_domain.py` (14) · `tests/application/student/test_student_application.py` (33) · `tests/infrastructure/student/` (18) · `tests/api/business/test_students_api.py` (23) · contract row in `tests/domains/shared/test_read_repository.py` (+4) · auth coverage updates (+2) |
| E-12 | pytest full-suite run: 2,187/0 |
| E-13 | OpenAPI live: 85 paths / 116 methods, no students DELETE |
| E-14 | ruff clean (app/scripts/new tests); mypy app/ 578 files; compileall; configure_mappers |
| E-15 | Runtime smoke (openapi/docs/401/405) |
| E-16 | Git HEAD `d80d560` unchanged — zero commits |
| E-17 | ADR-037 decision matrix compliance trace (§2, §4–§9 above) |
| E-18 | `git diff` on certified BC stacks (enrollment/admission/assessment/finance/subjects) → zero changes |

---

## 15. Regression

- Full suite **2,187/0** (was 2,097/0 at baseline) — zero regressions.
- Frozen readers (admission/assessment validators via legacy `StudentRepository`)
  still pass: `tests/application/admission/` + `tests/application/assessment/`
  + `tests/api/business/test_admission_api.py` + `test_assessment_api.py`
  all green (no diffs in those files).
- Cross-BC single-writer greps hold: only the students stack writes
  `students` (frozen reader is read-only; certified BCs never write it).
- Identity/flows unaffected: `test_identity_migration` sqlite chain upgrade
  to head passes WITH the batch-mode unique (migration is sqlite-compatible).

---

## 16. Remaining Findings summary

Three recorded (F-1 legacy siblings out of scope, F-2 pre-existing seed
mypy, F-3 future BCs) — **no BCMP-010-introduced defects; no corrective
action required**. INFO-1 (dev-DB seed lag) closed at deployment per the
BCMP-PC-001 idempotent seeding practice.

---

**BCMP-010 implementation COMPLETE.** Next: **BCMP-010R — Independent
Certification Review** (READ ONLY), then stage-7 two-commit certification
(`feat(bcmp-010)` + `docs(bcmp-010)` hash-record) after approval.
