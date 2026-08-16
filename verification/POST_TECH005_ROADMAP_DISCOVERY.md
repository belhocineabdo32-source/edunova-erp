# POST-TECH-005 ROADMAP DISCOVERY
## Next-Cycle Decision — READ ONLY

| | |
|---|---|
| **Board** | EduNova Architecture Governance / Strategy Board |
| **Discovery** | Post-TECH-005 next-cycle decision (decision instrument) |
| **Date** | 2026-08-08 |
| **Repository HEAD** | `8d2da7c` (`docs(tech-005): record stage-7 commit hash`) |
| **Governance version** | 10.64.0 |
| **Mode** | READ ONLY — no code/test/schema/migration/API/ADR/Constitution/register changes; no commits |
| **Deliverable** | this file only (`verification/POST_TECH005_ROADMAP_DISCOVERY.md`) |

Authoritative inputs verified against the live repository: BCMP Constitution v1.0 · ARCHITECTURE_HISTORY v1.0 · PROJECT_STATUS.yaml (10.64.0) · HANDOFF.md · CHANGELOG.md · PSR-001 · BCI-001 · BCMP-001…012 records · TECH-003/004/005 records.

---

## SECTION 1 — CURRENT ARCHITECTURAL STATE

| Dimension | Verified state | Evidence |
|---|---|---|
| Certified BCs | **12 certified contexts** — 11 modernized business BCs (Teaching, Enrollment, Group, Program, Attendance, Admission, Assessment, Finance-AR, Subjects, Students, Academic Years, Classes) + Identity platform (ID-002…ID-008A + TECH-003) | ARCHITECTURE_HISTORY statistics; PROJECT_STATUS rows |
| Identity platform | Complete on the runtime path: `ICurrentUser` (domains/shared/current_user.py), `ClaimAuthorizationService` (infrastructure/identity/authorization_service.py:141), permission snapshot service (application/identity/services/permission_snapshot.py:38,106), tenant resolver, role resolver, permission provider, Argon2-only hashing, jose token service, sessions; claim-only request-path authorization (zero Identity queries per request, ADR-027 — TECH-003 certified) | live grep + TECH-003R evidence re-executed at later gates |
| Shared Kernel | v1.1 frozen (8 public components); framework-independence walk suites green (tests/domains/shared/) | ARCHITECTURE_HISTORY; pytest global green |
| Application layer | 13 modern application packages (per-BC commands/queries/handlers/DTOs + UnitOfWork + events); identity app layer complete | `backend/app/application/*` inventory |
| Infrastructure layer | persistences for 14 modern BC surfaces + identity infra (authn/authz/jose/argon2/tenant/role/permission) | `backend/app/infrastructure/persistence/*` (14 dirs), `infrastructure/identity/*` |
| API layer | **85 paths / 114 methods** measured live (uvicorn, dev PG): all business routes served by modern DDD application layers; 3 legacy-era remnants gone | live OpenAPI measure (§7) |
| Migrations | Single head `a98ef970128f`; current == head; 14 migration files; 34 tables / 11 enums; zero pending migration | alembic heads/current; dev PG table count |
| Tests | **2,408 passed / 0 failed** (155.10s, independent re-run); certified verticals 576/0 at TECH-005 certification | pytest battery |
| Governance | PROJECT_STATUS 10.64.0; all TECH-003/004/005 + BCMP rows intact, append-only; next/next_tasks = "post-TECH-005 roadmap / next-cycle decision" (Constitution §12) | register reads |
| Legacy compatibility | `app/services/` **empty**; `app/repositories/` = 7 frozen readers (all with live consumers); dormant DDD skeletons scheduling/workflow | audit below |
| Deployment evidence | **zero** — no deploy artifact, no runbook, no observability, no evidence of an environment beyond dev | repo-wide scan (below) |

## 2 — LEGACY SURFACE RE-AUDIT (fresh)

| Surface | State | Class |
|---|---|---|
| `app/services/` | **EMPTY** (only `__pycache__`). All services retired: tech-era (school, teacher, enrollment*), TECH-005 (attendance/base/group/level/program) | **0 live legacy services — verified** |
| `app/repositories/` | `base_repository.py` + 6 frozen readers (enrollment, group, level, program, student, subject) — all with ≥2 live consumers | **B — frozen compatibility reader** (all) |
| `app/api/v1/` | 14 business routers + 10 identity routers; all import modern application layers or frozen readers (read-probes) | D (required infra) |
| `app/models/` | ORM models (users/schools anchor + 15 modern model modules) — required by modern layers + certified close-guards | D |
| `app/domains/` | 17 packages: 13 certified/live + `scheduling` (839-LOC skeleton — deferred ADR-028) and `workflow` (1,647-LOC skeleton) — **zero production consumers**; `academic/` = **empty dir tree** (0 files) | F (dormant island skeletons) |
| `app/application/` + `app/infrastructure/` | Modern per-BC stacks only (§1) | D |
| `app/services` name-string residue | `api/v1/enrollments.py:4` docstring only (historical) | F |

**Live production legacy service count = 0 — CONFIRMED.** No A-class or C-class legacy artifact remains. 0-importer candidate count = **0** (every frozen reader has live consumers; the only zero-consumer packages are the deliberately deferred scheduling/workflow islands, which are not compatibility readers).

## 3 — FROZEN READERS INVENTORY

| File | Consumers (app+scripts, live) | Tests | Consuming BCs (certified) | Why retained | Safe to retire now? |
|---|---|---|---|---|---|
| `base_repository.py` | 6 | 0 | enrollment/group/level/program/student/subject readers + models | base for the frozen layer itself | NO (would break 6 readers) |
| `enrollment_repository.py` | 6 | 2 | Admission, Attendance, Finance, Enrollments (routers/handlers) | certified read probes | NO |
| `group_repository.py` | 4 | 3 | Assessment, Attendance, Group | read probes | NO |
| `level_repository.py` | 6 | 4 | Admission, Assessment, Groups, Levels, Program | read probes | NO |
| `program_repository.py` | 8 | 4 | Admission, Assessment, Groups, Levels, Program | read probes | NO |
| `student_repository.py` | 4 | 2 | Admission, Assessment | read probes | NO |
| `subject_repository.py` | 2 | 1 | Groups | read probe | NO |

**All 7 frozen readers have live consumers inside certified BCs — retirement would (a) break certified read paths or (b) require BC redesign of the consuming certified BCs. NOT candidates. No frozen reader was deleted or altered by TECH-005 and none should be.**

## 4 — IDENTITY / PLATFORM READINESS

| Item | State | Evidence |
|---|---|---|
| ICurrentUser / tenant_id | Live in every business router via `get_current_tenant` (api/v1/identity/dependencies.py:343); zero client-supplied tenant surfaces | router audit (TECH-003 E-15 re-executed) |
| JWT tenant claims + permission snapshots | tenant_id + role names + permissions + snapshot_version at login/refresh/switch; content-addressed version | TECH-003 certified; modules present |
| ClaimAuthorizationService | request path evaluates purely from claims — zero Identity queries/request | TECH-003 E-03 |
| Role assignments / tenant switching / sessions | Identity app layer complete (commands/queries/handlers/services), routers roles/tenants/sessions/users | inventory §1 |
| Identity provisioning | Teacher provisioning per ID-008 (exactly-one-principal verified TECH-004); admin creation | TECH-004 certified |
| Real gaps | (a) no HTTP rate limiting on /auth/login (F-07 advisory; account lockout mitigates; no exploit evidence); (b) dev-DB seed lag — 3 stale permission rows (see §9). No blocking gap | grep + live PG |

## 5 — CERTIFIED BC HEALTH

- No open certification FAIL / corrective in flight; BCMP-012R (PASS WITH NOTES, 5 INFO) and TECH-003/004/005R →Stage-7 closed; all 20+ certification reviews recorded with 0 open findings.
- PSR-001 F-01 (HIGH, "DDD stacks inert / live API on legacy stack") → **RESOLVED**: every router on modern stack, all legacy services retired (BCMP-001…011 + TECH-003/004/005; OpenAPI 48→85 paths). F-02 ("duplicate Group island") → **RESOLVED**: `app/domains/academic/` = empty dir tree (0 files).
- Known deferred (documented, not open blockers): Finance v1.1 refunds (ADR-035 §89/95 DEFERRED), GroupPriceSet (ADR-030 R-7), ADR-038 §11 correction note (ADR_INDEX 2026-08-07), dev-DB seed lag (INFO-1).
- **No certified context is reopened in this discovery. No fresh evidence of regression** (full battery green).

## 6 — DATABASE / MIGRATION HEALTH

| Meter | Value |
|---|---|
| Alembic heads | **1** (`a98ef970128f (head)`) |
| alembic current (dev PG edunova@5433) | **== head** |
| Migration count | **14** (unchanged since a94-before BCMP-012; trace a98ef970128f…) |
| Schema | 34 tables / 11 enums; class/teacher row counts 0; no drift vs registered tables list |
| Deferred migration concerns | none — no known schema drift; no open migration debt |

Database is stable/headlock; **no database stabilization required before further development.**

## 7 — API / CONTRACT HEALTH

- OpenAPI live: **85 paths / 114 methods** (bounds-method count recomputed) — no deprecated, no unexpected legacy route; 401/405/422 gates; 13 business endpoints 200 authorized (incl. attendance/groups/levels/programs/students/classes/teachers/enrollments/subjects/academic-years).
- Tenant scoping: routers tenant from claims; ownership probes 403 (certified F3 suites + TECH-004 measurement both directions).
- Actionable issues: **none** (rate limiting §4 is the only advisory).

## 8 — QUALITY / TEST HEALTH (independent re-run, current HEAD)

| Gate | Result | Baseline/bound |
|---|---|---|
| pytest (full) | **2,408 passed / 0 failed** (155.30s, 328 nominal warnings) | exact certified count |
| ruff `app scripts` | **clean** | clean |
| ruff `tests/` | 21 errors (10 fixable) | pre-existing baseline (TECH-004R INFO; none in sprint files) |
| mypy `app` | **603 files, 0 errors** | exact post-TECH-005 |
| compileall | rc=0 | — |
| configure_mappers | OK (15 model modules) | — |
| OpenAPI live | 85/114 | certified |
| Alembic | 1 head; current==head | certified |
| Runtime smoke | 401 anon · 405 method gate · login 200 · 10 business GETs 200 | — |

**PRE-EXISTING BASELINE**: tests/ 21 ruff findings · mypy 603 (post-TECH-005) · warnings-noise. **NEW BLOCKING FINDING: none.**

## 9 — OPERATIONAL / DEPLOYMENT HEALTH

| Item | Classification |
|---|---|
| Seed closure — idempotent seed_identity_roles re-run (INFO-1; dev DB still carries 3 stale codes: `students.delete`, `subjects.delete` (School Admin + super_admin rows); `classes.delete`/`academic_years.delete` already gone) | **DEPLOYMENT-TIME** (documented INFO-1; Constitution §2.2 dev-DB lag = INFO, convergence via seed re-run) |
| Dev DB hygiene (users=1, identity_users=1, teachers=0, classes=0; 93 role-permission rows) | NON-BLOCKING (post-seed clean) |
| graphify-out / OneDrive env lock (untracked; not in .gitignore → should be ignored or documented) | NON-BLOCKING (convention-enforced so far; OPTIONAL fix) |
| `tests/` ruff baseline (21) | NON-BLOCKING baseline |
| PSR-001 residual: F-01/F-02/F-08 → RESOLVED; F-03 dangling `reference/` doc refs (historical changelog rows), F-04 zero-byte `backend/file`, F-05 no-op `check_metadata.py` | NON-BLOCKING hygiene (real, tracked, low) |
| F-07 no login rate limiting | Non-blocking advisory (mitigated by lockout) |
| ADR_INDEX correction note (ADR-038 §11) | NON-BLOCKING doc debt (BCMP-011R INFO-1) |
| `verification/POST_TECH004_ROADMAP_DISCOVERY.md` never committed (decision instrument drift) | NON-BLOCKING (governance hygiene; commit at next stage-7) |
| No deployment runbook / release crate / observability / performance evidence | **RELEASE GAP (see §12)** |

**Release blocker: none. Deployment-time: seed closure only. Everything else non-blocking.**

## 10 — BUSINESS CAPABILITY CANDIDATES

| Candidate | Business value | Arch readiness | Dependencies | Tenant impact | Identity impact | Migration risk | Scope clarity | Certification complexity |
|---|---|---|---|---|---|---|---|---|
| 1. Scheduling / Timetable | MEDIUM (rooms+sessions+constraints; edu-ERP core) | **LOW-ready** — no scheduling table in live schema (34 tables); dormant island `app/domains/scheduling` (839 LOC, zero consumers — pre-BCMP-era island pattern) | new tables/migrations + Application/API layers (greenfield BC) | tenant required as-other-BC | none | MEDIUM-HIGH (new tables, backfill strategy) | LOW-MEDIUM (timetable is notoriously complex; rooms/teacher assignments open) | HIGH (largest scope in backlog) |
| 2. Teacher BC modernization | MEDIUM (core entity; currently direct-ORM anchor) | MEDIUM — TECH-004 certified current surface; anchor + identity provisioning exist | touches certified TECH-004 surface → review careful | tenant already | none (identity already owns provisioning) | LOW–MED | MEDIUM-HIGH | MEDIUM |
| 3. Finance v1.1 (refunds) | HIGH (real gap; ADR-035 §89/95 deferred v1.1) | MEDIUM — need refund tables + Discovery + ADR (no live refund surface) | new tables; finance patterns frozen | tenant per finance contract | none | MEDIUM (additive tables; chain single-head) | MEDIUM (clear scope: refund lifecycle tied to invoices/payments) | MEDIUM |
| 4. Universal Person | LOW-MED | LOW — no live Person schema; earlier Person/Guardian REJECTED at BCMP-006; would be greenfield architecture | identity redesign | HIGH | **HIGH (Identity redesign)** | HIGH | LOW (persona concept unratified) | HIGH — rejected direction; do not re-litigate without new evidence |
| 5. Other from repo | — | dormant Workflow ~600 LOC island; lessons endpoint; no live tables | — | — | — | — | — | — |

No candidate is authorizable today — this discovery selects, but the Board authorizes separately (§18).

## 11 — PLATFORM / ENGINEERING CANDIDATES (evidence-gated)

| Area | Evidence | Worth |
|---|---|---|
| Deployment closure | INFO-1 seed closure documented in registers + dev-DB lag live-verified (Section 9); ARCHITECTURE_HISTORY Future Milestones: "Deployment closure — idempotent seed re-run (INFO-1…)" | **YES (directed by official future-milestone list)** |
| Release artifacts | No runbook/photo, no deployment branch CI proven (ci.yml exists but branch = chore/…; release.yml partial) | YES (hardening) |
| Observability/health | /health exists; no logging config in main.py beyond defaults; no metrics | MEDIUM |
| Hygiene | backend/file (0 bytes), check_metadata no-op, ruff tests baseline, reference/ doc refs — all frozen, non-blocking | OPTIONAL (pure-debt cleanup, one line each) |
| graphify env | OneDrive-lock prevention untracked; risk of accidental commit | minimal: add ignore line or accept |
| Architecture doc correction | ADR-038 §11 correction note (ADR_INDEX) | OPTIONAL (docs) |

Only **deployment closure + release readiness** has programmatic evidence (official future-milestone item; dev-DB lag verified); electrical cleanup items are single-line optional.

## 12 — V1 READINESS

**Classification: B→E with caveat — the platform is feature-complete (A) and architecture is clean (no blocker D); but readiness for release (E) is UNVERIFIED — no deployment record, no seed convergence evidence, no observability. Formally: B (needs platform stabilization) for the *release* dimension, i.e., option "release/hardening".** The three legacy-cleanup option (C) is exhausted (0 candidates). Recommendation leans: E after a short release closure sprint (B-scoped).

## 13 — RISK REGISTER

| ID | Finding | Evidence | Impact | Severity | Disposition |
|---|---|---|---|---|---|
| R-01 | Dormant scheduling/workflow islands exist (dormant code, zero consumers, no live tables) | app/domains/scheduling 839 LOC; workflow 1,647 LOC; grep consumers = 0; no scheduling table | if green-lit without re-anchoring → repeat of BCMP-001…005 island pattern (fictional schema) | **HIGH (conditional on Scheduling being picked)** | requires fresh Discovery + full re-anchor to live tables + ADR; do NOT reuse island code as-is |
| R-02 | Dev-DB seed lag (stale delete perms) | live PG: 3 stale rows | at deploy — stale perms… actually after seed; cosmetic until release | LOW | seed re-run at deployment (INFO-1) |
| R-03 | No release evidence (runbook/CI-on-branch/observability) | .github ci.yml (main-only, no run history), no docker/, no logging/metrics config | every future cycle ships blind | MEDIUM | release closure sprint |
| R-04 | Rate limiting absent on login | grep 0; F-07 | brute force (mitigated by lockout) | LOW | gateway or app layer, optional |
| R-05 | Frozen readers could be perceived as debt | conflicts educate — all have live consumers | misdirected scavenging | INFO | retain; document in architecture-history next cycle |
| R-06 | Untracked decision instruments (POST_TECH00{3,4}) + this doc | git status untracked | registry gaps | INFO | commit with implementation stage-7 |
| R-07 | graphify-out accidental commit | gitignore lacks entry | repo noise | INFO | optional ignore |

**High risks: 1 (conditional on Scheduling). Blocking: 0.**

## 14 — FINAL DECISION MATRIX (candidates)

| Criterion | 1 Scheduling | 2 Teacher BC | 3 Finance v1.1 | 4 Platform Stabilization | 5 Frozen-reader cleanup | 6 Release/hardening | 7 Other |
|---|---|---|---|---|---|---|---|
| Business value | MEDIUM | MEDIUM | MEDIUM | LOW (immediate) | LOW | MEDIUM-HIGH | — |
| Architectural necessity | LOW | LOW | LOW | LOW | LOW (no scope) | **LOW-MEDIUM (unblocked)** | — |
| Production risk reduction | LOW | LOW | MEDIUM | HIGH (long-term) | LOW | **HIGH** | — |
| Migration risk | HIGH | LOW | MEDIUM | LOW | NONE | LOW | — |
| Tenant impact | HIGH (new) | LOW | MEDIUM (new) | NONE | NONE | NONE | — |
| Identity dependence | LOW | LOW | LOW | LOW | NONE | LOW | — |
| Implementation readiness | LOW (island needs rebuild) | MEDIUM | MEDIUM | HIGH | HIGH (no scope) | HIGH | — |
| Scope clarity | LOW | MEDIUM | MEDIUM-HIGH | MEDIUM | HIGH (0) | HIGH | — |
| Certification complexity | HIGH | MEDIUM | MEDIUM | LOW | LOW (none) | LOW (verification-heavy) | — |
| Backward compatibility | N/A | N/A | HIGH care | N/A | HIGH care | HIGH | — |
| Constitution compliance | §2 BCMP (ADR) | §2 BCMP/Tech | §2 BCMP | exempt | exempt | exempt (§2.2/9) | — |
| Measurable outcome | endpoints/tables | parity | invoice/refund pairs | counts | file counts | **deployable artifact, zero seed debt, CI green** | — |

Option 7 (other): **dormant island removal / no-op on islands** is NOT recommended (skeletons per ADR-028 deferral: removal would need ADR; they are inert and cheap to freeze, later resurrect only via ADR). Option 7 as "nothing" is not a milestone.

## 15 — CRITERIA WEIGHTING

LOW/MEDIUM/HIGH only, no numeric scoring. The only option scoring HIGH on Production-risk reduction, Implementation-readiness, Scope-clarity, and measurability simultaneously is **OPTION 6 — Release/hardening (deployment closure)**. Scheduling (Option 1) scores HIGH risk + LOW readiness; Finance (Option 3) is a strong business runner-up but all three business options depend on a release pipeline that does not exist yet.

## 16 — RECOMMENDATION (evidence-first)

**RECOMMENDED NEXT MILESTONE = OPTION 6 — RELEASE / HARDENING PHASE (deployment closure)**.

Why this, not the others:

1. **Evidence of debt exists (live-verified)**: dev-DB seed lag (INFO-1 rows on PG), CI-only-on-main, no runbook/observability, zero-byte/hygiene files — all RELEASE-class items, all small, none needing ADR.
2. **The legacy surface is exhausted**: 0 live services, 0 candidates, all frozen readers needed. Option 5 = no-op. Nothing says "one more cleanup" (TECH-005 was the last).
3. **Scheduling is specifically NOT recommended**: dormant islands (R-01) + zero tables = full BCMP Discovery+ADR+greenfield tables; it would dominate the next cycle but is *landlocked* behind a deploy capability; its island code is suspect (pre-anchoring era) and must not be fast-forwarded. It is the leading *business* candidate for AFTER release closure.
4. **Finance v1.1 (refunds)** is the leading business capability for the cycle after release (clear ADR deferral, bounded scope, MEDIUM risk) — but ALSO deploys via the same pipeline; better sequenced after.
5. **Teacher BC modernization** — certified state works; payback is LOW; only pursue in a value-driven product gap re-opened later.
6. **Platform Stabilization as an open-ended sprint** would be manufactured work; instead PHASE the stabilization INTO a bounded release closure with a deliverable (deployment + seed convergence + CI + observability baseline), then re-certify "platform ready for new capability development" — with a per-cycle certification (BCe style) at the end.

Outcome: release closure = [a] idempotent seed re-run + stale-row convergence (INFO-1), [b] deployment runbook + environment hardening, [c] CI green on the repo's own branch setting, [d] minimal observability (logs/metrics wiring), [e] hygiene (zero-byte file removal, check_metadata fix, ruff tests baseline note, docs F-03), [f] optional doc debt (ADR_INDEX correction), [g] platform-readiness re-certification review (READ-ONLY). All within TECH-mode (no architecture change); any dependency addition (e.g., metrics SDK) reviewed vs Constitution §12 (likely NO ADR — pure ops/infra, not architecture).

## 17 — GOVERNANCE VEHICLE

| Vehicle | Fit | Verdict |
|---|---|---|
| A — TECH sprint (no ADR) | fits release closure (no architecture change; ops/tooling/seed exempt) | **SELECTED for deployment closure** |
| B — BCMP Phase-0 Discovery | required for ANY new BC cycle (Scheduling, Finance v1.1, Teacher BC) | for the follow-up business cycle, NOT now |
| C — ADR + ARB | only if architecture strategy must change (e.g., new Person model) | not now |
| D — Release/hardening phase | pauses implementation, focuses readiness | **the chosen MILESTONE** (vehicle D) |

## 18 — STOP / GO

| Test | Result |
|---|---|
| Is the recommendation evidence-driven? | YES (all RELEASE-class debts live-verified; legacy surface exhausted; business options deferred with reasons) |
| Is any candidate BLOCKED? | Scheduling = "recommend-not-now" but well-scoped for after release; Universal Person = REJECTED-clearly (no new evidence) |
| Insufficient evidence anywhere? | no — impact register R-01..R-07 each has live evidence |

**DECISION: GO** — authorize the Release/hardening phase (deployment closure) as the next milestone; defer Scheduling/Finance v1.1 as the next business cycle behind it; do NOT start BCMP-013; do NOT implement before Board authorization of the phase.

---

# FINAL REPORT

POST-TECH-005 ROADMAP DISCOVERY

Certified contexts: **12**
Live production legacy services: **0**
Frozen readers: **7**
0-importer candidates: **0**
Blocking findings: **0**
High risks: **1** (conditional: dormant Scheduling island re-use without re-anchoring — do-not-reuse until ADR)
Non-blocking findings: **10** (F-03/F-04/F-05/F-06/F-07 PSR residuals; INFO-1 seed lag; ADR-038 note; decision-doc untracked; graphify env; rate-limiting advisory)
Platform gaps: **10** (seed closure, CI-province, runbook/observability, hygiene x4, docs x2, lint baseline)
Business capability candidates: **4** (Scheduling, Teacher BC, Finance v1.1, Universal Person[rejected by prev. evidence])
Recommended next milestone: **RELEASE / HARDENING (deployment closure)**
Governance vehicle: **Release/hardening (TECH-mode for closure items)**
Decision: **GO**

Final Verdict:

**✓ POST-TECH-005 ROADMAP DISCOVERY COMPLETE**

---

## Board notes (no modification of this document's decision)

- The recommended release closure is a **decision instrument** — no implementation authorized here; the Board ratifies the phase and its scope separately.
- Next business candidate sequencing after release: **Finance v1.1 (refunds) / Scheduling** — to be re-decided by the Board (Constitution §12: Decision Matrix + ADR + ARB) after the release milestone ships; Scheduling re-anchoring required (R-01).
- No registers modified, no ADR, no commits — READ ONLY honored. Only new artifact: this file.