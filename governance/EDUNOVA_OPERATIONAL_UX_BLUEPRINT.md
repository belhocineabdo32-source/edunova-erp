# EDUNOVA OPERATIONAL UX BLUEPRINT

**Type:** Governance documentation — UX analysis + gap prioritization (documentation-only; no capability change) · **ADR-044 RATIFIED 2026-08-15 (architecture direction only)** — configuration UX surfaces for curriculum/books/assessment-plans remain IMPLEMENTATION GAP / FUTURE ACT (no routes, screens, or capabilities exposed by ratification)
**Date:** 2026-08-15
**Primary inputs:** `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` · `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (authoritative) + their referenced sources (BD registry, ADRs, domain specs, policy catalogs, MVP scenarios) + current erp backend/frontend evidence
**Rule:** no invented capability/endpoint/permission/policy; OPEN decisions stay OPEN; superseded decisions remain historically visible; current ratified decisions drive operational UX (attendance actor = Reception/Admission; Teacher view-only).

---

## 1. UX Principle (from the operational model)

- The user should operate the SCHOOL workflow, not the domain architecture. "Enroll Student in Group" is the UX phrase for the domain chain Student → Enrollment → Group **only where the backend already supports the combined operation** (it does: enrollment create with optional group + assign/activate).
- "Promote Student" must NOT be presented as a single operation: the domain pieces exist (enrollment promote) but level-completion policy parameters are OPEN — present the pieces, not an invented composite.
- Permissions drive visibility; roles are never hard-coded in the frontend (permission-based gating, 31 screens verified).

---

## 2. Personas (repository-supported)

| Persona | Permission set (current seed) | Operational scope | Notes |
|---|---|---|---|
| Super Admin | 56 codes (full) | everything operational | verified |
| School Admin | 56 codes (full) | everything operational | verified |
| Reception / Admission staff | runtime custom role (e.g., attendance.view/create/record + admission.*) via POST /api/v1/roles | admission intake + attendance recording | demonstrated; no canonical seed role |
| Teacher | 6 codes (students.view/update, teachers.view, attendance.view, teaching.view/update) | lessons + read-only attendance; **no attendance.record** (403 verified) | current ratified |
| Finance/Cashier | no canonical role; finance.* via custom roles | finance screens | OPEN whether a canonical role is needed (GOVERNANCE_REQUIRED) |
| Student / parent | not defined in erp | — | do NOT invent portals (roadmap Phase 2) |

---

## 3. User Journeys (12)

### J1 — New Prospect
- Steps: prospect arrives → inquiry (DESIGNED — backend missing) → placement test (DESIGNED — backend missing; policy params OPEN) → level decision (OPEN) → registration ✅ (admission-request create) → student ✅ (manual or via admission student_id).
- ACTOR: Reception/Admission. SCREEN: Admissions (current) — a future "Prospect" workspace would need the pipeline states (BACKEND_MISSING).
- NEXT ACTION today: create admission-request (admission.create) → enroll (admission.enroll, requires existing enrollment — ADR-033 §8).
- GAP: placement/level decision = BACKEND_MISSING + POLICY_UNDEFINED; prospect→student transition = OPEN.

### J2 — Student Enrollment
- UX phrasing: "Enroll Student in Group" (domain: Student → Enrollment → Group → Activate).
- Current: StudentDetail → "+ Enroll" (EnrollmentForm: subject/program/level/group/initial status) → row actions (Activate/Pause/Resume/…).
- GAPS: **UX_ONLY** — (a) Activate shown without a group → opaque invariant error ("A group must be assigned before activating") — P1; (b) assign-group/transfer-group endpoints exist, no UI — P1; (c) group selector optional at create, no explicit "assign to group" step — P2.

### J3 — Group Operations (Group Workspace)
- Current GroupDetail: status, capacity, branch, invoices-lessons table, students table (enrollment ids only), transition bar.
- Expected workspace sections vs capability: Students ✅ (id-only → UX_ONLY) · Lessons ✅ · Status lifecycle ✅ · Teacher ❌ (BACKEND_MISSING — group has no teacher field) · Schedule ❌ (BACKEND_MISSING/DESIGNED) · Pricing ❌ (BACKEND_MISSING — no price field; BR-FIN-035 design) · Assessment config ❌ (SUPERSEDED — ADR-034 freeze) · Attendance entry ❌ (UX_ONLY — sessions exist per group via attendance BC).

### J4 — Student 360
- Current StudentDetail: identity + enrollments (status + lifecycle actions) + attendance (first enrollment only) + "View group" links + "+ Enroll" + "+ New Admission" + "+ New Assessment" + per-enrollment Contract link.
- Sections vs capability: Admission ✅ (link) · Enrollment ✅ · Group ✅ (via enrollment) · Lessons — INDIRECT (no per-student lesson list; lessons are group-scoped — backend supports group filter on lessons; student→lessons would need enrollment→group join — UX_ONLY/DESIGNED) · Attendance ✅ (per enrollment, first only — UX_ONLY) · Assessment — no per-student assessment view (backend: results carry student_id — UX_ONLY) · Finance — per-enrollment contract link (UX_ONLY; no student finance hub) · Books ❌ (BACKEND_MISSING).
- GAP: the "360" is thin — student-centric views for lessons/attendance/assessment/finance are UX_ONLY (backend data exists via relations).

### J5 — Lesson
- Current: LessonsList → LessonForm (schedule; group/program/level/teacher from server) → LessonView (Start/Complete/Cancel/Postpone/Reschedule/Change teacher/Add note).
- Attendance entry from the lesson: NOT present (UX_ONLY — sessions are created separately under Attendance; lesson → group → session is a manual mental join; ADR-032 anchor means lessons ≠ sessions — document, do not bridge).
- Teacher: sees lesson actions (teaching.update ✅); attendance recording hidden (attendance.record absent) — permission-driven ✓.

### J6 — Attendance
- Reception/Admission: Attendance → sessions (view/create) → select ACTIVE enrollment + session → record (present/late/absent/excused) → confirmation ✅ · duplicate → 409 surfaced ✅ · ACTIVE-enrollment rule surfaced (hint + disabled state) ✅.
- Teacher: Attendance read-only (sessions + records), no record form, no New Session — verified.
- GAP: enrollment selector shows ids not student names (UX_ONLY, P1 — wrong-student risk); corrections ❌ (rejected vocabulary — GOVERNANCE_REQUIRED); thresholds (late/absence/excused justification) OPEN.

### J7 — Assessment
- Current: AssessmentsList → AssessmentForm (roster checkboxes) → AssessmentDetail (Start → grade per student (score/grade/PASS-FAIL/comments) → Complete → Publish (final) + Reschedule/Reopen + notes).
- GAP: results table shows student ids (UX_ONLY); roster not returned by response (grade form loads all students — UX_ONLY); no unit/final-assessment linkage (BACKEND_MISSING — no unit structure); types/triggers (SUPERSEDED — governance required to reintroduce).

### J8 — Level Progression
- Assessment → Level completion policy (BR-056) → Promotion/Repeat → Next level → Book package → Finance.
- Current: enrollment promote endpoint ✅ (prompt UX) · level completion ❌ (BACKEND_MISSING) · promotion parameters ❌ (POLICY_UNDEFINED) · repeat ❌ (OPEN) · book package ❌ (BACKEND_MISSING/GOVERNANCE_REQUIRED) · next-level finance: contract per enrollment ✅.
- UX rule: do NOT present a composite "Promote Student" beyond the enrollment promote action; promotion policy is OPEN.

### J9 — Books
- BUSINESS REQUIREMENT (documented): Level → Book Package → Book (ADR-002; per-Level links; group book price design).
- CURRENT IMPLEMENTATION: none (no book tables/sale/price/history). UX: no book UI exists or is fabricated. GAP: BACKEND_MISSING + GOVERNANCE_REQUIRED — **RATIFIED DIRECTION (ADR-044): publisher source book → distinct school operational book products; implementation remains a future act.**

### J10 — Finance
- Student/Enrollment → Contract ✅ → Invoice ✅ (issued with contract) → Payment ✅ (6 methods, ≤ balance) → Refund ✅ (recording only; reason + idempotency key) · Discount (contract discount) ✅ · Tuition/books/materials/activities pricing ❌ (group price BACKEND_MISSING; books GOVERNANCE_REQUIRED).
- UX: contract detail shows enrollment id (UX_ONLY); per-contract refunds list exists backend-side, UI shows per-invoice (UX_ONLY).

### J11 — Teacher
- View lessons ✅ · Start/Complete ✅ (teaching.update) · View attendance ✅ (attendance.view) · View assessment? assessment.view absent from Teacher (6 codes) → hidden by permission ✓ · No attendance.record ✓ (verified 403 + hidden UI).
- GAP: no "my lessons" per-teacher filter default (backend supports teacher_id filter — UX_ONLY); TeacherDetail shows no lessons (UX_ONLY).

### J12 — Admin Configuration
| Item | Classification |
|---|---|
| Programs / Levels / Academic Years / Classes | IMPLEMENTED (CRUD) |
| Groups (capacity/status) | IMPLEMENTED (price/schedule/teacher config missing → BACKEND_MISSING) |
| Pricing | BACKEND_MISSING (no group price) + DEFERRED (PriceSnapshot) |
| Books | RATIFIED DIRECTION (ADR-044) — implementation gap remains (BACKEND_MISSING + GOVERNANCE_REQUIRED) |
| Teachers | IMPLEMENTED (CRUD/lifecycle) — group assignment missing (BACKEND_MISSING) |
| Schedules | BACKEND_MISSING/DESIGNED (scheduling BC not wired) |
| Assessment configuration | RATIFIED DIRECTION (ADR-044, configuration surface) — lifecycle/catalog semantics preserved (ADR-034); reintroduction GOVERNANCE_REQUIRED |
| Roles / Permissions | IMPLEMENTED (runtime-customizable) |
| Policies | POLICY_UNDEFINED (parameters OPEN) |

---

## 4. Information Architecture (source-derived conceptual)

- Current nav (11 items + Dashboard) is module-per-BC and matches the operational mental model for the implemented modules. Missing from nav (conceptually): Configuration/Identity-Admin (roles/permissions are API-only — UX_ONLY), Finance sub-areas (Contracts/Invoices are linked, not nav-separated — acceptable), and "Prospect" (BACKEND_MISSING).
- Reports / Analytics / Notifications: **NOT modules — NEW CAPABILITY / GOVERNANCE REQUIRED** (zero backend endpoints). Dashboard must remain a navigation shell (ADR-043).
- Recommendation (documented only): keep module nav; add a Configuration section ONLY when roles/permissions/settings surfaces are built (UX_ONLY for roles; BACKEND_MISSING for settings).

## 5. Workspaces (purpose/actor/data/actions/permissions/backend/frontend/gaps)

| Workspace | Backend | Frontend | Gaps |
|---|---|---|---|
| A. Admission | ✅ requests/cancel/enroll/notes | ✅ | pipeline states BACKEND_MISSING; admission→enrollment link UX_ONLY |
| B. Student 360 | ✅ per relations | ⚠️ partial | student-centric lessons/attendance/assessment/finance views UX_ONLY; books BACKEND_MISSING |
| C. Group | ✅ CRUD+lifecycle | ✅ | teacher/schedule/pricing BACKEND_MISSING; id-only students UX_ONLY |
| D. Lesson | ✅ full lifecycle | ✅ | attendance entry UX_ONLY; group link id-only UX_ONLY |
| E. Attendance | ✅ sessions+records | ✅ | student names in selector UX_ONLY; corrections GOVERNANCE_REQUIRED |
| F. Assessment | ✅ lifecycle+results | ✅ | student names UX_ONLY; unit linkage BACKEND_MISSING |
| G. Finance | ✅ contracts/invoices/payments/refunds | ✅ | per-contract refunds UI UX_ONLY; pricing BACKEND_MISSING |
| H. Teacher | ✅ CRUD+lifecycle | ✅ | "my lessons" filter UX_ONLY; group assignment BACKEND_MISSING |
| I. Configuration | partial | partial | roles UI UX_ONLY; settings surfaces BACKEND_MISSING |
| J. Role/Permission | ✅ identity APIs | ❌ no UI | UX_ONLY (roles/permissions admin UI absent) |

---

## 6. "What Should the User Do Next?" (per major screen)

| Screen | Next actions (capability-supported only) |
|---|---|
| Student Detail | Edit · + Enroll · + New Admission · + New Assessment · per-enrollment Contract/View group/Activate/lifecycle |
| Group Detail | Edit · → status transitions · View lessons · View invoice (via lessons) |
| Lesson View | Start/Complete (per status) · Cancel/Postpone/Reschedule · Change teacher · Add note |
| Attendance | + New Session · select session/enrollment · Record (permission-gated) |
| Assessment Detail | Start → grade → Complete → Publish · Reschedule/Reopen · Add note |
| Contract Detail | View invoice · Cancel contract (ACTIVE only) |
| Invoice Detail | Record payment (≤ balance) · Record refund (reason + idempotency key) |
| Admissions | + New Admission · Cancel (NEW) · Enroll (NEW, existing enrollment) · Add note |
| Teachers | + Add Teacher · Edit · Deactivate/Reactivate |
| Dashboard | navigate to modules (shell only; counts advisory — see §9) |

---

## 7. Empty States

| Resource | Current empty state | Explains why? | Valid next action? |
|---|---|---|---|
| Students | "No students found" + hint (add a student if permitted) | ✅ | ✅ permission-gated |
| Groups | "No groups found" (no hint) | ⚠️ | ⚠️ no CTA text |
| Lessons | "No lessons" | ⚠️ | ⚠️ no CTA |
| Attendance sessions | "No sessions" | ⚠️ | ⚠️ |
| Teachers | "No teachers yet" + hint | ✅ | ✅ |
| Academic Years / Classes | "No academic years/classes" | ⚠️ | ⚠️ |
| Admissions | "No admission requests" + hint | ✅ | ✅ |
| Assessments | "No assessments" (no hint) | ⚠️ | ⚠️ |
| Finance contracts | "No contracts" + hint | ✅ | ✅ |
| Enrollments | "No enrollments" | ✅ (context) | ✅ via + Enroll |
GAP: several empty states lack a permission-gated CTA (UX_ONLY, P3).

## 8. Error States

- 403: surfaced as "Request failed (403)" ✅ (permission denied clarity: P3 — could explain permission) · 404: message from backend ✅ · 409: surfaced (duplicate attendance, group code conflict) ✅ · 422: backend detail surfaced ✅ · lifecycle transition failures: backend message surfaced ✅ but some are opaque (e.g., "A group must be assigned before activating" — P1 UX_ONLY: should be prevented/hinted in UI).
- GAP (P2): error text is backend-verbatim; several do not say "what the user can do next" (e.g., enrollment invariants, contract total validation is client-side ✅, finance balance rule is client-validated ✅).

## 9. Search / Filter / Dashboard / Responsive Audits

- **Search (P1, UX_ONLY/MISLEADING):** StudentsList/GroupsList send `search`; backend list endpoints ignore it → UI implies filtering that does not happen. Verified in source.
- **Filters:** Lessons status filter ✅ (backend-supported). Attendance/Teachers/etc. no filters (backend none — fine).
- **Dashboard (P2, UX/DATA REPRESENTATION GAP):** counts = `.length` of unfiltered list fetches; students list defaults limit=20 → count caps at 20. Verified in source (`s?.data?.length`; no limit param from Dashboard; backend default 20). Do NOT build a reporting backend; fix = label or bounded counts (documented only).
- **Responsive (P3):** sidebar 240px→60px <768px; tables overflow-x auto; detail-grid 1-col; no horizontal overflow at 1920/1366/768/390 (prior audit). Gaps: icon-only sidebar no tooltips; compact touch targets.

---

## 10. Priority Matrix

| ID | User | Journey | Problem | Impact | Priority | Gap Type | Backend | Frontend | Permission | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| U1 | School Admin | J2 | Activate without group → opaque invariant error | core enrollment flow | P1 | UX_ONLY | ✅ activate/assign-group | ❌ gating/hint | enrollments.update | UX audit; ADR-029 |
| U2 | School Admin | J2 | assign-group/transfer-group no UI | group changes manual/none | P1 | UX_ONLY | ✅ endpoints | ❌ | enrollments.update | scenarios C7/D5 |
| U3 | School Admin/Reception | J6 | attendance selector id-only (wrong-student risk) | correctness | P1 | UX_ONLY | ✅ | ❌ names | attendance.record | scenarios G2 |
| U4 | All | J1 | search inputs misleading | trust/accuracy | P1 | UX_ONLY | (no search) | ❌ misleading | — | UX audit; source |
| U5 | School Admin | J4 | Student 360 thin (lessons/assessment/finance views) | discoverability | P2 | UX_ONLY | ✅ relations | ⚠️ | respective .view | scenarios B/J4 |
| U6 | School Admin | J3 | Group workspace missing teacher/schedule/pricing | group ops | P2 | BACKEND_MISSING | ❌ | ❌ | — | GROUP_AGGREGATE_SPEC |
| U7 | School Admin | J10 | per-contract refunds list UI absent | finance view | P2 | UX_ONLY | ✅ | ❌ | finance.refund_view | scenarios J5 |
| U8 | School Admin | J2 | admission→enrollment link absent | traceability | P2 | UX_ONLY | ✅ | ❌ | admission.view | scenarios A6 |
| U9 | School Admin | J5 | lesson→attendance entry absent | workflow join | P2 | UX_ONLY | ✅ sessions | ❌ | attendance.view | scenarios F/G |
| U10 | All | J7 | assessment results id-only | clarity | P2 | UX_ONLY | ✅ | ❌ names | assessment.view | scenarios H2 |
| U11 | School Admin | J12 | roles/permissions admin UI absent | configuration | P2 | UX_ONLY | ✅ identity APIs | ❌ | (system roles) | RBAC scenarios |
| U12 | School Admin | J4 | dashboard counts capped at 20 | misleading | P2 | UX/DATA REPRESENTATION | ✅ lists | ⚠️ counts | — | UX audit; source |
| U13 | Teacher | J11 | "my lessons" default filter absent | teacher workflow | P3 | UX_ONLY | ✅ teacher_id filter | ❌ | teaching.view | scenarios F |
| U14 | All | §7 | empty states without CTA | guidance | P3 | UX_ONLY | — | ⚠️ | gated | empty-state audit |
| U15 | All | §8 | 403/opaque errors lack "next step" | recovery | P3 | UX_ONLY | — | ⚠️ | — | error audit |
| U16 | All | §9 | responsive polish (tooltips/touch) | mobile | P3 | UX_ONLY | — | ⚠️ | — | responsive audit |

## 11. Top 10 UX Problems

1. **U1** Activate-without-group opaque failure (P1/UX_ONLY) — root: group prerequisite not surfaced; recommended next Act: frontend hardening (hide/disable Activate + reason, or expose assign-group inline).
2. **U3** Attendance selector shows ids (P1/UX_ONLY) — root: no name resolution in selector; fix: resolve names from /students (frontend).
3. **U2** No assign/transfer-group UI (P1/UX_ONLY) — root: endpoints unexposed; fix: enrollment row actions.
4. **U4** Misleading search (P1/UX_ONLY) — root: backend ignores `search`; fix: remove inputs or label honestly.
5. **U5** Student 360 thin (P2/UX_ONLY) — root: student-centric views absent; fix: lessons/attendance/assessment/finance sections on StudentDetail.
6. **U6** Group workspace incomplete (P2/BACKEND_MISSING) — root: teacher/schedule/pricing not in group surface; requires backend (R-7/design) — Board scope.
7. **U7** Per-contract refunds list UI (P2/UX_ONLY) — root: UI shows per-invoice only; fix: contract refunds table.
8. **U8** Admission→enrollment link (P2/UX_ONLY) — root: no cross-link; fix: link from admission detail to the confirmed enrollment.
9. **U12** Dashboard counts capped (P2/UX-DATA) — root: list-length counts; fix: label as first-page or remove.
10. **U11** No roles/permissions admin UI (P2/UX_ONLY) — root: identity APIs unexposed; fix: configuration UI for roles/assignments (super-admin scope).

## 12. Do-Not-Build List (unless separately authorized)

Reports · Analytics · Notifications · Payroll/compensation engines · new pricing engines (Group price design is BACKEND_MISSING — build only via Board) · new workflow-engine implementation (domain entities exist; wiring is DEFERRED) · new permission vocabulary · parent portal · student portal · fabricated Mathematics/Cooking/Pastry model · book-sales capability (backend absent) · assessment types/triggers (rejected vocabulary) · attendance corrections machinery (rejected) · cash-session/finance-expansion surfaces.

## 13. Governance-Required List (OPEN — do not resolve here)

Mathematics structure · Cooking structure · Pastry structure · promotion parameters · repeat semantics · attendance late/absence thresholds + "justified absence" · compensation model · group-pricing implementation scope · books/materials/activities capability · placement pipeline/parameters · level-decision inputs · prospect→student transition · corrections capability · assessment types/triggers · delinquency/credit · cashier canonical role · reports/analytics/notifications authorization.

---

## Validation Notes
- Every IMPLEMENTED/UX_ONLY claim verified against current erp source (routes, screens, seed 56/56/6, dashboard/search code cited above).
- Every BACKEND_MISSING/DEFERRED/OPEN claim verified against the Master Matrix + scenarios + blueprint documents.
- No endpoint/permission/policy/UI invented; OPEN items remain OPEN; superseded decisions (attendance actor chain, cash-only payments, assessment types) remain historically visible with the current ratified decision marked.

## 14. ADR-044 PHASE 0 DECISIONS — UX SYNCHRONIZATION (2026-08-15)

The Q1–Q17 governance decisions (ADR-044 §11; `verification/EDUNOVA_ADR_044_PHASE0_GOVERNANCE_DECISIONS_RATIFICATION_REPORT.md`) resolve the previously OPEN configuration-surface questions. UX impact (direction only — no implementation, no UI):

- **Configuration workspaces** (previously OPEN): now anchored — Academic Configuration (Curriculum → Levels → Scopes/Units), Book/Product Configuration (Book Products per Level + Book Packages per Level), Assessment Configuration (school-owned Type + Skill catalogs, Plan versions with user-set Effective From), all governed by RBAC (School Admin + Custom Roles; School Owner delegates; domain rules authoritative).
- **Dual academic profiles**: level-based (language schools) and grade/school-year-based (Support Schools — Educational System → Stage → School Year/Grade → Track/Stream optional → Subject → Curriculum/Scope). UI must never hard-code either profile; both are tenant configuration.
- **CEFR**: optional per-Level metadata in the Level configuration surface (never mandatory, never a UI requirement).
- **Workforce**: Employee/Worker vs User Account distinction has no UI today (no employee screens); accounts remain RBAC-governed (existing user/role UI unchanged).
- **Historical preservation**: any future configuration UI must communicate versioned context (plan versions, effective dates) — direction only; do-not-build list unchanged (no configuration UI authorized by this act).

## 15. ADR-045 PHASE 0 DECISIONS — UX SYNCHRONIZATION (2026-08-16)

Q1–Q17 ratified direction (ADR-045 §9) — UX impact (no implementation):

- **Document/Report workspace** (future): distinct business concepts — Report vs Operational Form vs Official Document — must remain visibly distinct in any future UI (Q1); templates tenant-configurable (Q2); template management and certificate issuance are separate RBAC-delegable capabilities (Q3/Q4).
- **Payment receipt** (future): after Confirm Payment, the receipt is generated automatically but **printing is always a manual user action** — never an automatic print (Q12).
- **Attendance sheet** (future): paper-first mode is a school-configurable option; the UI must never imply the sheet is the attendance record (Q13).
- **Certificates** (future): school-configurable eligibility (Q6); issue/revoke/reissue with historical traceability (Q8); numbering and QR verification optional school settings (Q9/Q10).
- **Outputs** (future): Preview/Print/PDF/Excel per document type (Q16). Technology deferred (Q17) — no UI tooling selected.

## 16. POST-ACT CORRECTION — 2026-08-27 (ACT-15, authorized by GOV-12)

Nothing above this section has been edited. §1–§15 remain the record of what was believed on 2026-08-15/16. Authority: `governance/EDUNOVA_GOV_12_DOCUMENTATION_SYNCHRONIZATION_AUTHORIZATION_ACT.md` §5–§6; Product Truth V3 §25 PT-C5, §27/§30 safe-list item 10.

**Correction 1 — the permission count (lines 22–23).** The role table gives Super Admin and School Admin **"56 codes (full)"**. The live seed now holds **91** canonical codes in `OPERATIONAL_CANONICAL_CODES` (`backend/scripts/seed_identity_roles.py:54–179`), across **23** families, all unique — plus one authorized-but-**unassigned** code, `admission.decide`, in the separate `AUTHORIZED_UNASSIGNED_CODES` constant, held by no baseline role pending GD-5. Read "56 codes (full)" as "91 codes (full)". The **structural** claims in that table are unaffected and still stand: Finance/Cashier still has no canonical role (line 26), Reception/Admission is still a runtime custom role with no canonical seed (line 24), and three of the six personas remain unseeded.

**Correction 2 — books (J9 line 74, capability table line 90, J4 line 50, J8 line 69).** These record books as `CURRENT IMPLEMENTATION: none (no book tables/sale/price/history)` and as a remaining `BACKEND_MISSING + GOVERNANCE_REQUIRED` gap. **Book configuration has since shipped.** Backend: `backend/app/api/v1/books.py`; migrations `c3d4e5f6a7b8_add_book_source_resource_type_cefr.py` and `l6a1b2c3d8e9_adr044_phase2_books_configuration.py`. Frontend: `BookProductsList`, `BookProductForm`, `BookProductVersionsList`, `BookPackagesList`, `BookPackageForm`, `BookPackageVersionsList`, plus `SourceBooksList` / `SourceBookForm` and `AcademicCatalog`. The ADR-044 direction J9 records as ratified has been carried into a configuration implementation.

**Scope limit on Correction 2.** What shipped is book **configuration** — source books, book products per Level, book packages per Level, and their versions — which is precisely the "Book/Product Configuration" workspace §14 line 222 anchors. What J9 and J10 additionally name — **book sale, book price, purchase history, materials and activities pricing** — has *not* shipped. J10's "Tuition/books/materials/activities pricing ❌" and the do-not-build entry "book-sales capability (backend absent)" (line 205) both remain **true as written**, and the sales capability remains on the do-not-build list. This act corrects the configuration claim only.

**Correction 3 — the student finance hub (J4 line 50).** The Student 360 row reads *"Finance — per-enrollment contract link (UX_ONLY; no student finance hub)"*. A student-centric finance surface has since shipped: `frontend/src/screens/StudentAccounts.tsx`, with `StudentAccounts.test.tsx` and `StudentAccounts.act11.test.tsx`, reading `backend/app/infrastructure/persistence/finance/student_account_read_model.py`. Consequently gap **U5** ("Student 360 thin", line 177 / priority list item 5) is **partially discharged** on its finance leg only; its lessons, attendance and assessment legs are untouched and remain P2/UX_ONLY. U5 is not closed by this act — a partially discharged gap stays open with its remaining scope visible.

**Correction 4 — the schedule UI (capability table line 92, J3 line 46).** These record `Schedules | BACKEND_MISSING/DESIGNED (scheduling BC not wired)` and Schedule ❌ on the group workspace. A **schedule screen** has since shipped: `frontend/src/screens/Schedule.tsx`, covered by `Schedule.test.tsx`, `Schedule.act08.test.tsx` and `Schedule.act09.test.tsx`. **The J3 claim as written remains true**: what is still absent is *group-level* schedule and teacher configuration on the group surface — the Group aggregate still carries no schedule or teacher field, and lessons still carry the teacher. Gap **U6** ("Group workspace missing teacher/schedule/pricing", line 178 / priority item 6) therefore **remains open**, unchanged, and Board-scoped.

**Correction 5 — the registration wizard (J1 lines 34–35).** J1 records the intake journey's registration step as `✅ (admission-request create)` on `SCREEN: Admissions (current)`. A guided **wizard** has since shipped alongside those screens: `frontend/src/screens/RegistrationWizard.tsx` with `RegistrationConfirm.tsx` and `RegistrationWizard.test.tsx`. The Admissions list/form/detail screens still exist; the wizard is an addition. The steps J1 marks as backend-missing — inquiry, placement test, level decision — are **unaffected** and remain `BACKEND_MISSING` / OPEN, as does the "Prospect" workspace (line 101).

**Platform figures as of this act (verified at the close of ACT-27, 2026-08-27):** single Alembic head `b8c9d0e1f2a3`; OpenAPI surface 167 paths / 226 methods; backend suite 4270 passed / 4 skipped; frontend suite 43 files / 428 tests passed.

**What this correction does not do.** It authorizes no UI, closes no gap other than as stated above, and changes no priority. The do-not-build list (line 205) and the OPEN list (line 209) stand **verbatim and in full**. Gaps U1–U7 keep their original IDs, priorities and wording.


