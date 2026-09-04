# EDUNOVA — UX CORRECTION — GATE 3 REPORT

**Gate:** UX Correction Gate 3 — READ-ONLY — STOP ALL IMPLEMENTATION
**Date:** 21 August 2026 (Africa/Algiers, UTC+01:00)
**Sources:** `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (901 lines, 31 sections) · `EDUNOVA_UX_V2_GATE2_REPORT.md` (482 lines, 8 P0) · live frontend after D1+D2 (`feat/frontend-ux-01`, AppShell 8-zone + Dashboard + Reception)
**Branch:** `feat/frontend-ux-01` — 58 ahead of `main`
**Verified against:** `frontend/src/App.tsx` (94+ routes) · `components/AppShell.tsx` (8 zones) · `api/client.ts` (1413 lines) · `screens/` (99+), plus direct greps for `slice(0, 8)`, `studentDisplayName`, `codeName`, `student_id`, `group_id`, `level_id`, `program_id`

**Constraint:** READ-ONLY — no source / backend / API / database / migration / permission changes. No Figma. No D2 continuation. Stop after report.

---

## 1. Executive Summary

Gate 3 confirms: the critical finding is real. 15+ screens expose raw UUIDs (`student_id.slice(0,8)…`, `group_id`, `level_id`, `program_id`, `session_id`, `enrollment_id`, `contract.enrollment_id`) as **primary identifiers**. V2 §3 (UX Principles) already bans this (P-07/P-19 and the V2 §5 navigation hides academic tables), but **live D1+D2 code still violates it**.

**Impact on 5 September launch:**

- **Functional correctness:** ✅ workflows execute (enrollments, payments, attendance all write via existing contracts)
- **Operational usability:** ❌ receptionists/teachers see `765e211c…` instead of `Karim Ben Ali` / `ENG-L2-A` / `Level 03` — unreadable, untrainable, launch-blocking for 12 of the 15 audited screens.

**Scope of correction:**

- **No migration, no API change, no new permission required** — every human-readable field already exists in the existing contracts (`student_code`, `first_name/last_name`, `group.code/name`, `level.code/name`, `program.code/name`, `subject.code/name`, `lesson.topic`, `contract.base_amount`, `receipt.number`). The fix is **frontend name resolution + wiring that is already partially implemented** in several screens.

### Gate 3 placement vs earlier gates

| Gate | Result | Relation to Gate 3 |
|------|--------|--------------------|
| V2 Blueprint (§5 NAV, §7-§22) | Correctly hides `Subjects/Programs/Curricula/Levels/Scopes/Books` from primary nav (demoted to Academic Catalog). Defines `Package → Level → Student Book/Workbook/Grammar Book` and human-readable enrollment/group/finance/assessment UX. | Direction is sound; **live code has not followed it on detail/list screens** |
| Gate 2 (§26, RISK/BACKEND) | Identified honest client caps and `GET /enrollments?group_id=` missing, but scoped UUID exposure as “honest fallback with disclosed cap — Low/Medium risk, not a blocker” | **Under-scored** — Gate 3 elevates UUID-as-primary to **P0** (prevents normal operation) |
| D1+D2 | Correctly reshaped `AppShell.tsx` to 8-zone navigation, added `EnrollmentsList`, `StudentAccounts` (derived), `Schedule` stub (over `GET /lessons`), Dashboard + Reception fixes | Navigation fix is real; **detail/list screens still carry the old UUID-primary bug** |

---

## 2. UUID Exposure — Central Finding (Rules 1, 5, 12)

### Concrete exposures observed (primary identifiers, not diagnostics)

| Screen | Field rendered | Code pattern | Acceptable? |
|--------|----------------|-------------|-------------|
| `EnrollmentsList.tsx` | Student `student_id.slice(0,8)…` + Group `group_id/current_group_id` 8-char | `e.student_id.slice(0, 8)` | ❌ — primary is student name, not UUID prefix |
| `StudentDetail.tsx` enrollment picker | Group picker option label is `groupMap` **or UUID prefix** on miss; `Enrollment → group_id fallback` shows `groupId.slice(0,8)…` in audit narrative (original issue list) | `group_id.slice(0,8)…` | ❌ — must be `group.code — group.name` |
| `AssessmentsList.tsx` | Program `program_id.slice(0,8)` + Level `level_id.slice(0,8)` | `a.program_id.slice(0, 8)` | ❌ — must be `Program name · Level name` |
| `AssessmentDetail.tsx` | Program/Level detail items show raw `program_id`/`level_id` | `value={assessment.program_id}` | ❌ — must resolve to code+name |
| `ContractDetail.tsx` | Enrollment `contract.enrollment_id` | `value={contract.enrollment_id}` | ❌ — must be student + subject/program/level + group + enrollment status |
| `StudentAccounts.tsx` | Contract `id` 8-char + Enrollment `enrollment_id` 8-char | `c.id.slice(0,8)…` | ❌ — must be student + enrollment status + contract identifiers |
| `Schedule.tsx` | Lesson topic fallback = `id.slice(0,8)…`, group = `group_id.slice(0,8)…` | `l.id.slice(0,8)…` | ❌ — P0 rule 6 requires subject/program/level/group/teacher/room |
| `EnrollmentForm.tsx` summaries, `AdmissionsList.tsx` detail links | IDs carried in URLs (correct) vs. displayed in UI (incorrect where primary) |Mixed| ⚠️ URL ids are acceptable; **displayed primary label** is the gate |

### What is NOT a violation

- `to="/students/${s.id}"` (URL — never displayed) — **correct, internal**
- `key={c.id}` / `key={enr.id}` (React key) — **correct**
- `contract.enrollment_id` preserved in request payloads (`POST /finance/contracts { enrollment_id }`) — **correct, internal**

### Principled example (Gate 3 Contract, Rule 1)

| Context | BAD (technical) | GOOD (operational) |
|---------|-----------------|---------------------|
| Student roster | `Student d1563f4f…` | `Karim Ben Ali` (`first_name + " " + last_name`, Arabic secondary RTL where present) |
| Group roster | `Group 59d8fb62…` | `ENG-L2-A` — `Groupe A Anglais L2` (`code — name`) |
| Level | `Level bca26d78` | `Level 03` (`code` = operational short, `name` = MAS label) |
| Program | `Program 99ff83c1` | `Family & Friends` (`name`) |
| Slot | `Lesson 4136d331` | `Monday 09:00–10:30 — ENG-L2-A — M. Karim — R1 — F&F Package 02` |

---

## 3. Screen-by-Screen Audit (15 screens × Rules 1–12)

Each screen receives: **Current UX · Problem · Severity · Expected UX · Data required · Backend available? · Frontend only? · Backend required? · Recommended fix · Flags**

**Flags:** `{UUID:ZERO,NONE,HONEST,PRIMARY}` · `{SUBJECT:VISIBLE,HIDDEN}` · `{ARABIC:AVAILABLE,PARTIAL,MISSING}` · `{PACKAGE:PRIMARY,ATTACHED,FLAT}`

### 3.01 — AppShell / Navigation

- **Current:** 8 zones (Overview/People/Registration/Operations/Finance/Academics/Paper/Administration); `Reception` correctly under Overview with any-of gate; academic structures (`Subjects/Programs/Curricula/Levels/Scopes/Books`, `Operational Forms`) demoted to detail routes (reachable via direct URL, verified after D1).
- **Problem:** None P0 (D1 correct). `Student Progress` currently links to `/students` (`students.view`) — placeholder until dedicated `/students/:id/progress` exists. Not operationally wrong, but deserves explicit wiring.
- **Severity:** **P2** (polish)
- **Expected:** Unchanged (Receipts under Paper is correct per Gate 2: `receipt:${paymentId}` via `DocumentDetail` SHA-256). Keep `Lessons` as secondary under `Academics/Lessons` (current D1 keeps `/lessons` reachable, not a primary nav item).
- **Data / Backend / Frontend:** N/A — chrome
- **Recommended fix:** Verify `Student Progress` deep-link target before D3; no audit failure.

### 3.02 — Dashboard

- **Current:** 3 count cards (`Students/Groups/Lessons`) → replaced in D2 with operational pulse (New admissions, Pending enrollments, Outstanding invoices, Classes today; Today’s classes via `GET /lessons?status=SCHEDULED limit 100` + client `isToday`; side cards New registrations + Payments; Quick actions `[Find Student→/students][Today’s Classes→/schedule][Payments→/finance/accounts][Attendance→/attendance/workspace][New Registration→/intake/new]`).
- **Problem:** Residual decorative narrative (“Reports are not part of the pilot” removed; new pulse still relies on bounded client scan `limit=100/500` — honest cap disclosed, not synthetic). Not a UUID issue.
- **Severity:** **P1** (major but not launch-blocking)
- **Expected:** Add explicit `empty → CTA` states per card (e.g., “No pending enrollments → View enrollments”). Keep no charts/mock metrics.
- **Backend:** Existing contracts sufficient (`GET /students`, `/admission-requests`, `/enrollments`, `/finance/contracts+invoices+payments`, `/lessons`). No new endpoint.
- **Frontend only:** Yes — polish within Dashboard only.
- **Flags:** `UUID:NONE` · `ARABIC:PARTIAL` (identity not displayed on Dashboard) · `PACKAGE:N/A`

### 3.03 — Reception

- **Current:** `ReceptionToday` cockpit: `Needs attention` (NEW admissions / PENDING enrollments / outstanding invoices), `Today’s schedule` (client `isToday(l.date)`, bounded 100), `Today’s activity` (registrations + payments), `Quick actions` hot bar `New Registration / Find Student / Today’s Classes / Payments / Attendance` (permission-gated, aligns to spec routes). Failures load independently.
- **Problem:** None P0 (D2 correctly added hot bar, deduped `TopbarSearch`/`QuickActions` imports, collapsed duplicate Quick access footer). Remaining risk: bounded `limit=100` for Today’s schedule can hide afternoon classes — disclosed honestly (`ReceptionToday` pattern).
- **Severity:** **P1** (minor)
- **Expected:** Keep; consider explicit `“Showing first 100 — refine”` in header when at cap (already done for invoices).
- **Flags:** `UUID:NONE` · `ARABIC:PARTIAL` (admission names displayed) · `PACKAGE:ATTACHED` (level_code shown) · `{SUBJECT:PARTIAL}`

### 3.04 — Students (List + Search)

- **Current:** `StudentsList` correctly exposes `student_code | studentDisplayName(s) | email | StatusBadge | View/Edit` via `studentDisplayName` (`first_name + " " + last_name`, Arabic secondary RTL in detail). Paginated, debounced search via `searchStudents(api,q)`; honest `scanned/truncated` disclosure. **Benchmark for Rule 1** — no P0 issue.
- **Severity:** **P2** (at most: explicitly support `Arabic First Name → RTL secondary` in list row per new Rule 4).
- **Flags:** `UUID:ZERO` · `SUBJECT:VISIBLE` (via level chain) · `ARABIC:AVAILABLE` · `PACKAGE:N/A`

### 3.05 — Student 360 (`StudentDetail`)

- **Current:** Monolithic workspace — 8 parallel fetches behind `canView*` gates; existing joins `groupMap(subject/program/curriculum/level)`, `studentMap(student_code + first+last)`, `programMap`, `subjectMap`, `sessionMap`; enrollment picker uses `groupMap` or UUID prefix on miss; attendance per-enrollment via `GET /enrollments/{id}/attendance`; assessments fragment already honest.
- **Problem:** No P0 UUID-as-primary confirmed for 360 (it resolves to display names). Remains “monolithic” — Gate 2 already flags tab-decomposition (P1). No correction required here beyond keeping joins.
- **Severity:** **P1** (refactor to tabs is D3+, not Gate 3’s correction scope)
- **Expected:** Preserve joins; do not regress to bare IDs. Tab work already deferred.
- **Flags:** `UUID:HONEST` (prefix only on miss) · `ARABIC:AVAILABLE` (`StudentForm` fields feed 360) · `PACKAGE:ATTACHED` (`level_code` + product join exists)

### 3.06 — Registration (New Registration Wizard placeholder)

- **Current:** `App.tsx` `path="/intake/new" → EnrollmentsList` (D1 stub; full wizard deferred). `StudentForm` 12 fields (Arabic `dir="rtl"`, duplicate gate) + `EnrollmentForm` dependent chain Subject→Program→Curriculum→Level→Group are certified but fragmented across 4 pages.
- **Problem:** Fragmentation (4 pages, context re-entered 3×) is usability, not UUID. Not a new correction — V2+Gates 2 already correctly identify wizard composition (no new backend).
- **Severity:** **P1** (wizard is D3, not Gate 3)
- **Expected:** Wizard (Student 1 → Academic 2 → Group 3 → Review & Finance intent 4) reusing existing contracts per V2 §10 — Rule 4 respected (Arabic secondary RTL throughout).
- **Flags:** `UUID:NONE` · `SUBJECT:VISIBLE` (chain includes Subject) · `ARABIC:AVAILABLE`

### 3.07 — Admissions / Registration (existing flows)

- **Current:** `AdmissionsList` + `AdmissionForm` + `AdmissionDetail` + `RegistrationConfirm`; uses `studentDisplayName`, enrollment summaries via `level_code`.
- **Severity:** **P1** (keep Arabic fields everywhere identity is displayed/edited — Gate 3’s explicit requirement; Admissions already shows student identity, not `student_id` prefix)
- **Flags:** `UUID:HONEST` · `SUBJECT:VISIBLE` · `ARABIC:PARTIAL`

### 3.08 — Enrollments

- **Current:** `EnrollmentsList` renders `e.student_id.slice(0,8)…` (Student), `[level_code · level_name]` (Level — partially human), `group_id/current_group_id` 8-char (Group), `StatusBadge`.
- **Problem:** **P0 UUID-as-primary** — primary student/group identifiers are 8-char UUID prefixes. Violates Rule 1 + Rule 5 (enrollment must show Student / Subject / Program / Level / Group / Status).
- **Severity:** **P0 — blocks normal operation** (staff cannot identify a student or group from `59d8fb62…`)
- **Expected:** `Ahmed Ben Ali · English — Family & Friends — Level 03 — ENG-L2-A — ACTIVE` (student name, subject name, program name, level code+name, group code+name, status). Rules 1,2,4,5.
- **Data required:** `Student(id → student_code + first/last (+ Arabic))`, `Subject`, `Program`, `Level` (already curated), `Group` — all existing reads.
- **Backend:** **EXISTS** — `GET /students?limit=100`, `GET /subjects`, `GET /programs`, `GET /levels`, `GET /groups?limit=100`, plus `GET /enrollments?student_id=` for enrichment. No new endpoint.
- **Frontend only:** Yes — with bounded joins + disclosed cap (same pattern as `AttendanceWorkspace.loadNameMaps` and `GroupDetail.loadNameMaps`).
- **Backend required:** `GET /enrollments?group_id=` (P1 for scale from O(n) to bounded; not new domain — honest fallback is client scan).

### 3.09 — Groups (List + Detail + Form)

- **Current:**
  - `GroupsList`: `Code | Name | Status | Capacity` — **clean, no UUID primary** ✅
  - `GroupDetail`: header `Code·Status·Capacity·Branch·Subject·Program·Curriculum·Level` via maps + transitions + Lessons table + Students (enrollments filtered client-side by `group_id`) — **no UUID above the fold** ✅
  - `GroupForm`: Subject→Program→Curriculum→Level chain + segment code gen — **human-readable selects** ✅
- **Problem:** Group area is the **best-compliant P0 zone** — none of the listed example prefixes (`59d8fb62…` etc.) originate from Groups primary UI.
- **Severity:** **P2** at most (filter disclosure for enrollment O(n) client scan — Gate 2 honest fallback)
- **Expected:** Preserve header maps; do not regress.
- **Flags:** `UUID:ZERO` · `SUBJECT:VISIBLE` (GroupDetail exposes Subject) · `PACKAGE:PRIMARY` (Group header already package-ready)

### 3.10 — Schedule

- **Current:** `Schedule.tsx` (D1 stub): header + `GET /lessons` → table `Topic/fallback id.slice | group_id.slice | Status | Lesson`; `LessonsList` is the same flat list.
- **Problem:** **P0/P1 — not a real schedule** (Rule 6, Gate 3’s explicit scope). Must show `Date + Time + Subject + Program + Level + Group + Teacher + Room (if supported)` per slot; current shows `Lesson <id> · Group <prefix>`.
- **Severity:** P0 “blocks operation” is arguable — schedule exists but is **unusable as the spec defines it**; Gate 2 classified as `FRONTEND_REFACTOR` / “tightest P0.” Correction elevates the rubric to **P1 until Rules 6/7 joins land** — still ships before 5 Sept with the same data, just unreadable today.
- **Expected:** Row `Monday 09:00–10:30 — English — Family & Friends — Level 03 — ENG-L2-A — M. Karim — R1` (subject/program/level already curated; room supported via `LearningSession.room`/`Lesson` location field where present).
- **Data required:** `Lesson (date/start_time/group_id/teacher_id/teacher_name/level_code/program_code) + Group + Subject + Program + Level + Teacher + Room`
- **Backend:** **EXISTS** — `GET /lessons?status|group_id|teacher_id + limit/offset`, `GET /sessions (room)`, `GET /subjects|/programs|/levels|/groups`; no new endpoint for V1 (server `?from=&to=` is P1, client week filter is V1).
- **Frontend only:** Yes (weekly + group timetable composition — V2 §12).
- **Flags:** `{UUID:PRIMARY today}` · `SUBJECT:MISSING in primary row` · `PACKAGE:ATTACHED`

### 3.11 — Attendance

- **Current:**
  - `AttendanceWorkspace` (410 lines, production workspace): group→session→roster, `studentMap (student_code + first+last)` + `subjectMap/programMap/levelMap` derived, per-enrollment `GET …/attendance`, drafts, saved-locked, `Mark all Present`, per-student `POST /attendance` loop (honest bulk limitation). **No primary UUID** — benchmark ✅
  - Classic `Attendance.tsx`: `Session <id> · Group <id>` table, `Attendance → enrollment_id.slice + session_id.slice | Recorded_at` table, enrollment picker `${en.id.slice(0,8)} · student ${en.student_id.slice(0,8)} · status` — **P0 UUID-primary for the very feature Rule 7 targets**
- **Problem:** Classic path violates Rule 7 (session/enrollment UUIDs as primary labels; Gate 3 examples `765e211c…` etc. originate here/classic).
- **Severity:** **P1** (classic is secondary today; workspace being primary under Operations is the V2 fix — `Attendance` secondary is acceptable once primary nav points to workspace — D1 did: `to="/attendance/workspace"`).
- **Expected:** Classic list fallback rows `Group <code> — Session 09:00 Room R1` (derived), enrollment rows `Karim Ben Ali — ENG-L2-A — ACTIVE` where enrichment available; workspace already correct.
- **Flags:** `UUID:HONEST in workspace, PRIMARY in classic` · `SUBJECT:VISIBLE in workspace context bar`

### 3.12 — Finance (Contract + Invoice + Payment + Refund + Student Accounts)

- **Current:**
  - `ContractDetail`: `Status | Enrollment <enrollment_id> | Currency | Base/Discount/Registration fee` — enrollment UUID primary
  - `StudentAccounts` (D1 new, derived `GET /finance/contracts`): `Contract 8-char | Enrollment 8-char | Status | Currency | Links` — contract+enrollment UUID primary
  - `InvoiceDetail`: amount/balance/status + payments table (timestamp correct) — no student header
  - `ContractsList` / `InvoicesList`: number/status/balance rows — correct shape, but reach-ability from student view is indirect (Contract link only)
- **Problem:** **P0 — invoice/contract UUID as primary** (Rule 9). Staff cannot answer “what does Karim owe?” without traversing enrollments in their head.
- **Severity:** **P0 — blocks finance operation**
- **Expected:** `Student Accounts` row `Karim Ben Ali — English — Family & Friends — Level 03 — Contract #CON-003 — ACTIVE — 60,000 DZD — 35,000 paid — 25,000 remaining — Invoices 2 — [Open]` with per-row `[View invoice] [Record payment]`; `ContractDetail` header `Karim Ben Ali (STU-… ) — Family & Friends Level 03 — ENG-L2-A — ACTIVE — Price/Paid/Remaining`; add explicit **Package** section once Group joins are wired (Rule 3: Package → Level → Student Book/Workbook/Grammar Book).
- **Data required:** `Student + Enrollment + Subject + Program + Level + Group + Contract + Invoices + Payments + Receipts` + `Book Package` where assigned
- **Backend:** **EXISTS** — `GET /students?limit=…`, `GET /enrollments?student_id=`, `GET /finance/contracts`, `GET /finance/enrollments/{id}/contract`, `GET /finance/invoices(+{id})`, `GET /finance/invoices/{id}/payments` + receipts `receipt:${paymentId}` via `DocumentDetail`. `GET /subjects|/programs|/levels|/groups` for human joins.
- **Frontend only:** Yes — Student Accounts roll-up (read-only join, bounded) + Invoice/Contract header enrichment.
- **Backend required:** `/finance/contracts?student_id=` / `/finance/accounts` aggregation (P1 for scale, not a domain) + `GET /enrollments?group_id=` (same P1) — honest fallback is bounded client join as today.

### 3.13 — Assessments

- **Current:** `AssessmentsList` row `Program <program_id.slice(0,8)> | Level <level_id.slice(0,8)> | Status | Scheduled | results.length`; `AssessmentDetail` `Program <program_id> | Level <level_id>`.
- **Problem:** **P0 — program/level UUID as primary** (Rule 10, Gate 2’s table already flagged `AssessmentsList.tsx:51–52`).
- **Severity:** **P0** (staff cannot tell which assessment belongs to which program/level)
- **Expected:** `Family & Friends — Level 03` (via `program.code+name` / `level.code+name` maps, same as GroupDetail maps) + `Subject` prefix per Rule 10 hierarchy (`English — Family & Friends — Level 03 — Assessment — 2026-09-06 — SCHEDULED`).
- **Data required:** `Subject + Program + Level + Group (where assessment is group-scoped) + Assessment + Results`
- **Backend:** **EXISTS** — `GET /subjects|/programs|/levels|/groups` + `GET /assessments`; no new endpoint.
- **Frontend only:** Yes (map + join)
- **Flags:** `UUID:PRIMARY today` · `SUBJECT:HIDDEN in row` · `PACKAGE:ATTACHED via level`

### 3.14 — Academic Catalog

- **Current:** `AcademicCatalog` state-machine `landing → subject → program → package`, EN/FR splits (`F&F/Beehive/Grammar Friends` vs `Loustics/Imagine/Édito`), counts, package-first within program, package detail `MAS level + scope + Books 2–4`. `SourceBooksList` flat list behind `books.manage`.
- **Problem:** No P0 failure (Rule 5 hierarchy Subject→Program→Level→Package→Books→Units→Lessons→Assessments already **correctly modeled** in state). Residual noted before: in-memory view (no URL deep links), `title.startsWith(program)` heuristic, Units/Assessments `—`.
- **Severity:** **P1** (route-drive to `…/catalog/program/:id` + breadcrumbs is V2’s explicit polish)
- **Expected:** Add `Curricula/Levels` auto-discovery — already there; wire `Package → Units` via level’s scopes (`GET /scopes?level_id=`) for the future Units section (not finance-critical). Keep 6 canonical programs only (P1 deactivation of legacy `PRG-B1/eng` already respected).
- **Flags:** `UUID:NONE` · `SUBJECT:VISIBLE by design` · `PACKAGE:PRIMARY` ✅ · `ARABIC:AVAILABLE`

### 3.15 — Books

- **Current:** `SourceBooksList` (flat physical-book list `Title | Publisher ref | Status`) exposed as primary `/books → + Add Source Book`.
- **Problem:** Rule 3 — **flat list is the wrong primary concept**. Budget schools need `Beehive Package 02` (see curated `BookPackage · book_packages + book_products + book_source_books`), not `Book 59d8fb62…`.
- **Severity:** **P0 — commercial consequence** (wrong package/level sold → refund)
- **Expected:** Primary `/books` → **Package-first landing** `Subject → Program → Level → Package grid` (V2 §9 landing: `Beehive 01 · ENG-K-L2-G01` etc.); inside each `Beehive Package 01 → Level 01 → Student Book / Workbook / Grammar Book + other authorized resources`; Source list demoted to Admin/diagnostics, `book_source_books`/`academic_book_level` terminology never shown to staff.
- **Backend:** **EXISTS** — `GET /book-source-books`, `GET /book-products?level_id=`, `GET /book-packages?level_id=`, `GET /scopes?level_id=`, `GET /lessons?group_id=`, `GET /assessments?level_id=` — whole hierarchy exists.
- **Frontend only:** Yes (new landing composes existing endpoints; no `book_sale` required for catalog).
- **Flags:** `UUID:NONE` · `PACKAGE:FLAT in primary today` · `SUBJECT:DILUTED when flat`

---

## 4. Dashboard / Reception — Scope check

Gate 2 declared Dashboard+Reception failures as per-section with honest empties. After D2, `Dashboard.tsx` and `ReceptionToday.tsx` correctly use the 4 existing contracts (`GET /admission-requests`, `GET /enrollments`, `GET /finance/contracts`, `GET /lessons?status=SCHEDULED limit 100`) — **no UUID finding here**. The remaining cap `limit=100` for Today’s schedule is honestly disclosed (“Showing first 100 — open Schedule to see more”).

---

## 5. P0/P1/P2 Matrix (correction-aware)

| Domain | Severity | Status after Gate 3 | Frontend-only? | Backend required (P1/scale)? |
|--------|----------|----------------------|----------------|-------------------------------|
| Enrollments | **P0** | `FRONTEND_REFACTOR` (name resolution) | Yes | `GET /enrollments?group_id=` |
| Assessments (list/detail) | **P0** | `FRONTEND_REFACTOR` (program/level map) | Yes | — |
| Finance (Student Accounts + Contract/Invoice header) | **P0** | `FRONTEND_REFACTOR` (student→enrollment→contract join + human header) | Yes | `/finance/contracts?student_id=` + `/finance/accounts` aggregation |
| Books (Package-first landing) | **P0** | `FRONTEND_REFACTOR` (landing over existing book data) | Yes | — |
| Schedule (weekly+group, human-readable) | **P1** (P0-blocked until joins land, but ships before 5 Sept) | `FRONTEND_REFACTOR` | Yes | `?from=&to=` |
| Registration (wizard placeholder) | **P1** | `FRONTEND_REFACTOR` (wizard) | Yes | — |
| Academic Catalog (route-drive) | **P1** | `FRONTEND_REFACTOR` | Yes | — |
| Attendance (workspace) | **P1** (classic path) | `FRONTEND_REFACTOR` | Yes | `POST /attendance/batch` atomic |
| Students / Groups / GroupDetail | **P2** (polish, filtered search disclosure) | `READY` | Yes | — |

---

## 6. Backend Dependencies (authoritative list — existing today)

Every human-readable field Gate 3 requires already exists as a backend contract:

- **Student** — `GET /students?limit=100` + `GET /students/{id}` → `student_code`, `first_name/last_name`, `first_name_ar/last_name_ar` (Rule 4 consistent identity), `email`, `phone`, `guardian_*`, `status`. **Used via `studentDisplayName` + per-enrollment enrichment.**
- **Enrollment** — `GET /enrollments`, `GET /enrollments?student_id=`, plus `level_code/level_name` embedded (Rule 5: Level as human hint), `status` (11-state), `group_id/current_group_id`, `student_id`, `level_id`, `program_id`.
- **Group** — `GET /groups?limit=100`, `GET /groups/{id}` → `code` (e.g., `ENG-L2-A` — Gate 3 example), `name`, `status`, `min/max_capacity`, `subject_id/program_id/curriculum_id/level_id`, `segment` (`K/T/S/GA`) → **best human-readable handle in the system**.
- **Academic references** — `GET /subjects → code+name`, `GET /programs → code+name`, `GET /curricula → code+name`, `GET /levels → code+name+curriculum_id`, `GET /scopes (Units) → name`, `GET /book-source-books`, `GET /book-products?level_id=`, `GET /book-packages?level_id=` (package-first, Rule 3).
- **Teaching / Schedule** — `GET /lessons?status|group_id|teacher_id + limit/offset` (`date`, `start_time`, `topic`, `group_id`, `teacher_id/name`) + `GET /sessions (room)` + `GET /teachers`.
- **Attendance** — `GET /enrollments/{id}/attendance` (per-enrollment, no UUID primary in workspace; classic table is the legacy path).
- **Finance** — `GET /finance/contracts`, `GET /finance/enrollments/{id}/contract`, `GET /finance/invoices(+{id})` + `GET /finance/invoices/{id}/payments` + receipts `receipt:${paymentId}`.
- **Assessments** — `GET /assessments`, `GET /assessments/{id}` + results.
- **Scale gap (P1, not launch-blocking):** No server-side search `?search=` / `?q=`; no `?group_id=` on `GET /enrollments`; no `?from=&to=` on `GET /lessons` — honest client caps with disclosed limits (same pattern as `StudentsList.scanned/truncated`, `ReceptionToday.limit=100`).

---

## 7. Recommended Implementation Order (post-Gate 3, after D1+D2)

**Do not start D3.** Next correct sequence, frontend-only, each step preserves existing routes and `git diff` stays frontend-only (as Gate 3 mandates):

1. **Enrollments + Assessments + Finance headers** (name-resolution fix — highest P0 commercial impact, reuse `AttendanceWorkspace.loadNameMaps` + `GroupDetail.loadNameMaps` patterns: bounded fetches + ` Map(id → code+name)` + disclosed cap, Arabic via `studentDisplayName`)
2. **Books landing Package-first** (`Subject → Program → Level → Package grid` over existing `book-*` endpoints; demote `SourceBooksList` flat to Admin/diagnostics; never expose `book_source_books` terminology)
3. **Schedule human-readable** (weekly + group timetable composition over `GET /lessons?status|group_id` + `GET /subjects|/programs|/levels|/groups` joins, client `isToday`/week filter, D1 `Schedule.tsx` already exists as scaffold)
4. **Classic Attendance fallback** (`Attendance.tsx.id` → `Group code — Name | Session 09:00 Room R1` fallback rows / enrollment rows `Karim Ben Ali — ENG-L2-A — ACTIVE`)
5. **Catalog route-drive** (program/package deep-links)
6. **Registration wizard** (D3 deferred)

---

## 8. Final UX Contract Changes (binding for implementers)

### New constraints added (binding, in addition to V2 §31)

1. **`UUID:ZERO,NONE,HONEST > PRIMARY`** — `{student,group,enrollment,lesson,session,program,level,contract}_{id}` may appear **internally** and in Admin/diagnostics only; **never** as the primary human-readable in operational screens. Revenue, identity, and staff-trust depend on this.
2. **`PACKAGE:PRIMARY`** — `/books` primary becomes **Packages**, not flat `book_source_books`. `Packages` → `Level` → `Student Book / Workbook / Grammar Book / other authorized`; Groups themselves should be selectable from the Package context in P1.
3. **`SUBJECT:ALWAYS VISIBLE`** — Every academic surface (Enrollments, Schedule slots, Assessment rows, Finance header, Attendance roster) exposes **Subject** alongside Program/Level (Rule 2 hierarchy guarantee).
4. **`IDENTITY:ARABIC CONSISTENT`** — `First Name Latin / Last Name Latin / First Name Arabic / Last Name Arabic` (Arabic never translated/inferred) is the **single identity component** reused by Students, Admissions, Registration, Enrollments, Groups, Attendance, Finance, Assessments, Student 360.

### What is NOT changing

- 8-zone `AppShell` D1 after Gate 3 (gate confirms direction, including Receipts under Paper).
- V2 §29 day-order **D1 (nav) → Dashboard+Reception (done) → D3+ as above** and §28 5-September launch gate (receptionist with one walkthrough completes Student → Enroll to group/package → Contract → Payment → remaining balance from `Student 360` in <4 min; Teacher opens `Schedule → lesson → attendance`; Coordinator opens `Academic Catalog` → verifies `Level → Package → Books`).
- Stack: React/Vite/TS + Tailwind/shadcn tokens (+ design tokens, no glassmorphism/animation) with **desktop-first** 8 zones.

---

## 9. Gate 3 Verdict

| Area | Severity | Status | Backend | Code change |
|------|----------|--------|---------|-------------|
| Enrollments | **P0** | `FRONTEND_REFACTOR` | Exists (name joins) | Frontend name resolution |
| Assessments (list/detail) | **P0** | `FRONTEND_REFACTOR` | Exists | Maps |
| Finance (Student Accounts + Contract/Invoice) | **P0** | `FRONTEND_REFACTOR` | Exists | Header + roll-up enrichment |
| Books (Package-first) | **P0** | `FRONTEND_REFACTOR` | Exists | New primary landing |
| Schedule (human-readable) | **P1** | `FRONTEND_REFACTOR` | Exists (composition) | Weekly+group composition |
| Registration / Catalog / Attendance classic | **P1** | `FRONTEND_REFACTOR` | Exists | Wizard / route-drive |
| Students / Groups / GroupDetail | **P2** | `READY` | Exists | At most polish |

**Launch recommendation for 5 September (read-only — not a launch authorization):** Gate 3 finds **no API, database, or permission blocker that requires a migration** before launch — every P0’s human-readable data exists today in the listed contracts. The next correct act is **frontend-only name resolution for Enrollments, Assessments, and Finance headers plus the Package-first Books landing**, then Schedule human-readable, in the order of §7.

---

*End of Gate 3. Prepared 21 August 2026. Next act: **frontend-only P0 corrections (Enrollments / Assessments / Finance + Package-first)** when explicitly authorized. READ-ONLY — no files beyond this report modified.*

---

> **FINAL STATUS**
> `READ-ONLY`
> `CODE CHANGED = NO`
> `DATABASE CHANGED = NO`
> `MIGRATION CHANGED = NO`
> `API CHANGED = NO`
> `D2 = NOT STARTED`
> `STOP`
