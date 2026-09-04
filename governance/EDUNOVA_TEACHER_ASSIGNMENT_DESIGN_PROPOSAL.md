# EDUNOVA — TEACHER ASSIGNMENT CORE — DESIGN PROPOSAL

**Status: PROPOSAL ONLY — design/governance; implementation NOT authorized**
**Date:** 2026-08-20
**Mode:** Read-only design study. No code, no DB write, no migration, no test, no frontend, no governance/seed/git change. Design only.
**Status vocabulary:** RATIFIED (binding, preserved) · OPEN (undecided) · PROPOSED (this document suggests; needs approval) · IMPLEMENTATION DEPENDENCY (ratified principle; executing needs a GO) · OUT OF SCOPE.

Writing this document ratifies **nothing**.

## 0. Preserved ratified decisions (unchanged by this design)

- Historical Groups must not be rewritten — RATIFIED.
- `Subject.code` is distinct from the canonical `Subject.token` — RATIFIED.
- `EN`/`FR`/`AR` token rules unchanged — RATIFIED.
- Educational Segment remains Group-owned and never inferred — RATIFIED.
- Student/Enrollment/Group identifiers remain server-authoritative — RATIFIED.
- Government Grade remains separate and OPEN — OPEN.
- MAS-specific academic content remains separate from the Core model — RATIFIED (principle).
- FNF re-parenting remains BLOCKED unless separately authorized — BLOCKED.

## 1. Current contracts (independently verified, read-only)

- **Teacher** = CRUD only: `id, user_id, employee_code, specialization, qualification, hire_date, salary, is_active, names, email, phone, tenant_id, version` — **no Subject capability, no Group relationship**.
- **Lesson** carries operational snapshot fields: `teacher_id, teacher_name, teacher_notes, substitute_teacher_id, substitute_teacher_name` (group-scoped), plus `PUT /lessons/{id}/teacher` (replace) and `teaching.*` permissions (create = School Admin only).
- **Learning Session** = group-scoped (`group_id, starts_at, duration_minutes, room, lesson, homework, notes`) — **no teacher**.
- **Group** = `subject_id, program_id, level_id, segment`, no teacher.
- **Enrollment** = `student_id, subject_id, program_id, level_id, level_code/name, group_id, status, enrollment_number` — no teacher.
- **Attendance** = per (`enrollment_id`, `session_id`) record; permissions `attendance.*`; **Teacher role = `attendance.view` only (view-only)**.
- **Assessment** = `assessments` (program/level/group) + `assessment_results` (student, overall); permissions `assessment.*`; **Teacher role has none** (`assessment.view` absent).
- **Permissions/RBAC** = `require_permission` everywhere; baseline roles `super_admin`, `School Admin`, `Teacher`. Teacher role set: `attendance.view, students.update, students.view, teachers.view, teaching.update, teaching.view` — notably **no `groups.view`**, **no `assessment.*`**, **broad `students.view`** (all tenant students).

## 2. Design questions

**Q1 — Teacher ↔ Subject relationship**
A proper relationship is missing. **PROPOSED** a bounded capability model (design only):
```
teacher_subject_capability
  teacher_id (FK teachers.id)
  subject_id (FK subjects.id)
  effective_from, effective_to
  verified_by, status
  tenant_id, version, audit timestamps
```
A teacher may be capable of multiple Subjects. Trust model: capability is a **planning/validation input**; whether capability is **hard-blocking** at assignment is **OPEN** (recommended: required for Group assignment, but that enforcement is PROPOSED).

**Q2 — Teacher ↔ Group relationship**
A canonical relationship is missing. **PROPOSED** a group assignment model (design only):
```
group_teacher_assignment
  id
  group_id (FK groups.id)
  teacher_id (FK teachers.id)
  role (PRIMARY | SUBSTITUTE | CO_TEACHER)
  effective_from, effective_to       (NULL-to = current/open)
  notes, tenant_id, version, audit timestamps
```
`group_teacher_assignment` is the **canonical planning relationship**; it is not a parallel system — it reuses `teachers`/`groups` and the existing tenant architecture.

**Q3 — Multiple teachers per group**
**PROPOSED: Yes** — a Group may have multiple teachers (one active `PRIMARY` plus `CO_TEACHER` rows, and `SUBSTITUTE` rows). At most **one active PRIMARY per Group** at any point (validation rule, Q14).

**Q4 — Primary vs Substitute**
**PROPOSED** `role` distinguishes `PRIMARY | SUBSTITUTE | CO_TEACHER`. PRIMARY = default/owner for the interval; SUBSTITUTE = planned substitution; CO_TEACHER = co-teaching.

**Q5 — Effective dates**
**PROPOSED** `effective_from`/`effective_to` interval semantics (open-ended = current). This is the standard interval model consistent with existing `effective_from`/date fields and enables Q6/Q7.

**Q6 — Teacher changes**
**PROPOSED:** a change closes the current PRIMARY row (`effective_to = today-1`) and opens a new row. No in-place mutation of a closed interval; no rewrite of history plan.

**Q7 — Historical preservation**
**PROPOSED:** assignments are interval-closed and **never deleted or rewritten**; past assignments remain queryable. Lessons additionally snapshot teacher identity at lesson time (existing operational fields) — immutable historical fact independent of later assignment changes.

**Q8 — Teacher ↔ Lesson**
**PROPOSED:** the assignment model is the **planning** source; `lessons.teacher_id`/`teacher_name` remain **authoritative session-level operational data** (the teacher who actually delivered the lesson). Lesson creation may **default** from the Group's active PRIMARY (PROPOSED) but the operator may override; the lesson row is not back-written from assignments.

**Q9 — Teacher ↔ Learning Session**
Sessions are group-scoped and teacher-less today. **PROPOSED:** capture an **operational teacher snapshot on the session** at creation (additive `teacher_id`/`teacher_name` or reuse the group's active assignment at creation time) so attendance context is attributable; sessions remain group-scoped. Exact representation (snapshot column vs derived-on-read) is **OPEN / PROPOSED**.

**Q10 — Attendance permissions**
**RATIFIED (preserved):** Reception/Admin record; **Teacher = view-only** (`attendance.view`). No change to recording authority. **PROPOSED (separate):** scoping Teacher `attendance.view` to assigned groups (Q12); teacher *recording* remains **OUT OF SCOPE** (governance OPEN).

**Q11 — Assessment permissions**
Teacher role currently has **no** `assessment.*` (cannot view results). **PROPOSED:** a scoped read for teachers over **assigned groups'** assessment results (`assessment.view` restricted by assignment). This is an RBAC + scoping change — **PROPOSED / IMPLEMENTATION DEPENDENCY**.

**Q12 — Teacher access to only assigned groups/students**
Currently Teacher has **broad `students.view`** and **no `groups.view`** — access is NOT assignment-scoped. **PROPOSED:** a teacher-scoped read surface limited to assigned Groups → their Enrollments → Student identity (data-scoping layer). This is a permissions + query-scoping change — **PROPOSED / IMPLEMENTATION DEPENDENCY** (not part of the assignment tables themselves).

**Q13 — Tenant isolation**
**RATIFIED architecture applied + PROPOSED tables:** every new table carries `tenant_id` set server-side from the ambient tenant; reads/writes are tenant-scoped (existing repository pattern); no cross-tenant assignment is possible.

**Q14 — Conflict detection**
**PROPOSED** validator: reject creating a second **active PRIMARY** for a Group whose interval overlaps an existing active PRIMARY interval; reject an assignment whose interval fully overlaps a closed PRIMARY interval in a way that leaves no active PRIMARY. Calendar double-booking across Groups (teacher over-capacity) is **OUT OF SCOPE** (no calendar exists; a future calendar could enforce it).

**Q15 — Assignment validation**
**PROPOSED:** on assignment — teacher exists + same tenant; group exists + same tenant; subject capability check (when enforced) teacher.subject_ids ⊇ group.subject_id; existing academic invariants are reused (Group already validates subject/program/level at creation); interval rules per Q14.

**Q16 — Substitute-teacher behavior**
**PROPOSED:** planned substitutes = `role=SUBSTITUTE` on the assignment interval (normalized). The **ad-hoc lesson-level substitute** (`lessons.substitute_teacher_id`) remains the already-authorized operational path. The **broader substitute authorization mechanism** (dedicated flows/permissions) remains **OPEN** (existing ratification); this design does not invent it.

**Q17 — Existing `lesson.teacher_id` + substitute fields: reuse / replace / operational?**
**PROPOSED determination: REUSE as session/lesson-level operational data.** They are the authoritative per-lesson snapshot of who taught, independent of the assignment plan; they are **not** replaced by an FK, not deleted, and not treated as the canonical assignment. Optional additive `lessons.assignment_id` (provenance from the plan) is **PROPOSED** but deferred. Conclusion: a **proper assignment model IS required** (the current `lesson.teacher_id` is an unvalidated free attachment, not a modeled Teacher↔Group relationship).

**Q18 — Interaction with existing Attendance**
No change to `attendance_records`/`learning_sessions` behavior or the record/view authority. Only Teacher **visibility** becomes assignment-scoped (PROPOSED). Attendance correction / teacher recording remain OPEN.

**Q19 — Interaction with existing Assessment**
No change to `assessments`/`assessment_results` schema or workflow. Only Teacher **read access** to results of assigned groups is proposed (Q11). The academic-content KB (per-section/skill results) stays a separate PROPOSED design.

**Q20 — API and frontend implications**
**PROPOSED** (design only): new bounded endpoints for `group_teacher_assignment` (list/assign/reassign/end) and `teacher_subject_capability` (list/set), reusing the existing routers/pattern and permissions (`teaching.*`, or a new specific permission — see matrix); frontend: a Teacher-assignment management surface and teacher-scoped views. **No parallel system:** extend existing routers/forms only. Implementation is OUT OF SCOPE here.

## 3. New tables (design only — NOT implemented)

1. `teacher_subject_capability` (Q1)
2. `group_teacher_assignment` (Q2)
3. (additive, deferred) `lessons.assignment_id` · `learning_sessions.teacher_id`/`teacher_name` — provenance/operational snapshots.

All tenant-owned, additive, interval-preserving, history-preserving.

## 4. Classification matrix

| Decision | Status |
|---|---|
| Teacher CRUD, lesson teacher/substitute operational fields, attendance/assessment lifecycle | RATIFIED (existing) — preserved |
| Teacher = view-only attendance; Reception/Admin record | RATIFIED — preserved |
| New `group_teacher_assignment` + `teacher_subject_capability` tables | PROPOSED |
| Multiple teachers per group (PRIMARY + CO_TEACHER + SUBSTITUTE) | PROPOSED |
| Primary vs Substitute role; effective dates; interval-close on change; history preserved | PROPOSED |
| `lesson.teacher_id`/substitute = session-level operational data (reuse, not replace) | PROPOSED (aligned with existing behavior) |
| Require a proper assignment model (Q17 conclusion) | PROPOSED |
| Subject-capability enforcement at assignment | OPEN / PROPOSED |
| Lesson-create defaulting from active PRIMARY; session teacher snapshot | PROPOSED / OPEN |
| Teacher attendance view scoped to assigned groups | PROPOSED (IMPLEMENTATION DEPENDENCY) |
| Teacher assessment.result read scoped to assigned groups | PROPOSED (IMPLEMENTATION DEPENDENCY) |
| Teacher-scoped group/student read surface (Q12) | PROPOSED (IMPLEMENTATION DEPENDENCY) |
| Assignment conflict validation (single active PRIMARY per group) | PROPOSED |
| Teacher calendar double-booking | OUT OF SCOPE (no calendar) |
| Broader substitute-teacher authorization/flows | OPEN |
| Teacher attendance recording | OUT OF SCOPE (OPEN) |
| Government Grade / MAS academic content / FNF re-parenting | OUT OF SCOPE / OPEN / BLOCKED (preserved) |
| API + frontend implementation | OUT OF SCOPE (requires a GO — EXECUTE) |

## 5. Blockers

None block the **design**. Implementation blockers (recorded, not invented): (a) the design must be **ratified** and a **GO — EXECUTE — TEACHER ASSIGNMENT** issued; (b) the Teacher role's current **broad `students.view` + missing `groups.view`/`assessment.*`** makes Q11/Q12 greenfield data-scoping work (IMPLEMENTATION DEPENDENCY); (c) substitute-teacher and teacher-recording authorization remain OPEN; (d) no calendar exists for Q14 double-booking (OUT OF SCOPE).

---

*End of Teacher Assignment Core Design Proposal. Design only — nothing was implemented, created, migrated, or written.*
