# RELEASE / HARDENING — INDEPENDENT CERTIFICATION REVIEW

| | |
|---|---|
| **Reviewer** | Independent Certification Board (ICB) |
| **Mode** | READ ONLY — re-execution of Phase-2 claims, no trust in the implementation report |
| **Date** | 2026-08-10 — HEAD `8d2da7c1261a4d9203ecf54d9d76a7a043770ce3` |
| **Scope** | RELEASE_HARDENING_PHASE2_IMPLEMENTATION.md claims, re-executed independently |
| **Authoritative material reviewed** | `verification/RELEASE_HARDENING_PHASE1_AUDIT.md`, `verification/RELEASE_HARDENING_PHASE2_IMPLEMENTATION.md`, Constitution v1.0 (BCMP_CONSTITUTION.md), ARCHITECTURE_HISTORY.md, PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md, ADR_INDEX.md (registers: verified unmodified) |
| **Only artifact created** | this file |

---

## SECTION 1 — REPOSITORY INTEGRITY

| Meter | Value |
|---|---|
| HEAD before | `8d2da7c1261a4d9203ecf54d9d76a7a043770ce3` (= TECH-005 stage-7 certified state) |
| git status before | 3 modified (`ci.yml`, `.gitignore`, `seed_identity_roles.py`) + 7 untracked Phase-2 artifacts + 3 pre-existing untracked verification docs — Phase-2 changes present |
| HEAD after | `8d2da7c1261a4d9203ecf54d9d76a7a043770ce3` — **unchanged** |
| Reviewer mutations | **0** (status identical at end; no tracked/untracked file created or altered by the reviewer except this deliverable) |
| Governance registers | PROJECT_STATUS.yaml / HANDOFF.md / CHANGELOG.md / ADR_INDEX.md — **0 diffs** |
| Alembic tree | `backend/alembic/` + `alembic.ini` — **0 diffs** |

## SECTION 2 — CANONICAL RBAC BASELINE (independent)

Imported `BASELINE_ROLES` from the working tree and diffed the permission matrices against HEAD (Phase-1 certified):

- **Zero permission-matrix changes** introduced by Phase 2 (git diff of the BASELINE_ROLES region = docstring/mechanism lines only).
- Independent counts: **super_admin = 27 · School Admin = 55 · Teacher = 8 · total = 90** (55 unique codes; no intra-role duplicates).
- Cross-checked against Phase-1 §1.4 matrix: super_admin 3+4+1+4+5+7+3 = 27 ✓; School Admin 3+4+3+4+3+4+4+4+3+3+1+4+5+7+3 = 55 ✓; Teacher 8 ✓.
- Delete family present: `teachers/programs/levels/groups/enrollments.delete` only. `students.delete`/`subjects.delete` absent everywhere.
- `is_system`: super_admin True; School Admin/Teacher False. No tenant_id on baseline specs (tenant scoping via assignments, per Phase-1 §1.5).

**PASS**

## SECTION 3 — SEED IDEMPOTENCY (throwaway PG, re-executed)

Throwaway `edunova_rh2` (created/dropped by reviewer):

1. `alembic upgrade head` → full 14-revision chain, `current == a98ef970128f (head)`.
2. Seed run 1 → 3 roles / **90 rows** (27/55/8), **0 duplicate groups**, all role attributes recorded.
3. Full-state snapshot (rows + `is_system`/`tenant_id`/`version`).
4. Seed run 2 → **0 changes** (no add/prune lines), rc=0.
5. Snapshot 2 → `diff` = **byte-identical** (permission rows, role attributes, AND version columns).

**PASS** — run1 == run2; 90 assignments; 0 duplicates.

## SECTION 4 — SEED CONVERGENCE (throwaway PG, re-executed)

1. Canonical state established (S3).
2. Injected the historical 93-row dev-DB shape: `students.delete` (super_admin + School Admin), `subjects.delete` (School Admin) → 93 rows (+ safety probe, see S5) = 95 total.
3. Stale verified present: `students.delete` ×3, `subjects.delete` ×1 (incl. probe row).
4. Seed run once → rc=0, printed `✂ Pruned obsolete permission` for **exactly the 3 baseline stale rows**.
5. Post-state: **students.delete = 0, subjects.delete = 0 on baseline roles; baseline total = 90** (27/55/8).
6. Baseline (role, code) set extracted and diffed vs pre-injection canonical set → **identical (90/90)**.
7. Seed re-run → **0 changes**; full snapshot before/after another re-run → **byte-identical including versions**.
8. `teachers.delete` holders after convergence: **super_admin + School Admin** (absent Teacher) — canonical, preserved.

**PASS**

## SECTION 5 — RBAC SAFETY (implementation inspected, not reported)

Code inspection of `_reconcile_permissions`/`main`:

- Reconciliation iterates **`BASELINE_ROLES` only** — pruning scope is exactly the 3 canonical roles; other roles are never loaded or modified.
- Prune condition is `code not in codes` (code absent from that role's canonical list) → **a valid permission can never be pruned**; `teachers.delete` is canonical and survives (proven live).
- Mutations go through entity methods (`remove_permission`/`add_permission` with `has_permission` guards) — no bare table deletion of arbitrary rows; `repo.update` full-replace is the pre-existing certified repository mechanism, applied only to baseline roles.
- Role attributes (name, tenant_id, description, is_system) and the assignments table are never touched → **tenant semantics unchanged**.
- **Live probe**: non-baseline role `registrar` holding `admission.read` **and** `students.delete` survived the convergence run untouched (both permissions intact; role version/is_system/description unchanged) → no blind pruning, unrelated assignments safe.

**PASS**

## SECTION 6 — DATABASE INTEGRITY

- `alembic heads` → **single head `a98ef970128f`**; throwaway + dev `current == head`.
- **0 migration files changed** by Phase 2 (git status clean for `alembic/`, `alembic.ini`).
- Uniqueness mechanism for `identity_role_permissions`: migration `b7e5c2a94d31` creates `sa.PrimaryKeyConstraint("role_id", "permission_code")`; mirrored in `tables.py`; **verified in the live schema** (`pg_index` indisprimary → columns `role_id, permission_code`).
- No schema change introduced; **no migration needed or added** (Phase-1 INFO item resolved: the constraint exists).

**PASS**

## SECTION 7 — FULL TEST SUITE (independent run)

`pytest tests/ -q --tb=short` → **2,416 passed / 0 failed / 0 errors / 0 skipped** (328 warnings, all pre-existing DeprecationWarnings; 114.2 s). Matches the claimed Phase-2 baseline exactly (2,408 + 8 new).

**PASS**

## SECTION 8 — FOCUSED SEED TESTS (independent run)

`tests/infrastructure/identity/test_seed_identity_roles.py` → **8 passed / 0 failed** (all 8 convergence cases, incl. teachers.delete preservation and unrelated-role safety).

**PASS**

## SECTION 9 — QUALITY GATES (independent run)

| Gate | Result |
|---|---|
| `ruff check app/` (ruff 0.15.22 — certified venv) | **0 findings** |
| `ruff check scripts/` | **0 findings** |
| `ruff check tests/` | **21 findings — ALL pre-existing** (9 F401, 7 E741, 2 E402, 2 F811, 1 E711 — statistics verified); Phase-2 test file: **0 findings** |
| `mypy app/` | **Success: no issues found in 603 source files** |
| `compileall app scripts` | OK |
| `configure_mappers` | OK (24 tables) |

No Release-Hardening findings; nothing silently fixed.

**PASS**

## SECTION 10 — OPENAPI (live measurement)

`app.openapi()` → **85 paths / 114 operations**, schema 161,820 bytes — identical to the certified Phase-1 record. No API surface change.

**PASS**

## SECTION 11 — RUNTIME / POSTGRES (throwaway, re-executed)

Throwaway `edunova_rh2`: migrate → seed (canonical 90) → `uvicorn app.main:app` → **`GET /health` = 200 `{"status":"OK","database":"Configured"}`**, `GET /` = 200, `GET /docs` = 200, `GET /students` (unauthenticated) = **401** — Identity authorization live on a fresh DB. Throwaway DB **dropped**; only `edunova` + `edunova_test` remain. Dev DB untouched.

**PASS**

## SECTION 12 — DEVELOPMENT DATABASE

Dev PG `edunova`: `identity_role_permissions` = **93 rows** (School Admin 57 · super_admin 28 · Teacher 8), the 3 stale rows (`students.delete` super_admin + School Admin, `subjects.delete` School Admin) exactly as Phase-1 recorded; `alembic_version` = `a98ef970128f`. **Untouched — contract honored** (convergence is an explicit operator action per the runbook).

**PASS**

## SECTION 13 — DEPLOYMENT RUNBOOK (independent inspection)

`docs/operations/DEPLOYMENT_RUNBOOK.md` documents the **real** sequence: §1 environment preparation (Python 3.14, pinned deps, required vars, preflight incl. single-head check) → §2 database availability (psycopg DSN, reachability probe, Alembic-only schema) → §3 Alembic migration (`upgrade head`/`current`, additive-only policy) → §4 canonical RBAC seed (convergent/idempotent, verify 90 rows) → §5 startup (`uvicorn app.main:app`, no startup seed — by design) → §6 health verification (`/health` 200; honest note that it is a process/config liveness probe, not a DB round-trip) → §7 rollback/failure handling matrix (stop-and-inspect for failed migrations; re-run-safe seed; restore + `downgrade -1` caveat; **explicitly: no automated rollback vehicle exists**) → single-page checklist. Explicitly states **no Docker/Kubernetes/orchestration exists and was not invented** — consistent with the empty `docker/` and publish-only `release.yml`.

**PASS** — no material omission found.

## SECTION 14 — ENVIRONMENT DOCUMENTATION (independent inspection)

`docs/operations/ENVIRONMENT.md`: required variables (`DATABASE_URL`, `TEST_DATABASE_URL`, `SECRET_KEY` — no defaults) ✓; optional variables + defaults (from `app/core/config.py`, verified against the code) ✓; database configuration (psycopg dialect, Alembic-only schema, test-DB semantics) ✓; migration requirements ✓; seed requirements ✓; startup requirements ✓; dev-vs-prod considerations ✓.
`backend/.env.example`: **placeholders only** (`CHANGE_ME`); mirrors the real settings keys; contains **zero credentials/secrets**.

**PASS**

## SECTION 15 — CI GATE (independent inspection)

`.github/workflows/ci.yml` (existing provider/path — no redesign):

- Authoritative gate: `Full test suite` → `pytest tests/ -q --tb=short` — **the full suite, no continue-on-error** → failure fails the job → **failure prevents successful CI status**.
- Runs **against PostgreSQL**: `services.postgres` (postgres:17-alpine, `pg_isready` health gate) + job env (`DATABASE_URL`/`TEST_DATABASE_URL`/`SECRET_KEY` as throwaway CI placeholders — required by `Settings` at import) + `Create test database` step (root conftest creates tables only).
- No `continue-on-error` on the authoritative gate (verified by grep).

**PASS** — with an INFO: the pre-existing `Formatting check` / `Lint` steps are red against the pinned `ruff==0.16.1` (47 check findings; format **panics rc=101**) and against the certified 0.15.22 (277 format-drift files) — pre-existing, zero run history, documented in `lint-baseline.md`; not a Phase-2 defect (see §16/§19).

## SECTION 16 — LINT BASELINE (accuracy check)

`backend/lint-baseline.md` claims, independently reproduced:

- `ruff check app/ scripts/` = 0 (0.15.22) ✓
- tests/ baseline = 21 (statistics 9/7/2/2/1) ✓ — full file list matches actual output
- pinned 0.16.1 → 47 findings on app/scripts ✓ (reproduced: "Found 47 errors")
- format drift = 277 files ✓ (reproduced with 0.15.22)
- Phase-2 files lint/format-clean ✓

**PASS** — with an INFO: the doc describes the 0.16.1 format gate as "277 files drift"; in practice 0.16.1 `ruff format --check` **panics (rc=101)** on pre-existing files — same red outcome, mechanism differs slightly; also the certified venv (0.15.22) vs requirements pin (0.16.1) drift is correctly identified in the doc as a governance decision.

## SECTION 17 — SECURITY / RELEASE SAFETY

- **No secrets committed**: grep across all new/changed files for credentials/keys/tokens → only structural placeholders (`CHANGE_ME`, `edunova-ci`, `ci-only-placeholder-secret-key`); no dev credentials (`<redacted-2026-12-04>`, dev SECRET_KEY) appear anywhere in Phase-2 artifacts.
- Seed script: **no embedded DSN/credentials** (zero matches for postgres/psycopg/password/dsn).
- Pruning is **deterministic** (pure set comparison against the static canonical matrix).
- No broadening: adds are canonical codes only, and only to the 3 baseline roles; tenant-scoped roles/assignments untouched (S5 live probe).
- `teachers.delete` intact (S4).

**PASS**

## SECTION 18 — REGRESSION (representative certified surfaces)

- Full suite (S7): 2,416/0 — includes every surface below.
- Explicit surface sweep (independent re-run):
  - Identity domains + infrastructure (TECH-003) + Student/Academic Years/Classes/Subjects/Attendance/Enrollment/Group/Program/Teaching/Workflow domains: **685 passed / 0 failed**
  - API surfaces — teacher anchor (TECH-004), students, academic years, classes, subjects, attendance, enrollments, groups, levels, programs, lessons, identity API: **283 passed / 0 failed**
- Runtime auth probe (S11): 401 on unauthenticated `/students` — authorization semantics live.

**PASS** — no behavioral regression attributable to hardening.

---

## SECTION 19 — FINDINGS

| # | Class | Finding |
|---|---|---|
| F-1 | INFO | CI `Formatting check` / `Lint` steps are pre-existing red: certified venv 0.15.22 → 277 format-drift files; pinned `ruff==0.16.1` → 47 check findings and a **format-gate panic (rc=101)** on pre-existing app/scripts files. Zero run history; documented in `backend/lint-baseline.md`; outside Phase-2 scope; **does not affect the authoritative full-suite gate** (no continue-on-error). |
| F-2 | INFO | Tooling pin drift: requirements.txt pins `ruff==0.16.1` while the certified venv runs 0.15.22 (also minor drift for fastapi/uvicorn/pytest-cov). Pre-existing; correctly identified in `lint-baseline.md` as a governance decision. Not introduced by Phase 2. |
| F-3 | INFO | `ruff format --check` under 0.16.1 panics (`Annotation range … beyond the end of buffer`) rather than listing drift — the lint-baseline doc's format-gate description is mechanism-accurate for 0.15.22; outcome (red gate) identical. Cosmetic doc nuance only. |

**Blocking findings (FAIL): 0**

## SECTION 20 — CERTIFICATION DECISION

| Meter | Value |
|---|---|
| Total checks | **18** |
| Passed | **18** |
| Failed | **0** |
| Informational | **3** (F-1..F-3 — all pre-existing, non-blocking, documented) |

Decision criteria: 0 blocking findings → **PASS**.

---

# FINAL OUTPUT

RELEASE HARDENING R — CERTIFICATION COMPLETE

Total checks: **18**

Passed: **18**

Failed: **0**

Informational: **3**

RBAC: **CANONICAL VERIFIED — 27 / 55 / 8 = 90 (matrix byte-identical to Phase-1 certified HEAD)**

Seed idempotency: **PASS** (throwaway PG: run1 == run2 byte-identical incl. role versions; 0 duplicates)

Seed convergence: **PASS** (93-row historical state → one seed run → exact canonical 90; re-run byte-identical)

teachers.delete: **PRESENT** (super_admin + School Admin; absent Teacher)

Focused tests: **8 passed / 0 failed**

Full pytest: **2,416 passed / 0 failed / 0 errors / 0 skipped**

Ruff: **app/ + scripts/ 0 findings (0.15.22 certified); tests/ 21 pre-existing baseline (0 Phase-2 findings); pinned 0.16.1 drift = 47 (pre-existing, documented)**

Mypy: **Success — no issues found in 603 source files**

Alembic: **single head `a98ef970128f`; current == head; 0 migration files changed; composite PK (role_id, permission_code) verified in migration + live schema**

OpenAPI: **85 paths / 114 operations — unchanged**

Runtime: **migrate → seed → uvicorn → /health 200 · / 200 · /docs 200 · unauthenticated /students 401 (auth live)**

CI gate: **EFFECTIVE — full suite authoritative, no continue-on-error, PG service + env configured; pre-existing lint/format gate redness documented (INFO F-1)**

Deployment runbook: **ACCURATE — real sequence env→db→migration→seed→startup→health→rollback; no invented infrastructure**

Environment documentation: **COMPLETE — required/optional vars, DB/startup/migration/seed requirements, dev-vs-prod; .env.example placeholders only, no credentials**

Certified regression: **NO REGRESSION — full suite 2,416/0; surface sweep 685 + 283 passed / 0 failed; auth semantics live (401)**

HEAD before: **8d2da7c1261a4d9203ecf54d9d76a7a043770ce3**

HEAD after: **8d2da7c1261a4d9203ecf54d9d76a7a043770ce3**

Reviewer mutations: **0**

Certification decision:

**✓ RELEASE HARDENING CERTIFIED**

*0 blocking findings. Phase-2 claims independently re-executed on throwaway PostgreSQL; dev DB untouched (93 rows as recorded); no schema/migration/API/CI-gate defects; no secrets; teachers.delete preserved; pruning scope proven safe. Ready for Stage-7.*
