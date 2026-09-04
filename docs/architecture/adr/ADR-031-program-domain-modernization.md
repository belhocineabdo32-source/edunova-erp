# ADR-031 — Program Domain Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Program** | EduNova ERP — Business Context Modernization |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · BCMP Execution Standard · BCMP-004 Discovery (STOP GATE HIT) |
| **Source of truth** | `verification/BCMP-004_DISCOVERY_REPORT.md` (findings R-1…R-8, matrices 1–7, D1–D3). Every decision below references Discovery evidence; nothing is invented. |
| **Scope** | Governance only. No implementation, no schema migration, no code. |
| **Date** | 2026-08-02 |

---

## 1. Context

BCMP-004 Discovery (Phase 0, READ-ONLY) verified `programs`/`levels` against live PG and discovered a pre-existing DDD **island** (`app/domains/academic/` — 29 files — plus `app/application/program/` and `app/infrastructure/persistence/program/`) built on a **fully fictional schema**: its four tables (`program_aggregates`, `program_levels`, `book_packages`, `assessment_plans`) are absent from live PG (Discovery §2.3), the aggregate carries **no tenant** (Discovery §7, R-2), and its lifecycle (`DRAFT/ACTIVE/ARCHIVED`, activate/archive/restore) has **no production counterpart** — production state is a boolean `is_active` with no enum (Discovery §3, Matrix 2). The STOP GATE was hit (CRITICAL R-1/R-2). This ADR resolves every Discovery finding and ratifies the production-aligned modernization catalog, unblocking BCMP-004.

**Production truth (Discovery §2, Matrix 1):** `programs` = 11 columns — `id, school_id(FK schools), code(20), name(100), description(255 NULL), display_order, is_active, created_at, created_by, updated_at, updated_by` + `uq_program_code_per_school` (per-school uniqueness). `levels` = 12 columns — `id, school_id(FK schools), program_id(FK programs), code(20 NOT NULL), name(100), description(255 NULL), display_order, is_active, created_at, created_by, updated_at, updated_by` + `uq_level_code_per_program`. **No `version`, no `tenant_id`, no status enum/column anywhere** (verified: no `programstatus`/`levelstatus` PG type exists). Both tables created by the initial migration `ff5db1e83255` and never touched since; alembic head `1f2e9a40c5d1` (Discovery §12.5).

**Legacy anchor (Discovery §1/§4, Matrix 3):** `ProgramService`/`LevelService` (tenant-guarded, code-uniqueness) + school-scoped `ProgramRepository`/`LevelRepository` + 10 permission-gated endpoints (`programs.*`/`levels.*`, ID-008A covered) mounted in `main.py`; ORM `app/models/program.py`/`level.py` match live PG. **Defect:** unguarded `delete_program`/`delete_level` → FK IntegrityError → 500 when referenced (R-3).

**Frozen identity consumers (Discovery D2/§8 R-6):** `enrollments.program_id/level_id` (FKs + denormalized `level_code`/`level_name`), `groups.program_id/level_id` (FKs — read by the BCMP-003 group validator), `levels.program_id` (FK), `lessons.program_code/level_code` (NOT NULL denormalized strings), assessment domain `program_id` (adjacent island, R-7).

---

## 2. Discovery Findings — Root Cause / Impact / Decision

| # | Finding (severity) | Root cause | Impact | **Decision** |
|---|---|---|---|---|
| **R-1** | Island layers built on **fictional schema** (CRITICAL) | Pre-existing island designed against a hypothetical shape: 4 tables (`program_aggregates`, `program_levels`, `book_packages`, `assessment_plans`) absent from live PG; no migration ever created them | Any wiring fails live verification; 101 tests assert fiction; island persists nowhere | **RETIRE all three island layers + 101 tests** (Island Retirement Matrix §11) |
| **R-2** | Island has **no tenant** at any layer (CRITICAL) | Island modeled before ADR-027 tenant strategy; global `uq_program_ddd_code` uniqueness vs production per-school `uq_program_code_per_school` | ADR-027 violation; cross-tenant exposure if ever wired | **RETIRE; never wire.** Rebuilt aggregates carry `tenant_id`; repo tenant-scoped (§5/§13) |
| **R-3** | Legacy unguarded DELETE → FK IntegrityError **500** (HIGH) | `delete_program`/`delete_level` delete unconditionally; consumers reference programs/levels via FKs (Discovery §2.2, D2) | 500s on referenced entities; no API contract (same defect BCMP-003 fixed for groups) | **Reference-guard → ConflictError → 409** (§5 delete rules, §6) |
| **R-4** | 101 island tests inflate false confidence (HIGH) | Island tests validate a schema that does not exist (sqlite-only `create_all` substrate — D3 violation) | Baseline 2,423 includes fiction; `read_repository` contracts island repo | **Retire 101 + 4 contract entries; recompute baseline** (Test Baseline Reconciliation §12) |
| **R-5** | Vocabulary freeze (MED) | Island vocab fabricated: `DRAFT/ACTIVE/ARCHIVED` vs production boolean `is_active`; `sequence_number` vs `display_order`; invented activate/archive/restore commands; fabricated `BookPackage`/`AssessmentPlan` concepts | Divergence if any island term leaks into production-anchored code | **Vocabulary freeze §9: production terms only; forbidden terms listed; no future ADR may reintroduce them** |
| **R-6** | Cross-BC identity freeze (MED) | enrollments/groups/lessons reference program/level identity (FKs + denormalized strings) | Id re-issuance or vocabulary change breaks frozen BCs | **Identity immutable; storage vocabulary frozen; deletion guarded (R-3)** |
| **R-7** | Adjacent islands reference program identity (MED) | assessment aggregate carries `program_id`; finance `GroupPriceSet`; `read_repository` fixture contracts island repo | Confusion with Program BC scope | **Recorded; excluded from BCMP-004; revisit per roadmap (ADR-030 §2)** |
| **R-8** | No status enum exists; future enum is additive + immutable PG<16 (LOW) | Production never had a program status enum; island invented one | A future enum column would be additive (ADR-028 P4) and immutable (BCMP-002 precedent) | **No enum now (boolean `is_active` is the contract); any future status enum requires a new ADR** |

---

## 3. Decision Matrix

| Finding | Decision | Rationale | Affected layers | Certification impact |
|---|---|---|---|---|
| R-1 | Retire islands | Fictional schema proven by live PG (`pg_tables`); zero runtime consumers (Discovery §12.2/12.3) | `app/domains/academic/`, `app/application/program/`, `app/infrastructure/persistence/program/`, island tests | Test baseline recompute (R-4); no runtime surface change |
| R-2 | Retire; rebuilt aggregates carry `tenant_id` | ADR-027 mandatory; per-school uniqueness preserved | new domain/application/infrastructure | ADR-027 compliance restored |
| R-3 | Delete-guard → 409 | Consumers freeze identity (D2); legacy 500 is a defect; BCMP-003 precedent | repository, router error map, tests | API contract: DELETE referenced → 409 |
| R-4 | Baseline recompute | G5 gate; honest metrics | tests | BCMP-004 report shows arithmetic |
| R-5 | Vocabulary freeze | No fabrication (ADR-028 §7/§8); production terms only | value objects, DTOs, schemas, docs | zero-translation mapper; frozen terms list |
| R-6 | Identity freeze | Frozen readers (D2) | none (contract) | storage vocabulary = contract |
| R-7 | Excluded | Scope discipline (ADR-030 §2) | none | none |
| R-8 | No enum; `is_active` boolean | Production reality only; no invented semantics | domain model | lifecycle = boolean toggle (legacy parity) |

---

## 4. Program Catalog — production-aligned model (Program + Level)

### 4.1 Aggregate boundary (Discovery Matrix 5 — D1: no translation feasible)
Production keeps `programs` and `levels` as **two tables with FK** (`levels.program_id → programs(id)`). The island embedded `levels[]` inside `Program` against a fictional table — **rejected**. Per ADR-028 (aggregate 1:1 with table), BCMP-004 ratifies **two aggregates**:

- **`Program`** — 1:1 with `programs`; owns program-level identity, invariants, lifecycle.
- **`Level`** — 1:1 with `levels`; references `Program` by `program_id` (identity only, no navigation/ORM relationship in the domain layer); requires its own repository (the island had none — Discovery Matrix 4).

### 4.2 Program aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | ProgramId | `id` | identity (uuid string) |
| `tenant_id` | str | `school_id` | ADR-027: zero translation (`school_id` **is** `tenant_id`); both columns kept; mapper guarantees equality on every write |
| `code` | ProgramCode VO | `code` | ≤20 chars; **unique per tenant** (`uq_program_code_per_school` — production invariant; island's global `uq_program_ddd_code` rejected) |
| `name` | str | `name` | ≤100 chars |
| `description` | str \| None | `description` | optional |
| `display_order` | int | `display_order` | island's `sequence_number` rejected (§9) |
| `is_active` | bool | `is_active` | **the only state** — boolean, legacy parity; no status enum, no derived semantics (R-5/R-8) |
| `created_at/updated_at/created_by/updated_by` | audit | same | passthrough (platform-wide unpopulated — BCMP-001R Obs-4 analog) |
| `version` | ConcurrencyToken | `version` | **additive column** (ADR-028 P4; §8) |

### 4.3 Level aggregate

| Attribute | Type | Source column | Notes |
|---|---|---|---|
| `id` | LevelId | `id` | identity |
| `tenant_id` | str | `school_id` | ADR-027 zero translation |
| `program_id` | str | `program_id` | FK identity to Program; **same-tenant + program-exists validation** (legacy invariant, Discovery Matrix 5) |
| `code` | LevelCode VO | `code` | ≤20 chars; **NOT NULL** (island's nullable `LevelCode` rejected); unique per program (`uq_level_code_per_program`) |
| `name` | str | `name` | ≤100 chars |
| `description` | str \| None | `description` | optional |
| `display_order` | int | `display_order` | NOT `sequence_number` (§9) |
| `is_active` | bool | `is_active` | boolean; the only state |
| audit + `version` | — | same | as Program |

### 4.4 Ownership / relationships / uniqueness / invariants
- **Ownership:** `Program` owns `Level` via `program_id` (FK exists in production — no new FK, no cascade in DDD; delete is guarded, §4.5).
- **Tenant:** every aggregate, command, query, DTO, and event carries `tenant_id` (ADR-027; Discovery R-2).
- **Uniqueness (dual-enforced):** program code unique per tenant (`uq_program_code_per_school` — production index); level code unique per program (`uq_level_code_per_program` — production index). Application-level checks mirror legacy `ProgramService`/`LevelService` duplicate checks. **No new unique indexes invented.**
- **Invariants (enforced at application layer, P6):**
  1. `code` non-empty, ≤20 (Program/Level) — value object validation.
  2. Program code unique per tenant; level code unique per program.
  3. `level.program_id` references an existing same-tenant program (legacy `_validate_relationships` parity).
  4. Tenant isolation on every read/write (repository scoping).
  5. No invariant referencing `sequence_number`, book packages, assessment plans, or status transitions (fabricated — rejected).

### 4.5 Delete rules (R-3 resolution)
- `DeleteProgram` → **guarded**: referenced by `levels.program_id`, `enrollments.program_id`, `groups.program_id` → **ConflictError → 409**.
- `DeleteLevel` → **guarded**: referenced by `enrollments.level_id`, `groups.level_id` → **ConflictError → 409**.
- Reference inventory lives in the repository (BCMP-003 `SqlAlchemyGroupRepository._assert_not_referenced` pattern; per-table column map: `enrollments.program_id/level_id`, `groups.program_id/level_id`, `levels.program_id`).
- No cascade deletes in the DDD layer; production FKs remain the database-level backstop (reached only on bypass — 500 replaced by 409 at the API).

---

## 5. Lifecycle — production reality only (Discovery §3, Matrix 2)

**State = boolean `is_active`.** There is no status enum, no transition matrix, no DRAFT/ARCHIVED — production has never had one (verified: no `programstatus`/`levelstatus` PG type; legacy services expose no activate/archive/restore; Discovery §12.5/§3). **No status enum is introduced** (R-8): ADR-028 forbids fabrication, and a 3-value enum cannot be derived from a boolean (D1: translation infeasible).

**Commands (exactly the legacy surface — nothing more):**

| Command | Guard / behavior |
|---|---|
| `CreateProgram` | code unique per tenant (409 on duplicate); defaults: `display_order`, `is_active=True` (legacy parity) |
| `UpdateProgram` | tenant-scoped; duplicate-code check on code change; `is_active` toggleable (legacy PUT parity — it is a plain field, not a transition) |
| `DeleteProgram` | reference-guarded → 409 (R-3) |
| `CreateLevel` | program exists + same-tenant; code unique per program (409 on duplicate) |
| `UpdateLevel` | tenant-scoped; duplicate-code check; `is_active` toggleable |
| `DeleteLevel` | reference-guarded → 409 (R-3) |

**Queries:** `ListPrograms`, `GetProgram`, `ListLevels` (by program, tenant-scoped), `GetLevel` — all tenant-scoped (P3).

**Rejected operations (explicit, → 422/VALIDATION):**
- `ActivateProgram` / `ArchiveProgram` / `RestoreProgram` — fabricated commands; **never implemented**.
- `AddLevelToProgram`/`RemoveLevelFromProgram` embedded-level operations — rejected (relational model; separate Level commands).
- `AssignBookPackageToLevel` / `AssignAssessmentPlanToLevel` — fabricated concepts; **never implemented**.
- Any status transition, any `sequence_number` semantics, any cross-tenant read/write.

**Business rules:** per-school program code uniqueness; per-program level code uniqueness; level must belong to an existing same-tenant program; boolean `is_active` is a plain togglable attribute (no transition guards, no derived states).

---

## 6. Event Catalog (public, v1)

Six events — three per aggregate. Every event carries `tenant_id` + aggregate id (ADR-027 ambient context, ADR-029 §7.3 analog), plus `program_id` on Level events (parent identity). **Consumers: none in-tree today** (no subscribers; outbox-ready — BCMP-003 precedent). Contract frozen for future BCs.

| Event | Publisher | Payload | Version |
|---|---|---|---|
| `ProgramCreated` | `Program.create` | program_id, tenant_id, code, name, description, display_order, is_active | v1 |
| `ProgramUpdated` | `Program.apply_update` | program_id, tenant_id, changed: {field: (old, new)} (code/name/description/display_order/is_active) | v1 |
| `ProgramDeleted` | delete flow (aggregate publishes before guarded removal) | program_id, tenant_id | v1 |
| `LevelCreated` | `Level.create` | level_id, program_id, tenant_id, code, name, description, display_order, is_active | v1 |
| `LevelUpdated` | `Level.apply_update` | level_id, program_id, tenant_id, changed: {field: (old, new)} | v1 |
| `LevelDeleted` | delete flow | level_id, program_id, tenant_id | v1 |

No `StatusChanged` events (there is no status — R-8). No book-package/assessment-plan events (fabricated concepts rejected). Published post-commit by handlers (BCMP-003 pattern — no phantom events on failed operations).

---

## 7. Persistence (additive only — ADR-028 §9)

Single migration `bcmp004_program_modernization` (down_revision `1f2e9a40c5d1`):

| Change | Type | Notes |
|---|---|---|
| `programs.version` INTEGER NOT NULL server_default '1' | ADD | ConcurrencyToken (P4); no backfill needed (default) |
| `programs.tenant_id` STRING(36) NOT NULL server_default '' | ADD | backfilled `UPDATE programs SET tenant_id = school_id WHERE tenant_id = ''`; BCMP-002/003 precedent |
| `ix_programs_tenant_id` | ADD INDEX | P3 scoping |
| `levels.version` INTEGER NOT NULL server_default '1' | ADD | ConcurrencyToken |
| `levels.tenant_id` STRING(36) NOT NULL server_default '' | ADD | backfilled from `school_id` |
| `ix_levels_tenant_id` | ADD INDEX | P3 scoping |
| nothing else | — | no drops, no renames, no enums, no new FKs, no new unique indexes (R-8; production indexes untouched) |

`school_id` retained for legacy consumers (relationships, legacy repos); mapper enforces `school_id == tenant_id` on every write (single writer — no drift). Downgrade: drop indexes + 4 columns (both tables; enum absent). Live rows (1 program + 1 level, tenant-smoke) preserved — backfill verification gate (0 mismatches, BCMP-003 precedent). **No breaking changes.**

---

## 8. ACL

**Decision: NO ACL required.** Rationale (Discovery §9, D1): the island and production model **different concepts** — a 2-value boolean cannot translate to the island's 3-value enum; embedded `levels[]` cannot map to the relational `levels` table; global uniqueness cannot map to per-school uniqueness. ACL requires the same concept in different vocabulary — here there is no vocabulary overlap to protect. The rebuilt catalog is *identical* to production (same fields, same columns, `school_id`≡`tenant_id` alias = identity mapping), so the mapper is a **zero-translation identity mapper** (BCMP-002 §7.4 / BCMP-003 §8 precedent; mapping lives in `infrastructure/persistence/program/`, never in `app/domains/`).

- **Scope:** none — no ACL ever introduced.
- **Lifetime:** N/A (never created).
- **Removal conditions:** N/A. If a future BC introduces divergent program semantics, a new ADR introduces the ACL then (lifetime/removal conditions defined in that ADR).

---

## 9. Legacy Vocabulary Freeze

**Approved terms (production vocabulary — the only legal vocabulary):** `program`, `level`, `code`, `name`, `description`, `display_order`, `is_active`, `school_id`, `tenant_id`, `version`, `created_at`, `created_by`, `updated_at`, `updated_by`, `ProgramId`, `LevelId`, `ConcurrencyToken`, `uq_program_code_per_school`, `uq_level_code_per_program`.

**Forbidden terms (fabricated — may never reappear in any layer, docs, or future ADR without a new ADR):**

| Term | Discovery evidence |
|---|---|
| `DRAFT`, `ACTIVE` (as enum token), `ARCHIVED`, `ProgramStatus`, `LevelStatus` | no PG enum; production state = boolean `is_active` (Matrix 1/2) |
| `sequence_number` | production column is `display_order` (Matrix 2) |
| `book_package`, `assessment_plan`, `BookPrice`, `AssignBookPackageToLevel`, `AssignAssessmentPlanToLevel` | no production table/column/concept (Matrix 1/2) |
| `program_aggregates`, `program_levels`, `book_packages`, `assessment_plans` | absent from live PG (`pg_tables`) |
| `uq_program_ddd_code` | global uniqueness — production is per-school |
| `ActivateProgram`, `ArchiveProgram`, `RestoreProgram`, `AddLevelToProgram`, `RemoveLevelFromProgram` | no such legacy commands (Matrix 2) |
| `PromotionPolicy`, `PlacementPolicy`, `AcademicDomainService` | fabricated skeletons, no runtime consumers (Matrix 1) |
| `GetProgramLevelsQuery`, `ListActiveProgramsQuery` (as island-defined) | island query surface; replaced by production-aligned queries (§5) |

**Enforcement:** the BCMP-004 implementation and every future ADR must use only approved terms. Violation = deviation requiring ADR amendment (A1 precedent).

**Clarifying note — 2026-08-24 (act GOV-03; authority ADR-033 §20, Amendment A2).**

**Exactly one column is released from this freeze:** `programs.requires_placement_test` (`BOOLEAN NOT NULL DEFAULT false`, additive, on `programs` — not on `levels`, and not on ADR-044's `curricula` or `scopes`). It joins the approved-terms list above. Authority: Product Truth §29 **OD-2**, which requires that whether a program needs a placement test be program configuration; the ownership split is ruled at ADR-033 §20.2.

**`PlacementPolicy` remains forbidden,** and the distinction is the whole point of the ruling: a boolean flag *declares whether* a placement test is required, whereas a policy object would *decide how* placement is conducted or scored — and deciding how is not Program's. Everything else in row 198 (`PromotionPolicy`, `AcademicDomainService`) and every other row of this table is untouched. No Program table, command, event, query, or further column is released.

**ADR-044**, which re-affirmed this freeze while adding Curriculum and Scope, is narrowed by exactly the same one column and no more; its configuration surface acquires no placement dimension.

Program **reads** nothing placement-related: the flag is written and read through Program's own surface under the existing `programs.update` / `programs.view` permissions (no new permission code — ADR-033 §20.9), and Admission consults it through a Program-side query, never a direct table read.

---

## 10. Runtime (single writer)

- **Legacy `ProgramService`/`LevelService` remain the sole writers** of `programs`/`levels` until cut-over inside BCMP-004 (ADR-028 single-writer rule). **Parallel writes prohibited.**
- Cut-over = atomically route the 10 existing endpoints through the new DDD handlers (same contract, permission-gated) — same mechanics as BCMP-003 Phase 6; legacy services become unreachable via API but are **retained** (zero-consumer audit decides removal; BCMP-002/003 precedent retains legacy `app/models/*.py` additively — enrollment/group relationships and legacy repos still reference them).
- `app/models/program.py` + `app/models/level.py` retained additively.
- No new tables are mounted; the DDD repositories persist to the **existing** `programs`/`levels` tables (additive columns only, §7).

---

## 11. Island Retirement Matrix

**Path correction (evidence over label):** the Discovery report and this ADR reference the actual island location — `app/domains/academic/` (29 files, Discovery §12.1). The new production-anchored home is `app/domains/program/` (new package, §4).

| Layer | Decision | Evidence |
|---|---|---|
| `app/domains/academic/` (29 files: entities program/level/book_package/assessment_plan, 7 events, 2 exceptions, 2 policy skeletons, repository ABC, service ABC, 4 value objects) | **RETIRE** | fictional vocab (R-1/R-5), no tenant (R-2), no migration (R-1) |
| `app/application/program/` (8 commands, 3 queries, handlers, DTOs) | **RETIRE** | unwired (Discovery §12.2/12.3); imports retire with domain |
| `app/infrastructure/persistence/program/` (table/mapper/repo) | **RETIRE** | targets 4 tables absent from live PG; sqlite-only tests (D3 violation) |
| island exports in `app/application/__init__.py` | **CLEAN** | remove program island import lines (BCMP-003 precedent) |
| `tests/domains/academic/` (47) + `tests/application/program/` (36) + `tests/infrastructure/program/` (18) | **RETIRE** | 101 tests assert fiction (R-4) |
| `tests/domains/shared/test_read_repository.py` `("program", ProgramRepository, …)` contract entry | **REWRITE fixture** | remove island entry at retirement (−4); **re-add** production-anchored `ProgramRepository`/`LevelRepository` entries after rebuild (BCMP-003 swapped AcademicGroup → production-anchored aggregates) |
| Legacy `program_service.py`, `level_service.py`, `program_repository.py`, `level_repository.py`, `models/program.py`, `models/level.py`, `api/v1/programs.py`, `api/v1/levels.py`, seed permissions, `tests/repositories/test_level_repository.py`, ID-008A authorization entries | **KEEP** | production-anchored; single-writer until cut-over (§10); R-6 consumers |
| New `app/domains/program/` (Program + Level aggregates, 6 events, exceptions, repositories, VOs) | **REWRITE (new)** | production-anchored per §4–§6 |
| New `app/application/program/` (6 commands, queries, handlers, DTOs) | **REWRITE (new)** | per §5 |
| New `app/infrastructure/persistence/program/` (program_table.py, level_table.py, zero-translation mappers, repos) | **REWRITE (new)** | per §7/§8 |
| Merge | **NONE** | zero Shared Kernel changes (ADR-021); zero merges into other BCs |

---

## 12. Test Baseline Reconciliation

| Item | Count | Disposition |
|---|---|---|
| Current baseline (as certified by BCMP-003R) | 2,423 | — |
| Island tests removed (47 domain + 36 app + 18 infra) | −101 | R-4 |
| `read_repository` island contract entry | −4 | R-4 (re-added after rebuild) |
| Framework parametrization (29 `.py` files in `app/domains/academic/` retired) | −29 | R-4 (new domain sources re-added as +F) |
| New BCMP-004 tests (domain: Program+Level invariants/uniqueness/guards; application: 6 commands + queries, tenant; infra: scoping/version/parity both dialects; API: 10 legacy endpoints + 409/tenant matrix) | +F + N (N ≥ 88 — BCMP-003 parity target) | G5 |
| **New baseline** | **2,423 − 101 − 4 − 29 + F + N** | exact arithmetic re-derived empirically in the BCMP-004 implementation report (G5 gate) |

---

## 13. Roadmap

| Sprint | Scope | Exit |
|---|---|---|
| **BCMP-004** | Implementation per this ADR: island retirement (R-1/R-2/R-4) → addi
tive migration (§7) → production-anchored Program+Level domains (§4–§6) → tenant-scoped repos + zero-translation mappers → application (6 commands + queries) → router cut-over (10 legacy endpoints, same contract, permission-gated; delete-guard 409) → parity → certification gates G1–G8 | `BCMP-004_IMPLEMENTATION_REPORT.md` + `BCMP-004_CERTIFICATION_REPORT.md`; all gates green |
| **BCMP-004R** | Independent review (READ-ONLY, mandatory B+C — R-2 of BCMP-PROGRAM-001); trust nothing — live evidence only | `BCMP-004R_CERTIFICATION_REVIEW.md` |
| **BCMP-004A** | Corrective sprint (if findings; findings-only, STOP-before-implement) | `BCMP-004A_IMPLEMENTATION_REPORT.md` |
| **BCMP-004AR** | Focused review (OGR-001; certification restored only on PASS) | `BCMP-004AR_CERTIFICATION_REVIEW.md` |
| Commit | commit-per-sprint (standard stage 7) | clean tree |

**Exit criteria (BCMP-004):** 2,423−101−4−29+F+N tests passing with zero failures · ruff clean (app/ only; F-06 test-lint tracked) · mypy `mypy app` clean (659 files) · compileall + configure_mappers · alembic single head = dev current · OpenAPI 61 paths (no new paths — 10 legacy endpoints re-routed; NO additive endpoints this sprint: `is_active` is a PUT field, not a transition endpoint) · migration roundtrip + live-PG smoke (0 backfill mismatches, 2 rows preserved) · domain-freeze diff empty · legacy consumers import clean (`enrollment_service`, `group_service`, `billing_service`, `app/models/program.py`, `app/models/level.py`) · R-7 adjacent islands untouched.

---

## 14. Quality — compliance verification

| Requirement | Compliance |
|---|---|
| ADR-021 bounded exception | Rebuilt exceptions live **only** in new `app/domains/program/`; zero files under `app/domains/shared/`; other BC domains untouched (G1) |
| ADR-025/026 | Shared Kernel/identity primitives reused (`tenant_id`, shared event/result/aggregate machinery, strongly typed ids) |
| ADR-027 | `school_id` = `tenant_id` zero translation; every event carries `tenant_id` (§6); repo tenant-scoped |
| ADR-028 | Additive-only schema (§7); strangler cut-over (§10); single-writer; no ACL (§8 — zero-translation mapper); storage vocabulary frozen (§9); no fabrication (D1 respected) |
| ADR-029 | Catalog format precedent: commands/events with §7.3 payloads; no unratified semantics (F-2 lesson — this ADR **is** the ratification) |
| ADR-030 | Retirement mechanics, additive column pattern, delete-guard pattern, mapper `_version`/`_base_version` restore, error mapping 404/409/422 precedent reused verbatim |
| Execution Standard | Discovery → STOP → ADR stage followed; P1–P11 patterns; G1–G8 gates; artifact naming; commit-per-sprint |

---

## 15. Success Criteria

- [x] Every Discovery finding (R-1…R-8) resolved (Decision Matrix §3)
- [x] Production-aligned catalog approved — Program + Level (§4)
- [x] Lifecycle = production reality only: boolean `is_active`, no status enum (§5)
- [x] Event catalog with tenant_id + program_id approved (§6)
- [x] Vocabulary freeze approved (§9)
- [x] Island retirement approved (§11)
- [x] Test reconciliation approved (§12)
- [x] Legacy single-writer ratified until cut-over (§10)
- [x] **BCMP-004 UNBLOCKED**

---

**ADR-031 — APPROVED — Program Domain Modernization — FROZEN.** The catalog in §4–§6, the vocabulary freeze in §9, and the retirement in §11 are the BCMP-004 contract. Any deviation requires an ADR amendment (A1 precedent).
