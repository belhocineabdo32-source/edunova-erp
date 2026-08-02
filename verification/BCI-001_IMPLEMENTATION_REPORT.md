# BCI-001 — Business Context Integration: Implementation Report

| | |
|---|---|
| **Sprint** | BCI-001 — Business Context Integration (Platform Integration) |
| **Status** | **BLOCKED — VERIFICATION COMPLETE, ZERO CODE MODIFIED** |
| **Architecture Baseline** | LOCKED (ADR-021/025/026/027, ASR-001, PSR-001) |
| **Repository** | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` @ `f7161de` (clean working tree) |
| **Review date** | 2026-08-02 |
| **Verdict** | The sprint objective ("wire the existing Domain/Application/Infrastructure layers into the live platform") is **not implementable under the sprint's own constraints**. Every wiring path terminates in a schema, lifecycle, or domain-model incompatibility that the sprint forbids touching. Full evidence below. |

---

## 1. Executive Summary

BCI-001's premise is that the business BC layers "already exist" and only need wiring. **Verification against the live repository proves the premise false for the persistence dimension**: the BC infrastructure layers were written against a **parallel, divergent data model** that does not exist in the production database and is incompatible with the certified schema even where table names are shared.

Three verified blockers:

1. **B-1 (CRITICAL) — Schema divergence.** The BC persistence layers target ~25 tables absent from the production schema (`attendance_sessions`, `group_teacher_assignments`, `program_aggregates`, `lessons`, `billing_accounts`, `admission_requests`, …). Where table names ARE shared (`enrollments`, `groups`), the DDD column sets diverge from the live tables (missing tenant column, different status enums, different reference columns, missing `version`). The DDD repositories **cannot execute a single query against the live database** — verified at column level (§3). No `create_all` exists in the runtime; the DDD tables exist only in per-BC test fixtures.
2. **B-2 (CRITICAL) — Frozen lifecycle divergence.** The legacy API surface (pause/resume, DRAFT/WAITING_PLACEMENT statuses, generic group PUT) has no counterpart in the frozen domain models (EnrollmentStatus: PENDING/ACTIVE/…; GroupStatus: PLANNED/ACTIVE/…). Reconciling them requires modifying frozen BC aggregates — forbidden by ADR-021 and the sprint ("No redesign").
3. **B-3 (HIGH) — Missing domain coverage.** Four live legacy routers have **no DDD model at all**: `students`, `classes`, `subjects`, `academic_years` (the enrollment BC entity `academic_year` exists but has no application layer). They cannot be migrated without new domain development — out of the sprint's scope.
4. **B-4 (HIGH) — Missing layers / API surface.** Scheduling and Workflow are domain-only (no application, no persistence). Admission, Assessment, Teaching, Finance have full stacks but **no live API surface** — "wiring" them means shipping new endpoints (new features), not integration.

Per the sprint's own gate ("Never delete before import audit", "No schema redesign"), **no code, schema, or documentation was modified**. This report is the deliverable.

---

## 2. Migration Matrix (per BC — verified state)

| BC | Domain | Application (CQRS) | Persistence (tables) | Live API today | DDD tables in prod schema? | Wiring verdict |
|---|---|---|---|---|---|---|
| **Admission** | ✅ 5 entities | ✅ 12 cmd / 3 qry / 15 hnd | `admission_request`, `contact_attempt`, `admission_note` | none | ❌ absent | **BLOCKED** — no API surface + missing tables |
| **Assessment** | ✅ 10 entities | ✅ 8 cmd / 6 qry / 14 hnd | `assessment`, `assessment_result`, `skill_result`, `assessment_note` | none | ❌ absent | **BLOCKED** — no API surface + missing tables |
| **Attendance** | ✅ 2 entities | ✅ 11 cmd / 6 qry / 17 hnd | `attendance_sessions`, `attendance_entries`, `attendance_entry_history` | `/sessions`, `/attendance` | ❌ absent (`learning_sessions`/`attendance_records` legacy live) | **BLOCKED** — table names diverge from live schema; status model diverges |
| **Enrollment** | ✅ 3 entities | ✅ 8 cmd / 4 qry / 12 hnd | `enrollments` (shared name), `enrollment_group_assignments` | `/enrollments` (12 endpoints) | ⚠️ table exists, **columns incompatible** | **BLOCKED** — see §3 E-1 |
| **Finance** | ✅ 9 entities | ✅ 18 cmd / 5 qry / 23 hnd | `billing_accounts`, `payment_requests`, `refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions` | none (`billing.py` unmounted) | ❌ absent | **BLOCKED** — no API surface + missing tables |
| **Group** | ✅ 5 entities | ✅ 11 cmd / 3 qry / 14 hnd | `groups` (shared name) + 4 history tables | `/groups` (5 endpoints) | ⚠️ table exists, **columns incompatible** | **BLOCKED** — see §3 E-2 |
| **Program** | ✅ 4 entities (academic) | ✅ 8 cmd / 4 qry / 12 hnd | `program_aggregates`, `program_levels`, `book_packages`, `assessment_plans` | `/programs`, `/levels` | ❌ absent (legacy `programs`/`levels` live) | **BLOCKED** — DDD uses different table names |
| **Teaching** | ✅ 1 entity (lesson) | ✅ 8 cmd / 6 qry / 14 hnd | `lessons` | none (teachers router ≠ lessons) | ❌ absent | **BLOCKED** — no API surface + missing tables |
| **Workflow** | ✅ 6 entities | ❌ none | ❌ none | none | ❌ | **BLOCKED** — no application/persistence layer exists |
| **Scheduling** | ✅ 6 entities | ❌ none | ❌ none | none | ❌ | **BLOCKED** — no application/persistence layer exists |
| **Academic** | ✅ (program/level/book/plan) | ❌ `application/academic` absent | ❌ | `/programs`, `/levels` (legacy) | ❌ | **BLOCKED** — application layer absent |
| **students / classes / subjects / academic_years routers** | ❌ **no DDD model** | ❌ | ❌ | live (legacy) | n/a | **BLOCKED** — new domain development required (out of scope) |

## 3. Blockers — Evidence

### E-1. DDD `enrollments` vs live `enrollments` (same table name, incompatible shape)

| Aspect | DDD `enrollment_table` | Live schema (legacy `Enrollment`) |
|---|---|---|
| Tenant column | ❌ **none** | `school_id` (NOT NULL, FK `schools.id`) |
| Student ref | `student_id` | `student_id` ✅ |
| Group ref | `group_id` | `current_group_id` (**different name**) |
| Level ref | `level_code`/`level_name` | `level_id` (FK) |
| Subject ref | ❌ none | `subject_id` (NOT NULL) |
| Optimistic lock | `version` | ❌ **no version column** |
| Status values | `PENDING/ACTIVE/PROMOTED/TRANSFERRED/WITHDRAWN/FAILED/CANCELLED/COMPLETED` | `draft/waiting_placement/waiting_payment/active/paused/completed/cancelled/transferred/graduated` |

Consequence (verified in code): `SqlAlchemyEnrollmentRepository` issues `insert(enrollment_table).values(...)` → live INSERT fails on `school_id` NOT NULL; the mapper reads `row["group_id"]`, `row["level_code"]`, `row["level_name"]`, `row["version"]` → live SELECT fails (columns absent). **The DDD enrollment stack cannot read or write one row against the production database.**

### E-2. DDD `groups` vs live `groups`

| Aspect | DDD `group_table` | Live schema (legacy `Group`) |
|---|---|---|
| Tenant column | ❌ none | `school_id` (NOT NULL) |
| Capacity | `capacity` (single) | `min_capacity` / `max_capacity` |
| Program ref | `program_code`/`program_name` (denormalized strings) | `program_id` (FK) |
| Subject ref | ❌ none | `subject_id` (NOT NULL) |
| Optimistic lock | `version` | ❌ none |
| Status values | `PLANNED/…` | legacy enum (different values) |

Same consequence: DDD group persistence is incompatible with the live table.

### E-3. Lifecycle divergence (frozen domains)

- Legacy `/enrollments/{id}/pause` and `/resume` have **no DDD counterpart**: `EnrollmentStatus` (frozen) has no PAUSED state and `ACTIVE → ACTIVE` transitions are disallowed. Wiring these endpoints onto the DDD stack is impossible without either dropping the endpoints (API regression, violates "OpenAPI complete") or modifying a frozen aggregate (violates ADR-021).
- Legacy generic `PUT /groups/{id}` (arbitrary field update) has no DDD command equivalent; DDD commands are lifecycle-specific (activate/close/adjust capacity/assign teacher). A generic update would need either a new frozen-domain operation or a DTO-level shim that bypasses the aggregate (architecture violation).
- DDD `Enrollment.create` maps only to legacy semantics partially: `assign-group` (PENDING reassignment) has no command; `transfer-group` ↔ `TransferEnrollmentCommand` (ACTIVE-only) matches only part of the legacy flow.

### E-4. Missing domain coverage for 4 live routers

`students`, `classes`, `subjects`, `academic_years` have no entity in any BC (`grep` over all `app/domains/*/entities/`). The legacy models `Student`, `ClassModel`, `Subject`, `AcademicYear` are the only implementation. Migration requires new domain aggregates — i.e., new development, explicitly out of scope ("No redesign… layers already exist").

### E-5. No runtime table creation

`create_all` exists **only in test fixtures** (`tests/database.py`, per-BC infra conftests). Production schema = 2 alembic migrations (legacy + identity). None of the ~25 DDD tables are created or migrated anywhere at runtime.

### E-6. Zero-consumer audit (legacy removal gate)

Per the sprint's own rule ("Never delete before import audit"), a removal audit was run for every legacy service/repository/model. Result: **all 12 legacy services, 13 legacy repositories, and 15 legacy models still have live consumers** (business routers + each other). Legacy removal is therefore **not yet permitted** — zero legacy modules are currently zero-consumer. (Full audit command output retained; available on request.)

## 4. BC Coverage Matrix (what DOES exist — the good news)

| Layer | Coverage |
|---|---|
| Domain | 12 BC packages, zero cross-BC imports, Shared Kernel reuse, frozen per ADR-021 (8 BCs) |
| Application | 8 BCs with CQRS: 84 commands, 37 queries, 121 handlers, DTOs, UoW + EventPublisher |
| Persistence | 8 BCs with mapper + repository + table definitions (compatible with **test** metadata only) |
| Tests | application + infrastructure suites per BC (part of the 2,386 passing) |
| Identity | fully wired end-to-end (BCI-001 prerequisite satisfied) |
| API authorization | 100 % `require_permission` coverage on all live routers (ID-008A) |

The **application layers themselves are complete and well-built** — the failure is the persistence contract, not the CQRS code.

## 5. API Matrix (live surface — unchanged)

48 OpenAPI paths; no duplicates; no legacy endpoints (legacy auth/users removed); all routers authorization-gated. No API changes were made by this sprint (blocked before implementation).

## 6. Regression Summary

Full suite re-run at review time: **2,386 passed** (unchanged — zero modifications). Quality gates: mypy 694 ✅, ruff `app/` ✅, alembic single head ✅, OpenAPI 48 ✅.

## 7. Constraint-conflict analysis

| Sprint requirement | Conflict |
|---|---|
| "Wire BCs into the live platform" | Requires the ~25 DDD tables + tenant column on shared tables → **schema changes** |
| "No schema redesign" | Directly forbids the above |
| "OpenAPI complete / no API regression" | Legacy pause/resume, generic group PUT, students/classes/subjects/academic_years cannot be served by frozen DDD models → would force endpoint loss or frozen-domain edits (ADR-021) |
| "No runtime dependency on legacy services" | Impossible for the 4 unmigratable routers (E-4) |
| "Tenant propagation end-to-end" | DDD tables have **no tenant column** (E-1/E-2) — tenant scoping cannot be persisted without schema change |
| "No redesign" | B-3 requires new domain aggregates (design work) |

## 8. Options (for decision)

| Option | Description | Constraint impact | Effort |
|---|---|---|---|
| **A — Schema ADR + migration** | RFC to add the ~25 BC tables + tenant columns (additive, non-destructive to legacy), then wire BCs BC-by-BC | Requires relaxing "no schema redesign"; ADR-021 scope: tables are additions, frozen aggregates untouched | Large (multi-sprint) |
| **B — Ratify legacy stack (ADR)** | ADR designating `app/services|models|repositories` as the platform's business implementation; DDD BCs remain certified reference; close BCI-001 as N/A | Conflicts with "zero legacy repositories" end-state; platform becomes certifiable immediately (PSR-001 path) | Small |
| **C — Hybrid** | Option A for enrollment/group/program/attendance (highest-value shared concepts), Option B for the rest; migrate one BC per sprint with data reconciliation | Requires phased ADRs | Medium |
| **D — Status-quo freeze** | Keep legacy stack hardened (ID-008A state); defer integration until a schema/data-model reconciliation ADR is approved | None | None |

**Recommendation: Option C**, starting with an ADR that (1) authorizes additive BC persistence tables + tenant columns, (2) ratifies the legacy status model as the runtime source of truth until frozen-domain reconciliation is separately approved. Until that decision, **BCI-001 cannot proceed under its current constraints**.

## 9. Final Status

**BCI-001: BLOCKED — awaiting architectural decision (Option A/B/C/D).**

No code, schema, tests, or documentation were modified. Working tree remains clean at `f7161de`. The full verified evidence set (column-level diffs, import audits, table inventories) is documented above and reproducible with the commands in §10.

## 10. Verification commands (reproducibility)

```bash
# DDD table inventory vs prod schema
grep -rn "= Table(" backend/app/infrastructure/persistence/*/  # ~25 DDD tables
git ls-files backend/alembic/versions/                          # only 2 migrations
grep -rn "create_all" backend/app/backend                       # zero runtime create_all
# Shared-name column divergence
sed -n '1,40p' backend/app/infrastructure/persistence/enrollment/enrollment_table.py
sed -n '1,45p' backend/app/models/enrollment.py
sed -n '18,36p' backend/app/infrastructure/persistence/group/group_table.py
# Frozen BC list
sed -n '30,45p' ADR-021-Core-Domain-Freeze-Policy.md
# Zero-consumer audit baseline
grep -rln "app.services.X\|app.repositories.X\|app.models.X" backend/app --include=*.py
```
