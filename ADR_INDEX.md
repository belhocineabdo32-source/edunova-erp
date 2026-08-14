# Architecture Decision Record (ADR) Index

**Updated:** 2026-08-12 (ADR-042)
**Scope:** EduNova Core Domain

---

## Registered ADRs

| ADR | Title | Status | Date |
|---|---|---|---|---|---|
| ADR-020 | Cross-BC Ownership Conflict Resolution | FINAL | 2026-07-29 |
| ADR-021 | Core Domain Freeze Policy | ACCEPTED | 2026-07-29 |
| ADR-023 | Repository First Development (GOV-003) | ACCEPTED | 2026-07-30 |
| ADR-024 | Strongly Typed Identifier Strategy | ACCEPTED | 2026-07-30 |
| ADR-025 | Shared Kernel API Freeze | APPROVED | 2026-07-31 |
| ADR-026 | Identity Bounded Context | APPROVED | 2026-07-31 |
| ADR-027 | Identity Tenant Strategy | APPROVED | 2026-08-01 |
| ADR-028 | Business Context Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-029 | Enrollment Domain Extension Strategy | APPROVED | 2026-08-02 |
| ADR-030 | Group Domain Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-031 | Program Domain Modernization Strategy | APPROVED | 2026-08-02 |
| ADR-032 | Attendance Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-033 | Admission Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-034 | Assessment Domain Modernization Strategy | APPROVED | 2026-08-03 |
| ADR-035 | Finance Domain Modernization Strategy | APPROVED | 2026-08-04 |
| ADR-036 | Subjects Domain Modernization Strategy | APPROVED | 2026-08-05 |
| ADR-037 | Students Domain Modernization Strategy | APPROVED | 2026-08-05 | *Correction note (2026-08-05, BCMP-010 implementation): the ADR's OpenAPI estimate was 85 → 87 paths / 117 → 121 methods; live post-implementation arithmetic is 85 paths / 116 methods — the legacy students surface (2 paths / 5 methods incl. DELETE) was replaced in place (2 paths / 4 methods), not net-added; ADR-037 text frozen untouched — see `verification/BCMP-010_IMPLEMENTATION_REPORT.md` §10.* |
| ADR-038 | Academic Years Domain Modernization Strategy | APPROVED | 2026-08-06 |
| ADR-039 | Classes Domain Modernization Strategy | APPROVED | 2026-08-06 |
| ADR-040 | Finance v1.1 Refunds AR Extension | APPROVED | 2026-08-10 | *APPROVED WITH RATIFICATION ITEMS 2026-08-10 → FULLY RATIFIED → FROZEN (RT-1…RT-6 CONFIRMED) per `verification/ADR_040_RATIFICATION_REVIEW.md`.* |
| ADR-041 | Teacher Domain Modernization Strategy | APPROVED | 2026-08-11 | *APPROVED WITH RATIFICATION ITEMS 2026-08-11 → FULLY RATIFIED → FROZEN (RT-1…RT-9 CONFIRMED by Board 2026-08-11) per `verification/ADR_041_BOARD_RATIFICATION.md`.* |
| ADR-042 | Teaching Event Contract v2 (tenant_id on Integration Events) | APPROVED | 2026-08-12 | *APPROVED 2026-08-12 → ARB-RATIFIED (Board decision 2026-08-12, RATIFY with conditions C-1/C-2) per `verification/ADR_042_BOARD_RATIFICATION.md`; not a release authorization.* |
## ADR-020 — Conflict Resolutions

| ID | Conflict | Resolution | Status |
|---|---|---|---|
| C1 | Unit/Lesson definition vs progress | Split: Definition (Program) + Progress (Teaching) | RESOLVED |
| C2 | Teaching progress vs Group current position | Event flow formalized | RESOLVED |
| C3 | Level completion (BR-056) cross-domain | Cross-domain policy in Workflow Engine | RESOLVED |
| C4 | Student Progress split | CurriculumProgress + AcademicPerformance + AssessmentResult | RESOLVED |
| C5 | Schedule config → execution | GroupScheduleConfigured event defined | RESOLVED |
| C6 | Workflow definition ownership | Engine owns sequencing; Domains own step handlers | RESOLVED |
| C7 | Assessment domain missing spec | ASSESSMENT_DOMAIN_SPEC.md created | RESOLVED |
| C8 | Price snapshot for billing | Deferred — documented | DEFERRED (v1.1) |
| C9 | Enrollment cancellation → refund | Deferred — documented | DEFERRED (v1.1) *Lifted by ADR-040 (2026-08-10) — Finance v1.1 Refunds AR Extension APPROVED WITH RATIFICATION ITEMS; implementation NOT AUTHORIZED.* |
| C10 | Assessment configuration split | Three-way split documented | RESOLVED |

## ADR-021 — Core Domain Freeze Policy

**Status:** ACCEPTED
**Date:** 2026-07-29

The Core Domain (8 BCs) is frozen at v1.0.1 CERTIFIED. Future development must occur around, not inside, the Core Domain. See `release/CORE_DOMAIN_v1.0.1_RELEASE_NOTES.md` for allowed vs. forbidden changes.

## ADR-028 — Business Context Modernization Strategy

**Status:** APPROVED
**Date:** 2026-08-02

Adopts the hybrid per-BC modernization strategy (Option D) with DDD-first as the default, an Anti-Corruption Layer where lifecycle semantics diverge, strangler-pattern migration (parallel → validation → cut-over → removal), additive-only schema changes per BC, `school_id = tenant_id` (ADR-027) with additive `tenant_id` mirrors, and the BCMP-001…008 program roadmap. Resolves the PSR-001 F-01 / BCI-001 blockage. **§14 defines the mandatory BCMP Exit Criteria (13 criteria incl. Data Validation parity + certification rule — CERTIFIED / CERTIFIED WITH FINDINGS / NOT CERTIFIED), changeable only via a new ADR. Amendment A1 (2026-08-02): BCMP-001 descoped from Enrollment (STOP GATE — Discovery) to Teaching (greenfield); Enrollment deferred pending ADR-029 domain extension.** See `docs/architecture/adr/ADR-028-business-context-modernization-strategy.md`.

## ADR-029 — Enrollment Domain Extension Strategy

Ratifies **Option D — Hybrid** (domain extension first, residual ACL for documented equivalences only) to resolve the BCMP-001 Discovery STOP GATE conflicts (R-1 schema, R-2 lifecycle, R-3 API, R-4 business rules, R-5 group-assignment history). Approves **additive** extension of the frozen Enrollment aggregate: 3 new states (`WAITING_PLACEMENT`/`WAITING_PAYMENT`/`PAUSED`), 3 new commands (`AssignGroup`/`Pause`/`Resume`), modified guards (group-required activate, complete-while-paused, optional group at create), subject/program/level references, `tenant_id` invariant (ADR-027), GroupAssignment history persistence, and uniqueness invariant (partial index). Official 11-state lifecycle with 19 transitions, guards, 12 events, rejected transitions, and a bounded read-equivalence table (`graduated`→COMPLETED, active-cancel→WITHDRAWN — accepted mismatches). Strangler migration per ADR-028; ACL removed after cut-over; ADR-021 exception bounded and additive-only. Governance only — zero code/schema changes. **Unblocks BCMP-002 (Enrollment).** **Implemented by BCMP-002 — CERTIFIED 13/13 (2026-08-02; reports `verification/BCMP-002_IMPLEMENTATION_REPORT.md` / `BCMP-002_CERTIFICATION_REPORT.md`).** See `docs/architecture/adr/ADR-029-enrollment-domain-extension.md`.

## ADR-030 — Group Domain Modernization Strategy

Resolves every BCMP-003 Discovery STOP-GATE finding (R-1/R-2 CRITICAL: pre-existing DDD island layers — `domains/group`, `application/group`, `infrastructure/persistence/group`, `domains/academic/group` — built on a fictional schema: 4 history tables absent from live PG, no tenant concept, island-only status vocabulary). Ratifies the **production-aligned Group catalog**: aggregate mapped 1:1 to the live 16-column `groups` table (tenant_id = school_id zero translation, code-unique-per-tenant, capacity/relationship invariants), 6-state lifecycle = PG `groupstatus` name-tokens with ratified transition matrix + rejected transitions, 4 public events (GroupCreated/GroupUpdated/GroupStatusChanged/GroupDeleted) all carrying `tenant_id` (ADR-029 §7.3 analog), commands incl. additive `TransitionGroup` (POST /groups/{id}/status) while 5 legacy endpoints preserved verbatim, delete-guard → 409 (FK consumers freeze identity). **Additive schema only**: `groups.version` + `groups.tenant_id` (backfill from school_id) + index; no enum changes (PG<16). **No ACL required** (zero-divergence catalog — zero-translation mapper, §7.4 precedent). **Island retirement approved**: 3 island packages + academic island + 121 island tests retired; read_repository fixture swapped to production-anchored aggregate; baseline recomputed (2,496 − 121 + TBD, G5). Legacy single-writer until cut-over; parallel writes prohibited. Governance only — zero code/schema changes. **Unblocks BCMP-003 (Group).** See `docs/architecture/adr/ADR-030-group-domain-modernization.md`.

## ADR-032 — Attendance Domain Modernization Strategy

**Status:** APPROVED
**Date:** 2026-08-03

Resolves every BCMP-005 Discovery STOP-GATE finding (R-1/R-2/R-3 CRITICAL: pre-existing DDD island layers — `domains/attendance`, `application/attendance`, `infrastructure/persistence/attendance` (36 files, commit `c5cf391`) — built on a fictional schema: 3 tables (`attendance_sessions`/`attendance_entries`/`attendance_entry_history`) absent from live PG, no tenant at any layer, invented RECORDING/PUBLISHED/CORRECTED lifecycle + lock/correction/lesson-consumption concepts, student×lesson grain vs production enrollment×session). Ratifies the **production-aligned Attendance catalog**: two aggregates mapped 1:1 to the live 7-column `attendance_records` and 11-column `learning_sessions` tables (tenant_id = school_id zero translation; status = PG `attendancestatus` name-tokens PRESENT/LATE/ABSENT/EXCUSED; per-(enrollment, session) uniqueness `uq_attendance_per_enrollment_session`; legacy-parity invariants — enrollment ACTIVE, enrollment↔session group match, same-tenant ownership). **Lifecycle = production reality only — no states, no transitions** (island lifecycle rejected). **2 events v1** (AttendanceRecorded / LearningSessionCreated) carrying tenant_id + enrollment_id + session_id (ADR-029 §7.3 analog). **Cross-BC contract ratified**: attendance anchors to `learning_sessions` (not `lessons`; re-anchor only via future teaching ADR), frozen reader of enrollments/groups, identity via ICurrentUser only. **Additive schema only**: `version` + `tenant_id` (backfill from school_id, 0 rows → no-op) + index on both tables; no new tables/enums/FKs/unique indexes. **No ACL required** (structural incompatibility — lesson bridge unconstructible; zero-translation mapper). **Vocabulary freeze** (forbidden: attendance_sessions/entries/history, SessionAttendance, RECORDING/PUBLISHED/CORRECTED, lock/correction/history, lesson_consumption, make_up_lesson_id, lesson_id/student_id as attendance keys). **Island retirement approved**: 36 island files + 150 island tests + read_repository row retired; legacy runtime kept as single writer until cut-over. **Baseline**: 2,438 − 150 − r + F + N (N ≥ 60). **Supersedes ADR-028 §4/§5/§10 attendance rows (R-7); ADR-028 §14 exit criteria remain binding.** Governance only — zero code/schema changes. **Unblocks BCMP-005 (Attendance).** See `docs/architecture/adr/ADR-032-attendance-domain-modernization.md`.

## ADR-033 — Admission Domain Modernization Strategy

**Status:** APPROVED
**Date:** 2026-08-03

Ratifies the **Admission business context** as a clean **B greenfield** (ADR-028 §4/§5 — no legacy runtime/API/tables/service ever existed; the entire reference model is a pre-program DDD island in 2 commits (`c5cf391`): 37 py files / ~1,933 LOC — `domains/admission` (24) + `application/admission` (5) + `infrastructure/persistence/admission` (3) + 5 glue files). Resolves **every BCMP-006 Discovery STOP-GATE finding** (R-1 tenantless — CRITICAL, R-2 unanchored program/level snapshots — CRITICAL, R-3 dead `ENROLLED`/`EnrollmentRequested` handoff — HIGH, R-4 fictional `Person`/`Guardian` entities — HIGH, R-5 zero `.admission.*` permission codes — HIGH, R-6 unratified 9-state pipeline — MEDIUM, R-7 no runtime/API/live-PG parity — LOW). Ratifies the **production-aligned Admission catalog**: one aggregate `AdmissionRequest` (1:1 new `admission_requests` table: tenant-by-construction `tenant_id` NOT NULL, `program_id`→`programs.id` + `level_id`→`levels.id` FK identity NOT NULL, optional `student_id`→`students.id`, applicant/guardian embedded VOs shaped to real `students.guardian_name/guardian_phone/enrollment_date` columns, status = new PG enum `admissionstatus` — `NEW`/`ENROLLED`/`CANCELLED`) + supporting `AdmissionNote` leaf; `Person`/`Guardian` entities and `DesiredProgramSnapshot`/`DesiredLevelSnapshot` **rejected**. **Lifecycle = ratified minimal set**: `NEW` → `ENROLLED` (terminal, only on confirmed enrollment intake) ｜ `NEW` → `CANCELLED` (terminal); the contact/recommendation/deferral pipeline is invented process with no runtime counterpart (ADR-032 precedent) and is rejected. **Enrollment Contract ratified**: Admission never writes `students`/`enrollments`; the **ENROLLED** terminal transition fires only when the Enrollment BC (ADR-029/BCMP-002 surface) has created the enrollment row; `EnrollmentRequested` is a post-commit confirmation event (no dead `ENROLLED`, no duplicated lifecycle). **3 events v1** (AdmissionRequestCreated / AdmissionRequestCancelled / EnrollmentRequested) all carrying tenant_id + admission_id + program_id + level_id (+ student_id/enrollment_id where produced). **Tenancy**: `tenant_id` on every table from day one, repo `_scoped()`, ID-008A ownership probes; new permission family `admission.view/create/cancel/enroll` seeded idempotently. **Additive greenfield migration** `bcmp006_admission_greenfield`: 2 tables + new enum + FKs + indexes + version; `admission_contact_attempts` NOT created (serves only the rejected pipeline); full downgrade. **No ACL required** (greenfield — nothing to bridge; D1 verdict). **Vocabulary freeze** (forbidden: contact attempts, Person/Guardian entities, snapshot refs, WAITING/CONTACT_SCHEDULED/CONTACTED/CONFIRMED/DEFERRED/DECLINED, pipeline events/commands, `preferred_schedule_*`, `source`). **Island retirement approved**: 37 island files + 153 island tests (105/33/15) + `read_repository` row retired; baseline **2,361 − 153 − 1 + F + N (N ≥ 56)**; OpenAPI grows 61 → 66 (6 new endpoints). Governance-only — zero code/schema changes. **Unblocks BCMP-006 (Admission).** See `docs/architecture/adr/ADR-033-admission-domain-modernization.md`.

## ADR-034 — Assessment Domain Modernization Strategy

**Status:** APPROVED
**Date:** 2026-08-03

Resolves **every BCMP-007 Discovery STOP-GATE finding** (R-1 tenantless — CRITICAL, R-2 unanchored program/level/group/student string ids — CRITICAL, R-3 fabricated assessment machinery — HIGH, R-4 zero `.assessment.*` permission codes — HIGH, R-5 unratified 4-state lifecycle + 28/34 dead events — HIGH, R-6 fictional persistence — MEDIUM, R-7 no runtime/API/live-PG parity — LOW). Ratifies the **production-aligned Assessment catalog**: one aggregate `Assessment` (1:1 new `assessments` table: tenant-by-construction `tenant_id` NOT NULL, `program_id`→`programs.id` + `level_id`→`levels.id` FK identity NOT NULL, optional `group_id`→`groups.id`, status = new PG enum `assessmentstatus` — `SCHEDULED`/`IN_PROGRESS`/`COMPLETED`/`PUBLISHED`) + `AssessmentResult` child (per-student: `student_id`→`students.id` FK NOT NULL, overall_score/overall_grade/pass_fail/teacher_comments, UNIQUE (assessment_id, student_id)) + `AssessmentNote` leaf (≤2000, ambient `created_by`); the 6 island types (PLACEMENT/UNIT_TEST/PROGRESS_TEST/MID_PROGRAM_REVIEW/FINAL_ASSESSMENT/CERTIFICATE_EVALUATION), all 5 policies, skill machinery, `teacher_recommendation`, `unit_number`, note `category`/`author` **rejected** (no production evidence; ADR-031 `AssessmentPlan` freeze re-affirmed). **Lifecycle = ratified minimal set**: the island's 4-state machine adopted verbatim (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED terminal; reschedule/reopen edges command-mapped) — every transition exercised by exactly one ratified command, no fabricated sub-workflow. **6 events v1** (AssessmentScheduled/Started/Completed/Published + StudentPassed/StudentFailed) all carrying tenant_id + assessment_id + student_id + group_id (+ program_id/level_id); the 28 dead events retired (82% of island event surface). **Tenancy**: `tenant_id` on every table from day one, repo `_scoped()`, ID-008A ownership probes; new permission family `assessment.view/create/update/grade/result` seeded idempotently — **`assessment.delete` NOT ratified** (no delete command exists in the island surface; PUBLISHED is terminal). **Additive greenfield migration** `bcmp007_assessment_greenfield`: 3 tables + new enum + FKs + unique + indexes + version; `skill_results` NOT created (serves only the rejected skill machinery); full downgrade. **No ACL required** (greenfield — nothing to bridge; D1 verdict; ADR-033 §12 precedent). **Cross-BC contract**: identity-only FK anchors to students/groups/programs/levels; **no enrollment/attendance/teaching references ratified**. **Vocabulary freeze** (forbidden: 6 types, skill vocabulary, policies, recommendation, placement/retake/certificate/graduation machinery, 28 dead events). **Island retirement approved**: 82 island files + 130 island tests (86/27/17) + 73 framework parametrization rows + `read_repository` row + 32-symbol export block retired; baseline **2,279 − 130 − 73 − 1 + F + N (N ≥ 77)**; OpenAPI grows 66 → 75 (10 new endpoints over 9 unique paths — GET+POST share `/assessments`; realized spec, corrected from the approval-time estimate at BCMP-007A). Governance-only — zero code/schema changes. **Unblocks BCMP-007 (Assessment).** See `docs/architecture/adr/ADR-034-assessment-domain-modernization.md`.

---

## ADR-035 — Finance Domain Modernization Strategy

**Status:** APPROVED → FROZEN
**Date:** 2026-08-04

Resolves **every BCMP-008 Discovery STOP-GATE finding** (R-1 tenantless island — CRITICAL, R-2 fictional persistence — CRITICAL, R-3 unwired island / PSR-001 F-01 — HIGH, R-4 invented lifecycle — HIGH, R-5 zero finance permission codes — MEDIUM, R-6 no version/tenant on legacy tables — MEDIUM, R-7 empty data — LOW). Ratifies **Finance = Accounts Receivable (single BC, evidence-backed)** — canonical catalog = the 3 production tables verbatim (FinancialContract → Invoice → Payment: `tenant_id` NOT NULL by construction, `version` token, enums `contractstatus`/`invoicestatus`/`paymentmethod` live-verified, `financial_contracts.enrollment_id → enrollments.id` reference-only FK identity); **lifecycle = production states only** (contract DRAFT/ACTIVE/COMPLETED/CANCELLED; invoice PENDING/PARTIALLY_PAID/PAID/CANCELLED; payment methods ×6) — cash-session/payment-request/ledger/refund/credit machinery **rejected** (0 production artifacts; ADR-022-N4 + C9 refunds remain DEFERRED v1.1); **v1 events** (ContractCreated/Activated/Cancelled, InvoiceIssued, PaymentRecorded, InvoiceSettled — tenant_id mandatory, post-commit only; 19 fabricated island events + 8 "consumed" events removed — 5 fictional, 3 real-but-never-subscribed stay Enrollment's); **additive persistence** on the 3 tables only (tenant_id + version + server_default + delete guards, single head preserved, no fictional tables); **repo standards = certified set** (scoped/commit-free/ConflictError/delete-guard/single-writer, `IReadRepository`); **permission family ratified** `finance.contract_view/create/cancel` + `finance.invoice_view/create` + `finance.payment_record/view` — **no delete permissions** (no delete command; CANCELLED terminal); **D1 — NO ACL** (legacy lifecycle IS the domain; zero-translation mappers; ADR-033/034 precedent); **island retirement approved** (83 files / 4,787 LOC + 220 island tests; baseline **2,204 − 220 + N**; OpenAPI 75 → new; billing router re-wired resolving the documented "model issues" additively — zero data rewrite); **cross-BC contract**: Enrollment reference-only identity anchor, no Group/Teaching/Admission coupling (R-7 GroupPriceSet stays future adjacent work). Governance-only — zero code/schema/commits. **Unblocks BCMP-008 (Finance).** See `docs/architecture/adr/ADR-035-finance-domain-modernization.md`.

---

## ADR-022 — CORE-001A Certification Note Resolutions

| ID | Title | Status | Date |
|---|---|---|---|
| ADR-022-N1 | Boundary review docs for missing BCs | RESOLVED — docs created | 2026-07-29 |
| ADR-022-N2 | Governance event catalog payload gap | RESOLVED — catalog updated | 2026-07-29 |
| ADR-022-N3 | Scheduling events consumers | RESOLVED — consumers documented | 2026-07-29 |
| ADR-022-N4 | Finance consumed events (Planned) | DEFERRED — documented v1.1 | 2026-07-29 |
| ADR-022-N5 | BR-001–007 numbering collision | ACCEPTED RISK — per-BC prefixes in code | 2026-07-29 |
| ADR-022-N6 | Shared kernel DomainEvent metadata | CLOSED — metadata already present | 2026-07-29 |
| ADR-022-N7 | Unified cross-BC traceability | RESOLVED — TRACEABILITY_INDEX.md created | 2026-07-29 |
| ADR-022-N8 | C8/C9 deferred features | DEFERRED — confirmed for v1.1 | 2026-07-29 |

## ADR-023 — Repository First Development (GOV-003)

**Status:** ACCEPTED
**Date:** 2026-07-30

Every development task must begin with a Repository Audit before any implementation. All phases (audit → validation → review → gap analysis → plan → implement → test → documentation → certification) are mandatory. Never implement before inspecting. See `governance/GOV-003-REPOSITORY-FIRST-DEVELOPMENT.md` for the full policy.

## ADR-024 — Strongly Typed Identifier Strategy

**Status:** ACCEPTED
**Date:** 2026-07-30

All 12 aggregate roots use `AggregateRoot[str]` with plain UUID strings. Introduces generic `Identifier[T]` base class in the Shared Kernel. Each aggregate gets a concrete one-line subclass (ProgramId, EnrollmentId, GroupId, AssessmentId, LessonId, etc.). Foundation phase (SK-003A) creates the base class + concrete IDs with zero BC changes. Framework integrations (Pydantic, SQLAlchemy, JSON) deferred. See `ADR-024-Strongly-Typed-Identifier-Strategy.md`.

## ADR-025 — Shared Kernel API Freeze

**Status:** APPROVED
**Date:** 2026-07-31

The Shared Kernel public API is frozen effective immediately after Shared Kernel v1.1 certification. Covers Identifiers/StronglyTypedId, AuditInfo, ConcurrencyToken, ICurrentUser, IReadRepository, IIdGenerator, Guard, and DomainEventDispatcher. Bug fixes, performance/documentation improvements, internal refactoring, tests, infrastructure optimization, and dependency upgrades remain allowed. New components or public API modifications require the full process (Repository Audit → Architecture Proposal → ADR → Architecture Review → Implementation → Regression → Documentation → Certification). Breaking changes require a new major architecture version or an ADR-approved migration plan. Shared Kernel Program STATUS: COMPLETE — future focus: Identity & Access Management. See `docs/architecture/adr/ADR-025-shared-kernel-api-freeze.md`.

## ADR-026 — Identity Bounded Context

**Status:** APPROVED
**Date:** 2026-07-31

Defines the architectural boundaries of the Identity Bounded Context (Core Domain). Identity owns User, Role, RoleAssignment, Session, Credential, Authentication, Authorization, Permission policies, and the identity lifecycle. Identity does NOT own business role concepts (Person, Student, Teacher, Parent, Employee, etc.) — it references them through identifiers only. Dependency rules: other contexts depend on Identity; Identity never depends on another context (no cyclic dependencies). Integration via Identifiers, Domain Events, and Application Services — never direct Aggregate references; other contexts consume identity info through `ICurrentUser`, Identity queries, and events via ACL. Repositories owned by Identity only: `IUserRepository`, `IRoleRepository`, `IRoleAssignmentRepository`, `ISessionRepository`. Shared Kernel reuse limited to the 8 frozen components — no expansion (ADR-025); Identity-specific IDs stay local. Future features (OAuth2, OIDC, MFA, Device Trust, External Login Providers) remain inside Identity. Identity shall never become CRM/HR/Student Information/Personnel/Admissions. Next step: ID-002 Identity Domain Foundation. See `docs/architecture/adr/ADR-026-identity-bounded-context.md`.

## ADR-027 — Identity Tenant Strategy

**Status:** APPROVED
**Date:** 2026-08-01

Defines the tenant strategy for the Identity Bounded Context, resolving the TECH-002 architectural gap (10 live business routers still require `school_id` tenant scoping, which the certified identity adapter cannot yet supply). Ratifies **Option B — Global users; tenant membership expressed solely by `RoleAssignment(User × Tenant × Role)`**. Tenant = School (1:1, discovery A2). User is a global principal; a user may hold active role assignments in many tenants; cross-school identity is anchored by `person_id` (Admission BC, ADR-021). Email is globally unique (supersedes ID-001 D10/R6 per-tenant email assumption). No BC owns the School aggregate — Identity owns only the `TenantId` reference (Identity-local ID, ADR-025); a future School/Tenant BC is deferred. Roles are tenant-scoped by default (null tenant ⇒ system/global role, BR-AUTHZ-06/07, BR-ROLE-02); the `PermissionCode` catalog is global (ID-001 D3). JWT carries a `tenant_id` claim (active tenant) with a tenant-switch endpoint that re-issues the token (Option A + C); server-side resolution rejected. Sessions are global per principal and tracked per device — not per tenant. BCs resolve tenant context ambiently from `ICurrentUser.tenant_id` (frozen SK-004) — no direct Identity queries, the direct successor to legacy `school_id` scoping. Authorization impact (ID-007): active tenant is the evaluation scope; effective permissions are resolved per (user, active tenant); new contracts `IRoleAssignmentRepository.list_active_by_user_and_tenant`, tenant-parameterized `GetUserPermissions`/`CheckPermission`, `POST /tenants/switch`, `ListUserTenants`. Anti-corruption: Identity references Tenant/School by identifier with zero School data duplication. Governance only — zero code/schema/API changes. **Next: ID-007 — Authorization Engine.** See `docs/architecture/adr/ADR-027-identity-tenant-strategy.md`.

## Domain Ownership Summary

*(Refer to DOMAIN_OWNERSHIP_MATRIX.md for full details.)*

## ADR-036 — Subjects Domain Modernization Strategy

Resolves **every BCMP-009 Discovery finding** (R-1 delete rejected — no DELETE endpoint, no `subjects.delete` code, replacement = guarded deactivation; R-2 ORM `cascade="all, delete-orphan"` removed — certified Enrollment/Group rows can never be cascade-deleted; R-3 deactivate-guard 409 ConflictError when referenced by any non-terminal Enrollment or any Group; R-4 reference-only anchor contract — Enrollment/Group remain consumers only, frozen legacy `SubjectRepository` retained read-only (Finance frozen-reader precedent), zero certified-code changes; R-5 additive `tenant_id` (backfill = `school_id`, ADR-027) + `version`; R-6 `is_active` stored legacy-parity attribute, no invented status machine; R-7 seed family extended to super_admin + School Admin; R-8/R-9 recorded out of scope). Ratifies **Subjects BC** — canonical catalog = the live `subjects` table verbatim (13 columns, 0 rows; UNIQUE(school_id, code/name); FK→schools; single-writer); **lifecycle = `is_active` only** (soft-terminal deactivation replaces delete); **4 v1 events** (SubjectCreated/Updated/Deactivated/Activated — tenant_id mandatory, post-commit only, catalog-only); **additive persistence** on `subjects` only (tenant_id + version + index, single head preserved — no new tables/enums/drops); **repo standards = certified set** (scoped/commit-free/ConflictError/delete-guard/single-writer, zero-translation mapper); **permission family ratified** `subjects.view/create/update` — **no delete permission** (R-1); **D1 — NO ACL** (is_active/uniqueness carry no semantic divergence; zero-translation; ADR-033/034/035 precedent); **legacy retirement approved** (unmounted router + service + schemas retired ~434 LOC; frozen readers + catalog model retained; baseline **2,020 − 0 + N + 1**; OpenAPI 83 → 84 paths). Governance only — zero code/schema/commits. **Unblocks BCMP-009 (Subjects).** See `docs/architecture/adr/ADR-036-subject-domain-modernization.md`. *Correction note (2026-08-05, BCMP-009 implementation): the ADR's OpenAPI estimate was 83 → 84 paths; live post-implementation arithmetic is 83 → 85 paths / 113 → 117 methods (`/subjects` + `/subjects/{id}` = 2 new unique paths; ADR-036 text frozen untouched — see `verification/BCMP-009_IMPLEMENTATION_REPORT.md` §10).*
| ADR-038 | correction note | ADR-038 §11 batch-mode caption (native op.add_column; BCMP-011R shared sqlite chain parity verified) | 2026-08-07 |

## ADR-040 — Finance v1.1 Refunds AR Extension

**Status:** APPROVED → FROZEN (RT-1…RT-6 CONFIRMED 2026-08-10)
**Date:** 2026-08-10

Resolves the Phase-0 Discovery GO (`verification/FINANCE_V1_1_DISCOVERY_REPORT.md` — R-02 gap: paid contracts cannot cancel and no money-return fact exists) by ratifying **Option A — Minimal AR Refund Extension** (discovery Decision Matrix winner): refunds remain inside the certified **Accounts Receivable BC** (ADR-035/BCMP-008) — one additive table, zero changes to `financial_contracts`/`invoices`/`payments`; the certified cancellation guard survives as a **conditionalized** rule (409 unless ratified refunds cover all payments on the contract's invoices); invariants A-1…A-10 (positive amount, ≤ refundable, same-tenant, existing references, payment/invoice immutability, idempotency, stale-fail, auditability, no money from nothing); **ledger/double-entry/cash-management/payment gateway explicitly OUT** (§17 — any future accounting capability requires a separate ADR); 1 new event (`RefundRecorded`, tenant-aware post-commit, catalog-only); 2 new permission codes `finance.refund_view`/`finance.refund_create` (canonical seed 90 → 92 at implementation; Teacher unchanged); tenant isolation from `ICurrentUser` only. **Six Board decisions ratified at v1.1 defaults with ratification items RT-1…RT-6** (full refund ≤ refundable per invoice; single-step authorization; free-text reason; recording-only returns — no money execution; invoice status unchanged; refund-then-cancel ordering) — each business component marked UNKNOWN / BOARD DECISION REQUIRED pending Board confirmation. **Implementation NOT AUTHORIZED** (RT-1…RT-6 confirmation + separate implementation authorization required; BCMP-cycle numbering governance note — Scheduling remains NOT AUTHORIZED). Governance-only — zero code/schema/migrations/commits. **Lifts ADR-022-N4 + C9 (refunds) deferral.** See `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md`. **Ratification closing (2026-08-10): RT-1…RT-6 all CONFIRMED by the ARB ratification review (`verification/ADR_040_RATIFICATION_REVIEW.md`) — ADR-040 APPROVED → FROZEN; implementation eligible for, but NOT granted, a separate authorization.**
## ADR-041 — Teacher Domain Modernization Strategy

**Status:** APPROVED → FROZEN (RT-1…RT-9 CONFIRMED by Board 2026-08-11)
**Date:** 2026-08-11

Resolves the POST-BCMP-014 roadmap decision (selected Teacher BC Phase-0 Discovery — `verification/TEACHER_BCMP_PHASE0_DISCOVERY.md`, 20 sections, exit GO) by ratifying **Option A — In-place Teacher Modernization** (Phase-0 Decision Matrix: A 41 / B 34 / C 32 / D 30 — D rejected on additive discipline ADR-028 §12 + TECH-004 contract preservation + zero evidence of redesign benefit): teachers is the **last tenant-less legacy table** (9 columns; no tenant_id/version/is_active; byte-original since `ff5db1e83255`; the ADR-028 mirror applied to every other legacy table in BCMP-009…012 was never applied); tenant is join-derived via `users.school_id` (certified TECH-004 behavior, legacy placement); Identity is authoritative for authentication/credentials/status/roles/membership (login reads identity tables only; `LEGACY_AUTH_DISABLED_HASH` sentinel never consulted — verified); **verified defect R-01**: DELETE removes teacher + legacy anchor but the Identity principal stays ACTIVE with live Teacher permissions (TECH-004 R-02/INFO-03 — orphan principal with live perms); 0 FK consumers (lessons snapshot strings by design; dev rows teachers 0 / users 1 / schools 1 / lessons 0). Boundary ratified: Teacher owns business/profile representation + lifecycle per Board policy; Identity owns auth/credentials/status/roles/membership/claims; legacy `users` row = **IDENTITY/LEGACY ANCHOR retained** until implementation proves a safe retirement/replacement path. Tenant target: additive `teachers.tenant_id` (backfill from school_id-derived tenant) + `version` + tenant index — ADR-028 pattern, 5× precedent; single Teacher aggregate, no sub-aggregates, no state machine; API contract 2 paths / 5 methods preserved, no tenant_id/version exposure; additive migration, single Alembic head, no destructive drops, roundtrip-verified at implementation; ledger/scheduling/workflow/Universal Person/payment gateway explicitly OUT (§18). **Nine ratification items RT-1…RT-9** (RT-1 DELETE vs deactivation; RT-2 post-delete authentication; RT-3 role survival; RT-4 profile ownership; RT-5 reactivation semantics; RT-6 is_active reporting source; RT-7 permission deltas; RT-8 modernization scope — all **UNKNOWN / BOARD DECISION REQUIRED**; RT-9 additive migration guard **CONFIRMED** as evidence-backed architecture discipline). **Implementation NOT AUTHORIZED** (RT-1…RT-9 ratification + separate authorization required). Governance-only — zero code/schema/migrations/tests/API/seed/commits. **BCMP-013 Scheduling remains NOT AUTHORIZED.** See `docs/architecture/adr/ADR-041-teacher-domain-modernization.md`.

**Ratification closing (2026-08-11): RT-1…RT-9 all CONFIRMED by the Board ratification decision (`verification/ADR_041_BOARD_RATIFICATION.md`) — RT-1 deactivation (soft-terminal, DELETE retired → 405), RT-2 SUSPENDED via existing DeactivateUserCommand (credentials deactivated, auth blocked), RT-3 role/membership preserved inert while SUSPENDED, RT-4 Teacher BC owns profile (legacy `users` row = IDENTITY/LEGACY ANCHOR retained), RT-5 same-record reactivation (ACTIVE + credentials restored), RT-6 `Teacher.is_active` authoritative reporting source, RT-7 `teachers.delete` retired (no architectural delta), RT-8 additive modernization scope, RT-9 additive migration guard (single head `c2a3b4c5d6e7`, roundtrip-verified); ADR-041 FROZEN; implementation ELIGIBLE for, but NOT granted, a separate authorization. See `docs/architecture/adr/ADR-041-teacher-domain-modernization.md`.

## ADR-042 — Teaching Event Contract v2 (tenant_id on Integration Events)

**Status:** APPROVED — awaiting ARB ratification (Constitution §12)
**Date:** 2026-08-12

Ratifies **Teaching Event Contract v2**: the three Teaching integration events (`UnitCompleted`, `LevelMidpoint`, `LevelCompleted`) evolve `event_version` **1 → 2** by adding **`tenant_id`** — a non-breaking minor event-version bump per TEACH-002 (added payload field rule). Tenant source = authenticated `ICurrentUser.tenant_id` (JWT, ADR-027) → `get_current_tenant` (403-guard) → application-layer constructor injection → `_enrich_tenant` (post-commit, pre-publish); Lesson aggregate remains tenant-free (zero HTTP/JWT in domain; diff vs HEAD = 0 lines); six internal Teaching events remain v1 tenant-free; no schema/migration/API change. Preceded by RFC-001 (`verification/RFC-001_TEACHING_EVENT_CONTRACT_V2.md`) and the Architecture Review (`verification/ARCHITECTURE_REVIEW_RFC001_TEACHING_EVENT_V2.md` — **ARCHITECTURALLY APPROVED WITH CONDITIONS**; Q1–Q10 PASS/CONDITIONAL; 0 blockers; conditions C-1 future-transport replay semantics, C-2 future-consumer v2-catalog adoption). **Governance-sequence fact recorded:** the implementation pre-existed the formal RFC → Architecture Review → ADR chain (R-01 governance-sequence gap, process non-conformance, not technical failure); **this ADR does not retroactively authorize the implementation**; future changes must follow RFC → Architecture Review → ADR → Implementation. Event versioning is independent from product release SemVer; a future release containing this change is **MAJOR-classified** (VERSIONING_POLICY.md) — release NOT authorized; ARB ratification pending; P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT. See `docs/architecture/adr/ADR-042-teaching-event-contract-v2.md`.

**Board ratification closing (2026-08-12): ARB-RATIFIED — Board decision `verification/ADR_042_BOARD_RATIFICATION.md` (Decision: RATIFIED, with existing conditions C-1 and C-2 preserved open; R-01 historical governance-sequence non-conformance preserved; no retroactive authorization claimed). ADR-042 APPROVED → ARB-RATIFIED. Release NOT AUTHORIZED; Release Certification NOT SATISFIED; BCMP-013 Scheduling NOT AUTHORIZED. Next governance act: RELEASE CERTIFICATION PLANNING (separate act).**
