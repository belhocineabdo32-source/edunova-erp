# ACT-25 Verification Report — Placement gate on admission approval

| Field | Value |
|---|---|
| **Act** | ACT-25 — Placement gate on admission approval |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §981–1002 (execution order item **35**, scope **M**) |
| **Governing authorization** | **ADR-033 §20.7 (Amendment A2)**, ratified 2026-08-24. §20.7 rules the gate a **guard on the existing `Confirm` command** — not a new pipeline state and not a new edge — so A1's §19.4 matrix is untouched and stays exhaustive. §20.5 supplies the five precedence rules. §20.9 authorizes **zero** new permission codes. §20.7 explicitly **declines** to wire `WAITING_PLACEMENT` |
| **Date** | 2026-08-26 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `f6a7b8c4d5e6` — unchanged, single head (ACT-25 adds no migration) |
| **Dependencies** | ACT-17 (the `CONFIRMED` state and the `Confirm` command), ACT-23 (`programs.requires_placement_test`), ACT-24 (the three placement tables and their readers) — all complete |

---

## 1. Verification gates

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3928 passed, 4 skipped** (598.21s) — was 3886/4 at ACT-24, **+42** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 370 tests passed** — was 362, **+8** |
| Migration head | `python -m alembic heads` | **`f6a7b8c4d5e6 (head)`** — single |

### 1.1 Where the 42 new backend tests are

| Suite | Count |
|---|---|
| `tests/application/admission/test_admission_placement_gate_application.py` | **32 passed** (new file, 749 lines) |
| `tests/api/business/test_admission_api.py::TestAdmissionPlacementGate` | **10 passed** (new class) |
| `tests/application/admission/test_admission_application.py` | **100 passed** — unchanged count; the ACT-17 suite was *rewired*, not extended (§2.5) |
| `frontend/src/screens/Admission.test.tsx` | **46 passed** (+8) |

The three ACT-25 backend suites together: **142 passed in 15.23s**.

---

## 2. What was implemented

### 2.1 The gate is a precondition, and that is the whole design

BR-005 — "admission cannot be approved until placement has been completed when
required" — is implemented as `ConfirmAdmissionRequestHandler._precondition`
(`backend/app/application/admission/handlers.py:659`), the hook the shared
`_TransitionHandler` base already offered and that every other transition
leaves at its default `None`.

`handle()` runs: resolve same-tenant (404 parity) → **`_precondition`** →
`request.confirm(...)` → `repository.update` → `_append_status_history` →
`uow.commit()` → `publish_many(request.pull_events())`. Because the guard runs
*before* the aggregate is touched, a refusal writes nothing at all: no version
bump, no history row, no `AdmissionRequestStatusChanged` event, no placement
row. That is asserted directly rather than inferred — `TestGateFires` reads the
stored version and the history table after a refusal and finds both untouched.

No state and no edge was added to §19.4. `AdmissionStatus` is unchanged, the
transition matrix is unchanged, and the gate is invisible to the other four
transitions, which continue to construct on four dependencies.

### 2.2 §20.5's two halves, met in one place

| Half | Rule | Implementation |
|---|---|---|
| **Whether the gate fires** | rule 1 — the Program flag decides | `self._programs.get_by_id(request.program_id)` through `ProgramRepository`, **never a direct read of the `programs` table**; missing or foreign-tenant program → `NOT_FOUND` (ID-008A F4 parity). `if not bool(program.requires_placement_test): return None` |
| **Whether it is satisfied** | rule 1 — the Admission record decides | `self._tests.list_by_request(...)`, satisfied by the first `COMPLETED` test for which `self._results.get_by_test(...)` is not `None` |
| **When the flag is read** | rule 2 — at confirmation time | The live flag, read inside the handler on every attempt. Turning the requirement on after an application arrived gates that application; turning it off releases it. Both directions are tested |
| **Disagreement** | rule 4 — neither overrides the other | A non-requiring program confirms even with an unsatisfied placement on file; a requiring program with no record is **never auto-satisfied** |
| **Participants** | rule 5 — not Assessment, not Enrollment | Nothing under `app/domains/assessment/` or `app/application/enrollment/` is read or written (E-1); `WAITING_PLACEMENT` is not touched |

`requires_flag_at_scheduling` is deliberately **not** consulted — see §5.1.

### 2.3 Matrix-first abstention

The first thing `_precondition` does is stand down:

```python
if not request.status.can_transition_to(AdmissionStatus.CONFIRMED):
    return None
```

A precondition may narrow a legal edge; it may never re-answer legality. Without
this, a `DECLINED` or `ENROLLED` request whose program requires placement would
be refused with a *placement* message — a wrong explanation for a request that
is simply terminal — and "the §19.4 matrix is unchanged" would be an assertion
rather than an observable property. With it, the aggregate keeps the first word
and answers `CONFLICT` → **409** exactly as it did before ACT-25.

This is covered at both layers: `TestMatrixUnchanged` confirms all six
non-source states still answer `CONFLICT` **even when placement is fully
satisfied**, and that the `DECLINED`/`ENROLLED` messages contain no mention of
placement; the API class asserts the same through HTTP (decline first, then
confirm → 409, `"placement"` absent from the body).

### 2.4 The refusal names what is missing

§20.7 requires the failure carry "enough detail for the UI to name the missing
placement rather than say 'not allowed'". The house error map hands the caller
`Failure.message` and nothing else, so `_placement_gate_message`
(`handlers.py:560`) discriminates four situations in prose:

| Situation | Message names |
|---|---|
| No test at all | "none has been recorded … Schedule a placement test and record its result" |
| A `SCHEDULED` test present | "One is scheduled … but its result has not been recorded" |
| `CANCELLED` only | "was cancelled, and a cancelled test does not satisfy the requirement" |
| `COMPLETED` without a result | "is complete but no result has been recorded for it" |

Code `INVALID_STATE` → **422** through the existing `_fail()` map
(`backend/app/api/v1/admission.py:498`). The helper reads statuses only: it
never reads `raw_outcome`, counts toward a threshold or derives a level. §20.6
forbids all three, and a gate is the most tempting place to smuggle one in.

### 2.5 Wiring — and the four things that did not change

The confirm route (`backend/app/api/v1/admission.py:975`) is the one transition
route that does **not** go through `_run_transition`, because the guard needs
three dependencies the other three transitions must not be given:
`ProgramRepository(db)` plus the two placement **readers**
(`_placement_tests_repo`, `_placement_results_repo`). Readers only — a gate that
could write a placement record could satisfy its own gate (field 14).

| Not changed | Evidence |
|---|---|
| **No migration** | `alembic heads` unchanged at `f6a7b8c4d5e6`; no new revision file. The guard is behavioural — no new status label, no enum change, no column |
| **No new route or schema** | The API test asserts `set(document["paths"]["/admission-requests/{request_id}/confirm"]) == {"post"}`, that `AdmissionTransitionCreate.properties == {"reason"}` with `additionalProperties: false`, and that no gate-shaped path or schema appeared in the OpenAPI document |
| **No new permission code** | Confirm remains `admission.decide`; the API test asserts the gate fires for a principal holding `ADMIN_CODES` and still 403s without `admission.decide` |
| **No new command or DTO** | `ConfirmAdmissionRequestCommand` is unchanged; the handler's constructor grew, its command did not |

The ACT-17 application suite was **rewired, not extended**: `_confirm` now
delegates to `_transition`, and `_transition` appends the three gate
dependencies for `ConfirmAdmissionRequestHandler` only. The programs its
`_seed_refs` creates leave `requires_placement_test` at its ACT-23 default of
`false`, so the gate fires nowhere in that module — its 100 tests still assert
exactly what they asserted before, which is the point.

---

## 3. Field 11 — tests required, item by item

| Field 11 requirement | Where | Result |
|---|---|---|
| A gate test for a program that **requires** placement | `TestGateFires` (application), `TestAdmissionPlacementGate` (API) | 422 whose message names the placement; status stays `NEW`; version, history and events untouched |
| A pass-through test for one that **does not** | `TestGateSilent` | Confirms with no placement at all; confirms while **ignoring** an unsatisfied placement (rule 4); a flag turned off releases a previously gated request |
| The gate **blocks rather than auto-creates** a placement record | `TestGateFires` + API + frontend | `_placement_rows(session) == ([], [], [])` after a refusal; `GET …/placement-tests` returns `[]`; the screen issues no placement POST |
| A **`SCHEDULED`-only** test does not satisfy the gate | `TestWhatSatisfiesTheGate` + API | 422 whose message says "scheduled"; also covered: `CANCELLED` does not satisfy, `COMPLETED`-without-result does not satisfy, `COMPLETED`+result does, and one satisfying test among several is enough |
| The **§19.4 matrix is unchanged** | `TestMatrixUnchanged` + API | §2.3 — all three legal source states still confirm; six others stay `CONFLICT` even when satisfied; the other four transitions stay ungated on four dependencies |
| **Tenant isolation** | `TestTenantIsolation` + API | A row-level foreign-tenant `COMPLETED` test **with a result** does not release the request; foreign program → `NOT_FOUND`; missing program → `NOT_FOUND`; foreign request → `NOT_FOUND` |

Two states have no command that reaches them (§20.8 releases exactly three
placement commands and no `CancelPlacementTest`), so the suite builds them
through the aggregate and the repository's version-guarded `update`:
`_cancel_test` calls `test.cancel()`, and `_complete_without_result` calls
`test.complete()` and drops the event. Both helpers say why in place — the
alternative would have been to leave two of the four "does not satisfy" cases
untested because no route exists to reach them.

The cross-tenant test plants its row with a direct insert, because that is the
only way to create a record that *would* satisfy the gate if the tenant scope
were ever dropped from either reader.

---

## 4. Field 8 — the frontend

> "An honest explanation of why approval is unavailable, naming the missing placement."

`frontend/src/screens/AdmissionDetail.tsx` gained state and a surface, and no
control:

* `confirmError` is kept **apart from** `error`, which replaces the whole screen
  with an `ErrorState`. A refusal is not a broken screen: the remedy is the
  Placement card further down the same page, and hiding it behind an error
  screen would hide the one thing the user needs.
* The message renders **verbatim** in an `role="alert"` block in the Lifecycle
  card, immediately beneath the Confirm button. The server is the only party
  that knows which precondition failed; a house paraphrase would lose the fact.
* A guidance line ("Placement is recorded in the Placement card below — schedule
  the test, then record its result…") appears **only** when the message actually
  mentions placement. A §19.4 conflict is a different problem and pointing it at
  the Placement card would be a wrong answer.
* **Confirm is not pre-emptively disabled.** Whether the gate fires depends on
  `programs.requires_placement_test`, which the Program BC owns and this screen
  may not be permitted to read (§20.5 rule 1). A UI that guessed would either
  hide a legal action or promise an illegal one.

Eight tests in `describe('AdmissionDetail placement gate (ACT-25)')` cover: the
message repeated verbatim with one POST and no status change; the screen staying
intact with the Placement card and the schedule control still present; the
guidance line present for a placement refusal and **absent** for a 409 that does
not mention placement; no placement POST issued by a refusal; the end-to-end
remedy (schedule → record result → Confirm succeeds → "Confirmed", stale alert
cleared, two confirm POSTs); the refusal still explained to a principal without
`programs.view`; and the Lifecycle card offering no waive/override/force/skip
/bypass control and not restating the requirement itself.

---

## 5. Divergences from the plan text, and why

### 5.1 Field 7's `requires_flag_at_scheduling` parenthetical

Field 7 reads: "it fires only when the request's Program has
`requires_placement_test = true` **at the moment of confirmation** (A2 §20.5
rule 2, and the value used is what ACT-24 recorded as
`requires_flag_at_scheduling`)".

The two halves of that sentence contradict each other, and the implementation
follows the first. `requires_flag_at_scheduling` is a column on a *placement
test* row: it records what the flag was when that test was scheduled. In the
primary gate case — a program requires placement and **no test exists** — there
is no row and therefore no snapshot to read, so a gate built on it could not
fire at all. It is also history, not the question being asked: §20.5 rule 2 puts
the live flag in charge, and rule 3's "a recorded result is never deleted" is
what preserves the audit value of the snapshot.

So the gate reads the live Program flag, and `requires_flag_at_scheduling`
remains what ACT-24 made it: the historical record of the scheduling decision,
displayed as such in the Placement card. A test asserts explicitly that the gate
does not consult it — a request whose only test was scheduled under a *true*
flag is still released once the program's flag goes false.

### 5.2 Field 10's `programs.view`

Field 10 lists "`programs.view` to read the flag". In the implementation the
**server** reads the flag as part of its own precondition; the caller never
does. So confirming requires `admission.decide` and nothing else, and a
principal without `programs.view` gets the same gate and the same explanation.
This is asserted at both layers (API: the gate fires across `ADMIN_CODES`;
frontend: the refusal is explained with `programs.view` removed). Field 10's
binding claim — **zero new permission codes** — holds either way.

---

## 6. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed by |
|---|---|
| Does **not** auto-create a placement record to satisfy its own gate | The handler holds two placement **readers** with no `add` path; the refusal leaves all three placement tables empty; the API `GET …/placement-tests` returns `[]`; the screen issues no POST |
| Does **not** block anything for programs that do not require placement | `TestGateSilent`; the ACT-17 suite's 100 tests run against default-`false` programs and are unchanged |
| Does **not** set or clear `WAITING_PLACEMENT` | The token appears nowhere in the diff. §20.7 declines the permission field 14 invited it to grant; who moves an enrollment out of that state stays undecided (§20.10) |
| Writes **no enrollment persistence** (E-1) | The handler takes no enrollment repository; no enrollment row is read or written on either the refusing or the passing path |
| No new pipeline state, no new edge | §2.1, §2.3 — `AdmissionStatus` and the §19.4 matrix are byte-identical |
| No scoring band, threshold or level derivation | `_placement_gate_message` reads statuses only; the gate never opens a result's `raw_outcome` or `recommended_level_id` |

---

## 7. Field 12 — acceptance criteria

| Criterion | Verdict |
|---|---|
| Approval is blocked **only** where the Program requires placement | ✅ §2.2, `TestGateSilent` |
| The block is **explained in the UI** | ✅ §4 — verbatim message plus a placement-specific pointer |
| The gate reads placement state **across the boundary cleanly** | ✅ Program through `ProgramRepository`, placement through the two ACT-24 reader ports; no cross-BC table read anywhere |
| **No state and no edge** added to the §19.4 matrix | ✅ §2.1, §2.3 — and made observable by the abstention |
| **No enrollment row read or written** | ✅ §6 |

---

## 8. Field 15 — risks, and what closes each

| Risk | Closed by |
|---|---|
| "A gate that reads another context's tables directly breaks the boundary discipline" | The Program flag is read through `ProgramRepository`; the diff contains no `programs` table access from the Admission handler |
| "A gate applied to every program halts admissions" | The flag decides, and its ACT-23 default is `false`; 3928 backend tests — including the entire pre-existing admission corpus — pass with the gate installed and firing nowhere by default |
| "A gate implemented as a new pipeline state would break A1's exhaustive matrix" | It is a precondition on an existing command, and the matrix-first abstention makes that provable from behaviour rather than from reading the diff |

---

## 9. Files touched

| File | Change |
|---|---|
| `backend/app/application/admission/handlers.py` | `_placement_gate_message` (new helper); `ConfirmAdmissionRequestHandler` gained three reader dependencies and `_precondition` |
| `backend/app/api/v1/admission.py` | The confirm route constructs the handler directly instead of via `_run_transition`, passing the Program reader and the two placement readers |
| `backend/tests/application/admission/test_admission_placement_gate_application.py` | **New** — 32 tests, 749 lines, five classes |
| `backend/tests/api/business/test_admission_api.py` | **New class** `TestAdmissionPlacementGate` — 10 tests |
| `backend/tests/application/admission/test_admission_application.py` | Rewired `_confirm`/`_transition`; test bodies and count unchanged |
| `frontend/src/screens/AdmissionDetail.tsx` | `confirmError` state, the `role="alert"` refusal surface in the Lifecycle card, the placement-gated guidance line |
| `frontend/src/screens/Admission.test.tsx` | Harness gained `confirmRefusal`/`PLACEMENT_REFUSAL`; new `describe('AdmissionDetail placement gate (ACT-25)')` — 8 tests |

No migration, no schema, no route, no permission, no vocabulary added.

---

## 10. What ACT-25 leaves undecided

* Who moves an enrollment out of `WAITING_PLACEMENT`, and when — §20.10, and
  §20.7 declines to decide it here.
* Whether a cancelled placement test may be replaced by a fresh one is
  *permitted by silence* (multiple test rows per request already are), but no
  retake flow is authorized: `retake` remains forbidden vocabulary (§20.8).
* Placement for an already-enrolled student — §20.10 states that capability does
  not inherit Admission's ownership.

**ACT-25 is complete.** Next in the §1234 execution order: item 36. ACT-20
(item 30) stays blocked on the demand threshold; items 38–40 stay blocked behind
GOV-04/GOV-05/GOV-10; ACT-15 and ACT-16 run last.
