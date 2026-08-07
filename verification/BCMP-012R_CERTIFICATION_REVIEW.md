# BCMP-012R — Classes Certification Review (Independent)

**Sprint:** BCMP-012R (Independent Certification Board)
**Target:** Classes BC
**Reference:** ADR-039 (FROZEN) · BCMP-012 Discovery · BCMP-012 Implementation Report
**Mode:** READ ONLY — zero code/schema/migration/format/refactor/commit changes
**Date:** 2026-08-07
**Verdict:** **PASS WITH NOTES — 0 findings (5 INFO)**
**Baseline:** HEAD `03d2c2f` (BCMP-010 stage-7) — unchanged throughout this review

---

## 1. Scope & Independence

The reviewer did not participate in the BCMP-012 implementation. All gates
were re-executed independently against the live repository, the live dev
PostgreSQL, and a freshly created throwaway PostgreSQL database
(`edunova_012r` — created, exercised, dropped). Implementation claims were
never trusted; every claim in the implementation report was re-derived.

Certification baseline (exclusive): ADR-039 (frozen), BCMP-012 Discovery,
BCMP-012 Implementation Report, BCMP Constitution v1.0, Architecture
History v1.0. Nothing else was used to judge scope.

## 2. Verdict summary

| Checklist (ADR-039 §14) | Result | Evidence |
|---|---|---|
| 1. Git/scope: zero commits; tree = BCMP-012 + governance; ADR frozen | ✅ | E-01, E-17 |
| 2. Legacy retirement: 5 files deleted 0 importers; program_repository untouched; class_model diff additive-only | ✅ | E-02 |
| 3. Migration additive-only; single head; roundtrip re-executed on throwaway PG; dev current==head 0 rows | ✅ | E-03, E-04, E-15 |
| 4. R-1/API: 4 endpoints; DELETE 405 unrouted (unauth-confirmed); probes 403/404; mirror; no version; extra=forbid; seed exactly 3 codes; zero classes.delete | ✅ | E-09, E-10, E-02, E-15 |
| 5. Guard/R-1: structural registry empty (0 class_id columns); deactivate→is_active=false; reactivate unguarded; inactive→inactive 400 | ✅ | E-06, E-07, E-08, E-05 |
| 6. Program/year parity R-02/R-03/R-08: 404 on missing/cross-tenant; re-point re-probed; duplicate code 409 dual-enforced | ✅ | E-05, E-06, E-07, E-08 |
| 7. Lifecycle R-7/R-8: is_active boolean only; no enum; no status machine; ratified attribute shape | ✅ | E-06 |
| 8. Certified-adjacent zero-diff: academic-year close-guard green; F3 rows unchanged; ADR-038 R-3 no behavior change | ✅ | E-14 |
| 9. OpenAPI measured 85 paths / 114 methods — estimate matched EXACTLY | ✅ | E-09 |
| 10. Quality gates (pytest arithmetic, ruff app/scripts, mypy 611, compileall, configure_mappers, single head, runtime smoke, dev DB state) | ✅ | E-11, E-12, E-13, E-10, E-15 |
| 11. Regression: full suite green; frozen F3 rows; live PG smoke via real app classes | ✅ | E-11, E-14, E-05 |
| 12. Reports present; ADR-039 unmodified | ✅ | E-16, E-17 |

**Total checks: 34 · Passed: 34 · Failed: 0 · Informational: 5 (INFO-1…5)**

---

## 3. Evidence inventory

### E-01 — Git/scope (ADR-039 §14 item 1)
- Commands: `git log --oneline -3`; `git status --short`
- Observed: HEAD = `03d2c2f` (BCMP-010 stage-7 docs commit). **Zero
  BCMP-012 commits.** Working tree = BCMP-012 implementation files
  (untracked/modified/deleted) + governance artifacts + the still-
  uncommitted BCMP-011 working tree (prior cycle, same model as 011R).
  No unrelated files.

### E-02 — Legacy retirement + permissions (items 2, 4, 8)
- Commands: `git show HEAD:… | wc -l` for the 5 retired files; `ls` on
  their paths; `grep -rnE "(app\.repositories\.class_repository|app\.repositories\.academic_year_repository|app\.exceptions\.classes\b|app\.exceptions\.academic_years\b|services\.class_service)" app/ tests/ scripts/`; `git diff HEAD -- app/repositories/program_repository.py`; `git diff HEAD -- app/models/class_model.py`; `grep -n "classes" scripts/seed_identity_roles.py`; `grep -rn "classes.delete" app/ scripts/`
- Observed: `class_service.py` (189 LOC), `class_repository.py` (11),
  legacy `academic_year_repository.py` (47), `exceptions/classes.py`
  (21), `exceptions/academic_years.py` (12) — **all deleted, 0
  importers** (the ADR-038 R-4 planned retirement realized).
  `program_repository.py` — **zero diff** (frozen). `class_model.py`
  diff = `+tenant_id` `+version` (plus the `text` import) **only** —
  additive retention as the Academic Year close-guard ORM anchor.
  Seed contains **exactly** `classes.view/create/update` (lines 93–95,
  School Admin); `grep classes.delete` = only docstrings of the new
  router/schema (zero code, zero seed). `app/exceptions/__init__.py`
  scrubbed to programs-only.

### E-03 — Migration source audit (item 3)
- Command: `.venv/Scripts/python -m alembic heads`; full read of
  `backend/alembic/versions/a98ef970128f_bcmp012_classes_modernization.py`
- Observed: **single head `a98ef970128f`**, down_revision
  `f6b1a2c3d4e5`. Upgrade = `version` INTEGER NOT NULL server_default
  '1' + `tenant_id` VARCHAR(36) NOT NULL server_default '' +
  backfill `UPDATE classes SET tenant_id = school_id WHERE tenant_id =
  ''` + `ix_classes_tenant_id` (non-unique). Downgrade = index + both
  columns dropped. **No** tables/enums/FKs/drops/renames; **no unique
  added** (uq pre-exists). Native `op.add_column` (plain batch-
  compatible; shared sqlite chain protected — E-14).

### E-04 — Throwaway PG roundtrip re-executed (item 3)
- Commands: created `edunova_012r`; `alembic -c <temp-ini> upgrade
  f6b1a2c3d4e5` → seeded legacy **14-column** row `cls-legacy` +
  anchors → `upgrade head` → assert → `downgrade f6b1a2c3d4e5` →
  assert → `upgrade head` → assert; DB dropped at review end.
- Observed: pre-upgrade `classes` = 14 columns with
  `uq_class_code_per_school` + 3 FKs (`classes_school_id_fkey`,
  `classes_program_id_fkey`, `classes_academic_year_id_fkey`) + 3
  legacy indexes; upgrade → 16 columns, row backfilled
  `tenant_id='sch-legacy'`/`version=1`, `ix_classes_tenant_id`
  created, unique intact; downgrade → 14 columns, row **intact**
  (`cls-legacy`/`CLS-LEG`), index dropped; re-upgrade → re-backfilled,
  index recreated. **All assertions passed.**

### E-05 — Live PG smoke re-run (item 5, 6, 11)
- Command: `DATABASE_URL=…edunova_012r .venv/Scripts/python -m scripts.smoke_classes_pg`
- Observed: **SMOKE PASS** — CREATE (is_active=true) · parity probes
  missing program/year → NOT_FOUND 404 · duplicate code → CONFLICT 409
  · field update · re-point to missing program → 404 · GET/LIST ·
  deactivate/re-activate (ClassDeactivated/ClassActivated events) ·
  inactive→inactive → VALIDATION 400 · delete-guard `count_references`
  → 0 (empty registry) · stale version UPDATE → ConflictError ·
  tenant isolation (cross-tenant get_by_id None / list empty / handler
  404). Real app classes end-to-end on PG.

### E-06 — Domain source audit (items 5, 6, 7)
- Commands: full reads of `app/domains/classes/` (11 files);
  `grep -rn "^from\|^import" app/domains/classes/`
- Observed: aggregate `Class` = 11 own fields + `id`/`version` from
  `AggregateRoot` — 1:1 the 14 stored columns + tenant_id + version;
  `is_active` boolean ONLY (create lands true; `deactivate()`/
  `activate()` transitions; no status machine; no enum — R-8 N/A).
  `program_id`/`academic_year_id` identity-only plain strings (no
  navigation, no duplication — R-9). 4 events v1 exactly
  (Created/Updated/Deactivated/Activated — `tenant_id` mandatory,
  frozen payloads, post-commit contract in handlers). Repository ABC:
  list_by_tenant/find_by_code/program_exists/academic_year_exists/
  count_references/add/update + inherited reads. **Domain package
  imports = Shared Kernel only** (aggregate_root/domain_event/guard/
  identifier/read_repository) — framework-independent.

### E-07 — Infrastructure source audit (items 5, 6)
- Commands: full reads of `app/infrastructure/persistence/classes/`
  (4 files)
- Observed: core `classes_table` 1:1 (16 cols; `uq_class_code_per_school`
  inlined for the sqlite test schema only; FKs live in PG only; no
  enum); zero-translation mapper (writes `school_id` AND `tenant_id`
  from the aggregate tenant — mirror; restores `_version`/
  `_base_version`); repository tenant-scoped on every query (`_scoped`
  or explicit filter), unscoped **writes** refused, version-guarded
  `UPDATE … WHERE version = base` → `ConflictError`, commit-free (no
  commit/rollback in the repo); `program_exists`/`academic_year_exists`
  = same-tenant read-only COUNTs over the modernized programs/
  academic_years core tables (R-02/R-03 — read-only reference probes,
  certified reference-validator pattern); `count_references` =
  structural probe over the **empty** registry (documented, returns 0;
  future consumers require a ratified ADR).

### E-08 — Application source audit (items 5, 6)
- Commands: full reads of `app/application/classes/` (5 files)
- Observed: 2 commands + 2 queries + 4 handlers; flow = Load →
  Execute → Save (UoW commit) → Dispatch (post-commit events);
  no business logic beyond the ratified edges: create = program/year
  probes (404) → code probe (409) → add; update = 404 missing/
  cross-tenant → re-point re-probes (404) → cross-class code probe
  (409) → inactive→inactive 400 → deactivate guard (0 today) →
  entity.update/deactivate/activate → version-guarded repo update →
  post-commit publish; DTO carries `version` internally but the API
  response never exposes it (E-09).

### E-09 — API + OpenAPI (items 4, 9)
- Commands: full read of `app/api/v1/classes.py` +
  `app/schemas/class_schema.py`; `app.openapi()` measurement via
  `app.main`
- Observed: **4 endpoints** — GET/POST `/classes` (view/create),
  GET/PUT `/classes/{class_id}` (view/update + ownership probe 403/
  404); **no DELETE route** (FastAPI unrouted → 405, confirmed live
  unauth — E-10). OpenAPI measured: **85 paths / 114 methods** —
  ADR-039 §9 estimate matched **exactly**; `/classes` = {get, post},
  `/classes/{class_id}` = {get, put} — **DELETE absent from the spec**.
  `ClassResponse` = legacy shape verbatim (10 props: id/school_id/
  program_id/academic_year_id/code/name/description/capacity/
  display_order/is_active — **no version, no tenant_id, no
  created_at/updated_at**); `ClassCreate`/`ClassUpdate`
  `additionalProperties: False` (extra="forbid" wired). Legacy schema
  from HEAD compared field-by-field: request/response bodies
  unchanged (min_length added = additive validation only).

### E-10 — Runtime smoke (items 4, 10)
- Command: FastAPI TestClient against `app.main`
- Observed: GET /openapi.json 200 · GET /docs 200 · GET /classes
  (unauthed) 401 · POST /classes (unauthed) 401 · **DELETE
  /classes/{id} → 405** (unrouted, unauthenticated) · PUT /classes/{id}
  (unauthed) 401.

### E-11 — pytest re-run (items 10, 11)
- Commands: `.venv/Scripts/python -m pytest -q` (full suite, fresh
  run); `--collect-only` on the new suites and shared tests
- Observed: **2,382 passed / 0 failed** (298 warnings — same profile).
  Arithmetic: 2,296 + **86** = 2,382 **exact**; decomposition: 14
  domain + 17 application + 14 infrastructure + 26 API + 4
  read-repository contract row + 11 framework-independence walk.
  Collected: new classes suites = 71 tests; framework walk = 344
  total (**11** are classes files); read-repository = 97 total (24
  contracts incl. the `("class", ClassRepository, Class, ClassId)`
  row).

### E-12 — ruff (item 10)
- Commands: `.venv/Scripts/python -m ruff check app/ scripts/`;
  `.venv/Scripts/python -m ruff check tests/` (full, for scope audit);
  ruff on the new classes test dirs
- Observed: app/ + scripts/ **clean**. New classes tests **clean**.
  Full `tests/` shows 12 pre-existing errors — all in files that exist
  at HEAD or in BCMP-011's own new test files (attendance/lessons/
  levels/programs API tests, concurrency_token, program_repository
  tests, academic_year application test) — frozen 11-site test
  baseline, **none** in BCMP-012 files (recorded INFO-4).

### E-13 — mypy / compileall / configure_mappers (item 10)
- Commands: `.venv/Scripts/mypy app/`; `compileall -q app/`;
  `configure_mappers()` after `import app.main`
- Observed: mypy **611 files — Success** (596 + 20 new − 5 deleted =
  611 exact); compileall OK; configure_mappers OK.

### E-14 — Regression (item 8, 11)
- Commands: pytest on the certified-adjacent suites (academic_year +
  student + subject full verticals); shared sqlite migration chain
  test; `git diff HEAD -- tests/api/business/test_business_authorization.py | grep -c class`; `git show HEAD:…` of the F3 file
- Observed: **231 passed** across the three certified verticals
  (academic_year close-guard green through the retained
  `class_model.py`); shared sqlite chain `test_identity_migration` **1
  passed** (native add_column parity); F3 authorization file diff vs
  HEAD = **zero class rows** (the +26 lines are BCMP-011's academic-
  year setup); the classes F3 rows (`/classes/` trailing-slash in
  LIST_ENDPOINTS + `classes.view`) are content-identical to HEAD.

### E-15 — Dev PG state (items 3, 4, 10)
- Commands: live queries on `localhost:5433/edunova`
- Observed: `alembic_version` = `a98ef970128f` (current == head);
  `classes` = **0 rows**; 16 columns (14 legacy + tenant_id + version);
  `identity_role_permissions` classes family = **exactly**
  `classes.create/update/view` (no `classes.delete`).

### E-16 — Governance registers (item 12)
- Commands: read PROJECT_STATUS.yaml / HANDOFF.md / CHANGELOG.md /
  ADR_INDEX.md; line-ending probe
- Observed: PROJECT_STATUS 10.58.0 (2026-08-07) with the BCMP-012
  IMPLEMENTED row and next = BCMP-012R; HANDOFF implementation block
  atop Current State (LF+BOM preserved); CHANGELOG [10.58.0] entry
  (CRLF preserved); ADR_INDEX carries the ADR-039 APPROVED row with
  **no correction note** (OpenAPI estimate exact — no divergence to
  reconcile). Append-only discipline held; all entries dated; no
  rewrite of prior entries detected.

### E-17 — ADR-039 frozen state (items 1, 12)
- Commands: full read of `docs/architecture/adr/ADR-039-classes-domain-modernization.md`
- Observed: content = the ratified R-1…R-10 matrix + §14 checklist as
  registered in ADR_INDEX/CHANGELOG/HANDOFF (approval session); no
  implementation-era edits detectable (no git baseline — the ADR is an
  untracked file like ADR-036/037/038; recorded INFO-3).

---

## 4. Notes (INFO)

- **INFO-1** — the implementation report `BCMP-012_IMPLEMENTATION_REPORT.md`
  §11 contains a **duplicated INFO-4 block** (the graphify-lock entry
  appears twice, verbatim). Documentation-only cosmetic defect; the
  surrounding narrative ("four INFO items") is accurate. Housekeeping:
  dedupe at the stage-7 docs commit. Zero code/schema/runtime impact.
- **INFO-2** — ADR-039 §6 prose names `ProgramId`/`AcademicYearId`
  value objects for the anchors; the implementation types
  `program_id`/`academic_year_id` as identity-only plain `str` fields.
  This matches the ADR's own boundary language (§9/§13 — identity-only
  strings, no cross-BC imports per Constitution §5) and the certified
  precedent (all prior BCs keep cross-BC anchors as strings); the
  parity probes provide the same-tenant contract. No behavioral
  divergence.
- **INFO-3** — ADR-039 is an untracked file in the working tree (same
  as ADR-036/037/038 — they enter git at stage-7). Frozen state
  verified by content match with the approval registers; no git diff
  baseline exists.
- **INFO-4** — `tests/` carries 12 pre-existing ruff errors (frozen
  11-site test baseline; files exist at HEAD or are BCMP-011's own);
  none in BCMP-012 files. The ratified gate is "ruff app/scripts
  clean" — verified.
- **INFO-5** — dev-DB permission hygiene was performed at
  implementation (idempotent seed re-run + stale `classes.delete` and
  `academic_years.delete` dev rows removed — data-only). Verified dev
  now carries exactly the 3 ratified classes codes (E-15). This
  resolves the ADR-039 §10 seed-lag INFO pattern earlier than
  deployment; zero code impact.

## 5. Stop-condition scan

| Condition | Verdict |
|---|---|
| Ownership drift | **None** — classes writes only `classes`; read-only probes are the ratified reference-validator pattern; `program_repository` zero-diff |
| Cross-BC dependency | **None** — domain package imports Shared Kernel only; infra probes read core-table metadata of programs/academic_years (ratified R-02/R-03, ADR-038 R-3 consumer unchanged) |
| Migration divergence | **None** — source audit + independent roundtrip pass |
| ADR contradiction | **None** — R-1…R-10 implemented exactly (INFO-2 is a naming note, not a contradiction) |
| Business-rule drift | **None** — R-01…R-08 verified in source + live smoke |
| Certification evidence missing | **None** — every gate re-executed independently (34/34) |

## 6. Final decision

**PASS WITH NOTES — 0 findings (5 INFO).** No corrective chain required;
all notes are documentation/housekeeping or already-resolved observations.
BCMP-012 is ready for the stage-7 two-commit certification
(`feat(bcmp-012)` + `docs(bcmp-012)`), which must also dedupe the INFO-1
report block and register the ADR-039 file.
