# POST-TECH-004 ROADMAP DISCOVERY
## New-Cycle Decision under BCMP Constitution §12 — READ-ONLY

- **Board:** EduNova Architecture Governance / Discovery Board
- **Date:** 2026-08-08
- **Repository HEAD:** `b1a51ba` (docs(tech-004)) ← `0779311` (feat(tech-004)) ← `3333aa5`
- **Governance state:** PROJECT_STATUS **10.63.0** · Constitution v1.0 FROZEN · Option-D EXHAUSTED · BCMP-013 NOT AUTHORIZED
- **Mode:** READ ONLY — zero code/test/schema/migration/API/ADR/register changes, zero commits
- **Deliverable:** this report only (`verification/POST_TECH004_ROADMAP_DISCOVERY.md`)

---

## 1. Executive Summary

TECH-004 achieved its objective: **zero live production legacy services remain** — the five files under `app/services/` have zero importers (fresh grep evidence, §3). The remaining legacy residue is: (a) **6 dead files** (5 orphan services + `attendance_repository.py`) with 0 production AND 0 test importers; (b) **2 deferred domain skeletons** (`scheduling`, `workflow` — ADR-028 "deferred, domain-only", never wired, no infrastructure persistence); (c) **6 frozen compatibility readers + `base_repository`** required by certified routers/handlers (documented precedent — NOT retirement candidates). Identity, tenant isolation, authorization, migrations and API contracts show **no measurable gaps**; every documented platform INFO item is non-blocking; the battery is green (2,408/0, ruff app/scripts clean, mypy 609, OpenAPI 85/114, single alembic head, runtime + live-PG smokes PASS). **Zero certified-BC regressions.**

**Recommendation (evidence-based):** the immediate next milestone is **OPTION 2 — Legacy orphan retirement sweep (narrow TECH sprint; no ADR necessary)**. The follow-on business decision, discovered from repository evidence, is **Teacher BC Phase-0 Discovery** — the only business API still running on legacy tables and the only context never resolved by ADR-028's island list; it will require a Decision Matrix + ADR + ARB approval before implementation.

## 2. Certified State

| Item | State | Evidence |
|---|---|---|
| BCMP-009/010/011/012 | CERTIFIED (First Wave COMPLETE) | Roadmap Reset row, PROJECT_STATUS 10.62.1 |
| TECH-003 | CERTIFIED (0 findings, 3 INFO) + STAGE-7 (`feat(tech-003)` `8eec58b`, `docs(tech-003)` `3333aa5`) | PROJECT_STATUS rows |
| TECH-004 | CERTIFIED (TECH-004R — 57/57 checks, 0 FAIL, 3 INFO) + STAGE-7 (`0779311`, `b1a51ba`) | `verification/TECH-004R_CERTIFICATION_REVIEW.md` |
| Option-D First Wave | EXHAUSTED | Roadmap Reset record |
| BCMP-013 | NOT AUTHORIZED | PROJECT_STATUS next/next_tasks |

Certified BCs (authoritative state): **6** — BCMP-009, BCMP-010, BCMP-011, BCMP-012, TECH-003, TECH-004. Runtime landscape: 13 modernized contexts with matching application layers and infrastructure persistence (academic_year, admission, assessment, attendance, classes, enrollment, finance, group, identity, program, student, subject, teaching — dirs verified present under `app/infrastructure/persistence/`), 15 business API test suites under `tests/api/business/`.

## 3. Legacy Runtime State

**Objective reached: 0 live production legacy services.**

Fresh importer search (`grep -rn "<name>" app scripts tests --include=*.py | grep -v __pycache__`):

| File | Importers | Class |
|---|---|---|
| `app/services/attendance_service.py` | **0** (self-contained) | C |
| `app/services/base_service.py` | only the 4 dead siblings (`attendance/group/level/program_service`) | C |
| `app/services/group_service.py` | **0** | C |
| `app/services/level_service.py` | **0** | C |
| `app/services/program_service.py` | **0** | C |
| `app/repositories/attendance_repository.py` | only dead `attendance_service` | C |

The last live chain (teachers) was retired in TECH-004 (`0779311`: `teacher_service.py` −206 LOC, `teacher_repository.py` −67, `tests/factories/user_factory.py`; router re-pointed; sentinel relocated).

## 4. Remaining Legacy Artifacts (full inventory)

| Artifact | Type | Importer evidence | Class |
|---|---|---|---|
| `attendance_service.py`, `base_service.py`, `group_service.py`, `level_service.py`, `program_service.py` | legacy services | 0 production + 0 test (E-1) | **C — retirement candidates** |
| `attendance_repository.py` | legacy repo | 0 (only the dead service) | **C** |
| `base_repository.py` | legacy base | imported by the 7 legacy repos (of which 6 are live frozen readers) | **D — required infrastructure for the frozen read side** |
| `enrollment_repository.py` | legacy repo | production: `api/v1/{admission,attendance,enrollments,finance}`, application handlers, `domains/enrollment` port | **B — frozen reader** |
| `group_repository.py` | legacy repo | production: `api/v1/{assessment,attendance,groups}`, application handlers, `domains/group` | **B** |
| `level_repository.py` | legacy repo | production: `api/v1/{admission,assessment,groups,levels}`, application handlers, `domains/program` port | **B** |
| `program_repository.py` | legacy repo | production: `api/v1/{admission,assessment,groups,levels,programs}`, handlers, `domains/program` (ADR-039 certified parity probe) | **B** |
| `student_repository.py` | legacy repo | production: `api/v1/{admission,assessment,students}`, handlers, `domains/student` | **B** |
| `subject_repository.py` | legacy repo | production: `api/v1/{groups,subjects}`, `application/group`, `domains/subject` | **B** |
| `app/domains/scheduling/` (full skeleton) | domain-only | 0 importers outside package; no infra dir; 0 tests | deferred skeleton (ADR-028) |
| `app/domains/workflow/` (full skeleton) | domain-only | 0 prod importers; no infra; only `tests/domains/workflow/test_workflow_domain.py` | E — test-only skeleton |

`app/api/v1/teachers.py` remains the only business API backed by legacy tables (`users`/`teachers`) — retained **with intent** (ID-008 anchor, certified TECH-004 contract; not a retirement candidate).

## 5. Identity / Platform State

| Check | State |
|---|---|
| `ICurrentUser` claims (permissions, role NAMES, tenant_id, snapshot_version) | certified; all 14 routers use `require_permission` |
| Tenant propagation | all routers source `Depends(get_current_tenant)` — 0 client-supplied tenant inputs (TECH-003 P4 audit, re-checked) |
| Claim authorization | `ClaimAuthorizationService` — zero per-request Identity queries (ADR-027 §10) |
| Login/refresh/switch snapshots | certified + live-PG measured (t003 smoke) |
| **Gaps** | none technical. Documented INFO (non-blocking): (i) refresh falls back to default tenant when a carried membership is revoked (TECH-003 INFO-3); (ii) teacher business delete intentionally leaves the Identity principal ACTIVE (TECH-004 INFO-03 — ratified behavior; a future lifecycle change requires an ADR); (iii) `identity_users.person_id` never materialized (ID-008 pass-through; no feature depends on it) |

## 6. Certified BC Health & Cross-Cutting Checks (primary questions 6–8)

**Certified BC health:** 13 modernized BCs green this session (full pytest 2,408/0; per-router business suites present incl. `test_business_authorization.py` + `test_teacher_anchor.py`). **No unresolved findings, no deferred blocking work, no broken boundaries.** TECH-004 commits touched only TECH-004 files (verified via `0779311` stat).

**Tenant-isolation / authorization:** none measured. 403 FORBIDDEN proven both directions on teachers (TECH-004R E-30..E-35) and on every certified routine; permission gating uniform; claim-approved requests need no per-request Identity query.

**Database / migration:** alembic **single head `a98ef970128f`**, dev `current == head`; no pending migrations; 34 tables / 11 enums unchanged through TECH-003/004; dev PG rows: `teachers` **0**, legacy `users` **1** (admin anchor), `identity_users` **1** — the Teacher island is data-empty ⇒ future migration risk LOW; throwaway-PG roundtrip + smoke tooling exists (t003/t004/classes/students) and passes.

**API contract:** measured live — **85 paths / 114 methods**, identical to the certified baseline; `teachers` surface = certified spec (5 routes, DTO exact 13 fields — TECH-004R E-18). No inconsistencies.

## 7. Quality / Stability State

| Gate | Measurement | Status |
|---|---|---|
| pytest (full) | **2,408 passed / 0 failed** (HEAD `b1a51ba`) | GREEN |
| ruff app+scripts | clean | GREEN |
| ruff tests/ | **21 pre-existing violations** (frozen-file-only; 0 in TECH-004 files) | BASELINE — pre-existing, non-blocking |
| mypy app | **609 files, 0 errors** | GREEN |
| compileall / configure_mappers | 0 / OK | GREEN |
| OpenAPI | 85 paths / 114 methods | GREEN |
| PG smoke tooling | t003/t004/classes/students runbooks — last run PASS (scratch DBs dropped) | GREEN |
| runtime smoke | 200/401/403/405 matrix — PASS | GREEN |

## 8. Operational Findings

| Item | Class |
|---|---|
| Seed closure INFO-1 (idempotent `seed_identity_roles.py` — role/perm existence guards verified — re-run at deployment removes superseded dev rows) | DEPLOYMENT-TIME |
| tests/ ruff 21-site baseline | OPTIONAL CLEANUP |
| `graphify update` Errno 13 on OneDrive `.gitignore` | ENVIRONMENT — NON-BLOCKING |
| ADR-036…039 tracked in git (verified `git ls-files`) — prior "untracked" INFO resolved in earlier stage-7 chains | RESOLVED |
| PSR-001 F-01 (BCI-001 blockage) — resolved by ADR-028; F-02…F-08 historical/resolved | RESOLVED |
| Teacher-lifecycle INFO-03 | documented; future ADR candidate |

## 9. Business Capability Candidates (evidence-adjacent — none authorized)

1. **Teacher BC modernization** — the ONLY business API still on legacy tables; certified lessons/teaching already reference teacher ids; island data-empty. Needs Phase-0 discovery (profile storage + lifecycle), ADR, migration. **Highest architectural necessity.**
2. **Scheduling / timetable** — a scheduling domain skeleton + certified lessons/teaching exist, but no timetable tables and no demand evidence → Phase-0 + ADR if pursued.
3. **Finance v1.1 deferred** — refunds (C9/ADR-022-N4) and GroupPriceSet deferred in ADR-035; documented, latent.
4. **Universal Person materialization** — `person_id` unused; teacher profile fields live only in legacy `users`; an IDP-aligned profile would enable #1 and the identity roadmap.

## 10. V1 Readiness Assessment

**C — needs cleanup/retirement first (small), then A.** Evidence: zero blockers (2,408/0, 0 findings, green battery); the only actionable legacy residue is the 6-file sweep (+ 2 skeletons — decision optional); ruff baseline and seed closure are deployment-time items. After the sweep the repository is a clean surface for a new business milestone (Teacher BC phase) or v1.0 release packaging. Not D (no architectural blocker) and not E (no new BCMP machinery required for the sweep).

## 11. Risk Register

| ID | Risk | Severity |
|---|---|---|
| R-01 | Teacher lifecycle semantics unchanged (identity principal outlives business delete) — `identity_users` drift over time | LOW |
| R-02 | Frozen readers kept forever → legacy-table coupling for future additions (documented; zero exposure now) | LOW |
| R-03 | Person materialization deferred → Teacher BC modernization cost rises while principals accumulate | MEDIUM |
| R-04 | Ruff baseline untidied — certification noise on future sprints | LOW |
| R-05 | Scheduling/workflow skeletons misread as authority if left indefinitely | LOW |
| R-06 | Seed closure missed at deployment — dev-DB permission drift persists | LOW |
| R-07 | Graphify env lock — temporary graph staleness | LOW |

## 12. Candidate Milestones

1. Teacher BC (BCMP-013 if authorized) — Phase-0 Discovery → ADR → migration + modernization of the last legacy island.
2. **Legacy orphan sweep (TECH sprint)** — delete 6 files (5 services + attendance_repository); optionally archive 2 skeletons; re-run gates; 0 test impact.
3. Platform stabilization sprint — seed closure INFO-1, ruff baseline reduction, graphify envfix, release packaging.
4. New capability (e.g., scheduling/timetable) — new tables; Phase-0 + ADR.
5. Release / readiness phase — no implementation; v1.0 package + doc closeout.

## 13. Decision Matrix (LOW / MEDIUM / HIGH)

| Criterion | Opt1 Teacher BC | Opt2 Orphan sweep | Opt3 Stabilization | Opt4 Scheduling/new | Opt5 Release phase |
|---|---|---|---|---|---|
| Architectural necessity | **HIGH** (only legacy island) | LOW–MED | LOW | MED | LOW |
| Business value | MED–HIGH | LOW | LOW | HIGH (speculative) | LOW |
| Production risk | HIGH | **LOW** (0 refs) | LOW | HIGH | LOW |
| Migration risk | HIGH (but 0 rows) | **NONE** | NONE | HIGH | NONE |
| Tenant impact | MED | NONE | NONE | MED | NONE |
| Identity impact | HIGH (ID-008 reopen) | NONE | NONE | MED | NONE |
| Certification complexity | HIGH | **LOW** | LOW | MED | LOW |
| Dependency readiness | LOW (ADR first) | **HIGH** | MED | MED | HIGH |
| Scope clarity | MED | **HIGH** (6 files known) | MED | LOW | HIGH |
| Constitution §12 fit | ADR + ARB | **no ADR** (dead-code only) | see governance | Phase-0 + ADR | governance-only |
| Measurable value | HIGH (last context certified) | **HIGH** (dead-code zero) | LOW | MED | LOW |

**Evidence winner: OPTION 2 → then OPTION 1.**

## 14. Recommended Next Milestone

**OPTION 2 — Legacy orphan retirement sweep (TECH sprint).** Zero risk (0 importers, 0 tests affected — grep evidence), zero architecture change ⇒ no ADR under §12 (narrow platform sprint; predecessor retirements never needed ADRs). It restores a fully "modern" runtime baseline immediately, is measurable, and unblocks the only high-necessity item — Teacher BC Phase-0 Discovery — as the follow-on (Option 1), which WILL require Decision Matrix + ADR + ARB approval before any implementation (schema/profile + ID-008 lifecycle decisions).

## 15. Required Governance Vehicle

**TECH sprint — no ADR required.** Retirement of reachable-by-nobody code introduces no architecture change (no boundaries, no schema, no ownership shift, no API surface). Precedents: TECH-002 cleanup, TECH-003/004 retired classes with 0-importer evidence and no ADR. Teacher BC (follow-on) — full BCMP Phase-0 Discovery then Decision Matrix + ADR + ARB approval before implementation; if a narrow lifecycle ratification (e.g., identity deactivation aligned to business delete) is instead pursued, it still requires an ADR because it changes ratified ID-008 behavior.

## 16. STOP / GO Conditions (recommended milestone)

- **STOP** if implementation-time grep finds ANY production/test importer of the 6 files; if any B-class frozen reader shows a diff; if the sweep touches certified-BC files; if any schema/migration/API change is imported (not authorized).
- **GO** — 0 importers confirmed on the live tree; gates green (2,408 baseline, ruff, mypy, compileall, mappers, OpenAPI 85, single alembic head, runtime + PG smoke); stage-7 two-commit pattern (feat + docs) per certification.

## 17. Evidence Index

| ID | Evidence | Location |
|---|---|---|
| E-1 | 0-importer classification of the 5 services + 1 repo (importer greps for all 8 repos) | §3–§4 |
| E-2 | `base_repository` importers = 7 legacy repos only | grep |
| E-3 | scheduling/workflow: 0 prod importers; no infra dirs; workflow test-only | §4 |
| E-4 | 14 routers gated via `require_permission`; claim-tenant wiring | §5 |
| E-5 | PSR-001 F-01 resolved by ADR-028 (HANDOFF §221); others historical | §8 |
| E-6 | ADRs 025–039 tracked (`git ls-files docs/architecture/adr`) | §8 |
| E-7 | 2,408/0 pytest; ruff 21 tests-only; mypy 609; OpenAPI 85/114; alembic single head (fresh rung, HEAD `b1a51ba`) | §7 |
| E-8 | dev PG state: teachers=0, users=1, identity=1; current==head | §6 |
| E-9 | seed script idempotency guards | `scripts/seed_identity_roles.py:161-183` |
| E-10 | INFO-3 / INFO-03 documentation | TECH-003/004 certification reports |

## 18. Supporting Categorization Summary

Classification outcome: **A 0 · B 6 (frozen readers) + D (base_repository) · C 6 files + 2 deferred skeletons (scheduling/workflow) · E 1 (workflow test-only) · F 0 unknown.**

---
# FINAL DECISION

POST-TECH-004 ROADMAP DISCOVERY

Certified BCs: **6**
Live production legacy services: **0**
0-importer retirement candidates: **6 files (5 services + `attendance_repository.py`)** — plus 2 deferred skeleton domains (scheduling/workflow) and 1 test-only skeleton
Blocking findings: **0**
Non-blocking findings: **7** (R-01…R-07)
Platform gaps: **3 documented INFO** — all non-blocking (refresh-fallback; teacher-lifecycle INFO-03; person_id pass-through)
Business capability candidates: **4**
Recommended next milestone: **OPTION 2 — Legacy orphan retirement sweep (TECH sprint)**
Governance vehicle: **TECH sprint** — no ADR required (dead-code retirement only, architecture unchanged)
Decision: **GO**

Final Verdict:

✓ POST-TECH-004 ROADMAP DISCOVERY COMPLETE