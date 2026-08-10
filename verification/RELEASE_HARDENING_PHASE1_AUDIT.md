# RELEASE / HARDENING — PHASE 1
## Deployment Closure Audit

| | |
|---|---|
| **Team** | EduNova Release & Architecture Audit Team |
| **Mode** | READ ONLY |
| **Date** | 2026-08-08/09 (HEAD `8d2da7c` — TECH-005 stage-7 release) |
| **Context** | Post-TECH-005 Discovery (GO): next milestone = Release/Hardening — Deployment Closure |
| **Bounds** | No BCMP-013 · no Scheduling · no Finance v1.1 · no ADR · no Constitution change · no register changes · no commits |
| **Deliverable** | this file only (`verification/RELEASE_HARDENING_PHASE1_AUDIT.md`) |

---

## EXECUTIVE SUMMARY

The canonical Identity RBAC seed (`backend/scripts/seed_identity_roles.py`) is **idempotent and matches the certified permission matrix exactly** (verified on a throwaway PostgreSQL: run 1 = run 2 = 3 roles / 90 role-permission rows, zero duplicates). The recorded "known stale" permissions were independently classified: **`students.delete` and `subjects.delete` are genuinely stale** (absent from the canonical seed for every role); **`academic_years.delete` is already converged** (absent from both canonical seed and dev DB); `teachers.delete` is **legitimate** (canonical for super_admin + School Admin; served by the live DELETE /teachers/ route).

**One decisive gap**: the seed is strictly **additive** (get-or-create role, add-permission-if-missing) — re-running it does **NOT prune obsolete permissions** (proven on the throwaway DB: injected stale rows persisted through a seed re-run, 93 → 93). Fresh-provisioned databases converge to canonical; any database carrying legacy rows (exactly the dev DB state: 3 stale rows) keeps them unless an explicit pruning step exists. No pruning step exists anywhere.

**No deployment runbook exists**: no documented migration → seed → startup → health sequence, no environment-variable documentation, no `.env.example`, empty `docker/`, release workflow publishes GitHub releases only. **Zero release blockers** (no production environment exists); all findings classify DEPLOYMENT-TIME ACTION or NON-BLOCKING.

**Verdict: READY WITH DEPLOYMENT ACTIONS** — the closure sprint (deployment runbook + seed pruning step + seed convergence on dev DB + hygiene) is well-defined, bounded, and evidence-backed.

---

## PHASE 1 — SEED CLOSURE AUDIT

### 1.1 Canonical seed source

`backend/scripts/seed_identity_roles.py` — Identity-platform RBAC baseline (ID-008 Phase 4). It explicitly supersedes the legacy RBAC seeds (`seed_roles` / `seed_permissions` / `seed_role_permissions`). Roles/permissions now live in `identity_roles` / `identity_role_permissions`. ADR-036/037/039 record the removal of `academic_years.delete` and `classes.delete` from this file (converged precedent).

### 1.2 Seed function/script

`main()` → `SqlAlchemyRoleRepository` (get-or-create role → `add_permission` when missing → `repo.update` → commit). Prints "✓ Role … ready"; rc=0 in all runs.

### 1.3 Seeded roles (3)

| Role | is_system | Scope | Permission count (canonical) |
|---|---|---|---|
| `super_admin` | True | platform-wide; data-driven bypass (BR-AUTHZ-07) — rows informational | 27 |
| `School Admin` | False | tenant-scoped (school) — full business modules | 55 |
| `Teacher` | False | tenant-scoped — students.view/update, teachers.view, attendance.view/record, teaching.* | 8 |
| **Total** | | | **90** |

### 1.4 Seeded permissions (canonical matrix, 90 rows)

- **super_admin (27, informational):** students.view/create/update (NO delete); teachers.view/create/update/delete; teaching.record_attendance; admission.view/create/cancel/enroll; assessment.view/create/update/grade/result; finance.contract_view/create/cancel · invoice_view/create · payment_view/record; subjects.view/create/update (NO delete).
- **School Admin (55):** students v/c/u · teachers v/c/u/delete · academic_years v/c/u · programs v/c/u/delete · classes v/c/u · levels v/c/u/delete · groups v/c/u/delete · enrollments v/c/u/delete · subjects v/c/u (NO delete) · attendance v/c/record · teaching.record_attendance · admission v/c/cancel/enroll · assessment v/c/u/grade/result · finance (7 codes) · teaching v/c/u.
- **Teacher (8):** students.view/update · teachers.view · attendance.view/record · teaching.record_attendance · teaching.view/update.

**Delete-family codes across the whole canonical matrix:** `teachers.delete`, `programs.delete`, `levels.delete`, `groups.delete`, `enrollments.delete` — and **nothing else**. `students.delete`, `subjects.delete`, `academic_years.delete`, `classes.delete`, `attendance.delete` are **absent from the canonical seed for every role**.

### 1.5 Tenant/system scope of each role

- super_admin: system role (`is_system=True`), bypasses every policy (BR-AUTHZ-07); its permission rows are informational.
- School Admin / Teacher: tenant-scoped via `identity_role_assignments.tenant_id` membership; requests carry tenant from `ICurrentUser.tenant_id` claims only.

### 1.6–1.7 Obsolete permissions in dev DB; idempotency

See Phase 2 (dev) and Phase 3 (throwaway experiment). Idempotency = **PASS** (re-run adds nothing, duplicates zero).

### 1.8 Does re-running the seed remove obsolete permissions?

**NO — FAIL (verified empirically, Phase 3).** The seed has no pruning phase. Obsolete codes persist verbatim after re-run. Convergence requires either fresh provisioning (migrations → seed on an empty DB) or an explicit pruning step (not present anywhere in repo).

### 1.9 Safe to run during deployment?

**YES for identical/fresh state** — additive-only, no destructive operations, no duplicates, idempotent. **Caveat**: it cannot remediate stale codes; a runbook seeded from a legacy DB would need pruning before/after.

### 1.10 Does application startup execute the seed?

**NO.** `app/main.py` has no startup/lifespan hook invoking any seed (verified: zero `startup|seed|lifespan|on_event` hits). Seeding is an explicit operator step only.

### 1.11 Does production deployment have an explicit seed step?

**NO documented step exists** — no deployment pipeline/runbook (Phase 4); the only references are governance notes: `docs/governance/BCMP_PROGRAM_CHECKPOINT_002.md:228` "Deployment | INFO-1 seed closure (idempotent seed_identity_roles re-run) | queued" and PROJECT_STATUS `next:` INFO-1 line.

### 1.12 Migration → seed ordering

Single alembic head `a98ef970128f`; all identity tables (`identity_roles`, `identity_role_permissions`, `identity_role_assignments`, …) are created by the migration chain, so **upgrade head → seed → start** is the only safe order; the seed's dependency on identity tables makes this implicit. **Not documented anywhere** (runbook gap).

### 1.13 The three "known stale" permissions — verdict against canonical source + architecture

| Code | In canonical seed? | In architecture | Verdict |
|---|---|---|---|
| `students.delete` | NO (any role; BCMP-010 ADR-037 R-1 — deactivation replaces delete) | no DELETE route on students; no permission code in codebase | **STALE** (dev: School Admin + super_admin rows) |
| `subjects.delete` | NO (BCMP-009 ADR-036 R-1) | no DELETE route on subjects | **STALE** (dev: School Admin row) |
| `academic_years.delete` | NO (removed per ADR-038) | no route | **CONVERGED** (absent from dev DB; nothing to fix) |
| `teachers.delete` (control) | YES (super_admin + School Admin) | live DELETE /teachers/{id} (TECH-004 R-02) | **LEGITIMATE** — not stale |

## PHASE 2 — DEV DATABASE CONVERGENCE (read-only)

Dev PG `edunova` @ 5433, current == head `a98ef970128f`.

| Meter | Canonical | Dev DB | Delta |
|---|---|---|---|
| Roles | 3 | 3 (super_admin, School Admin, Teacher) | 0 |
| Role-permission rows | 90 | **93** | **+3 stale** |
| super_admin | 27 | 28 | +1 (`students.delete`) |
| School Admin | 55 | 57 | +2 (`students.delete`, `subjects.delete`) |
| Teacher | 8 | 8 | 0 |
| Duplicate (role, code) rows | — | **0** | clean |
| (role_id, permission_code) DB unique constraint | ideally | **absent** (app-enforced via `has_permission` only) | INFO (dup risk theoretical) |
| Missing canonical assignments | 0 | 0 | clean |
| `academic_years.delete` / `classes.delete` rows | 0 | 0 | converged |

**Dev DB = canonical + exactly 3 stale rows.** No mutation performed.

## PHASE 3 — IDEMPOTENCY TEST (throwaway PostgreSQL `edunova_rh1`)

| Step | Result |
|---|---|
| 1. Build schema to head | `alembic upgrade head` rc=0 (full 14-migration chain) |
| 2. Run canonical seed (run 1) | 3 roles / **90** rows (SA 55, super 27, Teacher 8) — exact canonical match |
| 3. Record state | STATE1 = 90 |
| 4. Run seed again (run 2) | rc=0; STATE2 = **90** rows, **0 duplicate groups** → **IDEMPOTENT PASS** |
| 5. Compare | identical |
| 6. Inject representative stale rows | +`students.delete` (super_admin, School Admin), +`subjects.delete` (School Admin) → STATE3 = **93** |
| 7. Re-run seed (run 3) | rc=0; STATE4 = **93** rows; all 3 stale codes **still present** |
| 8. Convergence | **FAIL — additive-only seed does not prune obsolete permissions** |

Throwaway DB **dropped** after the experiment (verified). The real dev database was never touched.

**Conclusion**: fresh-provision converges; legacy-seeded databases do not. The closure sprint must either (a) add an explicit prune step (delete role-permission rows not in canonical matrix) or (b) document fresh-provision-only + a one-off dev cleanup.

## PHASE 4 — DEPLOYMENT RUNBOOK

| Artifact | Exists? | Content | Covers migrate→seed→start→health? |
|---|---|---|---|
| `docs/git/RELEASE_PROCESS.md` | YES | Gate chain (architecture/governance/quality/testing/docs/certification) → release branch → tag → GitHub release | NO (git/process only) |
| `docs/operations/authentication-runbook.md` | YES | Identity authentication operational runbook (ID-005/006) | NO (auth subsystem only) |
| `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` | YES | v1.0.1 release notes | NO |
| `docker/` | empty | — | NO |
| `.github/workflows/ci.yml` | YES | branch `main`: ruff format/check, mypy, unit tests, integration (continue-on-error), architecture validation | NO DB steps |
| `.github/workflows/docs.yml` | YES | docs validation | NO |
| `.github/workflows/release.yml` | YES | tag `v*`: lint/mypy/partial tests → GitHub Release + notes | NO deployment |
| `README*` | YES | no run/deploy section | NO |
| Environment docs (`DATABASE_URL`, `SECRET_KEY`, `TEST_DATABASE_URL`, `.env.example`) | NO | `backend/.env` exists (dev); **no template documented**; `app/core/config.py` requires 3 secrets | NO |
| `alembic upgrade head` / `seed_identity_roles` / `uvicorn` sequence in any doc | NO | — | **MISSING** |

**Deployment runbook: MISSING (partial adjacent docs).** Sequence migration → seed → startup → health check is nowhere documented. `/health` endpoint verified live (200) — the probe exists but has no runbook caller.

## PHASE 5 — FINDING CLASSIFICATION

| Finding | Class |
|---|---|
| Seed re-run cannot prune obsolete permissions (proven) | **DEPLOYMENT-TIME ACTION** (fresh-provision converges; dev DB needs explicit cleanup or pruning step; add runbook step) |
| Dev DB carries 3 stale rows (`students.delete` ×2, `subjects.delete` ×1) | **DEPLOYMENT-TIME ACTION** (fixes via seed-pruning step or one-off cleanup at closure) |
| No deployment runbook / env documentation / `.env.example` | **DEPLOYMENT-TIME ACTION** (required before first production deploy; no production exists today) |
| No startup seed (explicit-step design) | **NON-BLOCKING** (correct design; document the operator step) |
| No (role_id, permission_code) DB unique constraint | **NON-BLOCKING / INFO** (app-enforced; recommend constraint as hardening) |
| `docker/` empty; release.yml publishes only | **NON-BLOCKING** (deployment vehicle decision deferred to closure sprint) |
| CI integration-tests `continue-on-error: true` | **NON-BLOCKING** (hardening: full-suite gating) |
| **Release blockers** | **0** (no production environment; no runtime-visible defect) |

## PHASE 6 — OTHER HARDENING GAPS (10 from POST-TECH005 discovery, re-evidenced)

| Gap | Evidence (this audit) | Severity | Release impact | Disposition |
|---|---|---|---|---|
| 1. Seed closure | Phases 1–3: additive-only seed; dev +3 stale | DEPLOYMENT-TIME | stale codes inert (no routes/perms grant) but must converge before prod | closure sprint: prune step + dev cleanup |
| 2. CI provenance | ci/release/docs workflows exist; branch is `chore/tech-003-repository-hygiene`; no run history; integration tests continue-on-error | NON-BLOCKING | gate confidence | closure sprint: full-suite CI on canonical branch |
| 3. Runbook/observability | Phase 4; `/health` 200; no logging/metrics docs | DEPLOYMENT-TIME | first deploy | author runbook (migrate→seed→start→health) |
| 4. Environment hygiene | `backend/file` (0 B tracked), `check_metadata.py` no-op (PSR F-04/F-05) | NON-BLOCKING | cosmetic | trivial cleanup in closure |
| 5. Documentation gaps | ADR_INDEX ADR-038 §11 correction note pending; `reference/` dangling refs (F-03) | NON-BLOCKING | docs | optional |
| 6. Lint baseline | ruff tests/ = 21 pre-existing | NON-BLOCKING | none | baseline-config file (optional) |
| 7. graphify env issue | graphify-out untracked, not in .gitignore | NON-BLOCKING | commit-noise risk | add ignore entry (one line) |
| 8. Rate-limiting advisory | no login rate limit (PSR F-07; lockout mitigates) | NON-BLOCKING | auth hardening | gateway/app layer, optional |
| 9. PSR-001 residuals | F-01/F-02/F-08 RESOLVED (verified: academic/ empty, subjects mounted, 0 legacy services); F-03/F-04/F-05/F-06/F-07 remain | NON-BLOCKING | none | hygiene/debt only |
| 10. Decision-instrument tracking | TECH-004/005 decision docs untracked (`POST_TECH00{4,5}_ROADMAP_DISCOVERY.md`; `RELEASE_HARDENING_PHASE1_AUDIT.md` will be too) | NON-BLOCKING | governance | commit with their phase stage-7 |

**No new blocking finding.** Every gap is either deployment-time (3) or non-blocking (7+).

## PHASE 7 — RELEASE READINESS

| Criterion | Evidence | State |
|---|---|---|
| Blocking findings | 0 | ✓ |
| Schema/migration | single head, current==head, 14 migrations | READY |
| Certified gates | 2,408/0 tests; ruff clean; mypy 603; mappers OK; OpenAPI 85/114; runtime smoke | READY |
| Seed correctness | canonical 90 == seed output; idempotent | READY |
| Seed convergence on legacy state | NOT automatic (prune step missing) | ACTION |
| Deployment procedure | missing runbook/env docs | ACTION |
| Production exists | no — zero deployment evidence | closure precedes first deploy |

**VERDICT: READY WITH DEPLOYMENT ACTIONS** — no defect blocks release; the deployment closure sprint must (1) add seed pruning (or fresh-provision rule + dev cleanup), (2) author the runbook (migration → seed → startup → health) + env documentation, (3) full-suite CI on the canonical branch, (4) trivial hygiene removals. All are bounded, zero-ADR, TECH-mode items (Constitution §2.2 exempt categories).

## PHASE 8 — GOVERNANCE

Only artifact created: `verification/RELEASE_HARDENING_PHASE1_AUDIT.md`. No changes to PROJECT_STATUS.yaml / HANDOFF.md / CHANGELOG.md / ADR_INDEX.md · no ADR · no Constitution change · no commits · dev DB untouched · throwaway DB dropped.

---

# FINAL REPORT

RELEASE / HARDENING PHASE 1

Seed source: `backend/scripts/seed_identity_roles.py`

Seed idempotency: **PASS** (throwaway PG: run1 = run2 = 3 roles / 90 rows, 0 duplicates)

Dev DB convergence: **canonical 90 + 3 stale rows (93 total); no missing, no duplicates; academic_years.delete converged**

Stale permissions: **2 codes, 3 rows** — `students.delete` (School Admin + super_admin), `subjects.delete` (School Admin); `academic_years.delete` = already converged; `teachers.delete` = legitimate (not stale)

Throwaway PG verification: **schema@head ✓ · seed canonical ✓ · idempotent ✓ · stale-injection → seed re-run → stale persist (convergence FAIL — seed is additive-only) · DB dropped**

Deployment runbook: **MISSING** (adjacent docs only: RELEASE_PROCESS, authentication-runbook; no migrate→seed→start→health sequence; no env docs; docker/ empty)

Release blockers: **0**

Deployment-time actions: **3** (seed pruning/fresh-provision rule + dev cleanup · deployment runbook + env documentation · full-suite CI gating on canonical branch)

Non-blocking findings: **9** (no startup seed [by design] · dup-constraint absence · docker/empty · CI continue-on-error · lint baseline 21 · graphify ignore · rate-limit advisory · PSR F-03–F-07 residuals · decision-doc tracking)

Recommended next action: **Deployment Closure implementation sprint — (a) add canonical-matrix pruning to seed (or explicit fresh-provision + one-off dev cleanup), (b) author RELEASE runbook (migration → seed → startup → health) + .env.example/env docs, (c) full-suite CI on the canonical branch, (d) hygiene removals (`backend/file`, `check_metadata.py`), (e) re-certify with an independent read-only review**

Release readiness: **READY WITH DEPLOYMENT ACTIONS**

Final Verdict:

**✓ RELEASE HARDENING PHASE 1 AUDIT COMPLETE**

*No implementation in this phase. READ ONLY honored — HEAD unchanged `8d2da7c`, zero commits, zero register modifications, single new artifact (this file).*