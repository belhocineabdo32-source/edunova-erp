# EDUNOVA — SCHEDULE / TIMETABLE UX IMPLEMENTATION REPORT

**Act:** GO — SCHEDULE / TIMETABLE UX — frontend-first, bounded
**Date:** 21 August 2026 (Africa/Algiers, UTC+01:00)
**Branch:** `feat/frontend-ux-01` @ `b506d9d`
**Scope:** Schedule/Timetable UX only. Finance, Registration/Admission/Enrollment, Academic Catalog/Books, Attendance business logic, Assessments, Teacher Assignment, MAS Import, FNF untouched.
**Alembic head (pre & post):** `d4e5f6a7b8c9` — **UNCHANGED** (no migration)

---

## A. Pre-state (captured pre-flight — no writes)

**Git:** branch `feat/frontend-ux-01`, HEAD `b506d9d`, **staged = NONE**; 133 pre-existing dirty files (branch WIP).

**DB (`EDU001`):** lessons **9** · learning_sessions **3** · groups **7** · teachers **7** · students **20** · enrollments **22** · attendance_records **16**. Alembic head `d4e5f6a7b8c9`.

**Frontend prior state:** `Schedule.tsx` was a **D1 placeholder** — a flat table showing `lesson.topic ?? id.slice(0,8)` and `group_id.slice(0,8)`, with no weekly view, no group timetable, no filters, and no attendance handoff. `GroupDetail.tsx`'s lessons table showed only `# · Topic · Status` and its Students table leaked enrollment/student UUID slices.

## B. Existing contracts (reused — none created)

`GET /lessons` (group_id, lesson_number, level_code, program_code, teacher_id/name, substitute_teacher_id/name, date, start_time, end_time, topic, status, notes) · `GET /sessions` (starts_at, duration_minutes, room, lesson→lesson id) · `GET /groups` · `GET /subjects` · `GET /programs` · `GET /levels` · `GET /teachers` (wrapped `{items}`). Attendance handoff uses the **existing** `/attendance/workspace?group_id=<id>` route. Lesson route `/lessons/:id`. **No `/schedule` `/timetable` `/calendar` endpoint created** — the schedule is derived client-side from lesson/session data.

## C. Schedule UX

Rewrote `Schedule.tsx` as an operational weekly timetable that answers directly: **what's scheduled this week · which group · subject · teacher · day · time · room · status · how to reach attendance.** Weekly view (SAT-first, matching the product week range e.g. "Saturday 22 Aug — Friday 28 Aug"), previous/next week + Today navigation, group/teacher/subject filters, human lesson cards, empty/loading/error/retry states.

## D. Weekly view

- Header: `Schedule` + `‹ Previous Week · Today · Next Week ›` + week range (`Saturday … — Friday …`).
- **Desktop:** 7-column grid (Sat–Fri); each day column lists its lesson cards sorted by time.
- Each **lesson card** shows Subject · Program · Level · Group · Teacher · Time (`09:00–10:30`; "Time not available" if absent) · Room (only when a session provides it) · Status · `Lesson` + `Attendance` actions.
- Valid week nav + "Today" — no calendar dependency added; uses existing design tokens.

## E. Group timetable

`GroupDetail.tsx` lessons section retitled **Schedule** and made human-readable: Day (formatted, e.g. `Tuesday 18 août`) · Time · Topic · Teacher · Room (from the existing session→lesson room map) · Status · `Open`. Supports **Groups → Group Detail → Schedule** for a group's weekly lessons.

## F. Human-readable mappings

- Subject / Program / Level names resolved via existing maps (group→subject→program→level); teacher shown as human name (substitute snapshot preferred, else assigned teacher — no rewrite).
- Group shown as `code · name` (`ENG-L3-A · English Group A`).
- Room shown only where the existing session contract provides it; otherwise `—`.
- Status via the existing `StatusBadge` (existing values only).

## G. UUID audit

Scanned `Schedule.tsx` + `GroupDetail.tsx`. **Fixed two leaks** in GroupDetail's Students table (student fallback → `—` with a `View` link; enrollment UUID `<code>` → human `level_code · level_name` label). **Schedule.tsx** shows no UUID (IDs only in `key=`/state/URLs/`?group_id=`). The only `.slice(0,5)` are **HH:MM** time strings — not identifiers.

## H. Attendance handoff

- Each lesson card shows **[Attendance]** when `attendance.view` → `Link to /attendance/workspace?group_id=<id>` (existing workspace preselects the group). **No attendance redesign, no permission changes.**
- A **[Lesson]** link goes to the existing `/lessons/:id` detail. Hidden for users lacking `attendance.view`.

## I. Responsive behavior

- Desktop: full 7-column weekly calendar.
- Tablet: grid collapses to a 4-column calendar (`@media max-width:900px`).
- Mobile: single-column day list; a **"Jump to day"** selector lets staff view one day as a vertical list (no tiny 7-column calendar on phones). No horizontal table overflow.

## J. Permission behavior

- Gated on the existing **`teaching.view`** (schedule visibility) — no invented `schedule.view`/`schedule.manage`.
- Attendance handoff gated on existing `attendance.view`.
- Users lacking access see a clear "No access" hint.

## K. API usage

All existing contracts only (see §B). Bounded: `GET /groups?limit=100`, `GET /teachers?page_size=100`; lessons/sessions/subjects/programs/levels fetched directly. No new dependency, no new endpoint.

## L. Client-side limits

- The schedule derives from the **bounded/current lesson dataset** returned by the API; no server-side date-filter endpoint is created — it presents the actual dates present in the data.
- **No invented recurrence**: weekly repetition is NOT inferred from a single historical lesson; only actual `lesson.date` values are placed on the calendar.
- **No fabricated time slots / rooms / statuses**: a lesson without a time shows `Time not available`; without a session room shows `—`.

## M. Tests

- **`tsc -b --noEmit` → 0 errors.**
- **`npm test` → 33 files / 262 tests passed** (new `Schedule.test.tsx` with 6 focused tests: weekly header + human card + **no UUID**, attendance handoff present/absent, empty state, mobile day-list, access gate; `GroupDetail.test.tsx` updated to assert human labels + **no UUID** instead of the old id-slice).
- No unrelated tests modified to manufacture green.

## N. DB safety

- **Alembic head unchanged** (`d4e5f6a7b8c9`); no migration, no seed change.
- **All protected counts identical pre→post**: lessons 9 · sessions 3 · groups 7 · teachers 7 · students 20 · enrollments 22 · attendance_records 16.
- **No DB writes from this act or its tests** (tests use isolated fixtures).
- No lesson/session/group/teacher record modified.

## O. Remaining limitations (documented, not hidden)

- Schedule is a **presentation layer over current lesson/session data** — it does **not** compute a recurring/timetable engine; it shows actual dates. (Recurrence generation is a separate concern.)
- **No conflict detection, teacher workload/availability, room availability, or substitute logic** — explicitly out of scope.
- Client joins are **bounded** to the API's current return size; no server-side date-range filter exists.

## P. Final status

```
SCHEDULE:          IMPLEMENTED / VERIFIED (weekly timetable at /schedule)
WEEKLY VIEW:       PRESENT · GROUP TIMETABLE: PRESENT
HUMAN-READABLE:    YES · UUID LEAKS: NONE IN PRIMARY UI
ATTENDANCE:        HANDOFF ONLY — BUSINESS LOGIC UNCHANGED
TEACHER ASSIGNMENT: UNCHANGED · ROOM: DISPLAY ONLY IF EXISTING DATA PROVIDES IT
CONFLICT DETECTION: NOT IMPLEMENTED · WORKLOAD: NOT IMPLEMENTED
FINANCE: UNCHANGED · REGISTRATION: UNCHANGED · ACADEMIC CATALOG: UNCHANGED
DATABASE: UNCHANGED · MIGRATION: NONE · BACKEND: UNCHANGED
API CONTRACT: UNCHANGED · PERMISSIONS: UNCHANGED
STAGED: NONE · COMMIT: NONE
STOP AFTER VERIFICATION
```

Files (working tree, NOT staged/committed):
- `frontend/src/screens/Schedule.tsx` (rewritten — weekly operational timetable)
- `frontend/src/screens/GroupDetail.tsx` (human-readable Schedule + Students tables, no UUID)
- `frontend/src/screens/Schedule.test.tsx` (NEW — 6 focused tests)
- `frontend/src/screens/GroupDetail.test.tsx` (assertions → human labels, no UUID)
- `frontend/src/styles.css` (`.week-grid`, `.lesson-card`, `.day-list` responsive)
- `verification/EDUNOVA_SCHEDULE_TIMETABLE_UX_IMPLEMENTATION_REPORT.md` (this file)