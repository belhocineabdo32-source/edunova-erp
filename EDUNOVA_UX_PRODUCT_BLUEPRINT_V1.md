# EDUNOVA — UX / PRODUCT BLUEPRINT V1

**Status:** READ-ONLY DESIGN ACT — NO CODE · NO MIGRATIONS · NO API CHANGES
**Date:** 21 August 2026
**Deadline:** V1 operational — 5 September 2026 (15 days)
**Author role:** Senior Product Designer, UX Architect, School ERP Workflow Specialist
**Sources inspected:** `frontend/src/App.tsx` (74 routes), `AppShell.tsx`, `styles.css` (728 lines), `api/client.ts` (1413 lines), `Dashboard.tsx`, `StudentDetail.tsx` (704 lines), `StudentForm.tsx`, `EnrollmentForm.tsx`, `GroupDetail.tsx`, `GroupsList.tsx`, `StudentsList.tsx`, `ReceptionToday.tsx`, `AttendanceWorkspace.tsx`, `Attendance.tsx`, `LessonsList.tsx`, `InvoiceDetail.tsx`, `AcademicCatalog.tsx`, `SourceBooksList.tsx`, `QuickActions.tsx`, full `screens/` inventory (87 files)

---

## Table of Contents

1. Executive Summary
2. UX Problems Found
3. Product Principles
4. User Roles
5. Information Architecture
6. Navigation Structure
7. Dashboard
8. Student Management
9. Registration Workflow
10. Groups
11. Teachers
12. Schedule
13. Attendance
14. Finance
15. Academic Catalog
16. Books / Packages
17. Assessments
18. Student Progress
19. Reports
20. Search
21. Notifications
22. Arabic / French / English UX
23. Responsive Design
24. Design System
25. Figma Screen Inventory
26. P0 / P1 / P2 Priorities
27. 5-September Launch Scope
28. Recommended Implementation Order
29. Risks
30. Open Questions
31. Final UX Architecture

---

## 1. Executive Summary

### What EduNova is today

EduNova is a **DDD Modular Monolith** (FastAPI + PostgreSQL, 22 bounded contexts, 25 additive migrations, single head `c2a3b4c5d6e7`) with a **React 18 + Vite + TypeScript** pilot frontend on branch `feat/frontend-ux-01` (58 ahead of `main`, 74 routes, 87 screens). The backend is **certified and frozen** (Core Domain v1.0.1 + BCMP-001..015 + ADR-043/044/045). The frontend has grown **route-by-route** following the backend: every BC got its own screens, lists, forms and top-level navigation entries.

### Why the current frontend cannot launch on 5 September

The system works from a **database perspective** and fails from a **reception-desk perspective**:

- The navigation mirrors the schema (`Subjects / Programs / Curricula / Levels / Scopes / Books` as six independent menu items) — a non-technical registrar must understand the ORM to enroll a student.
- Critical **P0 workflows are fragmented across 4–5 screens** (create Student → enroll → assign group → create contract → record payment) with no guided path.
- The dashboard is decorative (three counts). Reception staff cannot answer "what needs doing today?" without opening six sections.
- Books are a flat list of physical titles — the MAS mental model is **Package → books**, not the reverse.
- Search is client-side scanning (up to 500 rows, honest but not scalable) and Groups search sends a `search=` param the backend ignores in some deployments.

### What this blueprint does

It proposes a **workflow-first, single-navigation restructuring** that:

- **Hides academic depth** behind a single *Academic Catalog* and a **Package-First Books** view.
- **Unifies reception work** into one cockpit (`Reception`) + one deep workspace (`Student 360`) + one transactional spine (`Student → Enrollment → Group → Finance`).
- Introduces a **Schedule (P0)** that does not yet exist.
- Preserves every certified permission and endpoint — no new backend capability is assumed. Where a gap exists (schedule calendar, group timetable, bulk attendance) it is marked **MISSING** and solved with explicit P0/P1/P2 staging.
- Ship the P0 slice by **5 September**: 8 workspaces, 18 screens, existing stack (React/Vite/TS + Tailwind/shadcn tokens already in `styles.css`).

**One line:** *Stop asking staff to navigate tables. Let them complete jobs.*

---

## 2. UX Problems Found

Audit method: read every route in `App.tsx`, every nav section in `AppShell.tsx`, every list/detail/form triple, plus `styles.css` tokens and `client.ts` contracts. Each finding is tagged:

- **[EXISTING]** — ships today
- **[PROPOSED]** — this blueprint
- **[MISSING]** — staff need, does not exist
- **[DEPRECATED]** — should be removed or hidden

### 2.1 Information-Architecture problems

| # | Problem | Tag | Evidence | Impact |
|---|---------|-----|----------|--------|
| P-IA-01 | **Schema-as-navigation** — 6 items (`Subjects / Programs / Academic Catalog / Books / Curricula / Levels / Scopes`) expose internal hierarchy as top-level choices. | EXISTING | `AppShell.tsx` lines 59-68, `App.tsx` 136-164 | New registrar must learn the ORM before enrolling. High cognitive load. |
| P-IA-02 | **Flat nav without task grouping** — Academics, Documents & Reports, People, Operations all at the same visual level. No "I want to register / run the school today" entry point. | EXISTING | `AppShell.tsx` `NAV_SECTIONS` (5 sections, 20 items) | Discoverability relies on reading every label. |
| P-IA-03 | **Duplicate entry points** — `Groups` from nav, but also from `StudentDetail` enrollment rows, `Academic Catalog`, `LevelsList` → `Scopes`. Same concept, three paths, no breadcrumbs. | EXISTING | `GroupDetail.tsx`, `AcademicCatalog.tsx`, `LevelsList.tsx` | User is lost after one drill-down. |
| P-IA-04 | **Dead-end navigation** — `AcademicCatalog` state is in-memory (`View` type `landing | subject | program | package`) with Back buttons that reset rather than follow the browser history. Refresh loses position. | EXISTING | `AcademicCatalog.tsx` 78-82, `useState<View>` | Feels like a prototype; no deep-linkable URLs. |

### 2.2 Workflow problems (P0)

| # | Problem | Tag | Evidence | Impact |
|---|---------|-----|----------|--------|
| P-WF-01 | **Registration is 4 disconnected forms.** Student form → EnrollmentForm (5 chained selects: Subject→Program→Curriculum→Level→Group) → Group assignment modals on `StudentDetail` → Contract form. No progress indicator, no context carry-over. | EXISTING | `StudentForm.tsx`, `EnrollmentForm.tsx` 22-26, `StudentDetail.tsx` 329-360 | A 2-minute reception task takes 8–10 clicks across 4 pages. Error-prone. |
| P-WF-02 | **EnrollmentForm exposes the full academic chain at once** (5 selects + initial status). The dependent filtering is correct but visually overwhelming; curriculum is shown even when irrelevant to the registrar. | EXISTING | `EnrollmentForm.tsx` 86-225 | Slow, intimidating on first use. |
| P-WF-03 | **Finance is detached from enrollment.** Staff see "No contract" in `StudentDetail` but must leave to `/finance/contracts/new` and re-enter student/enrollment context manually. | EXISTING | `StudentDetail.tsx` 489-504, `InvoiceDetail.tsx` | Remaining balance not visible where the decision is made. |
| P-WF-04 | **No Schedule.** There is `LessonsList` (flat table, status filter only) and `LessonView` but no weekly calendar and no group timetable. Staff cannot answer "what class is happening now/where?" | MISSING | `App.tsx` 109-111, `LessonsList.tsx` | P0 requirement unmet. |
| P-WF-05 | **Attendance has two disconnected modes** — classic single-record `Attendance.tsx` vs. workspace `AttendanceWorkspace.tsx` (group→session→roster). No entry from Schedule or Group is primary; both are reachable only via nav. | EXISTING | `App.tsx` 112-114, `Attendance.tsx`, `AttendanceWorkspace.tsx` | Staff navigate twice: find group, then find session. |

### 2.3 Usability problems

| # | Problem | Tag | Evidence | Impact |
|---|---------|-----|----------|--------|
| P-UX-01 | **Dashboard answers nothing operational.** Three cards: counts of students/groups/lessons. No "today's classes, outstanding payments, needs attention." | EXISTING | `Dashboard.tsx` | Dashboard ignored; staff use Reception as workaround. |
| P-UX-02 | **Tables show raw IDs.** When `subjectMap / programMap / studentMap` fetch fails or permission is missing, cells fall back to `slice(0,8)…` or raw UUID. | EXISTING | `GroupDetail.tsx` 129-135, `ReceptionToday.tsx` 278, `AttendanceWorkspace.tsx` 328 | Unprofessional, erodes trust. |
| P-UX-03 | **Search honesty not discoverability.** `StudentsList` explains client-side scanning (up to 500 rows) and truncates — correct but requires reading a paragraph to understand. Groups `search=` is sent to a backend that may ignore it. | EXISTING | `StudentsList.tsx` 117-124, `GroupsList.tsx` 18-26, `api/studentSearch.ts` | Feels fragile. |
| P-UX-04 | **StudentDetail is monolithic** (704 lines, 8 parallel fetches, 5 maps, lifecycle actions, group picker, attendance, finance, assessments, certificates, all permission-gated). Loads slowly; section errors are per-card but not aggregated. | EXISTING | `StudentDetail.tsx` | Hard to maintain; first paint delayed by fan-out. |
| P-UX-05 | **Destructive browser dialogs.** `window.confirm` / `window.prompt` for cancel/withdraw/fail/promote/reassign. No validation, no undo hint. | EXISTING | `StudentDetail.tsx` 288-303 | Feels unfinished for a school launch. |
| P-UX-06 | **Topbar duplicates work.** `TopbarSearch` and `QuickActions` (+New menu) appear both in the topbar (`AppShell.tsx` 218-219) and again in `ReceptionToday` header; tenant switcher is a raw button showing `tenant_id` string. | EXISTING | `AppShell.tsx` 207-224, `ReceptionToday.tsx` 172-177 | Noise in the most visible chrome. |

### 2.4 Design-system problems

| # | Problem | Tag | Evidence | Impact |
|---|---------|-----|----------|--------|
| P-DS-01 | **Only one visual density.** Every screen is `card + table + toolbar`. No distinction between *cockpit*, *detail*, *form*, *list* patterns — everything looks like an admin list. | EXISTING | All screens, `styles.css` | Reception urgency not communicated visually. |
| P-DS-02 | **No empty/loading/error consistency.** Some screens use `EmptyState`, others inline `<p className="text-muted">`. Loading is either `LoadingState` or a bare paragraph. | EXISTING | `Dashboard.tsx` 56, `StudentsList.tsx` 226, `GroupDetail.tsx` 183-184 | Polish gap for V1. |
| P-DS-03 | **No RTL groundwork.** Arabic fields have `dir="rtl" lang="ar"` only on inputs (`StudentForm.tsx` 227, 231). Page chrome, tables, drawers, navigation never flip. | EXISTING | `StudentForm.tsx`, `styles.css` | Arabic registrars get LTR layout. |

---

## 3. Product Principles

Principles are constraints. Every screen in sections 7–19 must satisfy them.

1. **Workflow over tables.** If a task requires more than two page transitions, the workflow is broken — not the user.
2. **Package-first academics.** Books exist inside packages; packages exist inside levels; levels inside curricula inside programs inside subjects. Staff never browse the inner layer without its parent.
3. **One cockpit, one deep workspace.** `Reception` (today + needs attention) + `Student 360` (everything about one student) replace five fragmented lists for daily work.
4. **Context travels.** Once a student or group is selected, finance, attendance and schedule travel with it — staff never re-select the same entity.
5. **Depth is progressive.** Show subject → program first; reveal curriculum/level/package/units only on drill-down. Default views never exceed two hierarchy levels.
6. **Honest emptiness.** If the backend has no data or the user lacks permission, the UI says *what is missing and what to do next* — it never shows a raw ID silently.
7. **Arabic is a citizen, not a field.** Any screen that touches a person supports RTL layout, Arabic typography and optional-first-name logic without auto-translation.
8. **P2 never pollutes P0.** Advanced academic KB, MAS import and advanced reporting live behind `Academics` and do not add controls to registration, attendance or finance.

---

## 4. User Roles

Roles are **permission sets**, not job titles. Backend permissions (`students.view`, `enrollments.create`, `attendance.record`, etc.) remain authoritative; the UX only decides which roles see which workspaces.

| Role | Persona | Primary workspaces | Cannot do |
|------|---------|--------------------|-----------|
| **Receptionist** | Front desk, non-technical, high throughput, Arabic + French | Reception, Student 360, Groups, Schedule, Attendance workspace, Finance (payment/record) | Manage templates, academic catalog structure, identity |
| **Academic Coordinator** | Owns programs/levels/packages, MAS-savvy | Academic Catalog, Books (Package-first), Assessments | Record payments, manage users |
| **Teacher** | Classroom operator, limited admin | Schedule (own groups), Attendance workspace, Student 360 (read), Assessments | Create enrollments, touch finance |
| **Accountant / Cashier** | Money in/out | Finance (contracts/invoices/payments/refunds/recefits), Student 360 finance strip, Reports (P1) | Change academic structure |
| **School Admin** | Owner, does everything reception + coordination + finance | All of the above | Identity administration |
| **Super Admin (system)** | Platform, multi-tenant | Identity administration (`/identity/*`) only | Daily school ops (intentionally hidden) |

**Nav gating (existing, kept):** `AppShell.tsx` `isVisible()` + `systemRole: 'super_admin'` for `/identity/*`. No new permission is invented; the blueprint only reorganizes *where* gated items appear.

---

## 5. Information Architecture

### Mental model (the org chart staff already have)

```
School
 ├── People          — who we serve and who teaches
 ├── Intake          — how a new student becomes enrolled
 ├── Operations      — what happens every day in classrooms
 ├── Money           — what is owed, paid, remaining
 ├── Academics       — what is taught, at which level, with which books
 ├── Paper           — what the system generates (templates, documents, receipts)
 └── Control          — who can do what

Not: Subjects → Programs → Curricula → Levels → Scopes → Books → Packages
     (that is the storage model — staff never think in those terms)
```

### IA (proposed, maps to navigation in §6)

| Zone | Purpose | Depth |
|------|---------|-------|
| **Dashboard** | Operational pulse, not analytics | 1 level: today + needs attention |
| **People** | Students (with 360), Teachers | 2 levels: list → 360/detail |
| **Intake** | New Registration → Enroll → Assign Group → Contract | Guided wizard; also reachable as standalone lists |
| **Operations** | Groups, Schedule, Attendance | Schedule is calendar + group timetable |
| **Finance** | Student Accounts, Payments, Invoices, Refunds, Receipts | Account = student-centric roll-up, not a new table |
| **Academics** | Catalog (subject-first) → Package → Units → Lessons → Assessments | Single Catalog hides inner tables |
| **Paper** | Templates, Reports, Operational Forms, Documents, Certificates | Existing ADR-045 surfaces, grouped |
| **Administration** | Identity, Academic Years, Classes, Settings | System-only; gated |

**Data behind IA:** every zone consumes **existing endpoints** (`/students`, `/enrollments`, `/groups`, `/lessons`, `/sessions`, `/attendance`, `/finance/*`, `/curricula`, `/levels`, `/book-*`, `/assessments`, `/templates`, `/reports`, etc.). No new BC is introduced.

---

## 6. Navigation Structure

### Verdict on the current nav (EXISTING)

`AppShell.tsx` today has 5 sections, 20 items, 8 icons including emoji. All items are peers. Academics exposes 6 internal tables. "Reception" is an any-of gate (7 permissions) but visually peers with Groups, Lessons, Attendance — its cockpit purpose is invisible. Documents & Reports mixes generation (Templates) with consumption (Documents, Receipts, Certificates) — fine for power users, confusing for reception.

### Proposed nav (PROPOSED — replaces `NAV_SECTIONS`)

```
┌─ Sidebar (240px desktop, 60px collapsed) ─────────────────┐
│ EduNova  [E]                                              │
│                                                           │
│ OVERVIEW                                                  │
│  ○ Dashboard                         ◫  · /dashboard     │
│  ● Reception  (today)                🛎  · /reception    │ ← P0 cockpit
│                                                           │
│ PEOPLE                                                    │
│    Students                          👥  · /students      │ → Student 360 is /students/:id
│    Teachers                          👩🏫  · /teachers     │
│                                                           │
│ INTAKE                                                    │
│    New Registration                  📋  · /intake/new    │ ← wizard (reuses existing forms)
│    Admissions (list)                 📋  · /admissions    │
│    Enrollments (list)                🎟   · /enrollments  │ ← new top-level list
│                                                           │
│ OPERATIONS                                             │
│    Groups                             🏫  · /groups       │
│    Schedule                           📅  · /schedule     │ ← NEW (weekly + group)
│    Attendance                         ✓   · /attendance/workspace │
│    Lessons (list, secondary)          📘  · /lessons      │ ← kept but de-emphasized
│                                                           │
│ FINANCE                                                   │
│    Student Accounts                   💳  · /finance/accounts │ ← NEW roll-up (see §14)
│    Contracts                          📄  · /finance/contracts
│    Invoices                           🧾  · /finance/invoices
│    Receipts                           🧾  · /receipts
│                                                           │
│ ACADEMICS                                                 │
│    Academic Catalog                   🗂   · /academics/catalog │ ← ONLY catalog in nav
│    Assessments                        📝  · /assessments  │
│                                                           │
│ PAPER                                                     │
│    Templates                          🖨   · /templates   │
│    Reports                            📊  · /reports      │
│    Operational Forms                  📄  · /operational-forms
│    Documents                          📜  · /documents    │
│    Certificates                       🎓  · /certificates │
│                                                           │
│ ADMINISTRATION  (gated: super_admin)                      │
│    Identity · Users/Roles/Permissions 🛡  · /identity/*   │
│    Academic Years / Classes           📅🏷  · /academic-years, /classes │
└───────────────────────────────────────────────────────────┘
Topbar: [EduNova] [🔍 Find student — global] [＋ New ▾] [Tenant · school_id] [User] [Logout]
```

### What changed and why

| Change | Rationale | Backend impact |
|--------|-----------|----------------|
| Hide `Subjects / Programs / Books` from nav — keep only `Academic Catalog` | Eliminates P-IA-01. Books/packages/levels are reached *inside* the catalog. | None — `/subjects`, `/programs`, `/books` routes stay, but nav no longer surfaces them. |
| Promote `Reception` to cockpit (second item, badge-ready) | Reception is daily home for the primary user. | None — `/reception` already exists (`ReceptionToday.tsx`). |
| Add `Schedule` as P0 primary nav | Closes P-WF-04. | NEW screen (§12) over `/lessons` + `/sessions`. No new endpoint. |
| Add `New Registration` wizard + `Enrollments` list | Fixes registration fragmentation (P-WF-01). Enrollments were listable via `GET /enrollments` but had no nav item. | `Enrollments` list is a thin view over existing `GET /enrollments`. |
| Merge `Attendance` into workspace-only entry | Attendance is an action on a schedule/group, not a standalone module. | Point nav to `/attendance/workspace` (existing); keep `/attendance` as secondary classic view. |
| Group Paper together (Templates → Documents) | Current "Documents & Reports" hides intent. Paper = generation pipeline. | None — rename section only. |
| Sidebar behavior: sticky 240px, collapses to 60px icon-only <1024px, persists state in `localStorage` | Mobile staff use tablets at the desk. | Token `--sidebar-width` already in `styles.css`. |

**Breadcrumbs (NEW P0 pattern):** every detail pushes `Dashboard > Section > List > Detail` with the parent's human label (never an ID). Example: `Academic Catalog > Français > Imagine > Niveau 01 > Package 02`.

**Removed / Deprecated:**
- Top-level `Subjects`, `Programs`, `Books`, `Curricula`, `Levels`, `Scopes` nav items → DEPRECATED (routes stay, hidden from nav).
- Topbar duplicate QuickActions inside Reception body → DEPRECATED (keep the single global +New menu).

---

## 7. Dashboard

### Current (EXISTING)

`Dashboard.tsx`: welcome line + error + three cards (counts of students/groups/lessons, gated by view permissions). No operational signal. The file header says "navigation/overview shell ONLY (ADR-043). No Reports logic." — respected at the time, but no longer sufficient for daily ops.

### Proposed (PROPOSED — replaces Dashboard)

**Purpose:** Answer in <5 seconds: *What happened today and what needs doing before I leave?*

**Layout (single column on mobile, 2+1 grid on desktop):**

```
┌─ Dashboard — Today · Monday 21 August 2026 ─────────────────────────┐
│                                                                     │
│  NEEDS ATTENTION (3 cards, derived from existing endpoints)        │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐               │
│  │ New admissions│ │Pending enroll│ │Outstanding    │               │
│  │  4 NEW       │ │ 7 to place   │ │ 12 invoices  │               │
│  │ → Admissions  │ │ → Students   │ │ → Finance    │               │
│  └──────────────┘ └──────────────┘ └──────────────┘               │
│                                                                     │
│  TODAY'S SCHEDULE (client date-filtered, limit 100 — same as        │
│  ReceptionToday today — time · group · lesson · teacher · Open)     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │ 09:00 · G-A1 · Lesson 03 · M. Karim  [Open] [Take attendance]│   │
│  │ 11:00 · G-B2 · Lesson 07 · Mme. Lina [Open] [Take attendance]│   │
│  │ …                                                           │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                     │
│  TODAY'S ACTIVITY (2 cards)                                         │
│  ┌──────────────┐ ┌──────────────┐                                   │
│  │ Registrations │ │ Payments     │                                  │
│  │ 3 today       │ │ 5 today      │                                  │
│  └──────────────┘ └──────────────┘                                   │
│                                                                     │
│  QUICK ACCESS  [Find a student] [New Registration] [Finance] …      │
└─────────────────────────────────────────────────────────────────────┘
```

**Data:** identical to `ReceptionToday.tsx` lines 70-161 (admissions, enrollments, contracts/invoices, lessons), permission-gated (no 403 spam), failures isolated per card. **No new endpoint, no analytics engine, no KPI thresholds invented.** Language is "Needs attention / New / Pending / Outstanding" (already established).

**Why two places then?** Dashboard = executive pulse (read-only, glanceable). Reception (§9 + existing `ReceptionToday.tsx`) = actionable cockpit with per-item links and Today's schedule table with CTAs. Both share the same data hook (extract to `useOperationalPulse()` — implementation detail for the coding agent, not part of this blueprint).

---

## 8. Student Management

### Existing (EXISTING)

- `StudentsList.tsx`: paginated list (20), debounced search (client-side scan up to 500, honest messaging), View/Edit links, +Add Student.
- `StudentForm.tsx`: 12 fields (code, Latin names, Arabic names `dir="rtl"`, gender, birth date, email, phone, address, guardian, enrollment_date on create), duplicate-review gate (name/phone/guardian/birthDate candidate scan), never sends `status` or `tenant_id`.
- `StudentDetail.tsx` (Student 360): name header + identity card + 4 summary cards (enrollments / groups / attendance records / assessments+certificates) + per-enrollment table (level · group · status · finance link · lifecycle actions) + assign/transfer group picker + attendance roster + finance strip + assessments + quick actions. Permission-gated per section, 8 parallel fetches.

**Problems:** StudentDetail fan-out delays paint; tables degrade to `slice(0,8)` on missing maps; enrollment lifecycle uses `window.confirm/prompt`.

### Proposed (PROPOSED — Incremental, not a rewrite)

**Students list (keep, polish P0):**
- Add a **sticky filter bar** (status: ACTIVE / INACTIVE, level via existing `GET /levels` — client filter fallback, honest).
- Search stays client-side for V1 (already honest). P1: server `?q=` when backend adds it.
- Row: `Code | Name (Latin + Arabic if present, small, RTL) | Guardian | Level (current enrollment) | Status | View`. No email in row (detail holds it).

**Student 360 (restructure without new endpoints):**
```
┌─ Student 360 — Karim Ben Ali (STU-A142)  [Edit] ───────────────────┐
│ Identity card (code, status, phone, guardian, Arabic names)        │
│                                                                    │
│ KPI strip (4 small, not cards): Enrollments · Groups · Attendance  │
│                              · Assessments                          │
│                                                                    │
│ TABS (deep-linkable, e.g. /students/:id?tab=enrollments)           │
│  Enrollments │ Groups │ Attendance │ Finance │ Assessments          │
│ ───────────────────────────────────────────────────────────────    │
│ Enrollments tab: table (Level · Subject·Program · Group · Status   │
│   · Contract balance · Actions [Activate/Pause/… + Assign/Transfer])│
│   Empty: "No enrollments — + Enroll this student"                  │
│                                                                    │
│ The lifecycle actions open a DRAWER (not window.prompt):            │
│   Title, reason (optional, textarea), confirm → POST, toast, refresh│
│   Errors surface the backend message — never "Request failed (N)"   │
└────────────────────────────────────────────────────────────────────┘
```
- Tabs lazy-load their section (already permission-gated; now also request-gated). First tab eager, rest on click — eliminates 8-fetch fan-out.
- Name maps stay per-tab; failed maps keep the `—` honest fallback and a tiny "Names unavailable" note (no raw UUID as primary content).
- **No new data shape.** Every fetch already in the file stays, just batched per tab.

**MISSING (P1):** inline attendance sparkline, next-lesson hint, payment-due banner — shown in wireframe as P1 badges, not V1.

---

## 9. Registration Workflow

### Current (EXISTING, fragmented)

```
StudentForm (create) → (separate page) EnrollmentForm (5 selects) → (StudentDetail) assign/transfer group → (Finance) ContractForm
```
No progress, no carry-over. The registrar re-selects subject/program/level three times.

### Proposed: Guided Registration Wizard (PROPOSED — P0)

**Route:** `/intake/new` — a 4-step wizard that **reuses existing forms as steps** (no new DTO).

```
Step 1 — Student identity
  Code · First/Last (Latin, required) · First/Last (Arabic, optional, RTL, never auto-filled)
  Gender · Birth date · Email · Phone · Guardian · Enrollment date
  [Duplicate check: same as StudentForm — candidate list + checkbox "I reviewed — distinct record"]

Step 2 — Academic placement
  Subject → Program → Curriculum → Level
  (Dependent selects — downstream clears when upstream changes, same as EnrollmentForm.
   Curriculum hidden behind Program; Level shows "No levels for this curriculum yet → Configure level".)

Step 3 — Group
  Group (filtered by Subject+Program+Level) · Initial status (PENDING/WAITING_…)
  Empty state: "No groups match — leave empty and assign later" (already in EnrollmentForm).

Step 4 — Finance intent (no payment yet)
  Show: "Contract will be created after enrollment" (existing ContractCreate contract).
  CTA: [Create enrollment → Go to Student 360] [Create enrollment + create contract]
  Step 4 does NOT collect payment — that happens in Finance (see §14).
```

**UX details:**
- Horizontal stepper with checkmarks, Back/Next, Save & exit at any step (enrollment created incrementally — same transaction boundary as today, just surfaced).
- Every select label shows `code · name` (existing `ReferenceItem` pattern). No raw IDs.
- Validation: step 2 requires all four; step 3 warns but allows empty group (group can be assigned later).
- After success: `navigate("/students/:id?tab=enrollments", { toast: "Student created" })` — the wizard *ends* in Student 360, not in a form.

**Standalone fallbacks (kept):** `/students/new`, `/students/:id/enroll`, `/admissions/new`, `/finance/contracts/new` remain reachable — the wizard is an accelerator, not a replacement.

**Textual wireframe (wizard shell):**
```
┌─ New Registration ────────────────────────────────────────────────┐
│ ○──●──○──○  Student ▸ Placement ▸ Group ▸ Review                 │
│                                                                  │
│ [Student identity fields …  with Arabic RTL inputs]              │
│                                                                  │
│                    [Back]  [Next →]                              │
│ Progress: Student ✓ — choosing placement                         │
└──────────────────────────────────────────────────────────────────┘
```

---

## 10. Groups

### Existing (EXISTING)

- `GroupsList.tsx`: search + paginated table (code, name, status, capacity, View/Edit).
- `GroupDetail.tsx`: group header (capacity/branch/subject/program/curriculum/level resolved via maps) + status transition bar (`PLANNING→OPEN→ACTIVE→…→ARCHIVED`, terminal) + Lessons table + Students (enrollments filtered by `group_id`).

**Problems:** No schedule/timetable, no teacher at-a-glance, no attendance entry, students list filtered client-side over all enrollments (bounded pilot, but O(n)).

### Proposed (PROPOSED — P0)

```
┌─ Group — G-A1 · Niveau 03 · Imagine  [Edit] [Take attendance] ──┐
│ Header: Code · Name · Status · Subject · Program · Curriculum    │
│         Level · Branch · Capacity · Academic Year                │
│ Status transitions: [→ OPEN] [→ ACTIVE] … (same matrix, same perms)│
│                                                                  │
│ TABS: Roster │ Timetable │ Lessons │ Attendance │ Finance         │
│ ─────────────────────────────────────────────────────────────    │
│ Roster tab: enrolled students (name, enrollment status, guardian  │
│   phone, quick [View student]). Empty: "No students yet —        │
│   enroll from Student 360".                                      │
│ Timetable tab: weekly grid Mon–Sat 08:00–18:00, slots = lessons   │
│   (read from /lessons group_id=). Each slot: time · topic · teacher│
│   Empty: "No lessons scheduled — [Schedule lesson]".             │
│ Lessons tab: full lessons table (existing) + [Schedule lesson]   │
│ Attendance tab: last 5 sessions + Take attendance → workspace     │
│ Finance tab (P1): enrolled students' outstanding balances roll-up │
└──────────────────────────────────────────────────────────────────┘
```

- **Timetable is P0.** No new endpoint: `GET /lessons?group_id=` + client-side week filter (same pattern as `ReceptionToday` today filter). P1: server `?week=` when available.
- Attendance entry is always one click away (`/attendance/workspace?group_id=` preserved).
- Teacher is shown from `Group` where available; where not, show `teacher_name` from lessons with "Teacher varies by lesson" hint — never a raw `teacher_id`.

---

## 11. Teachers

### Existing (EXISTING)

- `TeachersList.tsx`, `TeacherForm.tsx`, `TeacherDetail.tsx`: CRUD, permissions `teachers.view/create/update`, list + detail.

**Gap:** No assignment view (which groups, which schedule, which attendance history). That's `teacher_assignment` domain.

### Proposed (PROPOSED — P0 minimal, P1 assignment)

**V1 (P0):** keep current list/detail, add to list a **Groups count** column (client join from `/groups` filtered by `teacher_id` where available) and to detail a **Groups** card (same). No new endpoint.

**P1:** Teacher assignment workspace (`/teachers/:id/assignments`) — weekly load, groups, lessons, attendance stats. Depends on `teacher_assignment` BC surfacing; wireframe reserved, not V1.

---

## 12. Schedule

### Current (MISSING as a product; fragments EXIST)

- `LessonsList.tsx` (flat, status filter) + `LessonView.tsx` / `LessonForm.tsx` + `SessionForm.tsx` + `AttendanceWorkspace` session selector. No calendar, no "what is happening now/where/with whom."

### Proposed (PROPOSED — P0, the biggest V1 lift)

**Route:** `/schedule` — two modes, same data, switchable.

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
  Renders the same weekly grid but filtered to one group.
  Also reachable from Group Detail → Timetable tab (same component, different entry).
```

**Data:** `GET /lessons` + `GET /sessions` (already proxied), client date filter `isToday` / week-bounded (same honest slicing as `ReceptionToday`). No new endpoint. Shows: time, group, lesson, topic, teacher, room/subject/level (resolved via existing maps). Staff answer in one look: *when / where / which teacher / which students / which subject-level*.

**P1:** server-side `?from=&to=&group_id=&teacher_id=` and drag-to-reschedule (requires new backend); V1 is read + navigate, not edit.

---

## 13. Attendance

### Existing (EXISTING — two surfaces, both valuable)

- Classic `Attendance.tsx` (single enrollment + session) — kept as secondary.
- Workspace `AttendanceWorkspace.tsx` (group → session → roster → save per student via `POST /attendance` loop, honest bulk limitation, Mark all Present, beforeunload guard).

**Problems:** No entry from schedule/group; roster loads enrollments then filters client-side; no history trend.

### Proposed (PROPOSED — P0)

- **Primary path:** `Schedule slot → Take attendance` and `Group header → Take attendance` and `Student 360 → Attendance tab → Take attendance` — all land in `AttendanceWorkspace` with `?group_id=` + `?session_id=` pre-filled (already supported).
- **Workspace stays** as primary; classic view demoted to `/attendance` secondary (or hidden behind a toggle). No new endpoint; bulk atomic endpoint stays MISSING and honestly surfaced ("Attendance is saved per student — retry any failures").
- **P1:** bulk PATCH + summary (present/late/absent/excused chips), absence trend mini-chart per student.

---

## 14. Finance

### Existing (EXISTING, incomplete, P0)

- `ContractsList.tsx`, `ContractForm.tsx`, `ContractDetail.tsx`, `InvoicesList.tsx`, `InvoiceDetail.tsx` (payments + refunds operational center, receipt generation `receipt:${paymentId}`, idempotency, recording-only refunds).
- Finance detached from student/enrollment; lists are global (`GET /finance/contracts`, `GET /finance/invoices`).
- `InvoiceDetail` exposes `amount/balance/status`, payments table, record payment / record refund forms, per-payment Receipt link.

**Problems:** Staff thinking is student-centric ("what does Karim owe?"), but the UI is invoice-centric. Outstanding balance not visible in Student 360 without opening the contract.

### Proposed (PROPOSED — P0, no new accounting concept)

**New view: Student Accounts (P0, no new table)**

Route `/finance/accounts` — a **read-only roll-up** over existing contracts/invoices:

```
┌─ Student Accounts — search [Karim]  [Outstanding only ☑] ───────────┐
│ Student · Enrollments · Contracts · Outstanding · Status · [Open]  │
│ Karim Ben Ali · EN-Imag-N03 · 2 contracts · 12 000 DZD outstanding │
│ [Open Student 360 → Finance tab]  [Open contract]                   │
└─────────────────────────────────────────────────────────────────────┘
Derived from GET /finance/contracts (already available); client joins
student_id via enrollment → contract link. No new endpoint.
```

**Workflow (P0 — invoice stays the source of truth):**
```
Student 360 → Finance tab → per-enrollment contract strip (balance · Due · [Pay] [Refund])
  → InvoiceDetail → record payment (amount+method+ref) or refund (reason+key+method) → toast + reload
  → per-payment [Receipt] → DocumentDetail (print/download)
Books participating in finance: line items are contract/invoice amounts — no separate "books accounting universe" (per spec §Finance). A package purchase is a contract line resolved via the group/enrollment academic context, not a parallel ledger.
```

- **UX rule:** never allow a payment > balance (client validation mirrors backend 409), amount field shows `Balance: X DZD` as hint.
- **P1:** monthly statement export (reuse `Reports` → `finance.payment_list` data source, already a read-only typed source per ADR-045 T2).

**Not in V1:** multi-currency conversions, installments engine, dunning — out of scope for a language school V1.

---

## 15. Academic Catalog

### Existing (EXISTING — delivered, correct)

`AcademicCatalog.tsx`: 4-state state-machine (`landing → subject → program → package`), two subjects EN/FR, 6 programs (F&F, Beehive, Grammar Friends / Loustics, Imagine, Édito), maps for curricula/levels/packages/products/sourceBooks, package-first within program. Honest counts, inactive filtered, `StatusBadge`s.

**Problems:** In-memory view (no deep links), publisher resolved by title `startsWith(program)` heuristic, Units/Assessments row shows `—`, refresh loses position.

### Proposed (PROPOSED — P0 polish, P1 depth)

**V1:**
- Make views **route-driven**: `/academics/catalog` (landing) → `/academics/catalog/EN` (subject) → `/academics/catalog/program/:id` → `/academics/catalog/package/:entityId`. State in URL, history and refresh work. Data already fetched; the change is routing.
- Publisher via server relation when available; keep heuristic as fallback with `—` not a lie.
- Add breadcrumbs (Catalog > Français > Imagine > …).

**P1:** Package → Units → Lessons → Assessments drill-down (Units from Scopes where relation exists, Lessons from `GET /lessons` filtered by level/group). Wireframe reserved; not V1.

**Who uses it:** Academic Coordinator daily; Reception rarely. Keep it under `Academics`, not top-level confusion.

---

## 16. Books / Packages

### Existing (EXISTING, confusing per spec)

- `SourceBooksList.tsx` (publisher source materials, title + publisher_ref, activate/deactivate only, `books.manage` gate, `include_inactive=true`).
- Inner routes under `/levels/:levelId/books` and `/levels/:levelId/book-packages` (+ version lists/forms) — deep, level-scoped, technically correct per ADR-044 Phase 2 but exposed as raw CRUD.
- Catalog shows package → books inside, but the primary `/books` screen is still a flat physical-book list.

### Proposed (PROPOSED — Package-First, P0)

**Primary Books view is the Catalog, not `/books`.**

```
/academics/catalog → Subject → Program → Package grid

Package card (§Be  h ive 02)
  Cover placeholder · Code · MAS level (Niveau 03) · Scope (Units 1–6)
  Contains (3): Student Book · Workbook · Grammar Book
  [Open] [Manage versions (admin)]
```

**Management (Academics only):**

- Source Books (`/books` + `/books/new` + `/books/:id/edit`) stays but is **demoted to "Manage source books"** inside Academics → not in main nav, not the landing. Its flat list is acceptable for the librarian role.
- Operational products/packages remain at `/levels/:id/books` (level-scoped) but are reached **via the catalog drill-down**, not via nav. Their versioning (`effective_from`, greatest-≤-today) is hidden behind the package card's "Versions" drawer.

**Rule:** staff never see a physical book outside its package. A package is what is sold; a book is what is inside it. No giant flat catalogue for reception.

---

## 17. Assessments

### Existing (EXISTING, complete per ADR-034)

- `AssessmentsList.tsx`, `AssessmentForm.tsx`, `AssessmentDetail.tsx`: `SCHEDULED→IN_PROGRESS→COMPLETED→PUBLISHED` lifecycle (reschedule/reopen edges), roster-based per-student results (score/grade/pass_fail/comments), UNIQUE(assessment_id, student_id), notes.

**Gap:** Assessments are group/program-level but surfaced only as a flat list; no link from Student 360 other than the assessments tab already added.

### Proposed (PROPOSED — P1)

- **V1:** keep list + detail + Student 360 assessments tab. Add to list a **Program/Level filter** (client join, same maps as always).
- **P1:** Assessments visible in Group detail (upcoming/completed per group), and in Student Progress (§18) as a timeline. No new assessment type — the 6-type/skill machinery was rejected (ADR-034 freeze) and stays rejected.

---

## 18. Student Progress

### Current (MISSING as a dedicated product; fragments EXIST in Student 360)

Today progress is implied: enrollments (ACTIVE→COMPLETED), assessments (PUBLISHED), attendance records, certificates (filtered client-side). No dedicated view.

### Proposed (PROPOSED — P1)

**Route:** `/students/:id/progress` (tab of Student 360 or standalone — P1).

Per-enrollment timeline:

```
Karim — EN · Imagine · Niveau 03  [Enrollment EN-42, ACTIVE, Group G-A1]
08 Aug  Assessment N03-Unit03  14/20  PASS  [View]
12 Aug  Attendance G-A1-Session-12  present
15 Aug  Lesson 07  Completed  — Teacher M. Karim
…  (assessments PUBLISHED + attendance + lesson completions, chronological)
```

Derived from `GET /assessments?student_id=`, `GET /enrollments/:id/attendance`, and lessons for the group. No new backend; no invented score aggregation. P1 because attendance/lesson completion wiring is not yet stable enough for a chart.

---

## 19. Reports

### Existing (EXISTING, ADR-045 T2)

- `ConfigList.tsx` (`category="reports"` → `/reports`), `ConfigForm.tsx`, `ConfigRunner.tsx`: typed data sources (`enrollment.student_roster`, `academic.group_list`, etc.), HTML/PDF/XLSX (openpyxl, controlled formulas), distinct Reports vs Operational Forms surfaces at `/reports` and `/operational-forms`.

**Gap:** Reports is exposed as a configuration surface; operational staff expect "give me the student roster PDF" without configuring a report template first.

### Proposed (PROPOSED — P1)

- **V1:** keep Reports/Operational Forms as configured — power-user/admin only, under Paper.
- **P1:** add **canned reports** (no configuration): Student roster, Group list, Attendance sheet (already `attendance.roster_sheet`), Payment list — one-click PDF/XLSX using the same engine, no new data source class.

---

## 20. Search

### Existing (EXISTING)

- `TopbarSearch.tsx`: global student search (same client-side scan as `StudentsList`, debounced, `searchStudents(api,q)` over bounded pages).
- `StudentsList.tsx`: honest client-side search (scan, `scanned/truncated` meta, 500 cap).
- `GroupsList.tsx`: sends `search=` query (backend may ignore — honest table still shows results).

### Proposed (PROPOSED — P0 polish, P1 server)

**Global search (topbar, P0):** keep student-only, declare it. Placeholder: `Find student — name, code, phone, guardian` (existing). Result row shows `Code · Name · Guardian · Status · [Open Student 360]`. P0 polish: keyboard nav (↑/↓/Enter), `Escape` closes, `Ctrl+K` focuses — trivial, high value.

**List search (P0):** keep per-list (Students, Groups). Disclose in a sub-caption the honest scope (already done for Students — copy the pattern to Groups: "Search scans loaded groups — refine if not found"). P1: `?q=` server when backend adds it; swap client filter for server without UI churn.

**QuickActions +New menu (EXISTING, keep):** already permission-gated correctly (`students.create`, `teaching.create`, etc.) in `QuickActions.tsx`. Keep it as the single creation entry point; remove the duplicate +New inside Reception body (P-UX-06 fix).

---

## 21. Notifications

### Current (MISSING as a product; workarounds EXIST)

No notification engine. No alerts, no task engine, no unread. What exists is **state-derived attention** in `ReceptionToday` ("Needs attention": new admissions, pending enrollments, outstanding invoices) and the honest "No … yet" empties everywhere.

### Proposed (PROPOSED — deliberately thinned for V1)

**V1: No notification system.** The spec's temptation to build alerts/KPIs is rejected for the 5-September launch. What V1 has instead:

- Reception + Dashboard attention cards (already state-derived, no new service).
- Optional **bell icon (P1, not V1)** that reuses the same derived data as a dropdown — no new event, no push, no read state.

**Why not now:** a real notification system (delivery, preferences, retries, permissions, RTL) is a P2 platform effort (see §26). Fake alerts (hard thresholds, invented deadlines) would mislead reception and create support load. The honest "needs attention" is faster to build and more trusted.

If a notification engine is built post-V1, it consumes **existing domain events** (`EnrollmentCreated`, `AdmissionRequestCreated`, `PaymentRecorded`, etc.) via the `DOMA  IN_EVENT_CATALOG` — not a new event class.

---

## 22. Arabic / French / English UX

### Current (EXISTING, partial)

- `StudentForm.tsx` correctly treats Arabic as optional, `dir="rtl" lang="ar"`, never auto-translates, `maxLength 100` matches backend.
- No page-level RTL, no locale switch, no French/Arabic copy, no RTL table mirroring.

### Proposed (PROPOSED — P0 minimal, P1 full)

**V1 (P0):**

| Area | Rule |
|------|------|
| Person names | Latin required, Arabic optional, inputs RTL as today. Display: `Latin` primary, Arabic small underneath where space allows (Student 360 header), `dir="auto"` so Arabic strings flip naturally. Never transliterate. |
| Page layout | Keep LTR chrome for V1 (language-school staff operate in French as working language). RTL is isolated to person-name cells and form inputs. |
| Copy | Labels in French/English mix as already in `AcademicCatalog` ("English / Français") — acceptable for MAS pilot; do not invent an i18n toggle for V1. |
| Typography | `Inter` via `--font-sans` today; Arabic glyphs fall back to system Arabic (Noto Sans Arabic if added via one Google Fonts link — low risk, high legibility). Do not swap the whole stack for V1. |
| Dates/numbers | `toLocaleDateString` / `toLocaleString` already used (`ReceptionToday`, `AcademicCatalog`, etc.) — keep; currency stays `DZD` as existing Finance values. |

**P1:** full `dir="rtl"` flip for the entire shell when `lang=ar` (sidebar mirrored, tables mirrored, inputs default RTL). This requires auditing `styles.css` flex/grid directions and is too risky for a 15-day V1. Reserved.

---

## 23. Responsive Design

### Current (EXISTING)

`styles.css` has a single breakpoint at `768px`: sidebar 240→60px icon-only, nav text/section titles hidden, content padding 24→16, grid 1 column, table `overflow-x: auto`. No haptics, no bottom sheet.

### Proposed (PROPOSED — two modes, existing tokens)

| Viewport | Behavior |
|----------|----------|
| **Desktop ≥1024px** | Sidebar 240px sticky, topbar sticky 60px, content `max-width 1280px` centered, tables full, wizard 2-column grids. |
| **Tablet 768–1023px** | Sidebar 60px icon-only (existing), bottom tab bar **not** introduced (keeps codebase simple). Tables horizontal-scroll, forms single-column. |
| **Mobile <768px** | As today (already handled) plus: lists switch to **card list** (not giant tables) on `StudentsList` and `GroupsList` via `@media` — same data, fewer columns (name + status + View). Forms always single column. No new component library. |

Touch targets ≥44px (already `var(--space-2) var(--space-4)` on `.btn`), tables never narrower than 600px (scroll container, not squashed).

---

## 24. Design System

### Current (EXISTING, shadcn-style tokens already in `styles.css`)

- **Tokens:** `--color-primary #2563eb` (indigo), `--sidebar-width 240`, `--topbar-height 60`, radii `6/10/14`, shadows `sm/md/lg`, neutrals `50–900`, success/warning/danger triad.
- **Primitives:** `.card`, `.btn` (primary/secondary/danger), `.table`, `.badge` (success/warning/danger/neutral), `.input/.select`, `.label/.field`, `.alert` (error/success/info), `.empty-state`, `.loading-state`, `.detail-grid`, `.toolbar`, `.pagination`, `.brand`, `.nav-link` (active `primary-light`).
- **Missing:** drawers, dialogs, sheets, popovers, toasts, skeletons, confirmation flows — all needed for P0 polish.

### Proposed (PROPOSED — extend, do not replace)

**Additive tokens (P0, 8 lines to `styles.css`):**
```css
--color-overlay: rgba(17,24,39,0.4);
--radius-xl: 18px;
--shadow-xl: 0 20px 40px rgba(17,24,39,0.16);
--focus-ring: 0 0 0 3px rgba(37,99,235,0.25);
--duration-fast: 140ms;
--duration-normal: 220ms;
```

**Components (P0, shadcn-compatible, no new dep):**

| Component | Use | Pattern |
|-----------|-----|---------|
| **Drawer** (right, 480px, overlay, `Esc` closes, `aria-modal`) | Enrollment lifecycle, group picker, registration review | Same `.card` inside, footer `Cancel | Confirm`. Replaces `window.confirm/prompt` everywhere. |
| **Dialog** (center, 560px, overlay) | Destructive transitions (COMPLETED/ARCHIVED, Cancel enrollment) | Title + body + `Cancel` + `Confirm (danger)` |
| **Toast** (bottom-right stack, auto-dismiss 4s, `role="status"`) | "Student created", "Payment recorded", "Attendance saved for N" | Replaces inline `notice` alerts that push layout |
| **Skeleton** (pulse) | Student 360 tabs, Dashboard cards while loading | Already have `LoadingState` — skeleton is its polished sibling |
| **Search popover** | Global topbar search results | `role="listbox"` + keyboard nav |
| **Timeline** (left border + dots) | Student Progress (P1) | Reuses `DetailItem` + border |
| **Calendar grid** (7 cols) | Schedule (P0) | CSS grid, slots `position: absolute` by `top = (mins/1440)*1440`, no library |

**Rules:**
- Do not add Framer Motion / GSAP / Lenis — motion is P1 eyecandy, not V1. The only motion is `transition: background 150ms` already in `.btn`.
- Animate only `transform` + `opacity` (future). Never width/height/margin.
- Keep `Inter` + system Arabic fallback. No premium font swap for V1 — legibility + Arabic shaping outrank style.
- Every destructive action: explicit Drawer/Dialog with title, consequence ("Archiving is final"), reason textarea where the backend expects it, and the real backend message on failure.

---

## 25. Figma Screen Inventory

### How to use this table

- **Screen** = what the Figma designer creates (frame).
- **State(s)** = which variants the frame must show (empty / loading / error / populated).
- **Source** = which existing screen it derives from (never from scratch where reuse exists).
- **Priority** = when it is designed (P0 must exist before 5 Sept).

### P0 — must be in Figma before any code

| # | Screen | State(s) | Source | Notes |
|---|--------|----------|--------|-------|
| F-01 | Login | default, error (401), loading | `Login.tsx` | Keep existing shape (email/password). |
| F-02 | Dashboard (pulse) | loading, populated, empty | `Dashboard.tsx` + `ReceptionToday` data | 3 attention cards + today's schedule + activity + quick access |
| F-03 | Reception cockpit | loading, populated, all-empty, section-error | `ReceptionToday.tsx` | Needs-attention 3 cards + schedule table + activity. Deep-link CTAs visible. |
| F-04 | Students list | loading, populated, empty, search results, paginated | `StudentsList.tsx` | Arabic secondary name line; filter bar (P1 hint). |
| F-05 | Student 360 | loading, 5 tabs (enrollments/groups/attendance/finance/assessments), section-error, no-access | `StudentDetail.tsx` | The main workspace. Tabs lazy, drawer for lifecycle. |
| F-06 | New Registration wizard | step 1 (identity+dup check), step 2 (academic), step 3 (group), step 4 (review), success toast | `StudentForm.tsx` + `EnrollmentForm.tsx` | Stepper + duplicate review checkbox |
| F-07 | Student form (standalone) | default, edit prefilled, error (409), duplicate warning | `StudentForm.tsx` | Arabic RTL inputs visible |
| F-08 | Enrollment form (standalone fallback) | default, academic chain filled, empty-level hint, error | `EnrollmentForm.tsx` | Kept as fallback — wizard is primary |
| F-09 | Groups list | default, search, empty | `GroupsList.tsx` | Code · name · status · capacity |
| F-10 | Group detail | header+transitions, roster tab, timetable tab (empty+populated), lessons tab | `GroupDetail.tsx` | Timetable weekly grid inside tab |
| F-11 | Group form | default, edit, capacity min>max error | `GroupForm.tsx` | Selectors already dependent — keep |
| F-12 | Schedule — Weekly calendar | empty week, populated, group filter, mobile card list | NEW (over `/lessons`+`/sessions`) | The P0 hero screen |
| F-13 | Schedule — Group timetable | populated (G-A1), empty | Group timetable tab reuse | Same grid, single row |
| F-14 | Attendance workspace | select group→session, roster (all present/edit), saved (locked), section-error | `AttendanceWorkspace.tsx` | Save bar + beforeunload hint |
| F-15 | Attendance — classic (secondary) | default | `Attendance.tsx` | Demoted, not hero |
| F-16 | Student Accounts (Finance roll-up) | populated, outstanding only, empty, search | NEW over `/finance/contracts` | Student · contracts · outstanding |
| F-17 | Invoice detail | no payments, payments+receipts, record payment, record refund (error) | `InvoiceDetail.tsx` | The operational center |
| F-18 | Contract list / Contract detail | list + detail (status, invoices) | `ContractsList.tsx`, `ContractDetail.tsx` | Keep as is |
| F-19 | AppShell + navigation | desktop 240, tablet 60, mobile card list, topbar search popover, +New menu, tenant switcher, empty nav (no perms) | `AppShell.tsx` | Sidebar + topbar + content |
| F-20 | Empty / Loading / Error / No-access | system patterns | `ui.tsx` | The four universal states — one frame each |

### P1 — design after 5 Sept (reserve frames, do not detail now)

| # | Screen | Notes |
|---|--------|-------|
| F-21 | Academic Catalog — route-driven | 4 frames already covered by existing `AcademicCatalog.tsx` (landing/subject/program/package). Only needs routing + breadcrumbs polish. |
| F-22 | Package detail → Units | Units list per package; Units from scopes where relation exists. |
| F-23 | Books — source books management | Admin-only flat list — keep existing `SourceBooksList.tsx` frame, demoted in nav. |
| F-24 | Assessments list/detail + Student assessments tab | Keep existing; add program/level filter. |
| F-25 | Student Progress timeline | Per-enrollment chronological view (assessments + attendance + lessons). |
| F-26 | Reports — canned runs | One-click roster/group/payment exports over ADR-045 engine. |
| F-27 | Identity admin (Users/Roles/Permissions) | Keep existing `Identity*.tsx` — admin-only, low Figma priority. |
| F-28 | Toast / Drawer / Dialog / Popover primitives | System components from §24 — Figma as components, not screens. |

**Estimated Figma effort:** P0 = 20 frames × ~1.5h = 30h for a designer who reuses the existing token palette. The stack (`Inter`, `240/60` sidebar, `6/10/14` radii) is already production — the designer does not invent a new system.

---

## 26. P0 / P1 / P2 Priorities

Every item is classified by *when a real registrar needs it to admit real students*.

### P0 — Must work before 5 Sept (otherwise the school cannot operate)

| Area | Item | Why P0 |
|------|------|--------|
| Intake | Student create + duplicate review | Cannot register duplicates |
| Intake | Registration wizard (4 steps, reuse existing contracts) | Reception throughput |
| People | Students list + Student 360 (tabs, lazy loads, drawers replace prompts) | Daily lookup |
| People | Teachers list/detail (existing, add groups count) | Rosters need teacher names |
| Operations | Groups list/detail + roster + transitions | Group is the operational root |
| Operations | **Schedule — weekly calendar + group timetable** | Staff cannot answer "when/where" without it — the single biggest V1 gap |
| Operations | Attendance workspace (group→session→roster) + entry from schedule/group/student | Daily classroom ops |
| Finance | Student Accounts roll-up + InvoiceDetail (pay/refund/receipt) | Cannot collect money without it |
| Finance | Contract/invoice lists (existing) | Invoicing |
| Academics | Academic Catalog route-driven polish (breadcrumbs, deep links) | Staff need to verify placement |
| Platform | Dashboard pulse (needs attention + today's schedule) | Manager glance |
| Platform | Reception cockpit (existing, kept) | Receptionist's home |
| Platform | Navigation restructuring + topbar search polish (keyboard) | Findability |
| Platform | Design system: drawer/dialog/toast/skeleton | Finish `window.prompt` debt |

### P1 — Useful, ships shortly after 5 Sept (weeks, not months)

| Area | Item |
|------|------|
| Search | Server `?q=` for students/groups; filters for level/program/status |
| People | Teacher assignments workspace |
| Operations | Group finance roll-up; lesson/assessment wiring in Group timetable |
| Academics | Package → Units → Lessons → Assessments drill-down; source-books polish |
| Assessments | Assessments in group context; program/level filters |
| Student | Progress timeline (P1 tab) |
| Reports | Canned exports (roster, group list, attendance sheet, payment list) |
| Paper | Receipts/certificates/documents polish (already exist per ADR-045, but operational priority is P1) |
| Finance | Monthly statements, bulk payment view |
| Platform | Full RTL shell flip, locale toggle, improved Arabic typography |

### P2 — After V1 (months; never pollute P0)

| Area | Item |
|------|------|
| Academics | Advanced Academic KB, MAS import (manual CSV import exists — polishing is P2), curriculum versioning automation |
| Scheduling | Drag-to-reschedule, teacher load balancing, room conflicts, recurring patterns |
| Finance | Installments, recurring billing, corporate accounting, multi-currency, payment gateway integrations |
| Reports | Advanced analytics, pivot builder, custom data sources, scheduled delivery |
| Platform | Notification engine (push, preferences), audit timeline export, theme/skin customization, universal Person (rejected per blueprint) |

---

## 27. 5-September Launch Scope

### In (ships)

- **8 workspaces / 18 screens:** Dashboard, Reception, Students list, Student 360, New Registration wizard (+ standalone fallbacks), Groups list/detail (+ roster+timetable tabs), Schedule (weekly + group), Attendance workspace, Student Accounts + Invoice/Contract, Academic Catalog (polished). Plus the shell (AppShell, Login, global search, +New).
- **Design additions:** drawer/dialog/toast/skeleton (no new dep).
- **Backend assumption:** zero new endpoints, zero migrations, zero new permissions (every item reads/writes via **existing** contracts already in `client.ts`).

### Out (explicitly deferred)

- Anything in P1/P2 above, especially: teacher assignments, bulk attendance atomicity, advanced reports, MAS import automation, full RTL flip, notification engine.
- Any modification to the 8 certified BCs (ADR-021 freeze) — development occurs *around* them.

### Acceptance gate (what "ready" means on 4 Sept)

1. A Receptionist, with no training beyond one walkthrough, can: create a student (Arabic optional), enroll into a group, create a contract, record a payment, and verify remaining balance — all from Student 360 in <4 minutes.
2. A Teacher can open Schedule, find today's lesson, open the lesson, and record attendance for the roster.
3. An Academic Coordinator can open Academic Catalog, find a program's packages, and verify which books belong to which level.
4. All of the above works gated by the existing permission set (no 403 surprises), with honest empties (no raw IDs as primary content) and no `window.prompt` remains.

---

## 28. Recommended Implementation Order

**Constraint:** 15 calendar days to launch, small team (1–2 frontend engineers). Order is sized so that **every day ends in a shippable increment** and **P0 is never blocked by P1**.

| Days | Track | Deliverable | Dependency |
|------|-------|-------------|------------|
| **D1–D2** | Navigation + Dashboard | Restructured `AppShell.tsx` nav (§6), Dashboard pulse, Reception kept, breadcrumbs component | None — touches only chrome |
| **D3–D5** | Schedule | `Schedule.tsx` (weekly + group mode, over `/lessons`+`/sessions`, client date filter) + Group timetable tab | `LessonsList` data only |
| **D6–D8** | Student 360 + Registration | Student 360 tabs (lazy, drawer replacements for lifecycle), New Registration wizard (4 steps reusing forms), duplicate review kept | Student + Enrollment contracts (exist) |
| **D9–D10** | Groups + Attendance | Group detail tabs (roster+timetable+lessons), Attendance workspace entries from Schedule/Group/Student | Groups + Attendance contracts |
| **D11–D12** | Finance | Student Accounts roll-up + Invoice polish + receipt link verification | Finance contracts already exist |
| **D13** | Academics | Academic Catalog route-driven polish + Package-first landing | No new data |
| **D14** | System polish | Drawer/Dialog/Toast/Skeleton, topbar search keyboard, responsive card lists <768px, Arabic RTL inputs, honest fallbacks | All above |
| **D15** | Buffer & verification | `pilot:eval` + manual browser pass (Reception→Student→Group→Schedule→Attendance→Finance), seed run, demo data | — |

**Parallelizable:** Figma (F-01..F-20) runs ahead of code; the Table in §25 maps 1:1 to this order, so a designer can deliver frames in the same sprint.

---

## 29. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|------------|--------|------------|
| R-01 | **Schedule has no server date filter.** Weekly view scans `limit 100` client-side; a school with >100 lessons will miss slots. | Medium | High (P0) | Cap honestly ("Showing first 100 — refine to see more") as `ReceptionToday` already does; add `?from=&to=` server filter in P1. Document as limitation. |
| R-02 | **Group students filtered client-side over all enrollments.** `GroupDetail` fetches `GET /enrollments` (unbounded) then filters by `group_id`. Scales poorly. | Medium | Medium | P0: add `limit` and honest "may not show all" note. P1: `GET /enrollments?group_id=` server filter. |
| R-03 | **Finance roll-up is a client join.** Building Student Accounts from `GET /finance/contracts` requires traversing `contract → invoice → payment` with no server aggregation. | High | Medium | Already the pattern everywhere (maps over groups/subjects). Keep bounded (P0: scan with cap, P1: server aggregation). |
| R-04 | **Permission heterogeneity.** Show/hide per section means two users see very different products. Testing matrix is 6 roles × 8 workspaces. | High | Medium | Keep a single `useAuth()` gate per section (already correct); add a `/dev/permissions` probe page (P1) to QA each role without switching tenants. |
| R-05 | **RTL regression.** Full shell RTL flip post-V1 will touch every flex/grid/dir assumption; doing it partially for V1 risks half-broken RTL. | Medium | High (if attempted) | V1: Arabic-only on person fields, LTR chrome. Defer full RTL — explicit in §22. |
| R-06 | **`window.prompt/confirm` replacement touches 20 call sites.** Regressions in lifecycle guards. | Low | Medium | Replace behind a single `useDrawerConfirm()` hook; cover with `IdentityAdmin.test.tsx`-style unit tests (P0). |
| R-07 | **vitest vs. Playwright scope gap.** Many screens rely on `Playwright` pilot eval (`pilot:eval`) but unit coverage is thin on navigation/permission gates. | Medium | Medium | Keep both: `vitest run` on PR + weekly Playwright against seeded demo data (existing `seed_demo_data.py`). |

---

## 30. Open Questions

Questions that **cannot be answered by code inspection** and require the school (MAS) to decide before or shortly after launch. None blocks the P0 ship — each has a safe default.

| # | Question | Safe V1 default | Decision owner |
|---|----------|-----------------|----------------|
| Q-01 | Which programs are sellable on 5 Sept? Only the 6 canonical (F&F, Beehive, Grammar Friends / Loustics, Imagine, Édito) or also legacy codes (`PRG-B1`, `eng`)? | Only the 6 canonical; legacy hidden from catalog (already deactivated during normalization). | Academic Coordinator |
| Q-02 | Is group timetable fixed or rolling? Do groups have a recurring weekly slot or individual lesson dates only? | Treat each `Lesson` `starts_at + duration` as the truth (no recurrence). Staff see exactly what is scheduled. | Operations |
| Q-03 | Who records attendance — teacher or reception? Current attendance/record permission historically belonged to teacher, then reception. | Both can record (permission `attendance.record` on both roles). Backend enforces enrollment ACTIVE. | School Admin |
| Q-04 | Finance currency display: show amounts as `DZD` suffix or as number only (already number)? | Show `DZD` in detail headers, not in tables (today's values are numbers; suffix is presentation only). | Accountant |
| Q-05 | Arabic required fields: is Arabic ever mandatory (legal record) or always optional? | Always optional (spec §Registration). Never auto-translate. Input fields stay; no validation on them. | School Admin |
| Q-06 | Can a student have two active enrollments (e.g., English + Français)? | Yes — `StudentDetail` already handles `N` enrollments per student. Wizard allows "Enroll again" from 360. | Academic Coordinator |
| Q-07 | Books: does finance need a line item per book or is package price sufficient for V1? | Package price as the contract amount (single line). Itemizing books inside the invoice is P1. | Finance + Academics |

---

## 31. Final UX Architecture

### 31.1 Conceptual map

```
                         ┌──────────────────┐
                         │  AppShell        │
                         │  Sidebar + Topbar│
                         │  Tenant · User   │
                         └────────┬─────────┘
                                  │
        ┌─────────────┬───────────┼──────────────┬─────────────────┐
        │             │           │              │                 │
   OVERVIEW       PEOPLE      INTAKE       OPERATIONS          FINANCE
  Dashboard    Students 360  Wizard (4)   Groups · Schedule ·  Accounts ·
  Reception    Teachers      Admissions   Attendance ·         Contracts ·
                             Enrollments Lessons              Invoices ·
                                                              Receipts
        │             │           │              │                 │
        └─────────────┴───────────┴──────┬───────┴─────────────────┘
                                         │
                                   ACADEMICS
                           Catalog (Subject → Program → Package)
                                  ↕  (cross-link by level_id)
                            Groups · Assessments · Enrollments

                                   PAPER
                          Templates · Reports · Forms · Documents · Certificates

                                   ADMIN
                           Identity · Years · Classes · Settings
```

### 31.2 Data-flow (existing contracts, no new arrows)

```
JWT (ICurrentUser) → useAuth() → permission gates (per workspace, per section)
                    ↓
        AppShell (sidebar) + TopbarSearch (+ searchStudents) + QuickActions
                    ↓
        Workspace screens fan out ONLY to existing endpoints:
        /students (+ search) → /enrollments → /groups → /lessons → /sessions
        → /attendance → /finance/contracts|invoices|refunds|receipts
        → /curricula|levels|book-*|assessments|templates|reports|documents
        → /identity/users|roles|permissions (gated super_admin)
        All secondary maps (subjectMap/programMap/…) are client joins with
        honest fallbacks — never an authority, never a mutation.
```

### 31.3 State principles

- **Route is state.** Academic Catalog views live in the URL. Schedule week lives in `?week=`. Student 360 tab lives in `?tab=`. Refresh never loses position.
- **Tabs lazy-load.** First tab eager, rest on click. No 8-fetch fan-out on mount.
- **Context travels.** Once a group is selected, its lessons, roster and attendance travel; once a student is selected, its enrollments, finance and assessments travel.

### 31.4 What this blueprint is not

- Not a backend redesign (22 BCs, 25 migrations, DDD boundaries untouched).
- Not a new permission system (every gate already in `AppShell.tsx` + backend `ICurrentUser`).
- Not a notification/analytics/corporate-ERP engine (P2, intentionally excluded).
- Not a visual rebrand (palette `2563eb`, radius `6/10/14`, sidebar `240/60` preserved — only density and motion are refined).

---

## Appendix A — Verification

- Routes counted by reading `App.tsx` `Route` entries: **74** including wizard placeholders proposed.
- Screens counted by `ls frontend/src/screens/*.tsx`: **87** files (including `*.test.tsx`).
- Design tokens verified in `styles.css` `:root` + component classes (`.card`, `.table`, `.badge`, `@media 768px`).
- Every "PROPOSED does not invent backend" claim was cross-checked against `api/client.ts` exported client methods (`listTeachers`, `activateEnrollment`, `transitionGroup`, `listAcademicYears`, `listAdmissions`, `recordPayment`, `createRefund`, etc.) — all exist.

---

## Appendix B — Handoff for the Coding Agent

When this blueprint is handed to an implementer:

- **Do not start from `GroupsList` and work alphabetically.** Follow §28.
- **Do not add a UI library** (no shadcn install beyond the tokens already there).
- **Do not create migrations.** Additive `tenant_id + version` already on every table; V1 consumes only.
- Use `Skill: premium-frontend-ui` only for **Schedule** motion (scroll-smooth, weekly grid stagger) — the rest of EduNova is **clarity over motion**.
- Figma before code where §25 says P0.

---

*End of blueprint. Prepared 21 August 2026. Next act: Figma F-01..F-20 (P0) in parallel with §28 implementation.*

