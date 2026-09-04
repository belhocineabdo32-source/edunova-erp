# VERIFICATION REPORT — REGISTRATION UX-01 — D1 SUBJECT RATIFICATION

**Date:** 2026-08-19
**Mode:** Governance verification only. **No implementation occurred.**
**Git baseline:** branch `feat/frontend-ux-01`, HEAD `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`

This report verifies `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md` against the current repository state and the Registration UX-01 Design Proposal.

## 1. Owner approval is the basis

The ratification records the project owner's explicit approval of the single implementation dependency identified by the Registration UX-01 Design Proposal: `admission_requests.subject_id` (there listed as D1). It is a governance act only; the Registration UX-01 proposal remains **PROPOSED — NOT AUTHORIZED**.

## 2. D1 is the ONLY newly ratified decision (verified)

- The ratified field is exactly **`admission_requests.subject_id`**.
- Verified neither existing nor proposed anywhere else: a read-only schema check of the live `admission_requests` table confirms it currently has **no `subject_id` column** (columns: `id, tenant_id, first_name, last_name, email, phone, guardian_name, guardian_phone, program_id, level_id, student_id, status, version, created_at, updated_at`); only one historical request exists (status `CANCELLED`).
- No other Registration UX proposal element (wizard, subject picker, group UI, group preview, duplicate search, academic-year banner, segment on admission) is promoted to RATIFIED — each remains **PROPOSED** under the still-unauthorized UX-01.

## 3. Enrollment remains authoritative (verified)

The act explicitly states the Admission Request records admission **context** and does not replace Enrollment (which remains the authoritative `student / subject / program / level / enrollment number` record). This matches the existing architecture: enrollment creation through the Enrollment BC remains the real/intended registration record, and Admission only confirms it.

## 4. Subject-token governance unchanged (verified)

- The act preserves `English → EN`, `French → FR`, `Arabic → AR` and `Subject.code ≠ Subject.token`.
- It explicitly forbids `admission_requests.subject_token` and any copied `Subject.name`/`Subject.code` fields. The Admission Request stores the Subject **relationship only** (the existing independent `subjects.id` entity anchor).

## 5. Segment remains Group-owned (verified)

No Segment field is added to Admission Request. Segment stays **explicit on Group** with canonical `K/T/S/GA` — consistent with the ratified Educational Segment design (`groups.segment` today; all live groups have `segment` present as a column, NULL for manual groups).

## 6. Government Grade remains OPEN (verified)

No `government_grade`, `grade_code`, or `school_grade` field is added to Admission Request. Government Grade remains **OPEN / OUT OF SCOPE** (no such table/field exists in the live schema).

## 7. Implementation authorization (verified)

```
Implementation Authorized:
    NO
```

- The act ratifies the domain/schema decision only; the migration is explicitly **not** created by this act, and the future implementation agent must design nullability/FK/index/backfill against the existing data and must STOP rather than invent a backfill policy.
- **No code, schema, migration, database, API, frontend, test, permission, or role changed** by this act.

## 8. Preservation & isolation (verified)

| Area | Status |
|---|---|
| Backend | UNCHANGED |
| Frontend | UNCHANGED |
| Database | UNCHANGED (read-only queries only) |
| Schema | UNCHANGED (`admission_requests` has no new column) |
| Migrations | NONE |
| APIs | UNCHANGED |
| Tests | UNCHANGED |
| Permissions / Roles | UNCHANGED |
| Books | UNTOUCHED |
| Finance | UNCHANGED |
| Attendance | UNCHANGED |
| Teacher Assignment | UNCHANGED |
| UX-05 | NOT IMPLEMENTED |
| Registration UX-01 (other elements) | PROPOSED — NOT AUTHORIZED |
| Implementation | NOT AUTHORIZED |

## 9. Git safety (recorded, no git mutation)

- Branch: `feat/frontend-ux-01`
- HEAD: `b506d9d0ab37460da4a2221a9a9ec3d4d6631019`
- Staged files: **NONE** (`git diff --cached --name-only` empty)
- Dirty paths: **121 → 123** — exactly the two new documents added by this act; the other 121 paths are pre-existing uncommitted work and prior governance/verification artifacts, untouched here.
- No `git add`, `commit`, `reset`, `rebase`, `merge`, or `cherry-pick` was run.

## 10. Final safety check

```
Existing files modified:      0 (by this act)
New governance:               governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md
New verification:             verification/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION_REPORT.md
D1 field ratified:            admission_requests.subject_id
Enrollment:                   remains authoritative
Subject token:                unchanged (EN / FR / AR)
Educational Segment:          unchanged (Group-owned)
Government Grade:             OPEN / OUT OF SCOPE
Registration UX-01:           PROPOSED — NOT AUTHORIZED
Implementation:               NOT AUTHORIZED
Migrations:                   NONE (not created by this act)
Backend / Frontend / DB:      UNCHANGED
Books / Finance / Attendance: UNTOUCHED / UNCHANGED / UNCHANGED
Teacher Assignment:           UNCHANGED
UX-05:                        NOT IMPLEMENTED
Staged / Commit:              NONE / NONE
```

**Verification result: PASS** — owner approval is the basis; D1 (`admission_requests.subject_id`) is the only newly ratified decision; Enrollment remains authoritative; Subject-token governance is unchanged; Segment remains Group-owned; Government Grade remains OPEN; no other UX-01 element was promoted; implementation remains unauthorized; and no code/schema/migration/database/API/frontend/Books/Finance/Attendance/Teacher-Assignment change occurred. The only artifacts produced are the two new documents.
