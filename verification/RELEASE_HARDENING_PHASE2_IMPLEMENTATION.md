# RELEASE / HARDENING — PHASE 2
## Deployment Closure Implementation

| | |
|---|---|
| **Team** | EduNova Release / Platform Engineering Team |
| **Mode** | IMPLEMENTATION ONLY |
| **Date** | 2026-08-09/10 — HEAD `8d2da7c` (TECH-005 stage-7 release; branch `chore/tech-003-repository-hygiene`) |
| **Context** | Executes the deployment-closure actions proven necessary by Phase 1 (`verification/RELEASE_HARDENING_PHASE1_AUDIT.md`) |
| **Bounds** | No business-BC redesign · no new BC · no ADR · no Constitution change · no schema migration · no commits · dev DB untouched |
| **Phase-1 verdict carried forward** | READY WITH DEPLOYMENT ACTIONS (3 deployment-time actions + 9 non-blocking findings) |
| **Deliverables** | this report + seed convergence (`backend/scripts/seed_identity_roles.py`) + runbook (`docs/operations/DEPLOYMENT_RUNBOOK.md`) + env docs (`docs/operations/ENVIRONMENT.md`, `backend/.env.example`) + CI full-suite gating (`.github/workflows/ci.yml`) + convergence tests (`backend/tests/infrastructure/identity/test_seed_identity_roles.py`) + hygiene (`.gitignore`, `backend/lint-baseline.md`) |

---

## 1. SCOPE

Authorized (per sprint charter P1–P7): RBAC seed convergence/pruning · deployment runbook · environment documentation · full-suite CI gating · focused RBAC-convergence tests · phase-1-supported hygiene. Non-goals executed as non-goals (see §15).

## 2. PHASE-1 FINDINGS → PHASE-2 DISPOSITION

| Phase-1 finding | Disposition in Phase 2 |
|---|---|
| Seed is additive-only; re-run cannot prune obsolete permissions (proven: 93 → 93) | **FIXED** — seed is now convergent (P1; see §3) |
| Dev DB carries 3 stale rows (`students.delete` ×2, `subjects.delete` ×1; 93 total) | Dev DB **untouched by design**; convergence happens when the canonical seed runs (documented operator step in the runbook §4; verified equivalent on throwaway PG §9) |
| No deployment runbook / env documentation / `.env.example` | **CREATED** (P3/P4; §7/§8) |
| No (role_id, permission_code) DB unique constraint (Phase-1 INFO) | **Investigated — no action needed**: the composite **primary key** `(role_id, permission_code)` exists in migration `b7e5c2a94d31` and in `identity_role_permissions_table`; the DB-level uniqueness strategy is present. No migration authorized or introduced (P2/P9) |
| CI integration tests `continue-on-error: true`; full suite not gated | **FIXED** (P5; §6) — full suite, authoritative gate, no continue-on-error |
| graphify-out untracked / not ignored (hygiene) | **FIXED** — `.gitignore` += `graphify-out/` (P6; §6.3) |
| Lint baseline (ruff tests/ = 21 pre-existing) | **DOCUMENTED** — `backend/lint-baseline.md` (P6; §10) |
| Release/deployment documentation tracking | **DOCUMENTED** — this report §14 + §16 (artifacts untracked, stage-7 commit pending certification) |

## 3. RBAC CONVERGENCE DESIGN (P1)

Canonical source remains `backend/scripts/seed_identity_roles.py` — **the canonical seed is still the single source of truth**; no secondary pruning script was introduced.

**Mechanism** — for each of the three baseline roles, the seed reconciles the role's permission rows to its canonical list:

- **Add**: every canonical code missing from the role is added (unchanged Phase-1 behavior).
- **Prune**: every code present on the role but absent from its canonical list is removed via the domain entity (`Role.remove_permission` — guarded by `has_permission`), e.g. `students.delete`, `subjects.delete`.
- **Scope guard**: only the three baseline roles are reconciled; role attributes (name, tenant_id, description, is_system, assignments) are never touched; roles NOT in `BASELINE_ROLES` (and all their permissions) are never touched — no blind delete of role permissions.
- **Idempotency**: against canonical state, add/prune loops find nothing → zero writes beyond the repository's faithful re-save → run N == run N+1 byte-for-byte (verified, incl. role `version` columns).
- **Convergence**: any legacy DB (exactly the dev-DB shape: canonical + stale rows) converges to the canonical 90-row matrix on the next seed run.
- **Safety**: `teachers.delete` is canonical for super_admin + School Admin → preserved (verified).
- `main(db: Session | None = None)` — session injectable for tests; CLI behavior unchanged (`python scripts/seed_identity_roles.py`).
- Version semantics unchanged: entity concurrency tokens only bump when a permission is truly added/removed.

## 4. SEED BEHAVIOR — BEFORE / AFTER

| Aspect | Phase 1 (additive) | Phase 2 (convergent) |
|---|---|---|
| Fresh DB, run 1 | 3 roles / 90 rows | 3 roles / 90 rows (identical canonical) |
| Fresh DB, run 2 | 90, no dups | 90, **byte-identical** (rows + versions) |
| Legacy DB (93 = canonical + `students.delete` ×2 + `subjects.delete` ×1), re-run | **93 — stale persist** | **90 — stale pruned, exact canonical restored** |
| Prune scope | none | baseline roles only; canonical codes never removed |
| Non-baseline roles | untouched | untouched (proven by test) |
| `teachers.delete` | stays | **stays** (canonical) |
| Output on canonical state | `✓ Role … ready` ×3 | identical (no add/prune lines) + new explicit `✂ Pruned …` / `➕ Added …` lines when changes occur |

## 5. TESTS (P7)

New file: `backend/tests/infrastructure/identity/test_seed_identity_roles.py` (SQLite, identity persistence conftest — composite PK active). 8 tests:

1. `test_canonical_baseline_itself_is_90_assignments` — guard on the canonical matrix (90 total; 27/55/8; no intra-role dupes)
2. `test_first_seed_creates_exactly_90_assignments` — 3 roles, 90 rows, per-role 27/55/8
3. `test_second_seed_run_is_identical` — full (role_id, code) set byte-identical
4. `test_seed_prunes_stale_students_delete` — injected on super_admin + School Admin → removed
5. `test_seed_prunes_stale_subjects_delete` — injected on School Admin → removed
6. `test_legitimate_teachers_delete_is_preserved` — present on super_admin + School Admin, absent on Teacher, survives repeated runs
7. `test_no_duplicate_assignments` — total == distinct (role_id, code)
8. `test_unrelated_role_permissions_remain_intact` — ad-hoc `registrar` role with its own permission untouched by seed runs

**Full pytest: 2,416 passed / 0 failed** (baseline 2,408 + 8 new), 113.83 s, 0 failures.

## 6. CI CHANGES (P5)

`.github/workflows/ci.yml` (existing provider/path — no new CI architecture):

- **Full-suite authoritative gate**: the split "Unit tests" + "Integration tests (continue-on-error)" steps are replaced by one `Full test suite` step → `pytest tests/ -q --tb=short`. **No continue-on-error anywhere** — the canonical branch (`main`) cannot report success while the full suite fails.
- **PostgreSQL service container** (`postgres:17-alpine`, health-checked) + job-level `env` (`DATABASE_URL`, `TEST_DATABASE_URL`, `SECRET_KEY` as throwaway CI placeholders — required by `app.core.config.Settings` at import time; previously absent, so the old CI steps could not actually run).
- **`Create test database` step** — the root conftest creates tables only; `edunova_test` itself is created via psycopg (already pinned in requirements).
- All other steps (format, lint, mypy, architecture, build) untouched.
- **Documented limitation (not remediated)**: `ruff format --check app/` and `ruff check app/` are currently red against the pinned `ruff==0.16.1` (277 pre-existing format-drift files; 47 new-rule findings vs the certified 0.15.22-clean baseline) — pre-existing, zero run history, outside deployment-closure scope. Exact numbers recorded in `backend/lint-baseline.md` so the branch can be read against the certified baseline.

## 7. DEPLOYMENT RUNBOOK (P3)

**CREATED** — `docs/operations/DEPLOYMENT_RUNBOOK.md`. Documents the actual supported sequence: 1 environment preparation → 2 database availability → 3 Alembic migration (`upgrade head`, single-head check) → 4 canonical RBAC seed (convergent/idempotent; verify 90 rows) → 5 application startup (`uvicorn app.main:app`) → 6 health verification (`GET /health` → 200) → 7 rollback/failure handling matrix (incl. STOP-and-inspect for failed migrations, re-run-safety of the seed, restore + `downgrade -1` recovery, no automated rollback vehicle exists). Explicitly documents that **no Docker/Kubernetes pipeline exists** and was not invented. Includes a single-page deployment checklist.

## 8. ENVIRONMENT DOCUMENTATION (P4)

**CREATED**:

- `docs/operations/ENVIRONMENT.md` — required variables (`DATABASE_URL`, `TEST_DATABASE_URL`, `SECRET_KEY`), optional variables + defaults (from `app/core/config.py`), database configuration (psycopg dialect, Alembic-only schema, test-DB semantics), startup requirements, migration requirements, seed requirements, dev vs production considerations.
- `backend/.env.example` — **safe placeholders only, zero credentials/secrets**. `.gitignore` updated to keep `.env*` ignored but un-ignore `!.env.example` so the template is trackable.

## 9. THROWAWAY PG VERIFICATION (P10) — RUNBOOK VALIDATION (P11)

Throwaway DB `edunova_rh2` on the dev PostgreSQL server (localhost:5433). Full runbook sequence executed live:

| Step | Result |
|---|---|
| 1. `alembic upgrade head` (temp ini override) | rc=0 — full 14-migration chain; `current` = `a98ef970128f (head)` |
| 2. Seed run 1 (`DATABASE_URL` → throwaway DB) | rc=0 — **3 roles / 90 rows** (School Admin 55, super_admin 27, Teacher 8), 0 duplicate groups — exact canonical |
| 3. Snapshot STATE1, seed run 2, snapshot STATE2 | **STATE1 == STATE2** (byte-identical rows AND role versions) — run 2 printed zero add/prune lines |
| 4. Inject the 3 legacy stale rows (`students.delete` super_admin + School Admin, `subjects.delete` School Admin) | STATE3 = **93 rows** — exact dev-DB shape |
| 5. Seed run 3 | rc=0 — **all 3 stale rows pruned** (`✂ Pruned obsolete permission …` ×3) |
| 6. Verify restored state | **90 rows**, per-role 27/55/8, `teachers.delete` present on super_admin + School Admin, zero stale leftovers |
| 7. Seed run 4 → snapshot STATE5; seed run 5 → snapshot STATE6 | **STATE5 == STATE6** byte-identical (rows + versions); 0 changes — idempotent post-convergence |
| 8. Application startup + health (runbook §5/§6) | `uvicorn app.main:app` → `GET /health` **200 `{"status":"OK","database":"Configured"}`**; `GET /` 200 |
| 9. Drop throwaway DB | `DROP DATABASE edunova_rh2` — only `edunova` / `edunova_test` remain |

**The documented runbook sequence is executable end-to-end with no undocumented steps.**

## 10. QUALITY GATES (P8)

| Gate | Command | Result |
|---|---|---|
| Ruff (check) | `ruff check app/` + `ruff check scripts/` | **0 findings** (certified venv ruff 0.15.22); new/changed files clean |
| Ruff (tests/ baseline) | `ruff check tests/` | 21 **pre-existing** findings (9 F401, 7 E741, 2 E402, 2 F811, 1 E711) — unchanged, documented in `lint-baseline.md`; new test file adds 0 |
| Ruff (format) | `ruff format --check` on changed files | **clean** (2 files formatted; full-repo 277-file drift pre-existing — documented) |
| Mypy | `mypy app/` | **Success: no issues found in 603 source files** |
| compileall | `python -m compileall -q app scripts` | **OK** |
| configure_mappers | `configure_mappers()` after `import app.db.base` | **OK** (24 tables registered) |

## 11. OPENAPI

`app.openapi()` — **85 paths / 114 operations** (matches Phase-1 recorded 85/114; unchanged — no API surface touched). Schema JSON 161,820 bytes.

## 12. ALEMBIC (P9)

- `alembic heads` → **exactly one head: `a98ef970128f`**
- Dev DB `alembic current` → **`a98ef970128f (head)`** — current == head
- **Zero migration files changed** (`git status` clean for `alembic/`)
- No schema migration introduced; P2 concluded the DB already carries the uniqueness strategy (composite PK on `identity_role_permissions`) — **no BLOCKED condition triggered**

## 13. RUNTIME

Startup (`uvicorn`), `/health` 200, `GET /` 200 verified against the throwaway DB (§9 step 8). Application performs no startup seed (by design — explicit operator step, runbook §4/§5).

## 14. DEV DB SAFETY

Dev PostgreSQL `edunova` @5433: **UNTOUCHED**. Verified post-sprint: `identity_role_permissions` = 93 rows (canonical 90 + 3 stale — exactly the Phase-1-recorded state). All seeds in this sprint targeted only `edunova_rh2` (env-var override). Convergence of the dev DB happens when the operator runs the canonical seed (runbook §4 records this as the INFO-1 closure step). Throwaway DB dropped (§9).

| Artifact | Git state |
|---|---|
| `backend/scripts/seed_identity_roles.py` | modified — working tree only |
| `.github/workflows/ci.yml` | modified — working tree only |
| `.gitignore` | modified — working tree only |
| `backend/.env.example`, `backend/lint-baseline.md`, `backend/tests/infrastructure/identity/test_seed_identity_roles.py`, `docs/operations/DEPLOYMENT_RUNBOOK.md`, `docs/operations/ENVIRONMENT.md` | new — untracked |
| `verification/RELEASE_HARDENING_PHASE2_IMPLEMENTATION.md` | new — untracked |
| **Commits** | **0** (stage-7 commit happens only after independent certification) |

## 15. NON-GOALS (honored)

No business-BC redesign · no new BC · no ADR · no Constitution change · no schema migration · no Docker/Kubernetes invented · no CI provider invented · no CI continue-on-error for the test gate · no changes to PROJECT_STATUS.yaml / HANDOFF.md / CHANGELOG.md / ADR_INDEX.md · no fix of the 21 pre-existing tests/ ruff findings · no reformat of the 277-file pre-existing format drift · no removal of `backend/file` / `check_metadata.py` (Phase-1 suggested cleanup NOT in the authorized P6 list) · no tooling-pin reconciliation (`ruff==0.16.1` vs venv 0.15.22 — governance decision, recorded in lint-baseline.md) · dev DB not mutated · no commits.

## 16. INFO ITEMS (Phase-1 non-blocking, disposition)

| Phase-1 INFO item | Disposition |
|---|---|
| No startup seed (explicit-step design) | **Documented** in runbook §4/§5 and ENVIRONMENT.md (correct design; operator step) |
| (role_id, permission_code) constraint absent | **Corrected** — composite PK exists in migration `b7e5c2a94d31`; no action needed |
| docker/ empty; deployment vehicle deferred | **Documented** in runbook (no infra invented) |
| CI continue-on-error | **Fixed** (P5) |
| Lint baseline 21 in tests/ | **Documented** (`backend/lint-baseline.md`) |
| graphify environment issue | **Fixed** — `graphify-out/` added to `.gitignore` (+ graph updated post-change per project rule) |
| Rate-limit advisory (PSR F-07) | Not in P6 authorized list — **NOT implemented** |
| PSR F-03/F-04/F-05/F-06 residuals | Not in P6 authorized list — **NOT implemented** |
| Decision-doc tracking (TECH-004/005, Phase-1 audit) | **Tracked** — untracked verification artifacts listed in §14; stage-7 commit pending |
| Release/deployment documentation tracking | **Tracked** — runbook + env docs untracked, committed with their stage-7 (per Phase-1 recommendation) |

## 17. FINAL VERDICT

All authorized deployment-closure actions implemented and verified. No STOP conditions triggered: no schema migration became necessary (P2 — composite PK already enforces uniqueness), no BC behavior change, no authorization-semantics change, no tenant-isolation change, `teachers.delete` preserved, canonical matrix determinable and enforced, no CI redesign (same provider/workflow), no deployment infrastructure invented, no credentials/secrets used (CI env = throwaway placeholders; `.env.example` = placeholders only), no unrelated architecture changes.

---

# FINAL REPORT

RELEASE HARDENING PHASE 2

RBAC canonical assignments: **90 (super_admin 27 · School Admin 55 · Teacher 8) — preserved byte-identical**

Seed idempotency: **PASS** (throwaway PG: run1 == run2 byte-identical incl. role versions; focused test)

Seed convergence: **PASS** (injected 93-row legacy state → seed → exact canonical 90)

Stale permissions after convergence: **0 rows** (`students.delete` ×2, `subjects.delete` ×1 pruned; `academic_years.delete` already converged — nothing to do)

teachers.delete: **PRESENT** (super_admin + School Admin; absent from Teacher — canonical)

Focused tests: **8/8 passed** (`tests/infrastructure/identity/test_seed_identity_roles.py`)

Full pytest: **2,416 passed / 0 failed** (baseline 2,408 + 8 new; 113.83 s)

Ruff: **app/ + scripts/ 0 findings; changed files format-clean; tests/ 21 pre-existing baseline documented** (0 from Phase 2)

Mypy: **Success: no issues found in 603 source files**

Alembic: **single head `a98ef970128f`; dev current == head; zero migrations introduced/changed**

OpenAPI: **85 paths / 114 operations — unchanged**

Throwaway PG: **schema@head ✓ · seed canonical ✓ · idempotent ✓ · stale-injection → prune → canonical restored ✓ · re-run identical ✓ · uvicorn + /health 200 ✓ · DB dropped**

Deployment runbook: **CREATED** (`docs/operations/DEPLOYMENT_RUNBOOK.md` — migrate→seed→start→health→rollback, validated live)

Environment documentation: **CREATED** (`docs/operations/ENVIRONMENT.md` + `backend/.env.example` — placeholders only)

CI gating: **IMPLEMENTED** (full-suite authoritative gate on `main`, no continue-on-error, PG service + env; pre-existing lint/format drift documented as limitation)

Dev DB: **UNTOUCHED** (93 rows as recorded by Phase 1; throwaway DB dropped)

Commits: **0**

Final Verdict:

**✓ RELEASE HARDENING PHASE 2 COMPLETE**