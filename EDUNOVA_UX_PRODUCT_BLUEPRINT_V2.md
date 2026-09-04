# EDUNOVA — UX/UI BLUEPRINT V2 — FINAL SPECIFICATION

**Status:** DESIGN-ONLY — READ-ONLY — NO CODE · NO MIGRATIONS · NO API CHANGES
**Date:** 21 August 2026
**V1 Reference:** `EDUNOVA_UX_PRODUCT_BLUEPRINT_V1.md` (21 Aug 2026, 31 sections, 74.5 KB)
**Deadline:** V1 operational — 5 September 2026 (15 days)
**Role:** Senior Product Designer + UX Architect — School ERP Specialist
**Sources Inspected (re-verified for V2):**
`frontend/src/App.tsx` (94 routes), `components/AppShell.tsx` (6 sections, 20+ items),
`api/client.ts` (1413 lines), `styles.css` (728 lines), `backend/app/main.py` (32 routers),
`screens/` (99 files), `Dashboard.tsx`, `ReceptionToday.tsx`, `StudentDetail.tsx` (704 lines),
`StudentsList.tsx`, `GroupsList.tsx`, `GroupDetail.tsx`, `GroupForm.tsx`, `EnrollmentForm.tsx`,
`AcademicCatalog.tsx`, `SourceBooksList.tsx`, `AttendanceWorkspace.tsx`, `InvoiceDetail.tsx`

---

## Table of Contents
1. Executive Decision — 2. V1 Blueprint Review — 3. UX Principles — 4. Information Architecture
5. Navigation — 6. Dashboard — 7. Reception — 8. Students — 9. Student 360 — 10. Registration
11. Groups — 12. Schedule — 13. Attendance — 14. Finance — 15. Academic Catalog
16. Package-first Books — 17. Assessments — 18. Student Progress — 19. Reports — 20. Search
21. RTL / Languages — 22. Responsive Design — 23. Design System — 24. Figma Screens F-01..F-10
25. User Flows — 26. Existing vs Proposed — 27. P0/P1/P2 — 28. 5-September Launch Scope
29. Implementation Order — 30. Risks — 31. Final UX Contract

---

## 1. Executive Decision

### V2 verdict

**V1 was directionally correct. V2 is the FINAL, shippable contract.**

V1 proposed a workflow-first restructuring (cockpit + 360 + package-first + schedule as P0). Re-inspection on 21 Aug confirms: every V1 diagnosis still holds, but V1 was 31 sections with 20 Figma frames — too broad for 15 days. V2 **narrows to 10 Figma screens, 6 P0 workspaces, and a single navigation that matches the target structure given in the brief.**

### What V2 decides — in one page

- **Navigation** = the 8-zone target in the brief, validated against live code. One change: `Lessons` demoted (secondary under Operations), `Enrollments` promoted to top-level under Registration (it had no nav item despite `GET /enrollments` existing), `Student Accounts` added as Finance roll-up.
- **P0 (must ship 5 Sept):** Students, Registration (wizard), Groups, Schedule (NEW — weekly + group), Attendance (workspace), Finance (Student Account → Contract → Payment → Receipt). Everything else is P1/P2 and never blocks P0.
- **Package-first is non-negotiable.** Flat `book_source_books` list removed from primary nav. `Academic Catalog` is the only entry to Subjects/Programs/Curricula/Levels/Packages; Package → Books is the books view.
- **Reception + Dashboard are distinct:** Dashboard = pulse (read-only). Reception = cockpit (actionable). Both derive from the same existing endpoints — no analytics engine.
- **Zero new backend.** Every P0 screen reads/writes via contracts already in `api/client.ts` + `main.py` (32 routers). Gaps (weekly `?from=&to=`, bulk attendance, server search) are marked MISSING with honest client fallbacks.

**Launch test (4 Sept):** a receptionist with one walkthrough creates a student (Arabic optional), enrolls to a group/package, creates a contract, records a payment, and checks remaining balance — all from Student 360 in <4 minutes. A teacher finds today's class on Schedule and records attendance.

---

## 2. V1 Blueprint Review

### What V1 got right (kept in V2)

- Workflow over tables; depth is progressive (subject→program first, inner layers on drill-down).
- Reception cockpit + Student 360 as the two primary workspaces.
- Schedule identified as the biggest P0 gap — still MISSING, still P0.
- Package-first diagnosis; Finance as student-centric roll-up; honest client-side fallbacks.
- Design tokens and stack preservation (React/Vite/TS + Tailwind/shadcn tokens in `styles.css`).

### What V2 corrects

| V1 item | V2 correction | Reason |
|---------|---------------|--------|
| 31 sections, narrative-heavy | Same 31 headings, tighter — each section now has Purpose / Existing / Proposed / States / Classification | Implementer needs decisions, not essays |
| 20 Figma frames (F-01..F-20) | **10 frames (F-01..F-10) exactly as brief §16** | 15 days — Figma must focus P0 only |
| Navigation was a proposal | **Validated against the target nav given in the brief** — adopted with two micro-improvements (Enrollments list, Student Accounts, Lessons demoted) | Brief's target nav is already well-formed |
| Reports/Notifications as full sections | **P2 — explicitly thinned.** V1 had 2 sections; V2 keeps them but marks as P2, with only honest derived "needs attention" | Must not pollute P0 |
| Design System mentioned motion (Framer Motion/Lenis) | **Removed.** Brief §13 explicitly forbids Awwwards effects/glassmorphism/heavy animation. V2 = clarity, speed, accessibility | School ERP, not marketing site |
| User Flows were implicit | **8 explicit flows (FLOW-01..08) with step-by-step paths** | Brief §17 requirement |
| Existing vs Proposed scattered | **Dedicated §26 table per area: ALREADY IMPLEMENTED / NEEDS UX REFACTOR / BACKEND EXISTS BUT UI MISSING / BACKEND DOES NOT EXIST** | Brief §18 requirement |

### Delta since V1 inspection

- Frontend grew from 87 to **99 files**, routes 74→**94** (new `/levels/:levelId/books*`, `/book-packages*`, `/scopes*`, `/academics/catalog` polish, `/reception` cockpit). No new backend capability was introduced — growth is route wiring around existing contracts.
- `AppShell.tsx` still has 5 sections + `Documents & Reports` (20 items). Target nav's 8 zones (Overview/People/Registration/Operations/Finance/Academics/Paper/Administration) remain **PROPOSED**.

---

## 3. UX Principles

Constraints every screen (§6–§19) must satisfy. Numbered for traceability.

**P-01 Workflow over tables.** If a job needs >2 page transitions, the workflow — not the user — is broken.
**P-02 Package-first.** Books live inside Packages; Packages inside Levels. Staff never browse a physical book outside its Package.
**P-03 One cockpit, one deep workspace.** Reception (today) + Student 360 (everything about one student) replace five fragmented lists.
**P-04 Context travels.** Once a student or group is selected, finance/attendance/schedule travel with it.
**P-05 Progressive depth.** Show Subject→Program first; reveal Curriculum/Level/Package only on drill-down.
**P-06 Honest emptiness.** No raw UUID as primary content. If a map is missing or permission denied: `—` + tiny "Names unavailable" note + next action.
**P-07 Arabic is a citizen, not a field.** Latin required, Arabic optional, `dir="rtl"` on inputs, never auto-translated; display shows Latin primary + Arabic secondary.
**P-08 P2 never pollutes P0.** Advanced KB, MAS import, advanced reporting stay behind Academics and add no controls to P0 workspaces.
**P-09 No corporate ERP.** Finance is Student Account → Contract → Payment → Remaining → Receipt. No ledger, no double-entry.
**P-10 Route is state.** Academic Catalog view, Schedule week, Student 360 tab live in the URL. Refresh never loses position.

---

## 4. Information Architecture

### Mental model (staff org chart, not ORM)

```
School
 ├── People        who we serve / who teaches
 ├── Intake        how a new student becomes enrolled
 ├── Operations    what happens every day in classrooms
 ├── Money         what is owed / paid / remaining
 ├── Academics     what is taught, at which level, with which books
 ├── Paper         what the system generates (templates, documents, receipts)
 └── Control       who can do what
```

### IA zones → navigation (§5)

| Zone | Purpose | Depth in IA |
|------|---------|-------------|
| Dashboard | Operational pulse | 1 |
| Reception | Actionable cockpit | 1 |
| People | Students (→360), Teachers | 2 |
| Intake (Registration) | New Registration wizard + Admissions + Enrollments lists | 2 |
| Operations | Groups, Schedule, Attendance, Lessons (secondary) | 2–3 |
| Finance | Student Accounts (roll-up, NEW), Contracts, Invoices, Receipts | 2 |
| Academics | Catalog (subject-first) → Package → Units → Assessments | 4 |
| Paper | Templates, Reports, Documents, Certificates | 1–2 |
| Administration | Identity, Academic Years, Classes, Settings | 1–2 |

All zones consume **existing endpoints** (`/students`, `/enrollments`, `/groups`, `/lessons`, `/sessions`, `/attendance`, `/finance/*`, `/curricula`, `/levels`, `/book-*`, `/assessments`, `/templates`, `/reports`, etc.). No new BC introduced.

---

## 5. Navigation

### Existing (EXISTING)
`AppShell.tsx` `NAV_SECTIONS` = 5 sections, ~20 items: Overview (Dashboard), People (Students/Admissions/Teachers), Operations (Reception/Groups/Lessons/Attendance/Assessments/Finance), Academics (Academic Years/Classes/Catalog/Subjects/Programs/Books), Documents & Reports (Templates/Reports/Operational Forms/Documents/Receipts/Certificates), Administration (Identity·Users/Roles/Permissions, gated `super_admin`). Reception uses any-of gate over 7 permissions. Topbar has `TopbarSearch` + `QuickActions (+New)` + Tenant switcher.

**Problems:** Subjects/Programs/Books/Curricula/Levels/Scopes as peers (schema-as-nav); catalog depth invisible; Lessons and Attendance as peers not as children of Schedule/Group; Finance detached; Documents & Reports mixes generation with consumption.

### Proposed — Target Navigation (PROPOSED — validates the brief)

```
Sidebar 240px (sticky) → 60px icon-only <1024px, persists in localStorage

OVERVIEW
  Dashboard               ◫  /dashboard
  Reception  (today)      🛎  /reception                      ← P0 cockpit

PEOPLE
  Students               👥  /students  → /students/:id (360)
  Teachers               👩🏫  /teachers

REGISTRATION
  New Registration       📋  /intake/new                     ← P0 wizard (reuses forms)
  Admissions             📋  /admissions
  Enrollments            🎟   /enrollments                    ← NEW list (GET /enrollments exists, had no nav)

OPERATIONS
  Groups                 🏫  /groups  → /groups/:id (roster/timetable/tabs)
  Schedule               📅  /schedule                       ← NEW P0 (weekly + group)
  Attendance             ✓   /attendance/workspace           ← primary; /attendance classic = secondary
  Lessons (secondary)    📘  /lessons                        ← kept, de-emphasized

FINANCE
  Student Accounts       💳  /finance/accounts               ← NEW roll-up (no new table)
  Contracts              📄  /finance/contracts
  Invoices               🧾  /finance/invoices
  Receipts               🧾  /receipts

ACADEMICS
  Academic Catalog       🗂   /academics/catalog              ← ONLY catalog in nav (subject-first)
  Assessments            📝  /assessments
  Student Progress       📈  /students/:id?tab=progress      ← P1 tab of 360

PAPER
  Templates              🖨   /templates
  Reports                📊  /reports
  Operational Forms      📄  /operational-forms
  Documents              📜  /documents
  Certificates           🎓  /certificates

ADMINISTRATION  (gated super_admin)
  Identity · Users/Roles/Permissions  🛡  /identity/*
  Academic Years / Classes            📅🏷  /academic-years, /classes

Topbar: [EduNova] [🔍 Find student — global] [＋ New ▾] [Tenant · school_id] [User] [Logout]
Breadcrumbs: Dashboard > Section > List > Detail  (human labels, never IDs)
```

### Decisions

| Change | Reason | Backend impact |
|--------|--------|----------------|
| Hide Subjects/Programs/Books/Curricula/Levels/Scopes from nav | Eliminates schema-as-nav (P-05). Reached inside Catalog | None — routes stay, hidden from nav |
| Promote Reception to cockpit (2nd item) | Daily home for primary user | None — `/reception` exists (`ReceptionToday.tsx`) |
| Add Schedule as P0 primary | Closes biggest V1 gap | NEW screen over `/lessons`+`/sessions`, no new endpoint |
| Add New Registration + Enrollments | Fixes fragmentation; Enrollments had no entry | Enrollments list = thin view over `GET /enrollments` |
| Attendance → workspace as primary | Attendance is an action on schedule/group | Points to `/attendance/workspace` (exists) |
| Student Accounts roll-up | Staff think student-first, UI was invoice-first | Read-only roll-up over `GET /finance/contracts`, no new table |

**DEPRECATED:** top-level Subjects/Programs/Books/Curricula/Levels/Scopes; duplicate +New inside Reception body (keep single global +New).

---

## 6. Dashboard

### Existing (EXISTING)
`Dashboard.tsx`: welcome line + 3 count cards (students/groups/lessons, gated by view perms). Header says "navigation/overview shell ONLY (ADR-043)" — respected then, insufficient now.

### Proposed (PROPOSED — operational pulse, not analytics)

Layout (1 col mobile, 2+1 grid desktop, same tokens):

```
Dashboard — Today · Monday 21 Aug 2026
  NEEDS ATTENTION (3 cards, from existing endpoints, permission-gated, failures isolated)
    [New admissions 4 NEW → Admissions] [Pending enrollments 7 → Students] [Outstanding 12 invoices → Finance]
  TODAY'S SCHEDULE (client date-filtered, limit 100, same as ReceptionToday)
    09:00 · G-A1 · Lesson 03 · M. Karim  [Open] [Take attendance] ...
  TODAY'S ACTIVITY (2 cards): Registrations today · Payments today
  QUICK ACCESS: [Find student] [New Registration] [Finance] ...
```

Data = same as `ReceptionToday.tsx` lines 70-161 (admissions, enrollments, contracts/invoices, lessons), no 403 spam, language "Needs attention / New / Pending / Outstanding" (already established). No analytics engine, no KPI thresholds invented.

Dashboard = **pulse (read-only, glanceable)**. Reception (§7) = **cockpit (actionable)**. Both share `useOperationalPulse()` hook (implementation detail, not design).

---

## 7. Reception

### Existing (EXISTING — good, kept)
`ReceptionToday.tsx` (358 lines): operational cockpit, not analytics. Parallel gated fetches (`/admission-requests`, `/enrollments`, `/finance/contracts`, `/lessons?status=SCHEDULED` limit 100) with per-section error isolation. Renders: Needs attention (New admissions / Pending enrollments / Outstanding invoices), Today's schedule (client `isToday` filter + sort), Today's activity (Registrations/Payments), Quick access. Language honest ("Needs attention", never "alerts").

**Keep, polish P0:** remove duplicate `TopbarSearch`/`QuickActions` inside the body (shell already has them), add to each schedule row a secondary **[Take attendance]** that lands in workspace with `?group_id=&session_id=` pre-filled.

---

## 8. Students

### Existing (EXISTING)
`StudentsList.tsx` (228 lines): paginated 20, debounced client search (bounded scan up to 500, honest "Only first N scanned" message, `studentSearch.ts`), View/Edit links. Correct and honest.

### Proposed — Students List (PROPOSED — polish P0)

Row: `Code | Name (Latin primary + Arabic secondary small RTL where present) | Guardian | Level (current enrollment) | Status | View`. No email in row (detail holds it). Keep search behavior (client scan V1, server `?q=` in P1 when backend adds it). Add sticky filter bar: Status (ACTIVE/INACTIVE) + Level (from `GET /levels`, client filter fallback, honest). Mobile: card list, not giant table (<768px via existing `@media`).

---

## 9. Student 360

### Existing (EXISTING — central, but monolithic)
`StudentDetail.tsx` (704 lines): identity card (code/status/email/phone/guardian + Arabic `الاسم/اللقب`), 4 summary chips (enrollments/groups/attendance/assessments+certificates), per-enrollment table (level · group · status · finance link · lifecycle actions + assign/transfer picker), per-enrollment attendance blocks, assessments table, certificates table. 8 parallel fetches behind 4 `canView*` gates, map joins (`subjectMap/programMap/groupMap/sessionMap`) with honest `—` / `slice(0,8)…` fallback. Uses `window.confirm/prompt` for lifecycle.

**Problems:** fan-out delays first paint; one file owns 5 workspaces; destructive dialogs feel unfinished.

### Proposed — Student 360 (PROPOSED — restructure without new endpoints)

```
Header: Karim Ben Ali (STU-A142)  [Edit]  — Latin primary, Arabic small RTL underneath
Identity card: code · status · phone · guardian · Arabic names (dir="rtl")
KPI strip (4, small, not cards): Enrollments · Groups · Attendance records · Assessments

TABS — deep-linkable  /students/:id?tab=enrollments  (first tab eager, rest on click)
  Enrollments | Groups | Attendance | Finance | Assessments
  ─────────────────────────────────────────────────────────
  Enrollments tab: table (Level · Subject·Program · Group · Status · Contract balance · Actions)
    Actions open a DRAWER (not window.prompt): title, reason textarea where required,
    Confirm → POST (activate/pause/resume/complete/cancel/withdraw/fail/promote), toast, refresh.
    Assign/Transfer group stays inline but inside the tab (same UX, scoped).
  Finance tab: per-enrollment contract strip (balance · Due · [Pay] [Refund] → InvoiceDetail)
  Assessments / Certificates tabs: same tables, lazy-loaded.

Empty per tab: "No enrollments — + Enroll this student" (with gate check).
Errors per tab: isolated ErrorState + "Names unavailable" tiny note when a map failed.
```

Every fetch already in the file stays, just batched per tab — eliminates 8-fetch fan-out. No new data shape.

---

## 10. Registration

### Existing (EXISTING, fragmented)
`StudentForm.tsx` (12 fields, Arabic `dir="rtl"`, duplicate-review gate over latest 100 students, never sends status/tenant_id, correct) + `EnrollmentForm.tsx` (247 lines, dependent chain Subject→Program→Curriculum→Level→Group with downstream clearing, validates `subjectId/programId/curriculumId/levelId`, group constrained by Subject+Program+Level, `initial_status` PENDING/WAITING_…, backend authoritative) → then assign/transfer on StudentDetail → then ContractForm. 4 pages, no progress, context re-entered 3×.

### Proposed — Guided Registration Wizard (PROPOSED — P0)

Route `/intake/new`, 4 steps reusing existing contracts (no new DTO):

```
Step 1 — Student identity
  Code · First/Last Latin (required) · First/Last Arabic (optional, RTL, never auto-filled)
  Gender · Birth date · Email · Phone · Guardian · Enrollment date
  Duplicate check: same as StudentForm (candidate list + "I reviewed — distinct record" checkbox)

Step 2 — Academic placement
  Subject → Program → Curriculum → Level
  (Downstream clears on upstream change — same as EnrollmentForm. Curriculum hidden behind Program.
   "No levels for this curriculum yet → Configure level" empty state preserved.)

Step 3 — Group
  Group (filtered by Subject+Program+Level) · Initial status
  Empty: "No groups match — leave empty and assign later" (already in EnrollmentForm).

Step 4 — Review & Finance intent (no payment yet)
  Summary: Student · Subject/Program/Level · Group · Package (derived from level) · Initial status
  CTAs: [Create enrollment → Go to Student 360]  [Create enrollment + create contract]
  Step 4 does NOT collect payment — that is §14.

Wizard shell:
  Stepper ○──●──○──○  Student ▸ Placement ▸ Group ▸ Review  +  [Back] [Next →]
  Save & exit at any step (enrollment created incrementally, same transaction boundary as today).
  Standalone fallbacks stay: /students/new, /students/:id/enroll, /admissions/new, /finance/contracts/new.
```

Wireframe (textual):
```
┌─ New Registration ──────────────────────────────────────────────┐
│ ○──●──○──○  Student ▸ Placement ▸ Group ▸ Review               │
│ [Student identity fields … with Arabic RTL inputs]             │
│ Duplicate candidates (if any): [ ] I reviewed — distinct       │
│                                        [Back]  [Next →]         │
└─────────────────────────────────────────────────────────────────┘
```

Validation, duplicate detection, confirmation, success (toast + navigate to `/students/:id?tab=enrollments`), error (backend message, never "Request failed (N)"), back navigation all covered. Draft preservation: wizard state in `sessionStorage` (P1 hardening).

---

## 11. Groups

### Existing (EXISTING)
`GroupsList.tsx` (92 lines): search + paginated table (code/name/status/capacity, View/Edit). `GroupDetail.tsx` (213 lines): header (code/status/capacity/branch/subject/program/curriculum/level via maps), status transition bar (`PLANNING→OPEN→ACTIVE→…→ARCHIVED` terminal, guarded `groups.update`, `transitionGroup`), Lessons table + Students (enrollments filtered client-side by `group_id`).

**Problems:** no timetable, no teacher at-a-glance, no direct attendance entry, students filtered over all enrollments (bounded pilot, but O(n)).

### Proposed — Group Detail (PROPOSED — P0)

```
Header: G-A1 · Niveau 03 · Imagine  [Edit] [Take attendance → /attendance/workspace?group_id=]
  Code · Status · Subject · Program · Curriculum · Level · Branch · Capacity · Academic Year
  Transitions: [→ OPEN] [→ ACTIVE] ... (same matrix, same perms)

TABS (deep-linkable)
  Roster      — enrolled students (name, enrollment status, guardian phone, [View student])
               Empty: "No students yet — enroll from Student 360"
  Timetable   — weekly grid Mon–Sat 08:00–18:00, slots = lessons (GET /lessons?group_id=)
               Slot: time · topic · teacher. Empty: "No lessons — [Schedule lesson]"
  Lessons     — full lessons table (existing) + [Schedule lesson]
  Attendance  — last 5 sessions + [Take attendance → workspace]
  Finance     — P1 roll-up of enrolled students' outstanding (see §14)
```

Timetable is P0 over `GET /lessons?group_id=` + client week filter (same honest slicing as Reception). P1: server `?week=`. Teacher shown from `Group` where available, otherwise `teacher_name` from lessons with "Teacher varies by lesson" hint — never raw `teacher_id`.

---

## 12. Schedule

### Existing (MISSING as product; fragments EXIST)
`LessonsList.tsx` (flat, status filter) + `LessonView.tsx` / `LessonForm.tsx` + `SessionForm.tsx` + `AttendanceWorkspace` session selector. `ReceptionToday` already does `GET /lessons?status=SCHEDULED limit 100` + client `isToday` filter. No calendar, no "what is happening now/where/with whom."

### Proposed — Schedule (PROPOSED — P0, the biggest V1 lift)

Route `/schedule`, two modes, same data, switchable:

```
Mode A — Weekly calendar (default)
┌─ Schedule — Week of 18 Aug 2026  [← Prev] [Today] [Next →]  [Group ▾] ┐
│ Mon  Tue  Wed  Thu  Fri  Sat  Sun                                      │
│ 08:00 ┌─────────┐                                                      │
│       │ G-A1    │  Lesson 03 · Imagine N03 · Salle 2 · M. Karim      │
│ 09:30 └─────────┘  [Open lesson] [Take attendance]                     │
│ …   (slots positioned by starts_at + duration_minutes)                 │
│ Empty week: "No lessons this week — check group timetables"            │
└────────────────────────────────────────────────────────────────────────┘

Mode B — Group timetable
  Selector: Group ▾ (same groups map as roster)
  Renders the same weekly grid filtered to one group.
  Also reachable from Group Detail → Timetable tab (same component, different entry).
```

Data: `GET /lessons` + `GET /sessions` (proxied), client date filter (same as ReceptionToday). No new endpoint. Shows: time, group, lesson, topic, teacher, room/subject/level via existing maps. Staff answer in one look: when / where / which teacher / which students / which subject-level. P1: server `?from=&to=&group_id=&teacher_id=` + drag-to-reschedule (requires new backend); V1 is read + navigate.

---

## 13. Attendance

### Existing (EXISTING — two surfaces)
Classic `Attendance.tsx` (single enrollment + session) — kept as secondary. Workspace `AttendanceWorkspace.tsx` (group → session → roster → save per student via `POST /attendance` loop, honest bulk limitation, Mark all Present, beforeunload guard).

**Problems:** no entry from schedule/group; roster loads enrollments then filters client-side; no history trend.

### Proposed (PROPOSED — P0)

Primary paths: `Schedule slot → Take attendance` and `Group header → Take attendance` and `Student 360 → Attendance tab → Take attendance` — all land in `AttendanceWorkspace` with `?group_id=` + `?session_id=` pre-filled (already supported). Workspace stays primary; classic view demoted to `/attendance` secondary (or hidden behind toggle). No new endpoint; bulk atomic endpoint stays MISSING and honestly surfaced ("Attendance is saved per student — retry any failures"). P1: bulk PATCH + summary chips (present/late/absent/excused).

---

## 14. Finance

### Existing (EXISTING, incomplete, P0)
`ContractsList.tsx`, `ContractForm.tsx`, `ContractDetail.tsx`, `InvoicesList.tsx`, `InvoiceDetail.tsx` (payments + refunds operational center, receipt `receipt:${paymentId}` idempotency, recording-only refunds). Finance detached from student/enrollment; lists are global (`GET /finance/contracts`, `GET /finance/invoices`). `InvoiceDetail` exposes `amount/balance/status`, payments table, record payment/refund forms, per-payment Receipt link.

**Problems:** Staff think student-first ("what does Karim owe?"), UI is invoice-first. Outstanding not visible in Student 360 without opening contract.

### Proposed — Student Account (PROPOSED — P0, no new accounting model)

**New view: Student Accounts (P0, no new table)** — Route `/finance/accounts` is a read-only roll-up over existing contracts/invoices:

```
┌─ Student Accounts — search [Karim]  [Outstanding only ☑] ───────────┐
│ Student · Enrollments · Contracts · Outstanding · Status · [Open]  │
│ Karim Ben Ali · EN-Imag-N03 · 2 contracts · 12 000 DZD outstanding │
│ [Open Student 360 → Finance tab]  [Open contract]                   │
└─────────────────────────────────────────────────────────────────────┘
Derived from GET /finance/contracts (already available); client joins student_id
via enrollment → contract. No new endpoint.
```

Workflow (P0 — invoice stays source of truth):

```
Student 360 → Finance tab → per-enrollment contract strip (balance · Due · [Pay] [Refund])
  → InvoiceDetail → record payment (amount+method+ref) or refund (reason+key+method) → toast + reload
  → per-payment [Receipt] → DocumentDetail (print/download)
```

Books in finance: line items are contract/invoice amounts — no separate "books accounting universe" (per brief). A package purchase is a contract line resolved via group/enrollment academic context, not a parallel ledger. UX rule: never allow payment > balance (client mirrors backend 409), amount field shows `Balance: X DZD` hint. P1: monthly statement export (reuse `Reports` → `finance.payment_list` data source, already a typed source per ADR-045 T2). Not in V1: installments, dunning, multi-currency.

---

## 15. Academic Catalog

### Existing (EXISTING — delivered, correct)
`AcademicCatalog.tsx` (364 lines): 4-state state-machine (`landing → subject → program → package`), two subjects EN/FR, 6 programs (F&F, Beehive, Grammar Friends / Loustics, Imagine, Édito), maps for curricula/levels/packages/products/sourceBooks, package-first within program. Honest counts, inactive filtered, `StatusBadge`s.

**Problems:** In-memory view (no deep links), publisher via `title.startsWith(program)` heuristic, Units/Assessments row `—`, refresh loses position.

### Proposed (PROPOSED — P0 polish, P1 depth)

V1: make views **route-driven**: `/academics/catalog` → `/academics/catalog/EN` → `/academics/catalog/program/:id` → `/academics/catalog/package/:entityId`. State in URL, history/refresh work. Publisher via server relation when available; keep heuristic as fallback with `—`. Add breadcrumbs (Catalog > Français > Imagine > …). P1: Package → Units → Lessons → Assessments drill-down (Units from Scopes where relation exists, Lessons from `GET /lessons` filtered by level/group). Wireframe reserved, not V1. Who uses it: Academic Coordinator daily; Reception rarely.

---

## 16. Package-first Books

### Existing (EXISTING, confusing per brief)
`SourceBooksList.tsx` (publisher source materials, title + publisher_ref, activate/deactivate only, `books.manage` gate, `include_inactive=true`) + inner routes `/levels/:levelId/books` and `/levels/:levelId/book-packages` (+ version lists/forms) — deep, level-scoped, technically correct per ADR-044 Phase 2 but exposed as flat CRUD. Primary `/books` screen is still a flat physical-book list.

### Proposed — Package-First (PROPOSED — CRITICAL, P1 books, P0 catalog)

Primary Books view is the Catalog, not `/books`:

```
Package card (Beehive 02)
  Cover placeholder · Code · MAS level (Niveau 03) · Scope (Units 1–6)
  Contains (3): Student Book · Workbook · Grammar Book
  [Open] [Manage versions (admin)]
```

Management (Academics only): Source Books (`/books`) stays but demoted to "Manage source books" inside Academics → not in main nav, not the landing. Its flat list is acceptable for the librarian role. Operational products/packages remain at `/levels/:id/books` (level-scoped) but reached via the catalog drill-down, not via nav. Versioning (`effective_from`, greatest-≤-today) stays behind the package card's "Versions" drawer. Rule: staff never see a physical book outside its Package. A package is what is sold; a book is what is inside it.

Brief example coverage:

```
ENGLISH                          FRANÇAIS
 Family & Friends → 01..06          Les Loustics → 01..06
 Beehive         → 01..06          Imagine        → 01..06
 Grammar Friends → 01..06          Édito          → A1..C1
Each level shows its Package(s); each Package lists its 2–4 physical resources
(Student Book / Workbook / Grammar Book / other authorized). Units → Lessons → Assessments under the Package (P1).
```

---

## 17. Assessments

### Existing (EXISTING, complete per ADR-034)
`AssessmentsList.tsx`, `AssessmentForm.tsx`, `AssessmentDetail.tsx`: `SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED` lifecycle (reschedule/reopen), roster-based per-student results (score/grade/pass_fail/comments), UNIQUE(assessment_id, student_id), notes.

### Proposed (PROPOSED — P1)

V1: keep list + detail + Student 360 assessments tab. Add to list a Program/Level filter (client join, same maps). P1: assessments in Group detail (upcoming/completed per group), and in Student Progress (§18) as a timeline. No new assessment type — 6-type/skill machinery was rejected (ADR-034 freeze) and stays rejected.

---

## 18. Student Progress

### Existing (MISSING as dedicated product; fragments EXIST in Student 360)
Progress is implied: enrollments (ACTIVE→COMPLETED), assessments (PUBLISHED), attendance, certificates. No dedicated view.

### Proposed (PROPOSED — P1)

Route `/students/:id/progress` (tab of Student 360 or standalone — P1). Per-enrollment timeline:

```
Karim — EN · Imagine · Niveau 03  [Enrollment EN-42, ACTIVE, Group G-A1]
08 Aug  Assessment N03-Unit03  14/20  PASS  [View]
12 Aug  Attendance G-A1-Session-12  present
15 Aug  Lesson 07  Completed  — Teacher M. Karim
```

Derived from `GET /assessments?student_id=`, `GET /enrollments/:id/attendance`, lessons for the group. No new backend; no invented aggregation. P1 because attendance/lesson wiring is not yet stable for a chart.

---

## 19. Reports

### Existing (EXISTING, ADR-045 T2)
`ConfigList.tsx` (`category="reports"` → `/reports`), `ConfigForm.tsx`, `ConfigRunner.tsx`: typed data sources (`enrollment.student_roster`, `academic.group_list`, etc.), HTML/PDF/XLSX (openpyxl, controlled formulas), distinct Reports vs Operational Forms at `/reports` and `/operational-forms`.

### Proposed (PROPOSED — P2)

V1: keep Reports/Operational Forms as configured — power-user/admin only, under Paper. P1 canned reports (one-click PDF/XLSX using the same engine, no new data source class): Student roster, Group list, Attendance sheet (already `attendance.roster_sheet`), Payment list.

---

## 20. Search

### Existing (EXISTING)
`TopbarSearch.tsx`: global student search (same client scan as `StudentsList`, debounced, `searchStudents(api,q)` over bounded pages). `StudentsList.tsx`: honest client search (scan, `scanned/truncated` meta, 500 cap). `GroupsList.tsx`: sends `search=` query (backend may ignore).

### Proposed (PROPOSED — P0 polish, P1 server)

Global search (topbar, P0): keep student-only, declare it. Placeholder: `Find student — name, code, phone, guardian`. Result row: `Code · Name · Guardian · Status · [Open Student 360]`. P0 polish: keyboard nav (↑/↓/Enter), `Escape` closes, `Ctrl+K` focuses. List search (P0): keep per-list (Students, Groups). Disclose honest scope ("Search scans loaded groups — refine if not found"). P1: `?q=` server when backend adds it; swap client filter for server without UI churn. Keep `QuickActions +New` as the single creation entry (remove duplicate +New inside Reception body, P-UX-06 fix).

---

## 21. RTL / Languages

### Existing (EXISTING, partial)
`StudentForm.tsx` correctly treats Arabic as optional, `dir="rtl" lang="ar"` on inputs, never auto-translates, `maxLength 100` matches backend. No page-level RTL, no locale switch.

### Proposed (PROPOSED — P0 minimal, P1 full)

| Area | V1 (P0) rule |
|------|--------------|
| Person names | Latin required, Arabic optional, inputs RTL as today. Display: Latin primary, Arabic small underneath where space allows (Student 360 header), `dir="auto"` so Arabic strings flip naturally. Never transliterate |
| Page layout | Keep LTR chrome for V1 (language-school staff operate in French as working language). RTL isolated to person-name cells and form inputs |
| Copy | Labels in French/English mix as already in `AcademicCatalog` ("English / Français") — acceptable for MAS pilot; no i18n toggle for V1 |
| Typography | `Inter` via `--font-sans`; Arabic glyphs fall back to system Arabic (Noto Sans Arabic if added via one Google Fonts link — low risk, high legibility). No full stack swap for V1 |
| Dates/numbers | `toLocaleDateString` / `toLocaleString` already used (`ReceptionToday`, `AcademicCatalog`, etc.) — keep; currency stays `DZD` as existing values |

P1: full `dir="rtl"` flip for entire shell when `lang=ar` (sidebar mirrored, tables mirrored, inputs default RTL). Requires auditing `styles.css` flex/grid — too risky for 15-day V1, reserved.

---

## 22. Responsive Design

### Existing (EXISTING)
`styles.css` has one breakpoint at `768px`: sidebar 240→60px icon-only, nav text/section titles hidden, content padding 24→16, grid 1 column, table `overflow-x: auto`.

### Proposed (PROPOSED — two modes, existing tokens)

| Viewport | Behavior |
|----------|----------|
| Desktop ≥1024px | Sidebar 240 sticky, topbar 60 sticky, content `max-width 1280` centered, tables full, wizard 2-col grids |
| Tablet 768–1023px | Sidebar 60 icon-only (existing), tables horizontal-scroll, forms single-col |
| Mobile <768px | As today + lists switch to **card list** (not giant tables) on `StudentsList`/`GroupsList` via `@media` — same data, fewer columns (name + status + View). Forms single col. No new library |

Touch targets ≥44px (already `var(--space-2) var(--space-4)` on `.btn`), tables never narrower than 600px (scroll container, not squashed).

---

## 23. Design System

### Existing (EXISTING, shadcn-style tokens in `styles.css`)
Tokens: `--color-primary #2563eb`, `--sidebar-width 240`, `--topbar-height 60`, radii `6/10/14`, shadows `sm/md/lg`, neutrals `50–900`, success/warning/danger triad. Primitives: `.card`, `.btn` (primary/secondary/danger), `.table`, `.badge` (success/warning/danger/neutral), `.input/.select`, `.label/.field`, `.alert` (error/success/info), `.empty-state`, `.loading-state`, `.detail-grid`, `.toolbar`, `.pagination`, `.brand`, `.nav-link` (active `primary-light`). **Missing:** drawers, dialogs, toasts, skeletons — needed for P0 polish.

### Proposed (PROPOSED — extend, do not replace; no new dep)

Additive tokens (P0, ~8 lines to `styles.css`):
```css
--color-overlay: rgba(17,24,39,0.4);
--radius-xl: 18px; --shadow-xl: 0 20px 40px rgba(17,24,39,0.16);
--focus-ring: 0 0 0 3px rgba(37,99,235,0.25);
--duration-fast: 140ms; --duration-normal: 220ms;
```

Components (P0, shadcn-compatible):

| Component | Use | Pattern |
|-----------|-----|---------|
| Drawer (right, 480px, overlay, Esc closes, aria-modal) | Enrollment lifecycle, group picker, registration review | `.card` inside, footer Cancel|Confirm. Replaces `window.confirm/prompt` |
| Dialog (center, 560px, overlay) | Destructive transitions (ARCHIVED, Cancel enrollment) | Title + body + Cancel + Confirm (danger) |
| Toast (bottom-right stack, auto-dismiss 4s, role="status") | "Student created", "Payment recorded" | Replaces inline notice that pushes layout |
| Skeleton (pulse) | Student 360 tabs, Dashboard cards while loading | Polished sibling of `LoadingState` |
| Search popover | Global topbar search results | role="listbox" + keyboard nav |
| Calendar grid (7 cols) | Schedule (§12) | CSS grid, slots `position:absolute` by `top = (mins/1440)*h`, no library |

Rules: no Framer Motion / GSAP / Lenis for V1 (motion is P1 eyecandy, not V1; only `transition: background 150ms` already in `.btn`). Animate only `transform`+`opacity` if added later. Every destructive action uses Drawer/Dialog with consequence text + reason textarea where backend expects it + real backend message on failure. Brief §13 is respected: clarity, speed, accessibility, consistency, readability over glassmorphism.

---

## 24. Figma Screens F-01..F-10

Source: brief §16. Exactly 10 screens. For each: Purpose / Primary user / Primary action / Secondary / Hierarchy / Components / States / Responsive.

### F-01 — AppShell
- **Purpose:** Navigation + chrome for every screen.
- **User:** All roles (gated per item via `isVisible`).
- **Primary action:** Navigate between workspaces.
- **Secondary:** Global search, +New, tenant switch, logout.
- **Hierarchy:** Brand → grouped nav (collapsible sections) → main area (topbar + content).
- **Components:** Sidebar (240/60), topbar (60), `TopbarSearch` popover, `QuickActions` menu.
- **States:** default; no-access (some sections hidden); loading tenant switch.
- **Empty/Error:** "No access — contact admin" when no perms.
- **Responsive:** 240→60 at 1024px, content `max-width 1280`.

### F-02 — Dashboard
- **Purpose:** Operational pulse — "what is happening today?"
- **User:** School Admin / Reception lead.
- **Primary action:** Triage — click an attention card to jump to its workspace.
- **Secondary:** Open Today's schedule item, quick access bar.
- **Hierarchy:** Needs attention (3 cards) → Today's schedule (table) → Today's activity (2 cards) → Quick access.
- **Components:** Attention cards, schedule table, activity cards, toolbar.
- **States:** loading, populated, empty (all 3 attentions 0), section-error (per card).
- **Responsive:** 3-col → 1-col; schedule table → card list on mobile.

### F-03 — Reception
- **Purpose:** Actionable cockpit — do today's work in one screen.
- **User:** Receptionist (primary).
- **Primary action:** Handle a new admission / pending enrollment / outstanding invoice (one click to detail).
- **Secondary:** Today's schedule with [Take attendance], Today's activity, Quick access.
- **Hierarchy:** Same as F-02 but with actionable CTAs per row (Dashboard is read-only, Reception has [Open] + [Take attendance]).
- **Components:** Same cards as F-02 but with per-row action links; schedule table with secondary CTA.
- **States:** same as F-02 + schedule CTAs gated by `attendance.record`.
- **Responsive:** same as F-02.

### F-04 — Students
- **Purpose:** Find and open a student.
- **User:** Receptionist, Admin, Teacher (read).
- **Primary action:** Search → open Student 360.
- **Secondary:** Filter by status/level, paginate, +Add Student.
- **Hierarchy:** Filter bar → search → table (Code | Name[Latin+Arabic] | Guardian | Level | Status | View) → pagination.
- **Components:** Toolbar (search + filters + CTA), table, pagination, honest "Only first N scanned" caption.
- **States:** loading, populated, empty, search-active, search-no-results, truncated.
- **Responsive:** table → card list on mobile (name + status + View only); filters stacked.

### F-05 — Student 360
- **Purpose:** Everything about one student — single workspace.
- **User:** Receptionist (primary), Admin, Teacher (read).
- **Primary action:** Understand enrollments + take enrollment action (activate/pause/transfer/… via drawer).
- **Secondary:** Attendance history, finance strip, assessments, certificates.
- **Hierarchy:** Header (name, code, Edit) → identity card → KPI strip (4) → tabs (Enrollments|Groups|Attendance|Finance|Assessments) → per-tab table + drawer for lifecycle.
- **Components:** Detail card, KPI strip, tabs, enrollment table with drawer, attendance blocks, assessments/certificates tables.
- **States:** per-tab loading/empty/error/no-access; drawer (confirm with reason textarea); no-tabs-access.
- **Responsive:** identity card 2-col → 1-col; tabs scroll horizontally on mobile; tables → card lists.

### F-06 — New Registration
- **Purpose:** Guided 4-step intake without re-entering context.
- **User:** Receptionist (primary).
- **Primary action:** Create student → enroll → assign group → confirm finance intent.
- **Secondary:** Duplicate review, back navigation, save & exit.
- **Hierarchy:** Stepper (1 Student ▸ 2 Placement ▸ 3 Group ▸ 4 Review) → step form → [Back][Next] + [Create enrollment → 360] / [Create enrollment + contract].
- **Components:** Stepper, forms (reusing StudentForm + EnrollmentForm contracts), duplicate candidate list + checkbox, group picker, review summary, toast on success.
- **States:** per-step validation error, duplicate candidates, no-levels-for-curriculum empty, no-groups-match empty, backend error (409/422), success → navigate to `/students/:id?tab=enrollments`.
- **Responsive:** stepper horizontal → stacked on mobile; form grid 2-col → 1-col; sessionStorage draft (P1).

### F-07 — Groups
- **Purpose:** Manage operational groups and their rosters/timetables.
- **User:** Receptionist, Admin, Academic Coordinator.
- **Primary action:** Create/edit group; view roster and timetable.
- **Secondary:** Status transitions, Take attendance.
- **Hierarchy:** Groups list (filter+search+table) → Group detail header (code/status/subject/program/curriculum/level/branch/capacity/AY) → transitions bar → tabs (Roster|Timetable|Lessons|Attendance|Finance P1).
- **Components:** List table + pagination, detail header, transition buttons, 5 tabs, weekly timetable grid, lessons table, students roster.
- **States:** list empty/search empty; detail loading; no-access; timetable empty ("No lessons — [Schedule lesson]"); roster empty ("No students yet — enroll from Student 360").
- **Responsive:** list table → card list on mobile; detail header grid 3→1; timetable grid → day-stacked cards.

### F-08 — Schedule
- **Purpose:** Answer "when / where / with whom is class?" in one look — weekly and per-group.
- **User:** All operational roles; Teachers see own groups.
- **Primary action:** Find today's/this week's class and open lesson or take attendance.
- **Secondary:** Week navigation (Prev/Today/Next), group filter, switch weekly ↔ group mode.
- **Hierarchy:** Week header (Week of … + [Prev][Today][Next] + [Group ▾] + [Mode toggle]) → 7-column calendar grid (Mon–Sat, 08:00–18:00, slots by `starts_at`+`duration`) → empty week ("No lessons — check group timetables").
- **Components:** Calendar grid (CSS grid, 7 cols, time gutter), slot card (time·group·lesson·topic·teacher·[Open][Take attendance]), group timetable variant (single group filtered).
- **States:** loading, empty week, truncated (limit 100 cap disclosed), permission-gated teacher view.
- **Responsive:** desktop 7-col grid → tablet horizontal-scroll → mobile single-day stacked cards. No drag/drop in V1.

### F-09 — Finance / Student Account
- **Purpose:** Answer "what does this student owe / what is paid / what remains?"
- **User:** Receptionist (collect), Accountant (reconcile), Admin.
- **Primary action:** From Student 360 Finance tab: see per-enrollment contract strip (balance/Due) → Record payment.
- **Secondary:** Student Accounts roll-up (`/finance/accounts`), Contract list/detail, Invoice detail (payments table + Record payment/refund + per-payment Receipt).
- **Hierarchy:** Student Accounts roll-up (search + Outstanding only) → Contract list → Invoice detail (header: number/status/amount/balance/contract link → payments table → refunds table → Record payment form → Record refund form).
- **Components:** Accounts roll-up cards, finance strip in Student 360 tab, invoice detail cards + tables + forms, receipt link per payment.
- **States:** no contracts ("No contract — [Create contract]"), no payments ("No payments recorded"), balance zero (pay form hidden), validation (amount > balance blocked), backend conflict (409), idempotency (receipt key).
- **Responsive:** accounts roll-up → cards on mobile; invoice detail grid 2→1; tables → card lists.

### F-10 — Academic Catalog
- **Purpose:** Browse MAS academic structure subject-first, package as primary books view.
- **User:** Academic Coordinator (primary), Admin, Reception (verify).
- **Primary action:** Subject → Program → Level → Package → Books drill-down.
- **Secondary:** Curricula/Levels/Package versions, breadcrumbs.
- **Hierarchy:** Landing (2 subject cards EN/FR) → Subject → Programs grid (curricula/levels/packages/books counts) → Program detail (Curricula table, Levels table, Book Packages table package-first) → Package detail (MAS level, scope, 2–4 Books table).
- **Components:** Subject cards, program cards with counts, 3 tables (curricula/levels/packages), package detail header + books table, breadcrumbs, StatusBadge.
- **States:** loading, program-not-found, package-not-found, no-curricula/no-levels/no-packages empties, deep-linkable routes (state in URL).
- **Responsive:** subject cards 2→1; program cards responsive grid; tables → scrolling; breadcrumbs collapsed on mobile.

---

## 25. User Flows

### FLOW-01 — New Student Registration (happy path, P0)

```
Reception → [New Registration] (/intake/new wizard)
  Step 1: Student identity (Arabic optional, duplicate check → checkbox "I reviewed — distinct")
  Step 2: Subject → Program → Curriculum → Level (downstream clears; "No levels" empty handled)
  Step 3: Group (filtered by S+P+L) · Initial status (default PENDING) — may leave empty
  Step 4: Review (Student · S/P/L · Group · Package derived from level) → [Create enrollment]
  → Success toast → navigate /students/:id?tab=enrollments (enrollment visible)
  Optional: Step 4 second CTA [Create enrollment + create contract] → /finance/contracts/new pre-filled
Failure paths: validation (409 student_code, 422 extra fields) → inline ErrorState with backend message; duplicate → candidate list forces review.
```

### FLOW-02 — Existing Student Re-enrollment (P0)

```
Students → search [Karim] → Student 360 → Enrollments tab → [+ Enroll]
  → EnrollmentForm with student_id pre-filled (same dependent chain) → [Create enrollment]
  → new row in enrollments table (status PENDING or chosen). Context (subject/program/level already visible) not re-entered.
Alternatively: Wizard Step 2 onward with student already selected (wizard also supports "Enroll existing student" entry).
```

### FLOW-03 — Find Student → Student 360 (P0)

```
Anywhere: Topbar [Find student — name/code/phone/guardian] (Ctrl+K) → type "Karim" (debounced, bounded scan) → result [Code · Name · Guardian · Status · Open]
  → /students/:id?tab=enrollments
Inside Student 360: header + identity card → KPI strip → tab content lazy-loaded.
  Group shown as link → /groups/:id. Contract shown as link → /finance/contracts/:id.
```

### FLOW-04 — Group → Attendance (P0)

```
Groups → /groups/:id → [Take attendance] (header) or Attendance tab → [Take attendance]
  → /attendance/workspace?group_id=G-A1 (group pre-selected)
  → pick Learning Session (starts_at · room) → roster (ACTIVE enrollments only) loads
  → per-enrollment attendance fetched (parallel) → drafts default "present", saved rows locked
  → edit per-student status (present/late/absent/excused) → [Save Attendance] (per-student POST loop, honest per-student failure) → toast "Saved for N"
  Failure path: section error per enrollment (retry), beforeunload guard if unsaved.
```

### FLOW-05 — Schedule → Attendance (P0)

```
Schedule (/schedule) → Weekly calendar → slot [Take attendance] (or Group timetable tab → same)
  → /attendance/workspace?group_id=&session_id= (both pre-filled) → roster + attendance as in FLOW-04
Classic path also: /attendance (single enrollment+session) as fallback.
```

### FLOW-06 — Student → Record Payment (P0)

```
Students → search → Student 360 → Finance tab → per-enrollment strip shows (Contract · balance · Due)
  → [Pay] or [Open contract] → Contract detail → Invoices → InvoiceDetail → payments table + [Record payment] form
  → enter amount (≤ balance, hint "Balance: X DZD") · method · ref → [Record payment] → POST → balance updates, table reloads, toast
  Error: amount > balance → 409 surfaced; invalid enum → 422.
```

### FLOW-07 — Student → Invoice / Receipt (P0)

```
FLOW-06 continues: InvoiceDetail per-payment row [Receipt] (canReceipt gate) → POST /receipts/generate {payment_id, idempotency_key:"receipt:${paymentId}"} → navigate /receipts/:id → DocumentDetail (print/download, SHA-256 integrity)
Refund: same InvoiceDetail → [Record refund] (amount · reason* · idempotency_key* · return_method · external_ref) → POST /finance/refunds → table reload.
```

### FLOW-08 — Academic Catalog → Package → Book (P1 books, P0 catalog)

```
Academics → Academic Catalog (/academics/catalog)
  Landing: [English] [Français]
  → Subject (EN) → Programs grid (F&F/Behive/Grammar Friends with counts curricula/levels/packages/books)
  → Program (Beehive) → Curricula table + Levels table + Book Packages table (package-first)
  → Package (Beehive Package 02) → header (MAS level · scope Units 1–6) → Books (2–4 rows: Student Book / Workbook / ...)
  → Book detail (from source or product version — admin-only Versions drawer)
Deep links preserved; flat /books ("Manage source books") reachable only via "Manage source books" link inside Academics.
```

---

## 26. Existing vs Proposed

Every area classified per brief §18:

| Area | ALREADY IMPLEMENTED | NEEDS UX REFACTOR | BACKEND EXISTS BUT UI MISSING | BACKEND DOES NOT EXIST |
|------|---------------------|-------------------|-------------------------------|------------------------|
| Navigation | 5 sections / ~20 items, permission-gated | 8 zones; Subjects/Programs/Books removed from nav; Enrollments + Student Accounts added | Enrollments list has endpoint, no nav | — |
| Students | List + Form + duplicate gate | Row polish (Arabic secondary, status/level filter), mobile card list | — | Server search `?q=` (client scan is V1) |
| Student 360 | Identity + enrollments + attendance + assessments + certificates (monolithic) | Tabs (lazy, deep-linkable), drawers replace prompts | Finance strip link to contract | — |
| Registration | Fragments (StudentForm + EnrollmentForm + assign/transfer) | Wizard 4 steps reusing same contracts | Wizard as orchestrator | Draft preservation (sessionStorage) = UX-only |
| Groups | List + Detail + Form | Detail tabs (roster/timetable/lessons/attendance) | Timetable grid (reads `/lessons?group_id=`) | Server `?group_id=` filter for enrollments (client scan V1) |
| Schedule | — | — | Weekly + group view over `/lessons`+`/sessions` (client week filter) | Server `?from=&to=` + drag/drop (P1/P2) |
| Attendance | Workspace (group→session→roster, per-student loop) + classic | Entry from schedule/group/student; workspace as primary | Bulk atomic endpoint honestly MISSING (per-student loop kept) | Bulk atomic POST |
| Finance | Contracts/Invoices/InvoiceDetail (pay/refund/receipt) | Finance tab in Student 360; validation (amount ≤ balance) | Student Accounts roll-up (read-only join over contracts) | Installments, dunning (P2) |
| Academic Catalog | 4-state in-memory (landing/subject/program/package), package-first within program | Route-driven deep links + breadcrumbs + publisher fallback | Package → Units → Lessons wiring for catalog depth (P1) | — |
| Books/Packages | SourceBooks flat list + level-scoped product/package CRUD | Package-first as catalog primary; `/books` demoted to admin | — | — |
| Assessments | List/Form/Detail, lifecycle | List filter by program/level; Group context (P1) | — | — |
| Student Progress | Fragments in 360 | Timeline as new tab (assessments+attendance+lessons) | — | Aggregated score (P2) |
| Reports | ConfigList/Runner (typed sources) | Canned one-click reports (P1) | No new source, reuse existing | Advanced analytics (P2) |
| Search | Global + per-list client scan | Keyboard nav, `Ctrl+K`, honest scope disclosure | — | Server `?q=` (P1) |

**Rule:** the coding agent must not implement any "BACKEND DOES NOT EXIST" item as a P0 frontend task. Flag it; keep the honest client fallback.

---

## 27. P0 / P1 / P2

### P0 — Must ship 5 Sept (otherwise the school cannot operate)

Students, Registration (wizard), Groups, Schedule (weekly + group), Attendance (workspace), Finance (Student Account → Contract → Payment → Receipt). Plus shell: AppShell restructuring, Dashboard pulse, Reception polish, drawers/dialogs/toasts/skeletons.

### P1 — Useful, shortly after (weeks)

Academic Catalog route-driven polish + Package→Units→Lessons depth; Assessments in Group context + filters; Student Progress timeline; Teacher assignments; Canned reports; Server search/bulk attendance improvements; Full RTL shell flip; Assessments/Progress wiring.

### P2 — After V1 (months; never pollute P0)

Advanced Academic KB, MAS import, advanced analytics, installments/dunning, corporate accounting, drag-to-reschedule, notification engine, universal Person, automation.

---

## 28. 5-September Launch Scope

### In (ships)

8 workspaces / 10 Figma screens: F-01 AppShell, F-02 Dashboard, F-03 Reception, F-04 Students, F-05 Student 360, F-06 New Registration, F-07 Groups, F-08 Schedule, F-09 Finance/Student Account, F-10 Academic Catalog. Design additions: drawer/dialog/toast/skeleton (no new dep). Backend assumption: zero new endpoints/migrations/permissions — every P0 screen uses contracts already in `api/client.ts`.

### Out (explicitly deferred)

Everything in P1/P2 above, especially MAS import automation, full RTL flip, notification engine, advanced reports.

### Acceptance gate (4 Sept)

1. Receptionist with one walkthrough: create student (Arabic optional) → enroll to group/package → create contract → record payment → verify remaining balance — all from Student 360 in <4 min.
2. Teacher: open Schedule → find today's class → open lesson → record attendance.
3. Academic Coordinator: open Catalog → find program's packages → verify books per level.
4. All gated by existing permissions (no 403 surprises), honest empties (no raw UUID as primary), no `window.prompt` remains.

---

## 29. Implementation Order

Constraint: 15 calendar days, 1–2 frontend engineers. Every day ends shippable; P0 never blocked by P1.

| Days | Track | Deliverable | Dependency |
|------|-------|-------------|------------|
| D1–D2 | Navigation + Dashboard | Restructured `AppShell.tsx` nav (§5), Dashboard pulse, Reception kept, breadcrumbs | None — chrome only |
| D3–D5 | Schedule | `Schedule.tsx` (weekly + group, over `/lessons`+`/sessions`, client date filter) + Group timetable tab | Lessons data only |
| D6–D8 | Student 360 + Registration | 360 tabs (lazy, drawers replace prompts) + Wizard 4 steps (reuses forms) | Student + Enrollment contracts (exist) |
| D9–D10 | Groups + Attendance | Group tabs (roster/timetable/lessons) + Attendance entries from Schedule/Group/Student | Groups + Attendance contracts |
| D11–D12 | Finance | Student Accounts roll-up + Invoice polish + receipt link | Finance contracts exist |
| D13 | Academics | Catalog route-driven polish + package-first landing | No new data |
| D14 | System polish | Drawer/Dialog/Toast/Skeleton, topbar search keyboard, responsive card lists <768px, Arabic RTL inputs, honest fallbacks | All above |
| D15 | Buffer + verification | `pilot:eval` + manual browser pass (Reception→Student→Group→Schedule→Attendance→Finance), seed, demo data | — |

Figma F-01..F-10 runs ahead of code in the same order, so designer frames land in the same sprint. Parallelizable — designer does not block engineers.

---

## 30. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|------------|--------|------------|
| R-01 | Schedule has no server date filter; weekly view scans `limit 100` client-side; >100 lessons missed | Medium | High (P0) | Cap disclosed ("Showing first 100 — refine to see more") as `ReceptionToday` already does; add `?from=&to=` server filter in P1 |
| R-02 | Group students filtered client-side over all enrollments (`GET /enrollments` unbounded then `filter by group_id`) | Medium | Medium | P0: add `limit` + honest note; P1: `GET /enrollments?group_id=` server filter |
| R-03 | Finance roll-up is a client join (`GET /finance/contracts` → contract→invoice→payment) | High | Medium | Keep bounded scan with cap (same pattern as maps everywhere); P1 server aggregation |
| R-04 | Permission heterogeneity (6 roles × 8 workspaces) | High | Medium | Keep single `useAuth()` gate per section; add `/dev/permissions` probe page (P1) |
| R-05 | Full RTL flip post-V1 will touch every flex/grid/dir | Medium | High if attempted | V1: Arabic only on person fields, LTR chrome. Defer full RTL — explicit in §21 |
| R-06 | `window.prompt/confirm` replacement touches ~20 call sites | Low | Medium | Single `useDrawerConfirm()` hook; unit tests like `IdentityAdmin.test.tsx` (P0) |
| R-07 | vitest vs Playwright scope gap (nav/permission gates thin on unit) | Medium | Medium | Keep both: `vitest run` on PR + weekly Playwright on seeded demo data (`seed_demo_data.py`) |

---

## 31. Final UX Contract

### V2 decisions — binding for the implementer

1. **Navigation** = the 8-zone target in the brief (§5), validated. No Subjects/Programs/Books as top-level peers. Academic Catalog is the only subject-first entry. Reception is cockpit #2; Enrollments and Student Accounts added.
2. **P0 = 6 workspaces** (Students, Registration, Groups, Schedule, Attendance, Finance) + shell/cockpit. P1/P2 never block them. See §28 for the 4-Sept acceptance gate.
3. **Package-first is critical** (§16). `/books` flat list removed from primary nav. `Academic Catalog` Subject→Program→Package is the books view. Staff never see a physical book outside its Package. `book_source_books` terminology never shown to staff.
4. **Zero new backend for P0.** Every screen uses contracts already in `api/client.ts` + `main.py` (32 routers). MISSING items keep honest client fallbacks per §26. Implementer must flag — not invent — missing capabilities.
5. **Figma = 10 screens** (§24: F-01..F-10) before code, in §29 order. Labels/tests/states/responsive all specified.
6. **Arabic:** Latin required, Arabic optional, `dir="rtl"` on inputs, never auto-translated (§21). Full shell RTL is P1.

### What V2 is not

- Not a backend redesign (22 BCs, 25 migrations, DDD boundaries untouched).
- Not a new permission system (every gate already in `AppShell.tsx` + `ICurrentUser`).
- Not a notification/analytics/corporate-ERP engine (P2, explicitly excluded).
- Not a marketing rebrand (palette `#2563eb`, radii `6/10/14`, sidebar `240/60`, `Inter` preserved — only density and finish refined).

### What the implementer does next

1. Figma F-01..F-10 in §24 order (designer).
2. Code in §29 order (D1→D15) on `feat/frontend-ux-01` (do not add a UI library beyond Tailwind tokens already in `styles.css`; do not create migrations).
3. Verify on 4 Sept against §28 gate (Reception→Student→Group→Schedule→Attendance→Finance) with `seed_demo_data.py` demo tenant.

---

*End of V2. 31 sections, 10 Figma screens, 8 flows, implementation contract. Prepared 21 August 2026. Next act: Figma F-01..F-10 + implementation in §29 order. READ-ONLY — no files modified beyond this blueprint.*

