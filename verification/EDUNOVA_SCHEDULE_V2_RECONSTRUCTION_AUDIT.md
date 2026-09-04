# EDUNOVA — SCHEDULE V2 RECONSTRUCTION AUDIT

**Mode:** READ-ONLY AUDIT. No code, schema, migration, seed, test, staging or commit changes.
**Date:** 2026-08-29
**Baseline:** Admission V2, RBAC `admission.decide`, Enrollment V2, Groups + Teacher Assignment V2 all verified. Alembic `current = head = b8c9d0e1f2a3`, 0 pending.
**Method:** Product Truth read as an index (§10 SCHEDULE, §9 TEACHER, §11 ATTENDANCE, §21 principles), then targeted source search on `schedule`, `lesson`, `session`, `timetable`, `room`, `recurrence`, `conflict`, `workload`. The repository was not re-read in full.

**Verification honesty:** every finding below is derived from source read in this act. The application was not run and the database was not queried. Where a defect is inferred from serialization contracts rather than observed at runtime, that is stated explicitly.

---

## 0. Headline

Product Truth on Schedule is **unusually unambiguous**, and it says something narrower than "Schedule V2":

- **S-1 is DECIDED**: staff see the week's classes and reach the lesson and attendance from them — as an explicitly **interim, client-derived view**.
- **S-2 is NOT_DECIDED**: the full Scheduling bounded context — recurrence, rooms as resources, holidays, cancellations, make-up sessions, conflict detection — was *designed in T1/T2 and never authorized*. Product Truth adds the warning verbatim: *"Do not confuse it with the interim view."*

So the authorized Schedule product is a **read-only weekly presentation over existing Lesson and LearningSession data**, not a scheduling engine. The previous implementation being "below the intended product design" is real, but the shortfall is **not** missing recurrence or conflict detection — those are forbidden. The shortfall is that the interim view **silently misreads the live data model in four places**, and that one Product-Truth-DECIDED item (P-10, route-as-state for the schedule week) was never implemented.

A dormant, fully-unwired `app/domains/scheduling/` package exists (839 lines) containing exactly the S-2 machinery — a recurrence generator, holidays, room availability, conflict errors. **It must not be revived by this or any act without explicit authorization.**

---

## 1. Original intended Schedule UX — **PARTIAL**

Two distinct intents exist in the record and must not be merged.

**Intent A — the interim view (AUTHORIZED).** Product Truth S-1/S-3 and Blueprint V2 §12: a Saturday-first weekly view over lessons and sessions, from which staff reach the lesson and the attendance workspace. The Aug-21 act (`verification/EDUNOVA_SCHEDULE_TIMETABLE_UX_IMPLEMENTATION_REPORT.md`) built exactly this and recorded its own limits candidly in §L and §O: *"no invented recurrence"*, *"no fabricated time slots / rooms / statuses"*, *"no conflict detection, teacher workload/availability, room availability, or substitute logic — explicitly out of scope."*

**Intent B — the Scheduling BC (NEVER AUTHORIZED).** Traced to BD-006 / "ADR-014" and `GROUP_AGGREGATE_SPEC` via `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md:33`: *"Scheduling is a separate Bounded Context; sessions/operations Scheduling-owned … erp `domains/scheduling` exists; the operational `/sessions` API is Attendance-owned per ADR-032 … no scheduling API."*

Note that **ADR-014 does not exist in the repository** — `docs/architecture/adr/` runs ADR-025→ADR-045 and contains no ADR-014, and no `GROUP_AGGREGATE_SPEC` file is present. Intent B's authorizing documents are cited but absent. `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md:290` places "scheduling BC" under **DEFERRED**, and §28 records schedules as *"NOT configurable today"*.

**Classification PARTIAL:** Intent A is recoverable and precise. Intent B is recoverable only as a *direction*, its ADR is missing, and it is formally NOT_DECIDED.

---

## 2. Current implementation — **PARTIAL**

`frontend/src/screens/Schedule.tsx` (359 lines) is a genuine weekly operational view: Saturday-first 7-column grid, previous/Today/next navigation, week-range header, group/teacher/subject filters, human lesson cards (subject · program · level · group · teacher · time · room · status), `Lesson` and `Attendance` actions, and loading/empty/filtered-empty/error states. `GroupDetail.tsx` carries a per-group **Schedule** section. `AppShell.tsx:66` routes `/schedule` behind `teaching.view`.

Structurally this matches Intent A. Four production defects sit underneath it (§6, §7, §8, §10, §18 below): **D-1** room joined on a free-text field, **D-2** timestamps treated as date-only strings, **D-3** the teacher default comparing two different identifier spaces, **D-4** an unpermissioned fan-out that breaks the Teacher persona. Each is masked by a test fixture that supplies a shape the API does not produce.

---

## 3. Product Truth requirements — **EXACT**

`verification/EDUNOVA_PRODUCT_TRUTH_V3.md:422-431` is complete and explicit:

| # | Requirement | Product Truth status | This audit's finding |
|---|---|---|---|
| S-1 | Staff see the week's classes and reach lesson + attendance | DECIDED, implemented (interim) | Implemented, defective (§2) |
| S-2 | Full Scheduling BC — recurrence, rooms as resources, holidays, cancellations, make-up, conflict detection | **NOT_DECIDED** | Dormant code exists, unwired (§9, §15) |
| S-3 | Week starts Saturday | DECIDED, implemented | **EXACT** — `Schedule.tsx:31-42` |
| S-4 | Teacher default "my lessons" filter | MISSING (UX only) | Reported implemented (ACT-08); **cannot resolve in production** (§10, D-3) |
| S-5 | Client week-scan caps at 100 lessons | Known bound | Bound survives as `limit=100` (§8) |
| S-6 | Server-side `?from=&to=` filter | MISSING → implemented (ACT-09) | **EXACT** backend; client consumes it (§8) |

One further **DECIDED and unimplemented** requirement lives outside §10 and is directly in scope: **P-10** (`:818`) — *"Route is state — catalog view, **schedule week**, Student 360 tab live in the URL"* — **DECIDED, not implemented**. The displayed week is component state (`Schedule.tsx:103-107`), so a schedule week cannot be linked, bookmarked, shared or restored on refresh. This is the clearest genuine Product-Truth gap in the current Schedule.

---

## 4. Current data model — **EXACT** (and deliberately separated)

Two live tables, owned by two different bounded contexts, and the separation is intentional.

**`lessons`** — Teaching BC (`app/infrastructure/persistence/teaching/lesson_table.py`):
`group_id`, `lesson_number`, `unit_number`, `level_code`, `program_code`, `teacher_id`, `teacher_name`, `date` **DateTime(timezone=True)**, `start_time` **DateTime(timezone=True)**, `end_time` **DateTime(timezone=True)**, `topic`, `materials_covered`, `teacher_notes`, `substitute_teacher_id`, `substitute_teacher_name`, `postponement_reason`, `cancellation_reason`, `status`, `unit_last_lesson_number`, `level_last_lesson_number`, `version`. **There is no `room` column.**

**`learning_sessions`** — Attendance BC (`app/infrastructure/persistence/attendance/learning_session_table.py`):
`school_id`, `group_id`, `starts_at` **DateTime**, `duration_minutes`, `room` VARCHAR(100), `lesson` **VARCHAR(255)**, `homework`, `notes`, `tenant_id`, `version`.

The aggregate docstring (`app/domains/attendance/entities/learning_session.py:22-30`) is decisive: *"Scheduling row only — no state machine (ADR-032 §5) … `lesson` is **free-text** (production VARCHAR(255)) — no `lesson_id` identity semantics (vocabulary freeze §9; R-8: attendance anchors to `learning_sessions`, NOT `lessons`). `starts_at` is a datetime — NOT a date (island concept rejected)."*

**No scheduling tables exist**: no `schedules`, `time_slots`, `holidays`, `teacher_replacements`, `room_replacements`, and no rooms entity. `app/infrastructure/persistence/` and `app/application/` both contain **no `scheduling` package** — the dormant domain has no persistence and no application layer.

---

## 5. Group → Teacher → Schedule relationship — **WRONG_MODEL**

The Schedule sources the teacher from the **lesson row**: `teacherName: l.substitute_teacher_name ?? l.teacher_name ?? '—'` (`Schedule.tsx:214`). That is a denormalized name snapshot carried on `lessons`, written at lesson creation (`LessonCreate.teacher_name` is a required field) and overwritten by `PUT /lessons/{id}/teacher`.

Meanwhile ACT-28 / GOV-11 ratified `teacher_group_assignments` (`app/infrastructure/persistence/teacher_assignment/tables.py:45-53`: `group_id`, `teacher_id`, `role`, `effective_from`, `effective_to`) as **the** authorized owner of the teacher↔group relationship, with roles `PRIMARY | CO_TEACHER | SUBSTITUTE` and R12 (one active PRIMARY per group per effective time).

**The Schedule never consults it.** The authorized chain is `GROUP → TEACHER ASSIGNMENT → teacher`; the Schedule implements `LESSON → teacher_name string`. Consequences: a group whose PRIMARY assignment changed shows the old name on every previously created lesson; co-teachers and substitutes recorded as *assignments* are invisible; and the lesson's own substitute field is a second, competing substitute concept.

**WRONG_MODEL**, and reconciling it is a **product decision, not a repair**: which of the two is authoritative for a timetable cell is not stated anywhere in Product Truth. Do not resolve it by inventing a precedence rule.

---

## 6. Lesson / session distinction — backend **EXACT**, frontend **WRONG_MODEL**

The four concepts the brief warns against confusing are genuinely distinct here, and the architecture separates them deliberately:

| Concept | Live representation | Owner |
|---|---|---|
| **Lesson** | `lessons` row — curriculum position (`lesson_number`, `unit_number`) with a teaching lifecycle (`SCHEDULED → IN_PROGRESS → COMPLETED`, plus cancel/postpone/reschedule) | Teaching BC |
| **Session** | `learning_sessions` row — a dated, timed, roomed occurrence with **no state machine** (ADR-032 §5) | Attendance BC |
| **Attendance event** | `attendance_records` row — `(enrollment_id, session_id, status)` | Attendance BC |
| **Schedule occurrence** | **Does not exist as a first-class concept.** The dormant `Session` entity in `domains/scheduling` would be it; it is unwired | — (S-2, NOT_DECIDED) |

`governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md:267` states the boundary: *"Teaching → Attendance: **SUPERSEDED** (ADR-032: attendance anchors to `learning_sessions`, not lessons; **no lesson bridge**)."*

**Defect D-1 (WRONG_MODEL).** Both `Schedule.tsx:192-195` and `GroupDetail.tsx` build a room map keyed by lesson id from the session's `lesson` field:

```
for (const sess of sessions) {
  if (sess.lesson) roomByLesson.set(sess.lesson, sess.room ?? '')
}
```

then read it as `maps.roomByLesson.get(l.id)`. This treats `learning_sessions.lesson` as a **lesson foreign key**. It is free text with *"no `lesson_id` identity semantics"* under an explicit ADR-032 §9 vocabulary freeze, and `SessionForm.tsx:108-109` confirms the operator types it into a plain 255-char text input labelled "Lesson". The frontend has re-created the *"no lesson bridge"* that ADR-032 rejected — informally, and through a free-text field.

`Schedule.test.tsx:37` seeds `lesson: LESSON` (a lesson id), which is why the tests pass. In production the map key is whatever a receptionist typed, so **room resolves only by accident** and could attach the wrong room to a lesson if a typed string happens to equal a lesson id.

---

## 7. Room representation — **PARTIAL / WRONG_MODEL**

Room exists, so per the brief it should be displayed — and it is (`Schedule.tsx:259`, `GroupDetail.tsx:425`), display-only, with `'—'` when absent. That part is correct and no room management was invented.

Three problems, none requiring an invented rule to state:

1. **The join is wrong** — D-1 above.
2. **Room is gated behind an attendance permission.** Room lives only on `learning_sessions`, exposed by `GET /sessions`, which is gated `require_permission("attendance.view")` (`app/api/v1/attendance.py:208-210`). A scheduling field is therefore invisible to anyone holding `teaching.view` alone.
3. **The room source is silently truncated.** `GET /sessions` has **no group or date filter** and paginates `limit` default **20** (max 100). `Schedule.tsx:119` requests `/sessions` with no `limit`, so at most **20 sessions** ever reach the client regardless of the week displayed. Beyond 20 live sessions, rooms silently vanish from the timetable.

Rooms as *resources* (availability, conflicts, replacement) are S-2 **NOT_DECIDED** — correctly absent. The dormant BC contains `check_room_availability` and `RoomReplacement`; both must stay dormant.

---

## 8. Time representation — **WRONG_MODEL**

`lessons.date`, `start_time` and `end_time` are all `DateTime(timezone=True)`. The repository states it plainly (`lesson_repository.py:41-44`): *"`date_to` is expanded to the start of the following day so a lesson at any time on that day is inside the range (**the column is a timestamp, not a date**)."* `LessonDTO` types all three as `datetime | None`, so `GET /lessons` serializes them as full ISO-8601 datetimes.

The client treats them as pre-formatted strings:

- **Day bucketing** (`Schedule.tsx:239-240`): `filtered.filter((l) => l.date === isoDay(dayDate))` compares an ISO **datetime** to `'YYYY-MM-DD'`. These are never equal.
- **Time label** (`Schedule.tsx:71-75`): `start.slice(0, 5)` on an ISO datetime yields `'2026-'`, not `'09:00'`.
- **Group timetable** (`GroupDetail.tsx:20-27`): `new Date(\`${d}T00:00:00\`)` on a full datetime is `Invalid Date`, and the guard returns the **raw string** `d` — printing a machine timestamp as the primary date label.

Inferred consequence, not observed at runtime: the week grid renders every day column as `—` while the filtered set is non-empty (so neither the empty state nor the filtered-empty state appears either), and times/dates read as fragments. `Schedule.test.tsx:23` seeds `date: T_DAY(0)` (date-only) and `start_time: '09:00'` — shapes the API does not return — which is why 45 test files pass over a broken read. **This is the single highest-value finding for a reconstruction act, and it needs a short live confirmation against the 9 live lessons before any repair.**

Also unresolved by Product Truth: `lessons` has `date` *and* `start_time` as separate timestamps with no stated relationship, `end_time` is optional, and `learning_sessions` uses `starts_at` + `duration_minutes` instead. Which representation a timetable cell is authoritative on is **not defined**.

**S-5 bound survives:** `Schedule.tsx:157` sends `limit: 100` and the route caps `le=100`, so a week with more than 100 lessons truncates silently. Nine lessons live — disclosed, no current risk.

---

## 9. Recurrence representation — **MISSING** (live) / **BLOCKED** (authorization)

No recurrence exists in live code or schema, correctly. `Schedule.tsx:22-24` states it: *"No new endpoint, no invented recurrence."* Only actual `lesson.date` values are placed on the calendar.

A complete recurrence engine sits dormant in `app/domains/scheduling/entities/schedule.py:38-100` — `generate_sessions(start_date, end_date, group_id, teacher_id, room, session_duration_minutes=90)`, iterating days, skipping holidays, matching `TimeSlot.day`. Alongside it: `TimeSlot`, `Holiday(is_recurring_yearly)`, `SessionStatus` with `MAKEUP`/`CARRIED_FORWARD`, `SessionType`, `create_makeup_session`, `create_carry_forward`, `TeacherReplacement`, `RoomReplacement`, `SessionConflictError`, and abstract `SchedulePolicy` / `HolidayPolicy` / `SchedulingDomainService` / `ScheduleRepository`.

It is **entirely unwired**: a search for `domains.scheduling` importers returns only the package's own modules and one unrelated shared-repository test. No table, no mapper, no handler, no route.

This package *is* S-2. Product Truth marks S-2 **NOT_DECIDED** and warns against confusing it with the interim view; ACT-09's non-goals (`EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md:594`) add that the BC *"must not be approached under cover of a date filter."* **BLOCKED — reviving it requires authorization, not implementation.** One observation for whoever authorizes it: its `DayOfWeek` valid-value tuple and `generate_sessions` day map are Monday-first, while S-3 fixes the product week as Saturday-first; that mismatch should be settled in the authorizing decision, not in code.

---

## 10. Teacher schedule — **BLOCKED**

S-4 (teacher default "my lessons") is recorded as implemented by ACT-08. **It cannot resolve in production.** `Schedule.tsx:174-177`:

```
const myTeacherId = useMemo(
  () => teachers.find((t) => t.user_id && t.user_id === user?.user_id)?.id ?? '',
  [teachers, user?.user_id],
)
```

`user.user_id` comes from `/users/me` — the **Identity** principal (`identity_users`). `teacher.user_id` is something else entirely. `app/api/v1/teachers.py:131-141` describes it as *"the `users` row that satisfies the legacy `teachers.user_id` FK and the NOT NULL `password_hash` column (non-verifiable sentinel). **Nothing authenticates against it** (Identity owns credentials)"*, and `:189-196` confirms *"`user_id` stays the legacy anchor FK."* Provisioning creates **two separate rows** — an identity user (`user_dto.id`, used for activation and role assignment) and a legacy anchor (`user = anchor.create_anchor_user(...)`, `:414`) — and stores the **anchor's** id on the teacher (`:423`).

So the comparison is across two disjoint identifier spaces and **never matches**. `Schedule.act08.test.tsx:41,49` sets the teacher's `user_id: 'u1'` and `/users/me`'s `user_id: 'u1'`, equating them in the fixture; the tests are green over dead production code.

**This independently confirms and widens the T-6 teacher-scope BLOCK** recorded in the ACT-30 report. There is no principal→teacher link anywhere: `/users/me` carries no `teacher_id`, `GET /teachers` accepts only `page`/`page_size`/`search` (`teachers.py:454-461`) with no `user_id` filter, the Teacher baseline role holds six codes with no `groups.*`, and no row-level scoping exists.

Per the brief this must **not** be solved indirectly through Schedule. `current_user → teacher` is not supported by the authorization model, and manufacturing it here would create teacher ownership by side effect.

Also note the filter that does exist matches by **name**, not id (`Schedule.tsx:220-233`), comparing a constructed `first last` string against the lesson's *effective* teacher (`substitute_teacher_name ?? teacher_name`) — so two teachers sharing a name collide, and the client never sends `?teacher_id=` at all, while the server's filter matches the **assigned** `teacher_id` (`lesson_repository.py:155-171`). Assigned-vs-effective is the divergence already recorded in the ACT-30 report; picking one is a business rule Product Truth does not state.

---

## 11. Group schedule — **PARTIAL**

A per-group Schedule section exists on `GroupDetail.tsx` (Day · Time · Topic · Teacher · Room · Status · Open) and ACT-30 confirmed it as one of the six named group-workspace sections, reading `GET /lessons?group_id=` server-side. Structurally correct and permission-aware.

It inherits **D-1** (room join) and **D-2** (date/time rendering — here degrading to a raw ISO string as the primary date label). It also inherits the L-1 DTO gap from the ACT-30 report: `LessonDTO` carries `group_id` but no `group_name`.

Group-level schedule **configuration** (a group owning its time slots) is `BACKEND_MISSING/DESIGNED` throughout the governance record and belongs to S-2 — out of scope.

---

## 12. Student schedule — **UNKNOWN** (requirement) / **MISSING** (implementation)

No student timetable surface exists: no schedule or lesson tab under `frontend/src/screens/student360/`, and no student-scoped lesson query on the backend.

More importantly, **Product Truth does not require one.** §10 has no student-schedule row; §16 S360 requirements do not name a timetable; the enrollment→group→lesson chain would make one derivable, but deriving it means choosing whether a student's schedule follows current group membership, historical membership, or effective enrollment dates — none of which is stated.

Per the brief's instruction, this is **UNKNOWN**, not a gap to close. Do not invent it.

---

## 13. Schedule → Attendance handoff — **EXACT**

Each lesson card renders `Link to /attendance/workspace?group_id={l.group_id}` behind `attendance.view` (`Schedule.tsx:263-265`), landing on the shipped workspace, which preselects the group. `AttendanceWorkspace.test.tsx` exercises `?group_id=` throughout. No attendance redesign, no permission change, no business logic in the Schedule.

The handoff is **group-scoped, not occurrence-scoped** — deliberately. Attendance anchors to `learning_sessions`, not `lessons` (ADR-032 R-8, *"no lesson bridge"*), so a lesson card cannot hand off to "this lesson's attendance" without inventing the bridge ADR-032 rejected. **Preserve this.** Anyone reading the group-wide landing as a defect should read §6 first.

---

## 14. Schedule → Teacher workspace handoff — **BLOCKED**

There is no Teacher workspace to hand off to. `EDUNOVA_PRODUCT_TRUTH_V3.md` §21.2 records "Teacher's day" as MISSING; ACT-08's non-goals state it *"does not create a Teacher workspace … blocked by GOV-07."* The ACT-30 report closed the same boundary as BLOCKED, and §10 above confirms the missing principal→teacher link is the root cause rather than a UI omission.

Schedule may continue to *display* teacher information according to existing permissions. It must not become the teacher's scoped workspace.

---

## 15. Conflict detection — **BLOCKED**

Nothing live detects a conflict: no double-booking check on teacher, group or room; no overlap validation on lesson create or reschedule. `POST /lessons` and `POST /lessons/{id}/reschedule` accept any date/time.

The dormant BC holds the pieces — `SessionConflictError`, `ScheduleRepository.check_room_availability(...)`, and `TimeRange.overlaps_with(...)` (`value_objects/time_range.py`) — all unwired.

S-2 lists conflict detection among the NOT_DECIDED items. **BLOCKED.** No conflict rule may be invented, and the brief forbids it explicitly. What "conflict" even means here is undecided: with room on `learning_sessions` and time on `lessons`, and no relationship between them (§6), the system currently cannot express "two lessons in one room" at all.

---

## 16. Workload — **UNKNOWN**

No workload concept exists anywhere: no hours aggregation, no maximum-groups-per-teacher, no availability calendar, no teaching-load figure. `governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md:18` lists a "Scheduling 2" policy count but the parameters are recorded as OPEN, and no `POLICY_CATALOG.md` file is present in `governance/`.

Product Truth defines **no** workload rule. The ACT-30 brief forbade inventing workload limits and the ACT-30 report honoured that; `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md:1093` reinforces it (*"No compensation, rate, payroll or salary … No scheduling logic. No conflict detection"*). Compensation is separately CONFLICT/NOT_DECIDED (T-7, T-8/GD-6).

**UNKNOWN — no rule to implement, and none to infer.**

---

## 17. Capacity — **UNKNOWN** (in the Schedule context)

G-2/G-7 are NOT_DECIDED: capacity is the declared `min_capacity–max_capacity` only, never occupancy, as re-confirmed by the ACT-30 report. Nothing in Product Truth gives capacity a **schedule-side** meaning — no seats-per-occurrence, no room capacity, no attendance-expected count. The Schedule correctly displays no capacity figure.

**UNKNOWN.** Do not introduce a capacity policy through a timetable.

---

## 18. Permissions — **PARTIAL**

What is right: the Schedule is gated on the existing **`teaching.view`** (`AppShell.tsx:66`, `Schedule.tsx:92`); the attendance handoff on `attendance.view`; **no `schedule.*`, `timetable.*`, `room.*` or `workload.*` code was invented** — a seed search confirms none exist. `GET /lessons` and every mutation are permission-gated server-side.

**Defect D-4 — the fan-out breaks the Teacher persona.** `Schedule.tsx:114-144` gates only on `teaching.view`, then unconditionally fetches six endpoints whose gates are:

| Read | Gate | Teacher (6 codes) holds it? |
|---|---|---|
| `GET /lessons` | `teaching.view` | Yes |
| `GET /sessions` | `attendance.view` | Yes |
| `GET /teachers` | `teachers.view` | Yes |
| `GET /groups` | `groups.view` | **No** |
| `GET /subjects` | `subjects.view` | **No** |
| `GET /programs` | `programs.view` | **No** |
| `GET /levels` | `levels.view` | **No** |

The Teacher baseline is exactly `students.view`, `students.update`, `teachers.view`, `attendance.view`, `teaching.view`, `teaching.update` (`seed_identity_roles.py:247-259`). Four reads return 403, and the code does `if (failed.length > 0) setError(...)` — so a Teacher opening `/schedule` gets an **error banner built from concatenated 403 messages**. Even suppressed, every group/subject/program/level label would collapse to `—`, since those maps drive the entire card body.

The persona Product Truth most associates with a timetable (T-6, S-4, J11) cannot usefully open the Schedule. Note the correct fix is a **degradation** decision — render what the principal may read and omit the rest, as ACT-30 did with em dashes — **not** broadening the Teacher role, which would be an unratified permission change (R-8).

Secondary: room requires `attendance.view` (§7).

---

## 19. Tenant isolation — **EXACT**

Every read is tenant-scoped in the repository, never by client-supplied id. `SqlAlchemyLessonRepository(db, tenant_id=tenant_id)` is constructed from `Depends(get_current_tenant)`; `_probe_owned` implements the ID-008A F4 pattern so cross-tenant access yields **403, not data** (`lessons.py:125-139`); the ACT-09 date filter documents that the bounds *"narrow the result — they never widen tenant scope"* (`lessons.py:205-209`). Learning sessions go through a tenant-scoped repository with `tenant_id` NOT NULL on the table. The client never sends `tenant_id` (`SessionForm.tsx:10`: *"No tenant_id ever sent"*).

No isolation gap found in the Schedule chain.

---

## 20. Mobile / responsive UX — **PARTIAL**

`styles.css` collapses `.week-grid` from 7 columns to 4 at `max-width: 900px` and to 1 at `max-width: 640px`, with `.lesson-card` and `.day-list` styling present — no horizontal table overflow.

But the mobile **day list** is not responsive: it is driven by `dayFilter` component state through a manual "Jump to day" `<select>` (`Schedule.tsx:329-356`), so a phone user lands on a single-column stack of all seven days and must choose a day by hand. The Aug-21 report described the intent as *"Mobile: single-column day list; a 'Jump to day' selector"* — the selector shipped, the automatic day view did not.

Product Truth does not mandate a mobile day view; Blueprint §9 records responsive polish as P3 (*"icon-only sidebar no tooltips; compact touch targets"*). So the requirement is **UNKNOWN** and the implementation **PARTIAL**. Also relevant: with the week held in component state rather than the URL (P-10, §3), refreshing on mobile silently returns the user to the current week.

---

## Expected UX investigation — what Product Truth actually requires

Determined from the record, not from the current UI.

| Surface | Required by Product Truth? | Evidence | Implementation |
|---|---|---|---|
| **School-wide timetable** | **YES — DECIDED** | S-1; Blueprint V2 §12 | PARTIAL (defective, §2) |
| **Week view** | **YES — DECIDED** | S-1 + S-3 (Saturday-first) | EXACT |
| **Teacher timetable** | Intent DECIDED, implementation MISSING | T-6, S-4, J11 | **BLOCKED** (§10) |
| **Group timetable** | YES — as a group-workspace read section | Blueprint J3; ACT-30 six sections | PARTIAL (§11) |
| **Student timetable** | **NOT DEFINED** | absent from §10 and §16 | **UNKNOWN** — do not build (§12) |
| **Day view** | Not defined | — | PARTIAL (manual selector) |
| **Mobile day list** | Not defined (P3 polish only) | Blueprint §9 | PARTIAL (§20) |
| **Filters** | Only the S-4 teacher default is named | S-4 | PARTIAL — group/subject filters are act-added convenience; teacher default is dead (§10) |
| **Search** | **NO — and warned against** | Blueprint §9 / S-9: backend ignores `search`, *"UI implies filtering that does not happen"* | **EXACT — correctly absent.** Do not add one |
| **Navigation** | Week must live in the URL — **DECIDED** | **P-10** | **MISSING** (§3) — the clearest real gap |
| **Lesson details** | YES | S-1 (*"reach the lesson"*) | EXACT — `/lessons/:id` |
| **Attendance handoff** | YES | S-1 (*"and attendance"*); §11 A-4 | EXACT (§13) |

---

## Database — is the current schema sufficient?

**For the authorized scope (S-1, S-3, S-6, P-10): YES. No migration is needed, and none was created.**

`lessons` carries group, teacher, date, times, topic and status; `learning_sessions` carries group, start, duration and room; `GET /lessons` already filters by group, teacher, status and inclusive date range in SQL. Every defect in §6–§8, §10 and §18 is a **frontend read/permission defect or a DTO projection gap** — not a missing column. The ACT-30 L-1 finding is unchanged: `LessonDTO` has no `group_name` though `groups` holds the name, which is a projection gap.

**For S-2: BLOCKED by governance before it is blocked by schema.** Were it ever authorized, the schema gap would be total — no `schedules`, `time_slots`, `holidays`, `teacher_replacements`, `room_replacements`, no rooms entity, and no persistence or application layer for the dormant domain. That gap must not be measured further, let alone closed, until S-2 is decided.

---

## Governance boundaries reached in this audit

1. **S-2 (Scheduling BC)** — NOT_DECIDED. Recurrence, rooms-as-resources, holidays, cancellations, make-up sessions, carry-forward and conflict detection are all forbidden. Dormant code exists and is a live temptation; it must stay dormant.
2. **T-6 / teacher scope** — BLOCKED, and confirmed independently here: `teachers.user_id` is a legacy anchor FK, not the Identity principal, so no principal→teacher link exists at all. Must not be resolved through Schedule.
3. **Teacher-vs-lesson authority for a timetable cell** (§5) — undefined. `teacher_group_assignments` (ratified) versus `lessons.teacher_name` (in use) needs a decision; so does assigned-vs-effective teacher.
4. **Lesson↔session relationship** (§6) — ADR-032 §9 froze `learning_sessions.lesson` as free text with no identity semantics. Any authorized way to attach a room to a lesson is a **vocabulary change requiring governance**, not a frontend fix.
5. **Time authority** (§8) — which of `lessons.date`/`start_time`/`end_time` or `learning_sessions.starts_at`/`duration_minutes` a timetable cell is authoritative on is undefined.
6. **Workload (§16), conflict rules (§15), capacity-in-schedule (§17), student timetable (§12)** — no Product Truth rule. UNKNOWN. Nothing to infer.
7. **Permission degradation policy (§18)** — that Schedule should degrade rather than error for a principal lacking label permissions follows existing precedent (ACT-30 em dashes); broadening the Teacher role instead would be an unratified permission change.

---

## Summary classification

| # | Capability | Classification |
|---|---|---|
| 1 | Original intended Schedule UX | **PARTIAL** |
| 2 | Current implementation | **PARTIAL** |
| 3 | Product Truth requirements | **EXACT** |
| 4 | Current data model | **EXACT** |
| 5 | Group → Teacher → Schedule relationship | **WRONG_MODEL** |
| 6 | Lesson / session distinction | **EXACT** (backend) / **WRONG_MODEL** (frontend) |
| 7 | Room representation | **PARTIAL / WRONG_MODEL** |
| 8 | Time representation | **WRONG_MODEL** |
| 9 | Recurrence representation | **MISSING** (live) / **BLOCKED** (S-2) |
| 10 | Teacher schedule | **BLOCKED** |
| 11 | Group schedule | **PARTIAL** |
| 12 | Student schedule | **UNKNOWN** |
| 13 | Schedule → Attendance handoff | **EXACT** |
| 14 | Schedule → Teacher workspace handoff | **BLOCKED** |
| 15 | Conflict detection | **BLOCKED** |
| 16 | Workload | **UNKNOWN** |
| 17 | Capacity | **UNKNOWN** |
| 18 | Permissions | **PARTIAL** |
| 19 | Tenant isolation | **EXACT** |
| 20 | Mobile / responsive UX | **PARTIAL** |

**Defect register (all source-derived, none requiring an invented rule):**

| ID | Defect | Class | Masked by |
|---|---|---|---|
| D-1 | Room joined on `learning_sessions.lesson`, a free-text field with no identity semantics (ADR-032 §9) | WRONG_MODEL | `Schedule.test.tsx:37` seeds a lesson id |
| D-2 | `lessons.date/start_time/end_time` are timestamps, read as `'YYYY-MM-DD'` / `'HH:MM'` strings | WRONG_MODEL | fixtures seed date-only + `'09:00'` |
| D-3 | Teacher default compares `teachers.user_id` (legacy anchor FK) with the Identity principal id | BLOCKED | `Schedule.act08.test.tsx:41,49` equates them |
| D-4 | Six-endpoint fan-out gated only on `teaching.view`; four reads 403 for a Teacher → error banner | PARTIAL | tests grant all permissions |
| D-5 | `/sessions` unfiltered, default `limit=20`, requested with no limit → rooms silently truncate | PARTIAL | fixtures return few sessions |
| D-6 | Teacher filter matches by constructed name on the *effective* teacher; `?teacher_id=` never sent | PARTIAL | single-teacher fixtures |
| D-7 | Schedule week is component state, not URL — P-10 DECIDED, not implemented | MISSING | not covered by tests |

---

## Final status

```
SCHEDULE V2 PRODUCT TRUTH = the INTERIM, read-only, Saturday-first WEEKLY VIEW over the
  live Lesson (Teaching BC) and LearningSession (Attendance BC) data, from which staff
  reach the lesson detail and the attendance workspace — S-1, S-3, S-6 plus the DECIDED
  and unimplemented P-10 (schedule week lives in the URL). It is NOT a scheduling engine.
  The full Scheduling BC (S-2) is NOT_DECIDED and explicitly out of scope: Product Truth
  warns "Do not confuse it with the interim view."

IMPLEMENTABLE NOW = repair of the seven defects D-1..D-7 plus P-10 route-as-state.
  Specifically: read lesson timestamps as timestamps (D-2); stop treating
  learning_sessions.lesson as a foreign key and source/degrade room honestly (D-1, D-5);
  degrade the label fan-out per permission instead of erroring (D-4); put the displayed
  week in the URL (D-7 / P-10); and stop presenting the teacher default as working when
  it cannot resolve (D-3, D-6). All frontend and read-side only. ZERO new permission
  codes, ZERO new vocabulary, ZERO schema change, NO migration.

GOVERNANCE REQUIRED = S-2 in full (recurrence, rooms as resources, holidays,
  cancellations, make-up sessions, carry-forward, conflict detection) · teacher-vs-lesson
  authority for a timetable cell, and assigned-vs-effective teacher · any lesson<->session
  bridge, which would reopen the ADR-032 §9 vocabulary freeze · which time field is
  authoritative for an occurrence · workload · conflict rules · capacity-in-schedule ·
  student timetable · Teacher row-level scope (T-6) · any schedule.* permission code.

SCHEMA GAP = NONE for the authorized scope. lessons + learning_sessions carry every
  field the interim view needs and GET /lessons already filters group/teacher/status/date
  range in SQL. One projection gap carried over from ACT-30: LessonDTO has no group_name.
  For S-2 the gap is total (no schedules/time_slots/holidays/replacement tables, no rooms
  entity, no persistence or application layer for the dormant domain) — BLOCKED by
  governance before schema. NO MIGRATION CREATED.

TEACHER SCOPE GAP = CONFIRMED AND WIDENED. Beyond the four gaps recorded in the ACT-30
  report (Teacher baseline holds no groups.* code, /users/me carries no teacher_id,
  GET /teachers has no user_id filter, no row-level scoping), this audit establishes that
  teachers.user_id is the LEGACY ANCHOR FK into `users` (ADR-041 RT-4 sentinel row,
  "nothing authenticates against it") while /users/me returns the Identity principal from
  `identity_users`. The two identifier spaces are disjoint, so ACT-08's "my lessons"
  default can never match in production and is green only because its fixture equates
  them. current_user -> teacher is NOT supported by the authorization model. NOT solved
  here, and must NOT be solved through Schedule.

SCHEDULE -> ATTENDANCE = EXACT. Deep link /attendance/workspace?group_id= behind
  attendance.view. Group-scoped rather than occurrence-scoped BY DESIGN: attendance
  anchors to learning_sessions, not lessons (ADR-032 R-8, "no lesson bridge"). PRESERVE.

SCHEDULE -> TEACHER = BLOCKED. No Teacher workspace exists (§21.2 MISSING, GOV-07), and
  the missing principal->teacher link is the root cause, not a UI omission.

SCHEDULE -> GROUP = PARTIAL. GroupDetail's Schedule section reads GET /lessons?group_id=
  server-side and is one of ACT-30's six named sections; it inherits D-1, D-2 and the
  LessonDTO group_name gap. Group-level schedule CONFIGURATION belongs to S-2.

SCHEDULE -> STUDENT = UNKNOWN. Product Truth defines no student timetable (absent from
  §10 and §16) and no surface exists. Deriving one would require choosing between current
  membership, historical membership and effective enrollment dates — undefined. DO NOT
  BUILD.
```

**STOP AFTER AUDIT.**

```
CODE CHANGES     = NONE
DATABASE CHANGES = NONE
MIGRATIONS       = NONE
SEED CHANGES     = NONE
TEST CHANGES     = NONE
STAGED           = NONE
COMMIT           = NONE
```
