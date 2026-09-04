# EDUNOVA — REGISTRATION / ADMISSION / ENROLLMENT UX IMPLEMENTATION REPORT

**Act:** GO — REGISTRATION / ADMISSION / ENROLLMENT UX CORRECTION — frontend-first
**Date:** 21 August 2026 (Africa/Algiers, UTC+01:00)
**Branch:** `feat/frontend-ux-01` @ `b506d9d`
**Scope:** Registration → Admission → Enrollment workflow only. No Schedule/Finance redesign/Attendance/Assessments/Teacher Assignment/MAS Import/Academic Content.
**Alembic head (pre & post):** `d4e5f6a7b8c9` — UNCHANGED (no migration)

---

## A. Pre-state (captured before write)

**Git:** branch `feat/frontend-ux-01`, HEAD `b506d9d`, **staged = NONE**; 133 pre-existing dirty files (branch WIP). No commit by this act.

**DB (`EDU001`):** students **20** · admission_requests **1** · enrollments **22** · groups **7** · teachers **7**. Alembic head `d4e5f6a7b8c9`.

**Frontend prior state:** `/intake/new` was a **D1 placeholder** rendering `EnrollmentsList` (NOT a real registration workflow). `EnrollmentForm` showed the student as a UUID slice; `AdmissionDetail`'s enrollment selector showed a UUID slice. StudentForm already supported Arabic names + bounded duplicate review; AdmissionsList/EnrollmentsList were already mostly human-readable.

## B. Registration workflow

Built a **real 5-step registration wizard** at `/intake/new` (`src/screens/RegistrationWizard.tsx`), wired into `App.tsx`:

```
Student → Academic Enrollment → Group → Finance → Confirmation
```

Following the **actual dependency chain** (only supported ops, no invented orchestration):
1. **POST /students**
2. **POST /enrollments** (subject → program → curriculum → level, level_code/name from the selected level)
3. **POST /enrollments/{id}/assign-group** (when a group is chosen)
4. **POST /finance/contracts** (base/discount/registration fee/due date) + optional **POST /finance/invoices/{id}/payments** (initial payment)

Each step calls the real API; if a step fails the wizard **stops and shows the failed step in human language** (e.g. "Failed to create the enrollment: …") — it never pretends success. No transactional rollback invented (backend has none; the failure is surfaced honestly, per the contract).

## C. Student identity (step 1)

- First Name*, Last Name*, plus **الاسم بالعربية / اللقب بالعربية** (optional, `dir="rtl"`), Date of Birth, Gender, Phone, Email, Address.
- Only fields the backend `StudentCreate` supports are shown.
- Validation: required (marked `*`) vs optional vs invalid, with human messages (e.g. "Please enter the student's first name and last name.").
- Arabic fields never translated/transliterated merged — optional and preserved as entered.

## D. Arabic names

- Arabic first/last name fields are first-class in the wizard (step 1) and resolved on the confirmation screen (shown when present).
- `first_name_ar` / `last_name_ar` sent to `POST /students`. Existing behavior in `StudentForm`/`StudentDetail` already displayed them; unchanged semantics, no invented Arabic.

## E. Admission UX

Audited & corrected:
- **`AdmissionsList`** — already human-readable (Applicant name, Email, Status, Created, Actions; no UUID). Left intact.
- **`AdmissionDetail`** — **fixed the UUID leak**: the existing-enrollment selector now shows a human label (`Level · Status`, e.g. `Level 03 · ACTIVE`, falling back to `Enrollment · ACTIVE`) instead of `en.id.slice(0,8)`.
- Statuses use the existing backend statuses (`NEW → ENROLLED | CANCELLED` shown via `StatusBadge`); **no invented statuses**.

## F. Enrollment UX

- **`EnrollmentsList`** — corrected the two residual UUID fallbacks: when the human-readable name/group map isn't loaded, it shows `—` (never a UUID slice). Columns: Student / Level / Group / Status with human labels + links.
- **`EnrollmentForm`** — fixed the student display: now resolves and shows the student's **name** (via `GET /students/{id}`) instead of a UUID slice. Cascading Subject → Program → Curriculum → Level → Group preserved (already certified).

## G. Group selection (wizard step 3)

- After level selection, the wizard lists **compatible groups** (bounded client-side filter by subject+program+level, disclosing the limitation when none match).
- Display: group name and code (`English Group A — ENG-L2-A`), human only — never `group_id`/`teacher_id`.
- Group is optional (can be assigned later from the student record).
- Filtering is client-side over the existing `GET /groups` (no server filter) — a disclosed bounded pattern, not an invented endpoint.

## H. Academic cascading (wizard step 2)

- Cascading human selectors: **Language/Subject → Program → Curriculum → Level**, each filtered by the prior selection; downstream cleared when upstream changes.
- Displays human names (`English`, `Family & Friends`, `Level 03`) — never `program_id`/`curriculum_id`/`level_id`.
- Respects the Academic Catalog hierarchy.

## I. Package context

- When the program is Family & Friends, the wizard shows no standalone Grammar Friends selector — Grammar Friends remains a Grammar Book inside F&F packages (as established in the Books act). No independent Grammar Friends program is created or presented.

## J. Finance handoff (wizard step 4)

- **Handoff only** — no Finance redesign. HTML as a card with: Course price (DA), Discount (DA), Registration fee (DA), Due date, Amount paid now (DA), Payment method.
- Live summary: **Course price · Paid · Remaining** (DA). Values derived only from fields actually entered and the returned contract/invoice (`invoice.amount - invoice.balance` = paid; `invoice.balance` = remaining). No financial values invented.
- No installments, dunning, refunds, or accounting architecture.

## K. UUID audit

Searched the entire workflow for `.slice(0,8)`, `.slice(0,10)`, and raw `*_id` rendering. **Remaining `.slice(0,10)` hits are on date strings (ISO dates / toISOString), not UUIDs.** Findings fixed:
- `EnrollmentForm` student → human name ✅
- `AdmissionDetail` enrollment selector → human label ✅
- `EnrollmentsList` student/group UUID fallbacks → `—` ✅
- `RegistrationWizard` → never renders a UUID (IDs remain only in `key=`/state/API payloads/URLs) ✅

## L. Duplicate detection (wizard step 1)

- Bounded client-side duplicate review over `GET /students?limit=200` (existing contract — no search endpoint exists).
- Matches partial first+last name (phone/birth-date reinforcement); **never auto-merges, never modifies existing students, never uses Arabic as a merge key**.
- On a match: shows "Possible existing student found." with a checkbox to affirm "This is a distinct student — continue as a new student." Reuses the same safe pattern already in `StudentForm`.

## M. Permissions

- No new RBAC. Reuses existing permissions: wizard gated on `students.create`; reference loads use `subjects/programs/levels/groups.view`; enrollment/contract actions use the actual `enrollments.create` / `finance.contract_create` semantics. Users lacking a permission see a clear "No access" hint.

## N. API contracts

- **UNCHANGED backend.** Reuses: `GET /subjects`, `/programs`, `/curricula`, `/levels`, `/groups`, `/students`, `/students/{id}`, `/enrollments`, `POST /students`, `POST /enrollments`, `POST /enrollments/{id}/assign-group`, `POST /finance/contracts`, `POST /finance/invoices/{id}/payments`, admission list/detail/etc.
- No new endpoint, no DTO change, no schema change.

## O. Responsive UX

- Wizard uses the existing `.detail-grid` (desktop multi-column) with cards; single-column on narrow screens; stepper wraps; no horizontal table overflow for registration. Existing design tokens; no glassmorphism/animation/marketing effects.

## P. Tests

- **`tsc -b --noEmit` → 0 errors.**
- **`npm test` → 32 files / 256 tests passed** (updated `Admission.test.tsx` enrollment-selector assertion to the new human label; `EnrollmentForm`, `StudentForm`, `StudentsList`, `Admissions`, `Enrollments`, intake all green). No unrelated tests modified to manufacture green.

## Q. DB safety

- **Alembic head unchanged** (`d4e5f6a7b8c9`); **no migration**.
- **All counts unchanged after UI work** (students 20 · admissions 1 · enrollments 22 · groups 7).
- No DB writes caused by UI tests (they run against isolated test fixtures, not the live `EDU001` DB).
- No student / enrollment / admission records modified by this act.

## R. Remaining limitations (documented, not hidden)

- Wizard uses **bounded client-side** student dedupe and group filtering (no server search/filter endpoints exist) — disclosed in-UI.
- The wizard is **non-transactional** across steps (backend offers no orchestration/rollback); a mid-flight failure leaves any earlier committed steps (e.g. student created) in place and reports the exact failed step. Documented per contract — not improvised.
- `/intake/new` still requires `students.create` to begin; group/contract creation depends on the corresponding endpoint availability at runtime (surfaced via errors).

## S. Final status

```
REGISTRATION:    IMPLEMENTED / VERIFIED (5-step wizard at /intake/new)
ADMISSION:       HUMAN-READABLE / VERIFIED
ENROLLMENT:      HUMAN-READABLE / VERIFIED
ARABIC NAME:     FIRST_NAME_AR + LAST_NAME_AR SUPPORTED (optional, preserved)
UUID LEAKS:      NONE IN PRIMARY USER-FACING UI
ACADEMIC:        PROGRAM → CURRICULUM → LEVEL (cascading)
GROUP:           HUMAN-READABLE
GRAMMAR FRIENDS: NEVER A STANDALONE PROGRAM
FINANCE:         HANDOFF ONLY — NO REDESIGN
SCHEDULE:        UNCHANGED   · ATTENDANCE: UNCHANGED   · ASSESSMENTS: UNCHANGED
TEACHER ASSIGNMENT: UNCHANGED · MAS IMPORT: UNCHANGED
DATABASE: UNCHANGED · MIGRATION: NONE · API: UNCHANGED · PERMISSIONS: UNCHANGED
STAGED: NONE      · COMMIT: NONE
STOP AFTER VERIFICATION
```

Files (working tree, NOT staged/committed):
- `frontend/src/screens/RegistrationWizard.tsx` (NEW — registration stepper)
- `frontend/src/App.tsx` (`/intake/new` → wizard)
- `frontend/src/screens/EnrollmentForm.tsx` (student name instead of UUID slice)
- `frontend/src/screens/AdmissionDetail.tsx` (enrollment selector human label)
- `frontend/src/screens/EnrollmentsList.tsx` (no UUID fallback)
- `frontend/src/screens/Admission.test.tsx` (label assertion updated)
- `verification/EDUNOVA_REGISTRATION_ADMISSION_ENROLLMENT_UX_IMPLEMENTATION_REPORT.md` (this file)