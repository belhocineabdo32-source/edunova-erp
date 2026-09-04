# ACT-22 Verification Report — Enrollment handoff ordering

| Field | Value |
|---|---|
| **Act** | ACT-22 — Correct the enrollment handoff ordering |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §888–905 (execution order item **32**, scope **L**) |
| **Governing authorization** | **ADR-033 §8** (ownership direction, unamended) + **§19.4 (Amendment A1)** — `RequestEnrollment` narrowed to the single edge `CONFIRMED → ENROLLED`; **§19.8 reaffirms §4 and §8 unamended** |
| **Product Truth** | §7 E-1, E-3; §26 (enrollment handoff); §29 OD-1; §30 item 7 |
| **Date** | 2026-08-25 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `d4e5f6a7b2c3` — single head confirmed, **unchanged** (field 9: no DDL) |

---

## 1. Verification triad

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3686 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npm run test -- --run` | **41 files, 341 tests passed** |
| Migration head | `python -m alembic heads` | **`d4e5f6a7b2c3 (head)`** — single |

Admission coverage after the act:

| Suite | Count | Before (ACT-21) |
|---|---|---|
| `tests/domains/admission` | **149 passed** | 149 |
| `tests/application/admission` | **103 passed** | 103 |
| `tests/api/business/test_admission_api.py` | **179 passed** | 161 |
| `tests/infrastructure/admission` | **139 passed** | 139 |
| **Total** | **570** | 552 |

Backend total moved 3668 → 3686 (**+18**), frontend 339 → 341 (**+2**: one obsolete
test replaced by three). No test was skipped, weakened or deleted to make a
suite pass — the one deletion is accounted for in §6.2 and its coverage is
carried by its replacements. Nothing was staged or committed, and
`EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is unmodified.

---

## 2. The ordering, before and after

**Before (shipped, inverted).** The operator opened the Enrollment surface,
created the enrollment with `POST /enrollments`, copied its id back to Admission
and posted it to `/admission-requests/{id}/enroll`, which verified the row and
transitioned the request. Admission could not end an admission without the
Enrollment BC's work already done *by hand*.

**After (documented direction).** The operator posts to
`/admission-requests/{id}/enroll` with **no body**. Admission *requests* the
enrollment through `EnrollmentIntakePort`; the Enrollment BC creates it through
its own ratified application surface; Admission then verifies the row exactly as
it verifies one it was handed, and transitions `CONFIRMED → ENROLLED`.

Field 3 is met literally: Admission requests, Enrollment creates.

---

## 3. What was implemented (field 7 — backend)

### 3.1 A port, not an import

`backend/app/application/admission/ports.py` (81 lines, new) declares

```python
class EnrollmentIntakePort(ABC):
    @abstractmethod
    def create_for_admission(
        self, *, tenant_id: str, student_id: str, subject_id: str,
        program_id: str, level_id: str,
    ) -> Result[str, Failure]: ...
```

Admission's application layer depends on **this abstraction**, declared by
Admission itself and satisfied from outside. That is the whole of the boundary
mechanism: E-1 forbids Admission from writing `students`/`enrollments`, and a
port cannot write anything.

### 3.2 The adapter belongs to neither BC

`backend/app/infrastructure/integration/enrollment_intake_adapter.py`
(121 lines, new) holds `EnrollmentBcIntakeAdapter`. It resolves and tenant-checks
the level (a foreign level is a `VALIDATION` failure, ID-008A F4 — a foreign
reference matches nothing rather than confirming existence), allocates the next
`ENR-YYYY-NNNNNN` through `IdentifierSequenceService`, and then calls the
Enrollment BC's **own** `CreateEnrollmentHandler` with the Enrollment BC's own
repository, unit of work, publisher and reference validator — the same wiring
`POST /enrollments` uses. Consequently an enrollment created *through* Admission
is byte-for-byte the same kind of row as one created *by* Enrollment, which
§4.2 asserts as a test rather than a claim.

Three things it deliberately does **not** pass (field 14):

| Omitted | Why |
|---|---|
| `group_id` | E-5 — groups belong to Enrollment; ACT-22 creates none |
| `initial_status` | ADR-029 §6.4 — the ratified initial state is the Enrollment BC's to choose (`PENDING`) |
| anything financial | F-10 — Study-Contract auto-creation is NOT_DECIDED (BR-FIN-008/034) |

A failure from the Enrollment BC is returned **unmodified**: Admission reports
its refusals, it does not reinterpret them (§4.4).

### 3.3 The handler — one command, two intake shapes

`RequestEnrollmentCommand` gains an **optional** `enrollment_id` plus optional
`student_id` / `subject_id`. `RequestEnrollmentHandler`
(`app/application/admission/handlers.py:595`) resolves the id before anything
else happens:

- **`enrollment_id` omitted** — the documented direction. The §19.4 edge is
  checked, the request's own anchors (student, subject, program, level) are read
  off the aggregate, and the port is asked to create.
- **`enrollment_id` supplied** — the pre-ACT-22 intake, **unchanged**. Field 12
  offers "still works or is retired deliberately"; it still works, and §5.1
  records why that was the choice rather than the default.

After resolution both shapes converge on the *same* verification the act
inherited: same-tenant probe (404), student linkage (422), program/level/subject
parity (422), then `request.request_enrollment(...)` which raises on an illegal
edge (409). The creating path is not a shortcut around the checks — it satisfies
them with a row it just caused to exist.

### 3.4 The edge is checked before anything is created

`_probe_edge` (`handlers.py:695`) pre-checks `CONFIRMED → ENROLLED` using the
aggregate's own exception and message, so a refusal from the pre-check is
indistinguishable from the one the transition itself would raise. It exists for
one reason: without it a `NEW` request would first cause an enrollment to be
created and only then be refused, leaving a row nobody asked for.

It runs **only on the creating path**. The confirm-existing path creates
nothing, so it has no orphan to avoid, and pre-checking there would reorder its
documented failure precedence — a `NEW` request naming a missing enrollment must
still answer **404 on the reference before 409 on the edge**. This is pinned by
`test_supplied_id_keeps_its_failure_precedence`, and the two inherited tests
that caught the reordering (`test_enroll_missing_enrollment_404`,
`test_enroll_foreign_tenant_enrollment_404`) pass unmodified.

### 3.5 Deviation from field 7's second clause — recorded

Field 7 asks for "the Enrollment-side subscriber". **No subscriber was built**,
and this is a deliberate reading of the governing ADR rather than an omission:
ADR-033 §8 rules the handoff is a **synchronous application-layer composition**,
not an event-triggered one — "the event is the notification, not the trigger".
An event-triggered creation would also make the transition and the creation
independently failable, which is exactly how an admission reaches `ENROLLED`
with no enrollment: the dead `ENROLLED` R-3 forbids. `EnrollmentRequested`
therefore stays what it was, a post-commit notification, and the composition is
what field 7's first clause asks for. Reasoning is recorded in
`ports.py:32–40` beside the code it governs.

---

## 4. Tests (field 11) — 18 new API tests

All in `backend/tests/api/business/test_admission_api.py`, class
`TestEnrollmentHandoffOrdering`, fixture principal `intake-admin@example.com`
holding `ADMIN_CODES + ("enrollments.create",)`.

### 4.1 The corrected ordering, end to end

| Test | Asserts |
|---|---|
| `test_request_path_creates_the_enrollment_end_to_end` | one POST with no `enrollment_id` → 200, request `ENROLLED`, exactly one enrollment row, `enrollment_id` populated |
| `test_captured_subject_needs_no_body_at_all` | the request's own captured subject is enough — `{}` is a complete body |
| `test_missing_subject_may_be_supplied_but_never_contradicted` | supplying the missing subject works (200); contradicting a captured one is 422 |
| `test_enroll_body_is_optional_in_the_contract` | OpenAPI: `required == []`, three properties, `additionalProperties is False` |

### 4.2 The row is the Enrollment BC's, not an Admission imitation

`test_created_row_is_indistinguishable_from_an_enrollment_bc_row` asserts the
ratified identifier (`ENR-{year}-000001`), the ratified initial status
(`pending`, ADR-029 §6.4), level code/name resolved server-side
(`("LA", "Level One")`), and — the E-5 half — `EnrollmentGroupAssignment` count
`0`: nothing was assigned to a group.

### 4.3 E-1, protected by construction and by assertion (field 15)

| Test | Asserts |
|---|---|
| `test_admission_never_writes_enrollment_persistence` | source scan of `app/application/admission` **and** `app/domains/admission` for `app.application.enrollment`, `app.domains.enrollment`, `app.infrastructure.persistence.enrollment`, `enrollments_table` — **no match** |
| `test_the_port_is_what_admission_depends_on` | the handler's collaborator is `EnrollmentIntakePort`, and the adapter satisfying it lives outside both BCs |
| `test_confirmation_writes_no_enrollment` | `POST /confirm` alone creates zero enrollment rows — confirmation precedes and does not imply the handoff |

**Stated precisely:** Admission's handler does hold one *read-side* collaborator,
`EnrollmentRepository` (`handlers.py:74`), used at `handlers.py:813` for the
same-tenant `get_by_id` probe. That reader predates ACT-22, the act adds no call
to it, and the act adds no write-side dependency of any kind. The scan above is
what makes that a checked property rather than a habit.

### 4.4 A failed creation leaves a coherent state (field 11)

| Test | Asserts |
|---|---|
| `test_failed_creation_leaves_the_request_confirmed` | 400, zero enrollment rows, status still `CONFIRMED`, status history **byte-identical**, and the request is still enrollable afterwards (200 once the subject is supplied) |
| `test_enrollment_bc_refusal_is_reported_not_reinterpreted` | the ADR-029 §6.5 open-enrollment invariant surfaces as **409** with the Enrollment BC's own wording (`"already enrolled"`) |
| `test_a_closed_edge_creates_nothing` | a `NEW` request → 409 and **zero** rows: the §3.4 pre-check, observed from outside |
| `test_enrolled_is_terminal_and_creates_no_second_row` | re-posting on an `ENROLLED` request → 409, still one row |
| `test_foreign_references_cannot_be_enrolled_through_admission` | a foreign subject/level is refused, not silently created around (ID-008A F4) |

### 4.5 Tenant isolation and permissions (fields 10, 11)

| Test | Asserts |
|---|---|
| `test_created_enrollment_belongs_to_the_acting_tenant` | the created row's `school_id` is the caller's tenant; the other tenant sees nothing |
| `test_request_path_requires_enrollments_create` | without `enrollments.create` → **403** naming the code, and zero rows created |
| `test_confirm_existing_path_keeps_its_single_permission` | the pre-ACT-22 path still needs only `admission.enroll` |
| `test_supplied_id_keeps_its_failure_precedence` | 404-before-409 on the supplied-id path (§3.4) |
| `test_subject_cannot_be_combined_with_an_existing_enrollment` | 400, and the request stays `CONFIRMED` |

Both permission codes are **pre-existing** (field 10). §19.7 authorizes no new
vocabulary for the A1 acts and ACT-21 spent the one code it did authorize.

---

## 5. Decisions taken inside the act

### 5.1 The pre-ACT-22 intake was kept, not retired

Field 12 permits either. It was kept because retiring it would break callers to
protect nothing: the supplied-id path creates no enrollment, so it cannot commit
the boundary violation field 15 warns about. Keeping it carried one obligation —
its **failure precedence must not drift** — which §3.4 discharges and
`test_supplied_id_keeps_its_failure_precedence` pins. The route documents both
shapes and which permission each requires.

### 5.2 A schema validator was removed, and it exposed a latent defect

`EnrollmentConfirmationCreate` briefly carried a
`model_validator(mode="after")` rejecting `subject_id` alongside
`enrollment_id`. It was removed, for two reasons:

1. **It answered 500, not 422.** A pydantic `model_validator` raises
   `ValueError`; the app's `validation_exception_handler` JSON-dumps
   `exc.errors()`, whose `ctx.error` holds the raw exception object →
   `TypeError: Object of type ValueError is not JSON serializable`.
2. **It was in the wrong layer.** The rule now lives in the handler, so it holds
   for every caller of the command and not only for the ones arriving over HTTP.
   The refusal is a `VALIDATION` failure → **400**, asserted by
   `test_subject_cannot_be_combined_with_an_existing_enrollment`.

**Latent defect recorded, not fixed here:** the same
`model_validator` + non-serializable-`ctx` pattern exists in
`backend/app/schemas/group.py::validate_capacity` (line 17). Confirmed
directly — constructing `GroupCreate(min_capacity=5, max_capacity=2, …)` and
calling `json.dumps(exc.errors())` raises
`TypeError: Object of type ValueError is not JSON serializable`, which is the
same route to a 500 the admission validator took. No shipped test reaches it
(`test_capacity_invariant_422` exercises the *domain* check at
`app/api/v1/groups.py:213`, not the schema). Out of ACT-22's scope — different
domain, no plan field covering it — so it is flagged here for whichever act owns
the Group schema surface, or a `TECH-*` cleanup.

---

## 6. Frontend (field 8)

Field 8 asks for exactly one thing: "the confirmation flow no longer requires an
operator to create the enrollment first."

### 6.1 What changed on `AdmissionDetail`

| Change | Why |
|---|---|
| The enrollment `<select>` and the `GET /api/v1/enrollments?student_id=` fetch behind it are **gone** | that control existed *only* to serve the inverted ordering — it asked the operator for the id the backend now obtains itself |
| `Enroll (final)` posts an **empty body** and is gated on `status === 'CONFIRMED'` | §19.4's single source state; the button no longer exists where the edge does not |
| A `Confirm` button was added, gated on `admission.decide` and `CONFIRM_SOURCE_STATES` | see §6.2 |
| The lifecycle card disappears entirely on `ENROLLED` / `DECLINED` / `CANCELLED` | §19.4 has no reopen edge |
| An "Enrollment" `DetailItem` links to `/enrollments` when `enrollment_id` is set | ACT-05 traceability, made visible by the path that now populates it. There is no `/enrollments/:id` route, so it links to the list rather than printing a raw UUID as a label (ACT-02 P-06) |

`TERMINAL_STATES` and `CONFIRM_SOURCE_STATES` are transcribed from the §19.4
matrix in `admission_status.py`, so the UI asserts no edge the backend lacks.

### 6.2 Why `Confirm` came with it — a scoped, deliberate addition

The frontend was still on the pre-ACT-17 three-state model: ACT-17 field 8
explicitly deferred the pipeline UI (recorded in
`EDUNOVA_V3_ACT_17_VERIFICATION_REPORT.md:266`). Gating `Enroll` on `CONFIRMED`
without a way to *reach* `CONFIRMED` would have shipped a permanently unreachable
control — a worse outcome than the ordering it fixes. So exactly one transition
was added, the one ACT-22's flow depends on.

**Deliberately not added:** defer, decline, queue-for-follow-up, contact-attempt
writes, and their status labels. They belong to the deferred pipeline UI, and
inventing them here would assert product capability the screens do not have.

### 6.3 Labels (ACT-03 / P-11)

`STATUS_LABELS` gained exactly one key: `CONFIRMED: 'Confirmed'`. The ACT-03
guard test was re-articulated rather than loosened — its rule is now that the map
may cover only statuses the product can both **produce** and **act on**.
`CONFIRMED` now satisfies both (ACT-17 shipped it; ACT-22 gives it a control).
`WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED` and `DECLINED` remain
**forbidden** by the guard, alongside `OVERPAID`, until the pipeline UI arrives.

### 6.4 Frontend tests

`src/screens/Admission.test.tsx` — the mock backend now carries the request's
status, so the corrected ordering is observable from the screen
(`NEW → confirm → CONFIRMED → enroll → ENROLLED`) rather than merely mocked. The
obsolete test `enrolls using an existing enrollment id…` — which drove the
deleted `<select>` — was replaced by three:

| Test | Asserts |
|---|---|
| `enrols in one step after confirmation: no body, no enrollment prepared first` | the select and its options are **gone**, the screen never fetches `/enrollments?student_id=`, `Enroll (final)` is absent at `NEW`, and after `Confirm` the single enroll POST carries **`{}`** — no `enrollment_id`. Then: the ACT-05 link appears and the lifecycle card is gone (terminal) |
| `shows the confirmation edge only from its §19.4 source states` | `Confirm` disappears once `CONFIRMED`, exactly one confirm POST, and no invented `Defer`/`Decline` controls |
| `withholds Confirm from principals without admission.decide` | §19.7 gating |

`src/api/client.ts`: `confirmAdmissionEnrollment` → `requestAdmissionEnrollment`
(body optional, defaults `{}`), new `confirmAdmissionRequest`, and
`enrollment_id?: string | null` added to `AdmissionRequest`.

---

## 7. Acceptance criteria (field 12)

| Criterion | Evidence |
|---|---|
| The ordering matches the documented direction | §2, §3.1–3.3; `test_request_path_creates_the_enrollment_end_to_end` |
| Admission imports nothing from the Enrollment write side | §4.3 — asserted by source scan, not convention. The one Enrollment import is the pre-existing read-side probe, and it is named explicitly |
| The ACT-05 `enrollment_id` reference is populated by the new path | `test_request_path_creates_the_enrollment_end_to_end`; surfaced on the screen (§6.1) |
| The previous intake still works, or is retired deliberately with the change recorded | **Kept**, with reasons and the obligation it carried — §5.1 |

## 8. Non-goals held (field 14)

| Non-goal | Held by |
|---|---|
| Does not move enrollment ownership into Admission (E-1) | port + adapter (§3.1–3.2); source scan (§4.3) |
| Does not create groups (E-5) | adapter passes no `group_id`; `EnrollmentGroupAssignment` count `0` (§4.2) |
| Does not create a financial contract (F-10; BR-FIN-008/034 NOT_DECIDED) | nothing financial is called or written; no Finance import appears on the path |
| No new permission vocabulary | both codes pre-existing (§4.5) |
| No DDL (field 9) | migration head unchanged: `d4e5f6a7b2c3`, single |

## 9. Files touched

**New (2)**

- `backend/app/application/admission/ports.py` (81)
- `backend/app/infrastructure/integration/enrollment_intake_adapter.py` (121), with
  `backend/app/infrastructure/integration/__init__.py` (10)

**Modified — backend (5)**

- `app/application/admission/commands.py` — optional `enrollment_id`, `student_id`, `subject_id`
- `app/application/admission/handlers.py` — `RequestEnrollmentHandler`: port collaborator, `_resolve_enrollment_id`, `_probe_edge`, `_resolve_intake_input`
- `app/schemas/admission.py` — three optional fields; `model_validator` removed (§5.2)
- `app/api/v1/admission.py` — `_require_enrollment_creation`, adapter wiring in `confirm_enrollment`
- `tests/api/business/test_admission_api.py` — `TestEnrollmentHandoffOrdering` (+18)

**Modified — frontend (5)**

- `src/api/client.ts`, `src/screens/AdmissionDetail.tsx`,
  `src/components/ui.tsx`, `src/components/StatusBadge.test.tsx`,
  `src/screens/Admission.test.tsx`

## 10. Risk assessment (field 15)

Field 15 names one failure mode: "creating the enrollment row inside Admission
would break E-1 and would be the single most damaging boundary violation
available in this plan." The act's whole shape is arranged against it — Admission
holds a port, the adapter lives in neither BC, the row is created by the
Enrollment BC's own handler, and a source scan fails the build if a write-side
import ever appears. The residual risks are smaller and named:

| Risk | Mitigation |
|---|---|
| Two commits (enrollment created, then admission transitioned) | the only post-creation failure modes — student mismatch, program/level/subject parity — cannot fire, because the row is built from the request's own anchors and the agreement check runs *before* creation. The one realistic refusal (a closed edge) is pre-checked (§3.4) and `test_a_closed_edge_creates_nothing` proves no orphan |
| The kept legacy path drifting | `test_supplied_id_keeps_its_failure_precedence` plus the two inherited 404 tests |
| A future act adding a pipeline label without a control | the re-articulated ACT-03 guard still forbids all five remaining pipeline states |

---

**ACT-22 COMPLETE.** Backend `3686 passed, 4 skipped`; frontend typecheck clean
and `341 passed`; `alembic heads` → `d4e5f6a7b2c3 (head)`, single.
