# BCMP-010 — Phase 0 Discovery Report: Next Business Context

| | |
|---|---|
| **Program** | Business Context Modernization Program |
| **Sprint** | BCMP-010 (Phase 0 Discovery) |
| **Mode** | **READ ONLY** — no implementation, no fixes, no migrations, no commits |
| **Baseline** | BCMP-PC-002 (approved 2026-08-05; 9 certified BCs, 12 ADRs) |
| **Branch / HEAD** | `chore/tech-003-repository-hygiene` / `d80d560` |
| **Governing ADRs** | ADR-028 (Option D — hardened legacy until separate approval), ADR-036 §15 (roadmap) |
| **Date** | 2026-08-05 |

**Every statement below was verified from live evidence this session**
(live repository, live PostgreSQL, OpenAPI, Alembic, runtime, git
history, approved ADRs, certified reports, BCMP-PC-002). Implementation
reports were not used as evidence.

---

## 1. Executive Summary

The three candidate legacy surfaces from ADR-028 — **students**, **classes**,
**academic_years** — were measured end-to-end (schema, runtime, services,
models, migrations, permissions, tests, writers, readers, cross-BC
coupling). All three are **live, mounted, permission-gated CRUD surfaces**
(5 endpoints each, **including physical DELETE**) created by the **initial
schema migration** `ff5db1e83255`; all **0 rows**; none carries
`version`/`tenant_id`.

**Verdict: STOP GATE HIT / GO GATE MET — Students is the single
evidence-backed next Business Context.**

- **STOP GATE HIT**: ADR-028 Option D requires a **separate approval
  (ADR)** before any of these surfaces is modernized. No ADR exists for
  students. → **ADR-037 required** (ratification gate, BCMP-008/009
  precedent).
- **GO GATE MET**: among the three candidates, **students** uniquely
  carries the program's densest cross-BC coupling — **three certified
  FK anchors** (`enrollments` BCMP-002, `admission_requests` BCMP-006,
  `assessment_results` BCMP-007) and **two certified consumers of the
  frozen legacy `StudentRepository`** (admission + assessment reference
  validators). No other candidate has any certified consumer. Evidence
  decides: **Students > Academic Years > Classes** (see §8 Risk / §13
  Ranking).

**Recommendation**: issue **ADR-037 — Students Domain Modernization**
(governance-only; approval gate per ADR-028), then BCMP-010 implementation
per the ratified catalog. `classes` and `academic_years` remain hardened
legacy (separate future approvals, per ADR-028 Option D).

## 2. Evidence Inventory

| # | Evidence | Source |
|---|---|---|
| E-1 | `students`/`classes`/`academic_years`/`teachers` routers **mounted** in `main.py` (lines 62–66) | live repo |
| E-2 | Live OpenAPI: `/students/` GET+POST, `/students/{student_id}` GET+PUT+**DELETE**; `/classes` + `/{class_id}`; `/academic-years` + `/{academic_year_id}` — 15 methods, all with DELETE | live `app.openapi()` |
| E-3 | Runtime smoke: `/students/` **401**; `/classes`, `/academic-years` auth-gated (307 → gated route); openapi 200 | uvicorn + curl |
| E-4 | PG: `students` 15 cols / `classes` 14 cols / `academic_years` 9 cols; FKs verified (students→schools; classes→schools/programs/academic_years; academic_years→schools); indexes incl. `uq_class_code_per_school`, `uq_school_academic_year`, `ix_students_student_code` (non-unique); **0 rows in all three** | live psql |
| E-5 | Enums live: `gender` = MALE/FEMALE; `studentstatus` = ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED; `academicyearstatus` = PLANNED/ACTIVE/CLOSED/ARCHIVED | live psql |
| E-6 | Children FKs INTO candidates: `students` ← `enrollments.student_id` (BCMP-002), `admission_requests.student_id` (BCMP-006), `assessment_results.student_id` (BCMP-007); `academic_years` ← `classes.academic_year_id`; **`classes` ← none** | live psql |
| E-7 | Frozen legacy reader: `app/repositories/student_repository.py` imported by `api/v1/admission.py` + `application/admission/handlers.py` + `api/v1/assessment.py` + `application/assessment/handlers.py` + `student_service.py` | grep |
| E-8 | Single-entry services: `student_service` (113 LOC) / `class_service` (189 LOC) / `academic_year_service` (205 LOC) — each imported **only by its own router** | grep |
| E-9 | **Physical DELETE live on all three**: service `repo.delete()` + `uow.commit()`; router `DELETE /{id}` gated `*.delete` | repo read |
| E-10 | Permission families seeded: `students.*` ×3 roles (School Admin, super_admin, Teacher view/update), `classes.*` ×1, `academic_years.*` ×1 — **all 4-code incl. delete** (ratified subjects = 3 codes, delete removed — contrast) | seed script + live `identity_role_permissions` |
| E-11 | **Zero dedicated test files** for students/classes/academic_years anywhere in `tests/` | `find tests` |
| E-12 | Origin: all three created in **initial schema migration** `ff5db1e83255` (not by any BCMP migration); alembic single head `d7a1b2c3e4f5` current == head | alembic history + initial migration |
| E-13 | Writers via ORM only: `Student(...)`/`Class(...)`/`AcademicYear(...)` → `repo.add()` in the three services; **no other writers** (no raw SQL anywhere) | grep |
| E-14 | `class_service.create_class` contains **5 `print()` debug statements** in production code; `student_service`/`academic_year_service` clean | grep |
| E-15 | `teachers` table (8 cols, `user_id → users.id` FK, 0 rows) — ADR-028 §1: "teachers router = Identity provisioning, not lessons" → **Identity-owned, out of BCMP scope** (ADR-036 R-9 precedent) | ADR-028 + live PG |
| E-16 | `students.student_code` uniqueness = **service-level only** (duplicate check → `ValueError`); **no DB unique constraint** (contrast: subjects UNIQUE(school_id, code)) | PG constraints + service code |
| E-17 | `academic_years` service derives status: `is_current=True` → status ACTIVE, previous current → CLOSED (dual-flag status+is_current, ADR-030 R-5 precedent risk) | service code |
| E-18 | `classes` validates `program_id` via **legacy program repository** (cross-BC read into certified Program catalog) | class_service code |

## 3. Runtime Matrix

| Surface | Router | Endpoints (live OpenAPI) | Mounted | Auth model | DELETE |
|---|---|---|---|---|---|
| Students | `api/v1/students.py` | GET list, GET id, POST, PUT, **DELETE** | ✅ `main.py:62` | `require_permission("students.view/create/update/delete")` + tenant | ✅ physical |
| Classes | `api/v1/classes.py` | GET list, GET id, POST, PUT, **DELETE** | ✅ `main.py:66` | `classes.*` 4 codes | ✅ physical |
| Academic Years | `api/v1/academic_years.py` | GET list, GET id, POST, PUT, **DELETE** | ✅ `main.py:64` | `academic_years.*` 4 codes | ✅ physical |
| Teachers (out of scope) | `api/v1/teachers.py` | 5 endpoints | ✅ `main.py:63` | `teachers.*` 4 codes | ✅ physical — Identity provisioning (E-15) |

Runtime smoke (E-3): surfaces live, auth-gated (401/307), openapi 200.

## 4. Schema Matrix (live PG, 0 rows each)

| | students | classes | academic_years |
|---|---|---|---|
| Columns | 15 | 14 | 9 |
| Identity | `id VARCHAR(36)` PK | `id` PK | `id` PK |
| Tenant | `school_id NOT NULL` FK→schools (no tenant_id) | `school_id` FK→schools (no tenant_id) | `school_id` FK→schools (no tenant_id) |
| FKs out | → schools | → schools, programs, academic_years | → schools |
| FKs in (children) | **enrollments, admission_requests, assessment_results** | — (none) | classes |
| Uniques | — (**service-level code check only**, E-16) | `uq_class_code_per_school` | `uq_school_academic_year` |
| Indexes | pkey, school_id, student_code | pkey, school_id, program_id, academic_year_id | pkey, school_id |
| Enums | `gender` ×2, `studentstatus` ×4 | none (`is_active` boolean) | `academicyearstatus` ×4 |
| Concurrency | no `version` | no `version` | no `version` |
| Tenant column | no `tenant_id` | no `tenant_id` | no `tenant_id` |
| Audit | created_at/updated_at | + created_by/updated_by (nullable) | created_at/updated_at |

All three are **additive targets** (tenant_id backfill = school_id,
version DEFAULT 1 — ADR-027/028 P4 pattern, BCMP-008/009 precedent).

## 5. Migration Matrix

| Aspect | Evidence |
|---|---|
| Origin | all three in **initial migration** `ff5db1e83255` (E-12); zero BCMP migration touched them |
| Current head | `d7a1b2c3e4f5` (single); dev current == head (E-12) |
| Modernization shape | additive only (columns + tenant index); no tables/enums/FKs/drops — per ratified standard (no new enums needed; both enums already live) |
| Roundtrip | to be executed at implementation on throwaway PG (BCMP-009R precedent) |

## 6. Repository Matrix

| Surface | Legacy repository | Runtime readers | Writers |
|---|---|---|---|
| Students | `repositories/student_repository.py` | **2 certified consumers** (admission, assessment validators — E-7) + own service | `student_service` only (E-13) |
| Classes | `repositories/class_repository.py` | own service + **legacy program repo read** (E-18) | `class_service` only |
| Academic Years | `repositories/academic_year_repository.py` | own service | `academic_year_service` only |

No surface has a certified-writer conflict; **single-writer holds for all
three** (only the owning legacy service writes each table).

## 7. Tenant Matrix

| Surface | Tenant source | Current model | Modernization |
|---|---|---|---|
| All three | `get_current_tenant` ambient → `school_id` on every row | school-scoped via `school_id` filter in services (tenant-blind rows impossible — school_id NOT NULL) | additive `tenant_id` mirror (backfill = school_id; ADR-027) + tenant-scoped repo `_scoped()` (certified standard) |

## 8. Authorization Matrix

| Surface | Seeded family (live DB) | Delete code | Contrast (ratified standard) |
|---|---|---|---|
| Students | School Admin ×4, super_admin ×4, **Teacher view+update** (E-10) | ✅ `students.delete` | subjects: 3 codes, delete removed (ADR-036 R-1) |
| Classes | School Admin ×4 | ✅ `classes.delete` | same |
| Academic Years | School Admin ×4 | ✅ `academic_years.delete` | same |

All three expose delete permission + live physical DELETE (E-9/E-10) —
the exact R-1 pattern (delete rejected → guarded deactivation) ratified
for Finance (payment cancel) and Subjects (deactivate guard 409).

## 9. API Matrix

| Surface | OpenAPI paths | Methods | DELETE | Error shape |
|---|---|---|---|---|
| Students | 2 (`/students/`, `/students/{student_id}`) | 5 | ✅ 200 (physical) | legacy HTTPException; ValueError → 400 (identity handler) |
| Classes | 2 | 5 | ✅ | same |
| Academic Years | 2 (`/academic-years`…) | 5 | ✅ | same |

15 methods total; **all three need the ratified error map** (401/403/404/
409/422), ownership probes (ID-008A 403), no-version-exposure, school_id
mirror — as implemented for subjects.

## 10. Vocabulary Matrix (lifecycle + ratified-vocabulary risk)

| Surface | Live vocabulary (PG/service) | Freeze risk |
|---|---|---|
| Students | `student_code`, first/last_name, gender enum ×2, birth_date, email, phone, address, **guardian_name/guardian_phone**, enrollment_date, **studentstatus ×4** | guardian fields + status states must be ratified verbatim; reject invented concepts (retention, cohort, documents, etc.) |
| Classes | code, name, description, capacity, display_order, `is_active`, program/academic_year anchors | `is_active`-only lifecycle (ADR-036 R-6 precedent); capacity must be ratified (no seats/roster machinery) |
| Academic Years | name, start_date/end_date, **status ×4**, `is_current` | **dual-flag risk**: status + is_current (ADR-030 R-5 precedent); service-derived CLOSED on is_current switch (E-17) needs explicit ratification |

## 11. Lifecycle Matrix

| Surface | Lifecycle (live) | Terminal concept | Guarded-deactivation target |
|---|---|---|---|
| Students | `studentstatus` ACTIVE → SUSPENDED/GRADUATED/TRANSFERRED (stored enum; no state machine in service — legacy parity) | SUSPENDED/GRADUATED/TRANSFERRED = soft-terminal states | deactivate-guard: non-terminal enrollments/admission_requests/assessment_results → 409 (subjects R-3 pattern) |
| Classes | `is_active` boolean only | is_active=false | children guard (none exist today — classes is a leaf; guard still required for future anchors) |
| Academic Years | status enum + is_current; auto-CLOSE on switch (E-17) | CLOSED/ARCHIVED | class anchors → 409 |

## 12. Writers / Readers Matrix

| Table | Writers (live) | Certified readers | Legacy readers | Proposed ownership |
|---|---|---|---|---|
| `students` | `student_service` (only) | — | admission + assessment validators (**frozen**), enrollments FK anchor | **Students BC (single-writer)**; frozen legacy reader retained for admission/assessment (ADR-036 R-4 precedent) |
| `classes` | `class_service` (only) | — | own service (+ program probe E-18) | Classes BC (future approval) |
| `academic_years` | `academic_year_service` (only) | — | class_service (E-18 chain) | Academic Years BC (future approval) |

## 13. Cross-BC Matrix

| Relationship | Contract | Evidence |
|---|---|---|
| Enrollment → Students | BCMP-002 anchor: `enrollments.student_id` FK identity-only; no runtime probe in enrollment (E: enrollment handlers store ref only) | live PG FK + code |
| Admission → Students | BCMP-006: `admission_requests.student_id` FK + **live validation via frozen `StudentRepository`** (E-7) | code + PG |
| Assessment → Students | BCMP-007: `assessment_results.student_id` FK + **live validation via frozen `StudentRepository`** (E-7) | code + PG |
| Classes → Programs | legacy program repo probe (E-18); Program BC certified (BCMP-004) | code |
| Classes → Academic Years | FK anchor only (E-6) | PG |
| Teachers | Identity provisioning (ADR-028 §1; E-15) | ADR + PG |

**Students is the program's most-anchored legacy table: 3 certified FK
children + 2 certified runtime consumers.** Modernizing it with frozen
readers retained (R-4) touches zero certified code — identical to the
subjects contract (Enrollment/Group anchors).

## 14. Risk Register

| # | Risk | Surface | Evidence | Severity | Mitigation (ratification) |
|---|---|---|---|---|---|
| R-1 | Physical DELETE + delete permission live (certified pattern: delete rejected) | all 3 | E-9/E-10 | HIGH | ADR ratifies delete rejection → guarded deactivation (subjects R-1 precedent) |
| R-2 | `student_code` uniqueness service-level only — no DB unique (race → IntegrityError 500) | students | E-16 | HIGH | ratify dual enforcement: DB UNIQUE(school_id, student_code) + 409 (subjects invariant precedent) |
| R-3 | **3 certified FK anchors** into students — deactivation must not strand active references | students | E-6 | HIGH | deactivate-guard 409: non-terminal enrollments + admission_requests + assessment_results (subjects R-3 pattern); reactivation unrestrained |
| R-4 | 2 certified consumers read via frozen legacy reader — must stay frozen | students | E-7 | MEDIUM | retain `student_repository` + legacy probe paths read-only; zero certified-code changes (R-4) |
| R-5 | Dual-flag `status` + `is_current` on academic_years (derived CLOSED) | academic_years | E-17 | MEDIUM | explicit ratification (ADR-030 R-5 precedent); not in scope for the students ADR |
| R-6 | Debug `print()` statements in live `class_service` (production hygiene) | classes | LOW | MEDIUM→LOW | remove at that BC's implementation (not this sprint) |
| R-7 | Zero test coverage on all three surfaces (test parity gap) | all 3 | E-11 | MEDIUM | baseline arithmetic at implementation: current 2,097 + N exact; API/domain/infra suites per certified standard |
| R-8 | No version/tenant_id (stale-update + tenant-scope gap) | all 3 | E-4 | MEDIUM | additive migration (tenant_id backfill + version DEFAULT 1) |
| R-9 | `classes`/`academic_years` remain mounted legacy with DELETE after students modernizes | classes, academic_years | E-2 | LOW (accepted) | separate future approvals (ADR-028 Option D); recorded out of scope |
| R-10 | Legacy error shape (ValueError → 400, no 409/422 map) | all 3 | E-9/API matrix | MEDIUM | ratified error map at implementation (subjects precedent) |

## 15. Test Parity Matrix

| Surface | Dedicated tests today | Parity target (subjects precedent) |
|---|---|---|
| Students | **0** (E-11) | domain + application + infra + API suites; read_repository contract row; framework walk — exact-count arithmetic |
| Classes | 0 | (future BC) |
| Academic Years | 0 | (future BC) |

## 16. Boundary Matrix

| In scope (Students BC — per this discovery) | Out of scope (recorded) |
|---|---|
| `students` table (15 cols verbatim) + enums (gender, studentstatus) | `classes`, `academic_years` — separate future approvals (ADR-028 Option D) |
| Legacy router/service/schemas retirement; additive migration (tenant_id, version, tenant index) | `teachers` — Identity provisioning (ADR-028 §1; ADR-036 R-9 precedent) |
| Single-writer repo + frozen `StudentRepository` retained (admission/assessment readers) | enrollments/admission/assessment — certified consumers, zero changes |
| Permission family: 3 codes (delete removed) | `students.delete` seed row supersession (INFO-1 pattern, deployment seed re-run) |
| Guarded deactivation (status terminal semantics ratified from live enum) | any invented student concepts (retention, cohort, documents, guardian machinery beyond the 2 live columns) |

---

## 17. Decision Matrix

| Gate | Result | Justification (live evidence) |
|---|---|---|
| **STOP GATE** | **HIT** — ADR-028 Option D: separate approval required before modernizing any hardened-legacy surface | no ADR exists for students; E-12 (initial migration origin), ADR-028 text |
| **GO GATE** | **MET — Students** | single table = single BC (subjects precedent); densest cross-BC coupling (E-6: 3 certified FK children; E-7: 2 certified consumers); live runtime surface (E-1/E-2/E-3); additive shape (E-4); 0 rows (no data exercise); single writer (E-13); highest program leverage — every certified enrollment/admission/assessment record anchors on it |

**Ranking of remaining candidates (evidence-weighted):**
1. **Students** — 3 certified children + 2 certified readers (E-6/E-7)
2. **Academic Years** — 1 child (classes); lifecycle needs care (E-17)
3. **Classes** — leaf; 0 consumers (E-6); lowest priority

## 18. Recommendation

1. **Issue ADR-037 — Students Domain Modernization** (governance-only;
   approval gate per ADR-028; catalog = live `students` verbatim; R-1…R-8
   decisions per the risk register; baseline 2,097 + N; OpenAPI 85 → 87
   paths estimate — exact N measured at implementation).
2. On ADR approval: **BCMP-010 implementation** per the ratified catalog
   (additive migration, frozen readers, guarded deactivation, 3-code
   family, exact-count gates).
3. `classes` + `academic_years` remain hardened legacy — future
   discoveries (ADR-028 Option D); `teachers` recorded out of scope
   (Identity provisioning).

## 19. Success Criteria

| Criterion | State |
|---|---|
| Next BC identified by evidence, not assumption | ✅ Students (3 certified anchors + 2 certified consumers; classes/academic_years ranked below) |
| All 14 matrices produced from live evidence | ✅ (E-1…E-18) |
| STOP gate justified | ✅ ADR-028 Option D — ADR-037 required |
| GO gate justified | ✅ single table, single writer, additive shape, 0 rows, frozen-reader contract |
| READ ONLY preserved | ✅ no code/schema/migration/runtime changes; no commits; dev DB untouched (alembic `d7a1b2c3e4f5`, 0 rows) |

---

## Final Status

**BCMP-010 Phase 0 Discovery — STOP GATE HIT / GO GATE MET (Students).**

Next: **ADR-037 (Students Domain Modernization) ratification**, then
BCMP-010 implementation per the ratified catalog.
