# EDUNOVA — GOV-11 — TEACHER-ASSIGNMENT API SLICE — IMPLEMENTATION AUTHORIZATION ACT

**Status: AUTHORIZED — implementation of the slice defined in §4 may proceed (ACT-28)**
**Date:** 2026-08-24 · **Class:** IMPLEMENTATION AUTHORIZATION (not a product ruling)
**Gate discharged:** `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` implementation order item 15 — GOV-11 (GD-10)
**Unblocks:** ACT-28 — Teacher assignment API and coordinator UI (order item 16)
**Governance basis:** `governance/EDUNOVA_TEACHER_ASSIGNMENT_RATIFICATION.md` (R1–R14, RATIFIED 2026-08-20, implementation NOT authorized) · `governance/EDUNOVA_OPERATIONAL_AUTHORIZATION_TEACHER_ASSIGNMENT_IDENTIFIER_RATIFICATION.md` · BD-005
**Product Truth:** §8.2 G-5 · §9 T-2, T-3, T-4 · §21.2 (coordinator staffing) · §26 (teacher assignment → GD-10)
**Mode:** Governance document only. **This act writes no code, no migration, no seed, no permission row and no data.**

---

## 1. Why an authorization is needed at all

The product decision is already taken. §8.2 G-5 records "Group owns **teacher assignment**" as **DECIDED** under BD-005; §9 T-2 records the Group-owned Teacher→Group assignment as **DECIDED, domain-only**. The domain, the value objects, the repositories, the application handlers and the two tables all exist — `group_teacher_assignment` and `teacher_subject_capability`, created by migration `q1b2c3d4e5f6`. What does not exist is an API route, a UI surface, or a single row.

So the missing thing is not a product ruling. It is a **permission gate**. ACT-28 must place its endpoints behind a permission code, and R-8 forbids creating permission vocabulary without a decision. The master plan therefore holds ACT-28 blocked on exactly one question — `teaching.*` or `groups.*`? — and this act answers it.

Nothing else about teacher assignment is reopened here. R1–R14 stand as ratified; this act grants permission to build a slice over them and names the gate that slice uses.

## 2. The ruling — the gate is `groups.*`

| Operation | Gate |
|---|---|
| Read the assignments of a group, or the groups of a teacher | **`groups.view`** |
| Create an assignment (any role) | **`groups.update`** |
| End an assignment interval | **`groups.update`** |
| Resolve a teacher's **name** on a read surface | **`groups.view` + `teachers.view`** (see §4.4) |

All three codes — `groups.view`, `groups.update`, `teachers.view` — already exist in `OPERATIONAL_CANONICAL_CODES` in `backend/scripts/seed_identity_roles.py`. **No new permission code is created, no code is relaxed, and the seed is not edited.**

Three reasons, in order of weight.

**A. `teaching.*` would silently grant every Teacher the coordinator's authority.** The baseline `Teacher` role holds `teaching.view` and `teaching.update`. Those codes gate the lessons API. If assignment writes were gated on `teaching.update`, every teacher in the tenant could assign and unassign teachers on any group — including assigning themselves as `PRIMARY`. That would overturn **R8** of the teacher-assignment ratification, which states in terms that a teacher's scoped access is an implementation dependency and that new permissions must **not** be granted, RBAC must **not** be modified, and teacher reach must **not** be widened now. It would also cut across the ratified attendance-actor posture, where the Teacher role was deliberately narrowed to view-only. A gate cannot be chosen on grammar alone when one of the two candidates hands a management capability to the least-privileged role that holds it. The `Teacher` role holds **no** `groups.*` code, so `groups.*` leaves the capability exactly where it sits today: School Admin and super_admin.

**B. The gate follows the aggregate that owns the data.** G-5 and T-2 both place teacher assignment inside the **Group's** ownership. The codebase convention is one permission family per owning domain, and `groups.*` is that family. `teaching.*` belongs to the Teaching BC, whose aggregate is the Lesson — and **R6** keeps `lesson.teacher_id`, `lesson.teacher_name` and `lesson.substitute_*` as operational lesson data that the assignment model does not replace. Gating assignment on `teaching.*` would attach the planning relationship to the permission family of the operational snapshot it is explicitly not.

**C. Staffing is a group-management act.** §21.2 names the missing workflow "**Coordinator staffing a group with a teacher**". The operator performing it is managing a group. `groups.update` is the code that already means "may change this group".

**Consequence for ACT-28, stated so it is not rediscovered:** a principal holding `teaching.update` but not `groups.update` must receive **403** from every assignment write. That is the intended behaviour, not a gap.

## 3. The ruling — capability is **not** a precondition

The plan leaves open whether ACT-28 must consult `teacher_subject_capability` before allowing an assignment. **It must not.** Capability checking is **not** authorized as a blocking invariant.

- **R1** states that capability records whether a teacher is academically capable of teaching a Subject, and that it "does **NOT** automatically grant Teacher access to Groups". It is a record, not a gate.
- **R13** forbids inventing new mappings between Teacher / Subject / Program / Curriculum / Level / Group, and forbids inference from names or codes. A rule of the form "a teacher may be assigned to a group only if an active capability exists for that group's subject" is precisely such a new mapping. No ratification establishes it.
- `teacher_subject_capability` holds **zero rows**. Enforcing it as a precondition would refuse every assignment on day one, leaving T-4 unanswerable by a different route than today.

The `teacher_subject_capability` surface — the `SetTeacherSubjectCapability` and `EndTeacherSubjectCapability` handlers and any endpoint over them — is **outside** this authorization altogether. ACT-28 is the Group-owned assignment slice only. A capability API is a separate act and needs its own authorization, because deciding who may certify a colleague as academically capable is a governance question this act has not asked.

## 4. What is authorized

A thin API slice plus a coordinator UI over the **existing** domain, application handlers and tables.

### 4.1 Operations

| Operation | Existing application object | Effect |
|---|---|---|
| List a group's assignments; list a teacher's assignments | `ListGroupAssignmentsQuery` (already carries both `group_id` and `teacher_id` filters) | Read |
| Assign a teacher to a group in a role, over an interval | `AssignGroupTeacherCommand` | Insert |
| **Unassign** | `EndGroupTeacherAssignmentCommand` | **Closes the interval** |

**"Unassign" means closing an interval, never deleting a row.** R4 and R5 make assignment history non-destructive; there is no `DELETE` in this slice and no route may offer one. A group whose teacher changes ends up with two assignment rows, not one rewritten row.

### 4.2 Vocabulary

Exactly the ratified roles — `PRIMARY`, `CO_TEACHER`, `SUBSTITUTE` (R3) — and the ratified conflict rule: **at most one active `PRIMARY` per group per effective time** (R12), which `AssignGroupTeacherHandler` already enforces through `find_overlapping_primary`. No fourth role, no seniority, no workload, no calendar or room conflict.

### 4.3 Tenancy

Tenant-scoped by construction (ADR-027, R14). Cross-tenant assignment is impossible to express; a reference in another tenant is `NOT_FOUND`, which is the parity the existing `_ReferenceValidator` already implements. The ownership-probe discipline of ID-008A F4 applies: **403 cross-tenant, 404 missing.**

### 4.4 What the response may carry

Fields: assignment id, group id, teacher id, role, `effective_from`, `effective_to`, notes, and audit timestamps.

Two constraints on the API schema, both load-bearing:

- **No concurrency token.** `GroupTeacherAssignmentDTO` carries `version`; ADR-028 P4 and TI-5 forbid exposing it at the API boundary. The API schema omits it.
- **No compensation field of any kind** — no salary, rate, hourly figure, payroll reference or derived cost. T-8 records a live defect where any holder of `teachers.view` can read `teachers.salary`, and GD-6 is unruled. GOV-06 (compensation) and GOV-08 (salary visibility) are separate blocks. A new surface that joins teacher records must not carry that field along for the ride. ACT-28's spec already requires a test for this; the test is a condition of this authorization, not an option.

**Name resolution (P-06 / S360-6).** A read surface must not present a teacher UUID as a primary label. The honest way to satisfy both P-06 and the existing permission boundary: resolve the teacher's name for callers who also hold `teachers.view`, and otherwise render the P-06 placeholder — an em dash with a short note saying why the name is unavailable. Widening teacher reads to whoever holds `groups.view` is **not** authorized; the placeholder is the correct answer, not a degraded one. In practice both baseline management roles hold `groups.view` and `teachers.view` together, so this costs the coordinator nothing today while keeping the boundary honest.

### 4.5 Schema

**None.** Both tables exist. No column, no index, no migration, no seed row. `alembic heads` must remain single.

### 4.6 Acceptance target

**"Who teaches Group A?" becomes answerable from the group.** That is the acceptance target of this authorization, because §9 T-4 records it as **MISSING** and §21.2 records the coordinator's core staffing job as impossible today. A slice that stores assignments but cannot answer that question from the group has not discharged this act.

## 5. What is NOT authorized

- **No teacher-scoped access.** R8 stands: no new permission, no RBAC change, no redesign of `students.view`, no default filtering of a teacher's own groups or lessons (T-6 stays MISSING).
- **No capability precondition and no capability API** (§3).
- **No compensation, rate, payroll or salary surface** — GOV-06, GOV-08, GD-6.
- **No conflict detection beyond R12** — no calendar, timetable, room or workload rule. The Scheduling BC is NOT_DECIDED and this act does not create it.
- **No migration or rewrite of lesson teacher data.** R6 and R5: `lesson.teacher_id`, `lesson.teacher_name` and `lesson.substitute_*` remain operational snapshot data. Nothing backfills assignments from them, and nothing rewrites them from assignments.
- **No teacher column on Learning Session.** R7 leaves that OPEN/PROPOSED.
- **No new permission code, no new role, no seed edit, no relaxation of an existing gate.**
- **No attendance or assessment change.** R9 and R10 preserve Teacher as view-only for attendance and grant no assessment permission.
- **No FNF re-parenting** — still BLOCKED.
- **No Operations Center work item**, in any form. PT-C2 is unruled and §21.1 forbids approximating it inside an existing workspace.

## 6. Residual risk, and how it is contained

| Risk | Containment |
|---|---|
| A Teacher gains staffing authority through the gate choice | Gate is `groups.*`; the `Teacher` baseline role holds no `groups.*` code. Pinned by an authorization test asserting `teaching.update` alone is refused. |
| The new surface widens the T-8 salary defect to another screen | No compensation field in the schema. Pinned by the test ACT-28 already requires: no salary or compensation key on any assignment response. |
| An unratified eligibility rule enters through capability checking | Capability is not consulted; the capability surface is out of scope (§3). |
| Assignment history is rewritten | Unassign closes an interval; no `DELETE` route exists. Pinned by a test asserting a teacher change leaves two rows with the earlier row's meaning intact. |
| Two active `PRIMARY` teachers on one group | R12 enforced in the existing handler. Pinned by an overlapping-interval conflict test. |
| A UUID appears as a primary label on the new surface | Names resolved for `teachers.view` holders, P-06 placeholder otherwise. Pinned by a rendering test. |
| The concurrency token leaks at the boundary | API schema omits `version`. Pinned by a response-shape test. |
| An assignment crosses a tenant | Tenant-scoped repositories and reference probes. Pinned by a tenant-isolation test. |

## 7. Authorization

**ACT-28 IS AUTHORIZED TO PROCEED** within the scope of §4, under the gate of §2, the capability ruling of §3, and the prohibitions of §5.

Any deviation — in particular any `teaching.*` gate on an assignment write, any capability precondition, any compensation field, any `DELETE` of an assignment, any new permission code, or any conflict rule beyond the single-active-`PRIMARY` rule — is **outside this authorization** and requires a fresh one.

```
CLASS                        = IMPLEMENTATION AUTHORIZATION
OWNER DECISION REQUIRED      = NONE (BD-005 already DECIDED)
NOT_DECIDED ITEMS RESOLVED   = NONE
BUSINESS RULES INTRODUCED    = NONE
VOCABULARY INTRODUCED        = NONE
PERMISSION CODES INTRODUCED  = NONE
PERMISSION GATE NAMED        = groups.view (read) / groups.update (write)
                               + teachers.view for name resolution
CAPABILITY PRECONDITION      = NO
SCHEMA / MIGRATION CHANGE    = NONE
SEED CHANGE                  = NONE
RBAC CHANGE                  = NONE
TEACHER ACCESS SCOPE (R8)    = UNCHANGED
LESSON TEACHER DATA (R6)     = UNCHANGED
ATTENDANCE / ASSESSMENT      = UNCHANGED
COMPENSATION SURFACE         = NONE
DELETE ROUTES                = NONE
AUTHORIZED                   = YES (ACT-28 only)
```

*End of GOV-11. The authorization covers the Group-owned teacher-assignment slice and nothing beyond it; the `teacher_subject_capability` surface, teacher-scoped access, and every compensation question require separate acts.*
