# EDUNOVA — ATTENDANCE V2 IMPLEMENTATION REPORT

**Act:** Attendance V2 — Final Verification Gate
**Scope authority:** Product Truth A-2/A-3/A-4/A-5/A-6, ACT-10 (E-5 bounded roster),
ACT-12 (atomic bulk register), ACT-14 (Student 360 attendance panel), ADR-032
**Date:** 2026-08-29

This report records **verification only**. No application code was changed during
this gate. The one file modified is a test file (§2.1); the reason is stated there.

---

## 1. CURRENT STATE

```
git log -1   = b506d9d0ab37460da4a2221a9a9ec3d4d6631019
               feat(frontend): add UX-03 reception workspace
               belhocineabdo32-source <belhocineabdo32@gmail.com>, Mon Aug 17 13:01:40 2026 +0100

git diff --cached --name-only   = 0 files   (nothing staged)
git diff --name-only            = 176 files (pre-existing unrelated dirty work)
```

Unrelated dirty work is **preserved**. Nothing was staged, committed, stashed or
reverted.

The two Attendance V2 frontend files are **untracked** (`??`), not modified:

| Path | Git state |
|---|---|
| `frontend/src/screens/AttendanceWorkspace.tsx` | untracked (new) |
| `frontend/src/screens/AttendanceWorkspace.test.tsx` | untracked (new) |
| `frontend/src/screens/Attendance.tsx` | **deleted** (legacy surface retired) |
| `frontend/src/screens/Attendance.test.tsx` | **deleted** (legacy suite retired) |

---

## 2. TESTS

### 2.1 One test file was changed — and why

Gate 6 requires confirming that **the correct session is resolved**. No existing
test asserted that: the suite covered saving against a chosen session, but not
that a handed-off group narrows the session list, nor that a link carrying only
`?session_id=` resolves that session together with its own group.

Two tests were added to `AttendanceWorkspace.test.tsx` (16b, 16c). **No
application code was modified** — the assertions passed against the screen as it
already stood, which is what makes them evidence rather than a repair.

### 2.2 Frontend

Focused Attendance suites:

| File | Tests |
|---|---|
| `frontend/src/screens/AttendanceWorkspace.test.tsx` | 19 |
| `frontend/src/screens/SessionForm.test.tsx` | 3 |
| `frontend/src/App.routing.test.tsx` | 1 |

```
Focused Attendance tests    23 passed  (3 files)
Full frontend tests        560 passed  (45 files, 0 failed)
tsc -b --noEmit            exit 0
tsc -b --force             exit 0
Lint                       UNAVAILABLE
```

**Lint = UNAVAILABLE.** `package.json` declares `"lint": "eslint ."`, but `eslint`
is absent from `node_modules`, absent from `node_modules/.bin`, and declared in
neither `dependencies` nor `devDependencies`. Pre-existing condition; no
dependency was added to change it.

### 2.3 Backend

Attendance backend code was **not** changed in this act. The bulk route the
frontend depends on is uncommitted work from an earlier act, so its contract was
verified rather than assumed:

| Suite | Result |
|---|---|
| `backend/tests/api/business/test_attendance_bulk_api.py` | 20 passed |
| `backend/tests/api/business/test_attendance_api.py` + `test_enrollments_api.py` | 73 passed |
| `backend/tests/api/business/test_attendance_actor_rbac.py` | 7 passed |

**The full backend suite was NOT run.** No backend code changed in this act, and
no claim of full-backend verification is made here.

---

## 3. DATABASE

```
python -m alembic heads     = b8c9d0e1f2a3 (head)
python -m alembic current   = b8c9d0e1f2a3 (head)
pending migrations          = 0
```

`current == head`, as expected. The database was **not modified**. No migration
was created; none is needed — attendance writes against the existing
`attendance_records` and `learning_sessions` tables.

---

## 4. UUID AUDIT

Every `.slice(` / `.substring(` / `.substr(` occurrence and every raw-id
interpolation in the Attendance UI, classified:

| Location | Occurrence | Classification |
|---|---|---|
| `AttendanceWorkspace.tsx:251` | `scoped.slice().sort(...)` | **ACCEPTABLE** — array copy before sort. Not a string slice, no identifier involved. |
| `AttendanceWorkspace.tsx:298` | enrollment id inside the attendance request path | **ACCEPTABLE** — id in a request path, never rendered. |
| `AttendanceWorkspace.tsx:577` | `<option key={g.id} value={g.id}>{codeName(g.code, g.name)}</option>` | **ACCEPTABLE** — id is the `value`/`key`; the visible label is code + name. |
| `AttendanceWorkspace.tsx:594` | `<option key={s.id} value={s.id}>{sessionLabel(s)}</option>` | **ACCEPTABLE** — visible label is `Tue 18 Aug 2026 · 10:00–11:30 · R2`. |
| `AttendanceWorkspace.tsx:635` | group `<Link>` whose `to` carries the group id | **ACCEPTABLE** — id in `href`, link text is the group label. |
| `AttendanceWorkspace.tsx:715` | `<tr key={row.enrollment.id}>` | **ACCEPTABLE** — React key, never rendered. |
| `AttendanceWorkspace.tsx:718` | student `<Link>` whose `to` carries the student id | **ACCEPTABLE** — id in `href`, link text is `STU-01 · Student 01`. |
| `SessionForm.tsx:91` | `<option key={g.id} value={g.id}>{g.code} · {g.name}</option>` | **ACCEPTABLE** — id is the `value`; visible label is code + name. |

**No UUID is used as a human-readable label anywhere in the Attendance UI.**
There is no `.slice(0, 8)` and no `.slice(0, 5)` in either file. The comment at
`AttendanceWorkspace.tsx:593` records the prohibition explicitly
(`Never s.id.slice(...)`), and test 4 asserts the canonical UUID pattern is
absent from the rendered document.

**Raw enum tokens:** none rendered. Attendance statuses reach the screen through
`ATTENDANCE_STATUSES` / `attendanceStatusLabel` (`present` → `Present`), and a
recorded row renders through `StatusBadge`, which maps `PRESENT`/`LATE`/`ABSENT`/
`EXCUSED` to `Present`/`Late`/`Absent`/`Excused` via `STATUS_LABELS`
(`components/ui.tsx:78-81`).

---

## 5. ATTENDANCE BOUNDARIES

Verified absent from `AttendanceWorkspace.tsx` and `SessionForm.tsx`:

| Prohibited construct | Present? | Evidence |
|---|---|---|
| Lesson → Attendance domain relationship | **NO** | No `lesson_id` anywhere. The only two `lesson` mentions are comments recording that ADR-032 §9 forbids the join. |
| Room resource model | **NO** | Room is read from `learning_sessions.room`, the column that owns it. No room entity, no room registry. |
| Recurrence | **NO** | No occurrence of `recurrence` / `recurring`. |
| Scheduling engine | **NO** | The screen creates no session timing logic; `SessionForm` writes the fields the route already accepts. |
| Conflict detection | **NO** | No occurrence of `conflict`. |
| Teacher identity inference | **NO** | No `user_id` read. Teachers come from `listGroupTeachers` (ACT-28), which answers *who teaches this group*, not *who is the principal*. |
| Hard-coded role authorization | **NO** | No role name in the screen. Every gate is a permission code via `can(...)`. |
| New attendance permissions | **NO** | `attendance.view` / `attendance.create` / `attendance.record` all pre-exist in `backend/scripts/seed_identity_roles.py:149-151`. |
| Invented business rules | **NO** | No attendance rate, no threshold, no "at risk" flag (A-5 stays NOT_DECIDED). Counts tally on-screen rows only. |

---

## 6. SCHEDULE HANDOFF

```
Schedule  →  /attendance/workspace?group_id=<group>   (Schedule.tsx:334)
          →  AttendanceWorkspace
          →  session chosen from the sessions of THAT group
          →  POST /api/v1/sessions/<session_id>/attendance
```

Schedule hands off **`group_id` only**, because a lesson carries no session
identity — bridging one to the other is exactly the join ADR-032 §9 freezes. The
session is therefore resolved inside the workspace, and both directions are now
covered by test:

- **Group → session (test 16b).** With `?group_id=g1`, the session list offers
  `s1` (that group's session) and **not** `s2` (another group's). A register can
  only be opened for a session belonging to the handed-off group.
- **Session → group (test 16c).** With `?session_id=s1` alone, the group is read
  off the session's **own** `group_id`; the roster is fetched as `?group_id=g1`,
  and the save commits to `/sessions/s1/attendance` — the same session the link
  named.
- **Save anchoring (test 13).** The session id is the request **path**, so one
  register cannot span two sessions.
- **Unresolvable link.** A `session_id` outside the most recent 100 sessions
  produces an honest error naming the cause, not an empty register.

**Session resolution = CORRECT (verified by test, both directions).**

---

## 7. LEGACY ROUTE

```
/attendance  →  <Navigate to="/attendance/workspace" replace />   (App.tsx:128)
```

- `Attendance.tsx` and `Attendance.test.tsx` are **deleted** — the competing
  surface no longer exists as code, not merely as an unreachable route.
- The redirect is `replace`, so the retired path leaves no history entry.
- Every in-app entry point targets the canonical workspace: `AppShell.tsx:67`,
  `Dashboard.tsx:186`, `ReceptionToday.tsx:203`, `GroupDetail.tsx:268,472`,
  `Schedule.tsx:334`, `SessionForm.tsx:71,76,124`.
- Asserted by `App.routing.test.tsx` (ACT-01).

**LEGACY ROUTE = PASS** (redirects to the canonical workspace; no second workflow).

---

## 8. ROSTER CORRECTNESS

**Frontend.** The roster is one bounded server query:
`GET /api/v1/enrollments?group_id=<group>` (`AttendanceWorkspace.tsx:216`). The
unbounded tenant-wide scan is **absent**, and test 16 pins both halves — the
bounded call must carry `group_id`, and a bare `/enrollments` call must not occur
at all.

**Server-side enforcement** (the frontend narrows; the backend decides):

| Invariant | Where | Behaviour |
|---|---|---|
| Group membership | `application/attendance/handlers.py:151` | `enrollment.current_group_id != session.group_id` → 422 `ATTENDANCE_ENROLLMENT_MISMATCH`. A student not in the session's group cannot be recorded. |
| Student membership | `handlers.py:137-139` | Enrollment must exist; attendance anchors to the enrollment, so there is no path to record a student without one. |
| Tenant isolation | `handlers.py:138,141,392` | Enrollment, session and group are each rejected unless `school_id`/`tenant_id` matches the JWT-resolved tenant. A cross-tenant id matches nothing rather than confirming existence (ID-008A F4). |
| Enrollment must be ACTIVE | `handlers.py:143` | Non-ACTIVE → 409. The UI shows such a row as present-but-not-recordable rather than hiding it. |
| Duplicate protection | `handlers.py:157-166` | An existing `(enrollment, session)` record → 409. |
| In-payload duplicate | `handlers.py:298-314` | A repeated enrollment inside one register is refused before anything is written. |
| Atomicity | `handlers.py:320-339` | Any single entry failing refuses the **whole** register: "no attendance was saved". |

Verified by 20 passing tests in `test_attendance_bulk_api.py`, including
`test_group_mismatch_anywhere_writes_nothing` and `test_empty_roster_is_rejected`.

---

## 9. TEACHER BOUNDARY

No Identity-principal → Teacher relationship was attempted, introduced or
implied. The screen never reads `user_id`; the teacher shown is the group's
assigned teacher (ACT-28), which answers a different question.

The baseline `Teacher` role (`seed_identity_roles.py:247-259`) holds six codes:
`students.view`, `students.update`, `teachers.view`, `attendance.view`,
`teaching.view`, `teaching.update` — **`attendance.record` is deliberately
absent**, and `test_attendance_actor_rbac.py` (7 passed) pins that a Teacher
receives 403 on recording while retaining view.

> **TEACHER-SPECIFIC ATTENDANCE SCOPE = BLOCKED.** Scoping a register to "my own
> classes" needs (a) a ratified principal → teacher relationship and (b) an
> authorization decision. Product Truth authorizes neither. Not solved here, and
> not pretended to be.

---

## 10. CAPABILITY MATRIX

| Capability | Backend | API | Frontend | DB | RBAC | Tests | Status |
|---|---|---|---|---|---|---|---|
| Canonical workspace | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.view` | 19 | COMPLETE |
| Legacy route retirement | N/A | N/A | REDIRECT + DELETED | N/A | N/A | 1 | COMPLETE |
| Schedule → workspace handoff | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.view` | 2 | COMPLETE |
| Session resolution (both directions) | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.view` | 3 | COMPLETE |
| Roster resolution (bounded, ACT-10) | UNCHANGED | EXISTING `?group_id=` | IMPLEMENTED | SUFFICIENT | `enrollments.view` | 3 | COMPLETE |
| Status handling | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.record` | 3 | COMPLETE |
| Atomic save (ACT-12) | EXISTING | EXISTING bulk route | IMPLEMENTED | SUFFICIENT | `attendance.record` | 3 + 20 backend | COMPLETE |
| Duplicate protection (A-3) | EXISTING | EXISTING 409 | LOCKED ROWS | SUFFICIENT | N/A | 2 + 20 backend | COMPLETE |
| Session creation | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.create` | 3 | COMPLETE |
| Student 360 attendance panel (ACT-14) | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `attendance.view` | covered in full suite | COMPLETE |
| No derived metrics (A-5) | N/A | N/A | HELD | N/A | N/A | audit §5 | BOUNDARY HELD |
| Lesson ↔ Attendance join | NONE | NONE | NOT BUILT | N/A | N/A | audit §5 | BOUNDARY HELD (ADR-032 §9) |
| Room | UNCHANGED | UNCHANGED | SESSION COLUMN ONLY | EXISTING | N/A | 1 | BOUNDARY HELD |
| Teacher attendance scope | NOT AUTHORIZED | NOT AUTHORIZED | NOT BUILT | N/A | 6 codes insufficient | 7 backend | **BLOCKED** |
| Tenant isolation | ENFORCED | ENFORCED | NEVER SUPPLIED | SUFFICIENT | JWT-resolved | 20 backend | COMPLETE |

---

## FINAL BLOCK

```
ATTENDANCE V2 = COMPLETE
  (within authorized scope; Teacher-specific scope BLOCKED and separate)

Canonical workspace   = /attendance/workspace — the ONLY attendance surface
Legacy route          = PASS — /attendance redirects (replace); legacy screen DELETED
Schedule handoff      = COMPLETE — ?group_id= only; no lesson->session join
Session resolution    = CORRECT — group narrows sessions; session_id resolves its own group
Roster resolution     = BOUNDED SERVER QUERY — ?group_id=; tenant-wide scan ABSENT
Status handling       = COMPLETE — labelled vocabulary; no raw enum tokens
Save                  = ONE ATOMIC POST /sessions/{id}/attendance (ACT-12)
Duplicate protection  = COMPLETE — recorded rows LOCKED client-side; 409 server-side
Student 360           = COMPLETE — ACT-14 panel; reports records, derives nothing
Teacher scope         = BLOCKED — no principal->teacher relationship; not attempted
RBAC                  = per-endpoint permission codes; no role name hard-coded;
                        no permission added
Tenant isolation      = server-side from JWT; frontend never supplies tenant_id

Backend    = UNCHANGED
API        = UNCHANGED
Frontend   = UNCHANGED in this gate (verification only; one test file extended)
Database   = UNCHANGED — existing schema sufficient
Migrations = NONE

Tests      = PASS — 23 focused Attendance / 560 full frontend
             100 backend attendance + enrollment tests passed
             FULL BACKEND SUITE NOT RUN (no backend code changed)
Typecheck  = PASS (tsc -b --noEmit exit 0; tsc -b --force exit 0)
Lint       = UNAVAILABLE (eslint not installed in the frontend workspace)

STAGED = NONE
COMMIT = NONE
```
