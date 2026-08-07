# BCMP-011 — Phase 0 Discovery Report: Next Business Context

**Sprint:** BCMP-011 — Phase 0 Discovery (READ ONLY: no implementation, no fixes, no commits, no dev-DB mutation)
**Candidate:** Academic Years BC (per ADR-028 §1 roadmap — ranked ahead of Classes; Teachers out of scope: Identity provisioning)
**Baseline:** BCMP-010 CERTIFIED (`03d2c2f`/`dcc02e3`), 11 certified contexts, 13 APPROVED ADRs (025–037), pytest 2,187/0, OpenAPI 85 paths / 116 methods, alembic single head `e4f8a1b2c9d6`
**Date:** 2026-08-06
**Status:** **STOP GATE HIT / GO GATE MET — Academic Years BC**

---

## 1. Executive Summary

The Academic Years BC is the next modernization target (ADR-028 §1 roadmap;
ranked ahead of the Classes leaf BC; Teachers permanently out of bounded-context
scope — Identity provisioning). Discovery verdict: **GO** — like Students
(BCMP-010), the context is a **single legacy surface, 0 rows, additively
modernizable** — and it is the **lowest-risk modernization to date**:

- **Single table** `academic_years` (9 cols, 0 rows) — canonical catalog,
  1:1 verbatim; **DB-unique `uq_school_academic_year (school_id, name)`
  already exists** (R-2 dual enforcement half-pre-solved — unlike Students,
  where the unique had to be created).
- **Zero certified-code coupling**: the certified Enrollment BC (BCMP-002)
  references `academic_year_id` as an **identity-only string** (its exception
  + domain service carry the ID; **no model/repository import, no FK**).
  No frozen-certified reader must be retained — the legacy
  `AcademicYearRepository`/model are consumed only by the **legacy Classes BC**
  (`class_service.py`, out of scope, ranked last) and the School ORM
  relationship.
- **Enum divergence flag (same as Students R-8)**: PG `academicyearstatus`
  labels are UPPERCASE (PLANNED/ACTIVE/CLOSED/ARCHIVED); the legacy pydantic +
  SQLAlchemy enums use lowercase member values — the ratified stack must use
  PG labels verbatim.
- **Dual-flag lifecycle risk (ADR-028 flagged “dual-flag auto-close
  logic”)**: `status` AND `is_current` coexist; the legacy service auto-CLOSES
  the previous current year when `is_current=True` is set. Must be ratified
  as a domain rule, not invented machinery.
- **R-1 DELETE is live (5th endpoint)**: `DELETE /academic-years/{id}` +
  `academic_years.delete` permission — the certified pattern rejects delete →
  guarded deactivation.
- **Zero dedicated legacy tests** (only the frozen ID-008A F3 authorization
  parametrized rows reference `/academic-years/` + `academic_years.view`).

Candidate ranking (ADR-028 §1): **Academic Years BC wins** — higher
coupling-density-adjusted fit than Classes (Classes is a leaf with academic
year FK, no certified children, lowest value) and fully additive.

---

## 2. Evidence Inventory

| # | Evidence | Location |
|---|---|---|
| E-1 | Legacy runtime: router (113 LOC, 5 endpoints), service (205 LOC), schemas (55 LOC), model (99 LOC) | `app/api/v1/academic_years.py`, `app/services/academic_year_service.py`, `app/schemas/academic_year.py`, `app/models/academic_year.py` |
| E-2 | Legacy repository (get_current, find_overlapping, find_by) | `app/repositories/academic_year_repository.py` |
| E-3 | Legacy exceptions — TWO redundant modules (`academic.py`: YearNotFoundError/OverlapError/DateError; `academic_years.py`: YearNotFoundException) | `app/exceptions/academic.py`, `app/exceptions/academic_years.py` (+`__init__` re-export) |
| E-4 | Live PG shape — 9 cols / 0 rows; PK; `ix_academic_years_school_id`; **`uq_school_academic_year` unique EXISTS**; FK→schools | psql `\d academic_years` |
| E-5 | PG enum `academicyearstatus` = PLANNED/ACTIVE/CLOSED/ARCHIVED (UPPERCASE) | psql pg_enum |
| E-6 | Child FK: `classes.academic_year_id → academic_years.id` (legacy Classes BC) | psql `\d academic_years` |
| E-7 | `enrollments` has **NO** academic_years column/FK (identity-only string in `DuplicateEnrollmentException`/`EnrollmentYear` service) | psql columns + `app/domains/enrollment/…` |
| E-8 | Seed permission family: School Admin = view/create/update/delete; super_admin informational list has NO academic_years codes; Teacher NONE | `scripts/seed_identity_roles.py` |
| E-9 | Mount: `app.main` includes router (line 64); model registered in `app/db/base.py` | grep |
| E-10 | Auth coverage (frozen ID-008A F3): `/academic-years/` in LIST_ENDPOINTS + `academic_years.view` | `tests/api/business/test_business_authorization.py` |
| E-11 | Dedicated legacy tests: **zero** (no test files for academic years service/api/schemas) | tests/ sweep |
| E-12 | Baseline gates: pytest 2,187/0; OpenAPI 85 paths/116 methods; alembic single head `e4f8a1b2c9d6`; PG 34 tables/11 enums | live re-run (BCMP-010 stage-7) |
| E-13 | Cascade risk: `AcademicYear.classes` relationship `cascade="all, delete-orphan"`; School→academic_years ALSO `cascade="all, delete-orphan"` (subjects precedent: parent-side cascade left, catalog-model child cascade removed) | `app/models/academic_year.py`, `app/models/school.py` |
| E-14 | Dual-flag auto-close: `create`/`update` with `is_current=True` demotes current → CLOSED + sets new → ACTIVE | `app/services/academic_year_service.py` |

---

## 3. Runtime status

- **Mounted**: `app.main` imports `academic_years_router` and includes it
  (64). Live OpenAPI: `/academic-years` {get, post}, `/academic-years/{id}`
  {delete, get, put} — **5 methods, DELETE present**.
- Legacy service authenticated via `require_permission("academic_years.*")` +
  `get_current_tenant` — the frozen stack already enforces tenant scoping of
  the URL-scope (ID-008A pattern).
- No circular imports; model registered in `app/db/base.py`.

## 4. Schema Matrix (live PG, 0 rows each)

| Column | Type | Nullable | Notes |
|---|---|---|---|
| id | varchar(36) | NO | PK |
| school_id | varchar(36) | NO | FK→schools, ix |
| name | varchar(50) | NO | `uq_school_academic_year` with school_id |
| start_date | date | NO | |
| end_date | date | NO | |
| status | `academicyearstatus` | NO | PLANNED/ACTIVE/CLOSED/ARCHIVED (PG labels) |
| is_current | boolean | NO | dual-flag (with status) |
| created_at | timestamptz | NO | |
| updated_at | timestamptz | NO | |

**9 columns total.** Indexes: PK + ix_school_id + uq(school_id, name). FK outbound: school only. FK inbound: classes only.

## 5. Migration Matrix

| Aspect | State |
|---|---|
| Current head | `e4f8a1b2c9d6` (BCMP-010) single head, linear |
| BCMP-011 migration | **additive**: `tenant_id` (backfill = school_id) + `version` (server_default 1) + `ix_academic_years_tenant_id`; **unique already present** (no new constraint needed); batch-mode `add_column` for sqlite chain-test parity (BCMP-010 precedent) |
| Roundtrip | upgrade → backfill assert → downgrade (cols dropped, rows intact) → re-upgrade (BCMP-010 roundtrip script pattern) |

## 6. Repository Matrix

Legacy `AcademicYearRepository` (BaseRepository): `find_by`, `find_one_by`,
`get_current` (is_current=True), `find_overlapping` (date range intersection),
`add/update/delete`. **R-4 candidate**: retain frozen for the legacy `class_service`
reader (Classes BC out of scope) — same as frozen `StudentRepository` at
BCMP-010 (R-4) and `SubjectRepository` at BCMP-009.

## 7. Tenant Matrix

- `tenant_id` missing on `academic_years` (like students/subjects pre-ADR).
- Router passes `tenant_id` via `get_current_tenant`; service scopes all
  lookups by `school_id` — service-level tenant scoping PRESENT.
- Multi-tenant correctness is app-level only today (no DB tenant column).

## 8. Authorization Matrix

| Code | Status |
|---|---|
| `academic_years.view` | School Admin — keep |
| `academic_years.create` | School Admin — keep |
| `academic_years.update` | School Admin — keep |
| `academic_years.delete` | School Admin — **REJECT (R-1)** — seed-scrub |
| super_admin | informational only (BR-AUTHZ-07 bypass); no academic_years codes in seed |
| Teacher | absent |

## 9. API Matrix

| Endpoint | Today | Decision |
|---|---|---|
| POST `/academic-years` | create (is_current bool) | keep: create → ACTIVE/PLANNED default; auto-close rule retained in domain |
| GET `/academic-years` | list (plain list) | keep: tenant-scoped list |
| GET `/academic-years/{id}` | get | keep |
| PUT `/academic-years/{id}` | update (status + is_current dual-flag) | keep: field edit + ratified transitions |
| DELETE `/academic-years/{id}` | delete | **REVT (R-1)** → guarded deactivation (PUT status → soft-terminal) |
| OpenAPI impact | 85/116 | 85/115 (same 2 paths, −1 method) |

## 10. Vocabulary Matrix (lifecycle + ratified-vocabulary risk)

- `AcademicYearStatus` legacy: lowercase member values ('planned','active','closed','archived') — **R-8**: adopt PG labels verbatim (PLANNED/ACTIVE/CLOSED/ARCHIVED); the pydantic schema uses lowercase — must be re-ratioed.
- "status" + "is_current" dual-flag: keep is_current as a legacy-parity stored attribute; **no invented status machine** (singletonize single rule: is_current=True ⇒ status ACTIVE; switch demotes previous to CLOSED).
- `AcademicYearListResponse` (items/page/pages) — legacy pagination shape, dead (list returns plain list) — retire.

## 11. Lifecycle Matrix

| Transition | Allowed |
|---|---|
| PLANNED → ACTIVE | yes (activate; is_current=True also demotes previous) |
| PLANNED → CLOSED/ARCHIVED | soft-terminal deactivation (guarded) |
| ACTIVE → CLOSED/ARCHIVED | guarded deactivation (409 while classes reference — R3) |
| CLOSED → ACTIVE | reactivate unrestrained |
| ARCHIVED → ACTIVE | reactivate unrestrained |
| non-ACTIVE → non-ACTIVE | 400 (no state machine) |

## 12. Writers / Readers Matrix

| Actor | Direction | Coupling |
|---|---|---|
| legacy router/service | writes | retired at implementation |
| certified Enrollment BC | **identity-only read of ID string** | no import, no FK → **zero-coupling** |
| `class_service` (legacy Classes BC) | reads via frozen repo `find_one_by` | R-4 frozen reader retained |
| `models/school.academic_years` | ORM relationship | parent-side cascade retained (009 precedent) |
| `models/academic_year.classes` | ORM cascade `all, delete-orphan` | **remove (R-2)** |

## 13. Cross-BC Matrix

| BC | Contract with academic_years | Status |
|---|---|---|
| Enrollment (BCMP-002, C) | identity-only `academic_year_id` string | **zero certified-code coupling** — no changes |
| Classes (legacy, uncertified) | FK + frozen repo reader + plural exceptions | retains frozen reader until Classes BC (out of scope, R-10) |
| School | ORM relationship (parent cascade) | unchanged (009 precedent) |
| Programs/Levels/Groups/… | none | untouched |

## 14. Risk Register

| ID | Severity | Risk | Disposition |
|---|---|---|---|
| R-1 | HIGH | Physical DELETE live (endpoint + `academic_years.delete` code) | Reject delete → guarded deactivation (PUT status → soft-terminal CLOSED/ARCHIVED); 409 guard; remove permission code; no DELETE route (405) |
| R-2 | MED | `AcademicYear.classes` cascade="all, delete-orphan" | Remove cascade (BCMP-009 R-2 precedent; SQLAlchemy cascade is the only path) |
| R-3 | MED | Guard target: classes is the ONLY FK child (legacy, not certified) | Guard counts any tenant-scoped class row referencing the fort-year → 409 (FK-truthful, safe even for legacy child) |
| R-4 | MED | `ClassService` (legacy) depends on `AcademicYearRepository` + plural exceptions module + legacy model | Retain frozen legacy reader + `exceptions/academic_years` module + model until Classes BC (009/010 precedent) — zero certified-code changes |
| R-5 | MED | tenant/version absent on table; additive migration must not break the 11-BC chain | additive tenant+version+ix; single head; sqlite batch parity; roundtrip both DBs |
| R-6 | MED | `academic_years.delete` permission code on School Admin | remove; keep view/create/update (3-code family); scratch seed |
| R-7 | LOW | Dual-flag status/is_current auto-close in legacy service | Ratify as domain rule: switching current auto-CLOSES previous; is_current stored legacy-parity; no status machine (single rule) |
| R-8 | LOW | Enum casing divergence (schema lowercase vs PG UPPERCASE) | Enums PG-verbatim (names = PG labels; display casing dto-only) |
| R-9 | LOW | Legacy `AcademicYearListResponse` dead pagination shape + trailing-slash auth coverage | retire dead shape; ratified surface keeps `/academic-years`+`/academic-years/{id}` (no trailing-slash) — frozen F3 test paths unchanged |
| R-10 | LOW | `exceptions/academic_year` (singular) vs `academic_years` (plural) duplicated module | claim singular (used by new stack? class_service uses plural) — modulo: keep plural frozen for class_service; singular retired/used by new stack (009 precedent kept subjects exceptions split) |

## 15. Test Parity Matrix

| Legacy legit | Dedicated test files | Result |
|---|---|---|
| academic_years api/service/schemas/model | **0** | no legacy test retirement needed |
| Frozen F3 authorization coverage | `/academic-years/` in LIST_ENDPOINTS; `academic_years.view` | stays green (path/verb unchanged) |

Target after implementation: `pytest 2,187 − 0 + N (+1)` (N domain/app/infra/api for academic_years; mirror 009/010 quantitative addition) — estimate at implementation (ADR telemetry mandatory).

## 16. Boundary Matrix

- **In**: `academic_years` table modernization, ratified API (no DELETE), lifecycle + single-rule current switching, additive columns, seed permissions, seeded .
- **Out**: classes/programs/levels/groups (legacy), Teachers (Identity), `is_current` invalidation timing (date-based auto-close logic — v1.1 candidate; recorded, NOT implemented), enrollment anchor (identity-only — no change), pagination.
- **Non-goal**: date-overlap DB constraint (impossible in PG; app-level guarantee retained + documented).

## 17. Decision Matrix

| Decision | Verdict | Precedent |
|---|---|---|
| Target BC | Academic Years BC — GO | ADR-028 §1 |
| Delete | **REJECT** → guarded deactivation; no route; remove permission | BCMP-009/010/011 R-1 |
| Uniqueness | name unique already DB-enforced; app 409 probe retained (dual) | BCMP-010 R-2 |
| Deactivate-guard | 409 on ANY tenant-scoped class row | BCMP-010 R-3 (3-child pattern) |
| Frozen readers | legacy `AcademicYearRepository` + plural exceptions + model frozen (Classes BC pending) | BCMP-009/010 R-4 |
| Migration | ADD tenant_id+version+ix only (%backfill); single head | R-5 |
| Permissions | view/create/update (3) | R-6 |
| Reference contracts | enrollments identity-only (already) — zero certified changes | R-7 |
| Enum | PG-verbatim | R-8 |
| Lifecycle | ACTIVE ↔ INACTIVE over 4-value enum; auto-close rule single | R-9 (§7) |
| Out of scope | classes/others | R-10 |

## 18. Recommendation

**STOP GATE HIT (Academic Years → GO)** per ADR-028 §1: the legacy context
surface is minimal (1 table, 9 cols, 0 rows, 5-endpoint/router/service
stack ~472 LOC), the table is DB-unique-led for name, the only FK child is
the legacy Classes BC (guard stays FK-truthful), and the certified consumers
couplings are **identity-only** (zero certified readers to freeze). Next
mission: **ADR-038 — Academic Years Domain Modernization** (governance-only,
resolve R-1…R-10) → **BCMP-011** implementation → BCMP-011R certification
(standard stage-7 pattern).

Success criteria detailed in §19 (authorization cycle, additive migration,
round-trip on throwaway, suite = baseline 2,187 − 0 + N). Program
deliverable: `verification/BCMP-011_IMPLEMENTATION_REPORT.md` at
implementation; this report is Discovery-only.

## Final Status

**VERDICT: STOP GATE HIT / GO GATE MET — Academic Years BC.**
Candidate endorsed for ADR-038 + BCMP-011 (six-phase modernisation, BCMP-010
pattern). Zero mutations this session (tree clean, `HEAD 03d2c2f`).