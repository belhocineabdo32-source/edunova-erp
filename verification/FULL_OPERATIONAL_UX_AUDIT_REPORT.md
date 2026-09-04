# EDUNOVA ERP — FULL OPERATIONAL UX AUDIT — AUDIT REPORT

**Act:** Audit-only — NO implementation authorized. Zero application changes.
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · scale 10.79.0

---

## A. Executive Summary

EduNova's frontend now exposes **32 screens across 12 operational modules** (Students, Groups, Lessons, Attendance, Teachers, Academic Years, Classes, Admissions, Assessments, Finance + Login/Dashboard), all backed by certified backend capabilities. The representative end-to-end scenario — **New Student → Admission → Enrollment → Group → (Lesson/Attendance/Assessment/Finance primed)** — executes successfully in a real browser with zero page errors. The system is operationally usable by a school administrator.

However, the audit found **1 P1** (misleading group prerequisite on enrollment activation), **6 P2**, and **7 P3** findings. The most significant operational friction is cross-module discoverability (finance/assessment context from Student), and the Dashboard count cards which can mislead at scale (client-side length of paginated lists). No P0 blockers. **Verdict: OPERATIONAL UX = READY WITH P1/P2 FINDINGS.**

## B. Baseline
HEAD `f0793947` (= v2.0.0) · frontend 94 tests / 14 files · backend 2,556 tests · typecheck PASS · build PASS · dev DB head `c2a3b4c5d6e7`

## C. Modules Audited
Login · Dashboard (shell) · Students (list/detail/create/edit) · Groups (list/detail/create/edit/lifecycle) · Lessons (list/view/create/lifecycle) · Attendance (sessions/create/record) · Teachers (list/detail/create/edit/lifecycle) · Academic Years (list/create/edit) · Classes (list/create/edit/lifecycle) · Admissions (list/create/detail/cancel/enroll/notes) · Assessments (list/create/detail/lifecycle/grade/notes) · Finance (contracts/invoices/payments/refunds)

## D. Route / Navigation Matrix

| Module | Routes | Nav entry | Role visibility | Direct access |
|---|---|---|---|---|
| Dashboard | /dashboard | ✓ (all) | all | ✓ |
| Students | /students, /students/new, /students/:id, /students/:id/edit, /students/:id/enroll | ✓ students.view | SA/SchoolAdmin; Teacher (view/edit) | ✓ |
| Groups | /groups, /groups/new, /groups/:id, /groups/:id/edit | ✓ groups.view | SA/SchoolAdmin only | ✓ |
| Lessons | /lessons, /lessons/new, /lessons/:id | ✓ teaching.view | all 3 | ✓ |
| Attendance | /attendance, /attendance/sessions/new | ✓ attendance.view | all 3 | ✓ |
| Teachers | /teachers, /teachers/new, /teachers/:id, /teachers/:id/edit | ✓ teachers.view | all 3 (Teacher sees Teachers) | ✓ |
| Academic Years | /academic-years, /academic-years/new, /academic-years/:id/edit | ✓ academic_years.view | SA/SchoolAdmin | ✓ |
| Classes | /classes, /classes/new, /classes/:id/edit | ✓ classes.view | SA/SchoolAdmin | ✓ |
| Admissions | /admissions, /admissions/new, /admissions/:id | ✓ admission.view | SA/SchoolAdmin | ✓ |
| Assessments | /assessments, /assessments/new, /assessments/:id | ✓ assessment.view | SA/SchoolAdmin | ✓ |
| Finance | /finance/contracts, /finance/contracts/new, /finance/contracts/:id, /finance/invoices, /finance/invoices/:id | ✓ finance.contract_view | SA/SchoolAdmin | ✓ |

No orphan routes; every route is reachable from nav (subject to permission) and has back navigation. Breadcrumbs are absent (consistent "← module" back links used instead).

## E. Backend Capability Coverage
100% of certified operational capabilities are exposed (per prior exposure acts): students/groups/teachers CRUD+lifecycle, enrollment lifecycle (8 actions), lesson lifecycle (5 ops), attendance (sessions+record), AY/Classes, admission (6 endpoints), assessment (10 endpoints), finance (14 endpoints). **Reports: 0 endpoints — NEW CAPABILITY / BOARD AUTHORIZATION REQUIRED** (audited separately).

## F. Cross-Module Relationship Matrix

| From → To | Navigation | Class |
|---|---|---|
| Student → Enrollments | StudentDetail enrollments section | DIRECT |
| Student → Admission | StudentDetail "+ New Admission" | DIRECT |
| Student → Assessment | StudentDetail "+ New Assessment" | DIRECT |
| Student → Finance | per-enrollment "Contract" link (only when a contract exists) | INDIRECT (no explicit Finance entry; contract lookup per enrollment) |
| Student → Groups | enrollment row "View group" | DIRECT |
| Enrollment → Group | row link | DIRECT |
| Group → Students | GroupDetail students table (enrollment ids only — student NAMES not resolved) | INDIRECT (ids shown, not names) |
| Group → Lessons | GroupDetail lessons table | DIRECT |
| Lesson → Teacher | LessonView teacher/substitute field | DIRECT (view); change via selector |
| Lesson → Group | LessonView group_id field (not clickable) | INDIRECT (id shown, no link) |
| Assessment → Student | results table shows student_id slice only | INDIRECT (ids, no names/links) |
| Finance Contract → Enrollment | contract detail shows enrollment_id (not clickable) | INDIRECT |
| Invoice → Contract | "View contract" link | DIRECT |
| Admission → Enrollment | enroll action references existing enrollment (no link back from admission to the enrollment) | INDIRECT |

## G. Primary User Journey Results

**A. New Student — 4/5 (usable).** Students → + Add Student → detail → + New Admission (prefilled) → + Enroll → Activate. Friction: enrollment without a group leads to an opaque activate failure (see P1-1); "Next step" guidance is absent after each action.

**B. Admission — 4/5.** Status (NEW/ENROLLED/CANCELLED) clear; prerequisite enrollment for the enroll action is explained when the student has none; terminal states shown. Friction: no link from admission detail to the resulting enrollment.

**C. Enrollment — 3/5 (usable with friction).** Lifecycle actions are per-row with clear labels and confirmations; PAUSED→ACTIVE correctly uses Resume. Friction: P1-1 (activate without group), group assignment/transfer actions not exposed (documented Phase-1 remainder), reason prompts use browser prompts (window.prompt) — inconsistent with the design system.

**D. Group — 4/5.** Status matrix transitions clearly exposed with confirmations; DELETE intentionally absent (lifecycle replaces it). Friction: GroupDetail students table shows enrollment ids not student names.

**E. Teacher — 4/5.** Create/edit/lifecycle clear; lesson selector labels "First Last · Code". Friction: no per-teacher lesson list (TeacherDetail shows no lessons).

**F. Lesson — 4/5.** Lifecycle actions legal-transition-aware; substitute-teacher semantics surfaced. Friction: LessonView group is an unclickable id; notes/reasons via browser prompts.

**G. Attendance — 4/5.** Session creation discoverable; ACTIVE-enrollment rule surfaced with clear hint and disabled state. Friction: enrollment selector labels show enrollment ids (no student names) — risk of recording for the wrong student.

**H. Assessment — 4/5.** Lifecycle matrix clear; grade form explicit; PUBLISHED terminal state distinct. Friction: results table shows student ids, not names; roster not returned by the response (grade form loads all students).

**I. Finance — 4/5.** Contract→Invoice→Payment→Refund flow clear; balances/statuses from backend. Friction: contract detail shows enrollment_id unclickable; no per-student finance view.

**J. Cross-module navigation — 3/5 (usable with friction).** Student→modules is good; reverse/entity-level links (group↔students names, lesson↔group click, assessment↔student names, contract↔enrollment) are id-only or missing.

## H. Lifecycle UX Matrix

| Lifecycle | Transitions | Visibility | Confirmation | Reason | Success/Failure feedback | Class |
|---|---|---|---|---|---|---|
| Admission | NEW→ENROLLED/CANCELLED | ✓ | ✓ (cancel) | cancel: no body (certified) | ✓ / ✓ | GREEN |
| Enrollment | PENDING→ACTIVE/CANCELLED; ACTIVE→PAUSED/PROMOTED/WITHDRAWN/FAILED/COMPLETED; PAUSED→ACTIVE/COMPLETED/WITHDRAWN/CANCELLED | ✓ | ✓ (terminal actions) | prompts (optional) | ✓ / ✓ | YELLOW (P1-1 activate-without-group) |
| Group | PLANNING→OPEN→ACTIVE/PAUSED→COMPLETED→ARCHIVED | ✓ | ✓ (COMPLETED/ARCHIVED) | n/a | ✓ / ✓ | GREEN |
| Lesson | SCHEDULED→IN_PROGRESS/CANCELLED/POSTPONED→SCHEDULED; IN_PROGRESS→COMPLETED/CANCELLED | ✓ | ✓ (cancel) | prompts (optional) | ✓ / ✓ | GREEN |
| Teacher | is_active true/false | ✓ | ✓ (deactivate) | n/a | ✓ / ✓ | GREEN |
| Assessment | SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED (+reschedule/reopen) | ✓ | ✓ (publish/reopen) | n/a | ✓ / ✓ | GREEN |
| Contract | ACTIVE→CANCELLED | ✓ | ✓ | n/a | ✓ / ✓ | GREEN |
| Invoice | PENDING→PARTIALLY_PAID→PAID (payment-driven) | ✓ (status shown; transitions implicit) | n/a | n/a | ✓ / ✓ | GREEN |

## I. Contextual Action Matrix

| Page | Expected context | Present? | Classification |
|---|---|---|---|
| StudentDetail | New Admission, Enroll, New Assessment | ✓ | EXISTING / exposed |
| StudentDetail | Finance entry (contract/invoice) | ✗ (per-enrollment Contract link only when contract exists) | EXISTING CAPABILITY / FRONTEND UX GAP (P2) |
| GroupDetail | Lessons | ✓ | — |
| GroupDetail | Attendance (sessions for group) | ✗ | EXISTING / not exposed (P3) |
| TeacherDetail | Lessons taught | ✗ | EXISTING / not exposed (P3) |
| LessonView | Attendance for the lesson's group | ✗ | EXISTING / not exposed (P3) |
| InvoiceDetail | Refund entry | ✓ | — |

## J. Forms Audit
Consistent label/input patterns; required-field validation present on all forms; reference selectors load server data; enum selectors used (gender, status, payment method, pass/fail). Inconsistencies: browser `window.prompt` used for optional reasons (cancel/withdraw/fail/promote, lesson cancel/postpone) — inconsistent with the design system and error-prone (P2); salary/currency as free-text (certified); `required` HTML attributes intentionally removed in favor of custom validation (consistent). Entered data is preserved after validation failure (controlled inputs). Back/Cancel links present everywhere.

## K. Search / Filter / Pagination Audit

| Screen | Search | Filter | Pagination | Class |
|---|---|---|---|---|
| StudentsList | Search input (client-side param `search` — backend ignores it) | — | limit/offset | **MISLEADING** (P1-2): search appears functional but the backend ignores `search`; results are not filtered |
| GroupsList | Search input (same issue) | — | limit/offset | **MISLEADING** (P1-2) |
| LessonsList | — | status select (backend-supported) | — | SUPPORTED |
| TeachersList | — | — | page/page_size (wrapped) | SUPPORTED |
| Others (AY/Classes/Admissions/Assessments/Finance) | — | — | none (backend lists are unbounded) | SUPPORTED |

## L. Role UX Audit
- **SUPER_ADMIN / SCHOOL_ADMIN (56 codes):** all 11 nav modules; full actions; verified in browser (all modules load, empty states correct).
- **TEACHER (8 codes):** nav = Dashboard/Students/Lessons/Attendance/Teachers; Groups/Academic Years/Classes/Admissions/Assessments/Finance hidden; direct `/finance/contracts` → **403 surfaced as "Request failed (403)"** (verified). Teacher can record attendance and edit students (students.update) — permission-consistent.
- 403 handling is consistent (visible failure state); no frontend bypasses.

## M. Responsive UX Audit (real browser)
| Viewport | Overflow | Sidebar |
|---|---|---|
| 1920×1080 | none | 240px |
| 1366×768 | none | 240px |
| 768×1024 | none | 60px (icon-only) |
| 390×844 | none | 60px (icon-only); tables scroll horizontally |

No horizontal overflow at any viewport (verified via `scrollWidth ≤ innerWidth`); tables degrade to horizontal scroll; detail grids collapse to one column. P3: icon-only sidebar on mobile has no tooltips; touch targets are compact.

## N. Visual Consistency Audit
Single design system (styles.css tokens) across all modules — consistent typography, spacing, buttons, badges, tables, cards, alerts, page headers, back links. Inconsistencies (P3): Dashboard's "count cards" style is unique; browser prompts (window.prompt) break the visual language; terminology is consistent (ACTIVE/INACTIVE/PENDING/etc. mirrored verbatim from backend).

## O. Browser E2E Audit
Executed via Playwright/Chrome against real PG + backend: all 11 modules load with 0 page errors; representative scenario (new student → admission → enrollment → activate) completes; responsive sweep at 4 viewports; Teacher role nav + 403 verified. Evidence screenshots: `verification/PILOT_BROWSER_EVALUATION/ux-01…ux-06` (temporary audit script removed after use; screenshots retained as evidence).

## P. Findings

## Q. P0 Findings
**None.**

## R. P1 Findings
1. **P1/F — Enrollment Activate without a group fails with an opaque invariant error.** The enrollment form defaults to "No group yet"; StudentDetail still shows Activate → backend rejects ("A group must be assigned before activating"). UI should hide/disable Activate with the reason when `group_id` is absent (or surface the group-assignment prerequisite action — assign-group endpoint exists but is unexposed). (EXISTING backend capability / frontend UX gap.)
2. **P1/F — Students/Groups search inputs are misleading.** The `search` query is sent but the backend list endpoints ignore it; the UI implies filtering that does not happen. Either remove the inputs or label them as client-side/no-op. (EXISTING backend contract / frontend UX gap.)

## S. P2 Findings
1. **P2/F — Dashboard count cards can mislead at scale.** Counts are `list.length` of paginated fetches (students list caps at 20–100 rows) → counts wrong beyond the first page. Remove or label as "showing first page". (Frontend-only.)
2. **P2/F — Student→Finance discoverability.** Only a per-enrollment Contract link (when a contract exists); no explicit Finance entry from StudentDetail. (EXISTING backend capability / UX gap.)
3. **P2/F — Id-only displays.** GroupDetail students (enrollment ids), Attendance enrollment selector, Assessment results, LessonView group, ContractDetail enrollment — all show raw UUIDs without names; high error risk (wrong student/session). Name resolution endpoints exist (students/teachers). (Frontend-only.)
4. **P2/F — Browser `window.prompt` for reasons** (enrollment cancel/withdraw/fail/promote; lesson cancel/postpone) — inconsistent, hard to discover, no validation. (Frontend-only.)
5. **P2/F — No explicit group-assignment/transfer UI** for enrollments (assign-group/transfer-group endpoints exist, unexposed — documented Phase-1 remainder). (EXISTING backend capability / UX gap.)
6. **P2/F — Admission → Enrollment linkage** absent (no link from admission detail to the confirmed enrollment). (EXISTING backend capability / UX gap.)

## T. P3 Findings
1. Dashboard counts style inconsistent with the design system.
2. Mobile icon-only sidebar lacks tooltips; compact touch targets.
3. TeacherDetail shows no lessons taught; GroupDetail has no attendance entry; LessonView has no attendance entry. (EXISTING backend capabilities, unexposed.)
4. No breadcrumbs (consistent "← back" used instead — acceptable).
5. "Username" label on the login form (field is the email) — terminology mismatch (P3/D).
6. No explicit "saved" persistence confirmation beyond success notices (consistent).
7. Empty-state hints are good but not universal (Assessments/Classes empty states lack a call-to-action when the user can create).

## U. Frontend-only Fixes (recommended priority — NOT implemented)
U1 (P1-2) remove/relabel misleading search inputs · U2 (P1-1) Activate gating with reason · U3 (P2-1) Dashboard counts fix · U4 (P2-2) StudentDetail Finance context · U5 (P2-3) id→name resolution across screens · U6 (P2-4) replace window.prompt with in-UI reason inputs · U7 (P2-6) admission→enrollment link · U8 (P3) polish items.

## V. Existing Backend Capabilities Not Properly Exposed
- Enrollment assign-group / transfer-group (endpoints exist; no UI).
- GroupDetail → Attendance; TeacherDetail → lessons; LessonView → attendance (contextual entries).
- Student → Finance entry point.
- Per-enrollment/contract name resolution in id-only displays.

## W. Missing Backend Capabilities
**Reports (0 endpoints — NEW CAPABILITY / BOARD AUTHORIZATION REQUIRED).** No student/attendance/finance/assessment reports exist in the backend; exposing any requires new endpoints + aggregations + a `reports.*` permission.

## X. Items Requiring Board Authorization
1. Reports capability (any form).
2. Analytics/Dashboard KPIs (Dashboard must remain a navigation shell per ADR-043).
3. Notifications (no backend capability).
4. Any new backend endpoint/permission beyond the current certified surface (none recommended by this audit — all P-findings are frontend-only or use existing endpoints).

## Y. Recommended Priority Order
1. P1-2 search-input correctness (small, prevents misleading behavior)
2. P1-1 Activate gating (prevents an opaque failure in the core enrollment flow)
3. P2-3 id→name resolution (prevents wrong-student/session errors)
4. P2-1 Dashboard counts
5. P2-2 / P2-6 cross-module links (Student→Finance; Admission→Enrollment)
6. P2-4 prompt replacement
7. P3 polish

## Z. Final UX Verdict

# OPERATIONAL UX = READY WITH P1/P2 FINDINGS

The frontend covers 100% of the certified backend operational surface; the core school workflow (student → admission → enrollment → group → lesson/attendance/assessment/finance) is executable end-to-end in a real browser with correct permission behavior and no page errors. Two P1 findings (misleading search inputs; opaque activate-without-group failure) and six P2 findings (id-only displays, cross-module discoverability, prompt UX, dashboard counts) should be addressed by the next authorized frontend UX-hardening Act. No P0 blockers. Reports/Analytics/Notifications remain new capabilities requiring Board authorization.

---

## Audit-State Declaration (per the Act's correction instruction)

- **This Act created no application changes.** The final audit artifact (`verification/FULL_OPERATIONAL_UX_AUDIT_REPORT.md`) is the only new project artifact, plus append-only governance synchronization (PROJECT_STATUS / HANDOFF / CHANGELOG).
- **A temporary audit script** (`frontend/scripts/ux-audit-verify.mjs`) was created during the audit to gather browser evidence and **removed before finalization** (verified: `git status` shows no such file; the `frontend/` directory is entirely untracked from earlier authorized acts and contains only pre-existing scripts).
- **The tracked application modifications are exactly the pre-existing earlier-act set (10 files):** `backend/app/api/v1/{attendance,groups,identity/users,lessons,students}.py`, `backend/app/core/config.py`, `backend/app/infrastructure/persistence/group/group_table.py`, `backend/app/main.py`, `backend/scripts/seed_identity_roles.py`, `backend/tests/infrastructure/identity/test_seed_identity_roles.py`. No new or modified frontend application file, backend file, migration, schema, permission, JWT, or tenant-logic file was produced by this Act.
- **Final git audit (run after cleanup):**
  - `git status --short` → tracked mods = the 10 pre-existing application files + state docs (ADR_INDEX, CHANGELOG, HANDOFF, PROJECT_STATUS from earlier acts)
  - `git diff --stat` → 14 files, 421 insertions / 137 deletions (all pre-existing earlier-act content)
  - `git diff --name-only` → pre-existing set + 4 state docs
  - `frontend/scripts/ux-audit-verify.mjs` → **absent**
- **No UX findings were fixed. No implementation was performed.**

**STOP.** The next implementation Act is decided only after review of this audit.

---

## Post-act correction — 2026-08-27 (ACT-15, authorized by GOV-12)

Nothing above this line has been edited. This report remains the record of what was audited on its own date; the correction is appended. Authority: `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §5–§6; Product Truth V3 §25 PT-C5, §27/§30 safe-list item 10.

**The permission count.** Line 122 reads **"SUPER_ADMIN / SCHOOL_ADMIN (56 codes):"**. That figure was correct when this audit ran. The live seed now holds **91** canonical codes in `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`), across **23** families, all unique — plus exactly one authorized-but-deliberately-**unassigned** code, `admission.decide`, in the separate `AUTHORIZED_UNASSIGNED_CODES` constant, held by no baseline role pending GD-5. Read "56 codes" as "91 codes" wherever this report states a full-permission role's size.

**Why the number moved.** The count grew through subsequent authorized acts that each seeded their own codes; no code was renamed or removed, so every permission this audit exercised still exists under the same name. The audit's *findings* about RBAC behaviour therefore stand — only the cardinality is stale. In particular, no `guardians.*` family exists: ACT-26 and ACT-27 added zero permission codes, as ADR-037 §18.9 required.

**Capabilities that have since shipped.** Four surfaces this report treats as absent now exist, so a reader should not use this audit as evidence of their absence: **books configuration** (`backend/app/api/v1/books.py`, migrations `c3d4e5f6a7b8` and `l6a1b2c3d8e9`, and eight-plus screens including `BookProductsList` and `BookPackagesList`); the **registration wizard** (`frontend/src/screens/RegistrationWizard.tsx`, `RegistrationConfirm.tsx`); the **schedule screen** (`frontend/src/screens/Schedule.tsx`); and the **student finance hub** (`frontend/src/screens/StudentAccounts.tsx` over `backend/app/infrastructure/persistence/finance/student_account_read_model.py`). What shipped for books is **configuration only** — book sale, price and purchase history remain absent, as this report says.

**Platform figures as of this act (verified at the close of ACT-27, 2026-08-27):** single Alembic head `b8c9d0e1f2a3`; OpenAPI surface 167 paths / 226 methods; backend suite 4270 passed / 4 skipped; frontend suite 43 files / 428 tests passed. The git-audit figures in the Audit-State Declaration above describe that act's working tree and are **not** re-verified here; they are historical.

**What this correction does not do.** It re-runs no audit, closes no UX finding, and changes no priority. Every finding above keeps its original ID, severity and wording.

