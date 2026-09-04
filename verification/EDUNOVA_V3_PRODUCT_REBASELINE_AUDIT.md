# EDUNOVA V3 — PRODUCT REBASELINE AUDIT

**Mode:** READ-ONLY / NO IMPLEMENTATION
**Date:** 2026-08-22
**Branch:** `feat/frontend-ux-01` @ `b506d9d` (249 dirty working-tree files — branch WIP, none staged)
**Graphify:** `graphify-out/GRAPH_REPORT.md` built from `b506d9d0` — graph is CURRENT (18,716 nodes · 50,575 edges · 815 communities)
**DB pre/post (read-only SELECTs only):** students=20 · enrollments=22 · groups=7 · teachers=7 · lessons=9 · sessions=3 · contracts=1 · invoices=1 · payments=1 · refunds=0 · group_teacher_assignment=0 · teacher_subject_capability=0 · source_books=64 · book_packages=35 · alembic=`d4e5f6a7b8c9`

---

## A. Executive Summary

EduNova has a **certified DDD backend** (23 routers + identity, 29 router registrations, 91 permission codes) and a frontend that has been aggressively rebaselined on `feat/frontend-ux-01` through five bounded UX acts (Registration wizard, Schedule weekly view, Books/Academic Catalog package-first, Finance Student Accounts, plus navigation/Reception/Dashboard). The **binding UX contract is `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (21 Aug 2026)**, and the implementation acts largely track it.

The product is **operable for the P0 launch loop** (Student → Registration → Group → Schedule → Attendance → Finance) with three material caveats:

1. **The Aug-15 governance layer is stale on several points** (permission counts, books, schedule, registration wizard) — later acts implemented what those documents still classify as missing. This is a documentation-currency conflict, reported in §D/§W, not silently resolved.
2. **Teacher→Group assignment exists only as an unexposed domain** (tables created by migration, zero rows, no API, no UI — deferred by explicit governance decision R8/R10/Q20). Groups therefore have no teacher; the schedule shows lesson-snapshot teachers only.
3. **The "School Financial Center" does not exist**: no cash/treasury, no expenses, no payroll anywhere in `backend/app` (verified by search). Finance = AR-side only (contracts → invoices → payments → refunds → receipts). Cash sessions were explicitly REJECTED in ADR-035; payroll is a future HR BC. Any expectation of a financial center is FUTURE, not a regression.

The single most dangerous residue for launch is **the legacy `/attendance` screen**, which is still routable and uses raw UUID slices as primary labels for sessions, enrollments and students — a wrong-student data-entry risk that the new `/attendance/workspace` was built to eliminate.

---

## B. Product Health

| Area | State | One-line justification |
|---|---|---|
| Backend | STRONG | Certified BCs (ADR-025…045), 91 permissions, tenant isolation, optimistic locking |
| Frontend | GOOD, uneven | 5 UX acts rebuilt the P0 surfaces; legacy screens (Attendance.tsx) and UUID fallbacks remain |
| Workflows | P0 loop WORKS | Wizard → group → contract → payment → receipt verified by acts + tests (34 files / 269 tests green) |
| Finance | AR-side COMPLETE, center ABSENT | Contracts/invoices/payments/refunds/receipts implemented; pricing/cash/expenses/payroll absent |
| Academics | STRONG | ADR-044 Phase 2 shipped: 64 source books, 35 packages, package-first catalog, GF correctly composed |
| Scheduling | INTERIM | Client-side weekly view over lessons/sessions; scheduling BC (rooms/recurrence/holidays/conflicts) still DESIGNED |
| RBAC | STRONG | Runtime roles, identity admin UI (super_admin), permission-gated nav — but docs stale on counts |
| Data | THIN | 20 students / 1 contract / 1 payment — insufficient to exercise the 4-Sept acceptance gate |
| Documentation | RICH but STALE in places | Aug-15 governance docs superseded on 4+ points by Aug-20/21 acts |

---

## C. Source-of-Truth Hierarchy (as found in the repository)

1. **ADRs** — `docs/architecture/adr/ADR-025…045` + root `ADR-021/024` + `ADR_INDEX.md`. Latest ratified: ADR-044 (configuration-driven academic model, 2026-08-15) and ADR-045 (document/report engine, 2026-08-16).
2. **Governance ratifications** — `governance/` (30 documents): Master Matrix, Master School Operational Scenarios (authoritative scenario map), Operational UX Blueprint, ADR-044/045 Phase-0 decision registers, MAS reference-data ratifications, Teacher Assignment ratification, identifier strategy.
3. **UX contract** — `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (binding, §31: 8-zone nav, P0=6 workspaces, zero new backend for P0, package-first books, Arabic optional/RTL-inputs-only).
4. **Implementation reports** — `verification/` (100+): Registration/Schedule/Books/Finance UX acts (21–22 Aug), Teacher Assignment Core (20 Aug), Arabic-name act, MAS acts, BCMP-001…015 certifications.
5. **Code + tests** — 23 API routers, ~60 frontend routes, seed `seed_identity_roles.py` (91 codes), `seed_demo_data.py`.

**Precedence rule applied here:** ratified governance > blueprint V2 > implementation reports > code. Where a *later implementation act* contradicts an *earlier governance snapshot*, that is reported as a currency conflict (§D), not resolved.

---

## D. Documentation Conflicts (summary — detail in §W)

| # | Conflict | Documents | Current truth (code-verified) |
|---|---|---|---|
| DC-1 | Permission seed counts | Scenarios/UX-Blueprint (Aug-15) say 56/56/6 codes | Seed contains **91 unique codes**; Teacher role = **8 canonical codes** (post-ADR-045 receipt/template/document/certificate/report + books additions) |
| DC-2 | Books "NOT IMPLEMENTED" | Scenarios §E/E1-E2, UX-Blueprint J9 | ADR-044 Phase 2 IS implemented: `books.py` router, 64 source books, 64 products, 35 packages, package-first catalog UI |
| DC-3 | Registration wizard absent | Scenarios (no wizard), UX-Blueprint J1/J2 | `/intake/new` 5-step wizard implemented (21 Aug act) using only existing endpoints |
| DC-4 | Schedule "no UI" | Scenarios §M ("Schedules: none") | Weekly Schedule + group timetable implemented (21 Aug act) — but as a **client-side view**, not the designed scheduling BC (see §K) |
| DC-5 | Student Accounts / finance hub absent | Scenarios cross-domain #12 ("no student finance hub — UX_ONLY") | `/finance/accounts` Student Account roll-up implemented (22 Aug act) |
| DC-6 | Attendance surfaces duplicated | Blueprint V2 §13 specifies the workspace | BOTH `/attendance` (legacy, UUID-leaking) and `/attendance/workspace` (new) are routed; nav points to workspace only |
| DC-7 | ADR-032 vs ADR-042 | Attendance anchored to `learning_sessions`, "no lesson bridge" vs Teaching Event Contract V2 | Sessions carry an optional lesson reference (session→lesson map used by Schedule/GroupDetail); boundary preserved but the "no bridge" phrasing in scenarios is stricter than current code |

None of these conflicts require code changes to resolve — they require a **documentation refresh act** (see §X).

---

## E. Current vs Intended Product

**Intended (from governance master scenario):**
```
PROSPECT → PLACEMENT → LEVEL DECISION → REGISTRATION → STUDENT → ENROLLMENT
  → GROUP → SCHEDULE → LESSONS → ATTENDANCE → ASSESSMENT → LEVEL COMPLETION
  → PROMOTION/REPEAT → NEXT LEVEL → BOOK PACKAGE → FINANCE → HISTORY
```

**Current (code-verified):**
```
                      REGISTRATION ✅ (wizard) → STUDENT ✅ → ENROLLMENT ✅ (11-state)
PROSPECT ⛔  PLACEMENT ⛔  LEVEL DECISION ⛔        → GROUP ✅ (no teacher/price/schedule config)
  → SCHEDULE ⚠️ (client weekly view)  → LESSONS ✅  → ATTENDANCE ✅ (workspace; legacy screen lingers)
  → ASSESSMENT ✅  → LEVEL COMPLETION ⛔  → PROMOTION ⚠️ (endpoint only; policy OPEN)
  → BOOK PACKAGE ✅ (catalog/config; NO sale)  → FINANCE ✅ (AR only)  → HISTORY ⚠️ (versions; snapshots DEFERRED)
```

The head (prospect/placement/level-decision) and the tail (level completion/promotion policy/book **sale**) of the lifecycle remain DESIGNED/OPEN, exactly as governance classifies them. The middle of the funnel is real.

---

## F. Capability Matrix

| Capability | Backend | API | Frontend | Data | Status |
|---|---|---|---|---|---|
| Students (CRUD, Arabic names) | ✅ | ✅ | ✅ | 20 | IMPLEMENTED |
| Admission requests | ✅ | ✅ | ✅ | 1 | IMPLEMENTED (pipeline states DESIGNED-missing) |
| Enrollment lifecycle (11-state) | ✅ | ✅ | ✅ incl. assign/transfer UI | 22 | IMPLEMENTED |
| Registration wizard | n/a (composes) | n/a | ✅ `/intake/new` | — | IMPLEMENTED (no rollback — honest failure) |
| Groups (CRUD + lifecycle) | ✅ | ✅ | ✅ | 7 | IMPLEMENTED (no teacher/price/schedule fields) |
| Teacher CRUD + lifecycle | ✅ | ✅ | ✅ | 7 | IMPLEMENTED |
| **Teacher→Group assignment** | ✅ domain+tables | ❌ **deferred** | ❌ | 0 rows | DOMAIN-ONLY (R8/R10/Q20 boundary) |
| Lessons lifecycle | ✅ | ✅ | ✅ | 9 | IMPLEMENTED |
| Schedule (weekly/group) | ⛔ no scheduling BC | (lessons/sessions) | ✅ client-derived | — | INTERIM (see §K) |
| Attendance sessions + records | ✅ | ✅ | ✅ workspace (+ legacy leak) | 3 sess | IMPLEMENTED |
| Assessments lifecycle + results | ✅ | ✅ | ✅ | — | IMPLEMENTED (UUID fallbacks §S) |
| Academic config (Curriculum/Level/Scope) | ✅ | ✅ | ✅ | 42 levels | IMPLEMENTED (ADR-044) |
| Books (source/product/package/versions) | ✅ | ✅ | ✅ package-first | 64/64/35 | IMPLEMENTED (config; **sale ⛔**) |
| Finance AR (contract/invoice/payment/refund) | ✅ | ✅ | ✅ + Student Accounts | 1/1/1/0 | IMPLEMENTED |
| Receipts (ADR-045 T5) | ✅ | ✅ 6 endpoints | ✅ | 0 | IMPLEMENTED |
| Templates/Documents/Certificates/Reports | ✅ | ✅ | ✅ | — | IMPLEMENTED (ADR-045; reports = config-driven defs, NOT analytics) |
| Group pricing | ⛔ | ⛔ | ⛔ | — | DESIGNED (BR-FIN-035; no price field) |
| Cash / Treasury / Expenses | ⛔ absent | ⛔ | ⛔ | — | NOT IMPLEMENTED (cash sessions REJECTED, ADR-035) |
| Payroll | ⛔ absent | ⛔ | ⛔ | — | FUTURE HR BC (governance-required) |
| Level completion / promotion policy | ⛔ | promote endpoint only | prompt-based action | — | PARTIAL/OPEN |
| Placement / prospect pipeline | ⛔ | ⛔ | ⛔ | — | DESIGNED (OPEN scope) |
| Identity/RBAC admin | ✅ | ✅ | ✅ (super_admin) | — | IMPLEMENTED |

---

## G. Role / Workspace Matrix

Navigation is fully permission-driven (`AppShell.tsx` filters per-item on permission codes; sections vanish when empty — verified in source).

| Role | Default landing | Visible workspaces (via seed codes) | Boundary verified |
|---|---|---|---|
| Super Admin | Dashboard | Everything + Identity Users/Roles/Permissions (systemRole gate) | ✅ |
| School Admin | Dashboard | Everything operational (no Identity section) | ✅ |
| Receptionist (custom role) | Reception cockpit | Reception, Students, Registration, Admissions, Enrollments, Attendance, (finance if granted) | ✅ runtime role pattern |
| Teacher (8 codes) | Dashboard→Schedule | Schedule, Lessons (via teaching.view), Attendance **view-only**, Students view | ✅ attendance.record absent → 403 verified in prior acts |
| Finance/Cashier | Student Accounts | Finance section (contracts/invoices/receipts) | ⚠️ no canonical seed role — custom-role only (OPEN per governance) |
| Academic Coordinator | Academic Catalog | Academics section (catalog/assessments) | ⚠️ no canonical seed role |

**Gap:** "Finance/Cashier" and "Academic Coordinator" personas have no canonical seed roles — every school must hand-build them. Governance marks the cashier role OPEN; recommend resolving before onboarding real staff (P1, RBAC/DATA-SEED).

---

## H. Registration / Admission / Enrollment

- **Wizard** `/intake/new`: Student → Academic Enrollment → Group → Finance → Confirmation, calling only existing endpoints (`POST /students`, `/enrollments`, `/enrollments/{id}/assign-group`, `/finance/contracts`, optional payment). Failure at any step is surfaced honestly; **no rollback exists** (backend has none) — a half-registered student is possible and must be finished manually. EVIDENCE: `RegistrationWizard.tsx`, registration act report §B.
- **Admissions**: create/cancel/enroll/notes implemented; blueprint pipeline states (INQUIRY→WAITING→CONTACT_SCHEDULED→…) remain BACKEND_MISSING; auto admission→enrollment subscriber PLANNED-missing (scenarios A6).
- **Enrollment**: 11-state lifecycle fully exposed; assign/transfer-group UI now exists on StudentDetail (fixing the old U1/U2 P1 gaps); `RegistrationConfirm` route provides the confirm flow.
- **Residual gaps:** rollback absence (P1, BACKEND if ever built — governance required); duplicate-student detection is a bounded client review in StudentForm only (P2); promote still uses prompt-style input (P2 polish).

**PRIORITY:** P1 = wizard partial-failure recovery guidance (frontend text is honest but no "resume" affordance).

## I. Teacher

- CRUD + lifecycle + lesson-level substitute: IMPLEMENTED.
- **Teacher Assignment Core (20 Aug act):** `teacher_subject_capability` + `group_teacher_assignment` tables, entities, repositories, handlers (single-active-PRIMARY invariant), migration applied — **and deliberately stopped there**: no API endpoints, no frontend, no permissions (R8/R10 + Q20 boundary; separate authorization required). Both tables have **0 rows**.
- CONSEQUENCE: Groups show no teacher anywhere; Schedule teacher = lesson snapshot; TeacherDetail shows no groups/lessons. The UI cannot answer "who teaches Group A?" except lesson-by-lesson.
- **GAP:** SOURCE `EDUNOVA_TEACHER_ASSIGNMENT_RATIFICATION.md` · CURRENT domain-only · INTENDED canonical Teacher→Group relationship · PRIORITY **P1** · TYPE API+FRONTEND (backend domain done) · ACTION: authorize the API exposure act — smallest possible slice: `GET/POST group-teacher-assignments` + Group detail "Teacher" section + TeacherDetail "Groups" section.

## J. Academics / Books

- Hierarchy verified in catalog UI and DB: Subject → Program → Curriculum → Level (42 active) → Package (35) → Book products (64) built from 64 publisher source books.
- **Family & Friends**: Starter (Class+Workbook, no grammar — correct), L1–L12 via odd/even unit-range partner resolution (U1–7 / U8–15), each package = Class Book + Workbook + **Grammar Friends as GRAMMAR_BOOK**. Grammar Friends appears **nowhere** as a program/curriculum/level/nav item — reclassification act holds.
- **Beehive**: Starter + L1–12, units 1–5 / 6–10 odd/even.
- **French**: Édito (A1…C1), Les Loustics (L1–L6), Imagine (L1–L4) — publishers OUP/Didier/Hachette FLE surfaced on program cards.
- Human labels everywhere in catalog (Class Book / Workbook / Grammar Book — never `MAIN_COURSE_BOOK`/`book_source_books`).
- **NOT implemented:** book **sale**/price/purchase-history (governance-required capability family), package→student handoff at promotion.
- **GAP:** P2 — the wizard/registration flow does not surface "this level requires Package X" (data exists; UX_ONLY join).

## K. Scheduling

- **Intended** (BD-006/ADR-014, scenarios §M): a scheduling BC — recurring group timetables, rooms as managed resources, holidays, cancellations, make-up lessons, conflict detection. STATUS: DESIGNED, not wired.
- **Current**: `Schedule.tsx` weekly view (Sat-first, prev/next/today, group/teacher/subject filters, lesson cards with attendance handoff) + GroupDetail timetable — derived client-side from `GET /lessons` + `GET /sessions`. Explicitly documented as interim with risk **R-01** (no server date filter; >100 lessons/week would be silently missed — currently 9 lessons total, so no live risk yet).
- **VERDICT:** TECHNICALLY FUNCTIONAL and adequate for launch scale; **do not confuse it with the intended scheduling system**. No recurrence, no holiday calendar, no room registry, no conflict checks, no make-up flow.
- **GAP:** P1 post-launch = server-side `?from=&to=` lesson filter; P2 = scheduling BC authorization (governance).

## L. Attendance

- Ratified actor model implemented: Reception/Admission records; Teacher view-only (403 verified in prior acts).
- New `/attendance/workspace` (roster-based, group-preselect via `?group_id=`, handoff from Schedule cards) is the primary surface.
- **BLOCKER-CLASS RESIDUE:** legacy `/attendance` + `/attendance/sessions/new` remain routed. `Attendance.tsx` shows `session.id.slice(0,8)`, `enrollment.id.slice(0,8)`, `student_id.slice(0,8)` as PRIMARY labels (lines 105–191, verified this audit) — the exact wrong-student risk (old U3) the workspace fixed. Nav no longer links it, but the route is reachable and bookmarkable.
- Corrections: REJECTED vocabulary (ADR-032) — governance required; thresholds/justified-absence: OPEN. Do not build.
- **GAP:** P0-adjacent, UX_ONLY, trivial: retire/redirect the legacy route to the workspace.

## M. Assessments

- Full lifecycle implemented (SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED, results with score/grade/PASS-FAIL, reschedule/reopen/notes).
- **Leakage:** `AssessmentDetail.tsx`/`AssessmentsList.tsx` fall back to `program_id.slice(0,8)`, `level_id.slice(0,8)`, `student_id.slice(0,8)` when the viewer lacks programs/levels/students view permission (verified lines 126–167 / 68–69). A grader without `students.view` grades UUIDs.
- No unit/final-assessment linkage (BACKEND_MISSING — unit structure exists in books config but not joined); types/triggers SUPERSEDED (do not reintroduce without governance).
- **GAP:** P1 UX_ONLY = replace UUID fallbacks with honest placeholders ("Level (no permission to view)"); P2 = assessments in Group context per blueprint §17.

## N. Finance

- **Implemented AR chain (verified endpoints + UI + tests):** contract (enrollment-anchored, DZD, base/discount/fee, issues first invoice) → invoice (PENDING→PARTIALLY_PAID→PAID) → payment (6 methods, amount ≤ balance) → refund (recording-only, idempotency key) → receipt (generate/list/download/config — printing always manual per Q12).
- **Student Account** `/finance/accounts` (22 Aug act): per-contract cards (multi-enrollment never merged), human DA money, derived status labels (derivation documented), payment dialog with before/after preview, honest failure states, bounded-search disclosure. 34 test files / 269 tests green at act completion.
- **Missing by design:** group pricing (no price field; contract amounts manual), PriceSnapshot (DEFERRED BD-026), billing/refund policy parameters (OPEN), delinquency/credit (OPEN), installments/dunning (P2).
- **Data note:** DB shows exactly 1 contract / 1 invoice / 1 payment (a 400 DA cash payment recorded through the live app on 22 Aug, documented in the Finance act report §N). The finance surface has effectively **never been exercised at operational volume**.
- **GAP:** P0 = seed realistic demo finance data before the 4-Sept gate; P1 = server-side account aggregation (current roll-up is a client join, risk R-03).

## O. School Financial Center

- **Verified absent:** searching `backend/app` for payroll/treasury/cash_session/expense matches nothing relevant. No cash drawer/session, no expense ledger, no treasury, no payroll — anywhere.
- **Governance position:** cash-session policy REJECTED (ADR-035 J7); payroll = future HR/Personnel BC (K5, "Do NOT claim payroll is implemented"); expenses never specified.
- **VERDICT:** NOT a gap against any ratified intent — it is FUTURE/GOVERNANCE_REQUIRED. A school expecting to run its cash drawer, expenses, or teacher pay through EduNova on 5 Sept **cannot**, and this must be communicated explicitly to the owner as an operating-model boundary, not discovered on launch day.
- **TYPE:** NOT_AUTHORIZED / FUTURE. Do not build without a Finance-BC extension ADR.

## P. Users / RBAC

- Identity BC (ADR-026/027): runtime-customizable roles, tenant-scoped assignment, permission-gated everything. Identity admin UI exists (`/identity/users|roles|permissions`, super_admin systemRole gate — the only role-name gate in the frontend, by design since no permission code exists for identity administration).
- **Seed truth:** 91 unique permission codes (grew from 56 with ADR-044 books + ADR-045 template/report/document/certificate/receipt families); Teacher = 8 canonical codes.
- Gaps: no canonical Cashier/Coordinator roles (§G); docs stale on counts (DC-1).

## Q. Student 360

- `StudentDetail.tsx` (704 lines): identity + Arabic name, enrollments table (level/group/status/finance column with human "Active · 5,000 DA remaining", confirm-registration link, assign/transfer group pickers, lifecycle actions), attendance per enrollment (last 20, name-resolved sessions), assessments (student-filtered, result summary), certificates, per-enrollment contract links.
- Against blueprint §9 (tabbed 360): current implementation is **long-page sections, not tabs** — acceptable density-wise but scrolling-heavy on mobile; drawers replaced most prompts.
- Residual leaks inside 360: attendance block title falls back to `enrollment.id.slice(0,8)` when level_code absent; session fallback `session_id.slice(0,8)` (lines 602/614/626).
- **GAP:** P2 = tab/lazy structure per blueprint; P2 = books section (data now exists via level→package, UX_ONLY join); P3 = leak fallbacks.

## R. UI / Design System

- Tokens preserved per blueprint §23/§31: palette `#2563eb`, radii 6/10/14, sidebar 240/60, Inter; drawers/dialogs/toasts/skeletons added by acts; `StatusBadge` gained human-label support + finance colors; `.account-cards`, `.book-cards` responsive grids (1-col mobile).
- Nav = the 8-zone V2 target (Dashboard/Reception · People · Registration · Operations · Finance · Academics · Documents · Administration), permission-filtered, verified in `AppShell.tsx`.
- Emoji icons in nav (👥🧾📅) are a placeholder aesthetic — functional, slightly unpolished for an ERP (P3).
- "Student Progress" nav item points to `/students` (alias, not a progress view) — honest per blueprint P1 status but mildly misleading as a label (P2: either build the timeline or relabel).
- No marketing/glassmorphism drift detected. Responsive: 7-col→4-col→day-list schedule; card lists <768px; RTL only on Arabic person fields (full flip deferred per R-05 — correct).

## S. Technical Leakage (verified this audit)

| Location | Leak | Severity |
|---|---|---|
| `Attendance.tsx` (legacy) 105–191 | session/enrollment/student UUID slices as PRIMARY labels + selector options | **P0-adjacent** (wrong-student risk; route reachable) |
| `AssessmentDetail.tsx` 126–167, `AssessmentsList.tsx` 68–69 | program/level/student UUID-slice fallbacks without view permission | P1 |
| `StudentDetail.tsx` 602/614/626 | enrollment/session UUID-slice fallbacks in attendance block | P2 (fallback-only) |
| `CertificateDetail.tsx` 77 | `id.slice(0,8)` fallback when no certificate_number | P3 (fallback-only) |
| Receipt/download filenames | `receipt-<8chars>.pdf` | ACCEPTED (filename, not a label) |
| Finance surfaces (accounts/contracts/invoices/receipts) | — clean after the 22 Aug act (re-verified) | — |
| `AdmissionForm.tsx` 150, Book*Form date slices | `slice(0,10)` on ISO dates | NOT leaks (dates) |
| Raw enums | `PARTIALLY_PAID` etc. eliminated on finance; `StatusBadge` still prints raw status where no label passed (enrollment/group/lesson statuses are readable enums — acceptable) | P3 |

## T. P0 Blockers (block normal school operation / the 4-Sept gate)

| ID | Blocker | Type | Action |
|---|---|---|---|
| P0-1 | Legacy `/attendance` UUID screen reachable | UX_ONLY | Redirect route → `/attendance/workspace`; delete or quarantine screen |
| P0-2 | Demo/verification data thin (1 contract, 1 payment, 3 sessions, 9 lessons) — the 4-Sept acceptance gate cannot be honestly executed | DATA/SEED | Extend `seed_demo_data.py` (deliberate, authorized seeding act — not this audit) |
| P0-3 | Registration wizard partial failure leaves a half-registered student with no resume path | UX_ONLY (frontend guidance) | Add "continue where it failed" affordance linking to Student 360 next step |
| P0-4 | No teacher visible on any Group (assignment unexposed) — receptionists cannot answer "who teaches this group?" | API+FRONTEND (domain done) | Smallest exposure slice per §I; needs authorization |
| P0-5 | 249 dirty files / nothing committed on `feat/frontend-ux-01` — all five UX acts are uncommitted working tree; one accidental reset destroys the launch | PROCESS | Owner decision: commit/PR the branch |

## U. P1 Gaps (major operational weakness)

1. Assessment UUID fallbacks (§M/§S).
2. Server-side lesson date filter for Schedule (R-01) and enrollment `?group_id=` filter (R-02).
3. Finance server aggregation for Student Accounts (R-03) + canonical Cashier role (§G).
4. Teacher "my lessons/groups" default view (teacher_id filter exists backend-side).
5. Admission→enrollment traceability link (scenarios A6/U8).
6. Level→required-package surfacing in registration/promotion (§J).
7. Student Progress: real view or relabel (§R).
8. Documentation refresh act (DC-1…DC-7) — stale governance misleads every future act.
9. Dashboard counts capped at list-page length (U12 in UX blueprint) — label or bound them.
10. Search honesty: backend still ignores `search` on students/groups lists; bounded client search notes exist on new screens, legacy lists still imply server search (U4).

## V. Backend Gaps (require authorization — do NOT build ad hoc)

| Gap | Governance status |
|---|---|
| Teacher-assignment API exposure | Ratified domain, API deferred (Q20) — needs a small authorization act |
| Group pricing (price field + GroupPriceSet) | DESIGNED (BR-FIN-035) — Board scope |
| Scheduling BC (recurrence/rooms/holidays/conflicts/make-up) | DESIGNED — governance required |
| Level completion + promotion policy | BR-056 designed; parameters OPEN |
| Prospect/placement pipeline | DESIGNED; scope OPEN |
| Book sale / purchase history | GOVERNANCE_REQUIRED (new capability family) |
| Cash/treasury/expenses/payroll | REJECTED (cash sessions) / FUTURE BC (payroll) |
| Attendance corrections | REJECTED vocabulary — governance required |
| Reports/analytics/notifications | NOT modules — zero endpoints; ADR-045 report *definitions* only |

## W. Documentation Conflicts — resolution recommendations

- **DC-1/2/3/4/5:** the Aug-15 `EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` + `EDUNOVA_OPERATIONAL_UX_BLUEPRINT.md` predate the Aug-20/21/22 acts. Recommend a **documentation-synchronization act** appending a dated "§ Post-act synchronization (2026-08-22)" section to each (same pattern those docs already used for ADR-044/045 Phase 0), updating: permission counts (91/Teacher-8), books IMPLEMENTED (config, not sale), registration wizard, Schedule interim view, Student Accounts. Never edit historical classifications in place.
- **DC-6:** the blueprint should state explicitly that legacy `/attendance` is retired once P0-1 lands.
- **DC-7:** clarify in scenarios §4 that sessions may carry an optional lesson reference (display join only, no lifecycle bridge) — matches ADR-042 without reviving the rejected bridge.
- **UX Blueprint V1 vs V2:** V2 §31 declares itself binding; V1 is historical. No action beyond keeping both.

## X. Recommended Implementation Order (post-owner-review; recalculated)

```
X0  COMMIT/PR the branch (process — protects everything below)        RISK: none
X1  Attendance legacy-route retirement (P0-1)                          FRONTEND · no backend/DB/migration · trivial
X2  Wizard failure-resume affordance (P0-3)                            FRONTEND · none · low
X3  Seed act: realistic demo tenant (P0-2)                             DATA/SEED · deliberate writes · needs authorization
X4  4-Sept acceptance-gate dry run (blueprint §28, manual browser)     VERIFY-ONLY
X5  Teacher-assignment API exposure + Group/Teacher UI (P0-4)          BACKEND(API)+FRONTEND · migration NO (tables exist) · needs authorization
X6  Assessment UUID-fallback cleanup + legacy-list search honesty      FRONTEND · low
X7  Documentation synchronization act (§W)                             DOCS-ONLY
X8  Server filters (lessons date, enrollments group) + finance agg     BACKEND(API) · no migration expected · P1
X9  Student Progress / Group-context assessments / 360 tabs            FRONTEND · P1/P2
X10 Governance queue: pricing → scheduling BC → level completion       BOARD scope
```
Each slice: tests required (vitest focused + no weakening), Alembic head must remain `d4e5f6a7b8c9` except where a slice explicitly authorizes a migration (none expected in X0–X9), DB writes 0 except X3 (explicit).

## Y. DO NOT BUILD YET

Cash/treasury/expenses · payroll · book sales · scheduling BC · placement pipeline · attendance corrections · assessment types/triggers · analytics/notification engines · parent/student portals · full RTL shell flip · installments/dunning · MAS import automation (gates not re-verified) · any new permission vocabulary · any new pricing engine.

## Z. Final Product Contract (what EduNova IS on 5 Sept 2026)

A **reception-and-operations school ERP** covering: student identity (Latin + optional Arabic), registration wizard, admission requests, 11-state enrollments with group assignment, group lifecycle, lesson operations, weekly schedule view, roster attendance (Reception-recorded, Teacher view-only), assessment lifecycle, package-first academic catalog (English F&F/Beehive, French Édito/Loustics/Imagine, Grammar Friends as a Grammar Book), AR finance (student accounts → contracts → invoices → payments → refunds → receipts in DA), document/template/certificate engine, and runtime RBAC — all permission-gated, human-labeled, tenant-isolated.
It is **not** a cash office, a payroll system, a book store, a scheduling engine, or an analytics platform, and it does not decide placements or promotions.

---

## FINAL SCORE

```
PRODUCT HEALTH:  7/10  — P0 loop real; edges (teacher-on-group, data volume) unproven
FRONTEND:        7.5/10 — five strong acts; legacy attendance + fallback leaks remain
BACKEND:         8.5/10 — certified BCs, clean contracts; deferred exposures by design
UX:              7/10  — human-readable on new surfaces; legacy/permission-fallback leaks
WORKFLOWS:       7/10  — middle of the lifecycle solid; head/tail designed-only
FINANCE:         7/10  — AR chain complete and honest; pricing/center absent by design
ACADEMICS:       8.5/10 — hierarchy + books + MAS mappings verified end-to-end
SCHEDULING:      5/10  — good interim view; intended BC not started
RBAC:            8/10  — solid engine + UI; canonical roles missing for 2 personas
DOCUMENTATION:   6.5/10 — exceptional depth, stale currency on 5+ load-bearing points
DATA:            4/10  — demo tenant far too thin to prove launch readiness
TESTING:         7.5/10 — 269 frontend tests green + backend suites; browser E2E thin
OVERALL:         7/10  — launchable on 5 Sept IF X0–X4 land; not before
```

## TOP 20 BLOCKERS

1. Uncommitted branch (249 dirty files) — entire rebaseline at risk (P0-5)
2. Legacy `/attendance` UUID screen reachable (P0-1)
3. Demo data too thin to execute the 4-Sept acceptance gate (P0-2)
4. No teacher visible on groups — assignment API unexposed (P0-4)
5. Wizard partial-failure has no resume path (P0-3)
6. Finance flow exercised exactly once in the database
7. Assessment grading can show student UUIDs (permission-fallback)
8. Backend ignores `search` on legacy students/groups lists (misleading UI)
9. Dashboard counts capped at first page (misleading numbers)
10. No canonical Cashier role — finance staff onboarding is manual RBAC work
11. No canonical Academic Coordinator role
12. Schedule client-side week scan caps at 100 lessons (silent truncation risk as data grows)
13. Group students resolved via unbounded client join (R-02)
14. Student-account roll-up is a client join over all contracts (R-03)
15. Stale governance docs (91≠56 permissions etc.) will misdirect the next implementer
16. Level completion/promotion policy OPEN — promotions are unguarded manual actions
17. No admission→enrollment traceability link
18. Level→required-package not surfaced at registration (books data unused in the flow)
19. Student 360 mobile ergonomics (long page, no tabs)
20. No browser-level E2E pass recorded against the current build (unit tests only)

## TOP 10 QUICK WINS

1. Redirect `/attendance` → `/attendance/workspace` (minutes, removes the worst leak)
2. Commit/PR `feat/frontend-ux-01`
3. Replace assessment UUID fallbacks with "No permission to view" placeholders
4. Remove/label `search` inputs on legacy Students/Groups lists
5. Label Dashboard counts as "first page" or drop them
6. Relabel "Student Progress" nav → "Students" (until the real view exists)
7. Add admission-detail → enrollment link (data present)
8. Show the level's Book Package on RegistrationConfirm (client join, data present)
9. Seed canonical Cashier + Coordinator roles (one seed edit, needs authorization)
10. Append post-act synchronization notes to the two stale governance docs

## TOP 10 HIGH-RISK AREAS

1. Uncommitted working tree (single-point-of-loss for 5 acts)
2. Manual finance amounts with no pricing source — typo-prone money entry
3. Client-side schedule derivation as lesson volume grows past 100/week
4. Registration wizard non-transactionality under real reception load
5. Promotion without policy — students can be promoted arbitrarily
6. RBAC drift: 91 codes, docs at 56 — audits and role design against stale truth
7. OneDrive-hosted repo (file-sync interference already observed in prior sessions)
8. Live dev servers writing to the shared DB during verification (the stray 400 DA payment)
9. MAS import gates unverified — any import act now would run on assumptions
10. Full-RTL expectations vs deferred flip — Arabic-first staff experience is partial

---

COMPREHENSIVE AUDIT: COMPLETE
MODE: READ-ONLY
SOURCE CHANGES: 0
DATABASE WRITES: 0
MIGRATIONS: 0
SEED CHANGES: 0
API CHANGES: 0
FRONTEND CHANGES: 0
STAGED: NONE
COMMIT: NONE
IMPLEMENTATION: NOT AUTHORIZED
NEXT STEP: OWNER REVIEW
STOP
