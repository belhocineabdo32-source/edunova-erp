# BCMP-011R — Academic Years Certification Review (Independent)

**Sprint:** BCMP-011R (Independent Certification Board)
**Target:** Academic Years BC
**Reference:** ADR-038 (FROZEN) · BCMP-011 Discovery · BCMP-011 Implementation Report
**Mode:** READ ONLY — zero code/schema/migration/format/refactor/commit changes
**Date:** 2026-08-06
**Verdict:** **PASS — 0 findings (3 INFO)**
**Baseline:** HEAD `03d2c2f` (BCMP-010 stage-7) — unchanged throughout this review

---

## 1. Scope & Independence

The reviewer did not participate in the BCMP-011 implementation. All gates
were re-executed independently against the live repository, the live dev
PostgreSQL, and a freshly created throwaway PostgreSQL database
(`edunova_011r` — created, exercised, dropped). Implementation claims were
never trusted; every claim in the implementation report was re-derived.

Certification baseline (exclusive): ADR-038 (frozen), BCMP-011 Discovery,
BCMP-011 Implementation Report. Nothing else was used to judge scope.

## 2. Verdict summary

| Checklist (ADR-038 §14) | Result | Evidence |
|---|---|---|
| 1. Git/scope: zero commits; tree = BCMP-011 + governance; ADR frozen | ✅ | E-01 |
| 2. Legacy retirement; frozen reader zero-diff; singular exceptions disposition | ✅ | E-02, E-11 |
| 3. Migration additive-only; single head; roundtrip re-executed; dev 0 rows | ✅ | E-03, E-04, E-05 |
| 4. Close-guard 409; row stays ACTIVE; cross-tenant never counts | ✅ | E-06, E-07 |
| 5. Dual-flag rule R-7 (switch demotes; create PLANNED; reactivate; 400 inactive→inactive) | ✅ | E-08, E-12 |
| 6. Uniqueness/overlap/invalid-dates (409/409/400) | ✅ | E-06, E-07 |
| 7. API: 4 endpoints; no DELETE 405; probes 403/404; mirror; no version; extra=forbid; PG tokens | ✅ | E-09, E-10 |
| 8. Permissions: exactly 3 codes; zero `academic_years.delete` | ✅ | E-02, E-13 |
| 9. OpenAPI measured 85 paths / 115 methods — estimate matched EXACTLY | ✅ | E-09 |
| 10. Quality gates (pytest arithmetic, ruff, mypy, compileall, configure_mappers, single head, runtime smoke, dev untouched) | ✅ | E-05, E-09, E-14 |
| 11. Regression: full suite green; F3 rows unchanged; certified zero-diff; live PG smoke | ✅ | E-14, E-15, E-16 |
| 12. Reports present; ADR-038 unmodified | ✅ | E-17 |

**Total checks: 34 · Passed: 34 · Failed: 0 · Informational: 3 (INFO-1…3)**

---

## 3. Evidence inventory

### E-01 — Git/scope (ADR-038 §14 item 1)
- Command: `git rev-parse HEAD`; `git status --short`
- Observed: HEAD = `03d2c2f8c2c2429330f92e002b5cfcd46005342b` (BCMP-010
  stage-7 docs commit). **Zero BCMP-011 commits.** Working tree =
  BCMP-011 implementation files (untracked/modified/deleted) + governance
  artifacts (ADR_INDEX/CHANGELOG/HANDOFF/PROJECT_STATUS/ADR-038/Discovery/
  Implementation reports) + graphify-out (excluded). No unrelated files.

### E-02 — Legacy retirement + permissions (items 2, 8)
- Commands: `grep -rn "academic_year_service" app/ tests/ scripts/`;
  `grep -rn "exceptions.academic\b" app/ tests/ scripts/`;
  `grep -n '"academic_years' scripts/seed_identity_roles.py`;
  `grep -rn "academic_years.delete" app/ tests/ scripts/`
- Observed: deleted `academic_year_service.py` — **0 importers**; deleted
  singular `exceptions/academic.py` — **0 importers** (its only consumer
  was the retired service; disposition consistent with the 009 subjects
  precedent — ADR-038 R-4 verdict text). Seed contains **exactly**
  `academic_years.view` / `academic_years.create` /
  `academic_years.update` (lines 86–88, School Admin) and **zero**
  `academic_years.delete` anywhere (only docstring/test mentions of its
  absence). super_admin/Teacher carry no academic-years codes (ADR-038 §10
  unchanged).

### E-03 — Migration source audit (item 3)
- File: `backend/alembic/versions/f6b1a2c3d4e5_bcmp011_academic_year_modernization.py`
- Observed: `revision = "f6b1a2c3d4e5"`, `down_revision = "e4f8a1b2c9d6"`
  (BCMP-010 head). upgrade() = add `version` (INTEGER NOT NULL server_default
  1) + add `tenant_id` (VARCHAR(36) NOT NULL server_default '') + backfill
  `UPDATE academic_years SET tenant_id = school_id WHERE tenant_id = ''`
  + create `ix_academic_years_tenant_id`. downgrade() = drop index + both
  columns. **No tables, no enums, no FKs, no drops, no renames, no unique**
  (`uq_school_academic_year` pre-exists — R-2).

### E-04 — Alembic single head + chain (items 3, 10)
- Commands: `alembic -c <011r.ini> upgrade head`; `alembic -c <011r.ini>
  current`; `alembic heads`
- Observed (throwaway `edunova_011r`): chain `… e4f8a1b2c9d6 ->
  f6b1a2c3d4e5` runs; `current` = `f6b1a2c3d4e5 (head)`. Repo:
  `alembic heads` = **single head** `f6b1a2c3d4e5`. Dev DB
  (`edunova.alembic_version`) = `f6b1a2c3d4e5` — **current == head**.
  Shared sqlite chain test `test_identity_migration` — **1/1 PASS**
  (upgrade to head on sqlite, incl. f6b1a2c3d4e5).

### E-05 — Roundtrip re-executed (item 3)
- Commands: on throwaway `edunova_011r` — upgrade → seed 9-column legacy
  row → `\d academic_years` → downgrade -1 → select row/columns → upgrade
  → select row/columns/indexes → `DROP DATABASE edunova_011r`
- Observed:
  1. upgrade → 11 columns; `ix_academic_years_tenant_id` +
     `uq_school_academic_year` + FK anchors live;
  2. legacy row `ay-leg` (school_id `sch-leg`, status ACTIVE,
     is_current t) inserted via raw SQL with 9 columns;
  3. `downgrade -1` → 9 columns; row **intact**
     (`ay-leg | sch-leg | 2024-2025 | ACTIVE | t`);
  4. `upgrade` → **backfill re-run**: `ay-leg` now carries
     `tenant_id = sch-leg`, `version = 1`; index recreated; unique
     retained.
- Both throwaway DBs (`edunova_011`, `edunova_011r`) verified **dropped**
  afterward; dev `edunova` intact.

### E-06 — Live PG smoke re-run (items 4, 6, 11)
- Command: `DATABASE_URL=…edunova_011r PYTHONPATH=. ./.venv/Scripts/python
  scripts/smoke_academic_years_pg.py` (real app classes)
- Observed: **SMOKE PASS** — create (PLANNED / ACTIVE-as-current),
  duplicate-name 409, overlap 409, invalid dates 400, update, get, list
  (start_date desc), close → CLOSED, reactivate → ACTIVE, close-guard
  409 while a `classes` row references the year (row stays ACTIVE),
  current-switch auto-closes the previous current to CLOSED in the same
  transaction (both aggregates publish), stale version → ConflictError,
  cross-tenant read isolation, cleanup.

### E-07 — Guard semantics (items 4, 6)
- Source: `app/application/academic_year/handlers.py` (lines 197–223) +
  `app/infrastructure/persistence/academic_year/academic_year_repository.py`
  (`count_references`, lines ~148–162)
- Observed: guard fires **only** on ACTIVE → soft-terminal (CLOSED/
  ARCHIVED) via the explicit PUT status path; probe = raw COUNT over
  legacy `classes` scoped `school_id == tenant_id` AND
  `academic_year_id == id` (the legacy table has no tenant_id — ADR-027);
  reactivation path does **not** call `count_references` (unrestrained —
  ADR-038 §5); tests `test_other_tenant_class_reference_not_counted` /
  `test_other_year_reference_not_counted` + API
  `test_other_tenant_class_reference_does_not_block` pin the semantics.

### E-08 — Dual-flag rule R-7 (item 5)
- Source: `app/application/academic_year/handlers.py` (lines 252–276) +
  `app/domains/academic_year/entities/academic_year.py`
  (`set_current`/`demote_from_current`/`clear_current`, lines 240–322)
- Observed: `is_current=True` → previous current demoted
  (`is_current=False`, `status=CLOSED`) via `demote_from_current` in the
  same transaction; target `set_current()` ⇒ ACTIVE. `is_current=False`
  → `clear_current()` — flag only, **no auto-close** (legacy parity).
  Create: no status field; default PLANNED; ACTIVE only when
  `is_current=True`. Switch-induced close is **unguarded** by design
  (ADR-038 R-7 legacy parity — the guard applies to the explicit status
  edge only). No date-based auto-close engine (ADR-038 §13 non-goal).

### E-09 — OpenAPI + runtime smoke (items 7, 9, 10)
- Commands: live server on 127.0.0.1:8801 →
  `/openapi.json`, `/docs`, unauthed `GET /academic-years`, unauthed
  `DELETE /academic-years/{id}`; schema inspection
- Observed: **85 paths / 115 methods** — the ADR-038 §9 estimate
  **matched exactly** (no reconciliation needed). `/academic-years` =
  {get, post}; `/academic-years/{academic_year_id}` = {get, put}; **no
  DELETE**; unauthed DELETE → **405** (routing-level); unauthed GET →
  401; `/docs` → 200. Schema: `AcademicYearStatus` enum =
  `['PLANNED','ACTIVE','CLOSED','ARCHIVED']` (PG-verbatim, R-8); Create =
  name/start_date/end_date required + is_current (no status field);
  Update = all optional incl. status; Response = school_id mirror, **no
  tenant_id, no version** (P4). Payloads `extra="forbid"` (verified by
  API test `test_create_unknown_field_rejected` → 422).

### E-10 — Ownership probes (item 7)
- Source: `app/api/v1/academic_years.py` `_probe_academic_year_owned`
  (lines ~160–178); API tests `TestTenantIsolation`
- Observed: cross-tenant GET/PUT → **403** (ForbiddenHTTP — never 404,
  never data); missing → 404. Pattern matches the certified students
  router probe (parity).

### E-11 — Frozen files zero-diff (item 2)
- Command: `git diff HEAD -- backend/app/repositories/academic_year_repository.py
  backend/app/exceptions/academic_years.py`
- Observed: **empty diff** — frozen legacy reader + plural exceptions
  retained byte-identical (R-4). `app/models/academic_year.py` diff =
  **exactly** the R-2 `cascade="all, delete-orphan"` removal + ADR-036
  comment pattern (nothing else) — the ratified R-2 code change.

### E-12 — No status machine (items 5)
- Source: aggregate transition surface
  (`close`/`reactivate`/`set_current`/`demote_from_current`/
  `clear_current`/`is_active`) + handler inactive→inactive branch
  (lines 224–232)
- Observed: lifecycle = ACTIVE ↔ INACTIVE only; `close()` requires a
  soft-terminal target (ValueError on ACTIVE target) and is idempotent
  on non-ACTIVE; reactivate restores ACTIVE; inactive → inactive →
  **400 VALIDATION** (tested at application + API layers).

### E-13 — Tenant-mandatory events (item 7/ADR-038 §7)
- Source: all 4 event dataclasses
  (`academic_year_created/updated/closed/reactivated.py`)
- Observed: every event carries `tenant_id: str` (mandatory, non-optional);
  published post-commit only (`uow.commit()` before `publish_many` in both
  handlers); catalog-only (zero subscribers — domain package imports no
  consumers).

### E-14 — Full quality battery re-run (item 10)
- Commands (all re-executed during this review):
  - `pytest -q` → **2,296 passed / 0 failed** (295 warnings — same
    profile as the BCMP-010 certified baseline)
  - arithmetic: 2,187 + 109 = 2,296, exact decomposition re-measured:
    18 domain + 25 application + 21 infra + 30 API + 4
    read-repository contract row (`academic_year`; 89 → 93 total) + 11
    framework-independence walk (322 → 333)
  - `mypy app/` → **Success: no issues found in 596 source files**
    (578 baseline + 19 new − 1 deleted)
  - `ruff check app/ scripts/` → clean
  - `compileall app/` → OK
  - `configure_mappers` (post `import app.main`) → OK
  - `alembic current` == `alembic heads` == `f6b1a2c3d4e5`
  - runtime smoke: openapi 200 / docs 200 / unauthed 401 / DELETE 405
  - dev DB: `academic_years` = 0 rows, `classes` = 0 rows, alembic at
    head — **untouched by this review** (read-only)

### E-15 — Certified BCs zero-diff (item 11)
- Command: `git diff HEAD --stat -- backend/app/domains/enrollment
  backend/app/domains/finance backend/app/domains/subject
  backend/app/domains/student backend/app/domains/assessment
  backend/app/api/v1/finance.py backend/app/api/v1/students.py
  backend/app/api/v1/subjects.py`
- Observed: **empty** — zero diffs across all certified bounded contexts.
  `enrollments` has **no** `academic_year_id` column on live PG
  (identity-only anchor — ADR-038 §6/§9 confirmed).

### E-16 — F3 + regression (item 11)
- Command: `pytest tests/api/business/test_business_authorization.py`
- Observed: **28 passed** — frozen F3 authorization rows unchanged
  (incl. `/academic-years/` trailing-slash shape). Full suite 2,296/0
  after every change.

### E-17 — Reports + ADR frozen (item 12)
- Observed: `verification/BCMP-011_DISCOVERY_REPORT.md` (10:15) +
  `verification/BCMP-011_IMPLEMENTATION_REPORT.md` (11:13) present with
  evidence inventories; `docs/architecture/adr/ADR-038-…md` present and
  **unmodified** (untracked since approval — frozen 2026-08-06).
  Governance state: PROJECT_STATUS **10.52.0** (42 program rows;
  BCMP-010 CERTIFIED row intact — verified not replaced; BCMP-011
  IMPLEMENTED appended last; `next` → BCMP-011R), HANDOFF IMPLEMENTED
  block atop Current State, CHANGELOG [10.52.0], ADR_INDEX updated
  (ADR-038 APPROVED).

---

## 4. Findings

**Findings: 0.**

### INFO items (documented; no action required for certification)

- **INFO-1 — ADR-038 §11 narrative "batch-mode" vs native ALTER.**
  The implementation migration uses native `op.add_column`/`op.create_index`
  rather than the ADR-038 §11 caption "batch-mode add columns for the
  shared sqlite chain test (ADR-037 §8 parity)". Functional parity is
  verified empirically: `test_identity_migration` (the shared chain test)
  runs the full chain to head on sqlite and **passes** (1/1) — sqlite
  supports `ALTER TABLE ADD COLUMN … NOT NULL DEFAULT` natively, and no
  CONSTRAINT is added by this migration (the BCMP-010 batch-mode need was
  its new unique constraint). Schema result is identical to the ratified
  catalog; the §14 certification checklist (the operative contract) does
  not mention batch-mode. Recommended: one-line ADR_INDEX note at
  stage-7 (precedent: BCMP-010R INFO-4 documented the same sqlite
  mechanism fact).
- **INFO-2 — reviewer-seeded rows carry `tenant_id=''`.**
  Rows inserted directly via SQL outside the certified writer (as the
  roundtrip reviewer does) carry `tenant_id=''` until the migration
  backfill re-runs. Unreachable in production: 0 rows today, and the app
  writer always writes `tenant_id`. (BCMP-010R INFO-3 pattern.)
- **INFO-3 — dev-DB seed lag.**
  Live dev identity rows still carry `academic_years.delete` for School
  Admin until the idempotent seed re-run at deployment (BCMP-PC-001
  INFO-1 pattern; seed module verified 3-code).

---

## 5. Section-by-section certification

| Section | Verdict |
|---|---|
| 1. Architecture (aggregate ownership, boundary integrity, no cross-context imports, repo purity, app orchestration, infra isolation) | ✅ PASS |
| 2. Migration (single head, tenant_id, backfill, version, index, rollback, upgrade, roundtrip) | ✅ PASS |
| 3. API (no DELETE, 405, permission codes, HTTP semantics, OpenAPI, DTO compatibility) | ✅ PASS |
| 4. Domain (aggregate invariants, status transitions, dual-flag rule, events, tenant mandatory, no state machine) | ✅ PASS |
| 5. Infrastructure (commit-free, optimistic locking, ConflictError, mapper correctness, no translation drift) | ✅ PASS |
| 6. Testing (pytest, ruff, mypy, compileall, configure_mappers, runtime smoke, migration smoke) | ✅ PASS |
| 7. OpenAPI (85/115, DELETE absence, schema compatibility) | ✅ PASS |
| 8. Governance (ADR_INDEX, PROJECT_STATUS, HANDOFF, CHANGELOG, implementation report) | ✅ PASS |
| 9. Regression (certified zero-diff, frozen zero-diff, F3 unchanged, dev untouched) | ✅ PASS |
| 10. Decision matrix R-1…R-10 (implemented exactly) | ✅ PASS |

---

## 6. R-1…R-10 compliance (ADR-038 §4)

- **R-1** DELETE rejected: no route (405 routing-level), no permission,
  guarded close via PUT status → CLOSED/ARCHIVED, 409 while referenced —
  ✅ (E-02, E-06, E-07, E-09)
- **R-2** `AcademicYear.classes` cascade removed; parent-side school
  cascade + DB FK NO ACTION retained; model diff = cascade only —
  ✅ (E-11)
- **R-3** single aggregate 1:1 (9 cols + tenant + version); `is_current`
  legacy-parity attribute; no status machine — ✅ (E-08, E-12)
- **R-4** frozen reader (`academic_year_repository.py` + model + plural
  exceptions) retained zero-diff for `class_service`; zero certified-code
  changes; Enrollment identity-only — ✅ (E-11, E-15)
- **R-5** additive-only migration (tenant_id backfill=school_id, version
  DEFAULT 1, ix_academic_years_tenant_id; no unique; single head;
  roundtrip) — ✅ (E-03, E-04, E-05)
- **R-6** 3 codes view/create/update; delete removed from seed —
  ✅ (E-02)
- **R-7** dual-flag single rule: `is_current=True ⇒ ACTIVE`; switch
  auto-closes previous to CLOSED in same transaction; clear flag only;
  create default PLANNED; no invented engine — ✅ (E-06, E-08)
- **R-8** enums PG-verbatim PLANNED/ACTIVE/CLOSED/ARCHIVED (aggregate,
  storage, OpenAPI); DTO display mapping — ✅ (E-09)
- **R-9** boundary = academic_years only; Classes/Teachers/Programs/
  Levels/Groups untouched; Enrollment identity-only — ✅ (E-15)
- **R-10** standard battery + §14 12-item checklist executed —
  ✅ (entire review)

---

## 7. Certification Decision

**PASS — 0 findings (3 INFO documented).**

**✓ BCMP-011 CERTIFIED** — ready for stage-7 two-commit certification
(`feat(bcmp-011)` + `docs(bcmp-011)` hash-record).

Per STRICT RULES, the reviewer made **zero** changes: no code, no schema,
no migrations, no commits. The only DB activity was the throwaway
`edunova_011r` (created, exercised, dropped) and read-only queries on
dev `edunova`.
