# EDUNOVA — MAS FNF HISTORICAL REFERENCE POLICY (RATIFICATION)

**Act type:** GOVERNANCE-ONLY (ratification of a legacy-reference policy)
**Act ID:** EDUNOVA_MAS_FNF_HISTORICAL_REFERENCE_POLICY_RATIFICATION
**Date:** 2026-08-20
**Status:** RATIFIED — policy only; no implementation

---

## 1. Authorizations (explicit)

| Authorization | Value |
|---|---|
| Implementation Authorized | **NO** |
| Migration Authorized | **NO** |
| Database update Authorized | **NO** |
| API / frontend changes | **NO** |
| Historical data rewrite | **NO** |
| FNF re-parenting execution | **NOT AUTHORIZED BY THIS ACT** |

The only artifact produced by this act is the ratification of the policy below.
No code, migration, seed, API, frontend, or database change is performed.

---

## 2. Decision

**RATIFY** a legacy-reference policy for the existing FNF hierarchy.

1. The existing FNF Curriculum may be associated with the ratified
   Family and Friends Program.

2. The existing FNF Curriculum must NOT be duplicated.

3. The existing `eng` Program remains a distinct Program.
   Do NOT merge `eng` with Family and Friends.

4. The three existing historical records anchored to:
   `eng → FNF → L1`
   MUST NOT be rewritten, re-anchored, deleted, recreated, or merged.

5. The historical records are treated as **LEGACY REFERENCES**.

6. The Program → Curriculum → Level consistency invariant applies
   normally to **NEW** operational records.

7. Historical records that predate the FNF ownership correction are
   preserved even if their historical owner relationship differs from
   the current canonical ownership.

8. No automatic transformation of historical:
   - Enrollment
   - Group
   - Student
   - Attendance
   - Lesson
   - Assessment
   records.

9. No new legacy exception mechanism should be implemented by this
   governance act. The implementation agent must design the smallest
   safe technical mechanism later and STOP if it requires another
   governance decision.

10. Historical identifiers and Group codes remain unchanged.

11. No Government Grade inference.

12. No Educational Segment inference.

13. No MAS Import.

14. No Dry Run #2.

15. No Academic Content KB implementation.

16. No Teacher Assignment changes.

17. No Books, Finance, Attendance, Assessment or Lesson changes.

---

## 3. Scope Exclusions (restated)

- No Government Grade inference.
- No Educational Segment inference.
- No MAS Import.
- No Dry Run #2.
- No Academic Content KB implementation.
- No Teacher Assignment changes.
- No Books, Finance, Attendance, Assessment or Lesson changes.

---

## 4. Read-Only Pre-State (captured, not modified)

| Item | Value |
|---|---|
| Git repo | `C:\Users\abdos\OneDrive\Desktop\EduNova\edunova-erp` |
| Branch | `feat/frontend-ux-01` |
| HEAD | `b506d9d0ab37460da4a2221a9a9ec3d4d6631019` |
| Staged files | none |
| Dirty paths | 170 (pre-existing, uncommitted; untouched by this act) |
| Alembic revision / head | `q1b2c3d4e5f6` (single head) |
| PostgreSQL | `localhost:5433/edunova` (dev) — 53 tables |

Key PostgreSQL counts: students 20, admission_requests 1, subjects 3, programs 8,
curricula 8, levels 12, enrollments 22, groups 7, teachers 7,
teacher_subject_capability 0, group_teacher_assignment 0, lessons 9,
learning_sessions 3, attendance_records 16, assessments 2, assessment_results 4,
book_source_books 0, book_products 0, book_packages 0, financial_contracts 1,
invoices 1, payments 0, refunds 0, identifier_sequences 0.

### FNF historical references (verified, read-only)

| Object | ID | Anchor |
|---|---|---|
| FNF Curriculum | `72e52f35-b6ab-411f-8790-d4c663d9acda` (code `FNF`, name "Family and Friends") | owner program `eng` `b5c46d6f-2185-40a2-86a8-fd09b83c0b8c` |
| Level L1 | `14142fe4-a45e-4488-a04e-5b57038814a0` | curriculum `FNF` `72e52f35…` |
| Group G-ENG1 | `37b910e3-e95f-442b-a565-87421c64ddea` | program `eng`, level `14142fe4…` |
| Enrollment (1) | `1fb5b259-1927-4c71-9690-57a3d5f88979` | group `G-ENG1` |
| Enrollment (2) | `9e3a8b63-60f3-402b-acd0-c429b0824819` | group `G-ENG1` |

Target owner: **Family and Friends** program `0e219b47-f946-4b9d-81a7-0cc6984a121e`
(exists; currently has no curriculum/levels of its own).

Three historical records (`G-ENG1` + 2 enrollments) are anchored `eng → FNF → L1`
and are confirmed as LEGACY REFERENCES under this policy.

---

## 5. Ratification

This policy is **RATIFIED**. It describes exclusively how the historical
`eng → FNF → L1` references must be treated when — and only when — a future,
separately-authorized implementation act moves the FNF Curriculum to the
Family and Friends Program. It authorizes no action on its own.

No new legacy-exception mechanism is introduced by this act. Any future
implementation must use the smallest safe technical mechanism and must STOP
if it requires another governance decision.

---

## 6. STOP

This governance act concludes with ratification. No implementation, migration,
seed, database update, API, frontend, or commit follows.
