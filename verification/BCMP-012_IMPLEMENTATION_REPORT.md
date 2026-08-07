# BCMP-012 — Classes Domain Modernization: Implementation Report

**Sprint:** BCMP-012 (Business Context Modernization Program)
**Context:** Classes
**Mode:** IMPLEMENTATION — ADR-039 (APPROVED → FROZEN, 2026-08-06) exactly; no redesign, no ADR modifications
**Repository:** `~/OneDrive/Desktop/EduNova/edunova-erp` — branch `chore/tech-003-repository-hygiene` (head `03d2c2f`)
**Baseline:** BCMP-011 IMPLEMENTED (working tree, uncommitted) · ADR-039 (frozen) · BCMP Constitution v1.0
**Date:** 2026-08-07
**Status:** COMPLETE — ready for BCMP-012R independent certification review (ADR-039 §14)
**Commits:** **NONE** — deferred until BCMP-012 certification (STRICT RULES)

---

## 1. Executive Summary

ADR-039 implemented **exactly** — the Classes bounded context is
modernized onto the certified stack (DDD catalog + additive persistence +
ratified API) with the live `classes` table as the **canonical catalog,
1:1 verbatim** (14 legacy columns + additive `tenant_id`/`version`;
nothing invented, nothing dropped, nothing renamed):

- **R-1** — physical DELETE **rejected**: no DELETE route (405 verified
  live, unauthenticated), no `classes.delete` permission anywhere (seed
  scrubbed + zero grep hits outside test assertions/docs), replacement =
  **soft deactivation** via `PUT /classes/{id}` `is_active=false`; the
  delete-guard is **structural** (`count_references` over an EMPTY
  registry — schema-wide E-2/E-10 verification: 0 tables carry a
  `class_id` column → probe returns 0; a future consumer requires a
  ratified ADR, Constitution §2.3).
- **R-01** — `code` uniqueness **dual-enforced**: application probe (409)
  **+ the pre-existing live DB unique** `uq_class_code_per_school`
  (school_id, code) — the additive migration adds NO new unique (the DB
  unique was already live, R-5).
- **R-02/R-03** — `program_id` / `academic_year_id` **same-tenant
  existence parity probes** (read-only COUNTs over the modernized
  programs / academic_years tables, ADR-027 scoping) → 404 on
  missing/cross-tenant at create; **re-probed on re-point** at update
  (R-08). Identity-only strings — zero navigation, zero writes to
  programs/academic_years (single-writer discipline; ADR-038 R-3
  close-guard behavior unchanged).
- **R-4** — legacy runtime retired: `class_service.py` (189 LOC),
  `class_repository.py` (11), legacy `academic_year_repository.py` (47),
  `exceptions/classes.py` (21), `exceptions/academic_years.py` (12) —
  **all deleted, 0 importers verified** (the ADR-038 R-4 planned
  retirement realized at last). `program_repository.py` **untouched
  (frozen)**; `class_model.py` **retained additively** (+`tenant_id`/
  +`version` ONLY — the certified Academic Year close-guard probe
  ADR-038 R-3 keeps reading the same table; the model remains the
  Class-boundary ORM anchor).
- **R-5** — **additive-only migration** `a98ef970128f`: `tenant_id`
  (NOT NULL server_default '' + **backfill = `school_id`**), `version`
  (INTEGER NOT NULL server_default 1), `ix_classes_tenant_id`. No
  tables/enums/FKs/drops/renames, **single head**. **Full PG roundtrip
  verified on throwaway DB** (14-col legacy row → downgrade intact →
  re-upgrade re-backfill).
- **R-6** — permission family = `classes.view/create/update` exactly
  (School Admin); `classes.delete` **removed from the seed**; super_admin
  informational list and Teacher unchanged (neither carried classes
  codes). Dev-DB seed re-run + stale `classes.delete` dev rows removed
  (dev hygiene — the §10 seed-lag INFO pattern resolved).
- **R-7** — lifecycle = `is_active` boolean ONLY (created active, legacy
  schema default; soft-terminal deactivation; reactivation unrestrained;
  `inactive → inactive` → **400**; active → active idempotent). No status
  machine.
- **R-8** — NO PG enum exists for classes → **N/A** (nothing mapped; the
  aggregate exposes exactly the ratified attributes — domain test asserts
  the exact `vars()` shape).
- **R-9** — boundary = `classes` only; program/year identity anchors
  open (R-02/R-03 probes); level/room/timetable vocabulary, capacity
  headcount rule, year-end auto-close = ratified non-goals (OQ-3/4/7/9).
- **R-10** — standard battery + the explicit 12-item BCMP-012R checklist
  (ADR-039 §14) is the certification-review contract.

Legacy runtime replaced in place: the router (106 LOC, 5 endpoints incl.
DELETE) → **4 ratified endpoints** (276 LOC, NO DELETE); the schema
(35 LOC) → `extra="forbid"` DTOs (79 LOC), backward-compatible response
shape (`is_active` bool stays, `school_id` mirror present, no `version`
exposed — ADR-028 P4).

**Quality gates (final, live):** pytest **2,382/0** (2,296 baseline + **86**
new: 14 domain + 17 application + 14 infrastructure + 26 API + 4
read-repository contract row + 11 framework-independence walk); ruff
app/scripts clean; mypy **611 files** (app/ — 596 baseline + 20 new − 5
deleted); compileall OK; configure_mappers OK; **OpenAPI 85 paths / 114
methods** (no classes DELETE — the ADR-039 §9 estimate **matched
exactly**, no reconciliation note needed); alembic **single head
`a98ef970128f`**, dev PG current == head (`classes` = 0 rows before and
after); live PG smoke **SMOKE PASS** on throwaway `edunova_012` (real app
classes; DB dropped); runtime smoke green.

---

## 2. Governance Scope — nothing beyond ADR-039

- Zero ADR edits (ADR-039 frozen); zero commits (STRICT RULES — commits
  deferred to BCMP-012 certification stage-7).
- No new features, no redesign, no extra tables, no new enums, no new
  uniques, no new FKs, no cascade DDL.
- The ADR-039 §9 OpenAPI estimate (85/114) matched the live measurement
  **exactly** — no ADR_INDEX correction note required.
- Dev-DB-only data hygiene (no code): the idempotent identity seed was
  re-run and the stale `classes.delete` dev row removed (ADR-039 §10
  seed-lag INFO pattern — resolved, not deferred).

## 3. Phase 1 — Legacy Classes runtime retired

| Item | Action | Evidence |
|---|---|---|
| `app/services/class_service.py` (189 LOC — Discovery E-1 single-writer service) | **DELETED** | 0 importers after cut-over (grep `services.class_service` across app/tests/scripts) |
| `app/repositories/class_repository.py` (11 LOC) | **DELETED** | 0 importers (only the deleted service imported it) |
| `app/repositories/academic_year_repository.py` (legacy, 47 LOC — ADR-038 R-4 planned retirement) | **DELETED** | 0 importers — class_service was its sole consumer; the modern academic_year vertical is unaffected |
| `app/exceptions/classes.py` (21 LOC) | **DELETED** | 0 importers; `app/exceptions/__init__.py` re-export scrubbed (programs only remains) |
| `app/exceptions/academic_years.py` (plural, 12 LOC) | **DELETED** | 0 importers (died with class_service) |
| `app/api/v1/classes.py` (106 LOC, 5 endpoints incl. DELETE) | **REPLACED in place** | 4 endpoints; no DELETE route → 405 |
| `app/schemas/class_schema.py` (35 LOC) | **REPLACED in place** | `extra="forbid"`, backward-compatible body, no version |
| `app/repositories/program_repository.py` | **UNTOUCHED (frozen)** | certified Admission/Group read probes — zero diff |
| `app/models/class_model.py` | **RETAINED additively** | diff = `+tenant_id` `+version` ONLY (ADR-039 §8) — the certified ADR-038 R-3 close-guard probe keeps reading the same table |

## 4. Phase 2 — Additive migration (ADR-039 R-5 / §8)

`a98ef970128f_bcmp012_classes_modernization.py` — down_revision
`f6b1a2c3d4e5` (BCMP-011 head):

- `version INTEGER NOT NULL server_default '1'` (ConcurrencyToken, P4)
- `tenant_id VARCHAR(36) NOT NULL server_default ''`, **backfilled from
  `school_id`** (ADR-027: school_id IS tenant_id — BCMP-002…011 precedent)
- `ix_classes_tenant_id` (P3 tenant scoping)
- **NO new unique** — `uq_class_code_per_school (school_id, code)`
  pre-exists live (R-01/R-5); **no** new enums/tables/FKs/drops/renames.

**Throwaway PG roundtrip (edunova_012) — PASS:**
1. Fresh DB → `upgrade f6b1a2c3d4e5` → `classes` = 14 legacy columns
   (no tenant_id/version), `uq_class_code_per_school` + FK
   `classes_academic_year_id_fkey` + `classes_program_id_fkey` live.
2. Legacy 14-column row `cls-legacy` seeded (tenant_id absent → default
   `''`, version 1 default).
3. `upgrade head` → row backfilled `tenant_id='sch-legacy'`, `version=1`,
   `ix_classes_tenant_id` created — **asserted**.
4. `downgrade f6b1a2c3d4e5` → 14 columns again; row `cls-legacy`
   **intact** (data-preserving), index dropped.
5. `upgrade head` → re-backfilled `tenant_id='sch-legacy'`, version 1,
   index recreated — **asserted**.
6. Live app smoke (below) on the same throwaway DB, then dropped.

Dev PG upgraded to head: `a98ef970128f (head)`, `classes` = 0 rows
before and after (dev DB untouched otherwise).

## 5. Phase 3 — Class aggregate (ADR-039 §4/§5/§6)

`app/domains/classes/` (11 files):

- `ClassId` — Shared-Kernel `Identifier` (uuid).
- `Class` aggregate — 1:1 with the ratified catalog (14 legacy fields +
  `tenant_id` + `version`); `dataclass(kw_only=True)` extending
  `AggregateRoot[ClassId]` (BCMP-010/011 pattern).
- Create semantics (legacy parity): created classes land
  `is_active=true` (legacy schema default); the create DTO carries no
  `is_active` field (legacy ClassCreate parity).
- Lifecycle ACTIVE ↔ INACTIVE ONLY: `deactivate()` (soft-terminal —
  replaces delete, R-1), `activate()` (unrestrained), `inactive →
  inactive` → 400 at the application layer (R-07); active → active
  idempotent; **no status machine** (R-7), no enum (R-8 — N/A).
- Reference-only anchor contract: `program_id` / `academic_year_id` are
  identity-only `str` anchors — no navigation, no writes (R-9); the
  same-tenant parity probes live at the repository/application layer.
- 4 events v1 (ADR-039 §7): `ClassCreated` (full payload + tenant_id
  mandatory), `ClassUpdated` (full payload), `ClassDeactivated`,
  `ClassActivated` (class_id + tenant_id) — post-commit only,
  catalog-only (zero subscribers today).
- `ClassRepository` ABC (domain contract): get_by_id/exists_by_id/
  list_by_tenant/find_by_code/program_exists/academic_year_exists/
  count_references/add/update.

## 6. Phase 4 — Infrastructure (ADR-039 §8/§9)

`app/infrastructure/persistence/classes/` (4 files):

- `class_tables.py` — core table 1:1 (14 legacy columns + tenant_id +
  version); inlined `uq_class_code_per_school` for the sqlite test
  schema only (BCMP-006/011 precedent; live PG carries the pre-existing
  named constraint — R-01); FKs live in PG only.
- `class_mapper.py` — zero-translation: `school_id` **and** `tenant_id`
  both written from the aggregate tenant (ADR-027 mirror — single
  writer, no drift); restores `_version`/`_base_version` (P4).
- `SqlAlchemyClassRepository` — tenant-scoped every query/write
  (`_scoped`); unscoped writes refused (ADR-028 §9); version-guarded
  `UPDATE … WHERE version = base` → ConflictError (P4); commit-free
  (UoW owns transactions); `program_exists`/`academic_year_exists` =
  same-tenant raw COUNT probes over the modernized programs /
  academic_years tables (R-02/R-03 — read-only, single-writer
  discipline); `count_references` = **structural delete-guard probe over
  the EMPTY registry** (E-2/E-10: 0 tables carry `class_id` schema-wide
  → returns 0; future consumers legal only via a ratified ADR).

## 7. Phase 5 — Application (ADR-039 §5)

`app/application/classes/` (5 files): commands, queries, DTOs, handlers
(no business logic beyond the ratified edges):

- `CreateClassHandler` — program/year same-tenant probes → 404
  (R-02/R-03); duplicate `code` → 409 (R-01 probe; dual-enforced by the
  DB unique); publishes ClassCreated post-commit.
- `UpdateClassHandler` — 404 on missing/cross-tenant class; re-point
  re-probes → 404 (R-08); code probe (cross-class only) → 409;
  deactivate path invokes the structural guard (0 today → proceeds);
  `inactive → inactive` → 400 (R-07); reactivate unrestrained; field
  edits; stale updates → ConflictError (P4); publishes
  ClassUpdated/ClassDeactivated/ClassActivated post-commit.
- `GetClassByIdHandler` / `ListClassesHandler` — tenant-scoped reads,
  explicit `display_order` ordering (OQ-8, then created_at desc).
- DTO: `version` NOT exposed (P4); `tenant_id` carried (ADR-027).

## 8. Phase 6 — API (ADR-039 §5/§9/§10)

`app/api/v1/classes.py` — replaced in place, prefix `/classes`
(unchanged paths):

| Endpoint | Permission | Notes |
|---|---|---|
| `GET /classes` | `classes.view` | list, display_order ordering |
| `POST /classes` | `classes.create` | 201 |
| `GET /classes/{class_id}` | `classes.view` | + ownership probe |
| `PUT /classes/{class_id}` | `classes.update` | fields + `is_active` flip |
| `DELETE /classes/{class_id}` | — | **not routed → 405** (R-1) |

- Ownership probe (ID-008A): cross-tenant GET/PUT → **403** (never 404,
  never data); missing → 404 (parity with the handler).
- Error mapping: NOT_FOUND → 404, VALIDATION → 400, CONFLICT → 409
  (identity handlers restyle bodies to `code`/`message`).
- `school_id` mirrors `tenant_id` in responses (ADR-027 zero
  translation); `tenant_id` never accepted from clients
  (`extra="forbid"` → 422 on unratified fields); `version` never exposed
  (P4); response shape backward-compatible with the legacy ClassResponse
  (`is_active` bool stays).
- Legacy trailing-slash shape (`/classes/`) unchanged — the frozen F3
  auth rows pass untouched (list path + `classes.view` only).

## 9. Authorization (ADR-039 §10)

- Seed: `classes.delete` **removed** from the School Admin family —
  exactly `classes.view/create/update` (3 codes). super_admin
  informational list had NO classes codes (unchanged); Teacher had none
  (unchanged).
- `grep classes.delete` across app/tests/scripts: **zero** outside the
  API test assertions (seed-absence assert) and docstrings.
- API test asserts the seed has no `classes.delete` anywhere.
- Unauthenticated → 401; missing permission → 403 (view/create/update
  each covered).

## 10. Empirical reconciliation — OpenAPI estimate vs live

| Metric | ADR-039 §9 estimate | Live measurement | Verdict |
|---|---|---|---|
| Paths | 85 | **85** | ✓ exact |
| Methods | 114 | **114** | ✓ exact |

The 5-method legacy surface (incl. DELETE) was replaced in place by the
4 ratified methods — net −1 method, matching the estimate **exactly**
(no ADR_INDEX correction note needed).

## 11. INFO items

- **INFO-1** — dev-DB permission seed resolved: the idempotent identity
  seed WAS re-run at implementation (dev PG) and the stale
  `classes.delete` dev row was removed (data-only hygiene; the seed
  module is the source of truth). The stale `academic_years.delete` dev
  row (BCMP-011 INFO-1 remnant) was removed in the same sweep — aligned
  with ratified ADR-038 R-6; zero code impact.
- **INFO-2** — the throwaway `edunova_012` DB was created, exercised
  (roundtrip + live smoke) and dropped; only the dev PG at head remains.
- **INFO-3** — the retained `class_model.py` is the Class-boundary ORM
  anchor for the certified ADR-038 R-3 close-guard probe (read-only
  COUNT over `school_id`) — additive tenant_id/version columns only,
  zero behavior change.
- **INFO-4** — `graphify update .` incremental rebuild could not
  complete this cycle: the repo-root `.gitignore` is OS-locked
  (PermissionError even on read — OneDrive/AV file lock). Graph
  queries work and already index the new vertical (`app/api/v1/classes.py`
  reachable); dirty graphify-out/ is expected per AGENTS.md. No impact
  on any BCMP-012 gate. (Stage-7: duplicate paragraph removed per
  BCMP-012R INFO-01.)

## 12. Remaining findings

- **F-1** — the delete-guard registry is empty by design (E-2/E-10):
  `count_references` returns 0; a future consumer table (e.g.,
  enrollment_group_assignments, currently `group_id`-anchored) would
  extend the probe only via a ratified ADR (Constitution §2.3).
- **F-2** — capacity/display_order are stored legacy-parity attributes
  with boundary validation only; no capacity headcount rule (OQ-4
  ratified non-goal, ADR-039 §6).
- **F-3** — no year-end auto-close for classes (OQ-7 ratified non-goal —
  the ADR-038 R-3 close-guard stays a read-only consumer of this table).

## 13. Quality gates (final, live re-run 2026-08-07)

| Gate | Baseline (BCMP-011 IMPLEMENTED) | BCMP-012 | Result |
|---|---|---|---|
| pytest | 2,296/0 | **2,382/0** (298 warnings — same profile) | ✓ |
| ruff app/scripts | clean | clean | ✓ |
| mypy app/ | 596 files | **611 files** (596 + 20 new − 5 deleted) | ✓ |
| compileall | OK | OK | ✓ |
| configure_mappers | OK | OK (post `import app.main`) | ✓ |
| OpenAPI | 85 paths / 115 methods | **85 paths / 114 methods** (no DELETE) | ✓ |
| alembic heads | `f6b1a2c3d4e5` | **single head `a98ef970128f`**, current == head | ✓ |
| PG | 34 tables / 11 enums | unchanged (additive columns only) | ✓ |
| Runtime smoke | 200/200/401/405 | openapi 200 · docs 200 · unauthed 401 · DELETE 405 | ✓ |
| Live PG smoke | academic years PASS | **classes SMOKE PASS** (throwaway edunova_012) | ✓ |
| Migration roundtrip | PASS (edunova_011) | **PASS (edunova_012)** | ✓ |

New-test decomposition (86): **14 domain** + **17 application** + **14
infrastructure** + **26 API** + **4 read-repository contract row
(`class` — now 24 contracts)** + **11 framework-independence walk** (the
11-file classes domain package is discovered: 322 → 333).

## 14. Evidence inventory

- ADR-039 (frozen 2026-08-06) — `docs/architecture/adr/ADR-039-classes-domain-modernization.md`
- Migration — `backend/alembic/versions/a98ef970128f_bcmp012_classes_modernization.py`
- Domain — `backend/app/domains/classes/` (11 files)
- Application — `backend/app/application/classes/` (5 files)
- Infrastructure — `backend/app/infrastructure/persistence/classes/` (4 files)
- API — `backend/app/api/v1/classes.py` (replaced in place)
- Schemas — `backend/app/schemas/class_schema.py` (replaced in place)
- Seed — `backend/scripts/seed_identity_roles.py` (3-code family)
- Smoke runbook — `backend/scripts/smoke_classes_pg.py`
- Tests — domain/application/infrastructure/api/read-repository (86 new)
- Frozen retained — `app/repositories/program_repository.py` (untouched),
  `app/models/class_model.py` (+tenant_id/+version additive ONLY)
- Deleted — `app/services/class_service.py` (189 LOC),
  `app/repositories/class_repository.py` (11),
  `app/repositories/academic_year_repository.py` (47),
  `app/exceptions/classes.py` (21), `app/exceptions/academic_years.py` (12)
  — all 0 importers verified

## 15. Regression

- Full suite re-run after EVERY file change (final: 2,382/0).
- Frozen F3 auth rows (`/classes/` trailing slash) pass unchanged.
- 24 read-repository contracts pass (23 certified + class).
- Certified-adjacent zero-diff: the academic-year close-guard probe reads
  the same table via the retained `class_model.py` (ADR-038 R-3 smoke
  green in the full suite); `program_repository.py` untouched.
- Alembic single head; dev PG at head; app boots; configure_mappers OK;
  live PG smoke via real app classes PASS.

## 16. Remaining Findings summary

No findings against ADR-039. Three ratified non-goals recorded (F-1…F-3)
plus four INFO items (INFO-1 dev seed resolved; INFO-2 throwaway DB
hygiene; INFO-3 retained-model anchor; INFO-4 graphify lock —
environment-only). **BCMP-012 is ready for the independent certification
review (BCMP-012R — ADR-039 §14 12-item checklist).**
