# ADR-028 — Business Context Modernization Strategy

| | |
|---|---|
| **Status** | **APPROVED** |
| **Date** | 2026-08-02 |
| **Deciders** | Architecture Board (Platform Certification Program) |
| **Prerequisites** | ADR-021, ADR-025, ADR-026, ADR-027, ASR-001, PSR-001, ID-008A |
| **Scope** | Governance only — no implementation, no code, no migrations, no schema changes |
| **Supersedes** | BCI-001's implied single-strategy wiring premise (blocked — see `verification/BCI-001_IMPLEMENTATION_REPORT.md`) |

---

## 1. Context

PSR-001 found the certified business BCs are not on the runtime execution path, and BCI-001 verified **why**: the DDD implementation and the production database are **different models** —

- different tables (`program_aggregates` vs `programs`, `attendance_sessions` vs `learning_sessions`, `lessons` vs nothing)
- different lifecycle states (frozen `EnrollmentStatus` vs legacy `draft/paused/…`)
- different tenant model (DDD tables have **no tenant column**; legacy uses `school_id` NOT NULL)
- different references (`group_id` vs `current_group_id`; `level_code` vs `level_id`; `program_code` vs `program_id`)
- different status enums and persistence contracts (no `version` column in legacy)
- four live legacy surfaces (**students, classes, subjects, academic_years**) have **no DDD model at all**

Therefore a single "wire the existing layers" strategy is impossible. Business Context Integration requires **per-BC architecture decisions**.

## 2. Decision

**ADR-028 adopts Option D — Hybrid per-BC strategy**, executed with a **strangler-pattern migration** (parallel → validation → cut-over → removal), and authorizes **additive, non-destructive schema changes** per BC during the BCMP sprints (new BC tables; additive `tenant_id`/`version`/audit columns where required). No existing table is altered destructively; no frozen aggregate is modified without a separate ADR (ADR-021).

| Dimension | Decision |
|---|---|
| Default strategy | **DDD-first (Option B)** for BCs whose DDD persistence can own the table after an additive migration |
| Where semantics diverge | **Anti-Corruption Layer (Option C)** at the infrastructure/mapper boundary (never in the domain) |
| Unmapped legacy surfaces | **Legacy-ratified islands (Option D)** — students, classes, subjects, academic_years keep the hardened legacy stack until new domain development is separately approved |
| Migration pattern | Strangler: legacy → parallel → validation → traffic cut-over → legacy removal. **No big-bang.** |
| Tenant | `school_id` **is** `tenant_id` (same values, ADR-027 1:1) — additive `tenant_id` columns mirror `school_id`; no data translation |
| Concurrency | Additive `version INTEGER NOT NULL DEFAULT 1`; mapped to `ConcurrencyToken` at the mapper; optimistic locking active from cut-over |
| Audit | `created_at/updated_at` shared; legacy `created_by/updated_by` mapped into `AuditInfo` where present |
| Domain freeze | ADR-021 respected. Lifecycle reconciliation (e.g., `pause/resume`) is **not** performed in BCMP; those operations route through the ACL to the legacy path until a domain-extension ADR is approved |
| Program | **BCMP-001…008** (§10), one BC per sprint, each with migration, regression, cut-over, legacy removal, certification |

## 3. Option Evaluation

### Option A — Database-first (modify DDD to match production schema)
- **Pros:** no production schema risk; fast; legacy behavior unchanged.
- **Cons:** mutates certified frozen domain models (ADR-021 violation); DDD becomes a shadow of legacy semantics (status enums, denormalized refs); the certified BCs lose their design; tenant model stays legacy-centric.
- **DDD impact:** HIGH — aggregate/status/identifier rework.
- **Migration impact:** LOW (schema untouched).
- **Long-term maintainability:** LOW — architecture converges on the legacy model, contradicting ADR-026/027 and the certified BCs.
- **Verdict:** rejected as the default; applicable only to individual fields where legacy truth is authoritative (e.g., keep `school_id` as the canonical tenant column during transition).

### Option B — DDD-first (modify production schema to match DDD)
- **Pros:** production converges on the certified architecture; status/lifecycle models become consistent; tenant model aligns with ADR-027; clean long-term architecture.
- **Cons:** schema migration risk; data reconciliation required; operational impact on existing API behavior during cut-over.
- **Migration cost:** MEDIUM-HIGH per BC (additive tables/columns + data copy + FK rewiring).
- **Operational risk:** MEDIUM (mitigated by strangler + parallel run + validation gates).
- **Backward compatibility:** preserved via additive changes + ACL during transition; legacy API endpoints keep working until removal.
- **Verdict:** **adopted as the default strategy.**

### Option C — Anti-Corruption Layer (Legacy ↔ DDD)
- **Pros:** no frozen-domain changes; both models coexist; translation is explicit and testable; enables strangler.
- **Cons:** translation complexity; two code paths during transition; mapping drift risk.
- **Migration complexity:** MEDIUM.
- **Long-term evolution:** GOOD as a *transition* mechanism; POOR as a permanent state (duplication).
- **Verdict:** **adopted where lifecycle semantics diverge** (enrollment pause/resume, generic group update, attendance lesson bridging) and for all legacy reads during parallel run. The ACL lives in **infrastructure/repositories** (mapper boundary) and **application adapters** — never inside `app/domains/`.

### Option D — Hybrid (per-BC choice)
- **Pros:** each BC migrates at its own risk; greenfield BCs (admission/assessment/finance/teaching) modernize cheaply; legacy-only concepts stay stable; dependency order (lessons before attendance) is respected.
- **Cons:** heterogeneous stack during the program (documented per BC).
- **Verdict:** **adopted as the umbrella strategy** — per-BC selection in §5–§8.

## 4. Business Context Analysis

| BC | Current runtime | DDD readiness | Schema compatibility | Migration complexity | Recommended strategy |
|---|---|---|---|---|---|
| **Enrollment** | `/enrollments` (12 endpoints, legacy) | app ✅ (8 cmd/4 qry) | ⚠️ shared `enrollments` name, **incompatible columns** | MEDIUM | **B + C**: DDD-first on `enrollments` (additive `version`; status translation in ACL); `pause/resume/assign-group` via ACL to legacy until domain ADR |
| **Group** | `/groups` (5 endpoints, legacy) | app ✅ (11 cmd/3 qry) | ⚠️ shared `groups` name, incompatible; 4 DDD-only history tables | MEDIUM | **B + C**: DDD-first (additive cols + 4 new tables); generic `PUT` decomposed via ACL into `EditGroupName`/`AdjustCapacity`/`AdjustTuition` |
| **Program** | `/programs`, `/levels` (legacy) | app ✅ (8 cmd/4 qry) | ❌ `program_aggregates`/`program_levels` vs `programs`/`levels` (different names + FKs from students/classes/enrollments) | **HIGH** | **B** (DDD-first) with data copy + FK rewire; most complex BCMP |
| **Attendance** | `/sessions`, `/attendance` (legacy `learning_sessions`/`attendance_records`) | app ✅ (11 cmd/6 qry) | ❌ different tables; **lesson_id** semantics vs legacy free-text `lesson` | MEDIUM | **B + C**: DDD tables; ACL bridges `lesson_id` ↔ legacy `lesson` until Teaching (BCMP-008) lands |
| **Admission** | none (no API, no legacy tables) | app ✅ (12 cmd/3 qry) | ✅ greenfield | LOW | **B** (greenfield): create tables + API in BCMP |
| **Assessment** | none | app ✅ (8 cmd/6 qry) | ✅ greenfield | LOW | **B** (greenfield) |
| **Finance** | none (`billing.py` unmounted; legacy `financial_contracts`/`invoices`/`payments`) | app ✅ (18 cmd/5 qry) | ❌ DDD tables all new | LOW-MEDIUM | **B** (greenfield); retire legacy billing tables after zero-consumer proof |
| **Teaching** | none (teachers router = Identity provisioning, not lessons) | app ✅ (8 cmd/6 qry) | ✅ greenfield (`lessons`) | LOW | **B** (greenfield) — **dependency for BCMP-004** |
| **Workflow** | none | ❌ domain-only (no app/persistence) | n/a | HIGH (new layers) | Defer; no live surface — keep certified reference |
| **Scheduling** | none | ❌ domain-only | n/a | HIGH (new layers) | Defer; no live surface — keep certified reference |
| **Academic** | `/programs`, `/levels` via legacy | ⚠️ domain ✅, **no `application/academic`** | n/a | covered by BCMP-003 | Covered by Program BCMP |
| **students / classes / subjects / academic_years** | live legacy routers (4) | ❌ **no DDD model exists** | n/a | n/a | **Legacy-ratified islands** — remain on hardened legacy stack (ID-008A authz); new domain development requires a separate feature ADR |

## 5. Schema Compatibility Matrix

| BC | Production tables | DDD tables | Tenant col | Status values | Version col | Audit cols | Compatibility |
|---|---|---|---|---|---|---|---|
| Enrollment | `enrollments` (id, school_id, student_id, subject_id, program_id, level_id, current_group_id, status, created_at/by, updated_at/by) | `enrollments` (id, student_id, group_id, level_code, level_name, status, version, created_at, updated_at) | legacy `school_id`; DDD none | legacy 9 (lowercase) vs DDD 8 (PENDING/…) | legacy none vs DDD `version` | legacy by-cols vs DDD `AuditInfo` | **INCOMPATIBLE** — shared name; needs additive `version`, tenant mirror, ACL status translation |
| Group | `groups` (id, school_id, subject_id, program_id, level_id, code, name, branch, min/max_capacity, status, is_active, audit) | `groups` (id, name, status, program_code/name, level_code/name, capacity, tuition_amount/currency, version, audit) + 4 history tables | legacy `school_id`; DDD none | different | legacy none vs DDD `version` | legacy by-cols vs DDD | **INCOMPATIBLE** — needs additive cols + capacity mapping + 4 new tables |
| Program | `programs`, `levels` (school_id, FKs from students/classes/enrollments) | `program_aggregates`, `program_levels`, `book_packages`, `assessment_plans` | legacy `school_id`; DDD none | different | DDD `version` | DDD | **DIVERGENT** — different table names; data copy + FK rewire required |
| Attendance | `learning_sessions`, `attendance_records` (school_id, group_id, session_id) | `attendance_sessions` (lesson_id…), `attendance_entries`, `attendance_entry_history` | legacy `school_id`; DDD none | different | DDD `version` | DDD | **DIVERGENT** — different names + lesson semantics |
| Admission | none | `admission_requests`, `admission_contact_attempts`, `admission_notes` | DDD needs `tenant_id` (additive) | DDD | DDD `version` | DDD | **GREENFIELD** ✅ |
| Assessment | none | `assessments`, `assessment_results`, `skill_results`, `assessment_notes` | DDD needs `tenant_id` (additive) | DDD | DDD `version` | DDD | **GREENFIELD** ✅ |
| Finance | `financial_contracts`, `invoices`, `payments` (unmounted) | `billing_accounts`, `payment_requests`, `payments`, `refunds`, `credit_transfers`, `ledger_entries`, `cash_sessions` | DDD needs `tenant_id` (additive) | DDD | DDD `version` | DDD | **GREENFIELD** ✅ (legacy billing retired after zero-consumer proof) |
| Teaching | none | `lessons` | DDD needs `tenant_id` (additive) | DDD | DDD `version` | DDD | **GREENFIELD** ✅ |
| students / classes / subjects / academic_years | `students`, `classes`, `subjects`, `academic_years` (school_id NOT NULL) | **none** | legacy `school_id` | legacy | legacy none | legacy | **LEGACY-RATIFIED** (no DDD model) |

## 6. API Analysis (modernizing BCs)

| BC | Current API (legacy) | DDD Application | Missing in DDD | Lifecycle differences | Compatibility |
|---|---|---|---|---|---|
| Enrollment | GET/POST list+create; GET id; assign-group; transfer-group; activate; pause; resume; complete; cancel | Create, Activate, Promote, Transfer, Withdraw, Fail, Cancel, Complete + 4 queries | **pause, resume, assign-group** | legacy 9 states vs DDD 8; ACTIVE→PAUSED→ACTIVE not expressible | **PARTIAL** — ACL for 3 endpoints |
| Group | GET/POST list+create; GET/PUT/DELETE id | Create, Activate, Deactivate, Close, Cancel, EditName, AssignTeacher, AssignSchedule, AdjustTuition, AdjustCapacity, RecommendMerge + 3 queries | generic `PUT` (field-wise), `DELETE` | legacy status/is_active vs DDD lifecycle commands | **PARTIAL** — ACL decomposes PUT; DELETE → Close/Cancel mapping |
| Program | GET/POST list+create; GET/PUT/DELETE id | Create, Activate, Archive, Restore, AddLevel, RemoveLevel, AssignBookPackage, AssignAssessmentPlan + 4 queries | PUT field-wise | similar | **HIGH** — mapping + data migration |
| Attendance | POST/GET sessions; GET/POST attendance; enrollment attendance | 11 commands (create, record 4 states, publish, correct, lock, note) + 6 queries | none | lesson_id vs free-text lesson | **MEDIUM** — ACL bridge |

## 7. Migration Strategy (strangler, per BC)

1. **Additive schema sprint** (BCMP step): new BC tables + `tenant_id`/`version`/audit additive columns; zero destructive DDL.
2. **Parallel implementation**: DDD stack + ACL enabled behind feature flag; both stacks write during validation (single-writer per table during the window).
3. **Validation**: parity tests (legacy vs DDD outcomes), tenant-isolation tests, permission tests, regression suite.
4. **Traffic cut-over**: routers switch to DDD handlers (ID-008A authorization preserved — `require_permission` unchanged).
5. **Legacy removal**: zero-consumer audit per module (`app/services|models|repositories`), then deletion (TECH-002/003 pattern).
6. **Certification**: per-BC report + PSR-style re-verification.

No big-bang: a BC is cut over only when its own parity/regression gates pass.

## 8. Anti-Corruption Layer

| Question | Decision |
|---|---|
| When is an ACL required? | Where lifecycle semantics diverge (enrollment pause/resume/assign-group; generic group PUT/DELETE; attendance lesson bridge) and for all legacy reads during parallel run |
| When is direct mapping acceptable? | Greenfield BCs (admission, assessment, finance, teaching) and DDD-first tables after cut-over — no ACL needed |
| Where does translation live? | **Infrastructure**: repository/mapper boundary (status enum translation, ref translation `current_group_id→group_id`, `school_id↔tenant_id`) and **Application**: thin command adapters for legacy-only operations. **Never in `app/domains/`** (domain purity, ADR-021/025) |
| Translation artifacts | `BCMapper` (status/ref), `LegacyReadRepository` (parallel-run reads), `CommandAdapter` (pause/resume/assign-group → legacy path) — each unit-tested |

## 9. Tenant & Concurrency Strategy (ADR-027 consistency)

- **Identity of values**: `school_id` **is** `tenant_id` (ADR-027: Tenant = School, 1:1). No value translation, ever.
- **Migration rule**: every modernized/greenfield DDD table gains `tenant_id VARCHAR(36) NOT NULL` mirrored from `school_id` (additive, indexed). During transition, ACL writes `school_id` from `ICurrentUser.tenant_id`; after cut-over, `tenant_id` is the canonical column and `school_id` is dropped only when zero consumers remain.
- **Enforcement**: DDD repositories filter every query by `tenant_id` (F4 pattern from ID-008A); routers keep `get_current_tenant` + `require_permission` (no change to the authorization layer).
- **Concurrency**: additive `version INTEGER NOT NULL DEFAULT 1`; mapper maps to `ConcurrencyToken` (SK-005); optimistic locking is enforced from cut-over (legacy writers during parallel run must not bump `version` — single-writer mode per table).
- **Audit**: DDD `AuditInfo` maps `created_at/updated_at`; legacy `created_by/updated_by` fold into `AuditInfo` actors during transition.

## 10. Program Roadmap (BCMP)

Each sprint = migration + regression + cut-over + legacy removal + certification (report in `verification/`). **Every BCMP sprint is governed by the mandatory Exit Criteria in §14 — a sprint is CERTIFIED only when all thirteen criteria are satisfied (certification rule, §14).**

> **AMENDMENT A1 (2026-08-02) — BCMP-001 descope (Option Z, per BCMP-001 Discovery).**
> BCMP-001 Discovery (`verification/BCMP-001_DISCOVERY_REPORT.md`) triggered the STOP GATE: the Enrollment lifecycle/persistence models are mutually irreconcilable with the frozen domain (unfillable `subject_id`/`program_id`, 5 unmappable statuses, missing pause/resume/assign-group commands). **BCMP-001 is descoped from Enrollment.**
> - **BCMP-001 (revised) = Teaching (lessons) — greenfield, Option B** (no legacy entanglement; unlocks Attendance modernization via `lesson_id`).
> - **Enrollment is deferred** and shall be revisited only after a domain-extension ADR (**ADR-029**) approves additive changes to the frozen Enrollment aggregate.
> - Roadmap order below is renumbered accordingly; greenfield BCs (Admission/Assessment/Finance) may follow in dependency order.

| Sprint | BC | Strategy | Key work |
|---|---|---|---|
| **BCMP-001** | **Teaching (lessons)** *(revised — Amendment A1)* | B (greenfield) | `lessons` table (+`tenant_id`/`version` per §9) via additive migration; tenant-scoped repository; new lessons API with `require_permission`; OpenAPI; certification. Unlocks BCMP-004 attendance. |
| **BCMP-002** | Enrollment | B + C *(deferred — requires ADR-029 domain extension first)* | Re-run Discovery after ADR-029; additive `version`/`tenant_id`; ACL (status/pause/resume/assign-group); cut-over; legacy removal |
| **BCMP-003** | Group | B + C | `groups` additive cols + 4 history tables; ACL for generic PUT/DELETE; cut-over; remove `group_service.py`/`Group` model |
| **BCMP-004** | Attendance | B + C | `attendance_sessions`/`attendance_entries`/`history`; ACL lesson bridge to `lessons` (BCMP-001); cut-over; remove `attendance_service.py` |
| **BCMP-005** | Program | B | `program_aggregates`/`program_levels`/`book_packages`/`assessment_plans`; data copy + FK rewire (students/classes/enrollments); cut-over; remove `program_service.py`/`level_service.py` |
| **BCMP-006** | Admission | B (greenfield) | tables + API (new endpoints with `require_permission`); first release of the BC |
| **BCMP-007** | Assessment | B (greenfield) | tables + API |
| **BCMP-008** | Finance | B (greenfield) | tables + API; retire legacy `financial_contracts`/`invoices`/`payments` + `billing_*` modules after zero-consumer proof |

Deferred (no live surface, domain-only): Workflow, Scheduling — re-evaluate in a later program. Legacy-ratified (no DDD model): students, classes, subjects, academic_years — remain on the hardened legacy stack; new domain development requires a feature ADR.

## 11. Quality Gates

DDD ✅ · Clean Architecture ✅ · Repository First ✅ · CQRS ✅ · Dependency Inversion ✅ · ADR-021/025/026/027 ✅ · **No code changes** ✅ · **No schema changes** ✅ · **Governance only** ✅ (this ADR is documentation; repository untouched).

## 12. Consequences

- **Positive**: platform unblocked; BCMP sprints have a ratified strategy; tenant/concurrency/ACL rules are uniform; greenfield BCs ship cheaply; legacy surfaces remain stable and authorized.
- **Negative**: heterogeneous stack during the program (documented per BC); two writers per table during parallel windows (mitigated by single-writer mode); students/classes/subjects/academic_years remain on legacy (explicit, authorized).
- **Risks**: data reconciliation in BCMP-003 (Program FK rewire) — highest-risk sprint; mitigated by parity validation and additive DDL.

## 13. References

- `verification/BCI-001_IMPLEMENTATION_REPORT.md` (blockage evidence, column-level diffs)
- `verification/PSR-001_PLATFORM_STABILIZATION_REVIEW.md` (F-01 finding)
- ADR-021 (freeze), ADR-025 (SK), ADR-026 (Identity BC), ADR-027 (tenant strategy)
- `verification/ID-008A_CERTIFICATION_REPORT.md` (authorization/tenant hardening baseline)

## 14. BCMP Exit Criteria (mandatory governance)

A Business Context Modernization sprint SHALL NOT be considered complete until
all exit criteria below are satisfied. These criteria apply uniformly to every
BCMP sprint.

| Criterion | Requirement |
|---|---|
| Schema Compatibility | Production schema compatibility verified and documented. Any additive schema changes are migrated and validated. |
| Anti-Corruption Layer | Removed if no longer required, or explicitly justified and documented if retained. |
| Data Validation | Legacy rows and DDD rows produce equivalent business results before cut-over. Any mismatch must be documented and resolved or explicitly accepted. |
| Runtime Cut-over | All production traffic for the Business Context executes through the new Application and Infrastructure layers. |
| Legacy Removal | Legacy services, repositories, models, and endpoints have zero consumers, verified by repository-wide import audit before deletion. |
| Authorization | All endpoints enforce `require_permission`, `require_tenant`, and `ICurrentUser` according to ADR-027. |
| Tenant Isolation | Cross-tenant access is prevented and verified by automated tests. |
| Repository Compliance | Repository implementations satisfy Shared Kernel contracts, optimistic concurrency, and Unit of Work integration. |
| API Compatibility | OpenAPI is synchronized; endpoint compatibility, validation, and error mapping verified. |
| Regression | All existing regression suites pass with zero new failures. |
| Quality Gates | Ruff, mypy, compileall, configure_mappers, and Alembic verification pass. |
| Documentation | PROJECT_STATUS.yaml, HANDOFF.md, CHANGELOG.md, and the sprint implementation report are synchronized. |
| Certification | A verification report is produced with evidence, regression summary, migration matrix, and final certification decision. |

### Certification Rule

A BCMP sprint SHALL be marked **CERTIFIED** only when every exit criterion
above is satisfied.

Any unmet criterion SHALL result in one of the following outcomes:

- **CERTIFIED WITH FINDINGS** (non-blocking items only), or
- **NOT CERTIFIED** (one or more blocking items).

### Governance

These Exit Criteria are mandatory for every modernization sprint and may only
be changed through a new Architecture Decision Record (ADR).

### Operational checklist (per sprint)

Each BCMP implementation report SHALL contain a completed evidence table
against these thirteen criteria, with:

- the verification command or test suite name per criterion,
- the outcome (PASS / PASS WITH FINDING / FAIL),
- the artifact location (test file, migration, audit output, report section).

---

*ADR-028 APPROVED — Business Context Modernization Strategy. Platform Ready: BCMP Program.*
