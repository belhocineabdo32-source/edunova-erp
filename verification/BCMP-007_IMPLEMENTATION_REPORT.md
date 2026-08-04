# BCMP-007 — Assessment Domain Modernization: Implementation Report

| | |
|---|---|
| **Sprint** | BCMP-007 (Assessment BC) |
| **Governance** | ADR-034 (APPROVED — FROZEN); `verification/BCMP-007_DISCOVERY_REPORT.md` |
| **Status** | **IMPLEMENTATION COMPLETE — READY FOR BCMP-007R** |
| **Branch** | `chore/tech-003-repository-hygiene` |
| **Baseline** | 2,279 passed / 0 failed (pre-retirement) |
| **Final** | **2,200 passed / 0 failed** (post-implementation) |

---

## 1. Executive Summary

BCMP-007 executed the Assessment Domain Modernization **exactly per ADR-034**:
the Assessment island (82 code files + 130 tests + 73 framework-parametrization
rows + the `read_repository` contract row + the 32-symbol application export
block) was retired and replaced by the ratified greenfield Assessment BC —
tenant-by-construction `assessments`/`assessment_results`/`assessment_notes`
tables + `assessmentstatus` enum (migration `b5f9d3e7c1a2`), the
`Assessment` aggregate / `AssessmentResult` child / `AssessmentNote` leaf
domain, a tenant-scoped version-guarded repository, 8 commands + 5 queries +
13 handlers, and a 10-endpoint permission-gated API router.

**No rejected island concept survived**: no `assessment_type`/`unit_number`
columns, no `skill_results` table, no policies, no `assessment.delete`
permission, no `ListAssessmentsByTypeQuery`, no note `category`/`author`,
no `teacher_recommendation`. Every event carries `tenant_id` +
`assessment_id` + `student_id` + `group_id` (+ `program_id`/`level_id`).

**All gates green**: pytest **2,200/0** (arithmetic exact), ruff (app clean;
tests = frozen 11-site baseline), mypy **591 files**, compileall,
configure_mappers, OpenAPI **75 paths**, alembic single head
`b5f9d3e7c1a2` + sqlite roundtrip + **live-PG roundtrip**, live-PG runtime
smoke (FK/UNIQUE/version/delete guards + tenant isolation).

---

## 2. Phase 1 — Island Retirement (ADR-034 §9)

### 2.1 Zero-consumer / import / runtime audits (executed before deletion)

| Audit | Evidence | Result |
|---|---|---|
| Zero-consumer | `grep -rln` island imports across `app/` + `scripts/` | Only consumer: `app/application/__init__.py` (dead export block) |
| Runtime wiring | `grep assessment app/main.py` | 0 — no router, no wiring |
| Island test collection | `pytest --collect-only` on the 4 island test files | 130 tests |
| Export block | `app/application/__init__.py` | 32-symbol import block + 52 `__all__` entries |

### 2.2 Deletions

- `app/domains/assessment/` (73 files) — retired wholesale
- `app/application/assessment/` (5 files) — retired wholesale
- `app/infrastructure/persistence/assessment/` (4 files) — retired wholesale
- `tests/domains/assessment` + `tests/application/assessment` +
  `tests/infrastructure/assessment` (4 files, 130 tests) — retired
- `tests/domains/shared/test_read_repository.py` — island contract row
  `("assessment", AssessmentRepository, Assessment, str)` + its imports
- `app/application/__init__.py` — 32-symbol island import block + all
  island `__all__` entries removed. Verified: `__all__` = **63** names,
  **zero dead tokens** (AST sweep), `import app.application` + `import *`
  both OK.

Git changeset shape: 55 island files deleted outright; the remaining island
files whose paths the greenfield layer reuses (e.g. `entities/assessment.py`,
the 6 ratified event files, `handlers.py`) are modified-in-place
replacements — the tree contains zero island code.

### 2.3 Baseline reconciliation (exact arithmetic)

```
2,279 (pre-retirement)
− 130  island tests
−  73  framework-independence parametrization rows (island domain files)
−   4  read_repository contract row (realized as 4 parametrized test
       cases — 4 test functions parametrize over REPOSITORY_CONTRACTS;
       ADR-034 §15's "−1" is the fixture-row semantic; the ADR itself
       delegates exact arithmetic to the G5 gate)
= 2,072 (retirement baseline — verified by full run)
+  21  framework-independence rows (new assessment domain files:
       346 domain files total, 325 pre-existing + 21)
+ 107  new tests (29 domain + 29 application + 17 infrastructure + 32 API)
= 2,200 (final — verified by full run)
```

---

## 3. Phase 2 — Greenfield Migration (ADR-034 §11)

### 3.1 Migration matrix

Migration **`b5f9d3e7c1a2_bcmp007_assessment_greenfield`**
(down_revision `a4e8c2f9b1d6` — BCMP-006 head; single head verified).

| Object | Created | Notes |
|---|---|---|
| `assessmentstatus` enum | SCHEDULED / IN_PROGRESS / COMPLETED / PUBLISHED | new type, additive; `create_type=False` (sqlite → VARCHAR) |
| `assessments` | tenant_id NOT NULL, program_id/level_id FK NOT NULL, group_id optional, status, scheduled_date DATE, version, created_at/updated_at | **no** assessment_type/unit_number columns |
| `assessment_results` | tenant_id, assessment_id FK, student_id FK, overall_score NUMERIC(6,2), overall_grade VARCHAR(2), pass_fail VARCHAR(5), teacher_comments TEXT, recorded_by/recorded_at | **no** skill columns, **no** teacher_recommendation |
| `assessment_notes` | tenant_id, assessment_id FK, content VARCHAR(2000), created_by, created_at | **no** category/author columns |
| `uq_assessment_result_per_student` | UNIQUE (assessment_id, student_id) | PostgreSQL only (sqlite cannot ALTER ADD CONSTRAINT — BCMP-006 precedent; inline on the core table) |
| 6 indexes | ix_assessments_tenant_id; ix_assessment_results_tenant_id/_assessment_id/_student_id; ix_assessment_notes_tenant_id/_assessment_id | |
| 6 FKs (PG) | program/level/group (assessments), student (results), assessment_id × 2 (results/notes, ON DELETE CASCADE) | CASCADE mirrors the island contract; the DDD layer guards deletion itself |
| **Not created** | `skill_results`; any placement/retake/certificate/progress/unit table; `assessment_type`/`unit_number` | ADR-034 §11 — no invented persistence |

### 3.2 Roundtrip evidence

- **sqlite** (throwaway file DB, full chain): upgrade → 3 tables with the
  ratified column set (assessments: id/tenant_id/program_id/level_id/
  group_id/status/scheduled_date/version/created_at/updated_at — verified
  column-by-column) → downgrade → all 3 tables + autoindex gone → re-upgrade
  → `current` = `b5f9d3e7c1a2 (head)`.
- **live PostgreSQL** (throwaway DB `bcmp007_roundtrip`, full chain):
  upgrade → 3 tables present; `assessmentstatus` enum type present; the
  exact 6 approved FKs (`fk_assessments_program_id/_level_id/_group_id`,
  `fk_assessment_results_student_id/_assessment_id`,
  `fk_assessment_notes_assessment_id`); `uq_assessment_result_per_student`
  unique; the 6 approved indexes; **no** `assessment_type`/`unit_number`
  columns → downgrade → tables gone, enum dropped → re-upgrade → head.
  Dev DB `edunova` at head `b5f9d3e7c1a2` (BCMP-007 applied the
  greenfield migration to dev: 3 assessment tables created, 0 rows —
  reconciled in BCMP-007A F-3; the original "untouched 7b1e5d9c2a83"
  claim was incorrect).

---

## 4. Phase 3 — Domain Layer (`app/domains/assessment/`, 21 files)

### 4.1 Catalog (ADR-034 §5/§7/§10)

| Artifact | Ratified content |
|---|---|
| `Assessment` aggregate | tenant_id, program_id, level_id, group_id (empty-safe), status, scheduled_date, version (P4), created/updated_at, `results` roster + `notes`; create requires ≥ 1 unique student (roster persisted as per-student result rows); **no** type/unit/skill attributes |
| `AssessmentResult` | per-student roster row; overall_score/overall_grade/pass_fail (PASS\|FAIL tokens)/teacher_comments; `record()` guards token + VARCHAR(2) parity |
| `AssessmentNote` | content ≤ 2000 (boundary allowed); ambient created_by; lifecycle-neutral — **no event** |
| `AssessmentStatus` | SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED (terminal) + IN_PROGRESS→SCHEDULED + COMPLETED→IN_PROGRESS — island machine verbatim |
| 6 events v1 | AssessmentScheduled (roster, group_id empty-safe, scheduled_date), Started, Completed (result_count), Published (pass/fail/total counts), StudentPassed/StudentFailed (grade/score) — every event carries tenant_id + assessment_id + student_id + group_id + program_id + level_id |
| Exceptions | InvalidAssessmentStateError (lifecycle → VALIDATION), InvalidAssessmentResultError (roster/result bounds), InvalidAssessmentConfigurationError (note bounds) |
| Repository ABC | add/update/remove/list_by_tenant/list_by_status/list_by_group/list_by_student — **no list_by_type** (rejected surface removed) |

Behavior verified: reschedule updates `scheduled_date` on the aggregate and
re-emits AssessmentScheduled; reopen re-emits AssessmentStarted; publish
computes pass/fail counts; record_result is blocked on PUBLISHED; version
increments on every transition.

### 4.2 Domain tests (29)

`tests/domains/assessment/test_assessment_domain.py` — lifecycle matrix
(terminal rejection, reschedule/reopen edges), roster invariants (≥ 1,
no duplicates, unknown-student rejection), 6 event payloads (tenant +
4 identifiers on every event), outcome bounds (PASS|FAIL tokens, grade
≤ 2), note bounds, tenant-by-construction, version increments, and the
absence of rejected attributes (`hasattr` probes for
assessment_type/unit_number/skills/category/author).

---

## 5. Phase 4 — Infrastructure (`app/infrastructure/persistence/assessment/`)

`SqlAlchemyAssessmentRepository` — the single aggregate repository (island
contract parity: the aggregate owns its children):

- tenant-scoped (`_scoped()`); unscoped writes refused (`ValueError`, ADR-028 §9)
- version-guarded UPDATE (`WHERE version = base` → `ConflictError` → 409)
- commit-free/rollback-free (UoW owns transactions)
- children re-synced inside the version-guarded UPDATE (delete-then-reinsert
  of results + notes in the same UoW transaction)
- delete guard: raw COUNT over results + notes → `ConflictError` → 409
  (no ratified delete command exists — PUBLISHED is terminal)
- `_load_children` on every read; zero-translation mappers restore
  `_version`/`_base_version` (P4)

### Infrastructure tests (17)

`tests/infrastructure/assessment/test_assessment_repository.py` — roundtrip
with children, version conflict, version advance, tenant isolation, unscoped
refusal, delete guards (results / notes / unreferenced-allowed), query
surface (tenant/status/group/student; **no** list_by_type via
`hasattr(AssessmentRepository, "list_by_type")` probe), commit-free
contract.

---

## 6. Phase 5 — Application Layer (`app/application/assessment/`)

### 6.1 Commands (8) / queries (5) (ADR-034 §7)

| Commands | Endpoint |
|---|---|
| CreateAssessmentCommand | POST /assessments |
| StartAssessmentCommand | POST /{id}/start |
| RecordResultCommand | POST /{id}/results |
| CompleteAssessmentCommand | POST /{id}/complete |
| PublishAssessmentCommand | POST /{id}/publish |
| RescheduleAssessmentCommand | POST /{id}/reschedule |
| ReopenAssessmentCommand | POST /{id}/reopen |
| AddAssessmentNoteCommand | POST /{id}/notes |

Queries: ListAssessmentsQuery, GetAssessmentByIdQuery,
ListAssessmentsByStatusQuery, ListAssessmentsByGroupQuery,
ListAssessmentsByStudentQuery — **ListAssessmentsByTypeQuery does not
exist** (verified by module probe).

### 6.2 Handlers + invariants (ADR-034 §5.4)

`_AssessmentReferenceValidator` (read-only frozen readers — parity 404):
program same-tenant → 404; level same-tenant → 404; level↔program pairing →
INVALID_STATE 422 (BCMP-003 precedent); group same-tenant (when present) →
404; every roster student same-tenant → 404. All handlers: tenant ownership
check (foreign → NOT_FOUND 404 — mutation parity, BCMP-006 precedent),
domain-error mapping (VALIDATION → 400), UoW commit, post-commit event
publication (no phantom events).

### 6.3 Application tests (29)

`tests/application/assessment/test_assessment_application.py` — create
reference matrix (missing program/level/group/student 404; level↔program
422; foreign-tenant refs 404; empty roster VALIDATION; roster DTO), the
lifecycle command chain with post-commit event assertions, RecordResult
(StudentPassed/StudentFailed payloads; unknown student; terminal block),
AddNote (content bound; no event), queries (tenant scope; by-status/by-
group/by-student; foreign 404), rejected-surface probe.

---

## 7. Phase 6 — API (`app/api/v1/assessment.py` + `app/schemas/assessment.py`)

### 7.1 Endpoint matrix (10; OpenAPI 66 → 75 paths / +9 unique paths)

| # | Endpoint | Permission | Notes |
|---|---|---|---|
| 1 | GET /assessments | assessment.view | list + mutually-exclusive status/group/student filters (422 on combination) |
| 2 | POST /assessments | assessment.create | 201; roster ≥ 1 (schema min_length) |
| 3 | GET /assessments/{id} | assessment.view | + ID-008A ownership probe → 403 |
| 4 | POST /{id}/start | assessment.update | |
| 5 | POST /{id}/complete | assessment.update | |
| 6 | POST /{id}/publish | **assessment.result** | results release — terminal |
| 7 | POST /{id}/reschedule | assessment.update | body: scheduled_date |
| 8 | POST /{id}/reopen | assessment.update | |
| 9 | POST /{id}/results | **assessment.grade** | 201; pass_fail pattern PASS\|FAIL |
| 10 | POST /{id}/notes | assessment.update | 201; content ≤ 2000 |

**OpenAPI reconciliation (empirical, G5):** ADR-034 §16 "66 → 76" counts
the 10 ratified **endpoints**; the realized OpenAPI spec has **75 paths**
because GET + POST share the `/assessments` path entry (9 unique new
paths). All 10 endpoints exist verbatim per the ADR's parenthetical
catalog. Documented here per the ADR's own G5 empirical-reconciliation
clause.

Error map: NOT_FOUND→404, INVALID_STATE→422, VALIDATION→400,
CONFLICT→409, ownership probe→403. Schema boundary: `school_id` mirrors
`tenant_id` (zero translation, ADR-027); version never exposed (ADR-028
P4); `assessment_type` never present.

### 7.2 Authorization matrix (permission family seeded)

`scripts/seed_identity_roles.py` — **assessment.view / assessment.create /
assessment.update / assessment.grade / assessment.result** added to
`super_admin` + `School Admin` (informational for super_admin — BR-AUTHZ-07
bypass). **assessment.delete NOT seeded** — no delete command exists
(ADR-034 §6). Seed is idempotent.

### 7.3 API tests (32)

`tests/api/business/test_assessment_api.py` — auth gates (401 on all 10),
per-permission 403 matrix (view/create/update/grade/result), CRUD
roundtrip + list filters, reference parity (missing program/level/group/
student 404; level↔program 422; foreign-tenant student 404), lifecycle
E2E (full chain to PUBLISHED; terminal rejection; reschedule/reopen),
results + notes flows (token 422, unknown student 400, content bound 422,
post-publish block 400), tenant isolation (GET 403 probe, mutation 404
parity, tenant-scoped lists).

---

## 8. Quality Gates (G1–G8)

| Gate | Command | Result |
|---|---|---|
| G1 pytest | `pytest -q` | **2,200 passed / 0 failed** (289 warnings, pre-existing) |
| G2 ruff | `ruff check app/` + `ruff check tests/` | **0 violations in app/**; tests = exactly the frozen 11-site baseline (E741×7, E402×2, F811×1, E711×1) — byte-identical to BCMP-006AR |
| G3 mypy | `mypy app` | **Success: no issues found in 591 source files** (641 − 82 island + 32 new = 591 ✓) |
| G4 compile/configure | `compileall` + `configure_mappers` | clean |
| G5 OpenAPI | `app.openapi()` | **75 paths** (66 + 9 unique new; 10 endpoints — see §7.1 reconciliation) |
| G6 Alembic | `alembic heads` + roundtrips | **single head `b5f9d3e7c1a2`**; sqlite roundtrip OK; **live-PG roundtrip OK** on throwaway DB; dev DB `edunova` at head `b5f9d3e7c1a2` (3 tables, 0 rows — F-3 reconciled in BCMP-007A) |
| G7 Live-PG smoke | repository flow on throwaway DB | aggregate add/get, FK enforcement (unanchored program rejected), UNIQUE(assessment_id, student_id) enforced, version guard → ConflictError, delete guard → ConflictError, tenant isolation — all OK |
| G8 Baseline | arithmetic + full run | **2,200 = 2,279 − 130 − 73 − 4 + 21 + 107** (exact; see §2.3) |

---

## 9. Regression Summary

- Pre-existing suite: 2,175 tests (all non-island) — **all green**.
- No changes to the Shared Kernel, legacy ORM models, identity BC, or any
  other BC (tree diff: only BCMP-007 assessment set + BCMP-006/007 docs).
- `app/application/__init__.py` `__all__` = 63 names, zero dead tokens,
  `import *` verified.
- Test-count identity across the sprint's retirement/implementation
  boundary: every run reproduced (2,072 at retirement; 2,200 final).

---

## 10. Evidence Trailer (re-executable)

```bash
# gates
cd backend
.venv/Scripts/python -m pytest -q -p no:cacheprovider          # 2,200/0
.venv/Scripts/python -m ruff check app/                        # clean
.venv/Scripts/python -m mypy app                               # 591 files
.venv/Scripts/python -m alembic heads                          # b5f9d3e7c1a2 (head)
.venv/Scripts/python -m alembic -c <temp-ini> upgrade head     # sqlite/PG roundtrip

# rejected-surface probes (must stay absent)
grep -rn "assessment_type\|unit_number\|skill_results" app/ alembic/ || true
grep -rn "assessment.delete" scripts/seed_identity_roles.py || true
```

---

## 11. Deliverables

- Migration: `backend/alembic/versions/b5f9d3e7c1a2_bcmp007_assessment_greenfield.py`
- Domain: `backend/app/domains/assessment/` (21 files)
- Infrastructure: `backend/app/infrastructure/persistence/assessment/` (4 files)
- Application: `backend/app/application/assessment/` (5 files)
- API: `backend/app/api/v1/assessment.py`, `backend/app/schemas/assessment.py`
- Seeds: `backend/scripts/seed_identity_roles.py` (5 ratified codes)
- Tests: 4 suites (107 new tests)
- Docs: `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md` (this report)
