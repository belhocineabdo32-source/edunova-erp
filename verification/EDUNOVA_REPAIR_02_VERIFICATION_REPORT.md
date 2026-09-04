# REPAIR-02 Verification Report — Demo data operational window

| Field | Value |
|---|---|
| **Act** | REPAIR-02 — DEMO DATA OPERATIONAL WINDOW / ENGINEERING + DEMO-DATABASE WRITE |
| **Governing authorization** | Owner act of 2026-09-03. Scope stated there as **DEMO SEED DATA ONLY — NO PRODUCT CAPABILITY CHANGE, NO BUSINESS-RULE CHANGE** |
| **Date** | 2026-09-03 |
| **Status** | **COMPLETE — verified** |
| **Result** | **PASS** |
| **Branch / HEAD** | `feat/frontend-ux-01` @ `b506d9d` — working tree only, **no commit, no staging** |
| **Migration head** | `b8c9d0e1f2a3` — **unchanged**, re-queried on the live demo database before and after the write |
| **Demo tenant written** | `a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc` (`EDU001` / "EduNova Demo School"), database `edunova` |
| **Net database mutation** | **7 INSERT, 0 UPDATE, 0 DELETE, 0 DDL** across all 77 tables |

### Gates

| Gate | Required by | Result |
|---|---|---|
| Demo tenant proven before any write | §2, §13, §17.1 | **PASS** — `resolve_demo_tenant` full-identity proof |
| Lesson/session today | §4 A, §12 A | **PASS** — 1 SCHEDULED lesson dated 2026-09-03 |
| Lesson/session in the Saturday-first week | §4 B, §12 B | **PASS** — 2 lessons, 2 registers in 2026-08-29 → 2026-09-04 |
| Coherent attendance on an existing session | §4 C, §6 | **PASS** — 3 records on the taught register, ABSENT unseeded |
| Relationships intact | §4 D–F, §5, §12 E | **PASS** — chain walked in SQL for all 3 demo students |
| Determinism / idempotency | §11, §12 C | **PASS** — second run: 0 INSERT, 0 UPDATE, 0 DELETE |
| Tenant isolation | §12 D, §13 | **PASS** — 0 learning rows outside the demo tenant; fixture preserved |
| ACT-16 guarantees not weakened | §12 F | **PASS** — no ACT-16 test modified, 14/14 still pass |
| No production application change | §15, §17.3 | **PASS** — only `scripts/demo/` + one new test file |
| No schema change | §17.4 | **PASS** — 993 columns before and after, alembic head unchanged |
| No destructive cleanup | §10, §17.7, §17.9 | **PASS** — 0 DELETE; historical rows untouched |
| No frontend change | §14 | **PASS** — no file under `frontend/` touched by this act |
| No commit | §19 | **PASS** — 0 staged; the only new working-tree entry is this report |

---

## 1. Status

**PASS.** No stop condition of §17 was reached.

§3's fallback — "If there is no safe existing mechanism, STOP and report the
smallest decision needed" — was not needed: the application already ships a
clock abstraction that was consumed nowhere, so the seed now consumes it
instead of inventing a date policy. See §3 below.

---

## 2. Problem

Why the old demo data was invisible to Dashboard and Schedule, precisely.

The ACT-16 learning step placed its four instants on **calendar literals**:

```python
LESSON_1_AT     = datetime(2026, 9, 7, 9, 0, tzinfo=UTC)   # deleted by this act
LESSON_2_AT     = datetime(2026, 9, 9, 9, 0, tzinfo=UTC)   # deleted by this act
SESSION_AT      = datetime(2026, 9, 7, 9, 0)               # deleted by this act
LESSON_1_ENDS_AT = LESSON_1_AT + 90 minutes                # deleted by this act
```

The two screens ask for two windows, neither of which contains those dates.

**Schedule** (`frontend/src/screens/Schedule.tsx:183-187`) issues
`GET /api/v1/lessons?from=<Saturday>&to=<Friday>&limit=100`, where the week is
Saturday-first (`sinceSaturday = (d.getDay() + 1) % 7`, line 56 — Product Truth
S-3). On the stated verification date, 2026-09-03 (Thursday), that window is
**2026-08-29 → 2026-09-04**. `SqlAlchemyLessonRepository._in_date_range`
applies both bounds inclusively in SQL. `2026-09-07` and `2026-09-09` are 3 and
5 days past the upper bound, so the query returned **zero rows** and the screen
rendered its "No lessons scheduled" empty state.

**Dashboard** (`frontend/src/screens/Dashboard.tsx:67,78`) issues
`GET /api/v1/lessons?status=SCHEDULED&limit=100` and then filters client-side
with `new Date(l.date).toDateString() === new Date().toDateString()`. The only
SCHEDULED demo lesson was dated 2026-09-09, so `lessonsToday` was **empty** and
the "Classes today" card showed `0` with "No classes scheduled today".

**Attendance** had the same shape: the single seeded `learning_sessions` row sat
at `2026-09-07 09:00`, outside the current week, and it was already fully
registered — so even when reached there was no register left to take.

This was a data-placement defect only. Both queries, both window conventions
and the repository predicate were correct and are unchanged by this act.

---

## 3. Date Strategy

The rule, stated exactly. Not "dynamic".

**Mechanism.** `app/domains/shared/clock.py` already ships a `Clock` ABC
(`now()`, `today()`, `utc_now()`) and a `SystemClock` whose `today()` returns
the **UTC** date. It was exported from `app.domains.shared` and consumed by no
production code and no test. §3 says "If an existing application/demo clock or
date fixture already exists, use it rather than creating a new one" — so the
seed now consumes it. Nothing was added to it, and no demo clock was invented.

**The rule** (`scripts/demo/learning.py:167-233`), four lines of arithmetic on
one date:

```python
def week_start_saturday(day: date) -> date:
    js_weekday = day.isoweekday() % 7          # Sun=0 … Sat=6, as the browser has it
    return day - timedelta(days=(js_weekday + 1) % 7)

def learning_window(clock: Clock | None = None) -> LearningWindow:
    today      = (clock or SystemClock()).today()
    week_start = week_start_saturday(today)
    taught_at   = datetime.combine(week_start, time(TAUGHT_HOUR),   tzinfo=UTC)  # 09:00Z
    upcoming_at = datetime.combine(today,      time(UPCOMING_HOUR), tzinfo=UTC)  # 11:00Z
```

Five instants come out of it:

| Field | Rule | On 2026-09-03 |
|---|---|---|
| `taught_at` | week's Saturday @ 09:00 UTC | `2026-08-29 09:00+00:00` |
| `taught_ends_at` | `taught_at` + `SESSION_DURATION_MINUTES` (90) | `2026-08-29 10:30+00:00` |
| `upcoming_at` | **today** @ 11:00 UTC | `2026-09-03 11:00+00:00` |
| `taught_register_at` | `taught_at` with tzinfo dropped | `2026-08-29 09:00` (naive) |
| `open_register_at` | `upcoming_at` with tzinfo dropped | `2026-09-03 11:00` (naive) |

**Why these two anchors.** `upcoming_at` is *today* because the Dashboard's
window is exactly today. `taught_at` is the *week's Saturday* because the
Schedule needs a second, distinct day inside the same week, and Saturday is the
one day the week always contains regardless of execution date.

**Why 09:00 and 11:00 UTC.** Mid-UTC-day, so `new Date(iso).toDateString()` in
the browser lands on the intended local calendar day for every offset from
UTC−11 to UTC+12. The two hours differ so that a Saturday execution — where
`week_start == today` — still yields two rows distinguishable under the
existing `(group_id, starts_at)` register probe.

**Why naive and aware both appear.** Not a preference: `lessons.date`,
`start_time` and `end_time` are `DateTime(timezone=True)`, while
`learning_sessions.starts_at` is a naive `DateTime`. The window carries both
shapes so no step has to convert at the call site.

**Determinism.** The only input is one date. Two runs on the same date produce
byte-identical instants; the values are reproducible by hand from the execution
date alone. No randomness, no `now()`-with-time, no persisted offset.

**What was deliberately not built.** No calendar and no scheduling
abstraction. `learning_window` names no term, no recurrence, no "next
occurrence" and no holiday; it does not answer "when is the next lesson". No
production scheduling logic, no Schedule/Dashboard/Attendance frontend and no
production backend file was touched (§3, §14, §15).

---

## 4. Files Changed

Three files, all inside the surface §15 permits (`scripts/demo/` plus tests).

| File | Change | Lines touched |
|---|---|---|
| `backend/scripts/demo/learning.py` | The repair. 4 date literals deleted; `week_start_saturday`, `LearningWindow`, `learning_window` added; `find_lesson` probes the intended day; `seed_learning` takes an optional `clock` and writes a second, unfilled register | 7 edits |
| `backend/scripts/demo/runner.py` | `seed_all(session, *, clock=None)` passes the clock through to the one step that places rows in a window; `inventory` and `render()` now report both registers | 5 edits |
| `backend/tests/scripts/demo/test_demo_learning_window.py` | **New.** 11 tests covering §12 A–F | new module |

Not touched, verified by modification time across the whole repository:
`frontend/**` (§14), `backend/app/**` (§15), `backend/alembic/**` (§17.4),
`scripts/seed_demo_data.py`, and every existing ACT-16 test (§12 F). The one
entry point already calls `seed_all(session)` with no clock, so `SystemClock`
applies in production use and no change was needed there.

### The one design decision worth stating

`find_lesson` previously probed on `(group_id, lesson_number)` alone. Left that
way, the already-seeded live tenant would have "found" the 2026-09-07 row and
the repair would have had **zero effect on the live demo database**, while
§13 requires proving today's data exists.

Three alternatives were rejected:

* the shipped `/reschedule` and `/postpone` commands — §5 forbids introducing
  rescheduling/postponement into the demo scenario, and a COMPLETED lesson
  cannot make that transition anyway;
* a raw `UPDATE lessons SET date = …` — bypasses the certified-handler
  architecture §2 mandates and rewrites historical rows §11 protects;
* delete-and-recreate — §10, §17.7 and §17.9 make that a STOP.

What was done instead: the **intended day is part of the seeded row's
identity**. The probe now reads
`_lessons(ctx).list_by_group(group_id, date_from=on_day, date_to=on_day)` —
the same shipped repository filter the Schedule screen uses. A run therefore
recognises the row it placed in *this* window, creates it if absent, and leaves
every other row alone. Nothing is deleted and nothing is re-dated. This is
domain-legal because `CreateLessonHandler` enforces no uniqueness on
`(group, lesson_number)`. The consequence — the old 2026-09-07/09-09 rows
survive — is intended, is covered by a test, and is reported in §13 below.

---

## 5. Database Authorization

**Demo tenant identity.** Proven by the shipped `resolve_demo_tenant`
(`scripts/demo/context.py:44`) before the first write, which requires the full
identity `scripts/create_school.py` writes — code **and** name **and** email —
and refuses an absent, ambiguous or mismatched row rather than returning a
best-effort tenant:

```
expected  : EDU001 / EduNova Demo School / admin@edunova.com
PROVEN tenant_id : a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc
demo actor id    : 4ba86096-3cdd-484e-a19e-ff2a329bde9e   (the demo admin principal)
```

**Target database / environment.**

| Item | Value |
|---|---|
| URL | `postgresql+psycopg://edunova@localhost:5433/edunova` (`settings.DATABASE_URL`) |
| `current_database()` | `edunova` |
| `current_user` | `edunova` |
| `inet_server_port()` | `5432` — the server's own listener inside its container; the client reaches it on host port 5433 |
| Alembic head | `b8c9d0e1f2a3`, unchanged before and after |

**Why this is the demo environment.** The `schools` table of this database
contains **exactly one row**, and it is the demo tenant:

```
EDU001 | EduNova Demo School | admin@edunova.com | a3ac8595-76f5-4b98-b32a-c3ca0f0d41bc
```

There is no second, non-demo or production tenant in this database for a write
to reach. It is the local development instance the ACT-16 seed was built
against and the instance the demo frontend reads.

**Write scope.** Every write went through `scripts/seed_demo_data.py` → 
`scripts.demo.runner.seed_all`, i.e. through the certified application handlers
via `scripts.demo.context.run()`. No raw SQL write, no ORM write outside a
handler, no DDL, no migration. The one Alembic head was read, never applied.

**Confirmation that no other tenant was modified.** Measured, not asserted —
see §11. Across all **77 tables** of the database the net effect of the whole
operation is 7 inserts into three tables, 0 updates and 0 deletes; the
`schools` table itself has an unchanged `xmin` on its single row. The seed's own
§6 verifier independently reported:

```
other tenants : none in this database — the complement check (3 rows, of which
3 global with no tenancy value) proves the seed wrote nothing outside the demo
tenant, not that a second school was protected
```

Read honestly: on this database the isolation claim rests on there being no
other tenant to touch. The *positive* isolation proof — that the seed declines
to write another tenant's rows when one exists — is carried by the existing
second-school fixture (EDU999 "Riverside Academy") in the test bed, which
§12 D required be preserved rather than replaced, and which
`test_only_the_demo_tenant_receives_learning_rows` exercises.

---

## 6. Data Coverage

Every row below corresponds to an existing valid domain entity; nothing was
created to inflate a count (§4).

| §4 | Requirement | Evidence on the live demo tenant |
|---|---|---|
| **A** | Dashboard → today's classes | Lesson **#2**, `2026-09-03 11:00+00:00`, **SCHEDULED**, group `G-PL1`, teacher Nabil Saadi. Returned by `GET /lessons?status=SCHEDULED` and survives the screen's own `toDateString()` filter — count **1** |
| **B** | Schedule → current Saturday-first week | Lesson **#1** `2026-08-29 09:00→10:30+00:00` **COMPLETED** and lesson **#2** `2026-09-03 11:00+00:00` **SCHEDULED**; both registers `2026-08-29 09:00` and `2026-09-03 11:00`. Window 2026-08-29 → 2026-09-04 returns **2** lessons |
| **C** | Attendance → existing learning session | Taught register `2026-08-29 09:00` carries **3** records: PRESENT, LATE ("Arrived 10 minutes late."), EXCUSED ("Family notified the office in advance."). The second register, `2026-09-03 11:00`, is deliberately **left open** — 0 records — so the shipped recording workflow has something to do today |
| **D** | Student 360 → Attendance tab | All 3 records hang off `enrollment_id`s of the 3 demo students (STU-DEMO-ADM1 Amina Benali, STU-DEMO-PL1 Yacine Haddad, STU-DEMO-PL2 Nour Haddad) |
| **E** | Group → learning activity | Both lessons and both registers carry `group_id = bb985941-…` (`G-PL1`), the ACT-16 placement group |
| **F** | Teacher → assigned group / learning activity | `group_teacher_assignment` row `e3660105-…` makes teacher `6b73843e-…` PRIMARY on `G-PL1`, open-ended; both lessons carry that `teacher_id` / `teacher_name` |

**§6 attendance discipline.** Only the taught register is filled. `ABSENT`
remains unseeded on **both** registers — ACT-16's deliberate omission is
preserved, since nothing in this act explicitly requires adding it. No
attendance semantics were invented and no attendance authorization changed:
Reception/authorized staff remains the writer and the teacher remains subject
to the existing `attendance.view` boundary.

**§5 chain, walked in SQL:**

```
STU-DEMO-ADM1 'Amina Benali'  enr=ACTIVE group=G-PL1 teacher='Nabil Saadi'/PRIMARY -> PRESENT @ 2026-08-29 09:00
STU-DEMO-PL1  'Yacine Haddad' enr=ACTIVE group=G-PL1 teacher='Nabil Saadi'/PRIMARY -> LATE    @ 2026-08-29 09:00
STU-DEMO-PL2  'Nour Haddad'   enr=ACTIVE group=G-PL1 teacher='Nabil Saadi'/PRIMARY -> EXCUSED @ 2026-08-29 09:00
```

No `Lesson ↔ LearningSession` foreign key was introduced; the two bounded
contexts remain unlinked and `learning_sessions.lesson` remains free text
(ADR-032 §9). See §10.

---

## 7. Idempotency

First run versus second run against the same demo tenant, same execution date.

| | Run 1 | Run 2 |
|---|---|---|
| `lessons` INSERT | 2 | **0** |
| `learning_sessions` INSERT | 2 | **0** |
| `attendance_records` INSERT | 3 | **0** |
| UPDATE (any table) | **0** | **0** |
| DELETE (any table) | **0** | **0** |
| DDL | none | none |
| Reported inventory | `2 lessons, 2 sessions, 3 attendance records` | `2 lessons, 2 sessions, 3 attendance records` |
| §6 tenancy verification | PASS | PASS |

Row counts and intended-dataset fingerprints (SHA-256 over business identity
and payload, with surrogate ids and audit timestamps excluded on purpose, so
"converged" means *the same business rows* rather than the same UUIDs):

| Table | Before | After run 1 | After run 2 | Fingerprint before → after |
|---|---|---|---|---|
| `lessons` | 12 | 14 | **14** | `e10eb09671f4ad5e` → `f558af938298218e` |
| `learning_sessions` | 4 | 6 | **6** | `6ca569a4c3bec38f` → `cc1e36e834c5a0b4` |
| `attendance_records` | 19 | 22 | **22** | `c8db99c9cd9d2a51` → `4259d6ece852fa48` |
| whole database | 2461 | 2468 | **2468** | — |

The run-2 fingerprints equal the run-1 fingerprints exactly, and the row-level
`xmin` diff between the two runs is **empty** — no row was rewritten, so there
was no timestamp churn to hide. Nothing was duplicated, nothing unrelated was
mutated, no immutable historical row changed, and the second run converged on
the identical intended dataset. §11's four prohibitions all hold, verified
explicitly rather than argued.

---

## 8. Tests

`backend/tests/scripts/demo/test_demo_learning_window.py` — 11 new tests, all
passing. The clock is **pinned, not read** (`PinnedClock(date(2026, 9, 3))`),
so the suite does not drift with the wall clock; where a window claim is made,
**the screens' own predicate does the reading** — the assertions go through
`SqlAlchemyLessonRepository.list_all(date_from=…, date_to=…)`, the same call
the Schedule route makes.

| §12 | Test | What it pins down |
|---|---|---|
| C | `test_the_window_rule_holds_on_every_execution_date` | 400 consecutive execution dates: upcoming is always today; `week_start` is always a Saturday no more than 6 days back; both lessons always land in the week; the two registers are always distinct; identity is stable |
| — | `test_the_rule_produces_the_week_the_act_names` | The act's own literals: week 2026-08-29 → 2026-09-04, `taught_at == datetime(2026, 8, 29, 9, tzinfo=UTC)`, the naive/aware split, and 2026-09-07 / 2026-09-09 gone |
| B | `test_the_week_helper_agrees_with_the_schedule_screens_arithmetic` | S-3 checked against a **hand-written** `weekday() → days-back-to-Saturday` table, not by re-deriving `(getDay() + 1) % 7` (which would only prove the seed can copy itself) |
| A | `test_today_holds_a_scheduled_lesson_and_an_open_register` | A SCHEDULED lesson and an unfilled register exist inside the Dashboard's today window |
| B | `test_the_current_week_holds_both_lessons_and_both_registers` | The Schedule window returns both lessons and both registers |
| C/§6 | `test_one_register_is_filled_and_one_is_left_to_take` | Exactly one register carries records; ABSENT appears on neither |
| C | `test_a_repeated_run_converges_on_the_same_window` | Two `seed_all` calls, one pinned clock → identical dataset |
| — | `test_a_later_run_leaves_the_earlier_window_untouched` | A run on a **later** date adds its own window and re-dates nothing: `{lessons: 4, learning_sessions: 4, attendance_records: 6}` |
| D | `test_only_the_demo_tenant_receives_learning_rows` | The existing second-school fixture is **kept**; its fingerprints across every tenanted table are unchanged; the complement check catches a row written with a wrong or empty `tenant_id` |
| E | `test_the_learning_rows_hang_off_the_seeded_relationships` | Group, teacher, enrollment and student all reachable from the seeded rows |
| §7/§5 | `test_no_scheduling_or_attendance_capability_was_added` | Statuses only `[(COMPLETED, 1), (SCHEDULED, 1)]`; no cancellation/postponement/substitution; no `lesson_id` column on attendance; no recurrence or capacity column; occupancy still 3 ACTIVE |

**§12 F — existing behavior.** No ACT-16 test file was modified. The 14
existing test items in `test_seed_demo_data.py` still pass unchanged; none of
them asserts a date or a session count, which is why they survive the added
register. `LearningSet.session_id` keeps its original meaning (the filled
register) and `open_session_id` is purely additive, so `returned_ids` — which
reuses `inventory` — covers the new row automatically.

---

## 9. Full Validation

Both suites were executed; nothing below is claimed unrun.

```
$ python -m pytest tests/scripts/demo/ -q
25 passed, 152 warnings in 30.82s
```

(11 new + 14 existing ACT-16 items — `test_refuses_to_seed_when_the_tenant_is_not_proven`
contributes 3 parametrized cases.)

```
$ python -m pytest -q
4469 passed, 4 skipped, 2159 warnings in 808.25s (0:13:28)
```

Exit code 0. The 4 skips and the warnings are pre-existing and unrelated
(`utcnow()` deprecation from SQLAlchemy defaults, Starlette's
`HTTP_422_UNPROCESSABLE_ENTITY` rename).

```
$ python -m ruff check scripts/demo/ tests/scripts/demo/
All checks passed!
```

Disclosed rather than fixed: `ruff format --check` reports
`scripts/demo/learning.py` and `scripts/demo/runner.py`. Every hunk it names is
in code this act did not touch — the repository's pre-existing ~79-column
wrapping against ruff's default 88 (`ruff.toml` sets no `line-length`).
`ruff check` is the gate and it passes; reformatting untouched code would
enlarge this act's diff for no functional reason.

---

## 10. Forbidden Surface Audit

Checked against the live schema and the live data after the write.

| Forbidden by | Check | Result |
|---|---|---|
| §5, ADR-032 §9 | `attendance_records.lesson_id` exists | **False** — the column does not exist |
| §5, ADR-032 §9 | `attendance_records.lesson` exists | **False** |
| §5, ADR-032 §9 | `learning_sessions.lesson` type | `character varying` — still free text |
| §5 | `learning_sessions.lesson_id` exists | **False** — no `Lesson ↔ LearningSession` FK |
| §5 | recurrence / rrule / holiday / makeup / conflict column on `lessons`, `learning_sessions`, `attendance_records`, `groups`, `enrollments` | **none exist** |
| §5, R-8 | `room` on `lessons` | **False** — room remains only on `learning_sessions`, as shipped |
| §5 | Seeded lesson carries a cancellation, postponement or substitute teacher | **0** on group `G-PL1` |
| §5 | Seeded lesson states reached | only `COMPLETED` ×2 and `SCHEDULED` ×2 |
| §7, OD-G7 | capacity / seats / max_students column on `groups` | **False** — no seat arithmetic exists to change |
| §7 | Occupancy semantics | unchanged: 3 enrollments ACTIVE with `current_group_id` = the group. No waitlist, reservation, hold or "full" state was created |
| §8 | Finance behavior | untouched — 0 inserts, 0 updates in `financial_contracts`, `invoices`, `payments`, `refunds`; no cadence, installment, pricing carrier, discount or schedule introduced |
| §9 | Identity / tenancy | untouched — 0 mutations in `users`, `identity_users`, `identity_roles`, `identity_role_permissions`, `identity_role_assignments`, `scopes`, `students`, `schools`. F-16-2 not fixed, F-16-3 not cleaned |
| §9, §17.7, §17.9 | Dev-database debris deleted | **0 DELETE** anywhere in the database |
| §17.4 | Schema change | 993 columns before and after; 0 enum label changes; alembic head `b8c9d0e1f2a3` unchanged |
| §14 | Frontend file modified | none — no file under `frontend/` was touched by this act |
| §15 | Production backend file modified | none — no file under `backend/app/` or `backend/alembic/` was touched by this act |
| §16 | Governance artifact created | none — no GOV-0x, no ADR-046, no Product Truth decision |
| §19 | Git | 0 staged; no commit, stash, reset or checkout. Working-tree entries 524 → 525, the one addition being this report; all pre-existing changes preserved |

The `frontend/**` and `backend/app/**` claims are evidenced by modification
time across the whole repository, not by inspection: the only files modified
during this act are the three listed in §4. The four files carrying earlier
timestamps (`frontend/src/api/client.ts`, `client.test.ts`,
`EDUNOVA_REPAIR_01_VERIFICATION_REPORT.md`, `tsconfig.tsbuildinfo`) belong to
REPAIR-01, which closed before this act began.

---

## 11. Database Mutation Summary

Exact counts, measured row-by-row rather than inferred. Every row in every one
of the database's 77 tables was captured with its `xmin` — PostgreSQL's
inserting/updating transaction id — before the first write and after the last
verification query. A new primary key is an INSERT, a changed `xmin` is an
UPDATE, a missing key is a DELETE.

**Whole operation (baseline → final), all 77 tables:**

| Operation | Count | Where |
|---|---|---|
| **INSERT** | **7** | `lessons` 2, `learning_sessions` 2, `attendance_records` 3 |
| **UPDATE** | **0** | — |
| **DELETE** | **0** | — |
| **DDL** | **0** | 0 columns added or removed, 0 enum labels changed |
| Migration | none | alembic head `b8c9d0e1f2a3` → `b8c9d0e1f2a3` |

The 7 inserted rows:

```
lessons             b0574d91-74cc-4de9-b50e-29519839da68   #2 SCHEDULED 2026-09-03 11:00+00
                    b987ba85-2b5d-45fb-af87-7b6fca71fcad   #1 COMPLETED 2026-08-29 09:00+00
learning_sessions   701790de-79a6-43aa-8c68-dcc44b211d75   taught register 2026-08-29 09:00
                    049dcac7-0c01-45ac-9e9b-ab84a5848086   open register   2026-09-03 11:00
attendance_records  8a63c0ed-…  9f55975d-…  e655bf06-…     PRESENT / LATE / EXCUSED
```

**Honest accounting of the rest of the seed.** `seed_all` runs ten steps and
`seed_demo_data.py` runs fourteen reference-row steps before them. On this
already-seeded tenant **every one of those steps wrote nothing** — each probed
its existing row and skipped. That is why the totals above are 7 and not more:
the figure is the marginal effect of the repair, and no other seeded area
(academic, people, admission, enrollment, staff, finance, documents) was
touched. On a fresh tenant those steps would insert their own rows; that
behaviour is ACT-16's and is unchanged here.

**Reads.** All verification in §12 was read-only, confirmed by the same audit:
the post-verification capture is byte-identical to the post-seed capture. The
HTTP checks deliberately injected an authenticated principal at the dependency
that turns a bearer token into an `ICurrentUser` rather than logging in,
because a real login inserts an `identity_sessions` row — not an authorized
seed write, and it would have polluted this table.

---

## 12. Runtime Verification

Executed against the **live** `edunova` database through the **shipped HTTP
routes** — the real route function, the real query handler, the real
tenant-scoped repository and the real `LessonDTO` response schema. Only the
authentication gate was substituted, as described in §11.

The URLs below are exactly what the frontend produces: `client.ts::resolvePath`
(as repaired by REPAIR-01) maps the screens' `/api/v1/lessons` onto the
backend's root-mounted `/lessons`, leaving the query string untouched.

**Schedule** — `GET /lessons?from=2026-08-29&to=2026-09-04&limit=100`

```
HTTP 200
  #1 Sat 2026-08-29  COMPLETED  start=2026-08-29T09:00:00Z  teacher='Nabil Saadi'
      topic='Greetings and classroom language'  group=bb985941-8bd0-462f-9ff2-c4421ad7516e
  #2 Thu 2026-09-03  SCHEDULED  start=2026-09-03T11:00:00Z  teacher='Nabil Saadi'
      topic=None  group=bb985941-8bd0-462f-9ff2-c4421ad7516e
```

Before this act the same request returned `[]`.

**Dashboard** — `GET /lessons?status=SCHEDULED&limit=100`

```
HTTP 200  rows=10
'Classes today' after the screen's own client date filter: 1
  #2 2026-09-03T11:00:00Z  start=2026-09-03T11:00:00Z  teacher='Nabil Saadi'
     id=b0574d91-74cc-4de9-b50e-29519839da68
```

The "Classes today" card therefore reads **1**, not 0.

**Attendance** — `GET /sessions?limit=100`

```
HTTP 200  sessions returned=6  in the current week=3
  2026-08-29T09:00:00  room='Room 2'  lesson='Starters Unit 1 — greetings and classroom language'
  2026-09-01T09:00:00  room='R1'      lesson=None                     <- pre-existing dev row
  2026-09-03T11:00:00  room='Room 2'  lesson='Starters Unit 1 — numbers and classroom objects'
```

The 2026-09-03 register is the open one: 0 attendance records, so the shipped
recording workflow has a register to take today. The 2026-09-01 row is
pre-existing dev-database debris that happens to fall inside the current week —
see §13.

Repeated-run convergence and tenant isolation on this live database are in §7
and §5 respectively; both were re-verified after the second run.

---

## 13. Remaining Findings

Listed, not fixed, as §18 requires.

**Observations arising from this act**

* **The old ACT-16 rows survive, by design.** Group `G-PL1` now holds 4 lessons
  and 4 registers: two in the current window (this act's) and two still at
  2026-09-07 / 2026-09-09 (ACT-16's). Deleting or re-dating them is exactly
  what §10, §17.7 and §17.9 forbid, so they were left in place. Consequence for
  a demo walkthrough: the Schedule screen shows a clean current week, and a
  reviewer who navigates forward two weeks will also see the older pair.
  Removing them needs an explicit owner decision on demo-history cleanup.
* **`scripts/demo/staff.py:114` still hardcodes `ASSIGNMENT_FROM = date(2026, 9, 1)`.**
  The taught lesson now lands on the week's Saturday, 2026-08-29, three days
  before the teacher's assignment becomes effective. No shipped rule ties the
  two — `AssignGroupTeacherHandler` does not consult lessons,
  `CreateLessonHandler` does not consult assignments, and the assignment is
  open-ended so today's lesson is inside it. Deciding that an assignment window
  must cover every lesson its teacher taught would be a **new staffing rule**
  (§17.2 / §17.11), so it was not encoded. Cosmetic in the demo; needs a
  governance decision if it should be closed.
* **ACT-16's `test_second_execution_creates_no_duplicates` calls `seed_all`
  twice with the default clock.** A run that straddles UTC midnight would see
  two different windows and could fail — probability roughly 0.007% per run.
  Fixing it means editing an ACT-16 test, which §12 F puts outside this act.
* **Pre-existing dev-database debris in the learning tables.** 10 lessons, 3
  registers and 16 attendance records from manual August testing, on groups
  `G-A1` and `En-en2/2`: four exact duplicates dated 2026-10-01, three with a
  NULL `date`, five carrying a substitute teacher, one register on 2026-09-01
  that falls inside the current week and will appear alongside the seeded rows.
  §9 forbids cleanup and the standing owner note on the ACT-16 debris says not
  to delete without the owner's word. Untouched, 0 deletes.
* **`ruff format --check` disagrees with `scripts/demo/learning.py` and
  `runner.py`** on pre-existing 79-column wrapping in code this act did not
  touch. `ruff check` — the gate — passes. See §9.
* **The full test suite rewrites document artifacts under
  `backend/storage/documents/tenant-a/`.** Pre-existing suite behaviour on an
  already-untracked path, unrelated to the demo tenant and to this act.

**Carried forward from the Frontend V2 audit, unchanged by this act**

R-07 · R-08 · R-09 / R-10 · R-11 · R-12 · R-13 · R-14 / R-15 · R-16 · R-17 ·
F-16-2 (Student `tenant_id`) · F-16-3 (dev-database debris) · ESLint
configuration · governance and documentation currency.

None of the above was addressed here, and §16 forbids reading this act as
authorization for any of them.

---

**REPAIR-02 = CLOSED / PASS.** The demo seed now places its learning data
inside the windows the shipped Dashboard, Schedule, Attendance and Student 360
screens already query, derived deterministically from the execution date
through the application's own `Clock`. The live demo tenant was proven before
the first write; the whole operation cost **7 inserts, 0 updates, 0 deletes and
0 DDL**; a second run changed nothing; and no frontend file, production backend
file, migration, permission, identity record, product rule or governance
artifact was touched. Nothing is committed or staged.
