# EDUNOVA V3 — UX PRODUCT RECONSTRUCTION

**Mode:** READ-ONLY / NO CODE CHANGES
**Date:** 2026-08-22
**Branch:** `feat/frontend-ux-01` @ `b506d9d` (working tree WIP, nothing staged)
**Inputs:** `EDUNOVA_V3_PRODUCT_REBASELINE_AUDIT.md` · `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (binding contract, §31) · `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` · `governance/EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` · ADR-032/033/034/035/040/041/043/044/045 · Graphify graph @ `b506d9d0` · live frontend source

**Method:** every workspace is evaluated as USER → INTENT → WORKFLOW → ACTION → RESULT, never as route/endpoint existence. "Current UX" claims are code-verified; "Intended UX" claims cite the blueprint/governance source. Nothing here is implemented.

---

# PART 1 — ROLES

## R1. Receptionist

- **DEFAULT WORKSPACE:** Reception cockpit (`/reception`) — implemented and correct per Blueprint §7.
- **DAILY TASKS:** greet walk-ins → find or register students → answer "what does X owe?" → record attendance (ratified actor) → answer "when is X's class?" → take payments (if granted finance codes).
- **PRIMARY ACTIONS:** Find student (topbar) · New Registration (`/intake/new`) · Take attendance (workspace) · Record payment (Student Account dialog).
- **SECONDARY ACTIONS:** New admission request · assign/transfer group · print receipt.
- **INFORMATION NEEDED:** today's schedule, new admissions, pending enrollments, outstanding balances, student 360.
- **NAVIGATION:** Overview + People + Registration + Operations + (Finance if granted). Nav filtering works (permission-driven, verified in `AppShell.tsx`).
- **PERMISSIONS:** custom runtime role — **no canonical seed role exists** (governance: OPEN). Every school rebuilds it by hand.
- **WORKFLOWS:** J1/J2/J6/J10 per governance scenarios; the wizard now covers J1's registration half; the prospect/placement half is DESIGNED-missing (do not build without governance).
- **CROSS-ROLE HANDOFFS:** → Finance (contract/payment if not granted) · → Academic Coordinator (no groups for a level) · → Admin (role/permission problems).
- **BIGGEST FAILURE TODAY:** the legacy `/attendance` route is still reachable — a receptionist who bookmarks it records attendance against UUID slices (wrong-student risk).

## R2. Teacher

- **DEFAULT WORKSPACE:** none exists. Teachers land on Dashboard, which shows KPI cards mostly gated away from their 8 codes. Intended (governance J11 + Blueprint): Schedule filtered to "my lessons".
- **DAILY TASKS:** see today's classes → open lesson → start/complete/note → view attendance (view-only, ratified) → view rosters.
- **PRIMARY ACTIONS:** open lesson · start/complete lesson · add note.
- **SECONDARY ACTIONS:** view attendance records · view student names.
- **INFORMATION NEEDED:** my schedule today/this week, my groups, my rosters.
- **PERMISSIONS:** 8 canonical seed codes; attendance.record correctly absent (403 verified in prior acts).
- **CRITICAL GAPS:** (1) no "my lessons" default filter although `GET /lessons?teacher_id=` exists — a teacher sees the whole school's schedule; (2) no Teacher→Group visibility (assignment domain has 0 rows and no API — deferred by Q20); (3) `TeacherDetail.tsx` shows **Salary** to anyone with `teachers.view` — teachers can see colleagues' salaries. Role-appropriateness failure, P1.
- **CROSS-ROLE HANDOFFS:** ← Reception (attendance recorded for them) · → Coordinator (assessment scheduling).

## R3. Finance / Cashier

- **DEFAULT WORKSPACE:** Student Accounts (`/finance/accounts`) — implemented (22 Aug act), student-first as intended.
- **DAILY TASKS:** look up a student's balance → take a payment → hand over receipt → occasionally create contracts and record refunds.
- **PRIMARY ACTIONS:** search account · + Add Payment (preview → confirm) · View Receipt.
- **SECONDARY ACTIONS:** View Contract/Invoice · record refund (InvoiceDetail) · cancel contract.
- **INFORMATION NEEDED:** per-student per-contract balance, payment history, contract terms.
- **PERMISSIONS:** finance.* family exists; **no canonical Cashier seed role** (governance OPEN). P1 seed gap.
- **WORKFLOW STATE:** the AR chain (contract → invoice → payment → refund → receipt) is complete and honest. Missing by design (do NOT build without authorization): pricing source, cash drawer, expenses, installments.
- **CROSS-ROLE HANDOFFS:** ← Reception/wizard (contract created at registration) · → Admin (refund policy questions — parameters OPEN).

## R4. Academic Coordinator

- **DEFAULT WORKSPACE:** Academic Catalog (`/academics/catalog`) — package-first drilldown implemented.
- **DAILY TASKS:** verify level → package → books mapping · configure curricula/levels/scopes · plan assessments · assign teachers to groups (**cannot** — see gap).
- **PRIMARY ACTIONS:** catalog drilldown · level/scope/book-product/package configuration · assessment creation.
- **SECONDARY ACTIONS:** source-book administration (`/books`) · version management.
- **PERMISSIONS:** programs/levels/books/assessment families; **no canonical Coordinator seed role**.
- **CRITICAL GAPS:** (1) Teacher→Group assignment has no surface at all — the coordinator's core staffing job is impossible in the product; (2) catalog state is in-memory (refresh/deep-link loses position — Blueprint §15 asked for route-driven views); (3) assessments cannot be viewed in group context.
- **CROSS-ROLE HANDOFFS:** → Teachers (schedules/assessments) · → Reception (which groups are open for a level).

## R5. School Administrator

- **DEFAULT WORKSPACE:** Dashboard — now a genuine operational pulse (KPI cards for admissions/enrollments/outstanding/classes-today, links to workspaces, honest "showing first 100" note). Materially better than the old audit's "count cards" claim.
- **DAILY TASKS:** morning pulse check → resolve exceptions (stuck enrollments, outstanding balances) → configuration (groups, academic years, classes) → role design for staff.
- **PERMISSIONS:** full 91-code seed role.
- **GAPS:** dashboard "Outstanding invoices X · Y DZD" is computed from a bounded client fetch — the DZD total can silently under-report as data grows (same class of problem as risk R-03); no exception views ("enrollments PENDING > 7 days") — acceptable, do not build analytics.
- **CROSS-ROLE HANDOFFS:** everything escalates here; role/permission requests go to Super Admin if identity-gated.

## R6. Super Admin

- **DEFAULT WORKSPACE:** Dashboard + Administration (Identity Users/Roles/Permissions — systemRole-gated, the only role-name gate in the frontend, by design).
- **DAILY TASKS:** tenant/user provisioning, role design, permission audits.
- **STATE:** identity admin UI implemented and tested. Gap: role design is against a 91-code vocabulary that the governance docs still describe as 56 codes — stale-doc risk for anyone designing roles from documentation (DC-1 in the rebaseline audit).

---

# PART 2 — WORKSPACES

Format: A Current UX · B Intended UX · C Persona · D Main jobs · E Main workflow · F Current problems · G Missing capabilities · H Navigation · I Screen structure · J Primary actions · K Secondary actions · L Data required · M Permissions · N Backend dependency · O Priority · P Acceptance criteria.

## W1. Reception

- **A CURRENT:** `ReceptionToday.tsx` cockpit — Needs Attention (new admissions / pending enrollments / outstanding invoices), Today's Schedule (client `isToday` filter, limit 100 disclosed), Today's Activity, Quick Access. Per-section error isolation. Honest language.
- **B INTENDED (Blueprint §7):** exactly this, plus: remove the duplicated in-body search/quick-actions (shell already provides them), and give each schedule row a `[Take attendance]` that lands in the workspace with `?group_id=&session_id=` pre-filled.
- **C PERSONA:** Receptionist (primary), School Admin (secondary).
- **D JOBS:** "what happens today?" · "what needs me now?" · jump to the action.
- **E WORKFLOW:** open Reception → scan Needs Attention → open item → act → return.
- **F PROBLEMS:** duplicate +New/search in body (P-UX-06); schedule rows link to lesson but the attendance handoff pre-fills only group, not session.
- **G MISSING:** session pre-fill on handoff (workspace already accepts `?group_id=`; `?session_id=` support needs verification).
- **H NAV:** Overview → Reception (position 2) — correct today.
- **I STRUCTURE:** Header (date) → Needs Attention (3 cards) → Today's Schedule (rows) → Today's Activity (2 cards) → Quick Access.
- **J PRIMARY:** open schedule row → Take attendance.
- **K SECONDARY:** open admission / enrollment / account.
- **L DATA:** admission-requests, enrollments, contracts, lessons (all existing).
- **M PERMISSIONS:** any-of gate over 7 codes (implemented).
- **N BACKEND:** none.
- **O PRIORITY:** P1 polish (it works).
- **P ACCEPTANCE:** a receptionist reaches "record attendance for the 09:00 class" in ≤2 clicks from Reception; no duplicate search/new controls in the body.

## W2. Student 360

- **A CURRENT:** `StudentDetail.tsx` (704 lines): identity + Arabic name, KPI chips, enrollments table with lifecycle actions + assign/transfer pickers + human finance column ("Active · 5,000 DA remaining"), per-enrollment attendance blocks, assessments, certificates. Long single page; drawers replaced most prompts; some `window.confirm` remains; UUID-slice fallbacks at lines 602/614/626.
- **B INTENDED (Blueprint §9):** tabbed, deep-linkable 360 — `?tab=enrollments|groups|attendance|finance|assessments` — first tab eager, rest lazy; all lifecycle actions in drawers; Finance tab = per-enrollment contract strip with [Pay].
- **C PERSONA:** Receptionist + School Admin (daily), Finance (balance questions).
- **D JOBS:** answer any question about one student without leaving the page.
- **E WORKFLOW:** search → open 360 → tab → act (enroll / assign group / pay / assess).
- **F PROBLEMS:** 8-fetch fan-out delays first paint; monolithic scroll on mobile; UUID fallbacks in attendance block; no books section (level→package data now exists but is not joined).
- **G MISSING:** Books/Package tab (UX_ONLY join) · progress timeline (P1, §18) · per-student lesson view (needs enrollment→group join, UX_ONLY).
- **H NAV:** People → Students → 360 (unchanged).
- **I STRUCTURE (target):** Header (Latin primary, Arabic RTL secondary, status, [Edit]) → KPI strip → Tabs (Enrollments · Attendance · Finance · Assessments · Documents).
- **J PRIMARY:** + Enroll · + Add Payment (via Finance tab).
- **K SECONDARY:** lifecycle actions · assign/transfer · + New Assessment · certificates.
- **L DATA:** students, enrollments, groups, sessions/attendance, contracts, assessments, certificates — all existing.
- **M PERMISSIONS:** respective `.view` codes per tab (already gated).
- **N BACKEND:** none.
- **O PRIORITY:** P1 (tabs/lazy); P2 (books tab, progress).
- **P ACCEPTANCE:** deep link `?tab=finance` opens directly on finance; first paint shows identity + enrollments without waiting for the other 6 fetches; zero UUID text anywhere on the page.

## W3. Registration

- **A CURRENT:** 5-step wizard at `/intake/new` (Student → Academic → Group → Finance → Confirmation), calling only existing endpoints, honest per-step failure. **Divergence:** Blueprint §10 specified 4 steps with **no payment collection** at review; the implemented wizard added a Finance step with optional initial payment. The implementation exceeds the contract; this must be either ratified or reverted — report only, do not silently choose.
- **B INTENDED:** guided funnel with duplicate check, dependent academic cascade, group filter, review, then handoff — exactly the shape that exists, minus the divergence above, plus a resume path.
- **C PERSONA:** Receptionist.
- **D JOBS:** register a walk-in completely in one flow, under 4 minutes (Blueprint §28 gate).
- **E WORKFLOW:** identity (+Arabic optional, duplicate review) → subject/program/curriculum/level cascade → group (filtered) → finance → confirm → Student 360.
- **F PROBLEMS:** **no rollback and no resume** — a failure at step 3 leaves a student+enrollment orphan with only an error message; nothing tells the receptionist where to finish the job. Highest-impact workflow defect in the product (P0-3 in the rebaseline audit).
- **G MISSING:** resume affordance (link to the exact next step on Student 360); level→required-package display at review (data exists).
- **H NAV:** Registration → New Registration (P0 item, present).
- **I STRUCTURE:** stepper → step body → sticky [Back]/[Next] → confirmation with links.
- **J PRIMARY:** Next / Confirm.
- **K SECONDARY:** Save & exit; standalone fallbacks (`/students/new`, `/students/:id/enroll`) remain.
- **L DATA:** students, subjects, programs, curricula, levels, groups, contracts, payments.
- **M PERMISSIONS:** students.create + enrollments.create (+ finance codes for step 4 — step must hide, not fail, without them).
- **N BACKEND:** none (rollback would be backend — governance required; do not build).
- **O PRIORITY:** P0 (resume affordance + divergence ruling).
- **P ACCEPTANCE:** kill the network at step 3; the wizard names what was created, what wasn't, and offers one link that resumes at the failing step. Finance step invisible to users without finance codes.

## W4. Admissions

- **A CURRENT:** list/form/detail; create/cancel/enroll(existing enrollment)/notes; humanized enrollment selector.
- **B INTENDED (governance A1–A6):** an intake pipeline (INQUIRY→WAITING→CONTACT_SCHEDULED→CONTACTED→CONFIRMED) — **BACKEND_MISSING and scope OPEN**. Intended-and-buildable today: admission→enrollment traceability link.
- **C PERSONA:** Receptionist.
- **D JOBS:** log a request; convert it; find what happened to it.
- **E WORKFLOW:** + New Admission → (later) Enroll → link to the resulting enrollment.
- **F PROBLEMS:** after Enroll, the admission detail shows terminal ENROLLED with no link to the enrollment it references (scenarios A6/U8).
- **G MISSING:** pipeline states (do not build — OPEN); auto-enrollment subscriber (PLANNED, backend).
- **H/I:** unchanged; detail gains one "View enrollment" link.
- **J PRIMARY:** + New Admission. **K SECONDARY:** Cancel · Enroll · Add note.
- **L DATA:** admission-requests + enrollments. **M:** admission.* codes.
- **N BACKEND:** none for the link. **O PRIORITY:** P1 (link).
- **P ACCEPTANCE:** from an ENROLLED admission, one click reaches the enrollment/Student 360.

## W5. Enrollments

- **A CURRENT:** `EnrollmentsList.tsx` in nav; lifecycle fully actionable from Student 360; assign/transfer UI exists (old U1/U2 closed).
- **B INTENDED:** a thin cross-student list for exception-finding, with status filter — which is what it is.
- **C PERSONA:** School Admin (exceptions), Receptionist (lookup).
- **D JOBS:** "which enrollments are stuck PENDING?" · jump to student.
- **F PROBLEMS:** Promote still uses prompt-style input for next level (should be a drawer with a level picker — data exists); promotion is policy-unguarded (parameters OPEN — surface a caution, do not invent policy).
- **G MISSING:** enrollment history timeline (UX_ONLY, P2).
- **J PRIMARY:** open student. **K:** status filter.
- **N BACKEND:** none. **O PRIORITY:** P2.
- **P ACCEPTANCE:** filter by status; every row shows student name + level + group, never IDs.

## W6. Teacher Workspace

- **A CURRENT:** does not exist. `TeachersList` + `TeacherDetail` are HR-style CRUD (including a raw **Salary** field). A teacher logging in gets a Dashboard mostly gated away.
- **B INTENDED (governance J11):** "my day" — my lessons today/this week (backend `?teacher_id=` filter exists), my groups (blocked on assignment API), read-only attendance per lesson.
- **C PERSONA:** Teacher.
- **D JOBS:** what do I teach today → open lesson → run it → note it.
- **E WORKFLOW:** land → my schedule → lesson → start/complete/note → view attendance.
- **F PROBLEMS:** teacher sees the whole school's schedule; TeacherDetail leaks Salary to any `teachers.view` holder; no group linkage.
- **G MISSING:** "my lessons" default filter (UX_ONLY, P1) · Teacher→Group section (blocked on the deferred assignment API — P1 backend exposure, needs authorization) · salary visibility rule (needs a governance ruling: either a permission split or removal from the general detail view).
- **H NAV:** Schedule becomes the teacher's effective home (default filter by own teacher identity when resolvable).
- **I STRUCTURE (target):** My Schedule (week) → lesson cards → LessonView.
- **J PRIMARY:** open lesson · start/complete. **K:** add note · view attendance.
- **L DATA:** lessons (teacher-filtered), sessions, groups. **M:** teaching.view/update, attendance.view.
- **N BACKEND:** none for the filter; assignment API for groups.
- **O PRIORITY:** P1.
- **P ACCEPTANCE:** a teacher's first screen shows only their own lessons; Salary is not visible to non-admin roles (pending ruling).

## W7. Academic Catalog

- **A CURRENT:** package-first drilldown (Subject → Program cards with publisher → Level grid → Package detail with Class Book/Workbook/Grammar Book cards + MAS unit ranges). Grammar Friends correctly composed inside F&F only. **In-memory state machine** — refresh/deep-link loses position.
- **B INTENDED (Blueprint §15):** the same, route-driven (`/academics/catalog/EN` → `/program/:id` → `/package/:entityId`) with breadcrumbs; P1 depth Package→Units→Lessons.
- **C PERSONA:** Academic Coordinator (daily), Reception (rare "which books does level X need?").
- **D JOBS:** verify hierarchy; answer book questions; reach configuration.
- **F PROBLEMS:** no deep links; publisher partly heuristic (`title.startsWith`); Units→Lessons not wired.
- **G MISSING:** route-driven state (UX_ONLY); catalog↔registration join (show package at enrollment).
- **J PRIMARY:** drill down. **K:** jump to level/book config.
- **L DATA:** subjects/programs/curricula/levels/packages/products/source-books (all present: 64/64/35).
- **M:** programs.view + books family. **N BACKEND:** none. **O PRIORITY:** P1 (routes), P2 (depth).
- **P ACCEPTANCE:** refresh at package depth restores the same view; breadcrumbs show Catalog > English > Family & Friends > Level 3; Grammar Friends never appears as a program anywhere.

## W8. Books

- **A CURRENT:** `/books` flat source-book list (librarian admin) + level-scoped product/package/version CRUD reached via catalog. `/books` is no longer a top-level nav peer (correct per Blueprint §16).
- **B INTENDED:** exactly this split — staff see packages via Catalog; only admin sees source books; a book never appears outside its package.
- **F PROBLEMS:** version forms are functional but dense; effective-date semantics (greatest-≤-today) are not explained inline.
- **G MISSING:** book **sale** — GOVERNANCE_REQUIRED, do not build.
- **O PRIORITY:** P2 polish only. **N BACKEND:** none.
- **P ACCEPTANCE:** a coordinator finds "which physical books does F&F Level 2 need" in ≤3 clicks from Catalog; `book_source_books`/`GRAMMAR_BOOK` strings never visible.

## W9. Schedule

- **A CURRENT:** weekly Sat-first calendar over `/lessons`+`/sessions` (client date filter), prev/today/next, group/teacher/subject filters, lesson cards with [Lesson] + [Attendance] handoff, 7→4→1-column responsive. Group timetable inside GroupDetail.
- **B INTENDED:** this is the interim view Blueprint §12 specified. The *full* intended system (recurrence, rooms as resources, holidays, cancellations/make-up, conflicts) is the scheduling BC — DESIGNED, not authorized. Do not confuse the two.
- **C PERSONA:** everyone; Teacher's effective home once "my lessons" lands.
- **F PROBLEMS:** client week-scan caps at 100 lessons (disclosed, currently 9 total — no live risk yet, growth risk R-01); no teacher-default filter; room shown only when a session provides it.
- **G MISSING:** server `?from=&to=` filter (P1 backend, small); everything else is the unauthorized BC.
- **J PRIMARY:** open lesson · take attendance. **K:** filters, week nav.
- **N BACKEND:** P1 date filter only. **O PRIORITY:** P1.
- **P ACCEPTANCE:** week with >100 lessons shows an explicit truncation notice until the server filter lands; attendance handoff pre-selects group.

## W10. Attendance

- **A CURRENT:** two surfaces. `AttendanceWorkspace` (group → session → roster with student names, Mark-all-Present, per-student save loop honestly disclosed, beforeunload guard, `?group_id=` pre-scope) — good. Legacy `Attendance.tsx` — **UUID slices as primary labels for sessions/enrollments/students** — still routed at `/attendance` and via `/attendance/sessions/new`.
- **B INTENDED (Blueprint §13):** workspace is the only primary surface, reached from Schedule/Group/Student 360; classic view demoted or removed.
- **C PERSONA:** Receptionist (records — ratified actor), Teacher (view-only).
- **F PROBLEMS:** the legacy route is the single worst leak in the product (wrong-student risk); roster derives from an unbounded enrollment fetch filtered client-side (R-02).
- **G MISSING:** bulk atomic save endpoint (honestly disclosed — P1 backend if authorized); corrections are REJECTED vocabulary — do not build.
- **J PRIMARY:** select session → mark → save. **K:** Mark all Present · new session.
- **N BACKEND:** none for the P0 fix. **O PRIORITY:** **P0** (retire legacy route).
- **P ACCEPTANCE:** `/attendance` redirects to `/attendance/workspace`; no UUID visible anywhere in an attendance flow; a failed per-student save is individually retryable.

## W11. Assessments

- **A CURRENT:** full lifecycle (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED), roster grading, reschedule/reopen/notes. **UUID-slice fallbacks** for program/level/student when the viewer lacks the respective view permission (`AssessmentDetail` 126–167, `AssessmentsList` 68–69).
- **B INTENDED (Blueprint §17):** list + detail + Student 360 tab; program/level filter; group-context view (P1). Types/triggers stay rejected (ADR-034 freeze).
- **C PERSONA:** Academic Coordinator, Teacher (view where granted).
- **F PROBLEMS:** a grader without `students.view` grades UUIDs; no group context; roster loads all students.
- **G MISSING:** honest permission placeholders; group-context list.
- **N BACKEND:** none. **O PRIORITY:** P1 (fallbacks), P2 (group context).
- **P ACCEPTANCE:** with `assessment.grade` but without `students.view`, the grading table shows "Student (no permission to view)" — never an ID fragment.

## W12. Finance

- **A CURRENT:** Student Accounts roll-up (per-contract cards, never merged, DA money, derived status labels with documented derivation, payment preview dialog, honest failures, bounded-search disclosure) + Contracts/Invoices/Receipts; 269 frontend tests green at act completion. UUID-clean after the 22 Aug audit.
- **B INTENDED (Blueprint §14):** student-first AR — exactly what landed — plus a Finance tab inside Student 360 (currently a per-enrollment contract link column, not a tab).
- **C PERSONA:** Cashier/Finance, Receptionist (balance answers).
- **F PROBLEMS:** roll-up is a client join over all contracts (R-03 — fine at current volume, degrades with growth); contract amounts are manual (no pricing source — DESIGNED, do not build); the flow has been exercised exactly once in the database.
- **G MISSING:** server-side account aggregation (P1 backend); canonical Cashier role (P1 seed); cash/expenses/payroll — **out of bounds** (rejected/future).
- **J PRIMARY:** + Add Payment. **K:** contract/invoice/receipt links · refund.
- **N BACKEND:** P1 aggregation only. **O PRIORITY:** P0 for demo-data seeding (the 4-Sept gate cannot be honestly run on 1 payment), P1 for the rest.
- **P ACCEPTANCE:** cashier answers "what does Karim owe and for what?" in one screen; payment failure shows the backend reason and does not fake success; receipt reachable after payment.

## W13. Documents (Paper)

- **A CURRENT:** ADR-045 engine surfaced — Templates (+versions/preview), Reports (config-driven typed sources — NOT analytics), Operational Forms, Documents, Certificates, Receipts (config + generate + download; printing always manual per Q12).
- **B INTENDED:** power-user/admin surfaces under Paper — as-is. P1: canned one-click reports over existing sources (student roster, group list, attendance sheet, payment list).
- **C PERSONA:** School Admin; Certificates touch the Coordinator.
- **F PROBLEMS:** `CertificateDetail` falls back to `id.slice(0,8)` when no certificate number (P3); template config workflow is expert-only (acceptable for the role).
- **N BACKEND:** none. **O PRIORITY:** P2.
- **P ACCEPTANCE:** a receipt generated after payment is downloadable; no automatic printing anywhere.

## W14. Administration

- **A CURRENT:** Identity Users/Roles/Permissions (super_admin systemRole gate) + Academic Years + Classes.
- **B INTENDED:** as-is, plus canonical role seeding so schools don't hand-assemble Receptionist/Cashier/Coordinator from 91 codes.
- **F PROBLEMS:** role design is doc-driven and the docs say 56 codes (stale — DC-1); no role templates.
- **G MISSING:** canonical seed roles (P1, DATA/SEED, needs authorization — governance marks cashier OPEN).
- **O PRIORITY:** P1 (seed), P1 (doc sync).
- **P ACCEPTANCE:** a new school gets working Receptionist/Cashier/Coordinator roles out of the seed without manual code-picking.

---

# PART 3 — MATRICES AND RANKINGS

## 1. ROLE → WORKSPACE MATRIX

| Workspace | Receptionist | Teacher | Cashier | Coordinator | School Admin | Super Admin |
|---|---|---|---|---|---|---|
| Reception | **HOME** | — | view | — | daily | — |
| Student 360 | daily | view | balances | view | daily | — |
| Registration wizard | **daily** | — | — | — | occasional | — |
| Admissions | daily | — | — | — | view | — |
| Enrollments | lookup | — | — | view | exceptions | — |
| Teacher Workspace | — | **HOME (missing)** | — | staffing (blocked) | manage | — |
| Academic Catalog | rare | rare | — | **HOME** | view | — |
| Books config | — | — | — | daily | manage | — |
| Schedule | daily | **daily** | — | plan | view | — |
| Attendance | **records** | view-only | — | view | view | — |
| Assessments | — | view/grade* | — | **owns** | view | — |
| Finance | payments* | — | **HOME** | — | oversight | — |
| Documents | receipts | — | receipts | certificates | **owns** | — |
| Administration | — | — | — | — | years/classes | **identity** |

\* = only where the custom role grants the codes; no canonical seed role exists for Receptionist/Cashier/Coordinator.

## 2. WORKSPACE → WORKFLOW MATRIX

| Workspace | Core workflow | End-to-end state |
|---|---|---|
| Reception | today's pulse → act | WORKS (handoff polish pending) |
| Registration | walk-in → enrolled+contracted | WORKS happy-path; **no failure resume** |
| Admissions | request → enroll | WORKS; no traceability link |
| Student 360 | any question → answer/act | WORKS; monolithic, fan-out |
| Teacher | my day → run lessons | **BROKEN as a workflow** (no "my" scoping, no groups) |
| Catalog/Books | level → package → books | WORKS; no deep links |
| Schedule | week → lesson → attendance | WORKS at current scale |
| Attendance | session → roster → save | WORKS in workspace; **legacy route dangerous** |
| Assessments | create → grade → publish | WORKS; UUIDs under low permission |
| Finance | student → balance → pay → receipt | WORKS; unproven at volume |
| Documents | template → generate → download | WORKS (admin-grade UX) |
| Administration | provision users/roles | WORKS; no role templates |

## 3. TOP 30 UX PROBLEMS

1. Legacy `/attendance` uses UUID slices as primary labels — wrong-student risk (P0)
2. Registration wizard failure leaves orphans with no resume path (P0)
3. Wizard payment step diverges from the binding Blueprint §10 (4 steps, no payment) — needs a ruling (P0-process)
4. No teacher visible on any group anywhere (assignment API deferred) (P0/P1)
5. Teacher has no "my lessons" scoping — sees the whole school (P1)
6. `TeacherDetail` exposes Salary to any `teachers.view` holder (P1)
7. Assessment grading shows student UUID fallbacks without `students.view` (P1)
8. Assessment list shows program/level UUID fallbacks (P1)
9. No canonical Receptionist/Cashier/Coordinator seed roles (P1)
10. Admission → enrollment traceability link missing (P1)
11. Academic Catalog loses state on refresh (in-memory, no deep links) (P1)
12. Dashboard outstanding-DZD total computed from bounded fetch — can under-report (P1)
13. Legacy Students/Groups lists send `search=` the backend ignores (P1)
14. Student 360 is a monolithic scroll; no tabs/deep links (P1)
15. Student 360 8-fetch fan-out delays first paint (P1)
16. Enrollment Promote uses prompt-style input; promotion unguarded by policy (P1/OPEN)
17. Wizard doesn't show the level's required Book Package at review (P1)
18. "Student Progress" nav item is an alias to `/students` — misleading label (P2)
19. Attendance roster derived from unbounded enrollment fetch (R-02) (P1)
20. Student-account roll-up is a client join over all contracts (R-03) (P1)
21. Schedule client week-scan caps at 100 lessons (R-01) (P1 growth)
22. Student 360 attendance block UUID-slice fallbacks (P2)
23. No books/package section in Student 360 (P2)
24. Assessments lack group context (P2)
25. No enrollment history timeline (P2)
26. Room registry absent — room is free text on sessions (BC-scope, do not build) (P2)
27. `CertificateDetail` UUID fallback without certificate number (P3)
28. Emoji nav icons read as unpolished for an ERP (P3)
29. Version/effective-date semantics unexplained inline in book config (P3)
30. Some empty states still lack a permission-gated CTA (P3)

## 4. TOP 15 WORKFLOW PROBLEMS

1. Registration partial failure → orphaned student, no resume (W3)
2. Teacher's day is not representable — no scoped schedule, no groups (W6)
3. Coordinator cannot staff groups (assignment unexposed) (W6/R4)
4. Attendance recordable through the UUID legacy screen (W10)
5. Promotion possible with no policy guard and prompt-grade UX (W5)
6. Admission converts to enrollment with no forward trace (W4)
7. Finance flow proven exactly once — operational volume never exercised (W12)
8. Payment/receipt path untested under receipt-failure conditions in live use (W12)
9. Wizard finance step vs Blueprint contract divergence unratified (W3)
10. Catalog knowledge (packages) never reaches the registration flow (W3/W7)
11. Schedule → attendance handoff pre-fills group but not session (W1/W9)
12. Exception-finding (stuck enrollments, aging balances) requires manual list-scanning (W5/W12)
13. Group departure semantics enrollment-only; group-level view of departures absent (OPEN)
14. Duplicate-student detection only at creation, only over latest 100 (W3)
15. No E2E browser pass recorded on the current build — workflows verified by unit tests only

## 5. TOP 15 VISUAL/IA PROBLEMS

1. Legacy attendance table: raw UUID columns (worst screen in product)
2. Student 360 length/hierarchy on mobile (no tabs)
3. Assessment tables: UUID fragments under low permission
4. Salary rendered as a plain DetailItem among contact fields
5. Catalog state not in URL — back button breaks the mental model
6. "Student Progress" label ≠ destination
7. Dashboard money total without scope disclosure
8. Misleading search affordances on legacy lists
9. Prompt-style inputs remaining (Promote)
10. Emoji iconography inconsistency
11. Session room free-text renders inconsistently (`—` vs absent)
12. Book version forms: dense, undocumented effective-date rules
13. Some empty states have no CTA (groups/lessons/sessions)
14. 403s render as generic "Request failed (403)" in older screens
15. StatusBadge prints raw enums where no label is passed (readable but inconsistent with finance surfaces)

## 6. P0/P1/P2 CLASSIFICATION

**P0 (blocks safe launch):** retire legacy `/attendance` · wizard resume affordance · wizard-vs-blueprint payment ruling · demo-data seeding for the 4-Sept gate (authorized act) · commit the branch (process).
**P1 (major weakness):** teacher "my lessons" · salary visibility ruling · teacher-assignment API exposure (authorization) · assessment UUID fallbacks · canonical seed roles · admission→enrollment link · catalog deep links · honest search on legacy lists · dashboard total disclosure · Student 360 tabs · server filters (lessons date, enrollments group, account aggregation) · doc synchronization.
**P2 (improvement):** books in 360 · group-context assessments · progress timeline · enrollment history · registration↔package join · empty-state CTAs · promote drawer.
**P3 (polish):** icons · fallback labels · inline config help · 403 copy.

## 7. RECOMMENDED REDESIGN ORDER

```
0. Commit/PR the branch (process — protects everything)
1. Attendance legacy-route retirement + redirect            UX_ONLY · trivial · P0
2. Wizard resume affordance + owner ruling on payment step  UX_ONLY + governance · P0
3. Seed act (demo data + canonical roles)                   DATA/SEED · authorized act · P0/P1
4. 4-Sept acceptance-gate browser dry run                   VERIFY-ONLY
5. Teacher slice: "my lessons" filter + salary gating       UX_ONLY (+1 ruling) · P1
6. Assessment/legacy-list honesty (UUID fallbacks, search)  UX_ONLY · P1
7. Catalog route-driven state + breadcrumbs                 UX_ONLY · P1
8. Student 360 tabs (lazy, deep-linkable)                   UX_ONLY · P1
9. Teacher-assignment API exposure + Group/Teacher UI       BACKEND(API)+FE · authorization · P1
10. Server filters (lessons from/to, enrollments group_id,
    finance aggregation)                                    BACKEND(API) · P1
11. Doc synchronization act (stale governance)              DOCS · P1
12. P2 queue: books-in-360, group assessments, progress,
    registration↔package join                               UX_ONLY · P2
```

Steps 1–8 need zero backend, zero migrations, zero new permissions. Steps 9–10 are small authorized API acts on existing domains. Nothing in this order touches the do-not-build boundary (payroll, cash/treasury, expenses, scheduling BC, placement pipeline, attendance corrections, book sales, analytics — all remain unauthorized; Grammar Friends remains a GRAMMAR_BOOK inside Family & Friends, never a program).

---

UX RECONSTRUCTION: COMPLETE
MODE: READ-ONLY
SOURCE CHANGES: 0
DATABASE WRITES: 0
MIGRATIONS: 0
SEEDS: 0
TESTS: 0
STAGED: NONE
COMMIT: NONE
IMPLEMENTATION: NOT AUTHORIZED
NEXT STEP: OWNER REVIEW
STOP
