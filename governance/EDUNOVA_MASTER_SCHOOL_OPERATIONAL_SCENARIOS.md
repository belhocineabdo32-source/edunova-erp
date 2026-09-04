# EDUNOVA MASTER SCHOOL OPERATIONAL SCENARIOS

**Type:** Governance documentation + business-flow audit (authoritative operational scenario map; documentation-only — no capability change) · **ADR-044 RATIFIED 2026-08-15 (architecture direction only — no scenario capability is implemented by ratification)**
**Date:** 2026-08-15
**Classification authority:** `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` (EXISTING · IMPLEMENTED · CONFIGURABLE · POLICY · WORKFLOW · RBAC · DEFERRED · PROPOSED · OPEN · SUPERSEDED)
**Source-of-truth hierarchy:** ratified governance decisions → Blueprint Business Decisions/ADRs/domain specs → policy catalogs/MVP scenarios → erp implementation evidence → frontend exposure evidence
**Rule:** every claim is repository-derived; conversation-only ideas are classified OPEN/PROPOSED; nothing here invents a business rule or resolves an OPEN decision.

---

## 1. Core Lifecycle (Master Scenario)

```
PROSPECT → PLACEMENT TEST → LEVEL DECISION → REGISTRATION → STUDENT → ENROLLMENT
  → GROUP → SCHEDULE → LESSONS → ATTENDANCE → ASSESSMENT → LEVEL COMPLETION
  → PROMOTION/REPEAT → NEXT LEVEL → BOOK PACKAGE/MATERIALS → FINANCE → HISTORY
```

| Lifecycle stage | Source of truth | Status (current truth) |
|---|---|---|
| Prospect | ADR-007/BD-010; ADMISSION_PIPELINE/STATE_MACHINE (blueprint) | DESIGNED — blueprint pipeline states (WAITING/CONTACT_SCHEDULED/CONTACTED/CONFIRMED/DEFERRED/DECLINED) NOT in erp; erp surface = registration requests (NEW→ENROLLED/CANCELLED) |
| Placement test | BD-029/BR-002 (per-Program placement tests) | DESIGNED — NOT in erp (no placement endpoint/type; ADR-034 assessment freeze rejects types) |
| Level decision | ADR-007 (Suggested Level/Group) | DESIGNED — NOT in erp |
| Registration | ADR-007; erp admission-requests | IMPLEMENTED (create/cancel/enroll/notes) |
| Student | ADR-037 | IMPLEMENTED (CRUD, no delete) |
| Enrollment | ADR-029 | IMPLEMENTED (11-state lifecycle) |
| Group | ADR-013/030 | IMPLEMENTED (CRUD + status matrix) |
| Schedule | BD-006/ADR-014 | DESIGNED — scheduling BC not wired; erp sessions are Attendance-owned (ADR-032 anchor) |
| Lessons | ADR-041/BCMP-015 | IMPLEMENTED (full lifecycle) |
| Attendance | ADR-032 + current ratified actor decision | IMPLEMENTED (records/sessions); actor = Reception/Admission (Teacher view-only) |
| Assessment | ADR-034 | IMPLEMENTED (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED + results) |
| Level completion | BD-018/BR-056/ADR-020 D5 | DESIGNED — NOT implemented (needs Teaching progress + Assessment linkage) |
| Promotion / Repeat | ADR-029 (enrollment promote; repeat state) | PARTIAL — enrollment promote endpoint implemented; level-promotion policy parameters OPEN |
| Next level / Book package | BD-002/003/ADR-002 | DESIGNED — books NOT implemented |
| Finance | ADR-035/040 | IMPLEMENTED (contracts/invoices/payments/refunds); group pricing NOT implemented |
| History | BD-009; version tokens | PARTIAL — version columns implemented; PriceSnapshot DEFERRED |

---

## 2. Scenario Catalog

Format key: each scenario lists SOURCE · RULES · CONFIG/POLICY · WORKFLOW · RBAC · BACKEND · FRONTEND · STATUS · GAP. All statuses per the Master Matrix.

### A. PROSPECT / ADMISSION

**A1 — New prospect / Inquiry** · ACTOR: Reception/Admission staff
- SOURCE: ADR-007, BD-010, ADMISSION_PIPELINE (INQUIRY→WAITING→CONTACT_SCHEDULED→CONTACTED→CONFIRMED)
- RULES: BR-001…BR-005 (blueprint); WORKFLOW: blueprint pipeline (workflow engine NOT wired)
- RBAC: admission.view/create/cancel/enroll
- BACKEND: erp = `POST /admission-requests` (first_name/last_name/program_id/level_id/student_id?) — registration request; **no inquiry/contact/waiting states**
- FRONTEND: Admissions list + form + detail
- STATUS: DESIGNED (blueprint) / PARTIAL (erp registration only)
- GAP: `BACKEND_MISSING` (pipeline states) + `GOVERNANCE_REQUIRED` if the blueprint pipeline must become operational
- OPEN: are prospect/inquiry/contact steps in scope for the operational product?

**A2 — Placement test** · ACTOR: Admission staff
- SOURCE: BD-029/BR-002 (per-Program placement tests); ASSESSMENT_DOMAIN_SPEC (blueprint)
- BACKEND: NOT in erp (ADR-034 rejected assessment types incl. placement)
- STATUS: DESIGNED · GAP: `BACKEND_MISSING` (or `GOVERNANCE_REQUIRED` to ratify a placement surface)
- OPEN: placement scoring, pass thresholds, A1/A2/B1/B2/C1 mapping (blueprint scenario) — parameters OPEN

**A3 — Suggested level / Suggested group** · SOURCE: ADR-007 · STATUS: DESIGNED · GAP: `BACKEND_MISSING` · OPEN: suggestion algorithm/inputs

**A4 — Registration / Admission decision** · ACTOR: Admission staff
- BACKEND: `POST /admission-requests` → NEW; `POST /admission-requests/{id}/cancel` → CANCELLED (terminal); `POST /admission-requests/{id}/enroll` → ENROLLED (terminal, requires an existing enrollment row — ADR-033 §8)
- FRONTEND: Admissions list/form/detail (cancel + enroll with existing-enrollment selector)
- STATUS: IMPLEMENTED
- GAP: `UX_ONLY` — admission→enrollment link absent (P2 from Full UX Audit)

**A5 — Waiting list** · SOURCE: ADR-007/ADMISSION_PIPELINE (Waiting Policy) · STATUS: DESIGNED · GAP: `BACKEND_MISSING` · OPEN: waiting-list policy parameters

**A6 — Admission → Enrollment (cross-domain)** · SOURCE: MVP scenarios #36 (Planned: auto-create Enrollment on CONFIRMED→ENROLLED; subscriber MISSING)
- STATUS: DESIGNED/PLANNED — erp enroll action references an EXISTING enrollment (manual); auto-pipeline not implemented
- GAP: `BACKEND_MISSING` (event subscriber)

### B. STUDENT CREATION

**B1 — Create/update student** · SOURCE: ADR-037 · RULES: extra=forbid; no delete (deactivation lifecycle)
- RBAC: students.create/update/view
- BACKEND: `POST/GET/PUT /students` · FRONTEND: Students list/form/detail
- STATUS: IMPLEMENTED · GAP: `UX_ONLY` (search input misleading — backend ignores `search`)

**B2 — Student identity/contact/lifecycle** · STATUS: IMPLEMENTED (fields per ADR-037; ACTIVE/SUSPENDED/GRADUATED/TRANSFERRED status display; no status machine) · GAP: none material

### C. ENROLLMENT

**C1 — Create enrollment** · SOURCE: ADR-029 · RBAC: enrollments.create · BACKEND: `POST /enrollments` (student/subject/program/level + optional group + initial status PENDING/WAITING_PLACEMENT/WAITING_PAYMENT) · FRONTEND: EnrollmentForm (`/students/:id/enroll`) · STATUS: IMPLEMENTED

**C2 — Activate enrollment** · BACKEND: `POST /enrollments/{id}/activate` (invariant: group must be assigned) · FRONTEND: row action · STATUS: IMPLEMENTED · GAP: `UX_ONLY` (P1 — Activate shown without group leads to opaque invariant error; assign-group endpoint unexposed)

**C3 — Pause / Resume** · BACKEND: `POST /enrollments/{id}/pause|resume` · FRONTEND: row actions (Resume for PAUSED) · STATUS: IMPLEMENTED

**C4 — Promote** · BACKEND: `POST /enrollments/{id}/promote` {next_level_code, next_level_name?} · FRONTEND: row action (prompt) · STATUS: IMPLEMENTED · GAP: `UX_ONLY` (window.prompt)

**C5 — Withdraw / Fail / Complete / Cancel** · BACKEND: `POST /enrollments/{id}/withdraw|fail|complete|cancel` (withdraw/fail/cancel accept reason?) · FRONTEND: row actions with confirmations · STATUS: IMPLEMENTED

**C6 — Multi-program enrollment** · SOURCE: BD-028 · STATUS: IMPLEMENTED (per-subject enrollments; no uniqueness blocking) · GAP: none

**C7 — Group assignment / transfer** · BACKEND: `POST /enrollments/{id}/assign-group|transfer-group` (exist) · FRONTEND: NOT exposed · STATUS: IMPLEMENTED (backend) / frontend MISSING · GAP: `UX_ONLY`

**C8 — Enrollment history** · SOURCE: ADR-029 (version + terminal states preserved) · STATUS: IMPLEMENTED (version tokens; state history via terminal statuses) · GAP: `UX_ONLY` (no history timeline UI)

### D. GROUP

**D1 — Create group** · SOURCE: ADR-013/030 · RBAC: groups.create · BACKEND: `POST /groups` (code/name/capacity/refs/status default PLANNING) · FRONTEND: GroupForm · STATUS: IMPLEMENTED

**D2 — Configure capacity** · BACKEND: min/max_capacity (min≤max enforced) · STATUS: IMPLEMENTED · GAP: `UX_ONLY` (capacity edit via group edit form)

**D3 — Configure schedule / assign teacher (group-level)** · SOURCE: GROUP_AGGREGATE_SPEC (Group owns schedule + teacher) · BACKEND: NOT in erp group surface · STATUS: DESIGNED · GAP: `BACKEND_MISSING` (design exists; erp group has no schedule/teacher fields — lessons carry teacher)

**D4 — Group status lifecycle** · BACKEND: `POST /groups/{id}/status` (matrix PLANNING→OPEN→ACTIVE/PAUSED→COMPLETED→ARCHIVED) · FRONTEND: transition bar · STATUS: IMPLEMENTED · GAP: `UX_ONLY` (delete intentionally absent; lifecycle replaces it)

**D5 — Assign student to group / transfer** · SOURCE: enrollment assign/transfer endpoints · STATUS: IMPLEMENTED (backend) / NOT exposed · GAP: `UX_ONLY`

**D6 — Merge recommendation** · SOURCE: MVP scenario #28 (🔶 partial) · STATUS: DESIGNED/PARTIAL · GAP: `BACKEND_MISSING` · OPEN: merge criteria

### E. BOOKS / MATERIALS

**E1 — Determine required book package (per Level)** · SOURCE: BD-002/003/ADR-002 (book links at Level) · STATUS: DESIGNED — **NOT IMPLEMENTED** (no book tables/entities) · **RATIFIED DIRECTION (ADR-044): one publisher source book may yield distinct school operational book products (one per Level/scope); MAS profile ratified as school-specific — implementation still a gap**
**E2 — Book sale / book price / purchase history / materials / activities** · STATUS: NOT IMPLEMENTED · GAP: `BACKEND_MISSING` + `GOVERNANCE_REQUIRED` (books/materials/activities are a new capability family)
- BUSINESS REQUIREMENT (documented): new Level may require a new Book Package.
- CURRENT CAPABILITY: none. **Do NOT claim book sales are implemented.**

### F. TEACHING

**F1 — Schedule lesson** · RBAC: teaching.create · BACKEND: `POST /lessons` (group/lesson_number/program_code/level_code/teacher_id+name/unit_number/date/start) · FRONTEND: LessonForm (teacher selector from server) · STATUS: IMPLEMENTED
**F2 — Start / Complete** · BACKEND: `POST /lessons/{id}/start|complete` · FRONTEND: LessonView · STATUS: IMPLEMENTED
**F3 — Cancel / Postpone / Reschedule** · BACKEND: `POST /lessons/{id}/cancel|postpone|reschedule` · FRONTEND: actions (POSTPONED→SCHEDULED via reschedule) · STATUS: IMPLEMENTED
**F4 — Substitute teacher / note** · BACKEND: `PUT /lessons/{id}/teacher` (substitute semantics), `POST /lessons/{id}/note` · FRONTEND: implemented · STATUS: IMPLEMENTED
**F5 — Teaching progress (Group/Student)** · SOURCE: BD-017/BR-053 · STATUS: DESIGNED · GAP: `BACKEND_MISSING` · OPEN: progress model parameters

### G. ATTENDANCE

**G1 — New attendance session** · RBAC: attendance.create · BACKEND: `POST /sessions` (group/starts_at/duration/room/…) · FRONTEND: SessionForm · STATUS: IMPLEMENTED
**G2 — Record attendance** · RBAC: attendance.record · BACKEND: `POST /attendance` {enrollment_id, session_id, status: present|late|absent|excused} (invariants: enrollment ACTIVE 409, group-match 422, unique (enrollment, session) 409) · FRONTEND: Attendance record form (ACTIVE-enrollment gating) · STATUS: IMPLEMENTED
**G3 — Duplicate rejection** · STATUS: IMPLEMENTED (409)
**G4 — Actor: Teacher attempting to record** · CURRENT RATIFIED TRUTH: **Teacher = view only (no attendance.record)** → direct API 403 (verified); frontend hides record form. Superseded history: ADR-003 (Reception) → ADR-021/BD-023 (Teacher primary) → current decision (2026-08-15).
**G5 — Actor: Reception/Admission recording** · RBAC via custom Receptionist role (attendance.view/create/record) — runtime-customizable · STATUS: IMPLEMENTED
**G6 — Late / absent / excused** · STATUS: IMPLEMENTED (enum values) · thresholds/justified-absence policy: **OPEN** (no policy defined)
**G7 — Corrections** · SOURCE: ADR-032 — correction/publish machinery REJECTED (vocabulary freeze) · STATUS: SUPERSEDED (island lifecycle retired) · GAP: `GOVERNANCE_REQUIRED` if corrections are desired operationally

### H. ASSESSMENT

**H1 — Create / Start / Complete / Publish** · RBAC: assessment.create/update/result · BACKEND: `POST /assessments` (roster), `/{id}/start|complete|publish` · FRONTEND: implemented · STATUS: IMPLEMENTED
**H2 — Record results / grade** · RBAC: assessment.grade · BACKEND: `POST /assessments/{id}/results` (score Decimal(6,2), grade ≤2, PASS|FAIL) · FRONTEND: grade form · STATUS: IMPLEMENTED
**H3 — Reschedule / Reopen / Notes** · STATUS: IMPLEMENTED
**H4 — Assessment configuration / trigger configuration** · SOURCE: BD-019/021; **rejected vocabulary in ADR-034 (types, group trigger config)** · STATUS: SUPERSEDED/DEFERRED · GAP: `GOVERNANCE_REQUIRED` to reintroduce any type/trigger surface

### I. LEVEL COMPLETION

**I1 — Units completed + unit tests passed + final assessment passed → Level completion** · SOURCE: BD-018/BR-056/ADR-020 D5 (cross-domain invariant) · STATUS: DESIGNED — NOT IMPLEMENTED (no unit structure; no workflow wiring; no level-completion endpoint) · GAP: `BACKEND_MISSING` · OPEN: promotion parameters (PromotionPolicy params undefined)

### J. FINANCE

**J1 — Contract** · RBAC: finance.contract_create · BACKEND: `POST /finance/contracts` (enrollment anchor; currency default DZD; base/discount/fee; issues first invoice) · FRONTEND: ContractForm · STATUS: IMPLEMENTED
**J2 — Invoice** · BACKEND: issued with contract; `GET /finance/invoices` + `/{id}` (amount/balance/status PENDING→PARTIALLY_PAID→PAID) · FRONTEND: implemented · STATUS: IMPLEMENTED
**J3 — Tuition / book fees / materials / activities pricing** · GROUP pricing NOT implemented (R-7); contract amounts manual · STATUS: DESIGNED/DEFERRED · GAP: `BACKEND_MISSING` (group price) + `DEFERRED` (PriceSnapshot)
**J4 — Payment** · RBAC: finance.payment_record · BACKEND: `POST /finance/invoices/{id}/payments` (amount ≤ balance; methods CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET) · FRONTEND: implemented · STATUS: IMPLEMENTED
**J5 — Refund** · RBAC: finance.refund_create · BACKEND: `POST /finance/refunds` (recording only; reason + idempotency key) · FRONTEND: implemented · STATUS: IMPLEMENTED
**J6 — Billing/refund policy parameters** · SOURCE: POLICY_CATALOG (Finance 3, partial) · STATUS: OPEN (parameters undefined)
**J7 — Cash session policy** · SOURCE: ADR-035 — REJECTED · STATUS: SUPERSEDED · GAP: `GOVERNANCE_REQUIRED` if ever reintroduced
**J8 — Delinquency / credit** · STATUS: OPEN

### K. TEACHER

**K1 — Create/update teacher** · RBAC: teachers.create/update · BACKEND: `POST/GET/PUT /teachers` · FRONTEND: implemented · STATUS: IMPLEMENTED
**K2 — Activate/deactivate** · BACKEND: PUT is_active (identity SUSPENDED coordination) · FRONTEND: lifecycle buttons · STATUS: IMPLEMENTED
**K3 — Assignment to group** · DESIGNED (Group owns teacher per GROUP_AGGREGATE_SPEC) · NOT IMPLEMENTED · GAP: `BACKEND_MISSING`
**K4 — Lesson teacher / substitute** · IMPLEMENTED (lesson surface)
**K5 — Compensation configuration / payroll** · SOURCE: "No payroll" (boundary reviews); payroll → HR/Personnel BC (future) · STATUS: **NOT IMPLEMENTED — DEFERRED** · GAP: `GOVERNANCE_REQUIRED` (new BC) · **Do NOT claim payroll is implemented.**

### L. ROLES / PERMISSIONS (operational persona scenarios)

- **Super Admin** (56 codes): full operational access; verified end-to-end.
- **School Admin** (56 codes): full operational access (all modules).
- **Teacher** (6 codes: students.view/update, teachers.view, attendance.view, teaching.view/update): lessons + read-only attendance; direct attendance-record → 403 (verified).
- **Reception/Admission staff**: custom role (attendance.view/create/record + admission.*) via runtime POST /api/v1/roles + tenant-scoped assignment (verified Receptionist example).
- **Custom tenant roles**: runtime-customizable; user-level customization preserved.
- **Finance/Cashier**: no dedicated canonical role in the seed — finance codes available via custom roles (OPEN whether a canonical cashier role is needed — `GOVERNANCE_REQUIRED` if so).
- **Student/parent portals**: NOT defined in the erp (roadmap Phase 2 portal modules) — do NOT invent.

### M. CONFIGURATION

| Item | Repository surface | Status |
|---|---|---|
| Programs | CRUD (programs.*) | IMPLEMENTED |
| Levels | CRUD (levels.*) | IMPLEMENTED |
| Groups | CRUD + capacity/status | IMPLEMENTED (price/schedule/teacher config missing — BACKEND_MISSING/DESIGNED) |
| Pricing | contract amounts manual; no group price | DESIGNED/DEFERRED |
| Books | none | NOT IMPLEMENTED |
| Teachers | CRUD + lifecycle | IMPLEMENTED (group assignment missing) |
| Schedules | none (sessions ad-hoc) | DESIGNED |
| Assessment configuration | single catalog; no types/triggers | SUPERSEDED/DEFERRED |
| Policies | POLICY_CATALOG parameters (Program 2/Enrollment 2/Admission 1/Finance 3 partial) | OPEN (parameters undefined) |
| Roles/Permissions | identity APIs + seed | IMPLEMENTED (runtime-customizable) |

---

## 3. The 30 School-Business Questions (explicit answer or OPEN)

| # | Question | Repository answer |
|---|---|---|
| 1 | How does a prospect enter the school? | erp: admission-request (registration) — blueprint inquiry pipeline DESIGNED; **OPEN** whether inquiry/contact steps are operational scope |
| 2 | How is placement performed? | **OPEN** (blueprint placement tests not implemented; parameters OPEN) |
| 3 | How is the level decided? | **OPEN** (suggested level DESIGNED only) |
| 4 | How does registration happen? | IMPLEMENTED (admission-request create) |
| 5 | When does a Prospect become a Student? | **OPEN** (no automated prospect→student transition; admission enroll references an existing enrollment/student) |
| 6 | When is Enrollment created? | IMPLEMENTED (manual, per subject) |
| 7 | When is Enrollment activated? | IMPLEMENTED (activate endpoint; invariant: group assigned) |
| 8 | How is the student assigned to a Group? | IMPLEMENTED at create (optional group); assign-group endpoint exists, UI missing |
| 9 | How does a student transfer to another Group? | transfer-group endpoint exists, UI missing (`UX_ONLY`) |
| 10 | How is the Group price determined? | **OPEN/DESIGNED** (Group owns pricing per BR-FIN-035; no price field) |
| 11 | How are teacher assignments determined? | Lesson-level implemented; group-level DESIGNED |
| 12 | How is teacher compensation determined? | **OPEN/DEFERRED** (no payroll) |
| 13 | Does the school know whether a student needs books? | **OPEN** (no book package implemented) |
| 14 | When is a new Book Package required? | DESIGNED (per-Level links, ADR-002) — not implemented |
| 15 | How is a book sold? | **OPEN** (not implemented) |
| 16 | How is tuition invoiced? | IMPLEMENTED (contract issues invoice; amounts manual) |
| 17 | How is payment recorded? | IMPLEMENTED (6 methods, balance rule) |
| 18 | How are refunds handled? | IMPLEMENTED (recording only; idempotency; no money movement) |
| 19 | Who records attendance? | **Reception/Admission** (current ratified); Teacher view-only |
| 20 | Who can correct attendance? | **OPEN** (corrections machinery rejected in ADR-032 — governance required to reintroduce) |
| 21 | How is late/absence determined? | Enum implemented (present/late/absent/excused); thresholds **OPEN** |
| 22 | How is assessment configured? | IMPLEMENTED (single catalog); types/triggers **SUPERSEDED/DEFERRED** |
| 23 | How is level completion determined? | **OPEN/DESIGNED** (invariant BR-056 not implemented) |
| 24 | How does promotion work? | Enrollment promote implemented; level-promotion policy **OPEN** |
| 25 | How does repeat work? | **OPEN** (no repeat surface in erp) |
| 26 | How does a student leave a group? | Withdraw/cancel/complete implemented (enrollment-level); group-level departure **OPEN** |
| 27 | How is historical data preserved? | Version tokens + terminal states; financial snapshots **DEFERRED** |
| 28 | Which rules can the school administrator configure? | Roles/permissions (runtime); group capacity/status; contract amounts; **pricing/books/schedules/assessment-config NOT configurable today** |
| 29 | Which rules require governance decisions? | Books/materials/activities, group pricing implementation, attendance corrections, assessment types/triggers, payroll, reports/analytics/notifications, placement pipeline, promotion/repeat parameters |
| 30 | Which capabilities are currently missing? | See §6 Gap classification |

---

## 4. Special Sections

### 4.1 Book / Level scenario (requirement vs implementation)
- BUSINESS REQUIREMENT (documented): progressing to a new Level may require that Level's Book Package (BD-002/003/ADR-002 — links at Level).
- CURRENT IMPLEMENTATION: **none** — no book tables/entities; no sale/purchase; no price.
- Classification: `BACKEND_MISSING` + `GOVERNANCE_REQUIRED` (new capability family).

### 4.2 Pricing scenario (Group owns; Finance consumes)
- Group owns operational pricing (BD-005; BR-FIN-035 — Finance never sets prices).
- Finance consumes pricing at invoice time (design); GroupPriceSet → future invoices (designed; no producer).
- CURRENT IMPLEMENTATION: **none** (no group price; contract amounts manual; PriceSnapshot DEFERRED — BD-026).
- Multiple future pricing models: `PROPOSED/OPEN` — not invented.

### 4.3 Non-language programs (Mathematics / Cooking / Pastry)
- **OPEN BUSINESS MODEL QUESTIONS** (do NOT answer): Should Mathematics use Levels, Courses, or another structure? Same for Cooking and Pastry. Whether BR-061's one-or-more-Levels invariant applies. Whether per-Level book packages apply. Whether group-based pricing/operations apply.
- Source: no authoritative project document defines these programs (Master Matrix §7 — OPEN).

### 4.4 Attendance actor scenario
- CURRENT RATIFIED: Reception/Admission records; Teacher view-only (attendance.view; no attendance.record/teaching.record_attendance). Direct teacher record → 403 (verified live + tests).
- HISTORICAL (superseded, preserved): ADR-003 "Reception records" (terminology error) → ADR-021/BD-023 "Teacher records primarily; Admission exceptions" → **current decision (2026-08-15)**.
- Corrections/publish machinery: rejected vocabulary (ADR-032) — see §6.

---

## 5. Cross-Domain Scenarios (implemented vs designed vs deferred vs open)

| # | Cross-domain flow | Status |
|---|---|---|
| 1 | Admission → Enrollment | PARTIAL (manual enroll-action referencing an existing enrollment; auto-pipeline PLANNED — subscriber missing) |
| 2 | Enrollment → Group | IMPLEMENTED (create with optional group; assign/transfer endpoints exist, UI missing) |
| 3 | Group → Teaching | PARTIAL (lessons reference group; group-owned teacher/schedule config missing) |
| 4 | Teaching → Attendance | SUPERSEDED (ADR-032: attendance anchors to `learning_sessions`, not lessons; no lesson bridge) |
| 5 | Teaching → Assessment | DESIGNED (unit-completion signal BD-022 — not implemented) |
| 6 | Assessment → Level completion | DESIGNED (BR-056 — not implemented) |
| 7 | Level completion → Promotion | OPEN/DESIGNED (policy params undefined) |
| 8 | Promotion → New Level | PARTIAL (enrollment promote endpoint; next-level book package missing) |
| 9 | New Level → Book package | DESIGNED — not implemented |
| 10 | Enrollment → Finance | IMPLEMENTED (contract anchored to enrollment) |
| 11 | Group pricing → Finance | DESIGNED — not implemented (no price producer) |
| 12 | Student → Finance | PARTIAL (contract per enrollment; no student finance hub — `UX_ONLY`) |
| 13 | Attendance → Finance | OPEN (no authoritative consumption source in erp) |
| 14 | RBAC → Operational capability | IMPLEMENTED (permission-gated; runtime-customizable roles) |

---

## 6. Implementation Gap Classification (all gaps by class)

| Class | Items |
|---|---|
| UX_ONLY | enrollment assign/transfer UI · per-contract refunds list UI · admission→enrollment link · id-only displays · dashboard counts · search-input misleadingness · window.prompt reasons · enrollment history timeline |
| BACKEND_MISSING | placement test/inquiry/waiting pipeline · suggested level/group · group price field + GroupPriceSet · group schedule/teacher config · teaching progress (group/student) · level completion · book package/sale · assessment types/triggers (reintroduction) · attendance corrections · workflow engine wiring · reports/analytics/notifications · merge recommendation |
| CONFIGURATION_MISSING | pricing/books/schedules/assessment-config surfaces absent (no config surface) |
| POLICY_UNDEFINED | attendance thresholds + justified absence · billing/discount/refund policy parameters · promotion/repeat parameters · placement parameters · group-merge criteria |
| GOVERNANCE_REQUIRED | books/materials/activities capability · payroll/HR BC · attendance corrections reintroduction · assessment types/triggers · reports/analytics/notifications · cashier canonical role (if desired) · program "zero-or-more levels" wording vs BR-061 |
| DEFERRED | PriceSnapshot (BD-026) · refund coordination (BD-027) · scheduling BC · teaching progress · level completion · portal modules (Phase 2) |
| OPEN | Mathematics/Cooking/Pastry structure · prospect→student transition · group-price determination inputs · level-decision algorithm · repeat semantics · delinquency/credit · book purchase |

---

## 7. Scenario Coverage Matrix

| Scenario | Source truth | Backend | Frontend | Config | Policy | RBAC | Status | Gap |
|---|---|---|---|---|---|---|---|---|
| Prospect/Inquiry | ADR-007/PIPELINE | — | — | — | WaitingPolicy | admission.* | DESIGNED | BACKEND_MISSING |
| Placement test | BD-029 | — | — | per-Program (design) | PlacementPolicy | admission.* | DESIGNED | BACKEND_MISSING |
| Registration/Decision | ADR-007/033 | ✓ | ✓ | — | — | admission.view/create/cancel | IMPLEMENTED | UX_ONLY (enrollment link) |
| Waiting list | ADR-007 | — | — | — | WaitingListPolicy | — | DESIGNED | BACKEND_MISSING |
| Student CRUD | ADR-037 | ✓ | ✓ | — | — | students.* | IMPLEMENTED | UX_ONLY (search) |
| Enrollment lifecycle | ADR-029 | ✓ | ✓ | — | EnrollmentPolicy (params OPEN) | enrollments.* | IMPLEMENTED | UX_ONLY (assign/transfer UI) |
| Group CRUD+lifecycle | ADR-013/030 | ✓ | ✓ | capacity/status | GroupCreation/Capacity/PriceModification | groups.* | IMPLEMENTED | BACKEND_MISSING (price) |
| Books/Materials | ADR-002 | — | — | — | PricePolicy | — | DESIGNED | BACKEND_MISSING/GOVERNANCE |
| Lessons lifecycle | ADR-041 | ✓ | ✓ | — | — | teaching.* | IMPLEMENTED | — |
| Teaching progress | BD-017 | — | — | — | — | — | DESIGNED | BACKEND_MISSING |
| Attendance record | ADR-032 | ✓ | ✓ | — | (0 policies) | attendance.record | IMPLEMENTED | POLICY_UNDEFINED (thresholds) |
| Attendance actor | current decision | ✓ | ✓ | RBAC roles | — | RBAC | IMPLEMENTED | — |
| Assessment lifecycle | ADR-034 | ✓ | ✓ | — | (0 policies) | assessment.* | IMPLEMENTED | — |
| Level completion | BD-018 | — | — | — | LevelCompletionPolicy | — | DESIGNED | BACKEND_MISSING |
| Promotion/Repeat | ADR-029 | partial | ✓ | — | PromotionPolicy (OPEN) | enrollments.update | PARTIAL | POLICY_UNDEFINED |
| Finance contracts/invoices/payments/refunds | ADR-035/040 | ✓ | ✓ | currency/discount/fee/method | Billing/Refund (params OPEN) | finance.* | IMPLEMENTED | UX_ONLY (per-contract refunds UI) |
| Group pricing→Finance | BD-005/BR-FIN-035 | — | — | — | PriceModificationPolicy | — | DESIGNED | BACKEND_MISSING/DEFERRED (snapshot) |
| Teacher CRUD+lifecycle | ADR-041 | ✓ | ✓ | — | — | teachers.* | IMPLEMENTED | — |
| Teacher compensation/payroll | blueprint future | — | — | — | — | — | DEFERRED | GOVERNANCE_REQUIRED |
| Roles/Permissions customization | ADR-026/027 | ✓ | ✓ | roles at runtime | — | RBAC | IMPLEMENTED | — |
| Workflow engine | ADR-015/016 | domain-only | — | WorkflowDefinition | Workflow/Transition/Execution | — | DESIGNED (not wired) | BACKEND_MISSING |

---

## 8. UX Journey Map ("School Lifecycle")

```
RECEPTION DESK
  → Prospect arrives            [blueprint pipeline DESIGNED — erp: admission-request only]
  → Admission (registration)    ✅ Admissions list/form/detail
  → Placement                   ⛔ NOT IMPLEMENTED (OPEN)
  → Registration decision       ✅ create/cancel/enroll
  → Student                     ✅ Students CRUD
  → Enrollment                  ✅ enroll form + lifecycle actions
  → Group                       ✅ groups + lifecycle (price/schedule config ⛔)
  → Teacher / Schedule          ⛔ group-level config NOT IMPLEMENTED (lesson teacher ✅)
  → Lesson                      ✅ schedule/start/complete/cancel/postpone/reschedule/teacher/note
  → Reception Attendance        ✅ sessions + record (Teacher view-only)
  → Assessment                  ✅ create/start/grade/complete/publish
  → Finance                     ✅ contract → invoice → payment → refund
  → Progression                 ⛔ level completion NOT IMPLEMENTED (OPEN)
  → Next Level / Books          ⛔ promotion partial; books NOT IMPLEMENTED
  → History                     ⚠️ version tokens ✅; financial snapshots DEFERRED
```

---

## 9. Validation Notes

- All IMPLEMENTED claims verified against erp source (endpoints/schemas listed above; post-Attendance-Actor seed 56/56/6).
- All DESIGNED/DEFERRED/OPEN claims verified against blueprint documents (BD registry, ADRs, MVP_BUSINESS_SCENARIOS, policy catalogs) and the Master Matrix.
- No endpoint, permission, policy, or configuration model was invented; no conversation-only idea was promoted to a ratified rule; no OPEN decision was resolved.

## 10. ADR-044 PHASE 0 DECISIONS — SCENARIO SYNCHRONIZATION (2026-08-15)

The Q1–Q17 decisions (ADR-044 §11; `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`) now resolve the previously OPEN configuration questions this document flagged. Scenario impact (direction only — no implementation):

- **MAS level-based scenario** (MAS 1–12, Family & Friends, Beehive, Édito): representable under Q1/Q2 (Program → Curriculum → Levels), Q3 (Level → Units 1–7/8–15 or 1–5/6–10), Q4/Q5 (one operational Book Product per Level), Q6 (Package L1 vs Package L2 separate), Q13 (CEFR optional mapping L1→A1, L2→A1, L3→A2, L4→A2 …).
- **Support School grade-based scenario** (دروس الدعم, NEW — Q15): default profile = GRADE/SCHOOL-YEAR-based (Educational System → Stage → School Year/Grade → Track/Stream optional → Subject → Curriculum/Scope; Algerian Primary 1–5 / Middle 1–4 / Secondary 1–3, optional streams e.g., 2nd Secondary → Sciences/Literature). Algerian structure = school configuration profile — never a universal enum.
- **Book purchase history scenario** (MAS L1 purchase → L2 purchase): preserved under Q12 (L2 never overwrites L1) — direction ratified; no sales capability exists.
- **Workforce scenario**: Receptionist A/B/C (Employee + User Account each) and Cleaner (Employee only, no login) — representable under Q16 (optional account/role/permissions); no Employee/HR/Payroll capability exists.
- All scenarios remain NON-IMPLEMENTED; every capability requires separate ratification + implementation authorization.

## 11. ADR-045 PHASE 0 DECISIONS — SCENARIO SYNCHRONIZATION (2026-08-16)

The Q1–Q17 decisions (ADR-045 §9; `verification/EDUNOVA_ADR_045_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`) resolve the previously OPEN document/report questions. Scenario impact (direction only — no implementation):

- **Attendance sheet scenario** (MAS paper-first): representable under Q13 (configurable paper-first mode) — sheet is an operational INPUT form derived from authoritative enrollment/group data; the electronic Attendance domain stays authoritative after transcription; column counts never universal.
- **Payment receipt scenario** (MAS immediate print): representable under Q12 — receipt auto-generated after payment confirmation; printing is a manual user action (never system-forced); Finance stays authoritative (BR-FIN-035).
- **Certificate scenarios** (academic level completion; standalone workshop "Salés classiques"): representable under Q7 (certificates independent of Level) + Q6 (school-chosen eligibility) + Q5 (school completion policy) + Q11 (historical snapshot at issuance).
- All engine scenarios remain NON-IMPLEMENTED; Technical Design Act + implementation authorization required.

## 12. POST-ACT CORRECTION — 2026-08-27 (ACT-15, authorized by GOV-12)

Nothing above this section has been edited. Every sentence in §1–§11 remains the record of what was believed on its own date. This section records what has since become true, with the evidence that establishes it. Authority: `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §5–§6; Product Truth V3 §25 PT-C5, §27/§30 safe-list item 10.

**Correction 1 — the permission count.** §9 lines 174–175 state that Super Admin and School Admin each hold **56 codes**. That was true on 2026-08-15. The live seed now holds **91** canonical codes in `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`), across **23** families, all unique — plus exactly one authorized-but-deliberately-**unassigned** code, `admission.decide`, in the separate `AUTHORIZED_UNASSIGNED_CODES` constant, held by no baseline role pending GD-5. Read "56" as "91" wherever this document states a full-permission role's size. No `guardians.*` family exists: ACT-26 and ACT-27 added zero permission codes, as ADR-037 §18.9 required.

**Correction 2 — books.** §5 E1/E2 (lines 119–120), the capability table row `| Books | none | NOT IMPLEMENTED |` (line 190), open questions 14 and 15 (lines 216–217), the cross-domain row `| 9 | New Level → Book package | DESIGNED — not implemented |` (line 272), and the reception-desk map line `→ Next Level / Books ⛔ promotion partial; books NOT IMPLEMENTED` (line 340) all record books as absent. **Book configuration has since shipped.** Backend: `backend/app/api/v1/books.py`; migrations `c3d4e5f6a7b8_add_book_source_resource_type_cefr.py` and `l6a1b2c3d8e9_adr044_phase2_books_configuration.py`. Frontend: `BookProductsList`, `BookProductForm`, `BookProductVersionsList`, `BookPackagesList`, `BookPackageForm`, `BookPackageVersionsList`, plus `SourceBooksList` / `SourceBookForm` and `AcademicCatalog` (all under `frontend/src/screens/`).

**Scope limit on Correction 2 — the part that is still absent.** What shipped is book **configuration** (source books, book products per Level, book packages per Level, and their versions). What E2 additionally names — **book sale, book price, purchase history, materials and activities** — has *not* shipped. There is no sales capability, no price producer and no purchase history. §10 line 358's "no sales capability exists" and line 274's "Group pricing → Finance … not implemented (no price producer)" both remain **true as written**. This act corrects the configuration claim only and does not touch the commercial one.

**Correction 3 — the registration wizard.** §1 line 24 and the reception-desk map (line 328, `→ Admission (registration) ✅ Admissions list/form/detail`) describe the registration surface as list/form/detail. A guided **wizard** has since shipped alongside those screens: `frontend/src/screens/RegistrationWizard.tsx` with `RegistrationConfirm.tsx` and `RegistrationWizard.test.tsx`. The list/form/detail screens still exist; the wizard is an addition, not a replacement.

**Correction 4 — the schedule UI.** §5 D3 (line 109) and the reception-desk map (line 334) record schedule configuration as `BACKEND_MISSING`. A **schedule screen** has since shipped: `frontend/src/screens/Schedule.tsx`, covered by `Schedule.test.tsx`, `Schedule.act08.test.tsx` and `Schedule.act09.test.tsx`. **The D3 claim as written remains true**: what is still absent is *group-level* schedule/teacher configuration on the erp group surface — the Group aggregate still carries no schedule or teacher field, and lessons still carry the teacher. Correction 4 records that a schedule UI exists; it does not claim D3 is satisfied.

**Correction 5 — the student finance hub.** A student-centric finance surface has since shipped: `frontend/src/screens/StudentAccounts.tsx` with `StudentAccounts.test.tsx` and `StudentAccounts.act11.test.tsx`, reading `backend/app/infrastructure/persistence/finance/student_account_read_model.py`. The companion blueprint's "no student finance hub" note (`governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md:50`) is stale in the same way and carries the same correction.

**Platform figures as of this act (verified at the close of ACT-27, 2026-08-27):** single Alembic head `b8c9d0e1f2a3`; OpenAPI surface 167 paths / 226 methods; backend suite 4270 passed / 4 skipped; frontend suite 43 files / 428 tests passed.

**What this correction does not do.** It changes no product position, resolves no OPEN question, and ratifies no capability. Every `OPEN`, `GOVERNANCE_REQUIRED` and `POLICY_UNDEFINED` marker above stands. In particular: placement, level completion (BR-056), promotion parameters, group pricing, compensation/payroll, and the inquiry/waiting pipeline remain exactly as this document leaves them.


