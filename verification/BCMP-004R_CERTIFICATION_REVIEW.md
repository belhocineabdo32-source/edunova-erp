# BCMP-004R — Independent Certification Review (Program Domain Modernization)

| | |
|---|---|
| **Review** | BCMP-004R (independent certification review — READ-ONLY) |
| **Subject** | BCMP-004 implementation (commit `168b338`) |
| **Contract under review** | ADR-031 (APPROVED, FROZEN — `docs/architecture/adr/ADR-031-program-domain-modernization.md`) |
| **Method** | Execution Standard §R: READ-ONLY, **trust nothing** — the implementation report, CHANGELOG, HANDOFF and PROJECT_STATUS claims were all re-verified from live committed source, re-executed gates, live PostgreSQL, and re-run migrations |
| **Reviewer independence** | Zero source/test/migration/docs modifications during this review (only this report created). `git status` at review end: 0 tracked changes; the sole untracked entry is this report (no commit performed — READ-ONLY). |
| **Runtime env** | Python 3.14.6 (`.venv`), ruff 0.15.22, pytest 9.1.1, SQLAlchemy 2.0.51, PostgreSQL `localhost:5433/edunova` (dev) |
| **Date** | 2026-08-03 |
| **Verdict** | ⚠️ **PASS WITH FINDINGS** — 0 CRITICAL / 0 HIGH / **1 MEDIUM** / 2 LOW — 4 INFO observations (non-blocking) |

---

## 1. Executive Summary

BCMP-004 was independently re-verified end-to-end from live evidence, not from reports.

**What is true:** the island is fully retired (32 tracked deletions, zero `domains.academic` imports anywhere, only stale untracked `__pycache__` on disk); the production-anchored rebuild is real and correct — Program + Level aggregates 1:1 with the live `programs`/`levels` tables, boolean `is_active` only (no status enum anywhere in the program layer), 6 ratified events all carrying `tenant_id` (+`program_id` on Level events), additive migration `6c3e8f2a91b4` (version + tenant_id backfilled + 2 indexes, downgrade exact), tenant-scoped / version-guarded / delete-guarded / commit-free repositories built on Core tables (no ORM entities), the 10 legacy endpoints re-routed with URL/schema/permission/error surface preserved (OpenAPI 61 paths, unchanged vs parent), legacy `ProgramService`/`LevelService` retained additively with **zero API consumers**. Backfill mismatches = 0, tenant-smoke rows preserved, single alembic head, full suite **2,438 passed / 0 failed** — the report's arithmetic (2,423 − 101 − 4 − 29 + 21 + 128 = 2,438) is exact.

**What failed independent verification:** two of the implementation report's gate claims are **false at HEAD**. (1) `ruff check app/` is **not clean** — 1 error, `E741` in the new `ListLevelsHandler` (`app/application/program/handlers.py:397`), a regression introduced by this sprint (parent `8e68460` verified clean); ADR-031 §13 exit criteria require "ruff clean (app/ only)". (2) The migration report §3 claim "backfill `school_id`, then server_default removed" is inaccurate — the migration and live PG retain `server_default "''"`. Additionally, ADR-031 §9's vocabulary freeze is textually violated by 16 forbidden tokens left as dead `__all__` entries in `app/application/__init__.py` (imports stripped, string tokens not).

These are gate/documentation-level defects with **no runtime, tenancy, or data-integrity impact** — the implementation itself is architecturally sound and ADR-031-faithful. Certification verdict: **PASS WITH FINDINGS**, corrective sprint **recommended** per the certification gate rule.

---

## 2. ADR Compliance Matrix — ADR-031 (every clause re-verified live)

| ADR-031 clause | Live verification | Verdict |
|---|---|---|
| §4.1 two aggregates (no embedded `levels[]`) | `Program` entity — no collections; `Level` references `program_id` identity only, no navigation | ✅ |
| §4.2 Program catalog | exact: ProgramId SK `identifier.ProgramId`; `tenant_id`; `ProgramCode` ≤20 non-empty; `display_order`; `is_active` bool; audit passthrough; `version` | ✅ |
| §4.3 Level catalog | exact: `LevelId` local subclass of shared `Identifier`; `LevelCode` **NOT NULL** ≤20; `program_id`; audit + `version` | ✅ |
| §4.4 ownership/relationships/uniqueness/invariants | `level.program_id → existing same-tenant program` enforced in `_LevelReferenceValidator` (legacy parity, read-only); code unique per tenant (`uq_program_code_per_school`) and per program (`uq_level_code_per_program`) dual-enforced (app check + DB index); tenant isolation on every read/write | ✅ |
| §4.5 delete rules | `remove()` in both repos guards the ratified reference inventory → `ConflictError` → 409; Program: `levels`/`enrollments`/`groups`; Level: `enrollments`/`groups` | ✅ |
| §5 lifecycle boolean | `is_active` only; **zero** `ProgramStatus`/`LevelStatus`/transitions in the new package; `activate/archive/restore/AddLevel/RemoveLevel` commands do not exist (only dead `__all__` tokens — see F-2) | ✅ |
| §5 commands/queries surface | exactly 6 commands + 4 queries; no rejected/fabricated operations implemented | ✅ |
| §6 events (6, v1) | `ProgramCreated/Updated/Deleted` + `LevelCreated/Updated/Deleted` — payloads verified byte-for-byte vs §6 table; every event carries `tenant_id`, Level events carry `program_id`; published **post-commit** (`uow.commit()` then `publish_many`); no subscribers in-tree (verified grep) | ✅ |
| §7 additive migration | `6c3e8f2a91b4` — `version` (INTEGER NOT NULL `1`), `tenant_id` (STRING(36), backfilled `school_id`), `ix_programs/levels_tenant_id`; nothing else; downgrade drops exactly those; **no new unique indexes** (uq_* verified untouched in live PG) | ✅ |
| §8 NO ACL | zero ACL code in new packages; mapper is identity (zero-translation) — `school_id` and `tenant_id` both written from aggregate tenant | ✅ |
| §9 vocabulary freeze | no forbidden term in production semantics; all `sequence_number`/island-token hits are docstring/comment/negative-assertion only; **except** 16 forbidden tokens in `app/application/__init__.py.__all__` (F-2) | ⚠️ |
| §10 single-writer / legacy retention | legacy services + repos + ORM models exist, **zero API consumers** (only docstrings reference them); routes execute DDD handlers | ✅ |
| §11 retirement matrix | 29 academic files + 1 old infra `__init__` + 2 island test files deleted (32 D); zero `domains.academic` imports in `app/`/`tests/`; `read_repository` entries swapped | ✅ |
| §12 test reconciliation | 2,423 − 101 − 4 − 29 + 21 + 128 = **2,438** — independently re-derived, full suite | ✅ |
| §13 exit criteria | tests ✅ · ruff **✗** (F-1) · mypy ✅ (653) · compileall ✅ · configure_mappers ✅ · alembic single head ✅ · OpenAPI 61 ✅ · live-PG smoke ✅ · domain-freeze diff empty ✅ · legacy consumers import clean ✅ · R-7 untouched ✅ | ⚠️ |

**Domain freeze (ADR-021) — live diff check:** `git diff 8e68460..168b338 -- backend/app/domains/` = only `academic/*` deletions + `program/*` additions; **zero changes** under `app/domains/shared/` and zero under any other BC domain (admission/assessment/attendance/enrollment/finance/group/teaching/workflow/identity). `app/application/__init__.py` is the only non-program application change (island export block stripped — F-2). ✅

---

## 3. Repository Matrix (ADR-031 §13 pattern requirements — live source verified)

| Requirement | Evidence (committed source) | Verdict |
|---|---|---|
| Tenant scoped — every read/write | `_scoped()` on all queries + ALL writes; `add/update/remove` refuse when no tenant binding (`ValueError`); `get_by_code` scoped by tenant; `list_*` tenant-filtered | ✅ |
| Version guarded | `update()`: `WHERE id AND version = _base_version`; rowcount 0 → `ConflictError`; `_base_version` advanced post-write; both mappers restore `_version` **and** `_base_version` | ✅ |
| ConflictError → 409 | `ConflictError` from shared kernel raised by update/delete guard; router maps to `409` (`_run_command` catch + `_fail` for CONFLICT) | ✅ |
| Delete guard | `_assert_not_referenced` — per-table reference inventory (`REFERENCE_TABLES`/`_REFERENCE_COLUMN`), raw `COUNT(*)`; non-zero → `ConflictError` → 409; Program refs levels/enrollments/groups; Level refs enrollments/groups | ✅ |
| No commits | `grep commit|rollback` over both repos = 0; `SessionUnitOfWork` owns transaction (commit in handlers) | ✅ |
| No ORM entities | repos operate on SQLAlchemy **Core** `Table`s (`program_table`, `level_table`) with `insert/update/delete/select`; zero `Session.get`/ORM model usage | ✅ |
| Read side | `IReadRepository` contract honored (`get_by_id`, `exists_by_id`); `test_read_repository.py` contracts: `("program", ProgramRepository, Program, ProgramId)` + `("level", LevelRepository, Level, LevelId)` (island entry removed, production entries re-added) | ✅ |

Tests re-run live: `tests/infrastructure/program/test_program_repository.py` — 40+ tests incl. stale-version ConflictError (both aggregates), base-version advance, cross-tenant invisibility, unscoped-write refusal, delete-guard matrix (level/enrollment/group) — **all pass** (809 new-program + shared-suite tests green, incl. 25 app + 37 API).

---

## 4. Migration Matrix (re-executed live, not trusted)

| Check | Evidence | Verdict |
|---|---|---|
| Single head | `alembic heads` → `6c3e8f2a91b4 (head)`; `branches` → none; linear chain ff5db1e83255→b7e5c2a94d31→…→1f2e9a40c5d1→**6c3e8f2a91b4** | ✅ |
| Dev PG current | `alembic_version` row = `6c3e8f2a91b4` (== head) | ✅ |
| Upgrade (empty DB → head) | scratch database upgrade: full chain applied; `programs`/`levels` gain `version` (INT NOT NULL default 1) + `tenant_id` (VARCHAR(36) NOT NULL default '') + `ix_*_tenant_id` | ✅ |
| Live shape | `information_schema` — `programs` 13 cols, `levels` 14 cols; additive columns present; no new tables/enums/FKs/unique indexes | ✅ |
| Upgrade → Downgrade (-1) | `ix_*` + 4 columns dropped exactly; `alembic_version` back to `1f2e9a40c5d1` (16/12 visible cols) | ✅ |
| Re-upgrade | columns/indexes restored; head again `6c3e8f2a91b4` | ✅ |
| Backfill (live data) | `SELECT COUNT(*) WHERE tenant_id <> school_id` → **0** (programs and levels); tenant-smoke rows `prog-1/P1`, `lvl-1/L1` preserved intact | ✅ |
| Production constraints untouched | `pg_indexes`: `uq_program_code_per_school`, `uq_level_code_per_program` remain — no new unique indexes | ✅ |
| Additive-only (ADR-004 §9) | diff of `6c3e8f2a91b4` vs ADR-031 §7 table: no drops/renames/enums/new FKs/new unique indexes anywhere | ✅ |

*(scratch DB `edunova_review_scratch` created and dropped during this review — no residue; dev PG untouched by the review).*

---

## 5. Runtime Matrix (API → Authorization → Tenant → Handler → Repository → UoW → Aggregate)

| Step | Evidence | Verdict |
|---|---|---|
| API — 10 endpoints | `app/api/v1/programs.py` + `app/api/v1/levels.py` — 5 ops each; mounted as `programs_router`/`levels_router` in `app/main.py` | ✅ |
| Authorization | every endpoint: `Depends(require_permission("programs.view/create/update/delete"`)` / `levels.*`; permission tokens seeded in `scripts/seed_identity_roles.py` (8 entries) | ✅ |
| Tenant | `get_current_tenant` token → `SqlAlchemyXxxRepository(db, tenant_id=…)`; `_probe_owned` — cross-tenant → `ForbiddenHTTP` **403** (never 404/data); lists scoped | ✅ |
| Handler | 12 result-typed handlers (6 command + 4 query + dup); `NOT_FOUND/CONFLICT/VALIDATION/UNKNOWN` mapping; root 408/409/400/404/403 in router | ✅ |
| Repository | §3 | ✅ |
| UoW | `SessionUnitOfWork(db)` per request; `commit()` called by handler; no repo commits | ✅ |
| Aggregate | `Program.create/apply_update/mark_deleted`; `Level.create/apply_update/mark_deleted`; version increment semantics; event recording | ✅ |
| Optimistic concurrency | API tests assert version 1→2→3 across successive PUTs; update guard 409 tested via stale version | ✅ |
| Delete guard live | `DELETE /programs/{referenced}` → 409 (APIT test `test_delete_referenced_by_level_409`, `test_delete_referenced_by_enrollment_409`); unreferenced delete → 204 then 404 | ✅ |

## 6. Authorization Matrix (live-verified)

| Endpoint | Permission | Tenant scope | Cross-tenant | NotFound | Guard | Verified |
|---|---|---|---|---|---|---|
| `GET /programs` | `user.view` | list by tenant | — (scoped) | — | — | ✅ |
| `GET /programs/{id}` | `programs.view` | repo tenant | 403 (probe) | 404 | — | ✅ |
| `POST /programs` | `programs.create` | command tenant | — | — | dup-code 409 | ✅ |
| `PUT /programs/{id}` | `programs.update` | repo tenant | 403 | 404 | dup-code 409 · version 409 | ✅ |
| `DELETE /programs/{id}` | `programs.delete` | repo tenant | 403 | 404 | referenced 409 (R-3) | ✅ |
| `GET /levels` | `levels.view` | list by tenant | — | — | — | ✅ |
| `GET /levels/{id}` | `levels.view` | repo tenant | 403 | 404 | — | ✅ |
| `POST /levels` | `levels.create` | command tenant | 201 | — | parent-missing 400 · dup-code 409 | ✅ |
| `PUT /levels/{id}` | `levels.update` | repo tenant | 403 | 404 | parent-missing/other-tenant 400 · dup 409 · version 409 | ✅ |
| `DELETE /levels/{id}` | `levels.delete` | repo tenant | 403 | 404 | referenced 409 | ✅ |

Covered by `test_programs_api.py` (18) + `test_levels_api.py` (19) — all passing live.

## 7. OpenAPI Audit

- `app.openapi()['paths']` → **61 paths** at HEAD (30 routes), with `…/programs` + `/programs/{program_id}` (get/post/put/delete) and `/levels` + `/levels/{level_id}` — **identical to parent** (independently re-generated from parent worktree `168b338`: 61 paths, same program/level keys).
- Request/response models unchanged: `app/schemas/program.py`, `app/schemas/level.py` — **`git diff 8e68460..168b338 -- backend/app/schemas/` is empty** (no `version` exposed in contract; `school_id` mirrors `tenant_id`).
- Verbs/status codes: `POST → 201`, `DELETE → 204`, error envelope 404/409/400/403 preserved vs legacy test suite.
- **No additive paths, no contract drift.** ✅

## 8. Quality Gates (re-executed live, this review)

| Gate | Command | Result |
|---|---|---|
| Full regression | `pytest tests/ -q` | ✅ **2,438 passed**, 0 failed (52.25 s — 65 pre-existing warnings) |
| Program suites | `pytest tests/domains/program tests/application/program tests/infrastructure/program tests/api/business/test_programs_api.py tests/api/business/test_levels_api.py tests/domains/shared` | ✅ 809 passed |
| Lint | `ruff check app/` (ruff 0.15.22) | ⚠️ **1 error — E741** `handlers.py:397` (F-1) |
| Lint baseline | parent `8e68460` worktree `ruff check app/` | ✅ all passed (regression confirmed new) |
| Types | `mypy app` | ✅ Success — 653 source files |
| Bytecode | `compileall -q app/ tests/` | ✅ OK |
| Mappers | `configure_mappers()` | ✅ OK |
| Migrations | `alembic heads` / `branches` / roundtrip on scratch PG / `current` == head | ✅ |
| API inventory | `app.openapi()['paths']` | ✅ 61 paths |
| Live PG | columns/indexes/backfill/constraints/row preservation | ✅ |
| Test-lint (tracked) | `ruff check` program test dirs — 10 findings (F-06/T-flagged: E741×3, F401, F811, …) | ⚠️ allowed by program (tests-out-of-gate; pre-existing practice) |

## 9. Documentation Audit

| Artifact | Update | Accuracy vs live |
|---|---|---|
| `PROJECT_STATUS.yaml` | v10.38.0, 2026-08-03, BCMP-004 entry + roadmap `next` | ⚠️ claims "ruff/mypy clean" — ruff false |
| `HANDOFF.md` | v10.38.0 footer + timeline row + BC-004 IMPLEMENTED block | ⚠️ claims "ruff clean, mypy clean" — ruff false |
| `CHANGELOG.md` | `[10.38.0]` entry — full phase narrative, G5 arithmetic | ⚠️ claims "ruff clean" — false |
| `verification/BCMP-004_IMPLEMENTATION_REPORT.md` | created; 6-phase report, tables, evidence §10 | ⚠️ §3 "…backfill `school_id`, then server_default removed" ≈ false (source/live keep `server_default=''''`); §8 "ruff (app/) clean" false; §10 "the two ruff items surfaced were fixed in-sprint" false at HEAD (1 remains) |
| ADR-016 (vocab freeze) evidence | docstring/comment/negative-test references only | ✅ except F-2 tokens in `__init__.py.__all__` |

---

## 10. Findings

| # | Severity | Finding | Evidence (live) | Affected files | Recommendation |
|---|---|---|---|---|---|
| **F-1** | **MEDIUM** | **Ruff gate fails on app/ — E741 regression introduced by BCMP-004.** `ruff check app/` → `E741 Ambiguous variable name: 'l'` at `app/application/program/handlers.py:397` (`return Result.success([_level_dto(l) for l in levels])`). Parent `8e68460` rechecked: clean. ADR-031 §13 requires "ruff clean (app/ only)". Implementation report §8, CHANGELOG and PROJECT_STATUS all claim "ruff clean" — false at HEAD. | `ruff check app/` (ruff 0.15.22) re-run twice; parent worktree re-run green | `app/application/program/handlers.py` (+ false gate claims in 3 governance docs) | Fix the one identifier (`for lvl in levels`), re-run `ruff check app/`; correct the three governance claims |
| **F-2** | **LOW** | **ADR-031 §9 vocabulary freeze — 16 forbidden tokens persist in `app/application/__init__.py.__all__`** as dead string exports (imports stripped by the sprint). Tokens: `ActivateProgram*`, `ArchiveProgram*`, `RestoreProgram*`, `AddLevel*`, `RemoveLevel*`, `GetProgramLevelsHandler/Query`, `ListActiveProgramsHandler/Query`, `AssignBookPackage*`, `AssignAssessmentPlan*` — all verbatim in the forbidden list. Zero runtime impact (no consumers; explicit `from app.application import X` would ImportError if attempted; `import *` unused anywhere — verified `grep`), but §9 "may never appear in any layer … violation = deviation" is not satisfied by the literally-committed tree, and §11 required the clean. | `grep` of `__all__` + AST analysis: 22 program/level names, all 22 undefined in module | `app/application/__init__.py` (leftover from island export stripping; same shape as BCMP-003 leftover accepted as O-1 for group) | Remove the 16 forbidden tokens + the 6 undefined production tokens (or import the production package) in a corrective sprint; add a package-export test |
| **F-3** | **LOW** | **Governance-doc inaccuracies in the implementation report.** §3 claims "backfill `school_id`, then server_default removed" — the migration source keeps `server_default=sa.text("''")` and live PG default is `''::character varying` (consistent with BCMP-002/003 precedent, so not a migration defect); §8/§10 claims "ruff clean" and "2 ruff items surfaced were fixed in-sprint", both false at HEAD (F-1). | `git diff 8e68460..168b338` + migration source + `information_schema` defaults + live ruff run | `verification/BCMP-004_IMPLEMENTATION_REPORT.md` | Correct the claims; state server_default retention explicitly |

> None of the findings touch runtime correctness, tenancy, migration integrity, or the API contract; no HIGH/CRITICAL findings; no A1-amendment-triggering deviation (vocabulary tokens are dead literals in a file the BC was required to clean, not a reintroduced production concept).

---

## 11. Observations (INFO — non-blocking)

| # | Observation | Detail |
|---|---|---|
| O-1 | mypy file count 653 vs ADR forecast "659" (BCMP-003R reported 659) | `mypy app` → "Success: no issues found in 653 source files". Drift is explained by the −29 island + +21 new file delta. Clean either way; ADR forecast is a forecast. |
| O-2 | `tenant_id` server_default `''` retained on live PG + legacy ORM default `''` | Same as BCMP-002/003 precedent. DDD repos refuse unscoped writes and always write `tenant_id`; legacy models default `''` — potential silent-'' on legacy writes but single-writer discipline (DDD repos now sole API writers) contains it. Documented, no action needed for certification. |
| O-3 | Delete-guard reference `COUNT(*)` queries are **not** tenant-scoped (raw SQL over all rows) | Deliberate conservative choice with global-uuid identity (unreachable cross-tenant false-positive, never a leak); matches the intentionally stricter strictness of the BCMP-003 pattern. No change required. |
| O-4 | Infra tests use sqlite in-memory substrate with stub reference tables for the delete guard | Consistent with BCMP-003R method (inventory-based live-PG verification); the additive columns/backfill/migration chain were verified live-PG by this review. A live guarded-delete roundtrip is not re-attempted (avoid mutating dev data); covered by API tests against real routers. |

---

## 12. Final Verdict

**⚠️ PASS WITH FINDINGS — BCMP-004 not yet CERTIFIED.**

- The implementation is **architecturally faithful to ADR-031 in every material respect**: island retired, production-anchored aggregates, boolean-only lifecycle, 6 events, additive migration (verified clash-safe roundtrip + live PG), tenant/version/delete-guarded repositories, verbatim API cut-over, 2,438 tests green.
- **1 MEDIUM (F-1)** — the ruff app gate fails (E741, trivial fix) and the same finding is concealed in the governance docs; this is an enumerated ADR-031 §13 exit-criteria failure (G-gate) and therefore blocks certification under the program's gate rules. 2 LOW findings (F-2 stale forbidden vocabulary in `app/application/__init__.py.__all__`; F-3 doc accuracy).
- Per BCMP Execution Standard: since there is ≥1 MEDIUM finding, **certification is NOT granted and BCMP-004A is recommended** (corrective sprint, findings-only — fix F-1/F-2/F-3, no new features, no schema or API-surface change), followed by **BCMP-004AR** (focused review under OGR-001). BCMP-005 Discovery should wait for 004AR PASS.

**Next steps:**
1. `BCMP-004A` — corrective (roll F-1..F-3): rename the E741 variable, purge/repair `app/application/__init__.py.__all__`, correct governance claims (incl. server_default claim). STOP before implementing.
2. `BCMP-004AR` — focused independent review; on PASS, BCMP-004 → CERTIFIED → BCMP-005 (Attendance B+C) → commit-per-sprint for the 004R report.
3. Working tree state at review close: zero tracked modifications; only `verification/BCMP-004R_CERTIFICATION_REVIEW.md` untracked (READ-ONLY — no commit performed by this review).

---

*Review performed 2026-08-03 · BCMP-004R. Read-only discipline strictly held — no code, schema, migration, documentation, or commit was modified; the only file created is this report. All gates re-executed live: 2,438 tests / ruff 1×E741 / mypy 653 files / compileall / configure_mappers / alembic single-head + roundtrip / OpenAPI 61 / live-PG smoke.*