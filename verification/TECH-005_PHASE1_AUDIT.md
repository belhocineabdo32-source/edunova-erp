# TECH-005 — Legacy Orphan Retirement Sweep
## Phase 1 — READ-ONLY Audit

- **Team:** EduNova Platform Cleanup / Architecture Audit Team
- **Date:** 2026-08-08
- **Repository HEAD:** `b1a51ba` (docs(tech-004)) ← `0779311` (feat(tech-004)) ← `3333aa5`
- **Decision instrument:** `verification/POST_TECH004_ROADMAP_DISCOVERY.md` — OPTION 2 ratified (6 retirement candidates)
- **Mode:** READ ONLY — no code/test/schema/migration/API/ADR/register changes, no deletions, no commits
- **Deliverable:** this file only (`verification/TECH-005_PHASE1_AUDIT.md`)

---

## 1. Audit Scope

Six artifacts audited for safe retirement:

| # | Artifact | LOC |
|---|---|---|
| 1 | `app/services/attendance_service.py` | 80 |
| 2 | `app/services/base_service.py` | 23 |
| 3 | `app/services/group_service.py` | 108 |
| 4 | `app/services/level_service.py` | 123 |
| 5 | `app/services/program_service.py` | 162 |
| 6 | `app/repositories/attendance_repository.py` | 43 |

Total: **539 LOC**. Method: whole-repository importer grep (`app`, `scripts`, `tests`, `alembic`, `.github`, `pyproject.toml`), class-name grep, dynamic-import scan (`importlib`/`__import__`), module-level side-effect scan, executable import check, and register/ADR/verification history search. Cache artifacts (`.ruff_cache`, `graphify-out`, `__pycache__`, `.pytest_cache`, `Binary`) excluded by audit rule.

## 2. Importer Gate — Whole-Repository Reference Classification

Class taxonomy: A = production runtime importer · B = frozen compatibility reader (importer) · C = test importer · D = fixture/factory · E = documentation/reference · F = generated/cache artifact · G = no reference.

| Artifact | Production refs | Test/fixture refs | Doc refs (E) | Class |
|---|---|---|---|---|
| `attendance_service.py` | **0** | 0 | docstrings in `api/v1/attendance.py:3`, `application/attendance/handlers.py:91,106` ("Legacy ``AttendanceService`` parity (ADR-032 §4.4)") | **G** (E-only for class name) |
| `base_service.py` | **0** (only 4 dead sibling services, all candidates) | 0 | none | **G** (B within candidate set) |
| `group_service.py` | **0** | 0 | docstrings: `api/v1/groups.py:3`, `application/group/handlers.py:69` | **G** (E-only) |
| `level_service.py` | **0** | 0 | docstrings/comments: `api/v1/levels.py:3,10,83`, `application/program/handlers.py:101`, `dev domains beat program/entities/level.py:16` | **G** (E-only) |
| `program_service.py` | **0** | 0 | docstring: `api/v1/programs.py:1` | **G** (E-only) |
| `attendance_repository.py` | **0** (sole importer = dead candidate `attendance_service`) | 0 | none | **G** (B within candidate set) |

**Importer gate PASSED — 6/6 candidates have zero production/test/fixture importers. 0 A-class / 0 C-class / 0 D-class references exist outside docstrings.**

## 3. Service Audit (`app/services/*.py`)

For every `*_service.py` the following dimensions were checked; results uniform where none diverge:

| Dimension | attendance_service | base_service | group_service | level_service | program_service |
|---|---|---|---|---|---|
| Production importers | 0 | 0 (4 dead siblings) | 0 | 0 | 0 |
| Test importers | 0 | 0 | 0 | 0 | 0 |
| Fixture/factory importers | 0 | 0 | 0 | 0 | 0 |
| Public API usage (routers, handlers, infra) | 0 | 0 | 0 | 0 | 0 |
| CLI/script usage (`scripts/`) | 0 | 0 | 0 | 0 | 0 |
| Background task usage | 0 (no task framework users) | 0 | 0 | 0 | 0 |
| Dynamic imports (`importlib`/`__import__`/eval-of-name) | 0 (scan is empty across `app/`) | 0 | 0 | 0 | 0 |
| String-based / DI registration refs | 0 (no DI container/factory string tables reference `app.services.*`) | 0 | 0 | 0 | 0 |
| Dependency injection references | 0 | 0 | 0 | 0 | 0 |

**0 PRODUCTION IMPORTERS VERIFIED (all 5 services).** No hidden plumbing (DI registries, string-based discovery, worker declarations, `alembic` env, `main.py` mounting) touches any of the five.

Confirming the absence angle: the five files contain zero module-level executable statements (imports + class definitions only) — import-time side effects impossible; they import cleanly (`python -c import` = OK `app.services.attendance_service` etc., rc=0), so no broken-import hazard when a future tool scans them post-deletion.

Their own imports (dependents): all import **only non-candidates** (`app/exceptions/*`, `app/models/{attendance,learning_session,group,level,program,enrollment}`, `app/schemas/*`, the frozen repo layer `app/repositories/{base,enrollment,group,level,program,subject}_repository`, `app/shared/transaction/unit_of_work`) — deletion leaves every one of those intact; no dangling symbol can result.

## 4. Repository Audit — `app/repositories/attendance_repository.py`

| Dimension | Finding |
|---|---|
| Production importers | 1 — **`app/services/attendance_service.py` (line 16-18), itself a deletion candidate** → effective: 0 after the sweep |
| Frozen-reader status | **NO** — not imported by any router/handler; it is a dead legacy writer-side artifact (was the pre-BCMP-005 runtime anchor per ADR-032; cut-over completed) |
| Certified BC dependencies | 0 — modern Attendance BC (application/attendance/handlers.py, infrastructure/persistence/attendance/, router) uses `SqlAlchemyAttendanceRecordRepository` + domain port `LearningSessionRepository` (diagram: infra → domain port → tables); legacy classes `AttendanceRepository`/`LearningSessionRepository` (legacy `BaseRepository` subclass) have **no modern importer** |
| Test dependencies | 0 — `tests/infrastructure/attendance/*` and `tests/application/attendance/*` import only the modern `SqlAlchemy*` implementations |
| ORM/model dependencies | `Attendance`, `LearningSession` (`Base` + `BaseRepository`) — both models **remain** (still owned by modern layer) |
| Direct SQL/SQLAlchemy usage | plain `BaseRepository` query API only; no raw SQL, no mappers, no alembic involvement |
| Dynamic access | 0 (no module string lookups anywhere in `app/`) |

**0 PRODUCTION IMPORTERS VERIFIED — `attendance_repository.py`.** Name-collision note: a *same-named* `LearningSessionRepository` lives in the modern domain port (`app/domains/attendance/repositories/learning_session_repository.py`) — independent module; deletion of the legacy class cannot shadow/affect the modern port (module separation, no shared symbols).

## 5. Cross-BC Safety Verification

Full BC sweep (Identity, Students, Academic Years, Classes, Subjects, Attendance, Enrollments, Finance, Groups, Levels, Admission, Assessment, Teachers, TECH-003/004 artifacts):

| Consumer set | Hits for the 6 candidates |
|---|---|
| `app/api/v1/*` (14 routers) | 0 imports (3 docstring references to class names — documentation only) |
| `app/application/*` (13 modern BC layers) | 0 imports (4 parity-note docstrings reference legacy class names as historical lineage) |
| `app/infrastructure/*` | 0 |
| `app/domains/*` | 0 (1 comment in `domains/program/entities/level.py` referencing ADR-031 provenance) |
| `app/models`, `app/schemas`, `app/exceptions` | 0 |
| `scripts/*`, `tests/*`, `alembic/*`, `.github/*`, `pyproject.toml` | 0 |
| Frozen-reader repos (`enrollment`, `group`, `level`, `program`, `student`, `subject` as legacy repos) | 0 — each imports only `app/repositories/base_repository.py` (NOT in scope; retained) |

**Frozen-reader alert resolved:** the six B-class legacy repos are intentionally **not** candidates (TECH-005 scope limitation) — this sweep must NOT touch them. Verified: none of them depend on the 6 candidates (import of `base_repository` only), so retiring the 6 leaves the frozen-reader layer fully intact.

## 6. Certification History (reference classification)

Searched: `verification/`, `docs/architecture/`, `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`.

| Record | Classification | Notes |
|---|---|---|
| ADR-028 (business-context modernization strategy) — legacy island list names `AttendanceService`/`GroupService`/`LevelService`/`ProgramService` as era anchors | **historical** | cut-over plans; the modern BCs completed cut-over (BCMP-003/004/005 certified) |
| ADR-030 §single-writer rule — "Legacy `GroupService` remains the sole writer… until cut-over inside BCMP-003"; certification evidence: "Legacy GroupService retained, untouched (`git show HEAD --stat` = 0 changes under `app/services/`)" | **historical** (cut-over milestone evidence — *frozen during* BCMP cycle; no ongoing obligation) | post-BCMP-003 the modern DDD router writes `groups`; legacy service has zero importers |
| ADR-031/032 identical single-writer clauses for `ProgramService`/`LevelService`/`AttendanceService` | **historical** | same pattern; cut-over completed, importers proved 0 |
| CHANGELOG/HANDOFF tech-era entries listing retired classes (BCMP retirement lines, PSR-001 F-02…F-08) | **historical** | none of the six were retired before; they are now recognized candidates |
| PSR-001 (pre-ADR-028) "12 legacy services" inventory | **historical** | superseded by ADR-028 map + subsequent decade of certs |
| `PROJECT_STATUS.yaml` — no live row references the six artifacts as dependencies of any planned milestone | **active-planning** | no record requires them |

**No record demands current retention.** Every "sole writer / retained untouched" statement was a cut-over-moment artifact that the completed BCMP-003/004/005 certifications superseded. Documentation references (router/handler docstrings) retain value as lineage notes but do not import the classes.

## 7. Test / Fixture Impact

| Candidate | Test importers | Fixture/factory importers | Behavioral tests through it |
|---|---|---|---|
| All six | **0** (zero hits in `backend/tests/` for the 6 module/class names) | 0 | 0 — modern BC suites (attendance/group/level/program/domain+application+infrastructure) exercise the modern stacks exclusively |

Post-deletion expectation: **full suite remains 2,408 passed** (baseline at HEAD `b1a51a`); nothing in the pytest graph resolves the 6 modules. No test edits authorized/needed during this phase.

## 8. Dependency Graph (per candidate)

```
attendance_service.py
    ↓ importers: NONE (0 PRODUCTION IMPORTERS VERIFIED; 0 tests)
    ↓ consumers: NONE
    ↓ itself imports → models Attendance/LearningSession/EnrollmentStatus,
      exceptions.{attendance,enrollments,groups}, schemas.attendance,
      frozen-repo layer {attendance_repository,enrollment_repository,group_repository},
      base_service (candidate)  [all targets remain; sweep removes base_service+attendance_repository edges only]
    ↓ database/models: none owned; reads via frozen readers
    ↓ API/runtime: NOT MOUNTED — api/v1/attendance.py uses modern app layer
```
```
base_service.py → importers: only the 4 candidate services → consumers: NONE → (0 PRODUCTION IMPORTERS VERIFIED)
group_service.py → 0 importers → (0 PRODUCTION IMPORTERS VERIFIED)
level_service.py → 0 importers → (0 PRODUCTION IMPORTERS VERIFIED)
program_service.py → 0 importers → (0 PRODUCTION IMPORTERS VERIFIED)
attendance_repository.py → importer: attendance_service (candidate) → (0 PRODUCTION IMPORTERS VERIFIED)
```

**Post-deletion graph:** no dangling edges — removed modules have no remaining importers, and their own imports point at retained modules only.

## 9. Risk Register

| ID | Risk | Assessment | Mitigation |
|---|---|---|---|
| R-01 | Hidden dynamic import (string-based `importlib` on `app.services.*`) | **RULED OUT** — scan shows zero `importlib`/`__import__`/name-string lookups in `app/` | re-scan in implementation phase |
| R-02 | Frozen-reader dependency — one of the 6 still serving read side | **RULED OUT** — the 6 frozen readers import only `base_repository`; `attendance_repository` has 0 production importers | cross-check during certification |
| R-03 | Test-only behavior — a suite quietly imports one of the 6 | **RULED OUT** — 0 test hits | grep re-run in phase 2 |
| R-04 | CLI/script dependency (`scripts/*`) | **RULED OUT** — 0 hits | — |
| R-05 | Circular import after deletion | **RULED OUT** — no surviving module imports any of the 6 | — |
| R-06 | Import-time side effects | **RULED OUT** — no module-level executable statements (imports + class defs only) | — |
| R-07 | Certification regression (modern BC suites) | LOW — suites exercise modern layers only; battery rerun will prove it | full gate re-run at implementation |
| R-08 | Documentation mismatch — docstrings still say "legacy `GroupService` retained as frozen reference" (e.g., `api/v1/groups.py:1-3`, handlers parity notes) | LOW — documentation-only, historically accurate; no code depends on it | optional follow-up prose fix (out of deletion-only scope; note in stage-7 report) |
| R-09 | Model/schema orphan — `LearningSession`/`Attendance` models remain (correctly, owned by modern layer); nothing from the 6 is needed by the models | NONE | — |
| R-10 | Missed reference in non-Python config (CI, env, alembic ini, docker) | RULED OUT — `pyproject.toml`/`.github`/`alembic` searched, 0 hits | — |

## 10. Decision Matrix

| Criterion | 1 attendance_svc | 2 base_svc | 3 group_svc | 4 level_svc | 5 program_svc | 6 attendance_repo |
|---|---|---|---|---|---|---|
| Production usage | NONE | NONE | NONE | NONE | NONE | NONE |
| Certified BC dependency | NONE | NONE | NONE | NONE | NONE | NONE |
| Test dependency | NONE | NONE | NONE | NONE | NONE | NONE |
| Architectural value | NONE | NONE | NONE | NONE | NONE | NONE |
| Compatibility value | NONE (post cut-over) | NONE | NONE (post cut-over) | NONE (post cut-over) | NONE (post cut-over) | NONE |
| Deletion risk | LOW | LOW | LOW | LOW | LOW | LOW |
| **Decision** | **RETIRE** | **RETIRE** | **RETIRE** | **RETIRE** | **RETIRE** | **RETIRE** |

All six: **production usage LOW / BC dependency LOW / test LOW / architectural value LOW / compatibility LOW / deletion risk LOW** → unanimous RETIRE.

## 11. STOP Conditions Check

| Condition | Result |
|---|---|
| Any production importer exists | NO — 0 verified for all 6 |
| A certified BC depends on the artifact | NO — modern BC layers import modern ports only |
| Frozen-reader role exists | NO — the 6 frozen readers (not audited) do not depend on these 6; `attendance_repository` is not a frozen reader |
| Dynamic import cannot be ruled out | RULED OUT — no dynamic lookup machinery in `app/` |
| Deletion requires architecture change | NO — deletion-only; no boundary/ownership change |
| Deletion requires schema migration | NO — zero migration/DDL involved |
| Deletion changes API behavior | NO — routers interact with modern application layers (verified for attendance/groups/levels/programs) |

**No STOP condition triggered. 0 BLOCKED.**

## 12. Recommendation

Proceed to **implementation phase** (Phase 2 — deletion-only, no code change beyond the six file removals): delete the 6 files in the stage-7 two-commit pattern (`feat` + `docs`), then full battery (pytest 2,408, ruff app/scripts, mypy, compileall, mappers, OpenAPI 85, alembic single-head, runtime + PG smokes). Precedent for 0-migration, 0-ADR, deletion-only tech sprints: TECH-002/003/004.

Do not block; no phase-gate deviations.

---

# FINAL REPORT

TECH-005 Phase 1 Audit

Candidates audited: **6**

| Artifact | Production importers | Test importers | Frozen reader | Runtime dependency | Risk | Recommendation |
|---|---|---|---|---|---|---|
| `app/services/attendance_service.py` | 0 | 0 | No | None (not mounted; modern layer owns Attendance) | U | RETIRE |
| `app/services/base_service.py` | 0 | 0 | No | None (imported by 4 dead candidates only) | LOW | RETIRE |
| `app/services/group_service.py` | 0 | 0 | No | None (modern Group BC owns groups) | LOW | RETIRE |
| `app/services/level_service.py` | 0 | 0 | No | None (modern Program BC owns levels) | LOW | RETIRE |
| `app/services/program_service.py` | 0 | 0 | No | None (modern Program BC owns programs) | LOW | RETIRE |
| `app/repositories/attendance_repository.py` | 0 | 0 | No | None (sole importer = candidate) | LOW | RETIRE |

Summary:

Retirement-ready: **6**
Blocked: **0**
Retain: **0**
Blocking findings: **0**

Final decision:

**GO**

Final Verdict:

**✓ TECH-005 PHASE 1 AUDIT COMPLETE**