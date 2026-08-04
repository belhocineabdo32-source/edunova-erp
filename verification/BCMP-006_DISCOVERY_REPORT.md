# BCMP-006 — Admission Business Context: Phase 0 Discovery Report

| | |
|---|---|
| **Program** | Business Context Modernization |
| **Sprint** | BCMP-006 — PHASE 0 DISCOVERY (Admission BC) |
| **Status** | **STOP GATE HIT — ADR-033 REQUIRED** (CRITICAL R-1/R-2 + HIGH R-3/R-4) |
| **Architecture baseline** | LOCKED (ADR-021, ADR-025…ADR-032) |
| **Repository** | `~/OneDrive/Desktop/EduNova/edunova-erp` @ `5515a86` (branch `chore/tech-003-repository-hygiene`) |
| **Method** | READ-ONLY · trust nothing · every claim re-executed from live source, live PostgreSQL (`localhost:5433/edunova`), OpenAPI, alembic, pytest, git history |
| **Date** | 2026-08-03 |

---

## 1. Executive Summary

**Admission is greenfield — but not in a buildable state.** Verification confirms the
ADR-028 §4/§5 classification (no runtime, no API, no legacy tables, no legacy
service, no ORM model — **B greenfield**), **and** that the entire reference model is a
fictional DDD island born in a single pre-program commit (`c5cf391`, id-008a era) that
has never been wired to anything. The island violates the **ratified tenant strategy
(ADR-028 §9) at every layer** (no `tenant_id` in entity, command, DTO, handler,
repository, or table; global unscoped `list_all`/`list_by_status`), invents
**unanchored concepts** (free-text `program_code/name` snapshots with no identity
link to the modernized Program/Level BCs; fictional `Person`/`Guardian` entities
duplicating real `students.guardian_name/guardian_phone/enrollment_date` columns),
and ends in a **dead cross-BC handoff** (`ENROLLED` + `EnrollmentRequested` → the
**DEFERRED** Enrollment BC, BCMP-001 STOP, ADR-029 pending — zero consumers, no path
into production `enrollments`).

Verified live: **0 admission tables in PostgreSQL** (29 public tables, none
admission-shaped), **0 admission migrations** in alembic history, **0 admission
routes** in OpenAPI (61 paths), **0 admission permission codes** in the identity
seeds, **0 imports of the island outside its own tests + the dead
`app/application/__init__.py` export block**, **153 SQLite-only island tests** with
**zero tenant references and zero runtime parity**.

Per the STOP GATE, the discovery found **Tenant incompatibility**, **Invented
concepts**, **Fictional persistence**, and a **Semantic incompatibility** with the
modernized Program/Level + existing student data model. **STOP — ADR-033 REQUIRED.**
No implementation, no migration, no tables may be created from the unanchored
island model as-is.

> Precedent: BCMP-001 Discovery hit the same gate for the Enrollment island
> and the program adopted "B greenfield (DDD tables + API from island)" **only after**
> the per-BC ADRs ratified the data model, lifecycle, and cross-BC contracts. The
> same is required here — the island itself is not the ratification.

---

## 2. Discovery Evidence Trailer (every claim below is re-run evidence)

| Evidence key | What was run | Result |
|---|---|---|
| E-1 | `find app -iname "*admission*"` | island present: 37 py files (~1,933 LOC) — domain (24), application (5), infra (3), + 5 __init__ glue files |
| E-2 | `ls app/services app/schemas app/api/v1 app/models app/repositories` | **no** legacy admission service / schema / router / model / repository — none exist |
| E-3 | `SELECT tablename FROM pg_tables WHERE schemaname='public'` (live PG) | 29 tables; **0 admission-shaped** (`admission_requests`, `admission_contact_attempts`, `admission_notes` absent) |
| E-4 | `SELECT typname FROM pg_type WHERE typtype='e'` (live PG) | enums: academicyearstatus, attendancestatus, contractstatus, enrollmentstatus, gender, groupstatus, invoicestatus, paymentmethod, studentstatus — **no admission enum** |
| E-5 | `grep -rn "admission" alembic/versions/*.py` | **0 occurrences** — island tables never migrated |
| E-6 | `alembic heads` / `alembic current` | single head = current = `7b1e5d9c2a83` (BCMP-005 head; nothing to do with admissions) |
| E-7 | `app.openapi()['paths']` | **61 paths, 0 admission** |
| E-8 | `grep -n "include_router" app/main.py` | 16 routers mounted + 1 commented (`billing` — legacy billing commented out); **none admission** |
| E-9 | `grep -rn "domains.admission\|application.admission\|persistence.admission" app/` (excl. island) | only `app/application/__init__.py` import-all block (dead export; zero runtime consumer) + its own tests |
| E-10 | `grep -o '"[a-z]*\.[a-z_]*"' scripts/seed_identity_roles.py \| sort -u` | 39 permission codes (students/teachers/academic_years/programs/levels/groups/enrollments/attendance/classes/subjects/teaching) — **0 `.admission.*` codes** |
| E-11 | `git log --all -- backend/app/domains/admission/` | single commit `c5cf391` (id-008a, PSR-PRE-001) — island born whole (39 entries in the commit stat); **no prior legacy admission code in any commit** |
| E-12 | `pytest tests/domains/admission tests/application/admission tests/infrastructure/admission --collect-only` | 153 tests (105 domain / 33 application / 15 infra), all pass; conftest = `sqlite:///:memory:` |
| E-13 | `grep -rn "tenant" tests/*/admission* …` | **0 hits** in all 153 island tests |
| E-14 | `grep -rn "InquiryReceived\|RecommendationGenerated" app/` | exported in `__init__` and **never emitted** — 2 of 10 events dead codes |

---

## 3. Core Matrix 1 — Schema Matrix (Production PostgreSQL vs Admission Island)

### 3.1 Production — admission-adjacent tables (spread across existing schemas)

| Table (live PG) | Relevant columns | Notes |
|---|---|---|
| `students` | id, school_id, student_code, first_name, last_name, gender (enum), birth_date, email, phone, address, **guardian_name, guardian_phone**, **enrollment_date**, status (enum), audit | legacy-ratified; carries the real "lead→student" outcome fields |
| `enrollments` | id, school_id, student_id, subject_id, program_id, level_id, current_group_id, status (enum=13), tenant_id, version, level_code, level_name | legacy + modernized additive (`tenant_id`,`version`); **Enrollment BC DEFERRED** |
| `programs` | id, code, name, tenant_id, version, … | modernized DDD (BCMP-004); tenant-scoped |
| `levels` | id, program_id, code, name, tenant_id, version, … | modernized DDD (BCMP-004); tenant-scoped |
| `groups` | id, program_id, level_id, subject_id, code, name, tenant_id, version | modernized DDD (BCMP-003) |
| `academic_years` | … | legacy-ratified |

### 3.2 Island-declared tables (fictional persistence — never migrated)

`app/infrastructure/persistence/admission/admission_table.py` declares:

| Table | Columns | vs production |
|---|---|---|
| `admission_requests` | id, person_first/last_name/email/phone, guardian_full_name/relationship/phone/email, desired_program_code/name, desired_level_code/name, preferred_schedule_days/time_slot, status, source, version, created_at, updated_at | **NO** `tenant_id` / `school_id` (violates ADR-028 §9); **NO** FK to `programs`/`levels` (snapshot-only); invented columns; **GREENFIELD-unratified** |
| `admission_contact_attempts` | id, admission_request_id (FK, CASCADE), attempted_at, result, notes, created_at | no production analogue |
| `admission_notes` | id, admission_request_id (FK, CASCADE), content (2000), created_by, created_at | invented |

**Schema drift result:**
- **Invented tables**: 3 (island metadata only)
- **Missing columns** (vs ADR-028 §9 mandate): `tenant_id` on all 3; no `school_id`
- **Missing reference anchors**: desired_program/desired_level have no id/FK to real `programs`/`levels`; person/guardian have no link to `students`/identity
- **No FK to production**: zero FK columns referencing any of the 29 public tables
- **Enum**: status stored as VARCHAR(20) `NEW/WAITING/...` — no enum type (invented)

---

## 4. Core Matrix 2 — Lifecycle (Legacy runtime vs DDD aggregate)

| Aspect | Legacy runtime | DDD island |
|---|---|---|
| Commands | **none** (no runtime) | 12 (Create, Queue, ScheduleContact, RecordContact, Confirm, Defer, Decline, Cancel, Requeue, Reschedule, RequestEnrollment, AddNote) |
| States | — | 9: NEW, WAITING, CONTACT_SCHEDULED, CONTACTED, CONFIRMED, DEFERRED, DECLINED, CANCELLED, ENROLLED |
| Transitions | — | guarded by `AdmissionStatus._valid_transitions` (NEW→{WAITING,CANCELLED}, WAITING→{CONTACT_SCHEDULED,CANCELLED}, … ENROLLED/DECLINED/CANCELLED terminal) — `InvalidAdmissionStateError` on illegal |
| Events | — | 10 declared; **8 emitted** (PreliminaryRegistrationCreated, AdmissionPipelineEntered, ParentContactScheduled, ParentContacted, RegistrationConfirmed, RegistrationDeferred, RegistrationCancelled, EnrollmentRequested); **2 dead** (InquiryReceived, RecommendationGenerated) |
| Guards | — | version guard (mapper restores `_concurrency`+`_base`, UPDATE…WHERE version) |
| Rejected transitions | — | tested (domain tests) |

**Verification:** the whole 9-state pipeline (contact scheduling / recommendation /
deferral / requeue) is **invented business process with no runtime counterpart** —
no evidence the product ever ran an admission workflow. ADR-032 precedent
(attendance) explicitly **rejected invented states/transitions** for its BC. The
terminating transition `CONFIRMED→ENROLLED` emits `EnrollmentRequested` — but the
Enrollment BC is **DEFERRED**, so the "admit" outcome has **no consumer and no
production write path**.

---

## 5. Core Matrix 3 — API (Legacy vs DDD application layer)

| Aspect | Legacy API | DDD application |
|---|---|---|
| Routes | **none** (no router exists) | — |
| OpenAPI | 61 paths (0 admission) | — |
| DTOs | — | AdmissionRequestDTO (extends aggregate; data-class, includes `version` — **no tenant/school_id**) |
| Validation | — | entity-level only (status transitions); **no program/level same-tenant existence probe** (contrast: BCMP-004/005 validators return 404 for foreign references) |
| Error contracts | — | Result/Failure: NOT_FOUND, INVALID_STATE, VALIDATION, DOMAIN_ERROR — **no HTTP mapping layer** (no router to map to 400/404/409/422) |
| Permission model | — | **0 admission permission codes in the identity seeds** (E-10); ID-008A requires permission-gated endpoints — a new codes family + grants would be needed |

**Result:** there is no API surface to drift; the reference DTO/validation/error
contracts exist only in code, unexercised by any HTTP contract, and lack the
authorization and tenant scaffolding every modernized BC required.

---

## 6. Core Matrix 4 — Data Mapping/Translation (Legacy → DDD)

There is **no legacy schema to map** — the mapper (`admission_mapper.py`, 159 LOC)
simply round-trips the island's invented row shape. It does restore
`_concurrency` + `_base` (SK-005 parity), but:

| Concern | Evidence |
|---|---|
| School_id ↔ tenant translation | **absent** — the row has no school_id/tenant_id at all; D-2 mapping requirements cannot be satisfied |
| Fabricated fields | person first/last/email/phone, guardian full_name/relationship/phone/email, desired_program_code/name, desired_level_code/name, preferred_schedule_days/time_slot, source, contact_attempts, notes — none of these derive from any production table |
| Missing fields | student_id, program_id (identity), level_id, group_id, enrollment_date, intake/academic_year, tenant_id, school_id, flags vs `students.enrollment_date` |

**Verdict:** coverage-less fabricated mapping, tenant-less, reference-less.

---

## 7. Core Matrix 5 — Repository (only DDD repo; no legacy counterpart)

| Property | DDD `SqlAlchemyAdmissionRepository` (only one) |
|---|---|
| Contract | `Repository[AdmissionRequest]` + `IReadRepository` |
| Tenant scoping | **absent** — `get_by_id`, `list_all`, `list_by_status`, `exists_by_person_email` unscoped raw selects; **no `_scoped()` equivalent** |
| Unscoped-write refusal | **absent** — `add/update/remove` accept the aggregate with no tenant guard |
| Optimistic locking | ✓ version-guard (`WHERE version = _base`) → `ConflictError` (mappers restore `_version`+`_base_version`) |
| Delete rule | leaf (no children FK from other tables) — `remove` present, no guard needed |
| Commit ownership | handlers own the `UnitOfWork` (`SessionUnitOfWork`); repo has **no commit** (matches ratified pattern) |
| ORM | core `select/insert/update/delete` on island metadata tables |

**Verdict:** version-guard machinery is correct, but the repository is
**tenant-blind and anchored to non-existent tables** (E-3/E-5) — the two categories
every modernized sprint fixed with `_scoped()` + additive-migration anchors.

---

## 8. Core Matrix 6 — Tenant Matrix (live verification)

| Layer | tenant_id / school_id presence | Evidence |
|---|---|---|
| Tables | **absent** (invented metadata) | admission_table.py columns (E-3) |
| Entity/VO | **absent** — `AdmissionRequest` has person/desired program/status/…, no tenant | admission_request.py entity source |
| Commands | **absent** — no `tenant_id` parameter in any of 12 | commands.py |
| DTO/handlers | **absent** | handlers.py |
| Repository | **absent** — unscoped queries | admission_repository.py |
| Router (elsewhere) | **none exists**, so no `Depends(get_current_tenant)`/`require_permission` | — |
| Tests | **0 tenant references** in 153 | E-13 |
| Modernized BC precedent | every modernized/greenfield table gains `tenant_id` (ADR-028 §9) + repos `_scoped()` (ADR-002 example: BCMP-002…005) | ADR-028 §9 |

**Verdict:** **Tenant incompatibility — CRITICAL.** The island has the entirely
wrong shape to enter a multi-tenant production without a data-model change at
every layer (aggregate identity, commands, DTOs, mapper, table, repo, router
authorization).

---

## 9. Security/Isolation observations (Core Matrix 6 supplement)

| Concern | Finding |
|---|---|
| Cross-tenant data access | leakage by design — `list_all`/`list_by_status` return every row of every tenant; **no isolation tests exist** (E-13) — the opposite of multi-tenant isolation |
| Authorization | no permission gates; no ownership probe (ID-008A F-4) pattern |
| Audit | created_at/updated_at only (AuditInfo) — no actor on admission rows |

---

## 10. Core Matrix 7 — Risk Register

| # | Severity | Risk | Evidence |
|---|---|---|---|
| R-1 | **CRITICAL** | No tenant strategy — island is multi-tenant-ignorant across all layers; ADR-028 §9 mandate violated | E-3/E-13, §8 — table schema, repository, commands, DTOs, tests all lack tenant |
| R-2 | **CRITICAL** | Unanchored Program/Level references — free-text snapshots with no validation; invented concepts; unverifiable against the tenant's real programs/levels | E-2, handlers (no validator), island table no FK; modernized BCs (BCMP-004/005) mandate same-tenant probes |
| R-3 | **HIGH** | Dead cross-BC handoff — `ENROLLED` + `EnrollmentRequested` has no consumer; Enrollment BC DEFERRED (BCMP-001 STOP; ADR-029 pending); no path into `enrollments` | entity ENROLLED transition; zero event consumers in-tree (E-9); Enrollment deferred per ADR-028 §12 note |
| R-4 | **HIGH** | Fictional `Person`/`Guardian` entities duplicate `students` (guardian_name/guardian_phone/enrollment_date) — no student anchoring; invented data ownership | §3.1 production columns |
| R-5 | **HIGH** | No authorization model — 0 admission permission codes exist; endpoints not implementable without a new ratified permission family | E-10 |
| R-6 | **MEDIUM** | Lifecycle unratified — 9-state pipeline (contact scheduling/recommendation) has no business evidence; ADR-032 rejected invented states; 2 of 10 events dead | entity transitions + events (E-14) |
| R-7 | **LOW** | No runtime/API — island unexercised by any HTTP contract; D3 = SQLite-only, zero live-PG/API parity | E-7/E-8/E-12 |

---

## 11. Discovery Extensions

### D-1 ACL Matrix

ACL **NOT required** for the Admission greenfield itself — consistent with ADR-028 §8 ("Greenfield BCs — direct mapping, no ACL needed"), since the island has no legacy runtime to bridge and no parallel-read phase. **Required instead** — *a defined cross-BC intake contract* into the *deferred* Enrollment BC (the island's ENROLLED outcome cannot open a legacy enrollment row while ADR-029 deferral applies). Until that contract is ratified, an ACL/adapter into legacy `enrollments` would be the only viable production path.

### D2 — Writer/Consumer Matrix

| Role | Is there one? |
|---|---|
| Legacy writers | **none** (no runtime; no service) |
| DDD writers (island) | **developed, unwired** — executes SQL against the never-migrated tables; rows persist only within the island's own unit-of-work commits |
| Legacy readers | **none** |
| Parallel writers | **none** — zero conflict today (safe to keep the island untouched), but also zero runtime |
| Event consumers | **zero in-tree** — published to `InMemoryEventPublisher`; `EnrollmentRequested` etc. no subscribers |

**Verdict:** the island has zero runtime coupling (no writes, no concurrency, no live risk), but at full deploy-risk it is **not safely implementable as-is** — R-1..R-4 sit on the critical path.

### D3 — Test Parity Matrix

| Layer | Tests (live) | Notes |
|---|---|---|
| Legacy | 0 | none exist |
| DDD domain | 105 | status machine, entity invariants (whitelisted) |
| DDD application | 33 | handler flows, error codes |
| DDD infrastructure | 15 | repo roundtrip on `sqlite:memory` |
| API | 0 | no router; **no runtime parity whatsoever** |
| Live-PG | 0 | island tables don't exist; cannot be smoke-tested |
| Tenant | 0 | no tenant tests (E-13) |

**Parity:** domain coverage is good (behavior locked to the island semantics), but
**zero parity with any deployed surface** — nothing to compare, because nothing is
deployed.

---

## 12. Architecture Audit (mandatory audits, consolidated)

- **Runtime audit**: app boots; OpenAPI 61 paths; **0 admission routes**; the island is never imported at runtime (E-7/E-8/E-9).
- **Import audit (full)**: island imported only by `app/application/__init__.py` (dead export block, same category as BCMP-004A F-2) and by its own tests — zero runtime import path.
- **Migration audit**: 0 alembic versions reference admission; `alembic current == head == 7b1e5d9c2a83` — admission was never scheduled for migration, no table was ever planned in any sequence.
- **Directory/runtime structure**: no `app/models/admission.py`, no `app/schemas/admission.py`, no `app/services/admission_service.py`, no `app/api/v1/admission.py`, no tests/api/business/admission* — **all four legacy layers missing**; the island is domain-application-infra only.
- **OpenAPI audit**: 61 paths (zero review), byte-stable vs commit `5515a86`; no admission schemas registered.
- **Shared Kernel audit (positive finding)**: the island correctly uses
  AggregateRoot, ConcurrencyToken/SK-005, AuditInfo/SK-A6, `UserId`, `Command`,
  `Result/Failure`, `UnitOfWork`, `Repository/IReadRepository` — the framework
  discipline matches the ratified references; it is the *domain semantics and
  tenancy* that fail, not the kernel.

---

## 13. Cross-Context Analysis (ownership / FKs / runtime responsibility / events)

| BC | Runtime dependency | FK to production | Events published → consumed | Notes |
|---|---|---|---|---|
| Identity | none (island) | none | none | 0 permission codes for admission |
| Enrollment | semantic (ENROLLED outcome) | none | Enrolled? **no consumer** | BC DEFERRED (ADR-002); no intake path |
| Program | wants `desired_program` | **none** (string snapshot) | none | should hitch to `programs.code` (same-tenant) |
| Class/levels | wants `desired_level` | **none** | none | same |
| Group | none | none | none | — |
| Attendance | none | none | none | — |
| Teaching | none | none | none | — |
| Workflow | none | none | none | deferred island |
| Finance | none | none | none | — |
| Assessment | none | none | none | — |

**Determine:** ownership = fictional (Person/Guardian/admission_request rows have no
owner anchor); FK identity = none to production; runtime responsibility = none;
published events = 8 in-island (2 dead), **0 consumers anywhere**; consumed events = 0.

---

## 14. Decision Matrix

| STOP-condition (mission §Stop) | Found? | Primary evidence | Severity |
|---|---|---|---|
| Schema incompatibility | ❌ (no production schema existed) | E-3 | — |
| **Semantic incompatibility** | ⚠️ **YES** — unanchored person / snapshot program-level / dead handoff | §3/§6 (R-2/R-4/R-3) | HIGH |
| **Runtime incompatibility** | ❌ (no runtime) | E-7/E-8 | — |
| **Tenant incompatibility** | **YES** — no tenant at any layer | E-3/E-13/R-1 | CRITICAL |
| API incompatibility | ❌ (no API) — *but* 0 permission codes block any API | E-10 | HIGH (blocking) |
| **Invented concepts** | **YES** — 9-state pipeline, Person/Guardian, snapshot refs, 2 dead events | R-5/R-6 | HIGH |
| **Fictional persistence** | **YES** — 3 migrate-less tables | E-3/E-5 | HIGH |

**Conclusion: the STOP GATE's conditions (Tenant incompatibility, Invented concepts,
Fictional persistence) are met. Per the mission — STOP.** The go/no-go for
*"Create tables + API"* (ADR-028 B) is therefore **NO right now**.

---

## 15. Final Status

| | |
|---|---|
| Repository untouched | ✅ READ-ONLY (no code/resize/test/migration/git change) |
| Runtime untouched | ✅ 61 paths verified identical |
| Schema untouched | ✅ 0 migration files touched; 0 tables created |
| Documentation untouched | ✅ this report is the only write (per mission) |
| Decision | **STOP — ADR-033 REQUIRED** — do NOT implement, do NOT create tables, do NOT build the API on the island as-is |

## 16. What ADR-033 must ratify (evidence-based unblocker set)

1. **Tenancy by construction** — `tenant_id` on every table at creation; all
   commands/carriers of ICurrentUser.tenant_id; repo `_scoped()`; router
   authorization (ID-008: permission-gated + ownership probe).
2. **Reference identity** — `desired_program`/`desired_level` anchored to real
   same-tenant `programs`/`levels` (FK identity or frozen-reader with 404 probes,
   adopted per BCMP-005 precedent); reject string snapshots.
3. **Intake contract** — define the cross-BC handoff into Enrollment (either wait for ADR-029, or define a legacy-intake ACL into `enrollments`), or agree an explicit "admission completes at student creation" outcome — no dead `ENROLLED` state.
4. **Student/guardian anchoring** — align Person/Guardian with `students`
   (guardian_name/phone/enrollment_date) and identity; propose a "lead →
   student" lifecycle.
5. **Permission family** — ratify `admission.*` codes + grants into the identity
   seeds (idempotent, ID-008A style).
6. **Lifecycle ratification** — either adopt the 9-state pipeline as business
   reality (documented) or trim to a ratified minimal set; remove or wire the 2
   dead events.
7. **Test regime contract** — D3: API tests + live-PG smoke mandatory at
   implementation (as BCMP-002…005 did).

**When ratified, BCMP-006 becomes "implementation":** create the 3 admission
tables + `admission.*` API under tenant/permission/lifecycle contract defined by
ADR-033 — a clean B-greenfield per the (then-amended) roadmap. Until then:
**STOP — ADR-033 REQUIRED.**