# EDUNOVA — REGISTRATION UX-01 — D1 SUBJECT RATIFICATION

**Status: RATIFIED — governance only; implementation NOT authorized**
**Date:** 2026-08-19
**Mode:** Ratification act. **NO implementation, NO staging, NO commit.**

**Owner:** Project owner — this ratification is based on the owner's approval of the D1 decision.

**Basis**
The Registration UX-01 Design Proposal (`governance/EDUNOVA_REGISTRATION_UX_01_DESIGN_PROPOSAL.md`) identified one concrete implementation dependency:

```
D1 = admission_requests.subject_id
```

The project owner now explicitly ratifies this decision. Docs produced: this governance document + `verification/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION_REPORT.md`.

---

## 1. Ratified decision

RATIFIED:

Add `admission_requests.subject_id` as the authoritative Subject reference for an Admission Request.

The field represents the Subject selected during the Registration / Admission journey.

Relationship:

```
Admission Request
    ↓
Subject
```

The Subject remains an independent domain entity.

## 2. Purpose

This decision makes the Admission step Subject-aware and allows the Registration UX-01 journey to preserve the selected Subject before Enrollment creation.

The intended flow remains:

```
Student
  ↓
Admission
  ↓
Subject
  ↓
Program
  ↓
Curriculum
  ↓
Level
  ↓
Enrollment
  ↓
Group
```

## 3. Relationship to Enrollment

The Admission Request's Subject must be consistent with the Subject used when the Enrollment is created.

The Admission Request does **NOT** replace Enrollment. Enrollment remains the authoritative record that the student is actually enrolled in:

```
student
subject
program
level
enrollment number
```

The Admission Request records the admission context leading to that Enrollment.

## 4. Validation

When an Admission Request has:

```
subject_id = X
```

the eventual Enrollment created from that Admission Request must use:

```
subject_id = X
```

unless a separate explicit governance rule later authorizes changing the Subject.

- Do NOT silently substitute another Subject.
- Cross-tenant Subject references must be rejected.
- Missing Subject references must be rejected according to the existing API/domain validation conventions.

## 5. No Subject-token change

This ratification does NOT change Subject-token governance.

Preserve:

```
English → EN
French  → FR
Arabic  → AR
```

and:

```
Subject.code ≠ Subject.token
```

The Admission Request stores the Subject **relationship**, not a copied Subject token.

Do **NOT** add `admission_requests.subject_token`. Do **NOT** duplicate `Subject.name` or `Subject.code` as authoritative Admission fields.

## 6. Government Grade

No Government Grade field is ratified. Do **NOT** add `government_grade`, `grade_code`, or `school_grade` to Admission Request as part of this act. Government Grade remains **OPEN / OUT OF SCOPE**.

## 7. Educational Segment

No Educational Segment field is added to Admission Request. Segment remains **explicit on Group** with canonical values `K/T/S/GA`. The Admission Request does not own the Segment.

## 8. API / UX

This act ratifies the **domain/schema decision only**. It does **NOT** authorize implementation of: Admission UI changes, the Registration wizard, the Subject picker, Group UI, Group preview, duplicate-student search, or the academic-year banner. Those remain **PROPOSED** under Registration UX-01.

## 9. Migration

Implementation will require an appropriate database migration. This act does **NOT** create the migration.

The future implementation agent must determine nullability, FK behavior, index requirements, and the migration/backfill strategy using the existing Admission data and architecture.

If an additional governance decision is required, **STOP**. Do not invent a backfill policy.

## 10. Historical data

Existing Admission Requests must **not** be assigned an invented Subject. If existing records cannot be safely populated from authoritative data, preserve them without fabrication and report the required migration/backfill decision.

No historical Student, Enrollment, Group, or Subject data may be rewritten by this ratification.

## 11. Preserve all prior decisions

Do not modify: `STU-YYYY-NNNNNN`, `ENR-YYYY-NNNNNN`, `EN-K-L2-G01`, `Subject.token`, `EN/FR/AR`, `K/T/S/GA`, atomic identifier sequences, tenant isolation, Group-code immutability, historical preservation.

## 12. Implementation authorization

```
Implementation Authorized:
    NO
```

This act is **RATIFICATION ONLY**. No code, schema, migration, API, frontend, tests, database, permissions, or roles may be modified.

## 13. Documents

Created:

1. `governance/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION.md`
2. `verification/EDUNOVA_REGISTRATION_UX_01_D1_SUBJECT_RATIFICATION_REPORT.md`

## 14. Verification scope

The verification report confirms: owner approval is the basis; D1 is the only newly ratified decision; `admission_requests.subject_id` is the exact ratified field; Enrollment remains authoritative; Subject-token governance unchanged; Segment remains Group-owned; Government Grade remains OPEN; no other Registration UX proposal becomes RATIFIED; no implementation authorization; no code/schema/migration/database/API/frontend changes; Books/Finance/Attendance/Teacher Assignment untouched; UX-05 not implemented; git state recorded (branch, HEAD, staged, dirty) with no staging/commit.

## 15. Final status

```
D1:
    RATIFIED
```

## 16. Absolute stop

After creating and verifying the two documents:

```
STOP.
```

Do **NOT** implement D1. Do **NOT** begin Registration UX-01 implementation. Wait for the separate **GO — EXECUTE — REGISTRATION UX-01**.

END.
