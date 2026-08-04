# BCMP-007 — Assessment Business Context: Phase 0 Discovery Report

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-007 — PHASE 0 DISCOVERY (Assessment BC) |
| **Status** | **STOP GATE HIT — ADR-034 REQUIRED** (CRITICAL R-1/R-2 + HIGH R-3/R-4/R-5) |
| **Architecture baseline** | LOCKED (ADR-021, ADR-025…ADR-033) |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` @ `597cde0` (branch `chore/tech-003-repository-hygiene`) |
| **Method** | READ-ONLY · trust nothing · every claim re-executed from live source, live PostgreSQL (`localhost:5433/edunova`), OpenAPI, alembic, pytest, git history |
| **Date** | 2026-08-03 |

---

## 1. Executive Summary

**Assessment is greenfield — but not in a buildable state.** Verification confirms the
ADR-028 §4/§5 classification (no runtime, no API, no legacy tables, no legacy service,
no ORM model — **B greenfield**), **and** that the entire reference model is a fictional
DDD island born in a single pre-program commit (`c5cf391`, id-008a era) that has never
been wired to anything. The island violates the **ratified tenant strategy (ADR-028 §9)
at every layer** (no `tenant_id` in entity, command, DTO, handler, repository, or table;
global unscoped `list_all`/`list_by_status`/`list_by_type`/`list_by_group`/`list_by_student`),
invents **unanchored concepts** (plain-string `program_id`/`level_id`/`group_id`/
`student_ids` with no identity link or same-tenant probe against the modernized
Program/Group BCs or `students`), declares **fabricated assessment machinery** (6 invented
assessment types — placement/unit/progress/final/certificate; a retake/placement/
certificate/graduation/promotion event family), and ships **28 of 34 declared events
never emitted anywhere** (dead code, 82% of the event surface).

Verified live: **0 assessment tables in PostgreSQL** (29 public tables, none
assessment-shaped), **0 assessment migrations** in alembic history, **0 assessment
routes** in OpenAPI (66 paths), **0 assessment permission codes** in the identity
seeds (43 codes total), **0 imports of the island outside its own tests + the dead
`app/application/__init__.py` export block**, **130 SQLite-only island tests** with
**zero tenant references and zero runtime parity**.

Per the STOP GATE, the discovery found **Tenant incompatibility**, **Invented
concepts**, and **Fictional persistence**. **STOP — ADR-034 REQUIRED.** No
implementation, no migration, no tables may be created from the unanchored island
model as-is.

> Precedent: BCMP-006 Discovery hit the identical gate for the Admission island
> (same birth commit, same defect classes) and the program adopted "B greenfield
> (DDD tables + API from island)" **only after** ADR-033 ratified the data model,
> lifecycle, and cross-BC contracts. The same is required here — the island itself
> is not the ratification.

---

## 2. Discovery Evidence Trailer (every claim below is re-run evidence)

| Evidence key | What was run | Result |
|---|---|---|
| E-1 | `find app -iname "*assessment*"` + `wc -l` | island present: **82 py files (~2,734 LOC)** — domain (73: 10 entities, 34 events, 4 exceptions, 5 policies, 1 repo contract, 11 VOs, +8 glue), application (5: 8 commands, 6 queries, 14 handlers, DTOs, +glue), infrastructure (4: table, mapper, repo, +glue) |
| E-2 | `ls app/services app/schemas app/api/v1 app/models app/repositories` | **no** legacy assessment service / schema / router / model / repository — none exist |
| E-3 | `SELECT tablename FROM pg_tables WHERE schemaname='public'` (live PG) | 29 tables; **0 assessment-shaped** (`assessments`, `assessment_results`, `skill_results`, `assessment_notes` absent) |
| E-4 | `SELECT typname FROM pg_type WHERE typtype='e'` (live PG) | enums: academicyearstatus, admissionstatus, attendancestatus, contractstatus, enrollmentstatus, gender, groupstatus, invoicestatus, paymentmethod, studentstatus — **no assessment enum** (island status is VARCHAR(20)) |
| E-5 | `grep -rn "assessment" alembic/versions/*.py` | **0 occurrences** — island tables never migrated |
| E-6 | `alembic heads` / `alembic current` | single head = `a4e8c2f9b1d6` (BCMP-006 head); real dev DB = `7b1e5d9c2a83` (untouched); nothing assessment |
| E-7 | `app.openapi()['paths']` | **66 paths, 0 assessment** |
| E-8 | `grep -n "include_router" app/main.py` | 18 lines: 17 routers mounted + 1 commented (`billing`); **none assessment** |
| E-9 | `grep -rn "application.assessment\|domains.assessment\|persistence.assessment" app/` (excl. island) | only `app/application/__init__.py` import-all block (dead export; 32 symbols; zero runtime consumer) + its own tests |
| E-10 | `grep -o '"[a-z]*\.[a-z_]*"' scripts/seed_identity_roles.py \| sort -u` | 43 permission codes (students/teachers/academic_years/programs/levels/groups/enrollments/attendance/classes/subjects/teaching/**admission**) — **0 `.assessment.*` codes** |
| E-11 | `git log --all --diff-filter=A -- backend/app/domains/assessment/…` | single code commit `c5cf391` (id-008a, PSR-PRE-001, 2026-08-02) — island born whole (86 island entries in the commit stat); no prior assessment code in any commit; only repo-hygiene/doc commits touched it since |
| E-12 | `pytest tests/domains/assessment tests/application/assessment tests/infrastructure/assessment --collect-only` | 130 tests (86 domain / 27 application / 17 infra), all pass; conftest = `sqlite:///:memory:` |
| E-13 | `grep -rn "tenant" app/domains/assessment app/application/assessment app/infrastructure/persistence/assessment tests/*/assessment*` | **0 hits** across the entire island + all 130 tests |
| E-14 | AST reference-sweep of `app/domains/assessment/events/*.py` | 34 event classes declared; **only 6 referenced outside their own definition** (Scheduled/Started/Completed/Published + StudentPassed/StudentFailed); **28 dead** (advancement, certificate×2, final×2, graduation, mid-program, placement×3, progress, promotion, results×2, retake×4, student summary, supplementary, support, test×3, triggered, unit×3) |

---

## 3. Core Matrix 1 — Schema Matrix (Production PostgreSQL vs Assessment Island)

### 3.1 Production — assessment-adjacent tables (spread across existing schemas)

| Table (live PG) | Relevant columns | Notes |
|---|---|---|
| `students` | id, school_id, student_code, …, status (enum), audit | legacy-ratified; carries the real learner identity the island's `student_id` would target |
| `programs` | id, code, name, tenant_id, version, … | modernized DDD (BCMP-004); tenant-scoped; ADR-031 vocabulary freeze explicitly **rejected fabricated `AssessmentPlan` concepts** |
| `levels` | id, program_id, code, name, tenant_id, version, … | modernized DDD (BCMP-004); tenant-scoped |
| `groups` | id, program_id, level_id, subject_id, code, name, tenant_id, version | modernized DDD (BCMP-003) |
| `enrollments` | id, school_id, student_id, program_id, level_id, current_group_id, status, tenant_id, version | modernized additive (BCMP-002/ADR-029) — the real "which group does a student sit in" anchor |

### 3.2 Island-declared tables (fictional persistence — never migrated)

`app/infrastructure/persistence/assessment/assessment_table.py` declares:

| Table | Columns | vs production |
|---|---|---|
| `assessments` | id, assessment_type, program_id (str), level_id (str), group_id (str, nullable), unit_number, status VARCHAR(20) default 'SCHEDULED', scheduled_date, version, audit | **NO** `tenant_id`/`school_id` (violates ADR-028 §9); **NO FK** to `programs`/`levels`/`groups`; status as VARCHAR, **not enum**; invented `assessment_type` |
| `assessment_results` | id, assessment_id (FK `assessments.id` CASCADE), student_id (str), overall_score Numeric(6,2), overall_grade String(2), pass_fail String(5), teacher_recommendation Text, teacher_comments Text, recorded_by, recorded_at | **NO FK to `students`**; fabricated grade/score/pass_fail vocabulary; no production analogue |
| `skill_results` | id, assessment_result_id (FK `assessment_results.id` CASCADE), skill (str), score Numeric(6,2), grade String(2), pass_fail String(5), comments | invented concept (no production skill table exists) |
| `assessment_notes` | id, assessment_id (FK `assessments.id` CASCADE), … | invented |

**Schema drift result:**
- **Invented tables**: 4 (island metadata only)
- **Missing columns** (vs ADR-028 §9 mandate): `tenant_id` on all 4; no `school_id`
- **Missing reference anchors**: program_id/level_id/group_id/student_id are plain
  String(36) columns with **no FK and no same-tenant existence probe** — identical
  defect class to the Admission island's unanchored `desired_program`/`desired_level`
  (ADR-033 §13 rejected exactly this)
- **No FK to production**: zero FK columns referencing any of the 29 public tables;
  the only FKs are internal (`results→assessments`, `skill_results→results`, `notes→assessments`)
- **Enum**: status stored as VARCHAR(20) — no enum type (invented)

---

## 4. Core Matrix 2 — Lifecycle (Legacy runtime vs DDD aggregate)

| Aspect | Legacy runtime | DDD island |
|---|---|---|
| Commands | **none** (no runtime) | 8: Create, Start, RecordResult, Complete, Publish, Reschedule, Reopen, AddNote |
| Queries | — | 6: GetById, List, ListByStatus, ListByType, ListByGroup, ListByStudent |
| States | — | 4: SCHEDULED, IN_PROGRESS, COMPLETED, PUBLISHED |
| Transitions | — | guarded by `AssessmentStatus._valid_transitions` (SCHEDULED→{IN_PROGRESS}, IN_PROGRESS→{COMPLETED,SCHEDULED}, COMPLETED→{PUBLISHED,IN_PROGRESS}, PUBLISHED=terminal) — `InvalidAssessmentStateError` on illegal |
| Events | — | 34 declared; **6 referenced** (AssessmentScheduled, AssessmentStarted, AssessmentCompleted, AssessmentPublished, StudentPassed, StudentFailed); **28 dead** (E-14) |
| Guards | — | version guard present (mapper restores `_concurrency`+`_base`; UPDATE…WHERE version — SK-005 parity, positive) |
| Types | — | 6 invented: PLACEMENT, UNIT_TEST, PROGRESS_TEST, MID_PROGRAM_REVIEW, FINAL_ASSESSMENT, CERTIFICATE_EVALUATION |

**Verification:** the entire assessment machine (placement tests, unit/progress/final
assessments, certificate evaluation, retakes, graduation/promotion approvals,
recommendations) is **invented business process with no runtime counterpart** — no
evidence the product ever ran assessment workflow. ADR-031 vocabulary freeze already
**rejected the fabricated `AssessmentPlan` concept** for the Program BC; ADR-032
(attendance) **rejected invented states**; ADR-033 trimmed the Admission island's
9-state pipeline to 2 terminal outcomes. The 4-state island machine and 6-type taxonomy
are unratified on the same basis.

---

## 5. Core Matrix 3 — API (Legacy vs DDD application layer)

| Aspect | Legacy API | DDD application |
|---|---|---|
| Routes | **none** (no router exists) | — |
| OpenAPI | 66 paths (0 assessment) | — |
| DTOs | — | AssessmentDTO family (extends aggregate; includes `version` — **no tenant/school_id**; 0 tenant refs in dtos.py) |
| Validation | — | entity-level only (status transitions); **no program/level/group/student same-tenant existence probe** (contrast: BCMP-004/005 validators return 404 for foreign references) |
| Error contracts | — | Result/Failure: NOT_FOUND, INVALID_STATE, VALIDATION, DOMAIN_ERROR — **no HTTP mapping layer** (no router to map to 400/404/409/422) |
| Permission model | — | **0 assessment permission codes in the identity seeds** (E-10); ID-008A requires permission-gated endpoints — a new codes family + grants would be needed |

**Result:** there is no API surface to drift; the reference DTO/validation/error
contracts exist only in code, unexercised by any HTTP contract, and lack the
authorization and tenant scaffolding every modernized BC required.

---

## 6. Core Matrix 4 — Data Mapping/Translation (Legacy → DDD)

There is **no legacy schema to map** — the mapper (`assessment_mapper.py`) simply
round-trips the island's invented row shape. It does restore `_concurrency` + `_base`
(SK-005 parity), but:

| Concern | Evidence |
|---|---|
| School_id ↔ tenant translation | **absent** — the row has no school_id/tenant_id at all; D-2 mapping requirements cannot be satisfied |
| Fabricated fields | assessment_type, unit_number, scheduled_date, overall_score/grade, pass_fail, teacher_recommendation/comments, skill/score/grade per skill_result — none derive from any production table |
| Missing fields | student_id (identity anchor), group_id, subject/class identity, academic_year/intake, tenant_id, school_id — all absent |

**Verdict:** coverage-less fabricated mapping, tenant-less, reference-less.

---

## 7. Core Matrix 5 — Repository (only DDD repo; no legacy counterpart)

| Property | DDD `SqlAlchemyAssessmentRepository` (only one) |
|---|---|
| Contract | `Repository[Assessment]` + `IReadRepository` |
| Tenant scoping | **absent** — `get_by_id`, `list_all`, `list_by_status`, `list_by_type`, `list_by_group`, `list_by_student` unscoped raw selects; **no `_scoped()` equivalent** |
| Unscoped-write refusal | **absent** — `add/update/remove` accept the aggregate with no tenant guard |
| Optimistic locking | ✓ version-guard (`WHERE version = _base`) → `ConflictError` (mappers restore `_version`+`_base_version`) |
| Delete rule | leaf (no children FK from other tables) — `remove` present with internal cascade of island children |
| Commit ownership | handlers own the `UnitOfWork` (`SessionUnitOfWork`); repo has **no commit** (matches ratified pattern) |
| ORM | core `select/insert/update/delete` on island metadata tables |

**Verdict:** version-guard machinery is correct and kernel discipline is ratified,
but the repository is **tenant-blind and anchored to non-existent tables**
(E-3/E-5) — the two categories every modernized sprint fixed with `_scoped()` +
additive-migration anchors.

---

## 8. Core Matrix 6 — Tenant Matrix (live verification)

| Layer | tenant_id / school_id presence | Evidence |
|---|---|---|
| Tables | **absent** (invented metadata) | assessment_table.py columns (E-3) |
| Entity/VO | **absent** — Assessment has program/level/group/student refs, no tenant | entities source |
| Commands | **absent** — 0 tenant refs in commands.py | commands.py |
| DTO/handlers | **absent** — 0 tenant refs in dtos.py / handlers.py | dtos.py, handlers.py |
| Repository | **absent** — unscoped queries | assessment_repository.py |
| Router (elsewhere) | **none exists**, so no `Depends(get_current_tenant)`/`require_permission` | — |
| Tests | **0 tenant references** in 130 | E-13 |
| Modernized BC precedent | every modernized/greenfield table gains `tenant_id` (ADR-028 §9) + repos `_scoped()` (BCMP-002…006) | ADR-028 §9 |

**Verdict:** **Tenant incompatibility — CRITICAL.** The island has the entirely
wrong shape to enter a multi-tenant production without a data-model change at
every layer (aggregate identity, commands, DTOs, mapper, table, repo, router
authorization).

---

## 9. Security/Isolation observations (Core Matrix 6 supplement)

| Concern | Finding |
|---|---|
| Cross-tenant data access | leakage by design — `list_all`/`list_by_status`/`list_by_type`/`list_by_group`/`list_by_student` return every row of every tenant; **no isolation tests exist** (E-13) |
| Authorization | no permission gates; no ownership probe (ID-008A F-4) pattern |
| Audit | created_at/updated_at only (AuditInfo) — no actor on assessment rows |

---

## 10. Core Matrix 7 — Risk Register

| # | Severity | Risk | Evidence |
|---|---|---|---|
| R-1 | **CRITICAL** | No tenant strategy — island is multi-tenant-ignorant across all layers; ADR-028 §9 mandate violated | E-3/E-13, §8 — tables, repository, commands, DTOs, tests all lack tenant |
| R-2 | **CRITICAL** | Unanchored Program/Level/Group/Student references — plain-string ids with no FK, no validation, no same-tenant existence probes; modernized BCs (BCMP-004/005) mandate same-tenant probes; ADR-031 R-7 recorded this island's `program_id` as an adjacent-island hazard | E-2, §3.2; ADR-031 §R-7 |
| R-3 | **HIGH** | Fabricated assessment machinery — 6 invented types (placement/unit/progress/final/certificate), retake/placement/certificate/graduation policies, grade/score/pass_fail/skill VO vocabulary with no production counterpart; ADR-031 rejected `AssessmentPlan` vocab | §3.2/§4, policies/, VOs |
| R-4 | **HIGH** | No authorization model — 0 assessment permission codes exist; endpoints not implementable without a new ratified permission family | E-10 |
| R-5 | **HIGH** | Lifecycle unratified — 4-state machine invented; **28 of 34 events dead** (82%); ADR-032 rejected invented states; ADR-033 trimmed an equivalent island | E-14, §4 |
| R-6 | **MEDIUM** | Fictional persistence — 4 tables never migrated; status VARCHAR(20) not an enum | E-3/E-5, §3.2 |
| R-7 | **LOW** | No runtime/API — island unexercised by any HTTP contract; D3 = SQLite-only, zero live-PG/API parity | E-7/E-8/E-12 |

---

## 11. Discovery Extensions

### D-1 ACL Matrix

ACL **NOT required** for the Assessment greenfield — consistent with ADR-028 §8
("Greenfield BCs — direct mapping, no ACL needed") and ADR-033 §11 precedent: the
island has no legacy runtime to bridge and no parallel-read phase. A defined
**cross-BC results contract** (how assessment outcomes may reference
students/groups/levels) is required instead, anchored to the modernized
students/groups/programs identity (ADR-024 ids), not plain strings.

### D2 — Writer/Consumer Matrix

| Role | Is there one? |
|---|---|
| Legacy writers | **none** (no runtime; no service) |
| DDD writers (island) | **developed, unwired** — executes SQL against the never-migrated tables; rows persist only within the island's own unit-of-work commits |
| Legacy readers | **none** |
| Parallel writers | **none** — zero conflict today (safe to keep the island untouched), but also zero runtime |
| Event consumers | **zero in-tree** — 6 emitted events published via `EventPublisher` with no subscribers; 28 declared events never even emitted |

**Verdict:** the island has zero runtime coupling (no writes, no concurrency, no live
risk), but at full deploy-risk it is **not safely implementable as-is** — R-1..R-3
sit on the critical path.

### D3 — Test Parity Matrix

| Layer | Tests (live) | Notes |
|---|---|---|
| Legacy | 0 | none exist |
| DDD domain | 86 | status machine, entity invariants, policies |
| DDD application | 27 | handler flows, error codes |
| DDD infrastructure | 17 | repo roundtrip on `sqlite:memory` |
| API | 0 | no router; **no runtime parity whatsoever** |
| Live-PG | 0 | island tables don't exist; cannot be smoke-tested |
| Tenant | 0 | no tenant tests (E-13) |

**Parity:** domain coverage is good (behavior locked to the island semantics), but
**zero parity with any deployed surface** — nothing to compare, because nothing is
deployed. Positive: all 73 island domain files pass the framework-independence
parametrization (398 files total) — kernel discipline is clean.

---

## 12. Architecture Audit (mandatory audits, consolidated)

- **Runtime audit**: app boots; OpenAPI 66 paths; **0 assessment routes**; the island
  is never imported at runtime (E-7/E-8/E-9).
- **Import audit (full)**: island imported only by `app/application/__init__.py`
  (dead export block — 32 symbols incl. 8 commands/6 queries/14 handlers; zero runtime
  consumer, same category as BCMP-006R F-1) and by its own tests — zero runtime import path.
- **Migration audit**: 0 alembic versions reference assessment; `alembic current =
  7b1e5d9c2a83`, `heads = a4e8c2f9b1d6` — assessment was never scheduled for migration.
- **Directory/runtime structure**: no `app/models/assessment*.py`, no
  `app/schemas/assessment*.py`, no `app/services/*assessment*`, no `app/api/v1/*assessment*`,
  no tests/api/business/*assessment* — **all four legacy layers missing**; the island is
  domain-application-infra only.
- **OpenAPI audit**: 66 paths (zero review), byte-stable at `597cde0`; no assessment
  schemas registered.
- **Shared Kernel audit (positive finding)**: the island correctly uses
  AggregateRoot, ConcurrencyToken/SK-005, AuditInfo/SK-A6, `UserId`, `Command`,
  `Result/Failure`, `UnitOfWork`, `Repository/IReadRepository` — the framework
  discipline matches the ratified references; it is the *domain semantics and
  tenancy* that fail, not the kernel.

---

## 13. Cross-Context Analysis (ownership / FKs / runtime responsibility / events)

| BC | Runtime dependency | FK to production | Events published → consumed | Notes |
|---|---|---|---|---|
| Program | wants `program_id` | **none** (plain string) | none | should hitch to `programs` id (same-tenant); ADR-031 R-7 recorded hazard |
| Group | wants `group_id` | **none** (plain string) | none | should hitch to `groups` id |
| Enrollment | wants `student_id` | **none** (plain string) | none | should hitch to `students` id |
| Attendance | none | none | none | — |
| Teaching | none | none | none | — |
| Workflow | none | none | none | deferred island |
| Finance | none | none | none | — |
| Admission | none | none | none | — |
| Identity | none | none | none | 0 permission codes for assessment |

**Determine:** ownership = fictional (assessment rows have no owner anchor); FK
identity = none to production; runtime responsibility = none; published events =
6 in-island (28 dead), **0 consumers anywhere**; consumed events = 0. ADR-028 §12
roadmap confirms Assessment is B greenfield, LOW risk, no ACL (E-9 of ADR-028).

---

## 14. Decision Matrix

| STOP-condition (mission §Stop) | Found? | Primary evidence | Severity |
|---|---|---|---|
| Schema incompatibility | ❌ (no production schema existed) | E-3 | — |
| **Semantic incompatibility** | ⚠️ **YES** — unanchored ids + fabricated assessment machinery (6 types, retake/placement/certificate policies) | §3/§4 (R-2/R-3) | HIGH |
| **Runtime incompatibility** | ❌ (no runtime) | E-7/E-8 | — |
| **Tenant incompatibility** | **YES** — no tenant at any layer | E-3/E-13/R-1 | CRITICAL |
| API incompatibility | ❌ (no API) — *but* 0 permission codes block any API | E-10 | HIGH (blocking) |
| **Invented concepts** | **YES** — 6-type taxonomy, fabricated grade/score/skill vocabulary, 28 dead events | R-3/R-5 | HIGH |
| **Fictional persistence** | **YES** — 4 migrate-less tables | E-3/E-5 | HIGH |

**Conclusion: the STOP GATE's conditions (Tenant incompatibility, Invented concepts,
Fictional persistence) are met. Per the mission — STOP.** The go/no-go for
*"Create tables + API"* (ADR-028 B) is therefore **NO right now**.

---

## 15. Final Status

| | |
|---|---|
| Repository untouched | ✅ READ-ONLY (no code/resize/test/migration/git change) |
| Runtime untouched | ✅ 66 paths verified identical (BCMP-006 head `a4e8c2f9b1d6` unchanged) |
| Schema untouched | ✅ 0 migration files touched; 0 tables created |
| Documentation untouched | ✅ this report is the only write (per mission) |
| Decision | **STOP — ADR-034 REQUIRED** — do NOT implement, do NOT create tables, do NOT build the API on the island as-is |

## 16. What ADR-034 must ratify (evidence-based unblocker set)

1. **Tenancy by construction** — `tenant_id` on every table at creation; all
   commands/carriers of ICurrentUser.tenant_id; repo `_scoped()`; router
   authorization (ID-008: permission-gated + ownership probe). (ADR-033 §14.1
   precedent — same remedy, same defect.)
2. **Reference identity** — `program_id`/`level_id`/`group_id`/`student_id` anchored
   to real same-tenant `programs`/`levels`/`groups`/`students` (FK identity or
   frozen-reader with 404 probes, adopted per BCMP-005 precedent); reject plain
   strings. (ADR-033 §14.2.)
3. **Assessment type vocabulary freeze** — ratify which of the 6 invented types
   (PLACEMENT/UNIT_TEST/PROGRESS_TEST/MID_PROGRAM_REVIEW/FINAL_ASSESSMENT/
   CERTIFICATE_EVALUATION) are production reality; forbid unratified terms
   (ADR-031 §9 vocabulary-freeze mechanism).
4. **Lifecycle ratification** — either adopt the 4-state machine with evidence or
   trim to a ratified minimal set; wire or remove the 28 dead events; no dead
   event may ship.
5. **Result data model** — decide whether overall_score/grade/pass_fail/skill
   results map to any production source of truth (or are new greenfield columns
   ratified with real types/enum), and whether `teacher_comments`/recommendations
   belong to Teaching or Assessment.
6. **Permission family** — ratify `assessment.*` codes + grants into the identity
   seeds (idempotent, ID-008A style).
7. **Test regime contract** — D3: API tests + live-PG smoke mandatory at
   implementation (as BCMP-002…006 did); tenant isolation tests mandatory.

**When ratified, BCMP-007 becomes "implementation":** create the assessment
tables + `assessment.*` API under tenant/permission/lifecycle contract defined by
ADR-034 — a clean B-greenfield per the roadmap. Until then: **STOP — ADR-034 REQUIRED.**
