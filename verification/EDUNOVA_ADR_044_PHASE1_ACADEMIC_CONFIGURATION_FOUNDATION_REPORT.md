# EDUNOVA ADR-044 PHASE 1 — ACADEMIC CONFIGURATION FOUNDATION IMPLEMENTATION REPORT

**Act:** Implementation authorized for Q1–Q3 only (ADR-044 Phase 1)
**Date:** 2026-08-16
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · scale 10.79.0
**Status:** PHASE 1 COMPLETE — Q1/Q2/Q3 IMPLEMENTED · Q4–Q17 RATIFIED/DECIDED, NOT IMPLEMENTED

---

## A. Baseline / HEAD
Backend 2,563 tests · Frontend 97 tests (14 files) · typecheck/build clean · ruff app clean — all verified by running the actual suites before implementation. Tag v2.0.0 unchanged; no dependency upgrades; no version bump (repo convention: no release authorized).

## B. Source-of-Truth Documents Inspected
ADR-044 (ratified + §11 Q1–Q17 decisions) · Phase-0 Decision Register (Part B) · Master Matrix · Master Scenarios · UX Blueprint · Configurable Curriculum & Assessment Model doc · ADR-031 (frozen) · ADR-034 (frozen) · ADR-043 · current Program/Level implementation (domain entities, application handlers, persistence tables/repositories, API routers, migrations, permission seed, frontend selectors).

## C. Q1 Implementation — Program → 0..N Curriculum
New first-class `Curriculum` domain following the existing Program/Level architecture conventions end-to-end:
- **Domain:** `Curriculum` aggregate (tenant-scoped; `program_id` parent identity; `_MUTABLE_DETAILS` = code/name/description/display_order/is_active only — boolean is_active, no status enum), `CurriculumCode` value object (≤20 chars), `CurriculumId`, events `CurriculumCreated/Updated/Deleted`, `InvalidCurriculumConfigurationError`, `CurriculumRepository` contract.
- **Persistence:** `curricula` table (id String(36), school_id, tenant_id, program_id, code/name/description/display_order/is_active, audit columns, version ConcurrencyToken; `uq_curriculum_code_per_program`; indexes on school_id/program_id/tenant_id), mapper, tenant-scoped `SqlAlchemyCurriculumRepository` (unscoped writes refused; delete guard: curricula with levels → ConflictError → 409).
- **Application:** Create/Update/Delete commands + handlers (parent program same-tenant VALIDATION → 400; duplicate code per program CONFLICT → 409; version-guarded update; post-commit events), Get/List queries (List supports `program_id` filter), CurriculumDTO.
- **API:** `GET/POST/PUT/DELETE /curricula` (+ `GET /curricula?program_id=`), permission-gated `curriculum.view/create/update/delete`, cross-tenant probe 403, optimistic concurrency 409.
- **Invariants enforced:** Curriculum belongs to exactly one Program; cannot cross tenants (validator checks program.school_id == tenant).

## D. Q2 Implementation — Curriculum → 0..N Level (Level is Curriculum-scoped)
The critical architectural change: **Curriculum is now the authoritative parent of Level; `levels.program_id` was removed.**
- **Level aggregate/entity:** `program_id` → `curriculum_id` (create + reparentable via PUT, per ADR-031 legacy surface parity); event payloads now carry `curriculum_id` (supersedes ADR-031 §6 program_id payload — recorded in governance).
- **Persistence:** `levels.curriculum_id` NOT NULL with `uq_level_code_per_curriculum`; repository `list_by_curriculum` / `get_by_code(curriculum_id, code)`; delete guard unchanged (enrollments/groups).
- **API contract change (documented):** OLD `LevelCreate.program_id` / `LevelResponse.program_id` → NEW `curriculum_id`; `GET /levels?curriculum_id=` filter added. The change is directly required by Q2 (ratified business model is authoritative over legacy surface).
- **Downstream reconciliation:** the three legacy level↔program pairing validators (Admission, Assessment, Group) now resolve **Level → Curriculum → Program**; the Program delete guard now fires on `curricula` (Program → Curriculum → Level chain).
- **Level capabilities preserved:** code/name/display_order/is_active tenant configurability, uniqueness rules (now per-curriculum), delete protections, tenant isolation, CRUD behavior. A1–C1 / Beginner-Advanced / MAS 1–12 remain expressible through configuration; no enums introduced; no CEFR; no MAS-specific behavior.

## E. Q3 Implementation — Level → 0..N Scope/Unit
New first-class `Scope` domain (academic curriculum scope — explicitly NOT the lesson `unit_number` label, which remains unchanged on lessons):
- **Domain:** `Scope` aggregate (tenant-scoped; `level_id` parent; same mutable-details surface), `ScopeCode` value object, `ScopeId`, events `ScopeCreated/Updated/Deleted`, `InvalidScopeConfigurationError`, `ScopeRepository` contract.
- **Persistence:** `scopes` table (same conventions; `uq_scope_code_per_level`; indexes school_id/level_id/tenant_id), mapper, tenant-scoped `SqlAlchemyScopeRepository` (scopes have no children — deletion allowed, no reference gate).
- **Application:** Create/Update/Delete handlers (parent level same-tenant VALIDATION → 400; duplicate per level → 409; reparent validation), Get/List queries (`level_id` filter), ScopeDTO.
- **API:** `GET/POST/PUT/DELETE /scopes` (+ `GET /scopes?level_id=`), permission-gated `scopes.view/create/update/delete`, cross-tenant 403.
- **School-specific labels** (Unit / Chapter / Scope — e.g., "Unit 1", "Chapter 2") are expressed via the configured code/name; no hard-coded structure vocabulary.

## F. Curriculum Domain
See §C. Fields derived from the Program/Level conventions only: id, school_id, tenant_id, program_id, code(20), name(100), description(255, nullable), display_order (ge 1), is_active (boolean), audit columns, version. No invented fields (no book/assessment/pricing/CEFR columns).

## G. Level Relationship Migration
Migration `e7a4b2c1d5f6_adr044_phase1_academic_configuration` (down_revision `c2a3b4c5d6e7`):
- Creates `curricula` + `scopes`; PG native path / SQLite batch-rebuild path (the shared sqlite migration chain stays green — verified by `test_identity_migration`).
- **Data-preservation strategy (deterministic, documented rationale):** every existing Program receives ONE DEFAULT curriculum (`code='DEFAULT'`, `name='Default'`, display_order 1, audit columns copied from the program); every existing Level is attached to its program's DEFAULT curriculum. Rationale: Q2 requires exactly-one-Curriculum per Level; the legacy schema has no curriculum concept, so no source-grounded business mapping exists; the per-program DEFAULT curriculum is the only deterministic mapping that preserves every Level, keeps the Program↔Level grouping intact through Level → Curriculum → Program, and creates no orphans or cross-tenant links. Operators can rename/split curricula afterwards through the new surface.
- Downgrade reverses (program_id backfilled from curricula; curricula dropped).
- **Live PG validation (throwaway DB, dropped afterwards):** 1 program + 3 levels inserted at the pre-Phase-1 head → upgrade → curricula=1 (DEFAULT), orphan levels=0, cross-tenant=0, `curriculum_id` NOT NULL, `uq_level_code_per_curriculum` present, `program_id` column absent, scopes table present; downgrade restored program_id on all 3 levels; re-upgrade idempotent. No level deleted, no level id changed.

## H. Scope Domain
See §E.

## I. API Changes
- NEW: `GET/POST/PUT/DELETE /curricula`, `GET /curricula?program_id=` (list filter), `GET/POST/PUT/DELETE /scopes`, `GET /scopes?level_id=`.
- CHANGED: `GET/POST/PUT/DELETE /levels` — `program_id` → `curriculum_id` (create payload, response field, PUT reparent); `GET /levels?curriculum_id=` filter.
- COMPATIBILITY STRATEGY: OLD CONTRACT documented in the level router docstring; the ratified Q2 model is authoritative — no contradictory dual-parent compatibility field kept. Frontend consumers updated in the same act.
- Routers registered in `app/main.py` (root-mounted, matching the business-router convention; the frontend `resolvePath` business-prefix rule already covers `/curricula` and `/scopes`).

## J. RBAC Authorization
- NEW permission codes following the existing per-domain convention (the repository's reusable mechanism): `curriculum.view/create/update/delete` + `scopes.view/create/update/delete` (8 codes) added to the canonical operational matrix (`OPERATIONAL_CANONICAL_CODES`, 56 → 64) — super_admin and School Admin enumerate them; Teacher unchanged (6). No new role created; no Teacher/Attendance/Reception/Finance permission modified; no new permission family invented.
- Seed remains convergent/idempotent (verified: seed tests now assert 64/64/6; matrix 134 assignments).

## K. Tenant Isolation
All new data obeys the existing ADR-028 §9 tenant-scoped repository architecture: tenant A cannot read/modify tenant B curricula/scopes (403 ownership probes), lists are tenant-scoped, cross-tenant parent references are rejected (400 VALIDATION), `uq_*` constraints are parent-scoped within a tenant. Verified by the new API tests (cross-tenant get/delete 403, list scoping, cross-tenant parent 400 for curricula, levels and scopes) and the existing PG-backed business suites.

## L. Migration / Data Preservation
See §G. Additionally: dev DB untouched; validation DB dropped after use; no manual DB edits against production databases.

## M. Frontend Changes
Minimum configuration UX over the new surfaces (existing UI patterns, no design system changes, no dashboards):
- NEW screens: `ProgramsList` (drill into curricula), `CurriculaList` + `CurriculumForm` (create/edit/delete; create anchored to the program from the route), `LevelsList` + `LevelForm` (anchored to the curriculum), `ScopesList` + `ScopeForm` (anchored to the level). Routes + nav item ("Programs", `programs.view`).
- Selector cascades reconciled to Q2 in `GroupForm`, `LessonForm`, `AssessmentForm`, `EnrollmentForm`, `AdmissionForm`: Program → Curriculum → Level (levels filtered by curriculum; parent change resets children; `curriculum.view` added to reference-loading gates). Business payloads unchanged (groups/lessons/assessments/enrollments/admissions keep their certified program_id/level_id anchors — the backend resolves Level → Curriculum → Program).
- `client.ts`: `Curriculum`/`Scope`/`LevelRef` types + `delete()` method; vite proxies for `/curricula` and `/scopes`.
- NOT implemented: Books workspace, Assessment configuration, Finance pricing, Employee management, Support-School grade management, CEFR, MAS wizard, Program create/edit UI (programs remain API-managed reference data — the minimum required was Program → view curricula).

## N. Tests
- NEW backend (70 net-new vs baseline): `test_curricula_api.py` (18: auth gates, CRUD, per-program uniqueness 409, delete guard 409, tenant isolation 403/400, program filter), `test_scopes_api.py` (18: auth gates, CRUD, per-level uniqueness, reparent validation, delete 204, tenant isolation), `test_curriculum_scope_domain.py` (14: aggregates, events, VOs, rejected fields).
- UPDATED (Q2-contract-required, documented): `test_levels_api` (curriculum parent), `test_programs_api` (delete guard via curricula), `test_program_repository`, `test_program_domain` (Level events now carry curriculum_id), `test_program_application` (curriculum parent validators), group/admission/assessment application + API suites (Level → Curriculum → Program seeds + validator wiring), `test_business_authorization` (sweep covers `/curricula/` + `/scopes/`), seed enumeration tests (56→64; matrix 118→134).
- NEW frontend: `AcademicConfig.test.tsx` (8: chain lists, create payloads without tenant_id, permission-gated links); UPDATED: 6 selector test files (curricula mock + curriculum cascade step).
- No existing test weakened to hide failures; every changed assertion is a direct consequence of the ratified Q2 contract.

## O. Typecheck / Lint / Build
- Backend: `ruff check app` — **All checks passed**; pytest — **2,633 passed** (baseline 2,563).
- Frontend: `tsc -b --noEmit` — PASS; `vite build` — PASS; vitest — **105 passed / 15 files** (baseline 97/14; the 2 pre-existing GroupDetail unhandled rejections are unchanged baseline noise, not failures).
- Migration chain: sqlite `test_identity_migration` (upgrade head → downgrade) PASS; PG roundtrip validation PASS.

## P. Regression Results
Full backend suite: 2,633 passed (0 failed) · Full frontend suite: 105 passed (0 failed) · PG-backed business suites (admission/assessment/groups, which exercise the Level → Curriculum → Program validators on PostgreSQL): PASS · Live PG API smoke: PASS (Q1–Q3 CRUD, 409 guards, filters, super_admin 64-permission /users/me, tenant switch).

## Q. Files Changed
- Domain: `app/domains/program/{entities/curriculum.py, entities/scope.py, entities/level.py (Q2), value_objects/{curriculum_code,scope_code}.py, identifiers.py, events/{curriculum_*,scope_*}, level_* event payloads, exceptions/*, repositories/*}`.
- Persistence: `app/infrastructure/persistence/program/{curriculum_table,mapper,repository; scope_table,mapper,repository; level_table,mapper,repository; program_repository (guard via curricula)}`.
- Application: `app/application/program/{commands,dtos,queries,handlers}`.
- Schemas: `app/schemas/{curriculum.py, scope.py, level.py}`.
- API: `app/api/v1/{curricula.py, scopes.py, levels.py, admission.py, assessment.py, groups.py}` + `app/main.py` router registration.
- Application validators: `app/application/{admission,assessment,group}/handlers.py` (Level → Curriculum → Program).
- ORM: `app/models/{curriculum.py, scope.py, level.py, program.py}` + `app/db/base.py`.
- Legacy repos: `app/repositories/{curriculum_repository.py (new), level_repository.py}`.
- Migration: `backend/alembic/versions/e7a4b2c1d5f6_adr044_phase1_academic_configuration.py`.
- Seed: `backend/scripts/seed_identity_roles.py` (+8 codes), `backend/scripts/seed_demo_data.py` (curriculum in the demo chain).
- Tests: 3 new backend files + 12 updated backend files; 1 new frontend file + 6 updated frontend test files.
- Frontend: `vite.config.ts`, `src/api/client.ts`, 7 new screens, `App.tsx`, `AppShell.tsx`, 5 selector forms.
- Verification/state docs: this report + governance updates (§S).

## R. Security Audit
No JWT changes · no tenant-isolation architecture change · no secrets · no hardcoded credentials · no manual production DB edits · throwaway validation DB dropped · no new roles · Teacher/Attendance/Finance permissions untouched.

## S. Governance Compliance
- Q1–Q3: RATIFIED DIRECTION → **IMPLEMENTED** (recorded in ADR-044 §12, Phase-0 Register Part B, Master Matrix §11, ADR_INDEX, state docs).
- Q4–Q17: **RATIFIED / DECIDED — IMPLEMENTATION NOT AUTHORIZED IN THIS ACT** (unchanged).
- ADR-031/ADR-034: historical texts byte-preserved; the Q2 supersession of the program-owned Level is recorded as governance (ADR-044 §11/§12), not as a rewrite.
- Assessment lifecycle: unchanged (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED).
- Finance/pricing: NOT changed (Group owns operational pricing — untouched).

## T. Explicit Non-Implementation List (verified)
Books (BookProduct/BookPackage/PublisherSourceBook/BookSale/BookPurchaseHistory/BookPrice): NOT IMPLEMENTED · Assessment Configuration (types/skills/plans/versioning/effective dating): NOT IMPLEMENTED · Finance/pricing changes: NONE · Employee/Payroll: NOT IMPLEMENTED · Support School Grade profile: NOT IMPLEMENTED · CEFR: NOT IMPLEMENTED · MAS-specific behavior/enums: NOT IMPLEMENTED · Grade/School-Year domains: NOT IMPLEMENTED · Scheduling/Workflow/Reports/Analytics/Notifications: untouched.

## U. Final Status

# EDUNOVA ADR-044 PHASE 1 — ACADEMIC CONFIGURATION FOUNDATION = COMPLETE

**Q1 — Program → 0..N Curriculum: IMPLEMENTED**
**Q2 — Curriculum → 0..N Level (Level → exactly ONE Curriculum): IMPLEMENTED**
**Q3 — Level → 0..N Scope (Scope → exactly ONE Level): IMPLEMENTED**
**Q4–Q17: RATIFIED / DECIDED — IMPLEMENTATION NOT AUTHORIZED IN THIS ACT**
**Books: NOT IMPLEMENTED · Assessment Configuration: NOT IMPLEMENTED · Pricing: NOT CHANGED · Finance: NOT CHANGED · Employee/Payroll: NOT IMPLEMENTED · Support School Grade Profile: NOT IMPLEMENTED · CEFR: NOT IMPLEMENTED · MAS-specific behavior: NOT IMPLEMENTED**
**Historical ADR-031: PRESERVED · Historical ADR-034: PRESERVED**
**Tenant Isolation: PRESERVED / VERIFIED · JWT: UNCHANGED**

**STOP.** Phase 2 (Books), Assessment Configuration, Book Sales, Finance changes, Employee/Payroll and Support-School Grade domains are NOT started. A separate explicit Phase-2 authorization Act is required.
