# EDUNOVA — TEACHER ASSIGNMENT CORE — RATIFICATION

**Status: RATIFIED (decisions R1–R14) — governance only; implementation NOT authorized**
**Date:** 2026-08-20
**Mode:** Ratification act. **NO code, NO migration, NO seed, NO API, NO frontend, NO test, NO permission/role, NO database write, NO data repair, NO FNF modification, NO Teacher-assignment creation, NO Subject-capability creation, NO staging, NO commit.**
**Design basis:** `governance/EDUNOVA_TEACHER_ASSIGNMENT_DESIGN_PROPOSAL.md` (used as-is; not changed, expanded, or reinterpreted).

## Scope

Ratify exactly the decisions R1–R14 below. Nothing else is promoted. For **every** decision:

```
Implementation Authorized = NO
```

## R1 — Teacher ↔ Subject Capability — RATIFIED

Ratify `teacher_subject_capability` (purpose: whether a teacher is academically capable/authorized to teach a Subject).

Conceptual fields: `teacher_id`, `subject_id`, `effective_from`, `effective_to`, `status`, `verified_by`/verification metadata where already supported by the design.

Rules: **tenant-owned**; **historical**; **no destructive overwrite**; Subject canonical token rules unchanged; it does **NOT** automatically grant Teacher access to Groups.

## R2 — Teacher ↔ Group Assignment — RATIFIED

Ratify `group_teacher_assignment` (purpose: canonical planning/assignment relationship between Teacher and Group).

Conceptual fields: `group_id`, `teacher_id`, `role`, `effective_from`, `effective_to`, tenant ownership, historical preservation.

## R3 — Assignment Roles — RATIFIED

Ratify exactly the roles: `PRIMARY`, `CO_TEACHER`, `SUBSTITUTE`.

Rules: a Group may have multiple teachers; **at most ONE active PRIMARY** per Group at the same effective time; `CO_TEACHER` may coexist with `PRIMARY`; `SUBSTITUTE` may coexist per its interval; role changes preserve history; old assignments are never rewritten.

## R4 — Effective-Dated Assignments — RATIFIED

Teacher assignments are **interval-based**. When a teacher changes: close the previous interval and create a new interval. Never mutate historical assignment meaning.

## R5 — Historical Preservation — RATIFIED

Existing historical Groups, Lessons, Learning Sessions, Attendance, Assessment Results, and Enrollments must **not** be rewritten because a teacher-assignment model is introduced. Existing lesson-level teacher information remains historical/operational data.

## R6 — Existing Lesson Teacher Fields — RATIFIED

`lesson.teacher_id`, `lesson.teacher_name`, `lesson.substitute_*` are **NOT replaced** by the assignment model. They remain operational/snapshot data attached to the Lesson; the future assignment model becomes the planning/assignment source. Do not silently migrate or rewrite existing lesson teacher data.

## R7 — Learning Session — RATIFIED

Learning Sessions remain **Group-scoped**. No mandatory Teacher column is introduced by this ratification. An operational teacher snapshot on a Learning Session remains **OPEN/PROPOSED** unless already explicitly supported by the design.

## R8 — Teacher Access Scope — RATIFIED (principle only)

A Teacher's operational access should eventually be **scoped to Groups to which the Teacher is assigned**. However: do **NOT** grant new permissions now, do **NOT** modify RBAC now, do **NOT** remove existing permissions now, do **NOT** redesign `students.view` now. Teacher-scoped access implementation remains an **implementation dependency**.

## R9 — Attendance — RATIFIED (preserve)

Teacher remains **VIEW-ONLY** for Attendance. Teacher attendance **recording** is NOT ratified. No attendance workflow/schema modification is authorized by this act.

## R10 — Assessment — RATIFIED (preserve)

Do **NOT** grant Teacher assessment permissions in this act. Teacher access to Assessment Results for assigned Groups remains **PROPOSED / IMPLEMENTATION DEPENDENCY**. No assessment schema/workflow change.

## R11 — Substitute Teacher — RATIFIED

Planned Substitute is represented through the assignment model using `role = SUBSTITUTE`. Ad-hoc lesson-level substitute information may continue through the existing lesson-level mechanism. Do **NOT** remove or rewrite existing substitute data.

## R12 — Conflict Rule — RATIFIED (only)

Ratify only: **at most one active PRIMARY assignment per Group at a given effective time**. Do **NOT** introduce calendar, timetable, or room conflict detection, or workload limits — those remain **OUT OF SCOPE**.

## R13 — Academic Validation — RATIFIED

Future implementation must **reuse existing Group academic invariants**. Teacher assignment must **NOT** invent new mappings between Teacher/Subject/Program/Curriculum/Level/Group, and must have **no automatic inference from names/codes**.

## R14 — Tenant Isolation — RATIFIED

Teacher Assignment and Teacher Subject Capability are **tenant-owned**; cross-tenant assignment is **forbidden**; no shared/global teacher-assignment architecture.

---

## Explicitly NOT ratified (OPEN / OUT OF SCOPE)

Teacher recording Attendance · Teacher `assessment.*` permissions · Calendar/schedule conflict detection · Teacher workload management · Payroll · Teacher availability calendar · Automatic teacher selection · Automatic substitute selection · Automatic Subject inference · Automatic Group inference · Government Grade · MAS academic content · MAS import · FNF re-parenting · Books redesign · Finance redesign · Attendance redesign · Lesson/Session redesign · new global/shared reference-data architecture.

None of the above is silently promoted.

## Preserved prior ratifications (unchanged)

Student identifiers · Enrollment identifiers · Group identifiers · `Subject.code ≠ Subject.token` · `EN/FR/AR` canonical tokens · Educational Segment belongs to Group · Segment is never inferred · Historical Groups preserved · Government Grade separate and OPEN · MAS levels separate from Government Years · FNF re-parenting remains **BLOCKED** · MAS Academic Content separate from Core · no unratified CEFR equivalence.

## Explicit prohibition

This act authorizes **no** implementation: no migration, schema change, seed, API change, frontend change, test change, permission change, database write, data repair, FNF modification, Teacher-assignment creation, or Subject-capability creation.

## Final status

```
TEACHER ASSIGNMENT RATIFICATION: COMPLETE
Implementation:                     NOT AUTHORIZED
Database:                           UNCHANGED
Migration:                          NONE
Frontend:                           UNCHANGED
Permissions:                        UNCHANGED
Attendance:                         UNCHANGED
Assessment:                         UNCHANGED
FNF:                                UNCHANGED / BLOCKED
Staged:                             NONE
Commit:                             NONE
```

*End of Teacher Assignment Core Ratification. Governance only — a separate GO — EXECUTE act is required before any implementation.*
