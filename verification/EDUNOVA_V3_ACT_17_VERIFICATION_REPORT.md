# ACT-17 Verification Report — Admission pipeline states and permanent state history

| Field | Value |
|---|---|
| **Act** | ACT-17 — Admission pipeline states and permanent state history |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §783–800 (execution order item **27**, scope **L**) |
| **Governing authorization** | **ADR-033 §19 (Amendment A1)** — the GOV-01 pipeline restoration, ratified 2026-08-24 |
| **Date** | 2026-08-25 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `a1b2c3d4e5f7` — single head confirmed |

---

## 1. Verification triad

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3376 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 329 tests passed** |
| Migration head | `python -m alembic heads` | **`a1b2c3d4e5f7 (head)`** — single |

Admission coverage after the act:

| Suite | Count | Before |
|---|---|---|
| `tests/domains/admission` | **107 passed** | 21 |
| `tests/application/admission` | **53 passed** | 33 |
| `tests/api/business/test_admission_api.py` | **62 passed** | 44 |
| `tests/infrastructure/admission` | **52 passed** | 31 |
| **Total** | **274** | |

No test was skipped, weakened or deleted to make the suite pass. Field 11's
"updated rather than weakened" clause is discharged in §6 below.

---

## 2. What was implemented

### 2.1 The nine authorized states (A1 §19.3)

`AdmissionStatus` now holds exactly `NEW`, `WAITING`, `CONTACT_SCHEDULED`,
`CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`, `CANCELLED`, `ENROLLED` —
the set A1 §19.3 authorizes, read from the amendment and **not** from ADM-000
directly. No tenth state was invented; `test_exactly_the_nine_authorized_states`
fails if one appears.

### 2.2 The transition matrix (A1 §19.4)

`ENROLLED`, `DECLINED` and `CANCELLED` are terminal; `WAITING` and `DEFERRED`
are not; there is **no reopen edge** out of `DECLINED`. `CancelAdmissionRequest`
is **widened** to every non-terminal state and `RequestEnrollment` is
**narrowed** to `CONFIRMED → ENROLLED`.

### 2.3 The permanent log (A1 §19.5)

`admission_request_status_history` — append-only, `tenant_id` NOT NULL from its
first migration (TI-1), no `version` column, and **no UPDATE and no DELETE path
at any layer**: the entity has no mutators, the repository exposes only `add`,
and the API exposes only the GET.

### 2.4 Layer inventory

| Layer | Artifacts |
|---|---|
| Domain | `admission_status.py` (nine states + matrix), `admission_request.py` (six new transitions, rewritten `_transition` guard, `pull_status_history()`), `admission_request_status_history_entry.py` (new, `record()` append factory), `admission_request_status_changed.py` (new event), `identifiers.py`, `repositories/admission_request_status_history_repository.py` (new contract) |
| Infrastructure | `admission_request_status_history_table.py`, `_mapper.py`, `_repository.py` (all new); `admission_requests_table.py` nine-label `admission_status_type` |
| Application | four commands (`QueueForFollowUp`, `Confirm`, `Defer`, `Decline`), `_TransitionHandler` + four subclasses, `ListAdmissionStatusHistoryHandler`, `AdmissionStatusHistoryEntryDTO`, `ListAdmissionStatusHistoryQuery`, corrected `_handle_domain_error` |
| API | five new routes on `app/api/v1/admission.py` (12 endpoints total) |
| Schemas | `AdmissionTransitionCreate`, `AdmissionStatusHistoryResponse` |
| Migration | `a1b2c3d4e5f7_act17_admission_pipeline_states_history.py` |

---

## 3. Outward-facing behaviour changes — **read this section**

Three changes alter responses that shipped endpoints already return. All three
are required by the amendment; none is discretionary. They are listed first
because a client integrated against the pre-ACT-17 API will observe them.

### 3.1 A rejected lifecycle edge is now **409**, was **400**

The shipped `_handle_domain_error` mapped `InvalidAdmissionStateError` →
`VALIDATION` → **400**. ADR-033 states **409** in two places:

* **§5.4 invariant 4** — a rejected lifecycle transition is a conflict; and
* **§19.4** — the matrix is exhaustive and a non-matrix edge is refused as 409.

The mapping is now **split**, not merely retargeted:

| Domain error | Failure code | HTTP |
|---|---|---|
| `InvalidAdmissionStateError` (illegal edge) | `CONFLICT` | **409** |
| `InvalidAdmissionConfigurationError` (bad input, e.g. overlong `reason`) | `VALIDATION` | **400** |

**Affected shipped endpoints:** `POST /admission-requests/{id}/cancel` and
`POST /admission-requests/{id}/enroll`. A client that previously received 400
for cancelling an already-terminal request, or for enrolling one twice, now
receives 409. This was a **conformance defect in the implementation**, not a
change of product intent; the ADR text predates the act.

Witnesses: `test_cancel_then_enroll_409`, `test_illegal_edge_is_409`,
`test_illegal_edge_is_conflict_not_validation`,
`test_overlong_reason_is_validation_not_conflict` (the 400 half is still 400).

### 3.2 `RequestEnrollment` is narrowed to `CONFIRMED → ENROLLED`

A1 §19.4 removes the direct `NEW → ENROLLED` edge. A client that previously
enrolled a `NEW` request now receives **409** until it calls
`POST /admission-requests/{id}/confirm` first. This is the OD-1 items 6/7
ordering: confirmation precedes the enrollment request.

Witnesses: `test_enroll_without_confirm_409`, `test_unconfirmed_request_rejected`,
`test_unconfirmed_request_cannot_enroll`.

### 3.3 `CancelAdmissionRequest` is widened

Cancel is now accepted from **every** non-terminal state, not only `NEW`. This
is additive — no previously-accepted cancel is now refused.

Witness: `test_cancel_is_accepted_from_every_non_terminal_state`.

---

## 4. Scope decision — `ScheduleContact` and `RecordContact` are domain-only

**Decision.** Both transitions exist on the aggregate (`schedule_contact()`,
`record_contact()`) and in the §19.4 matrix, but they have **no application
command, no handler and no route** in ACT-17.

**Why.** A1 §19.6 releases the two command *names*, but the artifact they
produce — the contact attempt with date, user, result and notes (BR-105/BR-109)
— is ACT-18's subject, and ACT-18 field 6 names §19.6 as *its* authorization. An
application-layer `ScheduleContact` here would either (a) transition the state
while writing no attempt record, leaving the pipeline claiming a contact was
scheduled with nothing to show, or (b) invent the attempt table ACT-17 field 14
explicitly forbids.

**What this preserves.** The matrix is complete at the domain layer, so field
11's "a transition test per legal edge" is satisfiable for all nine states, and
ACT-18 has only to add the application/API surface plus the attempt record — it
does not have to reopen the aggregate. The decision is recorded in the test file
beside `TRANSITION_METHOD` and in the API module docstring's "Not here"
paragraph.

**Consequence to note:** `CONTACT_SCHEDULED` and `CONTACTED` are currently
reachable only in domain tests, not through the HTTP API. That is intended and
temporary — ACT-18 (execution order item 28) closes it.

---

## 5. Permissions — no code created, none seeded

A1 §19.7 authorizes exactly one new code, `admission.decide`, gating
confirm/defer/decline. Field 10 requires it to be **seeded in ACT-21, not here**.

Both constraints hold:

* `scripts/seed_identity_roles.py` is **untouched** — lines 147–151 still carry
  only `admission.view` / `create` / `cancel` / `enroll`.
* `require_permission("admission.decide")` guards the three decision routes;
  `admission.create` guards queue-for-follow-up (reception work);
  `admission.view` guards the log read.
* The API test grants the code through its explicit `ADMIN_CODES` tuple, with a
  comment recording why the seeder is not the source.

No other permission vocabulary was created.

Witnesses: `test_decisions_require_admission_decide` (a user holding *every
other* admission code is refused, and queue-for-follow-up still succeeds),
`test_queue_requires_admission_create`, `test_status_history_requires_view`,
`test_transition_routes_require_authentication`.

---

## 6. Field 11 — tests required, item by item

| Requirement | Discharged by |
|---|---|
| **A transition test per legal edge** | `TestTransitionMatrixOnTheAggregate::test_legal_edge_is_accepted`, parametrized over every `(source, target)` pair in `LEGAL_EDGES`; asserts the new status, `version + 1`, and exactly one history entry carrying both endpoints |
| **A transition test per rejected edge** | `test_rejected_edge_raises_and_changes_nothing`, parametrized over the complement of `LEGAL_EDGES`; asserts `InvalidAdmissionStateError`, unchanged status and version, and that **both** `pull_status_history()` and `pull_events()` are empty |
| **The whole matrix matches A1 exactly** | `test_matrix_matches_amendment_a1_exactly` walks the full **9×9** space asserting `can_transition_to(t) is (t in allowed)`. `LEGAL_EDGES` is a **hand-restated copy of the amendment**, not a read of `_valid_transitions()`, so a silent widening of the production VO fails the test instead of propagating |
| **History is append-only and never deleted** | `test_entry_has_no_mutator_at_all`, `test_repository_exposes_no_update_or_remove`, `test_add_is_the_only_write` (asserts the public surface is exactly `{add, get_by_id, exists_by_id, list_by_request}`), `test_history_is_append_only_no_write_surface` (POST/PUT/PATCH/DELETE on the log path are all **405**), `test_a_correction_appends_rather_than_rewrites` |
| **Existing `NEW`, `ENROLLED`, `CANCELLED` rows remain valid** | `TestExistingRowsRemainValid` (5 cases: legacy rows read, list, have an empty log, a legacy `NEW` still transitions, legacy terminal rows stay terminal) **plus** `test_existing_admission_rows_survive_the_upgrade`, which inserts the three tokens *before* running the upgrade and re-reads them after — and after the downgrade too |
| **Migration tests** | `test_admission_pipeline_history_migration.py` — upgrade → downgrade → re-upgrade, exact column set, index set, no `version` column, nullability contract, single head, and `down_revision` linkage |
| **Tenant-isolation tests** | `test_admission_status_history_repository.py::TestStatusHistoryTenantIsolation` (5 cases, incl. the same `request_id` living in two tenants) and `test_history_is_tenant_scoped` / `test_history_foreign_request_403_no_data` / `test_transition_on_foreign_request_404` at the API layer |
| **Existing tests updated, not weakened** | See §6.1 |

### 6.1 How the pre-existing tests were updated

Every change tightened an assertion or added a required setup step. None
removed coverage:

* `test_terminal_state_rejected`, `test_already_enrolled_request_rejected` —
  now assert `CONFLICT` instead of `VALIDATION` (§3.1).
* `test_cancel_then_enroll_400` → **`test_cancel_then_enroll_409`**, asserting
  409; `test_enroll_without_confirm_409` added alongside it.
* Every enroll happy path now calls `_confirm(...)` / `_confirm_api(...)` first
  (§3.2) — the assertions that follow are unchanged.
* `test_cancel_transitions_to_cancelled_and_emits_event` now expects **2**
  events (`AdmissionRequestCancelled` + `AdmissionRequestStatusChanged`),
  selected by `isinstance` rather than by index.
* `test_request_enrollment_transitions_to_enrolled` now expects `version == 3`
  because confirmation precedes enrollment.
* `test_minimal_lifecycle_only` and `test_new_can_transition_to_enrolled_and_cancelled`
  — the two tests that *asserted the three-state model* — were replaced by the
  matrix tests above. They asserted the model A1 explicitly rejects, so keeping
  them would have contradicted the ratified amendment.
* Eight migration tests had their single-head literal retargeted from
  `f6a7b8c9d0e1` to `a1b2c3d4e5f7`, each keeping the house comment naming the
  act that moved the head.

---

## 7. Field 12 — acceptance criteria

| Criterion | Verdict | Witness |
|---|---|---|
| Waiting and deferred applicants remain in history (OD-1) | **MET** | `test_waiting_and_deferred_are_not_terminal`, `test_deferred_can_be_requeued`, `test_defer_is_not_terminal` |
| History is never silently deleted | **MET** | No UPDATE/DELETE exists at any layer: entity has no mutators, repository has no `update`/`remove`, the log path answers 405 to every verb but GET |
| Every transition records actor and timestamp | **MET** | `test_every_transition_records_actor_and_timestamp` (also asserts `request.updated_at == entry.changed_at`), `test_history_records_every_transition_in_order` (asserts `changed_by` and `changed_at` non-empty on every row) |
| No group is created by any transition | **MET** | No transition handler touches any group repository; `Confirm` in particular is asserted inert (§7.1) |
| **No enrollment row is written by Admission (E-1)** | **MET** | `test_confirm_writes_nothing_to_enrollment_tables` (application, snapshot comparison), `test_confirm_writes_no_enrollment_row` (API, `Enrollment` count is 0 and `enrollment_id` is `None`), `test_intake_writes_nothing_to_enrollment_tables` (unchanged, still passing) |

### 7.1 E-1 specifically

`Confirm` is the transition most at risk of drifting into enrollment
persistence, because in the owner's chain it is the decision that precedes
enrollment. It writes **only** the status column, the version bump and one
history row. The application test snapshots every enrollment table before and
after and asserts byte equality; the API test asserts the ORM count is zero and
that `enrollment_id` is still `None` on the response. `RequestEnrollment`
continues to *reference* a pre-existing enrollment, never to create one.

---

## 8. Field 9 / ADR-028 — schema conformance

| Rule | Verdict |
|---|---|
| Additive-only, no drops, no type changes | **MET** — the revision adds one table, two indexes, one FK (PG only) and six enum labels; it alters no existing column |
| `tenant_id` NOT NULL from the first migration (TI-1) | **MET** |
| Single alembic head | **MET** — `a1b2c3d4e5f7 (head)` |
| Enum extension inside `autocommit_block` (PG 12+ forbids `ADD VALUE` in a transaction) | **MET** — guarded by `_is_postgresql()`; house precedent `d3e8b5f1a902` cited in the docstring |
| Downgrade must **not** recreate the type | **MET** — the six labels are left inert; the docstring records that PostgreSQL has no `DROP VALUE` and that recreating the type would be a destructive rewrite |
| FK created only on non-SQLite | **MET** — SQLite cannot `ALTER … ADD CONSTRAINT`; precedent `a4e8c2f9b1d6` |
| Index naming | **MET** — `ix_admission_request_status_history_tenant_id` and `…_admission_request_id` |
| No `version` column on the log | **MET** — asserted twice (`test_status_history_has_no_version_column`, `test_table_has_no_version_column`) |

The status columns are deliberately `VARCHAR(30)` rather than the enum type, so
the permanent log stays readable after any future change to the state set.
Additive-only is not at risk: the table is new.

---

## 9. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed |
|---|---|
| Contact attempts (ACT-18) | No `admission_contact_attempts` table, entity or route. Named as not-created in the migration docstring |
| Follow-up dates (ACT-19) | No `next_follow_up_date` column. `test_body_rejects_smuggled_fields` proves a client cannot introduce one through a transition body |
| Recommendation (ACT-20) | No table at all — A1 §19.5 makes it a read model. Recorded in the migration docstring |
| Management-decision record (ACT-21) | No `admission_management_decisions` table |
| Placement gate (Phase 7) | Not built; `test_body_rejects_smuggled_fields` rejects `placement_group_id` |
| Guardian (Phase 8) | Untouched |
| Frontend | **Deliberately untouched** per field 8. `frontend/src/api/client.ts:1467` still declares `AdmissionStatusValue = 'NEW' \| 'ENROLLED' \| 'CANCELLED'`; the label map extends only after the states exist. Frontend typecheck and vitest both pass unchanged |
| Auto-expiry / overdue / 90-day rule on `DEFERRED` | Not built — PR-7 has no parameters and stays NOT_DECIDED (§19.8). Recorded in the `defer` route docstring |

---

## 10. Risks named in field 15

| Risk | Mitigation in place |
|---|---|
| **Inventing states GOV-01 did not authorize** (repeating the R-6 failure) | The nine states are asserted exactly, and the 9×9 matrix is asserted against a **hand-restated copy of the amendment**. Adding a tenth state or a tenth edge fails the suite |
| **A transition that writes an enrollment breaks E-1** | Snapshot tests at two layers (§7.1) |
| **A destructive history write breaks the OD-1 invariant** | Structurally impossible: no mutator on the entity, no `update`/`remove` on the repository, no route but the GET (405 on every other verb) |

---

## 11. Residual items and follow-ups

1. **`CONTACT_SCHEDULED` / `CONTACTED` have no HTTP surface** until ACT-18 (§4).
2. **`admission.decide` is not seeded** — until ACT-21 runs, no production role
   holds it, so confirm/defer/decline return 403 in a seeded environment. This
   is field 10's explicit instruction, not an omission.
3. **The frontend cannot yet display the six new states** (field 8 defers it).
   A request moved to `WAITING` by the API will fail the frontend's narrow
   `AdmissionStatusValue` union at the type level when that act arrives; nothing
   breaks today because no frontend code path produces or consumes them.
4. **PostgreSQL enum extension is exercised only on the guarded path.** The
   migration test runs on SQLite, where the status is text and the widening
   needs no DDL. The PG branch follows precedent `d3e8b5f1a902` verbatim and is
   dialect-guarded; it has not been executed against a live PostgreSQL 17
   server in this act.
5. **Nothing is staged or committed.** Only working-tree files were modified.

---

## 12. Conclusion

ACT-17 is **complete and verified**. The three-state lifecycle is replaced by
the nine-state pipeline A1 §19.3 authorizes, every transition is recorded
permanently in an append-only log that has no write path other than the append,
and the two E-1 guards hold at both the application and API layers. The
verification triad passes and the alembic chain has a single head.

Three outward-facing behaviour changes ship with this act (§3): the 409
conformance correction on `cancel` and `enroll`, the `CONFIRMED → ENROLLED`
narrowing, and the widening of `cancel`. The first two will be observed by any
client integrated against the pre-ACT-17 API.
