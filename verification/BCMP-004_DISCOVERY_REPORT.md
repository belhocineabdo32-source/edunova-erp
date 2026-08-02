# BCMP-004 — Program Business Context: Phase 0 Discovery Report

| | |
|---|---|
| **Sprint** | BCMP-004 (Program business context) |
| **Status** | **PHASE 0 — DISCOVERY COMPLETE → STOP GATE HIT (CRITICAL R-1/R-2)** |
| **Mode** | READ-ONLY — zero code/schema/test modifications (only this report created) |
| **Architecture baseline** | LOCKED |
| **Prerequisites** | ADR-021 · ADR-025 · ADR-026 · ADR-027 · ADR-028 · ADR-029 · ADR-030 · BCMP Execution Standard |
| **Method** | Trust nothing — every claim verified from: live Postgres (`localhost:5433/edunova`), committed repository (`5a2b119`, tree clean), runtime wiring (`app/main.py`), test collections |
| **Date** | 2026-08-02 |

---

## 1. Executive Summary

The Program business context is a **second pre-existing DDD island — structurally identical to the Group island that BCMP-003 retired** (same legacy pattern, fictional schema, no tenant), but **larger and fully fiction-only**:

- **Production truth (live PG):** `programs` = 11 columns, `levels` = 12 columns, both created by the **initial migration** `ff5db1e83255` and never touched since. No `version`, **no `tenant_id`**, **no status enum** (program state = boolean `is_active` only — there is no `programstatus` PG type anywhere in the database). Uniqueness: `uq_program_code_per_school (school_id, code)` and `uq_level_code_per_program (program_id, code)` — **per-tenant / per-program**. FKs: `levels.program_id → programs(id)`, plus **`enrollments.program_id/level_id` and `groups.program_id/level_id` freeze identity**.
- **Island truth (committed repo):** `app/domains/academic/` (29 files — Program/Level/BookPackage/AssessmentPlan aggregates, 7 events, DRAFT/ACTIVE/ARCHIVED status, promotion/placement policy skeletons, `AcademicDomainService` ABC) + `app/application/program/` (8 commands, 3 queries, DTOs, handlers) + `app/infrastructure/persistence/program/` (tables `program_aggregates`/`program_levels`/`book_packages`/`assessment_plans`). **All four tables are ABSENT from live PG** (verified against `pg_tables`, 29 public tables). The island **has no tenant anywhere** (aggregate, commands, queries, DTOs, all 7 events — ADR-027/ADR-029 §7.3 violation), its `uq_program_ddd_code` uniqueness is **global** (production is per-school), and its level model replaces production `display_order` with `sequence_number`.
- **Wiring:** island is **100% unwired** — `main.py` mounts only the legacy `programs`/`levels` routers (10 endpoints, permission-gated, tenant-scoped); zero runtime code imports the island (import audit).
- **Tests:** **101 island tests** (47 domain + 36 application + 18 infrastructure) assert the fictional schema on a **sqlite-only substrate** (`metadata.create_all` — D3 violation); `tests/domains/shared/test_read_repository.py` still parametrizes the **island Program repository** as a fixture contract (4 tests).
- **Legacy surface (healthy anchor):** `ProgramService`/`LevelService` tenant-guarded with code-uniqueness; `ProgramRepository`/`LevelRepository` school-scoped; 10 endpoints permission-gated (`programs.*`/`levels.*`) with ID-008A authorization coverage; **however `delete_program`/`delete_level` are unguarded** → deleting a referenced program/level raises **FK IntegrityError → 500** (R-3 — the same defect BCMP-003 fixed for groups).
- **Consumers freeze identity (D2):** `groups.program_id/level_id` (FKs — BCMP-003 group validator reads legacy repos), `enrollments.program_id/level_id` (FKs) + denormalized `level_code/level_name`, `lessons.program_code/level_code` (denormalized strings, NOT NULL), assessment domain `program_id` (adjacent island, R-7).

**STOP GATE HIT.** Critical schema incompatibility (R-1) + tenant incompatibility (R-2) → **no implementation**. Recommended decision (ADR-030 precedent for Group): **retire the island + additive migration (`version`+`tenant_id`) + production-anchored DDD rebuild + legacy router cut-over, ratified by a new ADR (ADR-031)**.

---

## 2. Matrix 1 — Schema Matrix (production vs DDD)

### 2.1 `programs` (live PG, created in `ff5db1e83255` — never migrated since)

| Column | Type | Nullable | Default | DDD island (`program_aggregates`) | Verdict |
|---|---|---|---|---|---|
| `id` | varchar(36) | NO | — | `id` varchar(36) PK | ✓ compatible |
| `school_id` | varchar(36) FK→schools | NO | — | **— (absent)** | ✗ **MISSING — R-2** |
| `code` | varchar(20) | NO | — | `code` varchar(20) | ✓ type-compatible |
| `name` | varchar(100) | NO | — | `name` varchar(255) | ⚠ length divergence |
| `description` | varchar(255) | YES | — | **— (absent)** | ✗ MISSING |
| `display_order` | integer | NO | — | **— (absent)** | ✗ MISSING |
| `is_active` | boolean | NO | — | `status` varchar(20) DRAFT/ACTIVE/ARCHIVED | ✗ **DIVERGENT — fabricated enum, no production anchor** |
| `created_at` | timestamp (tz-less) | NO | — | `created_at` DateTime(tz) | ⚠ tz divergence |
| `created_by` | varchar(36) | YES | — | **— (absent)** | ✗ MISSING |
| `updated_at` | timestamp | NO | — | `updated_at` | ✓ |
| `updated_by` | varchar(36) | YES | — | **— (absent)** | ✗ MISSING |
| `version` | **— (no column)** | — | — | `version` ConcurrencyToken | ⚠ ADDITIVE needed (ADR-028 P4) |
| `uq_program_code_per_school` | UNIQUE(school_id, code) | | | `uq_program_ddd_code` UNIQUE(code) — **global** | ✗ **DIVERGENT — production allows cross-tenant code reuse** |

### 2.2 `levels` (live PG) vs `program_levels` (island)

| Column | Type | Nullable | Island | Verdict |
|---|---|---|---|---|
| `id` | varchar(36) PK | NO | `id` varchar(36) | ✓ |
| `school_id` | varchar(36) FK | NO | **— (absent)** | ✗ MISSING — R-2 |
| `program_id` | varchar(36) FK→programs | NO | `program_id` FK→**program_aggregates** | ✗ references fictional table |
| `code` | varchar(20) | **NO** | `code` varchar(10) **nullable** | ✗ type + nullability divergence |
| `name` | varchar(100) | NO | `name` varchar(255) | ⚠ length |
| `description` | varchar(255) | YES | **— (absent)** | ✗ MISSING |
| `display_order` | integer | NO | `sequence_number` | ✗ **DIVERGENT rename** |
| `is_active` | boolean | NO | **— (absent)** | ✗ MISSING |
| `created_at`/`updated_at` | timestamp | NO | present | ✓ |
| `created_by`/`updated_by` | varchar(36) | YES | **— (absent)** | ✗ MISSING |
| `version` | **— (no column)** | — | — | ⚠ ADDITIVE needed |
| `uq_level_code_per_program` | UNIQUE(program_id, code) | | `uq_program_level_sequence` UNIQUE(program_id, sequence_number) | ✗ divergent uniqueness key |

### 2.3 Fictional objects (no production counterpart — `pg_tables` verified absent)

| Object | Where | Verdict |
|---|---|---|
| `program_aggregates` table | infrastructure | ✗ FABRICATED |
| `program_levels` table | infrastructure | ✗ FABRICATED |
| `book_packages` table | infrastructure | ✗ FABRICATED |
| `assessment_plans` table | infrastructure | ✗ FABRICATED |
| `BookPackage` entity + `BookPrice` VO | domain | ✗ FABRICATED (no table/column anywhere) |
| `AssessmentPlan` entity | domain | ✗ FABRICATED |
| `ProgramStatus` DRAFT/ACTIVE/ARCHIVED | domain | ✗ FABRICATED (no `programstatus` PG enum; production = `is_active` boolean) |
| `PromotionPolicy` / `PlacementPolicy` | domain | ✗ FABRICATED skeletons (no runtime consumers) |
| `AcademicDomainService` | domain | ✗ FABRICATED ABC (no implementation) |

**Schema verdict: CRITICAL incompatibility** — the entire DDD catalog is fictional; only `id`/`code`/`name` identity types align with production.

---

## 3. Matrix 2 — Lifecycle Matrix (legacy runtime vs DDD aggregate)

| Aspect | Legacy runtime (production-anchored) | DDD island |
|---|---|---|
| Creation | `create_program` → row with `is_active=True` | `Program.create` → `status=DRAFT` |
| Status vocabulary | **boolean `is_active`** (no enum, no transitions) | `DRAFT/ACTIVE/ARCHIVED` with `can_transition_to` (DRAFT→ACTIVE, ACTIVE→ARCHIVED, ARCHIVED→ACTIVE) |
| Activation | N/A (no activate command; `is_active` toggled via PUT) | `activate()` — **requires ≥1 level** (invented guard; no such rule in production) |
| Archive/restore | N/A (no archive/restore in legacy — verified: only create/update/delete + `is_active` toggle) | `archive()`/`restore()` — unratified commands |
| Level management | separate `levels` table CRUD with `program_id` FK | embedded `levels[]` on aggregate: `add_level`/`remove_level` (sequence-numbered) |
| Book/assessment assignment | **does not exist** | `assign_book_package_to_level` / `assign_assessment_plan_to_level` — fabricated |
| Delete | `delete_program`/`delete_level` **unguarded** → FK IntegrityError → **500** when referenced (R-3) | **no delete command exists** on the aggregate |
| Code uniqueness | `uq_program_code_per_school` (per-school) | `uq_program_ddd_code` (global) + application check without tenant |
| Tenant | `school_id` from token → service/repo scoping on every operation | **zero tenant** |
| Events | none | 7 events — **all without `tenant_id`** (ADR-029 §7.3 violation) |

**Lifecycle verdict: CRITICAL semantic incompatibility** — the island invents a state machine, commands (activate/archive/restore), and guards that production does not have; production semantics (`is_active` boolean, per-school uniqueness, separate level table) are unrepresentable in the island. Any island transition/command would be **unratified behavior** if wired (F-2 lesson from BCMP-002A).

---

## 4. Matrix 3 — API Matrix (legacy endpoints vs DDD application)

| Aspect | Legacy (mounted in `main.py`) | DDD island |
|---|---|---|
| Endpoints | `GET/POST /programs`, `GET/PUT/DELETE /programs/{id}` (5) · `GET/POST /levels`, `GET/PUT/DELETE /levels/{id}` (5) — **10 endpoints, 6 OpenAPI paths** | **ZERO endpoints** — 8 commands + 3 queries, no router exists |
| Permissions | `programs.view/create/update/delete` + `levels.view/create/update/delete` (seed-ratified; ID-008A coverage parametrizes `/programs/` + `/levels/`) | N/A |
| Tenant | `get_current_tenant` → `school_id` on every service call | N/A (no tenant concept) |
| Schemas | `ProgramCreate/Update/Response` (code/name/description/display_order/is_active + id/school_id/timestamps), `LevelCreate/Update/Response` (+program_id) | `ProgramDTO` (id/code/name/status/levels[]), `LevelDTO` (sequence_number/book_package_name/assessment_plan_name) — **fictional shape** |
| Errors | `ProgramNotFoundException`→404, `ProgramAlreadyExistsException`→409, `LevelNotFoundException`→404, `LevelAlreadyExistsException`→409 (global `EduNovaException` handler); **DELETE referenced → unhandled IntegrityError → 500** | Failure codes NOT_FOUND/VALIDATION/INVALID_STATE/DOMAIN_ERROR — never surfaced (unwired) |
| OpenAPI | 61 total paths; program/level paths included | 0 DDD paths |

**API verdict: HIGH incompatibility** — the legacy surface is the only contract and is healthy except delete; the DDD application layer is unwired and its DTO shape does not match the production contract.

---

## 5. Matrix 4 — Repository Matrix

| Aspect | Legacy `ProgramRepository`/`LevelRepository` | DDD `ProgramRepository` (island) |
|---|---|---|
| Base | ORM (`app.models.program`/`level` — match live PG) | `Repository` + `IReadRepository` ABC |
| Tenant | `get_by_code(school_id, code)`, `exists_code(school_id, code)`, `list_by_school(school_id)` — **school-scoped everywhere** | `get_by_code(code)` — **global, no tenant**; `list_all()`/`get_active()` unscoped |
| Uniqueness check | per-school (matches `uq_program_code_per_school`) | global (matches fictional `uq_program_ddd_code`) |
| Level access | dedicated `LevelRepository` (program-scoped code check — `tests/repositories/test_level_repository.py`) | **no level repository** — levels are child entities embedded in `Program` |
| UoW | `SessionUnitOfWork` via services (`with self.uow`) | handlers use UoW (sqlite tests only) |
| Optimistic locking | none (no version column in production) | ConcurrencyToken in-memory; writes fictional version column |
| Persistence target | live `programs`/`levels` | fictional `program_aggregates`/`program_levels` (+ book/assessment tables) — **sqlite-only** |

**Repository verdict: CRITICAL** — DDD repository contract (`get_by_code` global, `list_all`) is incompatible with production tenant semantics; nothing can be wired without redesign.

---

## 6. Matrix 5 — Data Mapping Matrix

| Production field | Island mapping | Translation? | Verdict |
|---|---|---|---|
| `programs.is_active` bool | `ProgramStatus` DRAFT/ACTIVE/ARCHIVED | **none possible** (2-value bool vs 3-value enum; no equivalence exists) | ✗ fabricated semantic |
| `levels.display_order` | `Level.sequence_number` | rename only | ✗ gratuitous divergence |
| `levels.code` NOT NULL | `LevelCode \| None` nullable | n/a | ✗ nullability inversion |
| `programs.school_id` | — | n/a | ✗ missing (R-2) |
| `description`/`display_order`/`is_active` (program), `description`/`is_active` (level), `created_by`/`updated_by` | — | n/a | ✗ missing fields |
| `version` (absent in PG) | ConcurrencyToken | n/a | ⚠ additive column required (ADR-028 P4) |
| `tenant_id` (absent in PG) | — | n/a | ⚠ additive column required (ADR-027/ADR-030 §7) |
| `uq_program_code_per_school` | `uq_program_ddd_code` global | none possible | ✗ divergent uniqueness scope |

**Data mapping verdict: CRITICAL** — zero acceptable translations exist; the island would require **fabrication of semantics** (not translation) for every field, which ADR-028 §7/§8 and the BCMP Execution Standard forbid.

---

## 7. Matrix 6 — Tenant Matrix

| Layer | Legacy runtime | DDD island |
|---|---|---|
| Service | `school_id` derived from token, passed to every service method; `_get_program`/`_get_level` raise `NotFound*` when `school_id` mismatches → cross-tenant 404 | `AcademicDomainService` ABC — no tenant parameter |
| Repository | school-scoped (`list_by_school`, `get_by_code(school_id, …)`) | global (`get_by_code(code)`, `list_all()`) |
| Aggregate | n/a (ORM rows carry `school_id`) | `Program`/`Level` — **no tenant field** |
| Commands/queries | n/a | `CreateProgram`, `ActivateProgram`, `ArchiveProgram`, `RestoreProgram`, `AddLevelToProgram`, `RemoveLevelFromProgram`, `AssignBookPackageToLevel`, `AssignAssessmentPlanToLevel` + 3 queries — **none carries tenant** |
| DTOs | include `school_id` in responses | `ProgramDTO`/`LevelDTO` — no tenant |
| Events | n/a | all 7 events **lack `tenant_id`** — ADR-029 §7.3 violation (BCMP-003 events carry it) |
| HTTP | `get_current_tenant` dependency → 403 cross-tenant probe | no HTTP layer |

**Tenant verdict: CRITICAL** — ADR-027 (`school_id` IS `tenant_id`) and ADR-029 §7.3 (every event carries `tenant_id`) are violated at every island layer. Wiring the island as-is would create **cross-tenant data exposure** (global code uniqueness = cross-tenant lookup collisions).

---

## 8. Matrix 7 — Risk Register (R-1…R-8)

| ID | Severity | Risk | Evidence |
|---|---|---|---|
| **R-1** | **CRITICAL** | **Fictional schema** — all 4 DDD tables absent from live PG; 29 island files persist nowhere | `pg_tables` diff; `program_table.py` targets; sqlite-only tests |
| **R-2** | **CRITICAL** | **No tenant** at any island layer; global uniqueness | aggregate/commands/events/DTOs audited; `uq_program_ddd_code` |
| **R-3** | HIGH | **Legacy unguarded DELETE** — deleting referenced program/level → FK IntegrityError → **500** (BCMP-003 fixed the same defect for groups; still open for programs/levels) | `delete_program`/`delete_level` source; FKs `enrollments_program_id_fkey`, `enrollments_level_id_fkey`, `groups_program_id_fkey`, `groups_level_id_fkey`, `levels_program_id_fkey` |
| **R-4** | HIGH | **101 island tests assert fiction** (47/36/18) on sqlite `create_all` substrate — baseline inflation, no production coverage; `read_repository` still contracts island `ProgramRepository` (4 tests) | collected counts; `conftest.py` substrate |
| **R-5** | MED | **Vocabulary freeze** — `is_active` bool vs DRAFT/ACTIVE/ARCHIVED; `display_order` vs `sequence_number`; global vs per-school uniqueness; invented activate/archive/restore commands | Matrix 1/2/6 |
| **R-6** | MED | **Identity freeze** — FK consumers + denormalized strings: `groups.program_id/level_id`, `enrollments.program_id/level_id/level_code/level_name`, `lessons.program_code/level_code` (NOT NULL) | live FK inventory; `lessons` DDL |
| **R-7** | MED | **Adjacent islands** reference program identity: assessment aggregate `program_id` (own island per R-7 roadmap); finance `GroupPriceSet`; `read_repository` fixture (R-4) | `app/domains/assessment/entities/assessment.py` |
| **R-8** | LOW | No `programstatus` PG enum exists; a future status enum column would be **additive** (ADR-028 P4) and immutable under PG<16 (R-8 precedent) | `pg_type` query: zero results |

---

## 9. D1 — ACL Matrix (Dictionary Mapper Translation Feasibility)

| Island catalog item | Production equivalent | Translation possible? |
|---|---|---|
| `Program.code/name` | `programs.code/name` | ✓ 1:1 |
| `Program.status` DRAFT/ACTIVE/ARCHIVED | `programs.is_active` boolean | ✗ **NO** — 3-value enum cannot map to 2-value bool without fabrication |
| `Level.code/name` | `levels.code/name` | ✓ 1:1 (island nullable vs NOT NULL — validation gap) |
| `Level.sequence_number` | `levels.display_order` | ⚠ rename-only; semantically identical → zero-value divergence |
| `Level.book_package_name/assessment_plan_name` | — | ✗ **NO** — no production concept |
| `Program.levels[]` embedded | `levels` separate table | ✗ **NO** — aggregate shape incompatible with production relational shape (1:1 aggregate rule broken) |
| `BookPackage`/`AssessmentPlan`/policies | — | ✗ **NO** — fabricated |
| Global code uniqueness | per-school/per-program uniqueness | ✗ **NO** — different domain invariant |

**D1 verdict: NO ACL IS FEASIBLE.** Unlike a true ACL (same concept, different vocabulary), the island and production model **different concepts** (state machine vs boolean, embedded levels vs relational levels, fabricated entities vs nothing). ADR-028 Option D hybrid requires the mapper to be a **zero-translation identity** — impossible here. **The ADR-030 path applies: retirement + production-anchored rebuild**, not ACL.

---

## 10. D2 — Writer / Consumer Matrix

| Side | Component | Nature | Post-modernization plan |
|---|---|---|---|
| Writer | legacy `ProgramService`/`LevelService` (+ repos) | single-writer today; tenant-guarded; code-uniqueness | **retained** until DDD cut-over (single-writer rule, BCMP-003 precedent); then DDD handlers become writer |
| Reader (frozen) | `groups.program_id/level_id` FKs | BCMP-003 group validator reads legacy `LevelRepository`/`ProgramRepository` | read-only, preserved |
| Reader (frozen) | `enrollments.program_id/level_id` FKs + `level_code`/`level_name` | identity + denormalized display | preserved |
| Reader (frozen) | `lessons.program_code`/`level_code` (NOT NULL) | denormalized strings | preserved |
| Reader (adjacent) | assessment domain `program_id` | island itself (R-7 roadmap) | out of scope; identity preserved |
| Reader (adjacent) | finance `GroupPriceSet` | per ADR-030 §2 | out of scope; identity preserved |
| Consumer (test) | `test_read_repository.py` `("program", ProgramRepository, …)` | island contract | **swap/remove with island retirement** (−4 tests) |
| Consumer (test) | 101 island tests | fiction substrate | **retired with island** |

**D2 verdict:** single-writer retained (legacy), frozen readers preserved, island consumers removed with the island — no production code depends on the island (import audit: only `app/application/program` + own tests).

---

## 11. D3 — Test Parity Matrix

| Dimension | Legacy (production-anchored) | Island |
|---|---|---|
| Runtime tests | 28-test ID-008A authorization coverage parametrizes `/programs/` + `/levels/` (403/200); repository test `test_level_repository.py` (1 test — program-scoped uniqueness) | **zero** — no router exists |
| Domain tests | — | **47** (`tests/domains/academic/` — DRAFT→ACTIVE, BookPrice, level sequences — fiction) |
| Application tests | — | **36** (`tests/application/program/` — fiction) |
| Infrastructure tests | — | **18** (`tests/infrastructure/program/` — sqlite `create_all` substrate, fictional tables) |
| Contract tests | — | 4 `read_repository` parametrizations on island `ProgramRepository` |
| Coverage of production schema | 1 repo test + authz matrix | **0** — no island test touches `programs`/`levels` |

**D3 verdict: HIGH asymmetry** — production behavior has thin-but-real coverage; island coverage is voluminous (101) but 100% fictional. Baseline arithmetic for implementation (ADR-031): **2,423 − 101 (island) − 4 (read_repository) − 29 (framework parametrization, 29 files in `app/domains/academic/`) + TBD (new production-anchored tests)**.

---

## 12. Supporting Audits

### 12.1 Repository Structure Audit
- `app/domains/academic/` — **29 files, all island**: entities (program/level/book_package/assessment_plan), 7 events, 2 exceptions, 2 policy skeletons, repository ABC, service ABC, 4 value objects.
- `app/application/program/` — 8 commands / 3 queries / handlers / DTOs — only consumer: `app/application/__init__.py` export (cosmetic, O-1 pattern).
- `app/infrastructure/persistence/program/` — table/mapper/repository — persistence target fictional.
- Legacy: `app/services/program_service.py` + `level_service.py`, `app/repositories/program_repository.py` + `level_repository.py`, `app/models/program.py` + `level.py` (ORM **matches live PG** — verified columns).

##

### 12.2 Import Audit
- `app.domains.academic` imported by: `app/application/program/handlers.py` (island chain), `tests/domains/academic/*`, `tests/domains/shared/test_read_repository.py`, `tests/application/program/*`, `tests/infrastructure/program/*`. **No runtime (API/service/router) import.**
- `app.application.program` imported by `app/application/__init__.py` + its own tests only.

### 12.3 Runtime Audit
- `app/main.py` mounts: legacy `programs.router` + `levels.router`. **Zero DDD program endpoints.** All 10 endpoints permission-gated via `require_permission` with `get_current_tenant`.
- Runtime flow (verified pattern): token → tenant switch → `school_id` → service method → repo scoping → `EduNovaException` 404/409.

### 12.4 OpenAPI Audit
- 61 paths total (BCMP-003 baseline); program/level paths: `/programs` [get,post], `/programs/{program_id}` [delete,get,put], `/levels` [get,post], `/levels/{level_id}` [delete,get,put] — all legacy, all permission-protected.

### 12.5 Migration Audit
- `programs`/`levels` created in **`ff5db1e83255_initial_edunova_schema`** (migration #1); **no subsequent migration touches them**; alembic head = `1f2e9a40c5d1` = dev PG current (single head). Island tables have **no migration at all** — they exist only in test `metadata.create_all`.
- Live rows: 1 program + 1 level (tenant-smoke data) — migration must preserve (BCMP-003 precedent: 0 mismatches, 2 rows preserved).

### 12.6 Authorization Audit
- Permissions `programs.view/create/update/delete` + `levels.view/create/update/delete` seeded (`scripts/seed_identity_roles.py`), enforced on all 10 endpoints; ID-008A coverage tests parametrize `/programs/` + `/levels/` (28-test suite). Cross-tenant probe → 404 (legacy `_get_program`/`_get_level` raise `NotFound*` on school_id mismatch).

### 12.7 Tenant Audit
- Legacy: tenant-safe end-to-end (token → service → repo). Island: **zero tenant at every layer** (Matrix 6).

---

## 13. STOP GATE Determination

**GATE HIT — CRITICAL findings present.**

| Gate condition (BCMP Execution Standard) | Finding | Severity |
|---|---|---|
| Schema incompatibility | R-1: 4/4 island tables absent from live PG; entire DDD catalog fictional | CRITICAL |
| Tenant incompatibility | R-2: no tenant at any layer; global uniqueness | CRITICAL |
| Lifecycle incompatibility | fabricated DRAFT/ACTIVE/ARCHIVED + activate/archive/restore vs boolean `is_active` | CRITICAL |
| API incompatibility | island unwired (0 endpoints); DTO shape fictional | HIGH |
| Semantic incompatibility | `sequence_number` vs `display_order`; global vs per-school uniqueness; fabricated book/assessment concepts | HIGH |
| Data mapping incompatibility | D1: no translation feasible — ACL inapplicable | CRITICAL (supporting) |

**STOP: no implementation, no schema changes, no migrations.** Findings only, per the BCMP Execution Standard.

---

## 14. Final Decision & Recommendation

### Decision: **STOP** — proceed to ADR-031 (Program Domain Modernization) ratification.

### Recommended ADR-031 scope (ADR-030 pattern — evidence-backed, no fabrication):

1. **Retire the island** (`app/domains/academic/`, `app/application/program/`, `app/infrastructure/persistence/program/` + 101 island tests) — same mechanics as BCMP-003 Phase 1.
2. **Additive migration**: `programs.version` + `programs.tenant_id` (backfilled from `school_id`), `levels.version` + `levels.tenant_id`; **NO status enum** — `is_active` boolean is the production truth (a status enum would be fabrication; if a lifecycle is desired, the ADR must ratify it explicitly — do not invent DRAFT/ARCHIVED).
3. **Production-anchored rebuild**: `Program` aggregate mapped 1:1 to `programs` (code/name/description/display_order/is_active + timestamps + version/tenant), `Level` mapped 1:1 to `levels` (aggregate boundary decision for ADR — must preserve `uq_level_code_per_program` and per-school uniqueness).
4. **Commands**: create/update/delete only (matching legacy surface); **no activate/archive/restore** unless the ADR ratifies a status model.
5. **R-3 fix**: reference-guarded delete (409 over `levels.program_id`, `enrollments.program_id/level_id`, `groups.program_id/level_id`) — migrate the BCMP-003 group fix to programs/levels.
6. **All events carry `program_id` + `tenant_id`** (ADR-029 §7.3).
7. **NO ACL** (D1 infeasible); NO Shared Kernel changes; legacy `ProgramService`/`LevelService` retained as single-writer until cut-over.
8. **Baseline arithmetic**: 2,423 − 101 − 4 − 29 + TBD (new tests per the 8 standard suites).

### Roadmap note
ADR-028 labeled BCMP-004 "Program (B greenfield)". Discovery evidence corrects this: a production programs/levels surface exists (schema, services, API) → this is a **B+C modernization exactly like BCMP-003**. The "greenfield" label applied only because the island is unwired; the legacy anchor is real and must be preserved.

### Artifacts produced
- This report (only artifact — READ-ONLY phase; no code/schema/test changes; working tree contains only this file).
- Next: ADR-031 (ratification) → BCMP-004 Implementation sprint → BCMP-004R independent review.

---
*BCMP-004 Discovery · READ-ONLY · STOP GATE HIT · R-1/R-2 CRITICAL · trust nothing — every claim verified from live source, live PG, runtime, and tests.*
