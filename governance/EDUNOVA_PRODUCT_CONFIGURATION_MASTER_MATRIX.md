# EDUNOVA PRODUCT CONFIGURATION MASTER MATRIX

**Type:** Governance documentation (authoritative reference — documentation-only; no capability change)
**Date:** 2026-08-15
**Source-of-truth hierarchy:** (1) ratified current governance decisions → (2) Blueprint Business Decisions (BD registry) → (3) ADRs + domain specs → (4) policy catalogs / business scenarios → (5) later ratified implementation decisions → (6) implementation evidence (edunova-erp) → (7) frontend exposure evidence
**Classification vocabulary:** EXISTING · IMPLEMENTED · CONFIGURABLE · POLICY · WORKFLOW · RBAC · DEFERRED · PROPOSED · OPEN · SUPERSEDED

> Rule: every row is classified from repository evidence only. Contradictions are documented; the current ratified decision is marked explicitly. Nothing in this document creates a new business rule.

---

## 1. Core Principles (Business Rule vs Configuration vs Policy vs Invariant vs Authorization vs Workflow)

| Concept | Definition | EduNova evidence |
|---|---|---|
| BUSINESS RULE | Defines HOW the system behaves | `docs/05-business-rules.md`, BR-001…BR-056+; certified per domain |
| CONFIGURATION | Values/settings used by a rule | Group-owned operational configuration (BD-005/ADR-013); Program-owned academic structure (BD-001); policy parameters where defined |
| POLICY | Configurable business behavior/constraints | `governance/POLICY_CATALOG.md` (Group 7 · Scheduling 2 · Workflow Engine 4 · Program 2 (partial) · Enrollment 2 (partial) · Admission 1 (partial) · Finance 3 (partial) · Teaching 0 · Assessment 0 · Attendance 0) |
| DOMAIN INVARIANT | Must remain enforced by the domain; not an arbitrary setting | e.g., enrollment ACTIVE before attendance record (ADR-032 §5); enrollment↔session group match (422); unique per (enrollment, session) (409); BR-056 level-completion invariant (BD-018/ADR-020 D5) |
| AUTHORIZATION | WHO may perform an operation | Identity/RBAC (ADR-026/027; permission-gated endpoints; backend authoritative; frontend UX gating only) |
| WORKFLOW | Business process sequencing/transitions/conditions/actions | Workflow Engine (BD-012…014, ADR-015/016, WORKFLOW_ENGINE_SPEC/DECISIONS D1–D10); **erp implementation: domain entities only, not wired (no application layer, no API)** |

---

## 2. Confirmed Decisions (repository-supported; historical preserved; superseding marked)

| # | Decision | Source | Status |
|---|---|---|---|
| 1 | Program is the top academic container; Levels belong to Programs | BD-001 / ADR-001 / BR-021 | EXISTING · IMPLEMENTED |
| 2 | Program owns **one or more** Levels (BR-061 — certified PASS; `Program.levels` + `add_level()` enforces) | PROGRAM_CERTIFICATION.md; erp `programs`/`levels` | EXISTING · IMPLEMENTED — *note: "zero or more Levels" is NOT supported by the repository; documented as a contradiction with the act's suggested wording (see §4)* |
| 3 | Every Level has a mandatory Book Package; book links at Level, not Program | BD-002/BD-003 / ADR-002 / BR-003 | EXISTING (blueprint) · **NOT IMPLEMENTED in erp** (`level.py` explicitly: "no book/assessment embedding"; no book tables) |
| 4 | Group is the Operational Aggregate Root (teacher, schedule, price, capacity, assessment-trigger config, position) | BD-005 / ADR-013 / GROUP_AGGREGATE_SPEC | EXISTING · PARTIAL (erp group has capacity/status; **no price field** — R-7 recorded) |
| 5 | Scheduling is a separate Bounded Context; sessions/operations Scheduling-owned | BD-006/007/008 / ADR-014 | EXISTING · PARTIAL (erp `domains/scheduling` exists; the operational `/sessions` API is Attendance-owned per ADR-032 — `learning_sessions` is the attendance anchor; no scheduling API) |
| 6 | **Group owns operational pricing; Finance reads prices, never sets them** (BR-FIN-035) | FINANCE_BOUNDARY_REVIEW.md (rows 112–113, 141–142); GROUP_AGGREGATE_SPEC §Pricing | EXISTING (design) · **NOT IMPLEMENTED** (erp: no group price column; no GroupPriceSet producer — ADR-035 §R-7 "future adjacent work"; ADR-030 R-7 excluded from Group BC) |
| 7 | Group price changes are not retroactive; PriceSnapshot deferred | BD-009 / ADR-020 C8 / BD-026 / ADR-020 D6 | DEFERRED (approved, deferred) |
| 8 | Enrollment and Finance are separate BCs; enrollment exists before payment | BD-011 / ADR-010 / BR-019 | EXISTING · IMPLEMENTED |
| 9 | Admission domain replaces "Reception" (terminology) | BD-010 / ADR-007 | EXISTING · IMPLEMENTED (erp `admission-requests`) |
| 10 | Multi-program registration (a student may register for multiple programs) | BD-028 | EXISTING · IMPLEMENTED via per-subject enrollments (erp enrollment carries subject_id; no uniqueness blocking multiple subjects) |
| 11 | Workflow Engine as shared kernel; domains own step handlers; workflows versioned | BD-012/013/014 / ADR-015/016 / WORKFLOW_ENGINE_DECISIONS | EXISTING (blueprint) · erp: WorkflowDefinition/WorkflowVersion/Execution/Step entities exist; **no application layer, no API — NOT operational** |
| 12 | Teaching never defines workflow sequencing; progress at Group+Student level; level completion is a cross-domain invariant | BD-016/017/018 / ADR-020 D2/D5 | EXISTING · PARTIAL (erp teaching has lessons lifecycle; no workflow wiring; level completion not implemented) |
| 13 | Assessments configurable by curriculum; four-way split; trigger config belongs to Group | BD-019/020/021 / ADR-004 / ADR-020 C10 | EXISTING · PARTIAL (erp assessment is a single ratifiable SCHEDULED→…→PUBLISHED catalog; assessment *types* and Group trigger config REJECTED in ADR-034 — vocabulary freeze) |
| 14 | Cash payment was the only method (BD-025) | BD-025 / BR-007 | **SUPERSEDED** by ADR-035 ratified `paymentmethod` enum: CASH · CHEQUE · CARD · BANK_TRANSFER · ONLINE · WALLET (all 6 ratified; live enum) |
| 15 | **Attendance current operational actor = Reception/Admission staff; Teacher = view only (no attendance.record)** | Later ratified governance decision (2026-08-15; verification/ATTENDANCE_ACTOR_GOVERNANCE_DECISION.md) | **CURRENT OPERATIONAL TRUTH** — supersedes BD-023/ADR-021's "Teacher records primarily" (see §9) |
| 16 | RBAC is runtime-customizable via the existing Identity mechanism (custom roles via POST /api/v1/roles + tenant-scoped assignments) | erp identity API (roles router); ATTENDANCE_ACTOR_RBAC_RECEPTION_REPORT.md §F | EXISTING · IMPLEMENTED |
| 17 | Configuration must not silently mutate historical transactions (no retroactive price changes; snapshots deferred) | BD-009 / ADR-020 C8/D6 | EXISTING (design) · deferred |
| 18 | Student may be absent/justified-absence rules (BR-006; "justified" undefined) | BD-024 / BR-006 | EXISTING (underspecified) · NOT IMPLEMENTED in erp (single-status attendance records; no absence-classification policy) |
| 19 | Effective dating: no attendance/admission/assessment policy requires effective dating (evaluated at runtime) | ADMISSION_ARCHITECTURE_REVIEW §Policy; ASSESSMENT_ARCHITECTURE_REVIEW §4 | EXISTING (certified) — finance PriceSnapshot is the only deferred dating concern |
| 20 | **ADR-044 RATIFIED (2026-08-15, architecture direction only):** EduNova is a configurable school management platform — academic structure configurable at the tenant/school level through explicitly authorized surfaces; domain invariants/policies/workflows/RBAC remain authoritative (NOT everything is configurable). Curriculum / Scope / Publisher Source Book / School Operational Book Product / Book Package / Assessment Configuration = **RATIFIED ARCHITECTURAL DIRECTION — implementation gaps remain** (no capability implemented by ratification). MAS 1–12 + Family & Friends + Beehive + Édito = **ratified as school-specific configuration profiles only** (never universal). Level code/name/display_order remain the ratified existing configurable surface. | ADR-044 + pre-ratification review | RATIFIED DIRECTION (implementation PROPOSED/OPEN/BACKEND_MISSING per row) |

---

## 3. Confirmed Configurable Concepts

| Concept | Owner | Configurable? | Evidence | erp status |
|---|---|---|---|---|
| Group teacher assignment | Group | CONFIGURABLE (design) | GROUP_AGGREGATE_SPEC §Teacher Assignment | NOT IMPLEMENTED (erp group has no teacher field; lessons carry teacher_id/name) |
| Group schedule | Group | CONFIGURABLE (design) | GROUP_AGGREGATE_SPEC §Schedule | NOT IMPLEMENTED (scheduling deferred; sessions ad-hoc) |
| Group monthly tuition price | Group | CONFIGURABLE (design) | GROUP_AGGREGATE_SPEC §Pricing | NOT IMPLEMENTED (no price column) |
| Group book price | Group | CONFIGURABLE (design) | GROUP_AGGREGATE_SPEC §Book pricing | NOT IMPLEMENTED (no books) |
| Group capacity | Group | CONFIGURABLE | erp `groups.min_capacity/max_capacity` | IMPLEMENTED (form + validation; group form enforces min≤max) |
| Assessment trigger configuration | Group | CONFIGURABLE (design) | BD-021 / ADR-020 C10 | NOT IMPLEMENTED (rejected vocabulary in ADR-034) |
| Placement tests per Program | Admission/Program | CONFIGURABLE (design) | BD-029 / BR-002 | NOT IMPLEMENTED in erp (no placement-test surface) |
| Payment method | Finance | CONFIGURABLE (enum) | ADR-035 `paymentmethod` | IMPLEMENTED (6 methods) |
| Currency (contract) | Finance | CONFIGURABLE (default DZD, ≤10 chars) | erp `ContractCreate.currency` | IMPLEMENTED |
| Discount / registration fee (contract) | Finance | CONFIGURABLE (default 0) | erp `ContractCreate` | IMPLEMENTED |
| Refund reason / idempotency key / return method | Finance | CONFIGURABLE (fields) | erp `RefundCreate` (ADR-040) | IMPLEMENTED |
| Late/absence thresholds | Attendance | NOT defined | POLICY_CATALOG: Attendance = 0 policies | OPEN |
| Teacher hourly rate / compensation | HR/Personnel (future) | PROPOSED/DEFERRED | "No payroll" (ADMISSION/FINANCE boundary reviews); TEACHING_BUSINESS_DISCOVERY: payroll → HR/Personnel BC (future) | NOT IMPLEMENTED — **payroll is NOT implemented** |

---

## 4. Program / Level / Book Rule (authoritative distinction)

- **Repository-supported rule:** *Program owns one or more Levels* — BR-061, certified PASS (PROGRAM_CERTIFICATION), implemented (`programs` table + separate `levels` aggregate; `add_level()` enforces).
- **Not supported:** "Program may contain zero or more Levels" is NOT supported by the repository evidence (BR-061 is the certified invariant). Marked: **contradiction with suggested wording — repository truth is "one or more".**
- **Level → Book Package:** links are at Level (BD-003, ADR-002) — EXISTING in the Blueprint; **NOT IMPLEMENTED** in erp (no book tables/entities; `level.py` explicitly documents "no book/assessment embedding").
- **Mathematics / Cooking / Pastry:** NOT found in any authoritative project document (docs/governance/adr/knowledge grep: zero hits). Classified **OPEN** (conversation memory only; not promoted to governance truth).

---

## 5. Pricing Rule (Group owns; Finance consumes)

- **Group owns operational pricing/configuration** (BD-005, GROUP_AGGREGATE_SPEC §Pricing; FINANCE_BOUNDARY_REVIEW: "Group configuration | Group BC | Finance reads prices, never sets them" — BR-FIN-035 explicitly forbids Finance setting prices).
- **Finance consumes pricing for financial transactions** (invoice creation reads Group price as a parameter; `GroupPriceSet` event → future invoices use the new price — FINANCE_BOUNDARY_REVIEW rows 141–142).
- **Not implemented:** erp has NO group price field and NO GroupPriceSet producer (ADR-030 R-7; ADR-035 §R-7 — "finance GroupPriceSet remains future adjacent work"). Contract amounts (base/discount/fee) are entered at contract creation; no price snapshot exists.
- **Effective dating / history:** BD-009 — price changes are not retroactive; existing invoices not retroactively modified; **PriceSnapshot deferred** (BD-026 / ADR-020 D6).
- **Do NOT claim:** that Finance owns Group pricing, or that a PriceSnapshot capability exists today.

---

## 6. A–N Matrix Sections

### A. PRODUCT / ACADEMIC STRUCTURE

| Concept | Source of Truth | Owner | Config.? | Policy? | Workflow? | RBAC? | Backend capability (erp) | Frontend exposure | Status | UX gap |
|---|---|---|---|---|---|---|---|---|---|---|
| Program | BD-001/ADR-001/BR-021; erp `programs` | Program | structural | — | — | programs.view/create/update/delete | IMPLEMENTED (CRUD) | IMPLEMENTED (selectors + list) | EXISTING/IMPLEMENTED | none material |
| Level | BD-001/ADR-001; erp `levels` | Program | structural | — | — | levels.* | IMPLEMENTED (CRUD) | IMPLEMENTED (selectors) | EXISTING/IMPLEMENTED | — |
| Unit | BD-004 (UnitDefinition vs UnitProgress) | Program/Group/Teaching | — | — | — | — | NOT IMPLEMENTED (no UnitDefinition entity; lessons carry unit_number free-text) | none | EXISTING (blueprint)/DEFERRED | unit structure absent |
| Lesson Definition | BD-004 (LessonDefinition) | Program | — | — | — | — | NOT IMPLEMENTED as Program structure (erp lessons are operational, teaching-owned) | lessons list/detail/form | EXISTING (blueprint)/PARTIAL | — |
| Subject | ADR-036; erp `subjects` | Subjects BC | structural | — | — | subjects.* | IMPLEMENTED | IMPLEMENTED (selectors) | EXISTING/IMPLEMENTED | — |
| Academic Year | ADR-038; erp `academic-years` | Academic Year BC | structural | — | — | academic_years.* | IMPLEMENTED | IMPLEMENTED | EXISTING/IMPLEMENTED | — |
| Class | ADR-039; erp `classes` | Classes BC | structural | — | — | classes.* | IMPLEMENTED | IMPLEMENTED | EXISTING/IMPLEMENTED | — |
| Group | BD-005/ADR-013/ADR-030; erp `groups` | Group | capacity/status configurable; price NOT implemented | GroupCreationPolicy, EnrollmentCapacityPolicy, PriceModificationPolicy (blueprint) | group status transitions (ADR-030 matrix) | groups.view/create/update/delete | IMPLEMENTED (CRUD + lifecycle) | IMPLEMENTED | EXISTING/IMPLEMENTED | pricing absent; students shown as ids |

### B. MATERIALS

| Concept | Source | Owner | Status | Frontend | Notes |
|---|---|---|---|---|---|
| Book Package | BD-002/003/ADR-002 | Program (definition) | EXISTING (blueprint) · NOT IMPLEMENTED | none | no book tables |
| Book / book pricing / material pricing | GROUP_AGGREGATE_SPEC (group book price) | Group (runtime) | DEFERRED/OPEN | none | no implementation |
| Book purchase | — | — | OPEN | none | no evidence |
| Level transition → new book package | ADR-002 (books per level) | Program | EXISTING (blueprint) · NOT IMPLEMENTED | none | level completion itself deferred |

### C. ADMISSION

| Concept | Source | Owner | Status | erp surface | Frontend | Notes |
|---|---|---|---|---|---|---|
| Prospect/Inquiry | ADR-007/BD-010; ADMISSION_PIPELINE | Admission | EXISTING (blueprint) · NOT IMPLEMENTED in erp | erp admission = registration requests only (NEW→ENROLLED/CANCELLED) | Admissions list/form/detail | blueprint pipeline states (WAITING/CONTACT_SCHEDULED/CONTACTED/CONFIRMED/DEFERRED/DECLINED) absent in erp |
| Placement Test | BD-029/BR-002 | Admission/Program | EXISTING (blueprint) · NOT IMPLEMENTED | none | none | scenario Prospect→Placement Test→A1/A2/B1/B2/C1→Registration preserved in blueprint; not operational |
| Suggested Level / Group | ADR-007 | Admission | EXISTING (blueprint) · NOT IMPLEMENTED | none | none | — |
| Registration / Admission Decision / Waiting List / Admission Workflow | ADR-007; ADMISSION_STATE_MACHINE; BD-012 (workflow) | Admission / Workflow Engine | EXISTING (blueprint) · PARTIAL (erp registration + cancel/enroll; workflow engine not wired) | admission-requests + cancel/enroll/notes | IMPLEMENTED (6 endpoints) | workflow sequencing deferred |

### D. STUDENT / ENROLLMENT

| Concept | Source | Status | erp surface | Frontend | Notes |
|---|---|---|---|---|---|
| Student | ADR-037 | IMPLEMENTED | students CRUD (no delete; deactivation lifecycle) | IMPLEMENTED | — |
| Enrollment lifecycle (11 states) | ADR-029 §7.2 | IMPLEMENTED | activate/pause/resume/promote/withdraw/fail/complete/cancel | IMPLEMENTED (row actions) | assign-group/transfer-group endpoints exist, UI absent |
| Group assignment / transfer | ADR-029 (assign/transfer-group endpoints) | IMPLEMENTED (backend) | POST /enrollments/{id}/assign-group, /transfer-group | NOT EXPOSED | P2 UX gap (audit) |
| Multi-program registration | BD-028 | IMPLEMENTED | per-subject enrollments | IMPLEMENTED (enrollment form) | — |
| Repeat | — | OPEN | — | — | no evidence |

### E. GROUP / OPERATIONS

| Concept | Source | Status | erp | Frontend | Notes |
|---|---|---|---|---|---|
| Group pricing | BD-005/BR-FIN-035 | EXISTING (design) · NOT IMPLEMENTED | no price column | none | R-7 future |
| Group capacity | GROUP_AGGREGATE_SPEC | IMPLEMENTED | min/max_capacity + validation | form | — |
| Teacher assignment | GROUP_AGGREGATE_SPEC | NOT IMPLEMENTED (group-level) | lessons carry teacher; group has none | lesson teacher selector | design vs erp gap |
| Schedule | BD-006/ADR-014 | NOT IMPLEMENTED (scheduling BC not wired) | ad-hoc /sessions (attendance BC) | session form | — |
| Assessment configuration | BD-021/ADR-020 C10 | REJECTED in erp (ADR-034 vocabulary freeze) | — | — | blueprint vs ratified-erp contradiction documented |
| Group status lifecycle | ADR-030 §5 matrix | IMPLEMENTED | POST /groups/{id}/status | transition bar | DELETE unexposed (separate authorization) |

### F. TEACHING

| Concept | Source | Status | erp | Frontend | Notes |
|---|---|---|---|---|---|
| Lessons | ADR-041/BCMP-015; TEACHING_DOMAIN_SPEC | IMPLEMENTED | lessons CRUD + lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED; cancel/postpone/reschedule/teacher/note) | IMPLEMENTED | — |
| Substitute teacher | lesson domain `replace_teacher` | IMPLEMENTED | PUT /lessons/{id}/teacher (substitute semantics) | IMPLEMENTED | — |
| Teaching progress (Group/Student) | BD-017/BR-053 | NOT IMPLEMENTED in erp | — | — | deferred |
| Level completion invariant | BD-018/BR-056/ADR-020 D5 | NOT IMPLEMENTED | — | — | requires workflow/assessment linkage (deferred) |

### G. ATTENDANCE

| Concept | Source | Status | erp | Frontend | Notes |
|---|---|---|---|---|---|
| **Attendance actor** | **Current ratified decision (2026-08-15)** | **CURRENT TRUTH: Reception/Admission records; Teacher view-only** | attendance.record gated; Teacher de-scoped | record form gated by attendance.record | supersedes BD-023/ADR-021 (Teacher-primary) |
| Attendance permissions | ADR-032; seed | IMPLEMENTED | attendance.view/create/record | gated | RBAC runtime-customizable (custom roles) |
| Late/absence/excused thresholds | — | OPEN | single-status records PRESENT/LATE/ABSENT/EXCUSED | badges | no policy (POLICY_CATALOG: Attendance 0) |
| Excused absence classification | BD-024/BR-006 | OPEN/underspecified | — | — | "justified" undefined |
| Correction/publication machinery | ADR-032 | REJECTED (vocabulary freeze) | no states/transitions | — | island lifecycle retired |
| Reception-recorded attendance | Current decision | IMPLEMENTED | via custom Receptionist role (runtime) | record workflow | — |

### H. ASSESSMENT

| Concept | Source | Status | erp | Frontend | Notes |
|---|---|---|---|---|---|
| Assessment definition/execution/result/recommendation split | BD-020/ADR-020 C10 | EXISTING (blueprint) · erp: single ratified catalog (ADR-034) | SCHEDULED/IN_PROGRESS/COMPLETED/PUBLISHED + results/notes | IMPLEMENTED | types rejected in erp |
| Assessment triggers (unit completion) | BD-021/022/BR-054 | NOT IMPLEMENTED in erp (no unit structure) | — | — | deferred |
| Grading/publish/reschedule/reopen | ADR-034 | IMPLEMENTED | endpoints | IMPLEMENTED | — |
| Level completion relationship | BD-018 | NOT IMPLEMENTED | — | — | deferred |

### I. FINANCE

| Concept | Source | Status | erp | Frontend | Notes |
|---|---|---|---|---|---|
| Tuition/books/materials/activities pricing | BD-005/BR-FIN-035 | EXISTING (design) · NOT IMPLEMENTED | contract base/discount/fee (manual) | contract form | no group price read |
| Contracts | ADR-035 | IMPLEMENTED | contracts + cancel | IMPLEMENTED | — |
| Invoices | ADR-035 | IMPLEMENTED | invoice issued with contract; balance | IMPLEMENTED | — |
| Payments (6 methods) | ADR-035 (supersedes BD-025) | IMPLEMENTED | payment record ≤ balance | IMPLEMENTED | — |
| Refunds | ADR-040/BCMP-014 | IMPLEMENTED (recording-only; idempotency key) | refunds | IMPLEMENTED | RT-4 no money movement |
| Discounts | contract discount_amount | IMPLEMENTED | field | form | — |
| BillingPolicy / DiscountPolicy / RefundPolicy | POLICY_CATALOG (Finance 3, partial) | EXISTING (blueprint, params undefined) | — | — | OPEN parameters |
| Cash session policy | ADR-035 | REJECTED (no production artifact) | — | — | island vocabulary retired |
| Delinquency / credit | — | OPEN | — | — | no evidence |
| PriceSnapshot | BD-026/ADR-020 D6 | DEFERRED | — | — | approved deferred |
| Effective dating / historical financial values | BD-009 | EXISTING (design) · DEFERRED (snapshot) | no retroactive mutation; no snapshot | — | — |

### J. TEACHER COMPENSATION

| Concept | Source | Status | Notes |
|---|---|---|---|
| Teacher hourly rate as configuration | — | OPEN/PROPOSED | no authoritative configuration spec found |
| Compensation model vision | TEACHING_BUSINESS_DISCOVERY: payroll → HR/Personnel BC (future) | PROPOSED/DEFERRED | blueprint positions payroll outside current BCs |
| Payroll allocation | ADMISSION/FINANCE boundary reviews: "No payroll" | DEFERRED | **payroll is NOT implemented** |
| Multiple compensation models | — | OPEN | no evidence |

### K. WORKFLOW

| Concept | Source | Status | erp | Notes |
|---|---|---|---|---|
| WorkflowDefinition / WorkflowVersion / Steps / Transitions / Conditions / Actions / History / Versioning | BD-012…014; ADR-015/016; WORKFLOW_ENGINE_SPEC + DECISIONS D1–D10 | EXISTING (blueprint) · **domain-only in erp (entities WorkflowDefinition/WorkflowVersion/WorkflowExecution/WorkflowExecutionStep/WorkflowStep); NO application layer, NO API** | NOT WIRED | workflow-driven behavior is not operational |
| Domain handlers / workflow ownership | BD-013 | EXISTING (blueprint) | not wired | — |

### L. RBAC / IDENTITY

| Concept | Source | Status | erp | Notes |
|---|---|---|---|---|
| Tenant / User / Role / Permission / Role assignment / tenant-scoped assignment / effective permissions | ADR-026/027; erp identity | IMPLEMENTED | identity APIs + seed | canonical 56/56/6 (post Attendance-Actor) |
| User-level customization | Current decision (custom roles via POST /api/v1/roles) | IMPLEMENTED | roles router + assignments | reception/teacher examples possible |
| Frontend UX gating vs backend authority | ADR-043 + all exposure acts | IMPLEMENTED | permission-gated nav/actions; 403s surfaced | — |

### M. TENANT CONFIGURATION

| Concept | Source | Status | Notes |
|---|---|---|---|
| Tenant isolation (server-side; no tenant_id authority in frontend) | ADR-027; all acts | IMPLEMENTED | verified repeatedly |
| Tenant-specific configuration | — | OPEN | no tenant-level config surface beyond identity membership |
| Branch/multi-tenant implications | ADR-027 | EXISTING | school = tenant; no branch concept in erp |

### N. EFFECTIVE DATING / HISTORY

| Concept | Source | Status | Notes |
|---|---|---|---|
| Effective From/To, versioning, historical preservation | BD-009; version columns (tenant+version pattern) | IMPLEMENTED (version tokens) / DEFERRED (financial dating) | — |
| No retroactive mutation | BD-009 | EXISTING (design) | invoices not retroactively modified |
| Financial snapshots | BD-026/ADR-020 D6 | DEFERRED | PriceSnapshot approved-deferred |
| Policy/workflow versioning | BD-014 (workflow versions) | EXISTING (blueprint) · not wired in erp | — |

---

## 7. Proposed / Open (NOT ratified — do not promote)

- Exact model for non-level programs (e.g., "Program may contain zero or more Levels") — repository truth is BR-061 (one or more)
- Mathematics / Cooking / Pastry configuration — no authoritative document (conversation-only)
- Exact future compensation models / hourly-rate configuration
- Exact PromotionPolicy parameters (POLICY_CATALOG: Program 2 partial — parameters undefined)
- Exact EnrollmentPolicy parameters (partial — undefined)
- Exact Billing/Discount/Refund policy parameters (Finance 3 partial — undefined)
- Attendance late/absence/excused thresholds and "justified absence" definition
- Delinquency / credit / book-purchase surfaces

---

## 8. Current Implementation Gap Classification

1. **Already implemented backend + frontend:** Students, Groups (CRUD+lifecycle), Teachers (CRUD+lifecycle), Lessons lifecycle, Attendance (sessions+records), Academic Years, Classes, Admission (registration requests), Assessment, Finance (contracts/invoices/payments/refunds), Identity/RBAC, Enrollment lifecycle
2. **Backend implemented but frontend missing:** enrollment assign-group / transfer-group endpoints; per-contract refunds listing (backend exists; UI shows per-invoice)
3. **Backend designed but deferred:** Group pricing (no price column), Book Package/books, Scheduling BC wiring, Teaching progress (Group/Student), Level-completion invariant, Assessment trigger config (rejected in erp), Workflow Engine wiring (domain-only), Placement tests/waiting list (blueprint), PriceSnapshot, payroll/HR
4. **New capability genuinely required (Board authorization):** Reports (0 endpoints), Analytics, Notifications, Dashboard KPIs (ADR-043 shell), any new permission/role/BCMP
5. **Governance decision required:** attendance actor (RESOLVED — Reception/Admission), any future pricing ownership question, program "zero or more Levels" wording (repository says one-or-more)
6. **Documentation gap only:** policy parameters (Program/Enrollment/Admission/Finance partial), attendance policies (0)

---

## 9. Documented Contradictions (historical preserved; current ratified marked)

| Contradiction | Historical | Current ratified |
|---|---|---|
| Attendance recording actor | ADR-003: Reception · ADR-021/BD-023: Teacher-primary (two-tier) | **Reception/Admission records; Teacher view-only** (2026-08-15 decision) |
| Payment methods | BD-025: cash only | ADR-035: 6-method enum (ratified) |
| Program levels cardinality | Act wording "zero or more" | BR-061: one or more (certified) |
| Assessment configurability | BD-019/021: types + Group trigger config | ADR-034: single ratifiable catalog; types rejected (vocabulary freeze) |
| Finance cash session | Blueprint architecture review (CashSession aggregate) | ADR-035: rejected (no production artifact) |
| Group pricing ownership | Blueprint: Group owns, Finance consumes | Same design ratified; **not implemented** (R-7 future) |

---

## 10. Validation Notes

- All "IMPLEMENTED" claims verified against `edunova-erp` source (routes/domains/schemas/seed) during this act.
- All "EXISTING/CONFIGURABLE/POLICY/WORKFLOW/DEFERRED/PROPOSED/OPEN" claims verified against `edunova-blueprint` documents (BD registry, ADR texts, domain specs, policy catalogs, architecture reviews, ROADMAP).
- No endpoint, permission, DTO, or configuration model was invented. No application source was modified.

## 11. ADR-044 PHASE 0 DECISIONS Q1–Q17 (DECIDED 2026-08-15 — direction only)

**Supersedes OPEN statuses recorded earlier for ADR-044 §9 items. DECIDED ≠ IMPLEMENTED: no capability below exists in the application; each requires a separate ratified schema/API decision + implementation authorization.**

| Q | Decision (ratified direction) | Classification | Status |
|---|---|---|---|
| Q1 | Program → 0..N Curriculum | CONFIGURATION/FOUNDATIONAL | **IMPLEMENTED (Phase 1, 2026-08-16 — /curricula API)** |
| Q2 | Curriculum → 0..N Levels; Level belongs to exactly ONE Curriculum (Curriculum-scoped) | CONFIGURATION/FOUNDATIONAL | **IMPLEMENTED (Phase 1, 2026-08-16 — levels.curriculum_id; data-preserving migration)** |
| Q3 | Level → 0..N Scopes/Units; unit belongs to exactly ONE Level; optional; distinct from lesson unit_number | CONFIGURATION/FOUNDATIONAL | **IMPLEMENTED (Phase 1, 2026-08-16 — /scopes API)** |
| Q4 | Level → 0..N Book Products (zero/many; bookless programs supported) | CONFIGURATION | DECIDED (not implemented) |
| Q5 | Book Product belongs to exactly ONE Level; operational school product (Source Book ≠ School Product preserved) | CONFIGURATION | DECIDED (not implemented) |
| Q6 | Level → 0..N Book Packages; package = commercial grouping of products for ONE Level; does not replace products | CONFIGURATION | DECIDED (not implemented) |
| Q7 | Book Product + Book Package may have operational pricing; **Group owns pricing; Finance consumes (BR-FIN-035)**; package price may differ from product sum | FINANCE | DECIDED (not implemented) |
| Q8 | Assessment Type catalog school/tenant-owned; plan selects types; no universal enums; lifecycle preserved | ASSESSMENT | DECIDED (not implemented) |
| Q9 | Skill catalog school/tenant-owned; plan selects skills; optional; no universal enums | ASSESSMENT | DECIDED (not implemented) |
| Q10 | Plan versioning: editable pre-use; version preserved once used; substantive change → new version; old assessments stay on old version | HISTORY | DECIDED (not implemented) |
| Q11 | User-set Effective From per plan version; future versions prepared in advance; no auto-replace | HISTORY | DECIDED (not implemented) |
| Q12 | Historical records preserve the configuration context valid at event time; L2 purchase never overwrites L1 purchase; assessment history retains governing plan version | HISTORY | DECIDED (not implemented) |
| Q13 | CEFR = optional per-Level metadata; never mandatory; no universal model; does not define level count | OPEN DOMAIN | DECIDED (not implemented) |
| Q14 | Custom levels = RATIFIED-EXISTING (code/name/display_order configurable) | CONFIGURATION | DECIDED-EXISTING (implemented) |
| Q15 | Support School default profile = GRADE/SCHOOL-YEAR-based (Algerian structure = school configuration, never universal); EduNova supports level-based AND grade-based structures; detailed subject models open | OPEN DOMAIN | DECIDED (not implemented) |
| Q16 | Employee/Worker ≠ User Account (worker without account possible); permissions only with account; RBAC governs; config administration via School Admin + Custom Roles; HR/Payroll NOT authorized | RBAC | DECIDED (not implemented) |
| Q17 | School Owner = ultimate config owner; delegates via School Admin/Custom Roles; ownership never overrides domain rules | RBAC | DECIDED (not implemented) |

- **MAS validation preserved:** ONE publisher source book → TWO distinct MAS Book Products when content is split (one product per Level, own scope, operationally separate, independently salable; purchase history never overwritten). Level may hold multiple products (Class Book + Workbook + Grammar Book) sold as a separate Book Package L1.
- **Profile mechanism:** configuration-driven (level-based for language schools; grade/year-based for support schools) — never universalized.
- **Workforce:** the Employee-without-account decision does NOT authorize HR/payroll/employee CRUD (unchanged governance status).

## 12. ADR-045 PHASE 0 DECISIONS Q1–Q17 (RATIFIED DIRECTION 2026-08-16 — not implemented)

**Supersedes OPEN/PROPOSED statuses recorded for the Generic Document & Report Engine questions. DECIDED/RATIFIED ≠ IMPLEMENTED: no report/document/certificate/receipt/template/PDF/print/Excel/QR/storage capability exists.**

| Q | Decision (ratified direction) | Classification |
|---|---|---|
| Q1 | Reports, Operational Forms, Official Documents share ONE technical engine; business concepts remain distinct | CONFIGURATION/ARCHITECTURE — DECIDED |
| Q2 | Templates tenant-configurable | CONFIGURATION — DECIDED |
| Q3 | Template management via independent RBAC (School Admin/Custom Roles) | RBAC — DECIDED (no permission created) |
| Q4 | Certificate issuance via independent RBAC (Issuer ≠ Template Manager) | RBAC — DECIDED (no permission created) |
| Q5 | School-configurable Completion Policy; no universal completion rule | POLICY — DECIDED (schema future) |
| Q6 | School chooses certificate-eligible Levels (not automatic) | CONFIGURATION — DECIDED |
| Q7 | Course/Workshop/Training certificates independent of Level | CONFIGURATION — DECIDED |
| Q8 | Certificate lifecycle Draft → Issued → Revoked/Reissued; historical traceability | POLICY — DECIDED (semantics future) |
| Q9 | Certificate numbering optional (internal id ≠ school number) | CONFIGURATION — DECIDED |
| Q10 | QR/Online verification optional; details OPEN | CONFIGURATION — DECIDED (details OPEN) |
| Q11 | Full historical snapshot at issuance (ADR-044 Q12 alignment) | HISTORY — DECIDED (schema future) |
| Q12 | Receipt auto-generated after confirmation; printing manual; Finance authoritative (BR-FIN-035) | FINANCE/WORKFLOW — DECIDED |
| Q13 | Paper-first attendance configurable; sheet ≠ attendance database | WORKFLOW — DECIDED |
| Q14 | Official documents stored as immutable final copy; reports not automatically stored | STORAGE — DECIDED (backend future) |
| Q15 | Predefined/typed/tenant-scoped data sources; no unrestricted SQL | SECURITY — DECIDED |
| Q16 | Outputs: Preview/Print/PDF/Excel (per-type detail future) | CONFIGURATION — DECIDED |
| Q17 | Technology selection DEFERRED to Technical Design; nothing ratified | TECHNOLOGY — DEFERRED |

- **Domain ownership preserved:** the Document & Report Engine owns NO domain logic (Academic/Enrollment/Group/Attendance/Finance/Payment/Assessment/Books/Payroll authoritative; BR-FIN-035 preserved).
- **Implementation gate:** Technical Design Act → ratified schema/API decisions → separate implementation authorization. All engine capabilities remain NOT IMPLEMENTED.


