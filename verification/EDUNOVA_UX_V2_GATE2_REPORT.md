# EDUNOVA — UX V2 — GATE 2 FEASIBILITY REPORT

**Gate:** UX Validation Gate 2 — READ-ONLY — NO CODE / NO MIGRATIONS / NO API CHANGES
**Date:** 21 August 2026
**Candidate contract:** `EDUNOVA_UX_PRODUCT_BLUEPRINT_V2.md` (21 Aug 2026, 31 sections, 901 lines)
**Verified against:** `frontend/src/App.tsx` (94 routes) · `components/AppShell.tsx` · `api/client.ts` (1413 lines) · `styles.css` (728 lines) · `backend/app/main.py` (32 routers) · `screens/` (99 files) · live endpoint signatures
**Branch:** `feat/frontend-ux-01` — 58 ahead of `main` — V2 blueprint is candidate UX contract
**Scope:** P0 only — 8 areas. P1/P2 excluded from counts. No Figma, no implementation.

---

## Method

For each P0 area the auditor answered A–G by reading the live code (not V1/V2 prose):

- **A.** Does backend support the proposed workflow?
- **B.** Which API endpoints already exist?
- **C.** Which frontend screens already exist?
- **D.** Which screens require only frontend refactor?
- **E.** Which screens require backend/API work?
- **F.** Which proposed interaction depends on missing functionality?
- **G.** What can realistically be completed before 5 Sept 2026?

Verdict taxonomy (one per P0 area):

- **READY** — ships as-is, no change
- **FRONTEND_REFACTOR** — existing contracts sufficient, frontend work only
- **BACKEND_REQUIRED** — needs new endpoint/migration/permission before UI can ship
- **BLOCKED** — cannot ship even with frontend work (missing domain or frozen violation)

Details use tags: **EXISTING · PROPOSED · MISSING · RISK · DEPENDENCY · RECOMMENDED ACTION**

---

## P0-01 — Students

### A. Backend support?

**YES — fully supports proposed workflow.**

- `POST /students` (students.create) — generates canonical `STU-YYYY-NNNNNN` server-side, preserves `legacy_source_code`
- `GET /students` (students.view, limit/offset, ADR-043 pagination)
- `GET /students/{id}` + `PUT /students/{id}` (students.update) with Arabic `first_name_ar/last_name_ar` optional

No server search/filter: `GET /students` takes only `limit/offset/tenant_id` (verified `students.py` 190–210). Search must remain client-side for V1.

### B. Existing endpoints

`GET /students` · `POST /students` · `GET /students/{id}` · `PUT /students/{id}` — all permission-gated + tenant-scoped + concurrency-safe.

### C. Existing frontend screens

`StudentsList.tsx` (228 lines, paginated 20, debounced `searchStudents` bounded scan 500, honest truncated caption) · `StudentForm.tsx` (12 fields, `dir="rtl"` on Arabic, duplicate-review gate over latest 100, `maxLength 100`) — both **EXISTING and production-grade**.

### D. Frontend refactor required

- Row polish: show `Code | Name (Latin primary + Arabic secondary RTL) | Guardian | Level (current enrollment join) | Status | View` — purely presentational
- Sticky filter bar: Status + Level (from `GET /levels`, client filter) — no new endpoint
- Mobile: table → card list via existing `@media 768px` breakpoint

### E. Backend/API work required

**None for V1.** Server `?q=` / `?level_id=` / `?status=` filters are **P1** — honest client scan is the V1 contract (already disclosed).

### F. Depends on missing functionality?

`studentSearch.ts` bounded scan — **MISSING server search**, but interaction degrades gracefully (disclosed cap). Not a blocker for <500 student pilot.

### G. Realistic before 5 Sept?

**YES — 1–2 days polish.** Highest confidence P0.

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | List + Form + pagination + client search + Arabic RTL inputs + duplicate checkbox |
| **PROPOSED** | Filter bar + row layout + mobile cards + keyboard focus on search |
| **MISSING** | Server search `?q=` (P1), server-side level/status filter (P1) |
| **RISK** | Low — client scan scales O(n) beyond 500; mitigate with disclosed cap |
| **DEPENDENCY** | `GET /levels` already exists (curated list) for Level filter |
| **RECOMMENDED ACTION** | Keep `StudentsList.tsx`/`StudentForm.tsx` as-is; add filter bar + mobile cards (D6–D8 track, no migration) |

---

## P0-02 — Registration (New Registration Wizard)

### A. Backend support?

**YES — wizard is composition over existing contracts, zero new DTO.**

Chain already certified:

`Student` (POST /students) → `Enrollment` (POST /enrollments with `student_id/subject_id/program_id/level_id/level_code/level_name/group_id/initial_status`, enrollment_number `ENR-YYYY-NNNNNN` generated server-side, `IdentifierSequenceService`) → `AssignGroup`/`TransferGroup` (POST /enrollments/{id}/assign-group or transfer-group) → `Contract` (POST /finance/contracts)

Enrollment `group_id` is optional (wizard Step 3 may leave empty, exactly as `EnrollmentForm.tsx` 226 does).

### B. Existing endpoints

All wizard steps have endpoints: `POST /students` · `GET /subjects|/programs|/curricula|/levels|/groups` (for dependent chain) · `POST /enrollments` · `POST /enrollments/{id}/assign-group` (and transfer) · `POST /finance/contracts` (optional Step 4 second CTA). All verified in `enrollments.py` 89–496 + `finance.py` 322–383.

### C. Existing frontend screens

`StudentForm.tsx` + `EnrollmentForm.tsx` (247 lines, **correct** dependent chain Subject→Program→Curriculum→Level→Group with downstream clearing, validates 4 IDs, group constrained by S+P+L, `initial_status` PENDING/WAITING_…) + `StudentDetail.tsx` assign/transfer picker. **Fragments EXISTING, but fragmented across 4 pages with no progress indicator.**

### D. Frontend refactor required

- New route `/intake/new` — 4-step wizard **reusing** `StudentForm`/`EnrollmentForm` contracts as steps (no new DTO)
- Stepper `○──●──○──○`, Back/Next, per-step validation, duplicate review (reuse StudentForm gate), review summary (Step 4)
- Success: toast + `navigate /students/:id?tab=enrollments`; second CTA `Create enrollment + create contract` → pre-filled `ContractForm`
- Standalone fallbacks (`/students/new`, `/students/:id/enroll`, `/admissions/new`) **kept**

### E. Backend/API work required

**None for V1.** Draft preservation via `sessionStorage` is UX-only (P1 hardening).

### F. Depends on missing functionality?

Depends on `GET /curricula` + `GET /levels` + `GET /book-packages` for package derived from level — all **EXIST**. No missing domain.

### G. Realistic before 5 Sept?

**YES — 2–3 days** (largest frontend composition, but zero backend risk). Must follow §29 D6–D8.

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | Student create + duplicate check + enrollment dependent chain + group assign/transfer |
| **PROPOSED** | `/intake/new` 4-step wizard + stepper + review + dual CTA |
| **MISSING** | Draft persistence sessionStorage (P1), package price preview (P1) |
| **RISK** | Medium-Low — wizard touches 3 forms; guard with single `useRegistrationWizard` hook + `EnrollmentForm.test.tsx`-style tests |
| **DEPENDENCY** | `GET /subjects|/programs|/curricula|/levels|/groups` + `POST /enrollments` + `POST /finance/contracts` — all exist |
| **RECOMMENDED ACTION** | Build wizard as composition (D6–D8) — do not modify enrollment contract; keep fragments as fallbacks |

## P0-03 — Groups

### A. Backend support?

**YES — operational object fully supported.**

- `POST /groups` (groups.create) — server generates `EN-<SubjectToken>-<Segment>-<Level>-G<NN>` when `segment` provided, preserves `code` as `legacy_source_code`; manual code path preserved; `IdentifierSequenceService` concurrency-safe
- `GET /groups` (groups.view, limit/offset) · `GET /groups/{id}` · `PUT /groups/{id}` (groups.update) · `POST /groups/{id}/status` (PLANNING→OPEN→ACTIVE→…→ARCHIVED, terminal, matrix-gated) · `DELETE /groups/{id}` (soft/legacy)
- Lesson listing `GET /lessons?group_id=` **exists** (verified `lessons.py` 176: `group_id` Query branch → `ListLessonsByGroupHandler`)
- **Gap:** `GET /enrollments` does **NOT** support `group_id` filter — signature is only `status_filter` + `student_id` (verified `enrollments.py` 267). Roster must be built by fetching enrollments and filtering `group_id == id || current_group_id == id` client-side.

### B. Existing endpoints

`GET /groups` · `GET /groups/{id}` · `POST /groups` · `PUT /groups/{id}` · `POST /groups/{id}/status` — all tenant-scoped + gated + ownership probed. `GET /lessons?group_id=` for Timetable tab.

### C. Existing frontend screens

`GroupsList.tsx` (92 lines, search + paginated table code/name/status/capacity, View/Edit) · `GroupDetail.tsx` (213 lines, header via subject/program/curriculum/level maps, transition bar same matrix, Lessons table + Students filtered client-side) · `GroupForm.tsx` (310 lines, GroupCreate/GroupUpdate extra=forbid, dependent chain Subject→Program→Curriculum→Level, segment K/T/S/GA with server code generation) — all **EXISTING and certified-aligned**.

### D. Frontend refactor required

- Detail restructure: header (Code·Status·Subject·Program·Curriculum·Level·Branch·Capacity·AY) + transitions bar (same) → **TABS**: Roster | Timetable (weekly grid Mon–Sat 08–18 from `GET /lessons?group_id=` + client week filter) | Lessons | Attendance | Finance (P1)
- `[Take attendance → /attendance/workspace?group_id=]` in header + Attendance tab
- `GroupsList` mobile: table → card list (same data, fewer columns)

### E. Backend/API work required

**None for V1.** P1: `GET /enrollments?group_id=` server filter to replace O(n) client scan; `?week=` for Timetable.

### F. Depends on missing functionality?

Roster composition depends on **MISSING** `group_id` filter on enrollments — interaction still works (bounded pilot `GET /enrollments` then filter), but **RISK R-02**: O(n) over all enrollments. Timetable depends on `GET /lessons?group_id=` — **EXISTS**, no risk.

### G. Realistic before 5 Sept?

**YES — 1.5–2 days** (largest part is Timetable grid — CSS grid, slots by `starts_at+duration`, no library).

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | List + Detail (maps, transitions, lessons table, client-filtered students) + Form (dependent chain + segment code gen) |
| **PROPOSED** | Detail tabs (Roster/Timetable/Lessons/Attendance) + Group-filtered lessons grid + header polish |
| **MISSING** | `GET /enrollments?group_id=` (P1, client filter is V1); server `?week=` for timetable (P1) |
| **RISK** | Medium — roster client scan scales poorly beyond pilot; mitigate with `limit` + disclosed cap |
| **DEPENDENCY** | `GET /lessons?group_id=` exists; `GET /enrollments` exists (unfiltered) |
| **RECOMMENDED ACTION** | Refactor `GroupDetail.tsx` into tab layout (D9–D10) — no migration; keep existing maps; Timetable as read-only grid |

---

## P0-04 — Schedule

### A. Backend support?

**PARTIAL — no dedicated Schedule endpoint, but sufficient via composition. No new backend required for V1.**

- `GET /lessons` supports `status` (alias) + `group_id` + `teacher_id` + `limit/offset` (verified `lessons.py` 176–196). **Does NOT support date `?from=&to=`** — weekly view must filter `starts_at/date` client-side.
- `GET /sessions` (attendance.view, limit/offset) exists for session-gated attendance from schedule.
- Lesson DTO carries `date`, `start_time`, `unit_number`, `lesson_number`, `teacher_id/teacher_name`, `group_id`, `level_code/program_code` — enough to render time·group·lesson·topic·teacher·room/subject/level via existing maps (`GET /groups`, `GET /subjects`, etc.).

### B. Existing endpoints

`GET /lessons` (with `status/group_id/teacher_id/limit/offset`) · `GET /lessons/{id}` · `POST /lessons` · `GET /sessions` (limit/offset) · `GET /groups` (for Group filter) — all gated. **No `?date`/`?from=`/`?to=`; no batch.**

### C. Existing frontend screens

`LessonsList.tsx` (69 lines, flat table #/Group/Topic/Status/Teacher with status filter, `+ Schedule Lesson`) · `LessonView.tsx` · `LessonForm.tsx` · `SessionForm.tsx` — **fragments EXIST, but no calendar — flat list only.**

**Verification:** `grep -rn schedule|timetable|calendar frontend/src` returned zero schedule screen; `find *sched* *calendar*` returned zero — **no schedule frontend exists**.

### D. Frontend refactor required

- **NEW route** `/schedule` — two modes, same data, switchable: **Mode A Weekly calendar** (default, Mon–Sat 08:00–18:00, slots positioned by `starts_at + duration_minutes`, week nav Prev/Today/Next, Group filter) + **Mode B Group timetable** (single group filtered, same grid; also rendered inside Group Detail → Timetable tab)
- Data: `GET /lessons` (limit 100, same cap as `ReceptionToday`) + `GET /sessions`, **client `isToday`/week filter** (same honest slicing as `ReceptionToday` 39/144–152) with disclosed cap
- Per-slot actions: `[Open lesson → /lessons/:id]` · `[Take attendance → /attendance/workspace?group_id=&session_id=]`

### E. Backend/API work required

**None for V1 — honest client filter is the contract.** P1: `GET /lessons?from=&to=&group_id=&teacher_id=` server filter + pagination beyond 100 (BACKEND_REQUIRED for scale, not for launch).

### F. Depends on missing functionality?

Depends on **MISSING server date filter** and **MISSING bulk lesson fetch beyond 100** — interaction still ships (cap honestly disclosed, same as `ReceptionToday` 289: "Showing first 100…"). Not a blocker for pilot with ~tens of lessons.

### G. Realistic before 5 Sept?

**YES — but tightest P0 (2.5–3 days, D3–D5).** Biggest NEW screen; zero backend risk, but CSS grid layout + week nav + group filter + mobile stacked cards must be built. Treat as P0 hero.

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | `LessonsList` flat + `LessonView`/`LessonForm`/`SessionForm` + `ReceptionToday` client date-filter pattern |
| **PROPOSED** | `/schedule` Weekly calendar + Group timetable (both read-only, navigate to lesson/attendance) |
| **MISSING** | Server `?from=&to=` / `?date` filter on `GET /lessons` (P1); infinite scroll / pagination beyond 100 (P1) |
| **RISK** | Medium — cap at 100 hides lessons if tenant exceeds 100; weekly grid is new layout without existing pattern to copy |
| **DEPENDENCY** | `GET /lessons` + `GET /sessions` + `GET /groups` for filter map — all exist; no new DTO |
| **RECOMMENDED ACTION** | Build `/schedule` as composition over existing `GET /lessons`+`/sessions` with client week filter (D3–D5, per §29); defer drag/drop, recurrence, room allocation (P2) |

## P0-05 — Attendance

### A. Backend support?

**YES — operational, but single-record granularity.**

- `POST /attendance` (attendance.record) — `session_id + enrollment_id + status (present/late/absent/excused)`, notes optional, `recorded_by` from `ICurrentUser`; validates enrollment ACTIVE + session exists
- `GET /enrollments/{id}/attendance` (attendance.view) — per-enrollment history (used by `StudentDetail` + `AttendanceWorkspace`)
- `GET /sessions` (attendance.view, limit/offset) · `POST /sessions` (attendance.create, group_id+starts_at+duration+room+lesson/homework/notes)
- **MISSING:** bulk/atomic `POST /attendance/batch` — workspace loops `POST /attendance` per student (honest, per-student failure); `AttendanceWorkspace.tsx` already documents this as backend limitation.

### B. Existing endpoints

`POST /attendance` · `GET /enrollments/{id}/attendance` · `GET /sessions` · `POST /sessions` — all gated + tenant-scoped.

### C. Existing frontend screens

`AttendanceWorkspace.tsx` (410 lines, **production-grade workspace**: group→session→roster, `GET /sessions` + `GET /enrollments` + per-enrollment `GET .../attendance`, drafts default present, saved rows locked, Mark all Present, per-student POST loop with per-student error, beforeunload guard) + classic `Attendance.tsx` (single enrollment+session) · `SessionForm.tsx` — **best frontend surface in the pilot; already workflow-centered.**

### D. Frontend refactor required

- Promote workspace to primary nav (`/attendance/workspace`); demote classic `/attendance` to secondary
- Add entry points: **Schedule slot → Take attendance** + **Group header → Take attendance** + **Student 360 Attendance tab → Take attendance** — all land in workspace with `?group_id=`/`?session_id=` pre-filled (already supported via `params.get('group_id')` in `AttendanceWorkspace`)
- Client polish: amount of honesty already there; add per-slot `[Take attendance]` CTAs

### E. Backend/API work required

**None for V1.** P1: `POST /attendance/batch` atomic (BACKEND_REQUIRED for fairness, not for launch — per-student loop is honest and sufficient for pilot roster sizes).

### F. Depends on missing functionality?

Depends on **MISSING bulk endpoint** — but interaction includes honest per-student error ("could not be saved for some students: …" + retry). Not a blocker; roster is typically <30 students.

### G. Realistic before 5 Sept?

**YES — 1 day** (entry wiring only; workspace ships as-is).

| Field | Value |
|-------|-------|
| **STATUS** | **READY** |
| **EXISTING** | Workspace (group→session→roster, drafts, per-student save, Mark all Present, guard) + classic + SessionForm |
| **PROPOSED** | Three entries from Schedule/Group/Student 360 into workspace; workspace as primary |
| **MISSING** | Bulk atomic `POST /attendance/batch` (P1, per-student loop is V1) |
| **RISK** | Low — bulk limitation honestly surfaced; roster <30 typical for language groups |
| **DEPENDENCY** | `POST /attendance`, `GET /enrollments/{id}/attendance`, `GET /sessions`, `GET /enrollments` (for roster) — all exist |
| **RECOMMENDED ACTION** | Keep `AttendanceWorkspace.tsx` as primary; add entry CTAs from Schedule/Group/Student 360 (D9–D10, zero migration) |

---

## P0-06 — Finance (Student Account → Contract → Payment → Receipt)

### A. Backend support?

**YES — P0 path is fully operational; P1 roll-up is honest client join.**

- `POST /finance/contracts` (finance.contract_create + finance.invoice_create — BOTH required, creates contract ACTIVE + invoice pair in one operation, enrollment_id + currency+base+discount+registration_fee+due_date) — verified `finance.py` 341–382
- `GET /finance/contracts` (finance.contract_view) · `GET /finance/contracts/{id}` · `GET /finance/enrollments/{enrollment_id}/contract` (legacy parity, **key for Student 360 Finance tab** — verified `finance.py` 446) · `POST /finance/contracts/{id}/cancel` (finance.contract_cancel, delete guard: uncovered paid invoices → 409, ADR-040 §10)
- `GET /finance/invoices` · `GET /finance/invoices/{id}` · `POST /finance/invoices/{id}/payments` (finance.payment_record, amount>0 ≤ balance, overpayment 400, balance 0 → PAID) · `GET /finance/invoices/{id}/payments` (finance.payment_view) — verified `finance.py` 470–587
- `POST /finance/refunds` (finance.refund_create, amount ≤ refundable, reason*/idempotency_key* required, recording-only, idempotency replay 200; ADR-040 BCMP-014) · `GET /finance/invoices/{id}/refunds` etc. — verified `finance.py` 595–709
- Per-payment receipt: `POST /receipts/generate {payment_id, idempotency_key:"receipt:${paymentId}"}` → `GET /receipts/{id}` (receipt.view), print/download via `DocumentDetail` SHA-256 — verified `client.ts` `generateReceipt` + `finance.py` receipts linkage

**MISSING for V2 Student Accounts roll-up:** no server endpoint `/finance/accounts` or `/finance/contracts?student_id=` — roll-up must be built as **client join** (`GET /finance/contracts` then filter by `enrollment.student_id` via `GET /enrollments?student_id=` map).

### B. Existing endpoints

`POST /finance/contracts` · `GET /finance/contracts` · `GET /finance/contracts/{id}` · `GET /finance/enrollments/{id}/contract` · `POST /finance/contracts/{id}/cancel` · `GET /finance/invoices` · `GET /finance/invoices/{id}` · `POST /finance/invoices/{id}/payments` · `GET /finance/invoices/{id}/payments` · `POST /finance/refunds` · `GET /finance/invoices/{id}/refunds` + receipts `POST /receipts/generate` · `GET /receipts/{id}` — all gated + tenant-scoped.

### C. Existing frontend screens

`ContractsList.tsx` · `ContractForm.tsx` · `ContractDetail.tsx` (+ invoices list) · `InvoicesList.tsx` · `InvoiceDetail.tsx` (244 lines, **operational center**: amount/balance/status + payments table with per-payment Receipt `receipt:${paymentId}` + Record payment/refund forms with `Balance: X DZD` hint, amount ≤ balance validation, 409/422 surfacing) — all **EXISTING and production-grade**.

### D. Frontend refactor required

- **NEW** `/finance/accounts` — Student Accounts roll-up (read-only, `search [Karim]`, `[Outstanding only ☑]`, row: Student · Enrollments · Contracts · Outstanding · Status · [Open Student 360 → Finance tab]) — derived from `GET /finance/contracts` + student map via `GET /students`+`GET /enrollments` (client join, bounded, disclosed cap)
- **Refactor** `StudentDetail` Finance section into **Finance tab** (per-enrollment contract strip: balance/Due · [Pay] [Refund] → InvoiceDetail) — lazy-load with `getContractByEnrollment(enrollment_id)` (already in `client.ts` 422) — eliminates disconnected finance

### E. Backend/API work required

**None for V1.** P1: `GET /finance/contracts?student_id=` or `/finance/accounts` server roll-up to replace client join (BACKEND_REQUIRED for scale, not for launch).

### F. Depends on missing functionality?

Depends on **MISSING server Student Accounts endpoint** — but V1 proposes honest client join (same pattern as every map in the codebase). Not a blocker for pilot volumes.

### G. Realistic before 5 Sept?

**YES — 1.5–2 days** (roll-up is new view but purely presentational; InvoiceDetail already correct).

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | Contracts/Invoices/InvoiceDetail (pay/refund/receipt + idempotency, recording-only, 409/422 surfacing) |
| **PROPOSED** | `/finance/accounts` Student Accounts roll-up + Finance tab in Student 360 (per-enrollment contract strip, lazy) |
| **MISSING** | Server `GET /finance/contracts?student_id=` / `/finance/accounts` aggregation (P1, client join is V1) |
| **RISK** | Medium — roll-up client join O(contracts × enrollments) beyond pilot; mitigate with `limit` + "Only first N scanned" disclosure |
| **DEPENDENCY** | `GET /finance/contracts` + `GET /finance/enrollments/{id}/contract` + `GET /students`/`GET /enrollments?student_id=` + `POST /finance/invoices/{id}/payments` — all exist |
| **RECOMMENDED ACTION** | Build Student Accounts roll-up as derived view (D11–D12) — no migration; wire Finance tab `getContractByEnrollment` lazy; keep `InvoiceDetail` payment guard amount ≤ balance |

## P0-07 — Student 360

### A. Backend support?

**YES — deepest workspace, fully fed by existing endpoints.**

- `GET /students/{id}` (students.view) — identity (code, Latin/Arabic, gender, birth_date, phone, guardian, status)
- `GET /enrollments?student_id=` (enrollments.view) + lifecycle: `POST /enrollments/{id}/activate|pause|resume|promote|withdraw|fail|complete|cancel` (enrollments.update) + `POST /enrollments/{id}/assign-group|transfer-group`
- `GET /enrollments/{id}/attendance` (attendance.view) per enrollment
- `GET /assessments?student_id=` (assessment.view) via `ListAssessmentsByStudent` + `GET /assessments/{id}` → results `find(res.student_id == studentId)` (as `StudentDetail.tsx` 657 does)
- `GET /curricula|/levels|/book-packages|/book-products|/book-source-books?include_inactive=true` for academic context + `GET /groups` for `groupMap` (already in `StudentDetail.tsx` 116 — `GET /groups?limit=100`)

All verified: `students.py` + `enrollments.py` 267 + `attendance.py` 266 + `assessment.py` 249 + `books.py` 159 + `curricula.py` 143 + `levels.py` 141.

### B. Existing endpoints

All reads above + all enrollment lifecycle writes. V2 F-05 depends on zero new reads — it only **re-batches** the same 8 fetches behind tabs.

### C. Existing frontend screens

`StudentDetail.tsx` (704 lines) — **monolithic EXISTING workspace** that already implements every data strip V2 describes, but as a single page with 8 parallel fetches on mount. Identity card, 4 KPI chips, per-enrollment table with Assign/Transfer picker + lifecycle actions, per-enrollment attendance blocks, assessments table (via `?student_id=`), certificates table (client-filtered `GET /certificates`). **Correct but expensive.**

### D. Frontend refactor required

- **Tab layout** `/students/:id?tab=enrollments|finance|attendance|assessments` — first tab eager, rest lazy (on click) — eliminates 8-fetch fan-out; state in URL (P-10 deep links)
- **Drawers replace `window.confirm/prompt`**: enrollment lifecycle (11-state vocabulary PENDING/WAITING_PLACEMENT/…/ACTIVE/PAUSED/CANCELLED/WITHDRAWN/FAILED/COMPLETED, ADR-029 §7.4) opens drawer (title, consequence, reason textarea where `cancel/withdraw/fail` require it, Confirm → POST, toast, refresh). Single `useDrawerConfirm()` hook.
- **Group picker stays inline but scoped inside Enrollments tab** (same `groupMap` join, same validation)
- Identity card + KPI strip kept; "Names unavailable" tiny note when a map failed (already the pattern)

### E. Backend/API work required

**None for V1.** Tab lazy-loading is purely presentational. P1 polish adds nothing.

### F. Depends on missing functionality?

KPI strip "Groups" count depends on **MISSING** `GET /enrollments?group_id=` (client scan fallback honest). Assessments result lookup `results.find(student_id == id)` depends on assessment DTO shape — **EXISTS**. No blocker.

### G. Realistic before 5 Sept?

**YES — 2–2.5 days** (largest refactor by line impact, but zero backend risk; parallel with wizard).

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | Monolithic 704-line workspace (identity + enrollments + attendance + assessments + certificates, all gated, all joins honest) |
| **PROPOSED** | Tab layout (lazy, deep-linkable) + drawers replace prompts + Finance strip split into Finance tab |
| **MISSING** | Nothing blocks V1; drawer primitive itself (P0 system polish D14, ~1 file) |
| **RISK** | Medium — 8 fetches re-batched behind tabs; regression risk in lifecycle guards (11 states, 19 transitions) — guard with `Lifecycle.test.tsx`-style tests |
| **DEPENDENCY** | All reads + lifecycle writes listed in A — all exist; `groupMap` via `GET /groups?limit=100` — exists |
| **RECOMMENDED ACTION** | Refactor `StudentDetail.tsx` into tabbed layout (D6–D8, with wizard) — keep every DTO; introduce `useDrawerConfirm` + per-tab `useEffect` lazy load; do not create new assessment data shape |

---

## P0-08 — Academic Catalog / Package-first Books

### A. Backend support?

**YES — P0 catalog is fully fed; P1 package depth is fully fed for V1.**

- `GET /subjects` · `GET /programs` — curricula/levels/books anchoring
- `GET /curricula` · `GET /levels` — levels are curriculum-scoped (curriculum_id)
- `GET /book-source-books?include_inactive=true` (books.manage gate, Q-B2 ISBN excluded, title + publisher_ref Q-B1) · `GET /book-products` (BookProductVersion — list + by version, `book_products` 286) · `GET /book-packages` (BookPackageVersion, 432) — all verified `books.py` 159–538. Package items pin `product_version_id` (historical preservation, Q12).
- `GET /scopes` (units) already exists for P1 Package→Units wiring.

**Gap for V2 F-10 Package→Units→Lessons→Assessments depth:** Units/Assessments are not yet linked server-side to Package — but **P0 stop is Package → Books** (which *is* linked via `package.items[] {product_entity_id, product_version_id}`).

### B. Existing endpoints

`GET /subjects` · `GET /programs` · `GET /curricula` · `GET /levels` · `GET /scopes` · `GET /book-source-books` + `POST/PUT /book-source-books/{id}` + `POST .../activate|deactivate` · `GET /book-products` + by version · `GET /book-packages` + by version + retire — all gated + tenant-scoped.

### C. Existing frontend screens

`AcademicCatalog.tsx` (364 lines, **4-state in-memory state-machine** `landing→subject→program→package`, EN/FR 6 programs F&F/Beehive/Grammar Friends / Loustics/Imagine/Édito, maps for curricula/levels/packages/products/sourceBooks, package-first within program, counts honest, package detail shows MAS level + scope + Books 2–4) + `SourceBooksList.tsx` (flat list, `include_inactive=true`, activate/deactivate only) + level-scoped `/levels/:levelId/books*` and `/book-packages*` + `BookProductVersionsList`/`BookPackageVersionsList` + `ScopesList` — **P0 catalog EXISTING and correct; flat `/books` is DEPRECATED as primary nav.**

### D. Frontend refactor required

- **Route-drive** the catalog state: `/academics/catalog` (landing 2 subjects) → `/academics/catalog/EN|FR` → `/academics/catalog/program/:id` → `/academics/catalog/package/:entityId` — state in URL, history/refresh work, breadcrumbs `Catalog > Français > Imagine > …` (replaces in-memory `useState<View>`)
- Publisher: keep `title.startsWith(program)` heuristic as fallback; **use server relation when available** — already the V2 note
- **Demote** `/books` flat list: reachable only via "Manage source books" link inside Academics (not in main nav) — nav change only
- Package detail: keep Books 2–4 table; add placeholder `Units → Lessons → Assessments` section as **P1 wireframe reserve** (not V1)

### E. Backend/API work required

**None for V1 P0.** P1 Package→Units wiring depends on `GET /scopes` already existing (no new relation needed for V1); P2 advanced KB (versioned effective dating) is out of scope.

### F. Depends on missing functionality?

Units/Assessments under Package depend on **MISSING server Package→Units relation** — but **P0 stop is Package → Books, which EXISTS** via `package.items[]`. Not a P0 blocker; V2 explicitly marks Units→Lessons→Assessments as P1 reserve.

### G. Realistic before 5 Sept?

**YES — 1–1.5 days** (routing + breadcrumbs + nav demotion; no new data fetch).

| Field | Value |
|-------|-------|
| **STATUS** | **FRONTEND_REFACTOR** |
| **EXISTING** | In-memory catalog + package-first within program + source books flat list + level-scoped product/package + scopes |
| **PROPOSED** | Route-driven deep links + breadcrumbs + publisher fallback + flat `/books` demoted to admin |
| **MISSING** | Package→Units server link (P1, not a P0 blocker); advanced KB versioned content (P2) |
| **RISK** | Low — catalog already uses existing DTOs; route-drive is pure URL state |
| **DEPENDENCY** | `GET /subjects|/programs|/curricula|/levels|/scopes|/book-source-books|/book-products|/book-packages` — all exist; `package.items[]` links books |
| **RECOMMENDED ACTION** | Route-drive `AcademicCatalog.tsx` (D13) — no migration, no new DTO; hide `/books` from `NAV_SECTIONS`, keep route for admin |

## Summary

### Counts (P0 only — 8 areas)

| Verdict | Count | Areas |
|---------|-------|-------|
| **READY** | **1** | P0-05 Attendance (workspace ships as-is; entry wiring only) |
| **FRONTEND_REFACTOR** | **7** | P0-01 Students · P0-02 Registration (wizard) · P0-03 Groups (tabs+timetable) · P0-04 Schedule (NEW weekly+group) · P0-06 Finance (roll-up) · P0-07 Student 360 (tabs+drawers) · P0-08 Catalog (route-driven) |
| **BACKEND_REQUIRED** | **0** | — (all P0 survive on honest client fallsbacks; server filters are P1) |
| **BLOCKED** | **0** | — |

Gate 2 finds **no P0 blocker that requires a migration or new permission**. Every workflow survives on contracts already in `api/client.ts` + `main.py` (32 routers). Gaps (server `?q=`, `?group_id=`, `?from=&to=`, bulk attendance, `/finance/accounts`) have honest client caps and are **P1**.

### Launch recommendation for 5 September 2026

**RECOMMENDED: GO — with staged risk and honest caps.**

A smaller honest ERP that ships on time is worth more than a beautiful incomplete one. The 8 P0 areas are **7 × frontend refactor + 1 × ready** — no migration, no new permission, no frozen-BC violation — so the implementation boundary (§29) is respected end-to-end.

#### Risk-ordered staging (per §29 — D1→D15)

- **D1–D2:** `AppShell` 8-zone nav + Dashboard pulse + Reception polish (chrome only, zero risk)
- **D3–D5:** Schedule `/schedule` weekly + Group timetable — **tightest P0; prioritize here** (new screen, CSS grid, client week filter with disclosed cap)
- **D6–D8:** Student 360 tabs/drawers + Registration wizard (zero backend risk; largest refactor)
- **D9–D10:** Groups tabs/roster + Attendance entries from Schedule/Group/Student (entry wiring, 1 day)
- **D11–D12:** Finance `/finance/accounts` roll-up + Invoice polish (derived view)
- **D13:** Catalog route-driven + package-first (1 day, low risk)
- **D14:** Drawer/Dialog/Toast/Skeleton, keyboard search, responsive card lists, Arabic RTL inputs
- **D15:** Buffer + `pilot:eval` + manual pass Reception→Student→Group→Schedule→Attendance→Finance on seeded tenant (`seed_demo_data.py`)

#### Two conditions to keep GO honest

1. **Disclose every client cap in the UI** (as `StudentsList` and `ReceptionToday` already do): "Only first N scanned — refine to see more" / "Showing first 100 scheduled lessons" / "Search scans loaded groups". Never pretend server aggregation exists.
2. **Do not implement any P1 that requires backend.** Server `?q=`, `?group_id=`, `?from=&to=`, bulk attendance, and Student Accounts aggregation stay **client-side for V1** — upgrade to server filters post-launch (BACK END_REQUIRED for scale, not for launch).

#### Descope line (non-negotiable for GO)

P1 (Academic Catalog depth Package→Units→Lessons, Student Progress timeline, canned Reports, teacher assignments) and P2 (MAS import, advanced KB, analytics, automation, installments/dunning) **must not enter** `feat/frontend-ux-01` before 5 Sept. Any scope creep reintroduces BLOCKED.

#### Acceptance gate (4 Sept — same as V2 §28)

1. Receptionist with one walkthrough completes Student → Enroll to group/package → Contract → Payment → remaining balance from Student 360 in <4 min.
2. Teacher opens Schedule → finds today's class → opens lesson → records attendance.
3. Academic Coordinator opens Catalog → finds program's packages → verifies books per level.
4. All gated by existing permissions (no 403 surprises), honest empties (no raw UUID as primary), no `window.prompt` remains.

**No Figma, no code, no migration performed by this gate.** `verification/EDUNOVA_UX_V2_GATE2_REPORT.md` is the deliverable and the next act is Figma F-01..F-10 (P0) → implementation in §29 order. READ-ONLY — STOP.

---

*Gate 2 completed 21 August 2026. 8/8 P0 feasible with honest client caps; 0 blocked. Next act: Figma F-01..F-10 + D1→D15 implementation per V2 §29. No files beyond this report modified.*
