# ACT-18 Verification Report — Contact attempts as business history

| Field | Value |
|---|---|
| **Act** | ACT-18 — Contact attempts as business history |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §805–822 (execution order item **28**, scope **L**) |
| **Governing authorization** | **ADR-033 §19.5 / §19.6 / §19.7 (Amendment A1)** — the GOV-01 pipeline restoration, ratified 2026-08-24 |
| **Date** | 2026-08-25 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `b2c3d4e5f8a9` — single head confirmed |

---

## 1. Verification triad

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3472 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 329 tests passed** |
| Migration head | `python -m alembic heads` | **`b2c3d4e5f8a9 (head)`** — single |

Admission coverage after the act:

| Suite | Count | Before (ACT-17) |
|---|---|---|
| `tests/domains/admission` | **121 passed** | 107 |
| `tests/application/admission` | **71 passed** | 53 |
| `tests/api/business/test_admission_api.py` | **90 passed** | 62 |
| `tests/infrastructure/admission` | **84 passed** | 52 |
| **Total** | **366** | 274 |

Backend total moved 3376 → 3472 (**+96**). No test was skipped, weakened or
deleted to make the suite pass; the pre-existing tests touched are itemised in
§6.1. Frontend is untouched — field 8 defers the UI.

---

## 2. What was implemented

### 2.1 The ratified field set, and nothing else

ADR-033:465 authorizes the table by name and fixes its shape in the same
sentence: *"Field set is **BR-105 and BR-109 exactly**: `id`, `tenant_id` NOT
NULL, `admission_request_id` FK NOT NULL, `attempted_at`, `attempted_by`,
`result`, `notes`, `next_follow_up_date` nullable. Append-only. **No field
beyond BR-105/109 may be invented**"*.

Eight columns exist and eight are asserted for **equality** — not containment —
at three layers, so a ninth field fails a test rather than passing review:
the table (`test_the_table_has_exactly_the_br_105_columns`), the migration
(`EXPECTED_COLUMNS ==`), and the HTTP response (`set(attempt) ==
ATTEMPT_FIELDS`).

| BR-105/109 field | Column | Type | Null | Source of the bound |
|---|---|---|---|---|
| — | `id` | `String(36)` | PK | house UUID convention |
| — | `tenant_id` | `String(36)` | **NOT NULL** | TI-1, from the first migration |
| — | `admission_request_id` | `String(36)` | **NOT NULL** | FK on PostgreSQL only |
| Date | `attempted_at` | `DateTime(tz)` | **NOT NULL** | server-generated |
| User | `attempted_by` | `String(100)` | null | ambient `ICurrentUser` |
| Result | `result` | `String(500)` | null | mirrors ratified `reason` |
| Notes | `notes` | `String(2000)` | null | mirrors `admission_notes.content` |
| Next Follow-up | `next_follow_up_date` | `Date` | null | §19.5 source of truth |

No bound and no vocabulary was invented. `result` is **VARCHAR, not an enum**:
no vocabulary of result values is ratified anywhere, and the five
recommendation labels belong to ACT-20. `attempted_at` is server-generated on
the ACT-17 `changed_at` precedent, so an append-only row cannot be backdated by
a client — `extra="forbid"` refuses the field outright (§3.2).

### 2.2 The two commands, released by §19.6

§19.6 releases exactly two command names and refuses the alternatives:
`Queue` and `Reschedule` are *"redundant … rescheduling a contact is a **new**
scheduled attempt"*.

| Command | Edge (§19.4) | Attempt row |
|---|---|---|
| `ScheduleContact` | → `CONTACT_SCHEDULED` | appended, `result` NULL, date required |
| `RecordContact` | → `CONTACTED` | appended, `result` required |

Both are implemented as **extensions of the existing aggregate methods**
`AdmissionRequest.schedule_contact` / `record_contact`, not as a second pair
beside them. A separate pair would have left a back door into
`CONTACT_SCHEDULED`/`CONTACTED` that reaches the state without appending a row
— a BR-105 violation ("*every* contact attempt is recorded"). The cost was two
test call-site updates (§6.1).

### 2.3 Append-only, enforced structurally

§19.5 makes append-only a property of the code, not a convention. Four
enforcement points, each with a test:

* the entity has **no mutators** — `public == {"schedule", "record"}`, both
  static factories;
* the repository contract declares `add` plus reads and no `update`/`remove`,
  asserted against the class (`test_add_is_the_only_write`);
* the table carries **no `version` column** — a row that is only ever inserted
  has nothing to contend for (the ACT-17 leaf precedent);
* the HTTP log has one method — `POST`/`PUT`/`PATCH`/`DELETE` on
  `/contact-attempts` all return **405**.

A correction is therefore impossible by construction: §19.5 rules that the
attempt *"is **never** the place a correction is made — a changed follow-up date
is a new attempt, because the history is append-only"*, and
`test_a_changed_follow_up_date_appends_rather_than_rewrites` asserts the
original row survives verbatim beside the new one.

### 2.4 Layer inventory

| Layer | File | Change |
|---|---|---|
| Domain | `entities/admission_contact_attempt.py` | new — 8 fields, 2 factories, no mutators |
| Domain | `identifiers.py` | `AdmissionContactAttemptId` appended |
| Domain | `entities/admission_request.py` | `schedule_contact` / `record_contact` now return the attempt |
| Domain | `events/admission_contact_scheduled.py` | new |
| Domain | `events/admission_contact_recorded.py` | new (carries no `notes`) |
| Domain | `repositories/admission_contact_attempt_repository.py` | new contract — `add` + reads only |
| Application | `commands.py` | `ScheduleContactCommand`, `RecordContactCommand` |
| Application | `queries.py` | `ListAdmissionContactAttemptsQuery` |
| Application | `dtos.py` | `AdmissionContactAttemptDTO` (read-only, no write counterpart) |
| Application | `handlers.py` | `_attempt_dto`, `_ContactAttemptHandler` + 2 subclasses, list handler |
| Infrastructure | `admission_contact_attempts_table.py` | new — own `MetaData()` |
| Infrastructure | `admission_contact_attempt_mapper.py` | new — zero-translation, 8 keys |
| Infrastructure | `admission_contact_attempt_repository.py` | new — one write |
| Schemas | `schemas/admission.py` | 3 schemas (2 writes `extra="forbid"`, 1 response) |
| API | `api/v1/admission.py` | 2 helpers + `_run_contact` + 3 routes (12 → **15** endpoints) |
| Migration | `alembic/versions/b2c3d4e5f8a9_…py` | new — 1 table, 2 indexes, PG-only FK |

---

## 3. Outward-facing behaviour changes — **read this section**

### 3.1 Two aggregate methods changed their return type

`AdmissionRequest.schedule_contact()` and `.record_contact()` previously
returned `None` (ACT-17 shipped them as domain-only transitions, deliberately —
see the ACT-17 report §4). They now **return the `AdmissionContactAttempt`**
they appended, and both take new keyword arguments:

```
schedule_contact(*, next_follow_up_date, notes=None, changed_by=None, reason=None)
record_contact(*, result, notes=None, next_follow_up_date=None, changed_by=None, reason=None)
```

`next_follow_up_date` on `schedule_contact` and `result` on `record_contact`
are **required** — §19.4 states *"a scheduled date is required"* for the former,
and an attempt with no result is not a recorded contact. Any caller outside the
admission package would break; there is none (`grep` shows the two handlers and
the tests as the only call sites).

### 3.2 The two write routes return the **attempt**, not the request

`POST /admission-requests/{id}/schedule-contact` and `.../record-contact`
return **201** with an `AdmissionContactAttemptResponse`. Every other admission
transition route returns **200** with the request. The asymmetry is deliberate:
these routes create a resource, and the caller needs the attempt's identity.
The request's new status is still observable — `GET /admission-requests/{id}`
returns `CONTACT_SCHEDULED`/`CONTACTED` immediately, asserted in both write
tests.

`extra="forbid"` on both bodies refuses `attempted_at`, `attempted_by`,
`result`-on-schedule, and any `reminder_*`/`task_*`/`escalate` field with a
**422** — eight parametrised cases.

### 3.3 Two rows land in one unit of work

A contact write appends **both** the attempt row and the ACT-17 status-history
row, then commits once, then publishes. Events are published post-commit, so a
rejected command publishes nothing
(`test_a_rejected_command_publishes_nothing`). The two rows stay distinct: the
history `reason` is **NULL**, never the attempt's `result` — see §9.

---

## 4. Boundary observation — BR-109 versus the exhaustive §19.4 matrix

**This is the one place where the sources needed reconciling, and it was
reconciled without deviating from either.**

BR-109 says *"A person may be contacted multiple times"*. §19.4's matrix has
**no `CONTACTED → CONTACTED` self-edge**, and line 426 declares the matrix
exhaustive: *"An edge absent from it is rejected, and a transition command must
refuse it with `InvalidAdmissionStateError` → **409**"*.

Adding a same-state exception was rejected. It would have required carving a
hole in ACT-17's own silent-widening detector
(`test_rejected_edge_raises_and_changes_nothing`, parametrised over self-edges),
and widening a FROZEN matrix is an amendment, not an implementation decision.

**Resolution.** BR-109 is served by the authorized cycle
`CONTACTED → CONTACT_SCHEDULED → CONTACTED` (or back through `WAITING`), each
pass appending its own row. This is §19.6's own reading: *"rescheduling a
contact is a **new** scheduled attempt"*. A same-state repeat stays a **409**.

Covered at three layers, and documented in `record_contact`, in
`RecordContactHandler` and in the route docstring:

| Layer | Test |
|---|---|
| Domain | `test_a_same_state_repeat_is_still_refused` |
| Application | `test_illegal_edge_is_conflict_and_persists_nothing`, `test_br_109_multiple_contacts_via_the_authorized_cycle` |
| Infrastructure | `test_br_109_many_attempts_on_one_request` |
| API | `test_a_same_state_repeat_is_409`, `test_br_109_multiple_contacts_via_the_authorized_cycle` |

A related consequence, also asserted: **`NEW → CONTACTED` is absent from the
matrix too**, so `record-contact` on an untouched request is a 409 and appends
nothing (`test_record_directly_from_new_is_409`). Reception must queue or
schedule first. If the owner intends a one-step "walked in and we talked to
them" path, that is an A1 amendment request, not a defect here.

---

## 5. Permissions — no code created, none seeded

§19.7 line 514 rules the write side: *"create a request, add a note, schedule a
contact, record a contact attempt, queue for follow-up | **`admission.create`**
— existing"*. Line 513 rules reads → **`admission.view`**. Line 525 caps the
whole band: *"ACT-17 through ACT-22 may create **no** permission code beyond
`admission.decide`."*

| Route | Code |
|---|---|
| `POST …/schedule-contact` | `admission.create` |
| `POST …/record-contact` | `admission.create` |
| `GET …/contact-attempts` | `admission.view` |

The router uses exactly five codes — `view`, `create`, `cancel`, `enroll`,
`decide` — unchanged from ACT-17. Nothing was seeded. Three tests fix this from
both sides: `admission.view`-only is 403 on both writes,
`admission.create`-only is 403 on the read, and
`test_writes_are_not_gated_by_admission_decide` proves a user holding every
admission code **except** `admission.decide` can still schedule a contact —
recording a contact is reception work, not a management decision.

---

## 6. Field 11 — tests required, item by item

Field 11: *"Create and list tests; an append-only test; tenant-isolation and
migration tests; a test that an attempt is never silently deleted."*

| Requirement | Where it is discharged |
|---|---|
| **Create** | domain `TestContactAttemptEntity` + `TestContactTransitionsOwnTheAttempt`; application `TestContactAttemptHandlers`; API `test_schedule_appends_…`, `test_record_appends_…`; infra `TestContactAttemptRoundTrip` |
| **List** | application `TestListAdmissionContactAttempts` (6); API `test_log_is_ordered_and_empty_before_any_contact`; infra `TestContactAttemptOrdering` |
| **Append-only** | infra `TestContactAttemptIsAppendOnly` (5); API `test_the_log_has_no_write_surface` (405 on four methods); application `test_the_log_has_no_update_or_delete_surface`; migration `test_contact_attempts_has_no_version_column` |
| **Tenant isolation** | infra `TestContactAttemptTenantIsolation` (5, incl. unscoped-write `ValueError`); application `test_tenant_isolation_on_the_log_itself`; API `test_the_log_is_tenant_scoped`, cross-tenant read **403** / write **404** |
| **Migration** | `tests/infrastructure/admission/test_admission_contacts_migration.py` (7) — upgrade → downgrade → re-upgrade, columns, indexes, nullability, single head, `down_revision` |
| **Never silently deleted** | infra `test_an_attempt_is_never_silently_deleted` and `test_add_is_the_only_write`; API 405 sweep; asserted **against the class**, so adding an `update`/`remove` later fails |

New test files:

* `tests/infrastructure/admission/test_admission_contact_attempt_repository.py` — **25 tests**
* `tests/infrastructure/admission/test_admission_contacts_migration.py` — **7 tests**

New test classes in existing files: `TestContactAttemptEntity` and
`TestContactTransitionsOwnTheAttempt` (domain), `TestContactAttemptHandlers`
(12) and `TestListAdmissionContactAttempts` (6) (application), and
`TestAdmissionContactAttempts` (API — **21 test functions, 28 collected cases**
after parametrisation).

### 6.1 How the pre-existing tests were updated

Four kinds of change, all mechanical, none weakening an assertion:

1. **Two domain call sites** — `schedule_contact()` / `record_contact()` now
   require arguments, so `TRANSITION_KWARGS` supplies `next_follow_up_date` for
   `CONTACT_SCHEDULED` and `result` for `CONTACTED` in `_drive`, and
   `test_history_accumulates_in_order_across_a_chain` passes them explicitly.
   ACT-17's own comment anticipated this.
2. **Two fixtures** create the new table: the application `session` fixture and
   the API `test_engine` fixture. `_clean_tables` in the API suite now deletes
   `admission_contact_attempts` **first**, before the history, the notes and the
   requests.
3. **Nine migration head assertions** retargeted `a1b2c3d4e5f7` →
   `b2c3d4e5f8a9` across eight suites plus
   `test_admission_pipeline_history_migration.py` (which asserted
   `[NEW_REVISION]` and now names the ACT-18 head explicitly, so it keeps
   testing "single head" rather than "my revision is the head").
4. **The API module docstring** moved from "the 12-endpoint surface" to "the
   15-endpoint surface".

One production comment was also corrected: the endpoint-count comment in
`app/api/v1/admission.py` claimed "OpenAPI 73 → 76", a figure inherited from an
older act's convention that does not match this app. It now records the
empirically measured **153 → 156 paths / 205 → 208 methods**, counted from
`app.openapi()`.

---

## 7. Field 12 — acceptance criteria

Field 12: *"Each attempt records date, user, result and notes; history is
append-only; the shape follows BR-105/109 exactly."*

| Criterion | Status | Evidence |
|---|---|---|
| Date recorded | **met** | `attempted_at` NOT NULL, server-generated; `test_a_recorded_attempt_round_trips_every_field` |
| User recorded | **met** | `attempted_by` from ambient `ICurrentUser`; API asserts `attempt["attempted_by"]` truthy |
| Result recorded | **met** | required on `RecordContact`, NULL on a scheduled attempt (the contact has not happened) |
| Notes recorded | **met** | `notes` on the attempt, distinct from `admission_notes` (§9) |
| Next follow-up recorded | **met** | on the attempt only — §11 holds the ACT-19 boundary |
| History append-only | **met** | four structural enforcement points, §2.3 |
| Shape follows BR-105/109 exactly | **met** | equality assertions at three layers, §2.1 |

---

## 8. Field 9 / ADR-028 — schema conformance

| Rule | Status |
|---|---|
| Additive only | **met** — one `CREATE TABLE`, two `CREATE INDEX`, one PG-only FK. No column altered, no drop |
| `tenant_id` NOT NULL from the first migration | **met** — TI-1 |
| Single alembic head | **met** — `b2c3d4e5f8a9 (head)` |
| No `version` on an append-only leaf | **met** — asserted in the table, the migration and the response |
| Reversible downgrade | **met, and completely** — unlike `a1b2c3d4e5f7` this revision creates no PostgreSQL enum, so there is no "PG has no `DROP VALUE`" residue. `downgrade()` drops FK → indexes → table and the migration test proves upgrade → downgrade → **re-upgrade** |
| FK on PostgreSQL only | **met** — SQLite cannot `ALTER … ADD CONSTRAINT` (precedent `a4e8c2f9b1d6`) |
| Index naming | **met** — `ix_admission_contact_attempts_tenant_id`, `…_admission_request_id` |
| Existing rows stay valid | **met** — `test_existing_admission_rows_survive_the_upgrade` runs the upgrade *around* a pre-existing `CANCELLED` request and asserts the new log starts empty |

---

## 9. Field 14 — explicit non-goals, confirmed not built

Field 14: *"A contact attempt is **not** an admission note and must not replace
or absorb it. Notes stay free text; attempts are structured history. No
notification, no reminder, no task — those are Operations Center and blocked by
GOV-07."*

**Notes were not absorbed.** The two surfaces are separate at every layer, and
four tests hold the line:

* domain `test_the_attempt_is_not_a_note` — different identifier types, and a
  note does not change the status;
* application `test_an_attempt_writes_no_admission_note`;
* API `test_an_attempt_is_not_an_admission_note` — `/notes` returns only the
  note, `/contact-attempts` only the attempt, and neither response carries the
  other's field name;
* API `test_the_transition_history_does_not_absorb_the_result` — the attempt's
  `result` is **not** copied into the status-history `reason`, which stays NULL.

That last one is the reason `reason` is deliberately **not** threaded through
`_ContactAttemptHandler`: copying `result` or `notes` into the history reason
would be exactly the conflation field 14 forbids, arriving by the back door.

**No notification, reminder or task was built.** §19.6 line 501 keeps every
reminder/task/overdue/escalation term forbidden. Confirmed absent: no such
column, no such field on either request schema (`extra="forbid"` returns 422 for
the `reminder_at`, `task_id` and `escalate` smuggling attempts), no scheduler, no
outbound call. The migration test
`test_the_revision_creates_nothing_belonging_to_a_later_act` scans every column
name in the new table and in `admission_requests` for `reminder`, `task`,
`overdue` and `escalat` and fails on a match.

The two domain events (`AdmissionContactScheduled`,
`AdmissionContactRecorded`) are in-process records published through
`InMemoryEventPublisher`, with no subscriber. `AdmissionContactRecorded`
deliberately omits `notes`, so free text cannot travel on an event.

---

## 10. Risks named in field 15

| Risk | Mitigation | Test |
|---|---|---|
| *"Merging notes and attempts destroys the distinction the sources draw"* | separate entity, table, repository, schema, route and permission path; the history `reason` stays NULL | 4 tests, §9 |
| *"Emitting a reminder builds a fragment of the blocked Operations Center"* | no reminder concept at any layer; vocabulary scan in the migration test | `test_the_revision_creates_nothing_belonging_to_a_later_act`, 3 × 422 |

Two further risks handled that field 15 does not name:

* **A back door into the two states without a row.** Avoided by extending the
  existing aggregate methods instead of adding a second pair (§2.2).
* **A half-applied transition on a bad payload.** The attempt is constructed —
  and its 500/2000 bounds validated — **before** `_transition()`, so validation
  precedes conflict. `test_validation_precedes_conflict` and
  `test_a_rejected_payload_leaves_no_half_applied_transition` assert the
  ordering; the API's overlong-field cases return 422 and append nothing.

---

## 11. Residual items and follow-ups

Not defects; boundaries held on purpose.

1. **`admission_requests.next_follow_up_date` is ACT-19's.** §19.5 rules the
   attempt *"is the source of truth"* and the request column *"is a stored
   projection"*. This act writes the date **only on the attempt**; the migration
   creates neither the column nor
   `ix_admission_requests_next_follow_up_date`, and says so in its docstring.
   `test_the_revision_creates_nothing_belonging_to_a_later_act` asserts both
   absences, so ACT-19 will have to delete that assertion deliberately.
2. **Frontend deferred** (field 8). No reception UI consumes the three routes
   yet; ACT-19 owns `frontend/src/screens/ReceptionToday.tsx`.
3. **`result` has no vocabulary.** Free text until one is ratified. The five
   recommendation labels are ACT-20's, which remains BLOCKED on the demand
   threshold.
4. **`NEW → CONTACTED` remains closed** (§4). Reception queues or schedules
   first. Opening it is an A1 amendment.
5. **`admission_management_decisions` is ACT-21's** — asserted absent at this
   revision.

---

## 12. Conclusion

ACT-18 is **complete and verified**. The BR-105/109 contact history exists as
first-class, append-only business history across all five layers, with the
ratified eight-field shape asserted for equality at three of them. The two
commands released by §19.6 are implemented as the only paths into
`CONTACT_SCHEDULED` and `CONTACTED`, so no state can be reached without its
attempt row. No permission code, no pipeline state, no command name and no field
was invented. Notes and attempts remain distinct surfaces, and no fragment of
the blocked Operations Center was built.

The one tension between sources — BR-109's repeated contacts against the
exhaustive §19.4 matrix — was resolved inside the ratified matrix via the
authorized cycle rather than by widening it, and is recorded in §4 for the
owner's review.

| Gate | Result |
|---|---|
| `python -m pytest -q` | **3472 passed, 4 skipped** |
| `npm run typecheck` | **clean** |
| `npm run test -- --run` | **41 files, 329 tests passed** |
| `python -m alembic heads` | **`b2c3d4e5f8a9 (head)`** — single |

Nothing was staged or committed. `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is
unmodified. Next in the execution order: **item 29, ACT-19 — follow-up dates
and the reception follow-up queue**.






