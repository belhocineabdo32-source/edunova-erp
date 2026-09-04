# EDUNOVA — GROUPS + TEACHER ASSIGNMENT V2

## Full vertical-slice implementation report (ACT-30)

**Mode:** IMPLEMENTATION
**Date:** 2026-08-29
**Baseline:** Admission V2 verified, RBAC `admission.decide` reconciled, Enrollment V2 (ACT-29) verified.
**Alembic:** `current = head = b8c9d0e1f2a3`, 0 pending.
**Result:** implemented and verified. **NO MIGRATION.** Three governance boundaries reached and reported, not crossed.

---

## 1. Scope discipline

Admission V2 and Enrollment V2 were **not** redone. Nothing in the do-not-implement
list was touched: no Payroll, no Cash/Treasury, no Expenses, no Family Billing, no
Sibling Discount, no Pricing Engine, no Finance redesign, no Schedule engine, no
Workload engine, no Room availability, no Assessment redesign, no Attendance
redesign, no Admission redesign.

Schedule and Attendance are reached from the group workspace by **deep link only**.
They are handed off, not rebuilt: the group's Attendance section renders no
`Save attendance` control and the Assessments section renders no `Score` column,
which is asserted as a test rather than left as an intention.

---

## 2. Audit findings (13 items) — what was already true

The act opened with an audit, and most of the slice already existed. What follows
is the audit result, because it is the reason this report carries a targeted diff
instead of a rewrite.

| # | Audited | Finding |
|---|---|---|
| 1 | Group model | `groups` table exists with `code`, `name`, `status`, `min_capacity`, `max_capacity`, `subject_id`, `program_id`, `curriculum_id`, `level_id`. Sufficient. No field invented. |
| 2 | Group API | `GET /groups`, `GET /groups/{id}`, `POST /groups`, `PATCH /groups/{id}` present and tenant-scoped. |
| 3 | Group status enum | Every shipped value is labelled in `STATUS_LABELS` (`PLANNING → Planning`, `OPEN → Open`, `ARCHIVED → Archived`, …). No token reaches the screen. |
| 4 | Teacher Assignment model | **Ratified (ACT-28 / GOV-11).** Multi-assignment IS the authorized model. Roles `PRIMARY / CO_TEACHER / SUBSTITUTE`. R12: at most one active `PRIMARY` per group per effective time. Tables shipped in migration `q1b2c3d4e5f6`. |
| 5 | Teacher Assignment API | Present, gated `groups.*` — never `teaching.*`. **No DELETE**: unassign closes the interval (R4/R5). |
| 6 | Assignment payload | Carries no compensation field and no teacher name (P-06). Names are resolved by a separate bounded read. |
| 7 | Enrollment → Group | `POST /enrollments/{id}/assign-group` and `POST /enrollments/{id}/transfer-group` exist, both gated `enrollments.update`. |
| 8 | Academic compatibility | Enforced server-side on **assign**, read from the *persisted* enrollment (ADR-029 §6.2). **Transfer** enforces existence + tenancy only (§7.2, terminal) — a deliberate, ratified split, not a gap. |
| 9 | Capacity | **G-2 / G-7 = NOT_DECIDED.** Capacity is the declared `min–max` only. No occupancy rule was invented. |
| 10 | Teacher scope | **No row-level scoping exists.** See §6, boundary T-6. |
| 11 | Schedule handoff | `GET /lessons?group_id=` exists. S-4 "my lessons" default already shipped in ACT-08. |
| 12 | Attendance handoff | `?group_id=` already exercised end-to-end by `AttendanceWorkspace.test.tsx`. |
| 13 | RBAC | No role name is hard-coded anywhere in the slice. No permission was invented. |

Because items 1–9 and 11–13 were already correct, the change below is **targeted**,
per the token-efficiency and "do not rewrite working code" constraints.

---

## 3. Implementation map — what actually changed

### Backend

**`backend/app/api/v1/groups.py`** — `GET /groups` gained three optional
academic-path filters, applied in SQL:

```
subject_id: str | None = Query(default=None, description="Only groups on this subject")
program_id: str | None = Query(default=None, description="Only groups on this program")
level_id:   str | None = Query(default=None, description="Only groups on this level")
```

They flow into `ListGroupsQuery` → `ListGroupsHandler` → repository. Omit them and
this is the list that shipped. The enrolment desk's real question — "which groups
could this enrollment join?" — is an equality on three columns the group already
carries; answering it server-side is what keeps the browser from paging the whole
catalogue and filtering locally. **This is a narrowing convenience, not an
authorization mechanism**: authorization remains the permission gate, and the
business rule remains the server-side compatibility check on `assign-group`.

**`backend/app/api/v1/enrollments.py`** — no behavioural change was needed.
`assign_group` (`:382`) and `transfer_group` (`:400`) already carry
`current_user=Depends(require_permission("enrollments.update"))` and
`_probe_owned(db, enrollment_id, tenant_id)`, and `assign_group` already wires
`_enrollment_validator(db)` into `AssignGroupEnrollmentHandler`. Verified by
reading, not modified.

### Frontend

**`frontend/src/api/client.ts`** — the three group filters threaded through the
typed group read. No new endpoint, no duplicate route.

**`frontend/src/components/ui.tsx`** — added
`TEACHER_ASSIGNMENT_ROLE_LABELS = { PRIMARY: 'Main teacher', CO_TEACHER: 'Co-teacher', SUBSTITUTE: 'Substitute' }`
and `teacherRoleLabel()`. Exactly the ratified three-value enum, no more. The
labels describe the teaching role only: they deliberately imply no seniority, no
pay band and no workload, none of which the ratified model carries.

**`frontend/src/screens/GroupsList.tsx`** — the group finder. Academic context
reads in words; the three filters are sent to the server; a **dead `search`
parameter the backend never implemented was removed** and replaced with an honest
client-side refinement of the loaded page ("Refine this page by code or name"), so
the control no longer implies a server capability that does not exist.

**`frontend/src/screens/GroupDetail.tsx`** — one page, six named sections under
`nav aria-label="Group sections"`: Overview, Students, Teacher, Schedule,
Attendance, Assessments. Attendance and Assessments are deep links
(`/attendance/workspace?group_id=…`, `/assessments?group_id=…`). Sections the
caller may not open are dropped rather than shown broken. An unresolved reference
renders as an em dash — never as a raw id.

**`frontend/src/screens/AssessmentsList.tsx`** — accepts the `?group_id=` handoff,
filters on the server, names the group it is showing (`G-A1 · Group A1`) and offers
`Show all assessments`. Empty state is `No assessments for this group`, not a blank
table.

**`frontend/src/screens/StudentDetail.tsx` + `student360/EnrollmentsTab.tsx`** —
the Enrollment → Group handoff. The assign picker asks the server for groups on
*this enrollment's* subject, program and level; no identity, guardian or academic
field is re-entered. Transfer is deliberately **not** narrowed (ADR-029 §7.2 —
moving across the academic chain is what a terminal transfer is for). When nothing
matches, the panel says
`No group exists yet on this enrollment’s subject, program and level` and offers
**no create-group control**: Enrollment never invents a group.

**`frontend/src/screens/TeacherDetail.tsx`** — the teacher → group leg. Group
labels read `G-A1 · Group A1` and link to `/groups/{id}`; the role reads
`Main teacher`, never `PRIMARY`. The group-name read is bounded (`?limit=100`) and
issued once; a name outside that page falls back to an em dash and the link stays
usable — what must not happen, and does not, is a UUID appearing as a label.

---

## 4. Capability matrix

| Capability | Backend | API | Frontend | DB | RBAC | Tests | Status |
|---|---|---|---|---|---|---|---|
| Group list / finder (readable labels, server-side academic filters) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Group detail as operational workspace (6 named sections) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Group capacity displayed as declared `min–max` | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** (occupancy = NOT_DECIDED, §6 G-2/G-7) |
| Enrollment → Group assignment (no duplicate data entry) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Academic compatibility enforced server-side (assign) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Terminal transfer across academic chains | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** (ratified §7.2 split) |
| Invalid / unknown / cross-tenant group rejected | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Group creation never triggered by Enrollment | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Teacher assignment (assign / change / unassign-by-interval) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Teacher assignment roles in words | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Multiple teachers per group (PRIMARY + CO_TEACHER + SUBSTITUTE, R12) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** (ratified — no ambiguity to report) |
| Teacher assignment authorization (`groups.*`, unauthorized = 403) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| No teacher-assignment DELETE (interval close only) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| No compensation / salary in the assignment payload | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Group → Teacher navigation (by name) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Teacher → Group navigation (by name) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Student → Group navigation (by name) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Tenant isolation on every group / assignment / enrollment route | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Unauthorized mutation → 403 (group placement included) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Schedule handoff (`?group_id=`, no Schedule V2 built) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Attendance handoff (`?group_id=`, no Attendance redesign) | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| No UUID as a primary UI label | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| No raw enum token as a UI label | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| Lesson row shows the group **name** in the group workspace | PARTIAL | PARTIAL | PARTIAL | EXACT | EXACT | EXACT | **PARTIAL** — `LessonDTO` exposes `group_id` and no `group_name` (§6, L-1). DTO gap only; the schema already holds the name. |
| Teacher workspace scoped to the teacher's own groups | MISSING | MISSING | MISSING | MISSING | MISSING | n/a | **BLOCKED** — §6, T-6. Requires Product Truth authorization. |
| Teacher "my lessons" default | EXACT | PARTIAL | EXACT | EXACT | EXACT | EXACT | **PARTIAL** — shipped in ACT-08; assigned-vs-effective divergence recorded in §6, S-4. |
| Teacher compensation on TeacherDetail | UNKNOWN | UNKNOWN | UNKNOWN | EXACT | EXACT | n/a | **UNKNOWN** — T-8 / GD-6 NOT_DECIDED, left exactly as found (§6). |

---

## 5. Tests — the 24 mandated items

| # | Mandated test | Where | Result |
|---|---|---|---|
| 1 | Group list | `GroupsWorkspace.act30.test.tsx` — "lists groups with academic context in words, never as ids" | PASS |
| 2 | Group detail | same — "is one page with the workflow sections, in words" | PASS |
| 3 | Human-readable labels | same + `StatusBadge.test.tsx` guard | PASS |
| 4 | Enrollment → group handoff | `StudentDetail.test.tsx` — assign picker carries `subject_id`/`program_id`/`level_id` | PASS |
| 5 | Academic compatibility | `test_enrollments_api.py::TestEnrollmentGroupAssignmentIntegrity` (another subject / sibling level rejected) | PASS |
| 6 | Invalid assignment rejected | same (unknown group, cross-tenant group) | PASS |
| 7 | Teacher assignment | `test_teacher_assignment_api.py` | PASS |
| 8 | TA authorization | same (403 on `groups.*` absence) | PASS |
| 9 | Teacher sees only assigned groups | — | **BLOCKED**, §6 T-6 |
| 10 | Teacher cannot access unrelated groups | — | **BLOCKED**, §6 T-6 |
| 11 | Group → teacher nav | `GroupsWorkspace.act30.test.tsx` — `EMP-001 · Amina Bensalem` → `/teachers/tch-1` | PASS |
| 12 | Teacher → group nav | `TeacherAssignment.act28.test.tsx` — "walks back to the group by name, with the role in words" | PASS |
| 13 | Student → group nav | `GroupsWorkspace.act30.test.tsx` — `S1 · Ada Lovelace` → `/students/stu-1` | PASS |
| 14 | Tenant isolation | `test_groups_api.py`, `test_teacher_assignment_api.py`, `test_enrollments_api.py` | PASS |
| 15 | Unauthorized mutation 403 | `test_enrollments_api.py::TestEnrollmentsAuthorization::test_group_placement_is_a_mutation_and_needs_update` (**new**) | PASS |
| 16 | TA persistence | `test_teacher_assignment_api.py` | PASS |
| 17 | Assignment removal if authorized | same — interval close, no DELETE route | PASS |
| 18 | Schedule handoff intact | `GroupsWorkspace.act30.test.tsx` — every `/lessons` read carries `group_id=` | PASS |
| 19 | Attendance handoff intact | `AttendanceWorkspace.test.tsx` (pre-existing) + deep-link assertion | PASS |
| 20 | No UUID primary labels | `GroupsWorkspace.act30.test.tsx`, `TeacherAssignment.act28.test.tsx`, `StudentDetail.test.tsx` (`body.textContent` never contains the id) | PASS |
| 21 | No raw enum labels | `StatusBadge.test.tsx` guard + `queryByText('PRIMARY')` is null | PASS |
| 22 | No automatic teacher invention | `test_teacher_assignment_api.py` | PASS |
| 23 | No automatic group creation from Enrollment | `StudentDetail.test.tsx` — empty picker offers no create control; `test_a_rejected_assignment_invents_no_group_row` | PASS |
| 24 | Admission / Enrollment tests remain green | full backend + frontend suites | PASS |

**New this act:** 13 tests in `GroupsWorkspace.act30.test.tsx` (new file), 4 in
`StudentDetail.test.tsx`, 2 in `TeacherAssignment.act28.test.tsx`, 1 in
`test_enrollments_api.py`, plus 1 inventory line in `StatusBadge.test.tsx` (§7).

The frontend tests assert **requests**, not only rendered rows, so a screen that
regressed to client-side filtering would fail: `subject_id=` / `program_id=` /
`level_id=` on the finder and the assign picker, `group_id=` on `/lessons` and
`/assessments`, and *no* re-query plus *no* `search=` when refining a loaded page.

### Test-infrastructure note (constrains future RBAC negatives)

`_provision_user` in `test_enrollments_api.py:255` looks up `role-{tenant_id}` and
attaches `permission_codes` **only when it creates** the role. A second, lesser
principal provisioned into a tenant that already has an admin therefore silently
inherits the admin's permissions. Test 15 was first written inside
`TestEnrollmentGroupAssignmentIntegrity` and returned `200` where `403` was
expected for exactly this reason — the routes were correctly gated all along. It
now lives in `TestEnrollmentsAuthorization`, where only the lesser principal
exists, mirroring `test_requires_update_permission_for_state_changes`. **Any future
RBAC negative in this file must follow the same placement rule.**

---

## 6. Governance boundaries — reached, reported, not crossed

### T-6 — Teacher workspace scope: **BLOCK**

The brief requires that the Teacher not see the whole school's operational data by
default, enforced in the backend. **The mechanism to enforce it does not exist**,
and building it would have required inventing authorization. Four independent gaps:

1. The Teacher baseline role is exactly **six** codes
   (`seed_identity_roles.py:247-259`): `students.view`, `students.update`,
   `teachers.view`, `attendance.view`, `teaching.view`, `teaching.update`.
   **No `groups.*` code at all** — a Teacher cannot read a group today, so
   "only their own groups" has no current surface to narrow.
2. `/users/me` carries **no `teacher_id`**. Nothing links the authenticated
   principal to a `teachers` row, so the server cannot compute "my groups".
3. `GET /teachers` accepts `page`, `page_size`, `search` only
   (`teachers.py:454-461`) — **no `user_id` filter**, so the link cannot be
   resolved by lookup either.
4. There is **no row-level scoping** anywhere in the group or assignment
   repositories.

Closing this needs a Product Truth decision on the principal↔teacher link and on
which `groups.*` codes (if any) the Teacher baseline receives. Per the brief —
"Do not broaden teacher access", "Do not create a new permission merely because a
convenient name is missing", "If a permission is missing: STOP and report it
instead of inventing one" — **nothing was added.** Mandated tests 9 and 10 are
blocked on the same decision.

### S-4 — Teacher "my lessons" default: divergence recorded

Already implemented in ACT-08 (`Schedule.tsx:168-185`). It filters client-side on
the **effective** teacher (substitute included), whereas the server's
`?teacher_id=` matches the **assigned** teacher
(`lesson_repository.py:155`). For a substituted lesson the two answers differ.
This is reported rather than silently changed: picking either semantics is a
business rule, and Product Truth does not state which.

### G-2 / G-7 — Capacity: NOT_DECIDED

Capacity is rendered as the declared `min_capacity–max_capacity` only. **No
occupancy count, no "seats left", no fill bar, no enrolment-blocking rule.** The
brief is explicit: "Do not invent a capacity policy if none is authorized."

### T-8 / GD-6 — Teacher compensation: NOT_DECIDED, untouched

`TeacherDetail.tsx` carries a compensation field that **predates ACT-30** and is
left exactly as found. What this act does enforce is that compensation never
appears in the assignment payload or the assignment UI — no salary column, no pay
band, no workload figure. No payroll implication was invented.

### L-1 — `LessonDTO` has no `group_name`: DTO gap, **no migration**

`app/application/teaching/dtos.py:6` exposes `group_id`, `teacher_id` and
`teacher_name` but **no `group_name`**, so a lesson row rendered outside a known
group context cannot name its group without an extra read. The `groups` table
already holds the name — this is a projection gap, not a schema gap. Per "If
schema is sufficient: NO MIGRATION", nothing was migrated and no DTO was widened
in this act.

### Multiple teachers per group: **no ambiguity to report**

The brief instructed a STOP if Product Truth were ambiguous here. It is not.
ACT-28 / GOV-11 ratified multi-assignment as *the* authorized model: three roles,
R12 (one active `PRIMARY` per group per effective time), R4/R5 interval close in
place of deletion, `groups.*` gating, no compensation field, no teacher name in the
payload. Tables shipped in `q1b2c3d4e5f6`. The act implemented the ratified model
as written.

---

## 7. One pre-existing collision resolved

The full frontend suite initially reported `1 failed / 527 passed`:

```
× StatusBadge labels (ACT-03 / P-11) > guard: the map contains no state outside the shipped enums
  → unexpected status label key: INACTIVE
```

This is a collision between **two pieces of pre-existing dirty work**, not
something this act introduced. Unstaged `ui.tsx` added `INACTIVE: 'Inactive'` for
the ADR-037 §5 / ADR-038 §5 lifecycle projection; the untracked
`StatusBadge.test.tsx` guard inventory predates it. Eleven shipped screens render
that badge off an `is_active` flag — including `TeacherDetail.tsx:107`, on this
act's own teacher chain — so **the label is the truthful side and the inventory was
the stale one.** `INACTIVE` was added to `SHIPPED_TOKENS` with the reason recorded
inline. The guard's actual rule ("a label asserts a capability") is unchanged, and
its forbidden list (`OVERPAID`, `OVERDUE`, `EXPIRED`, `ON_HOLD`, `WAITLISTED`,
`REOPENED`, `REQUEUED`) is untouched.

No unrelated modification was reset, cleaned, stashed, checked out or overwritten.
Every dirty file was diff-inspected before editing.

---

## 8. Verification evidence

### Git

```
git status --short      → 473 entries (174 modified, 297 untracked) — pre-existing dirty tree, preserved
git diff --name-only    → 174 files (pre-existing work + this act's targeted changes)
git diff --cached --name-only → 0 files (NOTHING STAGED)
git log -1              → b506d9d0ab37460da4a2221a9a9ec3d4d6631019
                          belhocineabdo32-source, Mon Aug 17 13:01:40 2026 +0100
                          feat(frontend): add UX-03 reception workspace
```

Files this act touched:

```
 M backend/app/api/v1/groups.py
 M backend/tests/api/business/test_enrollments_api.py
 M frontend/src/api/client.ts
 M frontend/src/components/ui.tsx
 M frontend/src/screens/AssessmentsList.tsx
 M frontend/src/screens/GroupDetail.tsx
 M frontend/src/screens/GroupsList.tsx
 M frontend/src/screens/StudentDetail.tsx
 M frontend/src/screens/StudentDetail.test.tsx
 M frontend/src/screens/TeacherDetail.tsx
?? frontend/src/components/StatusBadge.test.tsx
?? frontend/src/screens/GroupsWorkspace.act30.test.tsx
?? frontend/src/screens/TeacherAssignment.act28.test.tsx
?? frontend/src/screens/student360/EnrollmentsTab.tsx
```

(`backend/app/api/v1/enrollments.py` appears modified in the tree from
pre-existing work; this act read it and changed nothing in it.)

### Migrations

```
python -m alembic heads    → b8c9d0e1f2a3 (head)
python -m alembic current  → b8c9d0e1f2a3 (head)
```

`current = head`, 0 pending. **NO MIGRATION CREATED** — the schema was sufficient.

### Backend tests

```
python -m pytest tests/api/business/test_enrollments_api.py -q
  → 55 passed

python -m pytest tests/api/business/test_teacher_assignment_api.py \
                tests/api/business/test_groups_api.py \
                tests/api/business/test_enrollments_api.py \
                tests/api/business/test_admission_api.py -q
  → 371 passed in 117.93s

python -m pytest tests/api -q
  → 1035 passed in 384.46s
```

### Frontend tests

```
npx vitest run src/screens/GroupsWorkspace.act30.test.tsx \
               src/screens/StudentDetail.test.tsx \
               src/screens/TeacherAssignment.act28.test.tsx \
               src/screens/GroupDetail.test.tsx
  → 4 files, 99 passed
    GroupDetail.test.tsx                7
    GroupsWorkspace.act30.test.tsx     13
    TeacherAssignment.act28.test.tsx   15
    StudentDetail.test.tsx             64

npm run test
  → 45 files, 528 passed
```

### Typecheck

```
npm run typecheck   (tsc -b --noEmit)   → clean, no output
```

### Lint

```
npm run lint  →  'eslint' is not recognized as an internal or external command
```

**UNAVAILABLE.** `npm run lint` is declared in `package.json` but eslint is not
installed. No unrelated tooling was installed as part of this act.

---

## 9. Final status

```
GROUPS + TEACHER ASSIGNMENT V2 = IMPLEMENTED (with 1 BLOCKED boundary reported)

Group workflow    = EXACT — finder + 6-section operational workspace, human labels, no UUID labels
Enrollment → Group = EXACT — server-narrowed picker, server-enforced compatibility, no duplicate data entry, no group invention
Teacher Assignment = EXACT — ratified multi-assignment (PRIMARY/CO_TEACHER/SUBSTITUTE, R12), interval close not DELETE, groups.* gating, no compensation
Teacher scope     = BLOCKED — Teacher baseline has no groups.* code, /users/me has no teacher_id, GET /teachers has no user_id filter, no row-level scoping. Requires Product Truth authorization. NOT invented.
Student 360       = EXACT — enrollment → group assign/transfer with named links, no re-entry
Schedule handoff  = EXACT — deep link with ?group_id=, Schedule V2 NOT built (S-4 assigned-vs-effective divergence reported)
Attendance handoff = EXACT — deep link with ?group_id=, Attendance NOT redesigned
Backend           = EXACT — Domain → Repository → Service → API → Authorization → Tests; all mutations gated server-side
API               = EXACT — 3 optional filters added to GET /groups; no duplicate endpoint created
Frontend          = EXACT — no UUID labels, no raw enum tokens, readable empty/loading/error states, no business logic in React
Database          = EXACT — schema sufficient
Migrations        = NONE — current = head = b8c9d0e1f2a3, 0 pending
Tests             = PASS — backend 1035 passed; frontend 528 passed (45 files); 20 new tests this act
Typecheck         = PASS — tsc -b --noEmit clean
Lint              = UNAVAILABLE — npm run lint declared, eslint not installed

STAGED = NONE
COMMIT = NONE
STOP AFTER VERIFICATION.
```
