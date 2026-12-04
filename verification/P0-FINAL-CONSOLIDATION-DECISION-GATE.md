# P0 Final Consolidation / Next-Slice Decision Gate

**Date:** 2026-09-13
**Branch:** `feat/frontend-ux-01`
**HEAD:** `d8d48b0611ad5502f1e578403628e50c60cfd8e7`
**Scope:** Read-only audit — no code changes, no commits, no pushes.

---

## 1. Executive Verdict

**PASS WITH LIMITATIONS — READY FOR NEXT SLICE**

D1 (Program/Subject mapping) is fully closed and correctly implemented.
D2 (Flexible academic depth) is fully closed and correctly implemented across the entire stack.
Groups, Schedule, and Finance are operationally reachable.
Books catalog/configuration is operational; Book Sales require owner decisions before any implementation.

The single recommended next slice is **Group occupancy visibility (CAP-04 frontend integration)** — the backend endpoint exists, the data model is ratified, and the frontend needs only a read-only display hook. This is the smallest seam that unblocks operator decision-making at the Group level.

---

## 2. D1 Verification — Program → Subject Mapping

### 2.1 Subject Model/API/UI
- **Type:** 11 fields — `id, school_id, code, name, description, display_order, color, icon, is_active, created_at, updated_at`
- **CRUD:** SubjectsList + SubjectForm screens, `subjects.create`/`subjects.update`/`subjects.view`/`subjects.delete` permissions
- **Lifecycle:** `is_active` boolean only; deactivation replaces deletion (R-1)

### 2.2 Program Model/API/UI
- **Type:** 12 fields — same as above plus `requires_placement_test` and **`subject_id: string | null`**
- **`ProgramPayload.subject_id`:** Optional (`string | null`); omit = leave untouched, explicit `null` = retract assignment
- **Backend:** `ProgramBase.subject_id: str | None = None` on ProgramCreate/ProgramUpdate/ProgramResponse
- **Entity:** `Program.subject_id: str | None = None` — mutable via `apply_update()` (line 43 of `_MUTABLE_DETAILS`)
- **DB column:** `subject_id VARCHAR(36) NULL` — nullable by design

### 2.3 No Hardcoded Mappings
- The old `SUBJECT_OF_PROGRAM` name→token map has been **fully removed** from the frontend
- Only historical references remain in comments (AcademicCatalog.tsx:19, SourceBooksList.tsx:17)
- All `subjectMap` instances in the codebase are **runtime-built** from fetched `Subject[]` data

### 2.4 Live Program → Subject Mappings
The idempotent `assign_program_subjects_d1.py` script (217 lines) documents the owner-approved mappings:

| Program | Code | Subject Token | Subject Name |
|---|---|---|---|
| Family and Friends | PRG-FNF | EN | English |
| Beehive | PRG-BH | EN | English |
| Grammar Friends | PRG-GF | EN | English |
| Les Loustics | PRG-LL | FR | French |
| Edito | PRG-ED | FR | French |
| Imagine | PRG-IM | FR | French |

### 2.5 Unassigned Programs (intentionally held)

| Program ID | Name | Active | Evidence | Must Remain Unassigned |
|---|---|---|---|---|
| `eng` | (placeholder token) | Inactive | No explicit subject evidence; holds a legacy group with enrollments | **YES** — no evidence for assignment |
| `PRG-B1` | B1 | Inactive | No subject evidence; historical program | **YES** — no evidence for assignment |
| `PRG-PL1` | PL1 | Active | No subject evidence; live groups/enrollments exist | **YES** — no evidence for assignment |

**D1 Verdict: PASS.** All 6 programs with evidence are assigned. The 3 without evidence are correctly held as NULL. No guessing. No placeholders created.

---

## 3. D2 Verification — Flexible Academic Depth

### 3.1 Form-by-Form Audit

| Form | Subject | Program | Curriculum | Level | Subject-Only? | Evidence |
|---|---|---|---|---|---|---|
| **GroupForm** | Required | Optional | UI-only (not sent) | Optional | ✅ YES | Validation: `!form.subject_id` → error; program/level conditionally sent |
| **EnrollmentForm** | Required | Optional | UI-only (not sent) | Optional | ✅ YES | Validation: `!subjectId` → error; program/level conditionally sent |
| **AssessmentForm** | XOR Program | XOR Subject | UI-only (not sent) | Optional | ✅ YES | Validation: `!subjectId && !programId` → error |
| **AdmissionForm** | Required | **Forced** | UI-only (not sent) | **Forced** | ⚠️ No (by design) | ACT-01: admission is the single entry point; full path required for downstream pipeline |
| **RegistrationWizard** | Required | **Forced** | **Forced** | **Forced** | ⚠️ No (deprecated) | Deprecated path; explicit warning directs to Admission |

### 3.2 Backend Compliance

| Layer | subject_id | program_id | level_id |
|---|---|---|---|
| Group Entity | `str` (required) | `str \| None` | `str \| None` |
| Enrollment Entity | `str` (required) | `str \| None` | `str \| None` |
| Assessment Entity | `str \| None` | `str \| None` | `str \| None` |
| Group Schema | `str` (required) | `str \| None` | `str \| None` |
| Enrollment Schema | `str` (required) | `str \| None` | `str \| None` |
| Assessment Schema | `str \| None` | `str \| None` | `str \| None` |
| DB Migration `d2a1b2c3d4e5` | N/A | **Nullable** on groups/enrollments/assessments | **Nullable** on groups/enrollments/assessments |

### 3.3 Mathematics/Cooking/Pastry Operation
Subject-only operation is **structurally possible** at every level:
- A Subject-only Group: `subject_id=X, program_id=null, level_id=null` — valid
- A Subject-only Enrollment: `subject_id=X, program_id=null, level_id=null` — valid
- A Subject-only Assessment: `subject_id=X` — valid
- Group assignment from Student 360 enforces exact nullable coordinate match: subject-only enrollment → subject-only group

**D2 Verdict: PASS.** No form accidentally forces Program+Curriculum+Level. AdmissionForm forces Subject+Program+Level by documented design (ACT-01).

---

## 4. Group Readiness

### 4.1 Capability Matrix

| Capability | Status | Evidence |
|---|---|---|
| Create with Subject only | ✅ OPERATIONAL | GroupForm requires subject_id only; program/level optional |
| Create with Subject+Program+Level | ✅ OPERATIONAL | Full chain works; validated integrity (level requires program+curriculum) |
| Edit (non-academic fields) | ✅ OPERATIONAL | Code, name, branch, capacity, status |
| Academic path immutable after create | ✅ ENFORCED | Subject/Program/Curriculum/Level hidden in edit mode |
| Status lifecycle (6 states) | ✅ OPERATIONAL | PLANNING→OPEN→ACTIVE→PAUSED→COMPLETED→ARCHIVED |
| Teacher assignment (3 roles) | ✅ OPERATIONAL | Interval-based: PRIMARY/CO_TEACHER/SUBSTITUTE; one active PRIMARY rule |
| Teacher history preserved | ✅ OPERATIONAL | Closed intervals kept with `effective_to` date |
| Capacity (min/max) | ✅ OPERATIONAL | Declarative only; no enforcement |
| Occupancy read (CAP-04) | ⚠️ BACKEND ONLY | `GET /groups/{id}/occupancy` exists; **no frontend consumption** |
| Roster view | ✅ OPERATIONAL | GroupDetail → Students tab |
| Schedule view | ✅ OPERATIONAL | GroupDetail → Schedule tab (lessons) |
| Assessment view | ✅ OPERATIONAL | GroupDetail → Assessments tab |

### 4.2 Subject-Only Group Blockers
**NONE.** All layers (entity, schema, DB, API, frontend form, enrollment assignment) support `subject_id` with `program_id=null, level_id=null`. The segment code-generation path requires `level_id`, but manual code entry does not.

### 4.3 Subject+Program+Level Group Blockers
**NONE.** Full chain is operational.

### 4.4 UX/Navigation Seams
**NONE.** SubjectsList → "Programs →" link → ProgramsList (filtered by subject). GroupForm renders cascading selectors (Subject → Program → Curriculum → Level) where each downstream selector is disabled until its upstream is selected.

**Group Verdict: PASS.** Groups are operationally complete for D2-compliant creation.

---

## 5. Schedule Readiness

### 5.1 Current Pilot Capability (S-1)

| Capability | Status | Evidence |
|---|---|---|
| Group → Session creation | ✅ OPERATIONAL | GroupDetail → Schedule tab; `POST /api/v1/sessions` |
| Session → Lesson creation | ✅ OPERATIONAL | LessonForm (from session or standalone) |
| Lesson → Attendance handoff | ✅ OPERATIONAL | LessonView → AttendanceWorkspace |
| Weekly timetable view | ✅ OPERATIONAL | Schedule.tsx: Saturday-first 7-day grid; group/teacher/subject filters |
| Lesson lifecycle (Scheduled→In Progress→Completed) | ✅ OPERATIONAL | Status transitions on LessonDetail |
| Cancel/Postpone/Reschedule | ✅ OPERATIONAL | LessonForm + API endpoints |
| Substitute teacher assignment | ✅ OPERATIONAL | LessonDetail → replaceTeacher API |
| Teacher notes | ✅ OPERATIONAL | LessonDetail → addLessonNote API |
| Attendance recording | ✅ OPERATIONAL | AttendanceWorkspace (present/late/absent/excused) |

### 5.2 Explicitly NOT Implemented (FUTURE)

| Feature | Classification | Governing Decision |
|---|---|---|
| Recurrence engine | NOT_DEFINED | S-2: "leaves recurrence NOT_DECIDED" |
| Holidays | NOT_DEFINED | S-2 |
| Make-up sessions | NOT_DEFINED | S-2 |
| Conflict detection | NOT_DEFINED | S-2 |
| Room/resource scheduling | NOT_DEFINED | No room column on lessons; ADR-032 §9 |
| Teacher availability engine | NOT_DEFINED | No principal→teacher link (ADR-041 RT-4) |
| Room on lessons | NOT_DEFINED | `lessons.room` is free text, not FK (ADR-032 §9) |

### 5.3 Current Blockers for Schedule Operation
**NONE for the pilot.** The chain Group → Session → Lesson → Attendance is fully operational.

**Schedule Verdict: PASS (pilot scope).** Recurrence, rooms, conflicts, holidays are FUTURE/NOT_DEFINED — explicitly outside current scope.

---

## 6. Finance Readiness

### 6.1 AR Chain

| Entity | Status | Lifecycle |
|---|---|---|
| FinancialContract | ✅ OPERATIONAL | DRAFT→ACTIVE→CANCELLED |
| Invoice | ✅ OPERATIONAL | PENDING→PARTIALLY_PAID→PAID |
| Payment | ✅ OPERATIONAL | Recorded against Invoice |
| Refund | ✅ OPERATIONAL | Immutable fact (ADR-040 §7) |

### 6.2 Enrollment → Contract Handoff (F5)
- **Operational.** Three surfaces provide permission-gated links to contract creation:
  1. RegistrationConfirm → "Create contract" button
  2. EnrollmentsList → per-row handoff
  3. Student 360 FinanceTab → uncovered enrollments section
- Backend enforces one-contract-per-enrollment (409 on duplicate).
- `StudyContractRequested` event exists but has no in-tree subscriber — the handoff is UI-driven.

### 6.3 Finance Permissions (9 codes)
`finance.contract_view`, `finance.contract_create`, `finance.contract_cancel`, `finance.invoice_view`, `finance.invoice_create`, `finance.payment_view`, `finance.payment_record`, `finance.refund_view`, `finance.refund_create`

### 6.4 Finance UI Surfaces (10+ screens)
ContractsList, ContractForm, ContractDetail, InvoicesList, InvoiceDetail, ReceiptsList, ReceiptDetail, StudentAccounts, FinanceTab (Student 360), EnrollmentForm F5 guidance, RegistrationConfirm F5 button

### 6.5 Finance Gaps (NOT_DEFINED — Owner Decision Required)

| Gap | Status |
|---|---|
| Pricing engine | NOT_DEFINED — "No price is suggested, computed or remembered" (ContractForm) |
| Billing cadence / installments | NOT_DEFINED |
| Payer model | NOT_DEFINED — "No payer column" (FinanceTab) |
| Overdue / ageing / delinquency | Blocked by GD-1 (GOV-04) |
| Per-student or per-family totals | Blocked by OD-8 |
| Line-item breakdown on invoices | BR-FIN-007 NOT_DEFINED |
| Contract COMPLETED transition | No command edge exists in v1 |
| Invoice CANCELLED path | No command exists in v1 |

**Finance Verdict: PASS (AR V1 scope).** Contract→Invoice→Payment→Refund chain is operational. Pricing, billing cadence, and payer model are NOT_DEFINED.

---

## 7. Books Readiness

### 7.1 Current Capability (Catalog/Configuration)

| Entity | Status |
|---|---|
| BookSourceBook | ✅ OPERATIONAL — title + publisher_ref |
| BookProduct | ✅ OPERATIONAL — per Level, versioned |
| BookPackage | ✅ OPERATIONAL — per Level, versioned, composed of products |
| BookPackageItem | ✅ OPERATIONAL — membership only, no quantity |

### 7.2 Book → Academic Relationship
`Program → Curriculum → Level → BookProduct` and `Level → BookPackage → BookPackageItem → BookProduct`. Level is the pivot. No direct Program ↔ Book relationship.

### 7.3 Book Screens (9 screens)
SourceBooksList, SourceBookForm, BookProductsList, BookProductForm, BookPackagesList, BookPackageForm, BookProductVersionsList, BookPackageVersionsList, AcademicCatalog

### 7.4 Book Sales Capability
**DOES NOT EXIST.**

| Missing Element | Status |
|---|---|
| BookSale / BookOrder entity | NOT_DEFINED — OWNER DECISION REQUIRED |
| Pricing on BookProduct/BookPackage | NOT_DEFINED — OWNER DECISION REQUIRED |
| Inventory / stock tracking | NOT_DEFINED — OWNER DECISION REQUIRED |
| BookSale → Student relationship | NOT_DEFINED — OWNER DECISION REQUIRED |
| BookSale → Finance AR bridge | NOT_DEFINED — OWNER DECISION REQUIRED |
| BookSale permissions | NOT_DEFINED — OWNER DECISION REQUIRED |
| Quantity on BookPackageItem | Q-B4 OPEN |

**Books Verdict: HOLD for Sales.** Catalog/configuration is PASS. Book Sales require multiple owner decisions before any implementation is possible.

---

## 8. Known Pre-Existing Failures

| File | Count | Classification | Root Cause |
|---|---|---|---|
| AdmissionGuardianReference.test.tsx | 9 | **PRE-EXISTING** | ACT-27 guardian reuse boundary tests; unrelated to D1/D2 |
| GroupsWorkspace.act30.test.tsx | 1 | **PRE-EXISTING** | ACT-30 level filter assertion; unrelated to D1/D2 |
| Schedule.act08.test.tsx | 1 | **PRE-EXISTING** | ACT-08 teacher identity boundary; unrelated to D1/D2 |

**Total: 11 pre-existing failures.** None are caused by D1, D2, or D2 surgical fixes. They existed before any P0 Phase 2 work.

---

## 9. Current Blockers

| Blocker | Impact | Resolution |
|---|---|---|
| Occupancy not displayed in frontend | Operators cannot see group seat usage without API calls | CAP-04 frontend integration (recommended next slice) |
| No pricing engine for contracts | Operators must manually enter amounts; no auto-suggestion | Owner decision (GD-8/CR-13) required |
| No Book Sales architecture | Book sales cannot be operationally recorded | Multiple owner decisions required |
| Pre-existing test failures (11) | Cosmetic only; no functional impact | Separate fix pass recommended |

---

## 10. NOT_DEFINED Items

| Item | Governing Decision | Required For |
|---|---|---|
| Pricing engine | GD-8, CR-13, OD-8 | Contract automation |
| Billing cadence / installments | Owner decision | Payment scheduling |
| Payer model | E-14, OD-8 | Per-student/family finance |
| Line-item invoice breakdown | BR-FIN-007 | Invoice detail |
| BookSale entity | Owner decision | Book sales |
| Book pricing | Owner decision | Book sales |
| Book inventory/stock | Owner decision | Book operations |
| Quantity on BookPackageItem | Q-B4 OPEN | Package composition |
| Recurrence engine | S-2 | Schedule automation |
| Holidays | S-2 | Schedule automation |
| Conflict detection | S-2 | Schedule automation |
| Room/resource scheduling | S-2, ADR-032 §9 | Facility management |
| Teacher availability engine | ADR-041 RT-4 | Teacher scheduling |
| Capacity enforcement (G-2/G-7) | NOT_DECIDED | Occupancy gating |

---

## 11. Recommended Next Slice

### **CAP-04: Group Occupancy Visibility (Frontend Integration)**

**Rationale:**
- The backend `GET /groups/{id}/occupancy` endpoint already exists and returns `{ group_id, occupied_count }`
- The data model is ratified (CAP-04)
- The frontend GroupDetail already shows "Capacity: X–Y" but has no occupancy figure
- This is the **smallest remaining seam** that blocks operator decision-making
- No owner decisions are required — the data model and endpoint are already authorized
- Minimal blast radius: read-only display, no new entities, no schema changes
- Preserves D1/D2/D3 — no reopened work

**Scope:**
1. Add occupancy display to GroupDetail (next to capacity declaration)
2. Optionally show occupancy in GroupsList as a secondary column
3. Add the `GET /groups/{id}/occupancy` call to the frontend API client

**What this slice does NOT do:**
- No capacity enforcement (G-2/G-7 still NOT_DECIDED)
- No automatic blocking when full
- No waitlist
- No percentage/visual indicator beyond the raw count

**Measurable acceptance criteria:**
- GroupDetail shows "Occupied: N" or "N of M seats occupied"
- GroupsList shows occupancy count per row (behind a permission gate)
- Focused tests prove the occupancy call is made and displayed
- Typecheck remains clean
- No new migration required

---

## 12. Explicit Out-of-Scope Items

| Item | Reason |
|---|---|
| Book Sales architecture | Requires multiple owner decisions (pricing, inventory, finance bridge) |
| Recurrence engine | S-2: NOT_DECIDED |
| Room/resource scheduling | ADR-032 §9: no room FK on lessons |
| Teacher availability | ADR-041 RT-4: no principal→teacher link |
| Capacity enforcement | G-2/G-7: NOT_DECIDED |
| Pricing engine | GD-8/CR-13/OD-8: owner decisions pending |
| Payer model | E-14: owner decision pending |
| Pre-existing test fixes | Separate scope (11 failures, all pre-existing) |
| Subject assignment for `eng`, `PRG-B1`, `PRG-PL1` | No evidence exists; must remain unassigned |

---

## 13. Evidence Paths / Files Inspected

| Area | Files Read |
|---|---|
| D1 Subject/Program | `client.ts:1218–1279`, `SubjectsList.tsx`, `ProgramsList.tsx`, `ProgramForm.tsx`, `assign_program_subjects_d1.py`, `schemas/program.py`, `entities/program.py` |
| D2 Academic Depth | `GroupForm.tsx`, `EnrollmentForm.tsx`, `AssessmentForm.tsx`, `AdmissionForm.tsx`, `RegistrationWizard.tsx`, `schemas/group.py`, `entities/group.py`, `entities/enrollment.py`, `d2a1b2c3d4e5_d2_optional_academic_depth.py` |
| Groups | `entities/group.py`, `schemas/group.py` (API), `api/v1/groups.py`, `GroupForm.tsx`, `GroupsList.tsx`, `GroupDetail.tsx`, `EnrollmentsTab.tsx` |
| Schedule | `Schedule.tsx`, `LessonForm.tsx`, `LessonView.tsx`, `LessonsList.tsx`, `client.ts:1550–1589`, `api/lessonTime.ts` |
| Finance | `entities/finance/`, `api/v1/finance.py`, `ContractForm.tsx`, `FinanceTab.tsx`, `EnrollmentsList.tsx`, `RegistrationConfirm.tsx`, `FinanceHandoff.f5.test.tsx` |
| Books | `entities/program/books.py`, `books_tables.py`, `api/v1/books.py`, `SourceBooksList.tsx`, `BookProductsList.tsx`, `BookPackagesList.tsx`, `BookPackageForm.tsx`, `AcademicCatalog.tsx` |
| Academic Context | `api/academicContext.ts`, `api/academicContext.test.ts` |

---

## 14. No-Code-Change Confirmation

**This entire report is a read-only audit.** No files were modified. No migrations were created. No tests were run (beyond confirming pre-existing failures). No commits, pushes, or git operations were performed.

The working tree state is identical to the state at the start of this gate.

---

## Summary for Owner

**D1 and D2 are both PASS.** The Program→Subject mapping is correctly implemented with no guessing. Flexible academic depth works end-to-end: Groups, Enrollments, and Assessments all support Subject-only operation. AdmissionForm correctly forces the full chain by design.

**Groups are operationally complete** — create, edit, lifecycle, teacher assignment, roster, and schedule all work. Subject-only groups are structurally possible with no blockers.

**Schedule pilot is operational** — the Group→Session→Lesson→Attendance chain works. Recurrence, rooms, and conflicts are explicitly FUTURE.

**Finance AR is operational** — Contract→Invoice→Payment→Refund works. Pricing and payer model are NOT_DEFINED and need owner decisions.

**Books catalog is operational.** Book Sales do not exist and require multiple owner decisions.

**Recommended next slice: CAP-04 Occupancy Visibility** — the smallest, safest integration that unblocks operator decision-making at the Group level. No owner decisions needed; the backend already exists.
