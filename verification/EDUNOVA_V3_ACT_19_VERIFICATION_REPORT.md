# ACT-19 Verification Report — Follow-up dates and the reception follow-up queue

| Field | Value |
|---|---|
| **Act** | ACT-19 — Follow-up dates and the reception follow-up queue |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §825–842 (execution order item **29**, scope **M**) |
| **Governing authorization** | **ADR-033 §19.5 / §19.6 / §19.7 (Amendment A1)** — the GOV-01 pipeline restoration, ratified 2026-08-24 |
| **Date** | 2026-08-25 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `c3d4e5f6a9b1` — single head confirmed |

---

## 1. Verification triad

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3529 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 330 tests passed** |
| Migration head | `python -m alembic heads` | **`c3d4e5f6a9b1 (head)`** — single |

Admission coverage after the act:

| Suite | Count | Before (ACT-18) |
|---|---|---|
| `tests/domains/admission` | **130 passed** | 121 |
| `tests/application/admission` | **79 passed** | 71 |
| `tests/api/business/test_admission_api.py` | **114 passed** | 90 |
| `tests/infrastructure/admission` | **100 passed** | 84 |
| **Total** | **423** | 366 |

Backend total moved 3472 → 3529 (**+57**), frontend 329 → 330 (**+1**). No test
was skipped, weakened or deleted to make a suite pass; the two pre-existing
backend assertions and the one pre-existing frontend suite that ACT-19
invalidated are itemised in §6.1.

---

## 2. What was implemented

### 2.1 Two DDL items, because §19.5 authorizes exactly two

Plan field 9 is a closed list — *"Additive column, nullable —
`admission_requests.next_follow_up_date`, plus the follow-up index A1 §19.5
authorizes. **Nothing else**"* — and ADR-033 §19.5 names the same two line
items. Revision `c3d4e5f6a9b1`
([alembic/versions/c3d4e5f6a9b1_act19_admission_follow_up_date.py](../backend/alembic/versions/c3d4e5f6a9b1_act19_admission_follow_up_date.py))
performs those two operations and no others:

```python
op.add_column(_TABLE, sa.Column(_COLUMN, sa.Date(), nullable=True))
op.create_index(_INDEX, _TABLE, [_COLUMN], unique=False)
```

The "nothing else" is not asserted by reading the file — it is asserted as an
**equality on the schema delta**, so a later addition to this revision fails a
test rather than passing review:

```python
assert _columns(db_path) - before_columns == {NEW_COLUMN}
assert _tables(db_path) == before_tables
```

Nullable with **no server default** is a requirement, not a default choice.
Every pre-existing request has no open follow-up, and field 12 demands such a
request be *absent* from the queue; a default would drop every legacy row into
someone's call list on the morning of the deploy.

### 2.2 The column is a projection, and only two commands write it

ADR-033:471 — *"The **contact attempt is the source of truth**;
`admission_requests.next_follow_up_date` is a stored projection of the latest
open attempt. … The column is derived-but-stored, written only by the two
commands that own it, and **never** the place a correction is made — a changed
follow-up date is a new attempt, because the history is append-only."*

Both aggregate methods assign the projection **from the appended attempt**, not
from the command argument, and only **after** the §19.4 transition guard has
accepted the edge
([admission_request.py:226](../backend/app/domains/admission/entities/admission_request.py:226),
[:285](../backend/app/domains/admission/entities/admission_request.py:285)):

```python
self.next_follow_up_date = attempt.next_follow_up_date
```

That ordering matters for three separate reasons, each pinned by a test:

* **it cannot drift from the attempt** — the value assigned *is* the attempt's
  field, so `request.next_follow_up_date == attempt.next_follow_up_date` holds
  by construction, not by convention
* **a refused edge writes nothing** — a rejected transition raises before the
  assignment, so the stale projection survives untouched
  (`test_a_refused_edge_leaves_the_projection_untouched`)
* **a concluding contact clears it** — `record_contact` with no follow-up date
  yields an attempt whose date is `None`, which the projection inherits, which
  removes the request from the queue

No other transition touches it. `queue_for_follow_up`, `defer`, `confirm` and
`cancel` all leave it exactly as the last attempt left it
(`test_no_other_transition_writes_the_projection`).

### 2.3 One indexed equality — deliberately not a range

`list_by_follow_up_date`
([admission_request_repository.py:82](../backend/app/infrastructure/persistence/admission/admission_request_repository.py:82))
is a tenant-scoped equality served by the new index:

```python
.where(admission_requests_table.c.tenant_id == tenant_id)
.where(admission_requests_table.c.next_follow_up_date == due_on)
.order_by(created_at.asc(), id.asc())
```

Three decisions are recorded here.

**Equality, not `<=`.** "Due **or overdue**" is the overdue concept, and overdue
is Operations Center vocabulary that §19.6 keeps forbidden. A request whose date
has passed is not surfaced by a rule this act invented; it is surfaced by
whichever day the caller asks for.

**A NULL never matches**, which is how field 12's "absent rather than defaulted
in" is achieved — by the semantics of SQL equality rather than by a filter that
could be forgotten.

**Ordering is `created_at` asc / `id` asc** — deliberately the *opposite* of
`list_by_tenant`'s newest-first browse order, because a call list is worked from
the top and the longest-waiting applicant has waited longest. The `id` tie-break
keeps it deterministic.

### 2.4 Layer inventory

| Layer | File | Change |
|---|---|---|
| Domain entity | [admission_request.py](../backend/app/domains/admission/entities/admission_request.py) | `next_follow_up_date: date \| None = None`; projected in `schedule_contact` / `record_contact` |
| Domain port | [admission_request_repository.py](../backend/app/domains/admission/repositories/admission_request_repository.py) | `list_by_follow_up_date(tenant_id, due_on)` |
| Persistence table | [admission_requests_table.py:74](../backend/app/infrastructure/persistence/admission/admission_requests_table.py:74) | `Column("next_follow_up_date", Date(), nullable=True)` + index |
| Mapper | [admission_request_mapper.py](../backend/app/infrastructure/persistence/admission/admission_request_mapper.py) | read at `:38`, written verbatim at `:80` |
| Repository | [admission_request_repository.py:82](../backend/app/infrastructure/persistence/admission/admission_request_repository.py:82) | the indexed equality |
| Query | [queries.py:67](../backend/app/application/admission/queries.py:67) | `ListAdmissionFollowUpsQuery(tenant_id, due_on)` — `due_on` has **no default** |
| Handler | [handlers.py:853](../backend/app/application/admission/handlers.py:853) | `ListAdmissionFollowUpsHandler` |
| DTO | [dtos.py:34](../backend/app/application/admission/dtos.py:34) | `AdmissionRequestDTO.next_follow_up_date` |
| Schema | [admission.py:62](../backend/app/schemas/admission.py:62) | `AdmissionRequestResponse.next_follow_up_date`; **absent** from the create payload |
| API | [admission.py:377](../backend/app/api/v1/admission.py:377) | `GET /admission-requests/follow-ups` |
| Migration | [c3d4e5f6a9b1](../backend/alembic/versions/c3d4e5f6a9b1_act19_admission_follow_up_date.py) | one column, one index |
| Frontend types | [client.ts](../frontend/src/api/client.ts) | field added; `AdmissionStatusValue` widened (§3.4) |
| Frontend screen | [ReceptionToday.tsx](../frontend/src/screens/ReceptionToday.tsx) | the cockpit rewrite (§3.3) |

---

## 3. Outward-facing behaviour changes — **read this section**

### 3.1 Every admission request response carries a new field

`AdmissionRequestResponse` gained `next_follow_up_date: date | None`, so it now
appears on `GET /admission-requests`, `GET /admission-requests/{id}`, the new
queue read, and the response of every command that returns a request. It is
**read-only at the boundary**: it is absent from `AdmissionRequestCreate`, and
because that model is `extra="forbid"`, sending it on create is a **422** — a
change to the date is a new attempt, never an edit
(`test_the_projection_is_not_accepted_on_create`).

`version` remains unexposed (ADR-028 P4), and `school_id` continues to mirror
`tenant_id` (ADR-027).

### 3.2 A new read route, declared before the id route

`GET /admission-requests/follow-ups?due_on=YYYY-MM-DD` is declared **above**
`/admission-requests/{request_id}`. FastAPI matches in declaration order, so the
static segment would otherwise be swallowed as an id and answer 404 — the
regression is held down by
`test_the_static_segment_is_not_swallowed_as_a_request_id`.

Endpoint counts, measured empirically from `app.openapi()` rather than asserted
from memory: the admission router is now **14 paths / 16 methods**, and the app
is **157 paths / 209 methods** (up from 156 / 208). The stale count comment at
[admission.py:347](../backend/app/api/v1/admission.py:347) was corrected to match.

### 3.3 The reception cockpit lost a card and gained an answer

Field 8 names the target exactly: *"replace the current filter, which selects
`status` and a `created_at` of today, with a query on the follow-up date."*
Before ACT-19, [ReceptionToday.tsx](../frontend/src/screens/ReceptionToday.tsx)
fetched **every** admission request and derived two client-side aggregates from
it — `newAdmissions` (`status === 'NEW'`) and `registrationsToday`
(`isToday(created_at)`). Both are gone. The screen now issues one server query:

```ts
const r = await api.get<AdmissionRequest[]>(
  '/api/v1/admission-requests/follow-ups',
  { due_on: localDueOn() },
)
```

Two user-visible consequences, both intentional:

* the **"New admissions"** card is now **"Follow-ups today"**, empty state
  **"No follow-ups today"**. It answers the question the panel always claimed to
  answer. A `NEW` request with no scheduled contact is no longer presented as
  today's work, and a request contacted three weeks ago whose follow-up lands
  today now *is*.
* the **"Registrations today"** card is **removed**. It was the `created_at`
  filter field 8 names for replacement, and a client-side aggregate over every
  request is the defect ACT-09/ACT-10 exist to remove. New registrations remain
  one click away on `/admissions`; the deletion is documented in a comment above
  `Today's activity` so it does not read as an accident.

`isToday` is retained — lessons and payments still filter client-side, because
neither has a server date filter.

### 3.4 The frontend status union was stale and had to be widened

`AdmissionStatusValue` in [client.ts](../frontend/src/api/client.ts) still carried
the **pre-A1 three-state model**. The new card renders `CONTACT_SCHEDULED` and
`CONTACTED` rows, so leaving it would have made the screen's types state
something false. It was widened to the nine ratified §19.3 states.

This creates **no vocabulary**: the backend already implements exactly these
nine, and the type had one usage (`AdmissionRequest.status`), so nothing else
shifted. The comment records that A1 supersedes the three-state model, that
`ENROLLED`/`DECLINED`/`CANCELLED` are terminal while `WAITING`/`DEFERRED` are
not, and that no reopen edge exists.

---

## 4. Boundary observation — `due_on` is required, and that *is* the timezone answer

Field 11 asks for *"timezone-boundary tests, since 'today' is a business-day
judgment."* The tests exist, but the substantive decision precedes them: **the
server never decides what "today" is.**

No source ratifies a school timezone. A server-side `date.today()` would
therefore invent one, and near midnight it would hand reception the wrong call
list. So `due_on` is a **required** query parameter with no default anywhere in
the stack, and the caller — which knows its own local date — states the day it
means. This is verified from three directions:

| Layer | Assertion |
|---|---|
| Application | the dataclass field has **neither** a `default` **nor** a `default_factory` (`dataclasses.MISSING` on both), and constructing the query without `due_on` raises `TypeError` |
| API | omitting `due_on` is **422**; the literal string `"today"` is **422** |
| Frontend | the day is built from **local** date parts by `localDueOn()`, never `toISOString()`, and the test asserts the exact URL `/admission-requests/follow-ups?due_on=<local today>` |

**One accepted framework behaviour, recorded rather than fought.** Pydantic v2
coerces an **exact-midnight** ISO timestamp to its date: `"2026-09-01T00:00:00Z"`
arrives as `date(2026, 9, 1)` and returns **200**. A non-midnight timestamp
(`"2026-09-01T09:30:00Z"`) is **422**. This is correct — the midnight form names
the same calendar day and nothing is guessed — so it is pinned as intended
behaviour by `test_a_midnight_timestamp_normalizes_to_that_calendar_day` rather
than blocked. The malformed-input parametrization covers `"today"`,
`"2026-13-01"`, `"01-09-2026"`, `""`, `"tomorrow"` and the non-midnight
timestamp.

---

## 5. Permissions — no code created, none seeded

ADR-033 §19.7 governs, and it is a ceiling: *"ACT-17 through ACT-22 may create
**no** permission code beyond `admission.decide`."* The follow-up queue is a
read, and §19.7 assigns reads — *including "the follow-up queue"* by name — to
**`admission.view`**.

| Surface | Permission | Status |
|---|---|---|
| `GET /admission-requests/follow-ups` | `admission.view` | pre-existing |
| `POST …/schedule-contact` (writes the projection) | `admission.create` | pre-existing |
| `POST …/record-contact` (writes the projection) | `admission.create` | pre-existing |

No permission code, role, seed row or migration touching authorization was
added. Verified behaviourally: unauthenticated is **401**, a token without
`admission.view` is **403**, and `admission.view` **alone** — with no other
admission claim — is **200** (`test_view_alone_is_enough`).

---

## 6. Field 11 — tests required, item by item

| Field 11 item | Where it is proven |
|---|---|
| A due-today query test | infra `test_list_by_follow_up_date_returns_that_days_requests`; application `test_returns_the_requests_due_that_day`; API `test_a_scheduled_contact_puts_the_request_on_that_days_queue` |
| A test for a request with no follow-up date | domain `test_a_new_request_has_no_follow_up_date`; infra `test_a_request_without_a_follow_up_stores_null` + `test_a_null_follow_up_never_matches`; application `test_a_request_with_no_follow_up_date_is_absent`; API `test_a_request_with_no_follow_up_date_is_absent` (which also asserts the create response carries `null`) |
| Timezone-boundary tests | API `test_due_on_is_required` / `test_malformed_due_on_is_422` (6 cases) / `test_a_midnight_timestamp_normalizes_to_that_calendar_day`; application `test_the_server_never_picks_the_day_itself` + `test_the_same_calendar_day_matches_regardless_of_wall_clock`; frontend `asks the server for the follow-ups of the local business day` |
| Tenant isolation | infra `test_it_is_tenant_scoped`; application `test_tenant_isolation`; API `test_the_queue_is_tenant_scoped` across SCHOOL_A / SCHOOL_B |
| **The projection matches the latest attempt** | domain `test_the_projection_tracks_the_latest_attempt_across_a_cycle` (four passes); application `test_the_projection_matches_the_latest_attempt`; API `test_the_projection_matches_the_latest_attempt` — reads `/contact-attempts`, the request, and the queue, and asserts all three agree while earlier dates remain history |

Beyond field 11, four suites were added:

| Suite | Tests | Subject |
|---|---|---|
| `tests/domains/admission/test_admission_domain.py::TestFollowUpDateIsAProjectionOfTheAttempt` | 9 | the projection is written from the attempt, only by the two commands, only after the guard |
| `tests/infrastructure/admission/test_admission_follow_up_migration.py` | 7 | upgrade / downgrade / re-upgrade, the delta equality, nullability, legacy rows, forbidden-column sweep, single head, `down_revision` |
| `tests/infrastructure/admission/test_admission_repository.py::TestFollowUpDateProjectionPersistence` | 9 | round-trip, NULL storage, equality-not-a-range, tenant scoping, ordering, reschedule |
| `tests/application/admission/test_admission_application.py::TestListAdmissionFollowUps` | 8 | the handler, the required day, tenant isolation, no invented state |
| `tests/api/business/test_admission_api.py::TestAdmissionFollowUpQueue` | 24 | the full HTTP contract |

### 6.1 How the pre-existing tests were updated

Three pre-existing artifacts were invalidated by ACT-19 and were corrected
rather than tolerated:

1. **`test_record_appends_an_attempt_and_moves_the_request` (ACT-18).** It
   asserted `"next_follow_up_date" not in fetched.json()`, which was true only
   while ACT-19 was unimplemented. It now asserts the value —
   `== "2026-09-15"` — because that record left a follow-up open.
2. **The module docstring of `test_admission_api.py`** said "the 15-endpoint
   surface"; it now says 16 and names the queue read.
3. **`frontend/src/screens/ReceptionToday.test.tsx`.** Retargeted to the
   rewritten screen: the fixture became the follow-up queue the server returns
   for `due_on=<today>` (rows in `CONTACT_SCHEDULED` / `CONTACTED`, one created
   yesterday, to prove `created_at` no longer decides membership); assertions moved
   to "Follow-ups today" / "No follow-ups today"; the "Registrations today"
   expectations were replaced by assertions that the card is **gone**; and one
   test was added asserting the exact requested URL, that only **one**
   `/admission-requests` call is made, and that the query string carries no
   `overdue`, `due_before` or `status=`.

   The mock was tightened rather than loosened: `/admission-requests/follow-ups`
   returns the fixture, and **any other** `/admission-requests` URL now returns a
   500. A regression to the fetch-everything-and-filter shape therefore fails
   loudly instead of passing quietly against the same fixture.

The pre-existing `does not fetch sections whose permission is missing` test
needed no change — it asserts on the `/admission-requests` **prefix**, which the
new URL still shares — but its dead-section assertion moved from
`'New admissions'` to `'Follow-ups today'`.

---

## 7. Field 12 — acceptance criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| *"The reception panel answers the question it claims to answer"* | **Met** | the panel is titled "Follow-ups today" and is populated by `due_on=<local today>` against the indexed projection — not by `status === 'NEW'` over every request |
| *"a request with no follow-up date is absent rather than defaulted into the queue"* | **Met** | column is nullable with `default is None`; legacy rows arrive NULL (`test_existing_admission_rows_survive_with_a_null_follow_up`); a NULL never matches the equality at infra, application and API layers |
| *"the date is queryable rather than derived"* | **Met** | it is a stored column with its own index, queried by one equality; the queue performs no per-request aggregation over the attempt history |

---

## 8. Field 9 / ADR-028 — schema conformance

| Rule | Conformance |
|---|---|
| Additive-only (ADR-028) | one `ADD COLUMN`, one `CREATE INDEX`; no drop, rename, retype or backfill |
| New column nullable, or NOT NULL with default | **nullable**, and deliberately **without** a server default (§2.1) |
| Single head after the migration | `python -m alembic heads` → `c3d4e5f6a9b1 (head)`, asserted in the migration test as `heads == [NEW_REVISION]` |
| Correct ancestry | `down_revision == "b2c3d4e5f8a9"` (ACT-18's contact attempts), asserted |
| Reversible | `downgrade()` drops the index then the column; upgrade → downgrade → re-upgrade is exercised and the end state re-verified |
| No enum work | none — so neither `autocommit_block` nor the "PostgreSQL has no DROP VALUE" caveat of `a1b2c3d4e5f7` applies |
| `version` not exposed (P4) | unchanged; the queue test asserts `"version" not in row` |

---

## 9. Field 14 — explicit non-goals, confirmed not built

Field 14: *"No automatic reminder, notification, escalation or overdue state —
all Operations Center, blocked by GOV-07. No auto-defer: §29 OD-1 records the
90-day registration expiration named in PR-7 as having no parameters, so it stays
NOT_DECIDED."*

| Non-goal | Confirmed by |
|---|---|
| No overdue state | the query is an **equality**; `test_it_is_an_equality_not_a_due_or_overdue_range` (yesterday / today / tomorrow each return only their own row); `test_the_day_before_and_after_are_empty` at two layers |
| No reminder, notification, escalation or task | migration test sweeps every column and table name for `reminder`, `task`, `overdue`, `escalat`, `expir`, `defer_at`; API `test_the_queue_invents_no_operations_center_state` sweeps every response key and proves `include_overdue` / `due_before` are ignored and change nothing; application test proves no handler name mixes `FollowUp` with any of that vocabulary |
| No auto-defer, no expiry | nothing in the act reads the clock: there is no scheduler, no background write, and no code path that mutates a request without an explicit command. The 90-day rule is not referenced |
| No write surface on the queue | `POST` / `PUT` / `PATCH` / `DELETE` on `/admission-requests/follow-ups` are **405** |
| No new pipeline state, command or event name | the set of command classes carrying `next_follow_up_date` is asserted to be exactly `{"ScheduleContactCommand", "RecordContactCommand"}` |
| Vocabulary | `next_follow_up_date` is on §19.6's **approved-terms** list (ADR-033:488). `Queue` and `Reschedule` are forbidden as *names* and appear nowhere in the code — the endpoint is `/follow-ups`, the handler is `ListAdmissionFollowUpsHandler`, and a changed date is a new attempt rather than a "reschedule" operation |

---

## 10. Risks named in field 15

**Risk 1 — *"An overdue or escalation state is the Operations Center arriving
through the back door."*** The single design decision that closes this is the
equality. A `<=` would have been marginally more convenient for reception and
would have silently created the overdue bucket §19.6 forbids, since every past
uncontacted request would accumulate in today's list. It is refused at the
repository, and the refusal is tested at three layers plus a query-parameter
sweep proving `include_overdue` and `due_before` do nothing.

**Risk 2 — *"Auto-deferring on a 90-day rule invents parameters no source
defines."*** No clock is read anywhere in the act. The projection changes only
when a human issues `schedule-contact` or `record-contact`, and a request whose
date has passed simply stops appearing in queries for later days — it is not
mutated, not expired and not moved.

---

## 11. Residual items and follow-ups

1. **`AdmissionFollowUpScheduled` was deliberately not created.** ADR-033:455
   authorizes the name, but authorization is a permission, not a mandate:
   `AdmissionContactScheduled` and `AdmissionContactRecorded` already carry
   `next_follow_up_date`, are already published post-commit, and the ADR records
   that none of these events has an in-tree consumer. A third event carrying the
   same field would be published-and-unread. **Available to a later act** if a
   consumer appears; it is not a gap in ACT-19.
2. **No school timezone is ratified.** `due_on` being caller-stated is the
   correct engineering answer today, but it means two clients in different
   timezones can legitimately disagree about "today". If the owner ever ratifies
   a school timezone, a server-side default becomes possible — and only then.
3. **The queue answers one day at a time by design.** A week view, a "next 7
   days" range, or any grouping across days would be a range query and lands
   near the overdue concept; it needs a governance ruling, not an implementation
   decision.
4. **`AdmissionStatusValue` is now correct but under-used.** Only
   `AdmissionRequest.status` is typed by it. Other admission surfaces still pass
   raw strings to `StatusBadge`; tightening those is unrelated cleanup, not
   ACT-19 scope.
5. **The removed "Registrations today" card has no replacement surface.** If
   reception genuinely needs a daily intake count, that is a new read model with
   its own act — not a client-side filter over every request.
6. **ACT-20 remains BLOCKED** on the demand-threshold specification (plan field
   6: *"STILL BLOCKED: a threshold specification is required"*). ACT-19 has no
   bearing on it; the next runnable act in execution order is **ACT-21**.

---

## 12. Conclusion

**ACT-19 is complete and verified.** The follow-up date is first-class workflow
data: the contact attempt remains the source of truth, and
`admission_requests.next_follow_up_date` is a stored projection written from the
attempt by exactly two commands, after the §19.4 guard, and never edited in
place. The reception cockpit now asks the server one indexed question — *which
parents are due today* — instead of fetching every request and inventing the
answer client-side.

Nothing was created that §19.5 does not authorize: one nullable column, one
index, one read endpoint on the existing `admission.view` claim. No overdue
bucket, no reminder, no escalation, no auto-defer, no new permission code, no new
pipeline state, no new command, no new event. `alembic heads` remains the single
head `c3d4e5f6a9b1`; **3529 backend tests and 330 frontend tests pass**, and the
frontend typechecks clean.

Nothing was staged or committed, and
`verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is unmodified.
