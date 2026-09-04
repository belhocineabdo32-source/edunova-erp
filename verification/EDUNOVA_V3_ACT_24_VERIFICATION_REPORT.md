# ACT-24 Verification Report — Placement test, result and recommended level

| Field | Value |
|---|---|
| **Act** | ACT-24 — Placement test, result and recommended level |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §960–977 (execution order item **34**, scope **L**) |
| **Governing authorization** | **ADR-033 §20 (Amendment A2)**, ratified 2026-08-24. §20.6 fixes the four DDL items and the column shapes; §20.8 is the complete vocabulary list; §20.9 authorizes **zero** new permission codes; §20.2 places both sides in **Admission**. GOV-03 ratified 2026-08-24 — the mapping specification it demanded is **no longer required**, because §20.6 rules the recommendation *recorded* rather than *produced*. ADR-034 §13's assessment-type freeze is narrowed for the `admission_placement_*` prefix only |
| **Date** | 2026-08-26 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `f6a7b8c4d5e6` — single head confirmed |

---

## 1. Verification gates

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3886 passed, 4 skipped** (520.36s) |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 362 tests passed** |
| Migration head | `python -m alembic heads` | **`f6a7b8c4d5e6 (head)`** — single |

ACT-24 coverage:

| Suite | Count |
|---|---|
| `tests/domains/admission/test_placement_domain.py` | **31 passed** (new file) |
| `tests/domains/admission/test_placement_no_derivation.py` | **29 passed** (new file — the field-12 static scan) |
| `tests/infrastructure/admission/test_admission_placement_repository.py` | **20 passed** (new file) |
| `tests/infrastructure/admission/test_admission_placement_migration.py` | **11 passed** (new file) |
| `tests/application/admission/test_admission_placement_application.py` | **38 passed** (new file) |
| `tests/api/business/test_admission_api.py` — placement classes | **28 passed** |
| `frontend/src/screens/Admission.test.tsx` | **38 passed** (+16) |

The act adds **157 backend tests** and **16 frontend tests**, taking the measured
totals from 3719/346 (ACT-23) to **3886 backend** and **362 frontend**. No test
was skipped, weakened or deleted to make a suite pass. Nothing was staged or
committed, and `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is unmodified.

---

## 2. What was implemented

### 2.1 Three DDL items and nothing else

`backend/alembic/versions/f6a7b8c4d5e6_act24_admission_placement_tests.py`,
`down_revision = "e5f6a7b8c3d4"` (ACT-23), creates §20.6's items 2, 3 and 4 —
item 1, `programs.requires_placement_test`, shipped in ACT-23 and is not touched.

| Table | Columns | Notable shape |
|---|---|---|
| `admission_placement_tests` | 11 | `admission_request_id` is the **only** anchor to the person; `requires_flag_at_scheduling BOOLEAN NOT NULL`; `status placementteststatus NOT NULL`; `scheduled_date DATE NULL`; `version INTEGER NOT NULL DEFAULT 1` |
| `admission_placement_results` | 10 | `raw_outcome VARCHAR(2000) NULL` (free text); `recommended_level_id VARCHAR(36) NOT NULL` **and no server default**; `uq_placement_result_per_test` |
| `admission_placement_level_overrides` | 8 | **no `version` column** — append-only leaf, §11 `admission_request_status_history` precedent; `reason` nullable; `decided_at` server-generated |

`tenant_id` is `NOT NULL` on all three from this, their first migration (TI-1).
Three tenant-scoped indexes, exactly the field-9 set:
`(tenant_id, admission_request_id)`, `(tenant_id, placement_test_id)`,
`(tenant_id, placement_result_id)`. FKs are created on PostgreSQL only (SQLite
cannot `ALTER TABLE … ADD CONSTRAINT` — house precedent `a4e8c2f9b1d6`), each
anchored inside Admission's own island: **no FK to `levels` or `programs`**
(cross-BC reference identity is validated by the frozen readers, not the schema —
R-2/§9) and **none to `enrollments`** (E-1).

**The new enum is not the ADR-033 §11 case.** `placementteststatus`
(`SCHEDULED`/`COMPLETED`/`CANCELLED`) is a *new type*, created by
`sa.Enum(...).create(checkfirst=True)` and dropped on downgrade. That is a
`CREATE TYPE`, not the `ALTER TYPE … ADD VALUE` of `a1b2c3d4e5f7`, so **no
`autocommit_block`** is needed and A1's "PostgreSQL has no DROP VALUE" caution
does not apply — this downgrade is complete and reversible.
`PgEnum(..., create_type=False)` on the column keeps `create_table` from emitting
a second `CREATE TYPE`, which is the `DuplicateObject` collision BCMP-006 hit
live. On SQLite the type compiles to `VARCHAR`, which is what lets the shared
migration tests run there.

### 2.2 Layers

- **Domain** — three entities. `PlacementTest(AggregateRoot)` with
  `schedule()` / `complete()` / `cancel()`; `PlacementResult(AggregateRoot)` with
  `record()`; `PlacementLevelOverride(Entity)` with `record()`. One value object,
  `PlacementTestStatus(str, Enum)` — three states, linear, no branch. Three
  events: `PlacementTestScheduled`, `PlacementTestCompleted`,
  `PlacementLevelOverridden`.
- **Ports** — `app/domains/admission/repositories/` is a **package**, so the
  three ports live at `placement_test_repository.py`,
  `placement_result_repository.py`, `placement_level_override_repository.py`.
  The result and override ports declare **`add` plus reads only** — no `update`,
  no `remove`, no `delete`. The test port has `update` (it has one real
  transition, SCHEDULED → COMPLETED) but still no `remove`/`delete`.
- **Application** — `SchedulePlacementTestCommand`,
  `RecordPlacementResultCommand`, `OverridePlacementLevelCommand`;
  `ListPlacementTestsQuery`, `GetPlacementResultQuery`,
  `ListPlacementLevelOverridesQuery`; six handlers; `PlacementTestDTO`,
  `PlacementResultDTO`, `PlacementLevelOverrideDTO`. All `Result[T, Failure]`
  with the house error map.
- **Persistence** — three core tables, three mappers, three tenant-scoped
  SQLAlchemy repositories with ID-008A ownership probes.
- **API** — six routes, six schemas, `version` never exposed.
- **Frontend** — `PlacementPanel.tsx` plus six client methods and seven types.

### 2.3 Six routes, zero new permission codes

| Method | Path | Permission | Status |
|---|---|---|---|
| POST | `/admission-requests/{request_id}/placement-tests` | `admission.create` | 201 |
| GET | `/admission-requests/{request_id}/placement-tests` | `admission.view` | 200 |
| POST | `/placement-tests/{placement_test_id}/result` | `admission.create` | 201 |
| GET | `/placement-tests/{placement_test_id}/result` | `admission.view` | 200 / 404 |
| POST | `/placement-results/{placement_result_id}/level-overrides` | `admission.decide` | 201 |
| GET | `/placement-results/{placement_result_id}/level-overrides` | `admission.view` | 200 |

`admission.decide` was already authorized by A1 §19.7 and seeded in ACT-21, so
**§20.9's zero-new-codes rule holds** — no permission-catalogue row was added and
no seed script was touched. There is **no PATCH and no DELETE on any placement
path**, at any layer: §20.6's "No UPDATE and no DELETE path may exist at any
layer" is enforced by the ports (§2.2), by the router, and by a test that
enumerates the placement route table.

---

## 3. The three invariants field 12 names

### 3.1 A result never automatically mutates enrollment

Recording a result writes exactly one row in `admission_placement_results` and
flips its test to `COMPLETED`. It does **not** touch `admission_requests`,
`enrollments`, `groups` or any projection. Asserted at three layers: the
application handler test re-reads the request and the enrollment after recording
and finds both byte-identical; the API test asserts the request's status is
unchanged over HTTP; the frontend test asserts the detail screen still shows
`New request` after a result is recorded, and that the panel offers no apply,
enrol or promote button.

Placement is a **precondition of a transition, not a state** (§20.7), so
`WAITING_PLACEMENT` is neither written, cleared nor read by this act — it is left
exactly as ACT-17 shipped it (§20.10 item 4). The gate is ACT-25.

### 3.2 The recommended level is advisory

`recommended_level_id` is `NOT NULL` and has **no server default** — §20.6 forbids
a default level, so a result cannot exist without a human having chosen one, and
nothing can quietly supply one. Nothing reads the column to act on it: the level
is rendered as `code · name` on the frontend and returned verbatim by the API.
The list route returns tests **oldest-first and unreduced** — no "current" test
is selected and no satisfaction verdict is computed, because picking a winner
among rows would be the derivation §20.6 forbids.

### 3.3 An override is recorded, not a silent replacement

`OverridePlacementLevel` **appends** to `admission_placement_level_overrides` and
never writes `recommended_level_id`. Asserted in the application suite (the
result row's `recommended_level_id` and `version` are unchanged after two
overrides), in the API suite, and on the frontend (the result card still shows
`L1 · Level 1` while the trail shows `L2 · Level 2`). Two overrides are both
retained, and **neither is marked as the winning one** — the frontend test reads
the trail's cells and asserts no cell text marks a winner, and the table headers
are exactly `['Overridden to', 'Decided', 'By', 'Reason']`.

---

## 4. Field 12's fourth clause — no derivation logic anywhere in the diff

> *"no band table, no threshold constant, no mapping function, no default level."*

This is an assertion about **absent** code, which no ordinary test can make, and
the repo had no precedent for one. It is delivered as a new AST-scanning
architecture test, `tests/domains/admission/test_placement_no_derivation.py`
(**29 tests**):

- **20 placement-only modules are scanned whole** — the three entities, the
  status value object, the three domain ports, the three events, the three core
  tables, the three mappers, the three infrastructure repositories, and the
  migration.
- **7 shared modules are scanned by member name** — `identifiers.py`, the four
  `application/admission/*.py` modules, `schemas/admission.py` and
  `api/v1/admission.py`. Only `ClassDef`/`FunctionDef` nodes whose name contains
  `placement` are inspected, so another act's legitimate `enroll` or `group` code
  in the same file cannot false-positive.
- **Docstrings are stripped** before scanning (`#` comments never reach the AST),
  so the migration's own prose about what it does *not* create — which names
  `band`, `threshold`, `score` and `fee` explicitly — does not trip the scan while
  the executable code is still fully covered.
- **Identifiers only**: `ClassDef`/`FunctionDef` names, `Name.id`,
  `Attribute.attr`, `keyword.arg`, `ast.arg`, `ast.alias`.
- `FORBIDDEN` = `score`, `band`, `grade`, `threshold`, `weight`, `percent`,
  `bucket`, `derive`, `derivation`, `compute_level`, `map_outcome`,
  `default_level`, `scoring`, `retake`, `reschedul`, `fee`, `price`, `amount`,
  `currency`, `enroll`, `group`, `promote`.
- `ALLOWED_IDENTIFIERS` = `upgrade`, `downgrade`, `mappings` — Alembic and
  SQLAlchemy vocabulary that collides with `grade` and `map` as substrings.

**The detector is itself tested.** A scan that can never fire is worthless, so
one test feeds it a synthetic derivation helper and asserts it fires:

```python
def test_the_scan_would_catch_a_real_derivation_helper() -> None:
    tree = ast.parse(
        "def derive_level(raw_outcome):\n"
        "    PLACEMENT_BAND_THRESHOLD = 60\n"
        "    return DEFAULT_LEVEL_ID\n"
    )
    _strip_docstrings(tree)
    offending = _offending(_identifiers(tree))
    assert offending
    assert {term for _, term in offending} >= {"derive", "threshold", "band"}
```

A further test in the module asserts no placement port offers an `update` or a
`delete` on the append-only tables, and the migration suite asserts no created
column name contains any forbidden term.

---

## 5. Field 11 — tests required, item by item

| Field 11 requirement | Where | Result |
|---|---|---|
| Recording and retrieval tests | domain 31, application 38, repository 20, API 28 | schedule/list, record/get, override/list at every layer |
| **Recording a result mutates no enrollment** (OD-2) | application + API + frontend | §3.1 — three layers |
| Override works **and the recommendation row is unchanged** | application + API + frontend | §3.3 |
| **No UPDATE or DELETE path exists on the override table** | port test, route-table test, `test_placement_no_derivation.py` | §2.2, §2.3 |
| Tenant isolation (403 cross-tenant / 404 missing) | API suite, ID-008A probes | `_probe_placement_test_owned` / `_probe_placement_result_owned` return 404 for missing and 403 for foreign, with no data leaked in either body |
| Migration tests | `test_admission_placement_migration.py` (11) | upgrade/downgrade/re-upgrade; three tables created and dropped; NOT NULL `tenant_id`; the unique constraint; the three indexes; no `version` on the override table; single head; `down_revision` chain to `e5f6a7b8c3d4` |

---

## 6. Frontend — field 8

> *"A recording surface and a result display. No score, band or grade input —
> `raw_outcome` is free text and `recommended_level_id` is a level picker."*

`frontend/src/components/PlacementPanel.tsx` (~390 lines) is rendered by
`AdmissionDetail` between the Lifecycle card and the Management-decision card. It
is a `<section className="card" aria-labelledby="placement-heading">`, which is
how the tests scope to it — the repo has **no `data-testid` in production
components**, so `getByRole('region', { name: 'Placement' })` is the house
pattern. The panel returns `null` when the principal holds neither
`admission.view` nor `admission.create`.

The five controls are, verbatim:

```
Scheduled date (optional)
Recommended level (required)
Outcome notes (optional, max 2000) — free text, not a score or a grade
Override to level (required)
Reason (optional, max 2000)
```

There is **no number input anywhere** in the panel: a test asserts
`queryAllByRole('spinbutton').length === 0` and
`querySelectorAll('input[type="number"]').length === 0`, and — because the
disclaimer label honestly contains the word "score" — enumerates the exact label
list and asserts the only `/score|band|grade/` match is that disclaimer. The
result POST body is asserted to be exactly `{recommended_level_id, raw_outcome}`
with 23 forbidden keys absent; the override POST body likewise with 9.

Three notices state plainly what did **not** happen:

- `Placement test scheduled — the request's status did not change`
- `Result recorded — the recommended level is advice, and nothing was enrolled or moved`
- `Override recorded beside the recommendation — nothing was executed`

The override table's caption says *"Append-only — every override stays here, and
none of them is marked as the winning one"*. The tests table's caption explains
that `Required then` is the flag **as of scheduling**, not today's program flag.

`client.ts` gains six methods and seven types. There is **no update or delete
method for any placement resource** — the absence is by design, and mirrors the
port and route layers.

Frontend permission behaviour, all asserted: a viewer (`admission.view` only)
sees the test and result but no write controls; a principal without
`admission.decide` sees the override trail but no override control; a principal
holding only `admission.cancel` sees no panel at all. No
Edit/Delete/Remove/Undo/Revoke/Cancel/Retake/Reschedule button exists. A
`SCHEDULED` test shows no result card and raises no `role="alert"`. A 409 from a
second result surfaces as a refusal instead of a success notice.

---

## 7. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed by |
|---|---|
| No re-evaluation on contest; `retake` stays forbidden vocabulary | `retake` is in `FORBIDDEN`; no retake table, column, flag or route. Multiple test rows per request are *permitted* only because forbidding them would need a constraint no source justifies — §20.10 item 1, "permission by silence is not authorization to build a retake flow" |
| No fee, price or amount column | `fee`/`price`/`amount`/`currency` in `FORBIDDEN`; the migration test scans created column names; the panel has no fee input. CR-A6's 500 DA placement fee stays blocked behind GOV-09 |
| No automatic enrollment or group change | §3.1; `enroll`/`group`/`promote` in `FORBIDDEN`; no FK to `enrollments` (E-1) |
| No new assessment *type*, and **no Assessment-BC artifact of any kind** | Nothing under `app/domains/assessment/`, `app/application/assessment/` or the assessment tables was touched; ADR-034 §13's freeze is narrowed for the `admission_placement_*` prefix only |
| No placement for an already-enrolled student | No route or command accepts a student or enrollment id — the only anchor is `admission_request_id`. §20.10 states that capability does not inherit Admission's ownership |
| No `PlacementPolicy`, band table, threshold constant, mapping function or default level | §4 |
| No applicant data copied onto a placement table | R-4 capture-only — the three tables carry no name, phone or guardian column; the applicant is reached through `admission_request_id` |
| No change to `admission_requests` | No status column, no new `admissionstatus` value, no projection column; `WAITING_PLACEMENT` untouched |
| No new permission code | §20.9 — zero codes; no seed script touched |

---

## 8. Field 15 — the named risks

| Risk | Defence |
|---|---|
| *"Auto-applying a recommended level to an enrollment breaks an explicit OD-2 invariant."* | No handler, router or component writes an enrollment. Tested at application, API and UI layers (§3.1), and `enroll`/`group`/`promote` are forbidden identifiers in the placement diff |
| *"Inventing scoring bands invents the business rule this plan is forbidden to create."* | The 29-test AST scan (§4), whose detector is itself tested. `raw_outcome` is a `VARCHAR(2000)` nothing parses; `recommended_level_id` is `NOT NULL` with no default |
| *"Rewriting `recommended_level_id` on override … destroys the audit trail."* | The override command appends only; the result port has no `update`; the result row's `version` is asserted unchanged after two overrides |
| *"…or giving the override table an UPDATE/DELETE path…"* | No `version` column (so no optimistic-lock surface exists to update against), no `update`/`remove`/`delete` on the port, no PATCH/DELETE route, no client method, and three separate tests asserting each absence |

---

## 9. Collateral repair — a dropped `AddAdmissionNoteCommand` field

The full-suite gate surfaced **6 failures unrelated to placement**: four in
`tests/api/business/test_admission_api.py` (`TestAdmissionCrud::test_add_note_and_confirm_enrollment`,
`TestAdmissionNotesRead::test_written_notes_are_readable_in_order`,
`TestAdmissionNotesRead::test_foreign_request_403_no_data`,
`TestAdmissionContactAttempts::test_an_attempt_is_not_an_admission_note`) and two
in `tests/application/admission/test_admission_application.py::TestAddAdmissionNote`,
all with:

```
AttributeError: 'AddAdmissionNoteCommand' object has no attribute 'created_by'
  app\application\admission\handlers.py:978
```

Reproduced in isolation, so it was not pollution from the new scan module.
`git show HEAD:backend/app/application/admission/commands.py` proved the
committed class ends `created_by: str | None = None`, and the working copy did
not — an earlier act's Edit, whose hunk appends the placement commands directly
after that class, had dropped the last field. Restored:

```python
class AddAdmissionNoteCommand(Command):
    tenant_id: str
    request_id: str
    content: str
    created_by: str | None = None
```

A field-line skeleton diff of `commands.py`, `queries.py` and `dtos.py` against
`git show HEAD:` was then run to look for further silent deletions: it showed
**only additions**. After the restore the two files' suites return 307 passed and
the full backend suite returns 3886 passed / 4 skipped.

This was the only backend failure in the act, and it was a pre-existing working-copy
regression, not a defect in ACT-24's change.

---

## 10. Residual items and follow-ups

1. **ACT-25 owns the gate** (item 35): the placement gate as a precondition on
   the existing `Confirm` command — no migration, no new state, no new edge.
   Until it lands, a program can declare that it requires a placement test and
   admission will not enforce it. That is the plan's staging, not an omission.
2. **`recommended_level_id` and `overridden_to_level_id` have no FK to `levels`**,
   by R-2/§9 — the level id is reference identity validated by the frozen reader.
   A level deleted after a result is recorded leaves an id the panel renders as
   `—`; nothing crashes, and no cascade fires.
3. **Multiple placement tests per request are possible** and none is marked
   current. ACT-25 must decide what "placement is complete" means over a list
   without inventing a retake flow.
4. **Clearing `programs.requires_placement_test` is still unguarded** (carried
   from ACT-23 §9.4) and can now strand a placement result. ACT-25 is the natural
   place to revisit it.
5. **Scoring bands and the result-to-level mapping remain NOT_DECIDED.** §20.6
   removed the *need*, not the question. If an owner later specifies them, the
   AST scan in §4 is the file that must be amended deliberately — which is the
   point of it.
6. **The 500 DA placement fee (CR-A6) stays blocked** behind GOV-09. No fee
   surface exists to be repurposed.

---

## 11. Files touched

**New (backend):**

```
alembic/versions/f6a7b8c4d5e6_act24_admission_placement_tests.py
app/domains/admission/entities/placement_test.py
app/domains/admission/entities/placement_result.py
app/domains/admission/entities/placement_level_override.py
app/domains/admission/value_objects/placement_test_status.py
app/domains/admission/repositories/placement_test_repository.py
app/domains/admission/repositories/placement_result_repository.py
app/domains/admission/repositories/placement_level_override_repository.py
app/domains/admission/events/placement_test_scheduled.py
app/domains/admission/events/placement_test_completed.py
app/domains/admission/events/placement_level_overridden.py
app/infrastructure/persistence/admission/admission_placement_tests_table.py
app/infrastructure/persistence/admission/admission_placement_results_table.py
app/infrastructure/persistence/admission/admission_placement_level_overrides_table.py
app/infrastructure/persistence/admission/placement_test_mapper.py
app/infrastructure/persistence/admission/placement_result_mapper.py
app/infrastructure/persistence/admission/placement_level_override_mapper.py
app/infrastructure/persistence/admission/placement_test_repository.py
app/infrastructure/persistence/admission/placement_result_repository.py
app/infrastructure/persistence/admission/placement_level_override_repository.py
tests/domains/admission/test_placement_domain.py
tests/domains/admission/test_placement_no_derivation.py
tests/application/admission/test_admission_placement_application.py
tests/infrastructure/admission/test_admission_placement_repository.py
tests/infrastructure/admission/test_admission_placement_migration.py
```

**Modified (backend):** `app/domains/admission/identifiers.py`,
`app/domains/admission/{entities,events,value_objects,repositories}/__init__.py`,
`app/application/admission/{commands,queries,dtos,handlers}.py`,
`app/schemas/admission.py`, `app/api/v1/admission.py`, `app/db/base.py`,
`tests/api/business/test_admission_api.py`, plus the single-head assertions moved
to `f6a7b8c4d5e6`.

**New (frontend):** `src/components/PlacementPanel.tsx`.

**Modified (frontend):** `src/api/client.ts`, `src/screens/AdmissionDetail.tsx`,
`src/screens/Admission.test.tsx`.

---

## 12. Conclusion

ACT-24 is complete and verified. A placement test can be scheduled against an
admission request, its outcome recorded as free text beside a human-chosen
recommended level, and management can record an override **beside** that
recommendation without touching it. Three tables, `tenant_id NOT NULL` from their
first migration, one new PostgreSQL enum created and cleanly dropped, six routes,
zero new permission codes, and no UPDATE or DELETE path on either append-only
table at any layer.

The act's hardest requirement was the negative one — *no derivation logic
anywhere in the diff* — and it is enforced, not merely asserted in prose: a
29-test AST scan over 20 placement-only modules and the placement members of 7
shared ones, with a self-test proving the detector fires on a real derivation
helper. No band table, no threshold constant, no mapping function, no default
level, no fee, no retake, no Assessment-BC artifact, and no enrollment write.

Backend 3886 passed / 4 skipped, frontend 41 files / 362 tests, typecheck clean,
single migration head `f6a7b8c4d5e6`. Nothing staged or committed.

**Next in the plan's execution order:** item 35, ACT-25 — the placement gate on
admission approval, which consumes both ACT-23's flag and this act's tables.
ACT-20 (item 30) stays blocked on the demand threshold; items 38–40 stay blocked
behind GOV-04/GOV-05/GOV-10; ACT-15 and ACT-16 run last.
