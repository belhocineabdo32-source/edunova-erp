# EDUNOVA — SCHEDULE INTERIM IMPLEMENTATION REPORT

**Act:** Schedule Interim View — Correctness + UX Repair
**Scope authority:** Product Truth S-1 (interim Saturday-first weekly timetable)
**Baseline audit:** `verification/EDUNOVA_SCHEDULE_V2_RECONSTRUCTION_AUDIT.md`
**Date:** 2026-08-29

---

## 1. S-1 PRODUCT TRUTH — WHAT WAS BUILT

S-1 authorizes an **interim** weekly timetable derived from the **existing**
Lesson data in the Teaching bounded context. That is exactly what
`frontend/src/screens/Schedule.tsx` renders:

- a Saturday → Friday weekly grid over the lessons the server returns for the
  displayed week;
- lesson cards showing subject, program, level, group, teacher, time and status;
- handoffs from a lesson to its group and to the attendance workspace;
- group / teacher / subject view filters;
- week navigation with the displayed week carried in the URL.

It is a **presentation over existing data**. No scheduling bounded context was
created, no domain entity was added, no backend code was modified.

## 2. S-2 BOUNDARIES — WHAT WAS NOT BUILT

S-2 leaves the following NOT_DECIDED. None of them appears anywhere in this
implementation:

| S-2 capability | Status in this act |
|---|---|
| Recurrence engine | NOT IMPLEMENTED |
| Rooms as resources | NOT IMPLEMENTED |
| Holidays | NOT IMPLEMENTED |
| Cancellations | NOT IMPLEMENTED |
| Make-up sessions | NOT IMPLEMENTED |
| Conflict detection | NOT IMPLEMENTED |

The week navigation moves by exactly seven days between two calendar weeks. It
is calendar arithmetic, not a recurrence rule.

---

## 3. DEFECT 1 — TIMESTAMP HANDLING (REPAIRED)

### The defect

`lessons.date`, `lessons.start_time` and `lessons.end_time` are all
`DateTime(timezone=True)` columns
(`backend/app/infrastructure/persistence/teaching/lesson_table.py:23-25`) typed
`datetime | None` on `LessonDTO`. The API therefore serializes all three as
**full ISO-8601 instants** (`2026-08-29T09:00:00+00:00`).

The frontend was reading them as `YYYY-MM-DD` and `HH:MM` — slicing the first
10 or 5 characters, and comparing a serialized instant directly against a day
key. That reads a format the server never sends.

### The repair

All timestamp reading is centralized in `frontend/src/api/lessonTime.ts`:

| Helper | Contract |
|---|---|
| `parseInstant` | Parses the value as an instant; malformed → `null`, never `Invalid Date` |
| `isoDay` | Local calendar day as `YYYY-MM-DD`, built from `getFullYear/getMonth/getDate` |
| `lessonDay` | The local day a lesson falls on (`date`, falling back to `start_time`) |
| `localTime` | `HH:MM` in the local zone |
| `minuteOfDay` | Minutes since local midnight — the within-day sort key; untimed sorts last |
| `timeRangeLabel` | `HH:MM–HH:MM`, or the start alone, or an honest fallback |
| `lessonDateLabel` | `Saturday 14 Mar`, local zone |

`isoDay` deliberately does **not** use `toISOString().slice(0, 10)`: that
returns the **UTC** day, so a 21:00 lesson in Algiers (UTC+1) would bucket into
the previous day for every user east of Greenwich.

### Timezone interpretation

**One interpretation, consistently applied: instants are parsed as instants and
rendered in the browser's LOCAL timezone.** This is the convention every other
dated screen in the application already follows.

This is a **presentation choice, not a business rule**. No school-day boundary,
no cutoff, no fixed offset and no institutional timezone is invented, because
Product Truth states none.

### Test correction

The previous fixtures used `date: '2026-08-29'` and `start_time: '09:00'` —
unrealistic date-only values that the server never produces. Those tests could
not fail on the defect because they fed the screen the very shape the buggy code
assumed.

Every fixture is now built from a local wall-clock moment and serialized to a
timezone-aware instant with a `+00:00` offset, exactly as Python's
`datetime.isoformat()` renders it. The week's last day carries a **19:00**
lesson: in any zone east of UTC+5 that instant falls on the *following* UTC day,
so a UTC-sliced reading drops it out of the week entirely and the test fails.
The fixtures are timezone-relative, so the suite is correct in any `TZ` without
pinning one.

---

## 4. DEFECT 2 — ROOM (BOUNDARY HELD)

`lessons` has **no room column** — confirmed against `lesson_table.py`.

Room exists only as `learning_sessions.room`
(`backend/app/infrastructure/persistence/attendance/learning_session_table.py:26`).
The only field that could tie a session to a lesson is
`learning_sessions.lesson`, which **ADR-032 §9 freezes as FREE TEXT** with no
`lesson_id` identity semantics (R-8: attendance anchors to `learning_sessions`,
NOT to `lessons`).

**Decision: there is no authoritative room for a lesson.** The card renders an
em dash (`—`) in the Room slot.

Held boundaries:

- no lesson ↔ session relationship created;
- no room resource model created;
- no room inferred from `learning_sessions.lesson`;
- the Schedule screen **does not call `/sessions` at all** — asserted by test.

## 5. DEFECT 3 — TEACHER IDENTITY (BOUNDARY HELD)

`teachers.user_id` is the **legacy anchor FK** into the `users` table (ADR-041
RT-4 — a sentinel row nothing authenticates against). `/users/me` returns the
**Identity principal** id. The two identifier spaces are **disjoint**.

The previous default teacher lookup matched the principal id against
`teachers.user_id`. On a real deployment that never fires; when it does fire it
is a **collision, not a person**, and it would silently scope an operator's week
to an unrelated teacher's lessons.

**Decision: no principal → teacher relationship is manufactured. No default is
derived.** The screen:

- does not claim the current user is a teacher;
- does not infer teacher identity;
- shows the normal authorized unscoped view;
- keeps the teacher filter as a plain, fully changeable operator control.

`Schedule.act08.test.tsx` was **inverted**: it previously asserted the invalid
default. It now pins the boundary — a fixture teacher row deliberately carries
the principal's id in `user_id`, and the test asserts the filter stays unset and
the whole authorized week is shown.

## 6. DEFECT 4 — TEACHER PERMISSIONS (BLOCKED, RECORDED)

The `Teacher` baseline role holds exactly six codes
(`backend/scripts/seed_identity_roles.py:250-258`):

`students.view`, `students.update`, `teachers.view`, `attendance.view`,
`teaching.view`, `teaching.update`

Against the six reads the Schedule screen may want:

| Endpoint | Permission | Teacher holds it? |
|---|---|---|
| `/lessons` | `teaching.view` | YES |
| `/teachers/` | `teachers.view` | YES |
| `/groups` | `groups.view` | **NO** |
| `/subjects` | `subjects.view` | **NO** |
| `/programs` | `programs.view` | **NO** |
| `/levels` | `levels.view` | **NO** |

**No permission was added. No role name is hard-coded anywhere in the screen.
Authorization was not weakened.**

Instead, every reference read is gated on the permission its own endpoint
enforces. A slot the principal may not read resolves through `api.noop()` — the
shape is kept, no request is issued, and no 403 is generated. The consequences
are honest and degrade gracefully:

- a Teacher still gets a **working week** (lessons + teacher names, both carried
  on the payload `teaching.view` already returns);
- labels that need an unreadable endpoint render as em dashes;
- a filter the principal cannot populate is **not rendered at all**;
- no error banner is shown for data the principal was never allowed to see.

### BLOCKED

> **Teacher Schedule scope is BLOCKED.** Whether a Teacher principal should see
> group/subject/program/level labels on the timetable — and whether a Teacher's
> week should be scoped to their own lessons at all — requires (a) an
> authorization decision granting reference-read codes, and (b) a ratified
> principal → teacher relationship. Product Truth authorizes neither. This is
> **separate from the Schedule repair** and is not resolved here.

---

## 7. WEEKLY VIEW

- **Saturday-first** week (S-3, Algerian school week): `Sat Sun Mon Tue Wed Thu Fri`.
- The current day is marked `Today` and visually distinguished.
- The week range is labelled in full (`Saturday 29 Aug — Friday 4 Sep 2026`).
- The displayed week is a **bounded server query** (S-6): `?from=` / `?to=` are
  the week's first and last **local** day, inclusive at both ends, matching the
  route contract at `backend/app/api/v1/lessons.py:181-196`. No client-side scan
  of all lessons.
- Cards show: time range, status badge, title, program · level, group, teacher,
  room, and the two handoff actions.
- **No UUIDs** — asserted by test across every identifier in the fixture set.
- **No raw enum tokens** — status renders through `StatusBadge`/`STATUS_LABELS`
  (`SCHEDULED` → `Scheduled`); the test asserts the raw token is absent.
- **No invented values** — missing time reads `Time not set`, missing group /
  teacher / room read `—`.

## 8. WEEK NAVIGATION

`?week=` carries the displayed week's Saturday in the URL, preserving **P-10
(route is state)**. Previous / This week / Next week shift by exactly seven
days. An absent or hand-edited unparseable value degrades to the week containing
today, not to an empty screen.

No recurrence navigation. No scheduling rules.

## 9. RESPONSIVE UX

| Viewport | Layout |
|---|---|
| Desktop | Seven-column Saturday-first weekly grid |
| Tablet | Multi-column grid, reflowed |
| Mobile (≤ 560px) | Single-day list, opened by default |

The mobile default is resolved through `window.matchMedia`, guarded for
environments that do not implement it. A day-tab strip and a "Jump to day"
select let the reader move between days and back to the whole week at any
width — the seven-column grid is never compressed onto a phone.

## 10. FILTERS

Group, Teacher and Subject filters are preserved. All three are **view
refinements over the week the server already bounded** — a narrowing of what is
displayed, never an authorization boundary. No filter issues a new request, and
no business rule is enforced client-side.

Teacher matches on the **effective** teacher (the substitute when one is
recorded), which is the name the card actually shows. The server's own
`?teacher_id=` matches the **assigned** teacher; the two answers differ for a
substituted lesson, and choosing between them is a business rule Product Truth
does not state — so the filter stays consistent with what the operator can see.

A filter whose reference endpoint the principal cannot read is not rendered. No
filter endpoint was invented.

## 11. GROUP HANDOFF

Lesson → Group remains navigable when group identity exists and the principal
holds `groups.view`. The link text is the **human-readable** label
(`ENG-L3-A · English Group A`), never the id. Without `groups.view` the slot
reads `—` and no link is offered.

## 12. ATTENDANCE HANDOFF

Lesson → Attendance is preserved, pointing at
`/attendance/workspace?group_id=…`. It is rendered **only** with
`attendance.view`; without it the action is absent. Attendance was not
redesigned and no attendance data is displayed on this screen.

## 13. RBAC

- Screen gated on `teaching.view`; without it, an honest "No access" empty state.
- Each reference read gated on its own endpoint's permission.
- No role name hard-coded; no permission added; no authorization bypassed.
- Nothing is filtered client-side for security purposes.

## 14. TENANT ISOLATION

Unchanged and untouched. Tenant is resolved **server-side from the JWT**; the
frontend never supplies `tenant_id` as an authority. Every lesson read goes
through the tenant-scoped repository (ADR-028 §9 / ID-008A F4).

## 15. DATABASE & MIGRATIONS

**No schema gap found. No migration created.**

- `lessons.date`, `start_time`, `end_time` = `DateTime(timezone=True)` — the
  existing schema is sufficient for the interim view.
- `lessons` has no room column — this is a **product boundary** (S-2 leaves
  rooms-as-resources undecided), not a schema gap, so nothing is proposed.

```
alembic heads    = b8c9d0e1f2a3 (head)
alembic current  = b8c9d0e1f2a3 (head)
```

---

## 16. TESTS

Three focused suites, **41 tests, all passing**:

| File | Tests |
|---|---|
| `frontend/src/screens/Schedule.test.tsx` | 33 |
| `frontend/src/screens/Schedule.act08.test.tsx` | 6 |
| `frontend/src/screens/Schedule.act09.test.tsx` | 2 |

Required coverage:

| # | Requirement | Covered |
|---|---|---|
| 1 | Real ISO timestamp lesson payload | YES — every fixture is a `+00:00` instant |
| 2 | Correct day bucketing | YES — per-column assertions across the week |
| 3 | Correct displayed local time | YES — `09:00`/`10:30`/`14:00`/`19:00`, raw instant absent |
| 4 | Week navigation | YES — next / previous / this week, with re-query bounds |
| 5 | Saturday-first week | YES — column order asserted `Sat…Fri` |
| 6 | Week boundary behavior | YES — inclusive `from`/`to`; 19:00 Friday edge lesson |
| 7 | Group filter | YES |
| 8 | Teacher filter | YES |
| 9 | Subject filter | YES |
| 10 | Missing room → honest placeholder | YES — em dash asserted on every card |
| 11 | No UUID primary labels | YES — all 11 fixture ids asserted absent |
| 12 | No raw enum labels | YES — `Scheduled` present, `SCHEDULED` absent |
| 13 | Attendance handoff | YES — present with, absent without, `attendance.view` |
| 14 | Group handoff | YES — human-readable link, correct href |
| 15 | Unauthorized teacher data not exposed | YES — no `/teachers` call, no link, no filter |
| 16 | Teacher cannot bypass permissions | YES — gated screen; unreadable endpoints not called |
| 17 | Mobile day-list behavior | YES — narrow viewport opens day list, steps days |
| 18 | Empty day | YES — "No lessons on this day" |
| 19 | Empty week | YES — "No lessons scheduled" |
| 20 | API error state | YES — backend message surfaced through `role="alert"` |
| 21 | Loading state | YES — gated promise, `role="status"` asserted then cleared |

Additional: untimed lesson (no `NaN`), substitute teacher display, filters issue
no new request, no `/sessions` call, teacher-identity collision boundary.

### Verification results

```
Focused Schedule tests   41 passed  (3 files)
Full frontend tests     558 passed  (45 files)
TypeScript (tsc -b)      exit 0
Lint                     UNAVAILABLE
Backend tests            NOT RUN — no backend code changed
```

**Lint = UNAVAILABLE.** `package.json` declares `"lint": "eslint ."`, but
`eslint` is not an installed dependency of the frontend workspace and the
command fails with `'eslint' is not recognized`. No lint configuration is
present. This is a pre-existing condition, not introduced by this act; no
dependency was added to change it.

---

## 17. CAPABILITY MATRIX

| Capability | Backend | API | Frontend | DB | RBAC | Tests | Status |
|---|---|---|---|---|---|---|---|
| Timestamp correctness | UNCHANGED | UNCHANGED | REPAIRED | SUFFICIENT | N/A | 3 | COMPLETE |
| Weekly Saturday-first view | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `teaching.view` | 3 | COMPLETE |
| Bounded week query | UNCHANGED | EXISTING `from`/`to` | IMPLEMENTED | SUFFICIENT | `teaching.view` | 3 | COMPLETE |
| Week navigation (P-10 URL) | N/A | N/A | IMPLEMENTED | N/A | N/A | 2 | COMPLETE |
| Lesson card labels | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | per-endpoint | 4 | COMPLETE |
| Room | NONE | NONE | EM DASH | NO COLUMN | N/A | 2 | BOUNDARY (S-2) |
| Group filter | UNCHANGED | EXISTING | IMPLEMENTED | SUFFICIENT | `groups.view` | 2 | COMPLETE |
| Teacher filter | UNCHANGED | EXISTING | IMPLEMENTED | SUFFICIENT | `teachers.view` | 2 | COMPLETE |
| Subject filter | UNCHANGED | EXISTING | IMPLEMENTED | SUFFICIENT | `subjects.view` | 1 | COMPLETE |
| Group handoff | UNCHANGED | UNCHANGED | IMPLEMENTED | SUFFICIENT | `groups.view` | 2 | COMPLETE |
| Attendance handoff | UNCHANGED | UNCHANGED | PRESERVED | SUFFICIENT | `attendance.view` | 2 | COMPLETE |
| Teacher identity default | NONE | NONE | REMOVED | N/A | N/A | 6 | BOUNDARY HELD |
| Teacher schedule scope | NOT AUTHORIZED | NOT AUTHORIZED | NOT BUILT | N/A | 6 codes insufficient | 2 | **BLOCKED** |
| Responsive day list | N/A | N/A | IMPLEMENTED | N/A | N/A | 3 | COMPLETE |
| Empty / error / loading | N/A | N/A | IMPLEMENTED | N/A | N/A | 4 | COMPLETE |

---

## 18. LIMITATIONS

1. **Teacher Schedule scope is BLOCKED** — requires both an authorization
   decision and a ratified principal → teacher relationship (§6).
2. **Room is permanently an em dash** under S-1. It becomes displayable only if
   Product Truth authorizes rooms as resources (S-2) or an authoritative room
   field is added to the Lesson.
3. **A Teacher principal sees em dashes** for group, subject, program and level
   labels, because the four reference endpoints require codes the baseline role
   does not hold. This is honest degradation, not a repair.
4. **Local-timezone rendering is a presentation convention**, not a ratified
   business rule. If an institutional timezone is ever ratified, `lessonTime.ts`
   is the single place that changes.
5. **The teacher filter matches the effective teacher**, while the server's
   `?teacher_id=` matches the assigned one. The divergence for substituted
   lessons is unresolved because Product Truth does not state which is correct.
6. **Lint is unavailable** — `eslint` is not installed in the frontend workspace.
7. **Lessons with no `date` are never displayed** — the route filters
   `date IS NOT NULL`, so an undated lesson belongs to no week. This is existing
   backend behaviour, not changed here.

---

## FINAL BLOCK

```
SCHEDULE INTERIM = COMPLETE
  (within authorized S-1 scope; Teacher-scope authorization BLOCKED and separate)

Timestamp correctness  = COMPLETE
Weekly view            = COMPLETE
Group view             = COMPLETE
Teacher view           = COMPLETE (as an authorized filter, not a principal identity)
Student view           = NOT IN SCOPE (S-1 authorizes no student-facing timetable)
Room                   = BOUNDARY — no authoritative field; honest em dash
Filters                = COMPLETE (group, teacher, subject)
Attendance handoff     = COMPLETE
Teacher authorization  = BLOCKED (baseline Teacher role cannot read 4 of 6 endpoints;
                         no principal -> teacher relationship exists)

Backend    = UNCHANGED
API        = UNCHANGED
Frontend   = REPAIRED + REBUILT (Schedule.tsx, api/lessonTime.ts)
Database   = UNCHANGED — existing schema sufficient
Migrations = NONE

Tests      = PASS — 41 focused Schedule / 558 full frontend
Typecheck  = PASS
Lint       = UNAVAILABLE (eslint not installed)

STAGED = NONE
COMMIT = NONE
```
