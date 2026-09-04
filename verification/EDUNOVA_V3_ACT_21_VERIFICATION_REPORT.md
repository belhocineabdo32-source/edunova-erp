# ACT-21 Verification Report — Management decision record

| Field | Value |
|---|---|
| **Act** | ACT-21 — Management decision record |
| **Plan** | `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §867–888 (execution order item **31**, scope **M**) |
| **Governing authorization** | **ADR-033 §19.5 / §19.6 / §19.7 / §19.8 (Amendment A1)** — the GOV-01 pipeline restoration, ratified 2026-08-24 |
| **Date** | 2026-08-25 |
| **Status** | **COMPLETE — verified** |
| **Migration head** | `d4e5f6a7b2c3` — single head confirmed |

---

## 1. Verification triad

| Gate | Command | Result |
|---|---|---|
| Backend suite | `python -m pytest -q` | **3668 passed, 4 skipped** |
| Frontend typecheck | `npm run typecheck` | **clean** (`tsc -b --noEmit`, no output) |
| Frontend tests | `npx vitest run` | **41 files, 339 tests passed** |
| Migration head | `python -m alembic heads` | **`d4e5f6a7b2c3 (head)`** — single |

Admission coverage after the act:

| Suite | Count | Before (ACT-19) |
|---|---|---|
| `tests/domains/admission` | **149 passed** | 130 |
| `tests/application/admission` | **103 passed** | 79 |
| `tests/api/business/test_admission_api.py` | **161 passed** | 114 |
| `tests/infrastructure/admission` | **139 passed** | 100 |
| **Total** | **552** | 423 |

Backend total moved 3529 → 3668 (**+139**), frontend 330 → 339 (**+9**). No test
was skipped, weakened or deleted to make a suite pass. Nothing was staged or
committed, and `EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` is unmodified.

---

## 2. What was implemented

### 2.1 One DDL item — the table §19.5 names

`backend/alembic/versions/d4e5f6a7b2c3_act21_admission_management_decisions.py`
creates `admission_management_decisions` with ten columns and two indexes,
`down_revision = "c3d4e5f6a9b1"` (ACT-19). No other table is touched, no
column is added to `admission_requests`, and no PostgreSQL enum is created or
extended — §19.5 authorizes exactly one enum change for the A1 acts (extending
`admissionstatus`) and ACT-17 spent it.

| Column | Type | Null | Note |
|---|---|---|---|
| `id` | VARCHAR(36) PK | no | |
| `tenant_id` | VARCHAR(64) | **no** | field 9: NOT NULL from the first migration |
| `admission_request_id` | VARCHAR(36) FK | no | |
| `decision` | VARCHAR(32) | no | **not** a new PG enum — see §2.4 |
| `decided_by` | VARCHAR(36) | yes | nullable: a system-recorded decision has no user |
| `decided_at` | DATETIME | no | server-generated |
| `rationale` | VARCHAR(500) | yes | optional, bounded in the domain |
| `program_id` | VARCHAR(36) | no | the decision's own input |
| `level_id` | VARCHAR(36) | no | the decision's own input |
| `pending_demand_count` | INTEGER | no | point-in-time snapshot |

`ix_admission_management_decisions_tenant_id` and
`..._admission_request_id`. **No `version` column** — the append-only leaf
pattern established by ACT-18: a row that is never updated has nothing to guard
with an optimistic-concurrency token.

### 2.2 Layers

- **Domain** — `AdmissionManagementDecisionValue` (six values),
  `AdmissionManagementDecisionId`, the `AdmissionManagementDecision` entity
  (static `record()` factory, keyword-only, five guards, **no mutators**), and
  `AdmissionManagementDecisionRecorded`. The repository *port* declares `add`
  plus reads and nothing else.
- **Persistence** — table, mapper, `SqlAlchemyAdmissionManagementDecisionRepository`
  (`add`, `get_by_id`, `exists_by_id`, `list_by_request`; commit-free), plus
  `AdmissionRequestRepository.count_pending_demand` for the demand snapshot.
- **Application** — `RecordManagementDecisionCommand`,
  `RecordManagementDecisionHandler`, `ListAdmissionManagementDecisionsQuery`,
  `ListAdmissionManagementDecisionsHandler`, and the decision DTO.
- **API** — `POST` and `GET` on
  `/admission-requests/{request_id}/management-decisions`, plus
  `AdmissionManagementDecisionCreate` / `AdmissionManagementDecisionResponse`.
  The router is now **18 endpoints**; app-wide OpenAPI moved 157 → **158
  paths** and 209 → **211 methods** (both counted empirically from
  `app.openapi()`, not predicted — the write and the read share one path).
- **Frontend** — two client methods and two exported types; a "Management
  decision" card on `AdmissionDetail` gated on `admission.decide`, and a
  "Decision history" card gated on `admission.view`.

### 2.3 Six decision values, not five — a correction to the plan

Plan field 6 lists the vocabulary as *"`open_group` / `urgent` /
`insufficient` / `merge` / `growth_trend`"*. That is **not** the decision
vocabulary: `urgent`, `insufficient` and `growth_trend` are ACT-20's
*recommendation* labels, quoted into the wrong field. ADR-033:466 is the
authority and gives the decision six values:

```
open_group  delay  reject  merge  open_multiple  split
```

The plan's own field 3 corroborates this — *"open group, delay, reject, merge
demand, open multiple, split"*, six items. The implementation follows §19.5,
and three tests defend the boundary in both directions: a domain test asserts
the enum is exactly those six and that no recommendation label leaked in; an
application test refuses `approve`/`recommended`/`urgent` as `VALIDATION`; an
API test refuses the same set as 422 and confirms nothing was appended.

`reject` and `delay` share vocabulary with the §19.4 edges DECLINED and
DEFERRED, which is precisely why they are dangerous. Two tests (application and
API) record both against a NEW request and assert the status is still NEW:
**`reject` does not decline and `delay` does not defer.**

### 2.4 `decision` is VARCHAR, not a new PostgreSQL enum

§19.5's DDL list authorizes one enum change across the A1 acts and ACT-17
consumed it. A `VARCHAR(32)` column with the enum enforced in the domain and at
the Pydantic boundary gives the same guarantee without a second DDL type. A
repository test asserts the column's SQLAlchemy type is `String` and not
`Enum`, so the decision cannot be quietly promoted later.

### 2.5 `pending_demand_count` is a count, not a recommendation

Field 13 rules that where field 12 says *"the recommendation it responds to"*,
the act must record **the decision's own inputs**, not a foreign key into a
table §19.8 refuses to build. So the handler resolves three values server-side:

- `program_id` and `level_id` from the request itself;
- `pending_demand_count` from a COUNT over the same tenant, program and level
  in the four **pre-decision** states — NEW, WAITING, CONTACT_SCHEDULED,
  CONTACTED.

CONFIRMED and DEFERRED are excluded because they have already been decided; the
three terminal states are excluded because they are closed. The figure carries
**no threshold, no label and no advice** — it is a count. That is the line
between this act and ACT-20, which remains blocked.

None of the three is accepted from the client (`extra="forbid"`), so a client
cannot assert its own demand figure into an append-only row. Six tests cover
this: pool composition, program/level scoping, tenant scoping, the fields'
absence from the command, the parametrised `extra="forbid"` refusals, and an
API test that three waiting applicants produce `3`.

---

## 3. Outward-facing behaviour changes — **read this section**

### 3.1 One new path, two methods

```
POST /admission-requests/{request_id}/management-decisions   201  admission.decide
GET  /admission-requests/{request_id}/management-decisions   200  admission.view
```

`POST` body is exactly two fields — `decision` (required, one of the six) and
`rationale` (optional, ≤ 500). Anything else is 422.

`PUT`, `PATCH` and `DELETE` on the path are 405 and may not be added: the
table is append-only, a changed mind is a **new row**, and history is preserved
(field 12 / OD-1 item 5). An API test asserts all three 405s and that the
record still holds exactly one row afterwards.

### 3.2 Recording a decision executes nothing

This is the act's load-bearing property and most of its tests assert what did
**not** happen. §19.3 gives the management decision no pipeline state, so the
POST:

- moves no `status`,
- bumps no `version`,
- appends no status-history row,
- publishes no `AdmissionRequestStatusChanged`,
- creates no group,
- writes no enrollment and touches no `student_id`/`enrollment_id` (E-1),
- alters no `next_follow_up_date`.

Two tests enforce it as byte-identity: the application-layer test records **all
six values** against one request and asserts `(status, version,
next_follow_up_date, history length)` is unchanged; the API test records all
six and asserts the whole `GET /admission-requests/{id}` response body and the
whole status-history response are equal before and after.

Structurally, `RecordManagementDecisionHandler.__init__` takes exactly
`(repository, decisions, uow, event_publisher)` — **no** history repository,
**no** group repository, **no** enrollment surface. A test asserts the
parameter list literally, so a future edit cannot add an execution collaborator
without a failing test.

### 3.3 The 403/404 split — a mid-act correction

The POST originally ran `_probe_request_owned`, which would have made a
cross-tenant write 403. That is wrong for this router: every other admission
**write** returns 404 on a foreign request so a mutating call leaks no
existence, and the existing suite asserts exactly that for ACT-18. The probe
was removed from the POST; the tenant-scoped repository produces `NOT_FOUND` →
404 instead, and the docstring now states the write/read asymmetry explicitly.

| Case | POST | GET |
|---|---|---|
| Missing request | 404 | 404 |
| Foreign-tenant request | **404** (no existence leak) | **403** (ID-008A) |

The GET keeps the probe and a test asserts the 403 response contains none of
the other tenant's rationale text.

### 3.4 Frontend

`AdmissionDetail` gains two cards, deliberately **separate** from the Lifecycle
card so the UI does not imply the decision drives the pipeline:

- **Management decision** (`admission.decide` only) — a six-option select using
  plain-language labels, an optional rationale bounded at 500, and a
  `role="note"` paragraph that says in the operator's own language that
  *"Recording a decision does not carry it out … Reject does not decline the
  request and Delay does not defer it."* Success reads **"Decision recorded —
  nothing was executed"**. There is deliberately no confirm dialog: unlike
  cancel and enroll there is nothing irreversible to warn about.
- **Decision history** (`admission.view`) — an ordered table with an
  append-only caption, showing decision, timestamp, actor, the demand count at
  the time, and rationale. It offers no edit, delete, undo or approve control.

The history is fetched with an `Array.isArray` guard, because the test
harness's `seedBackend` falls through to `{}` for unmatched URLs and a
non-array must not reach the list.

---

## 4. Permissions — one code, declared and deliberately unassigned

§19.7 authorizes exactly one new code for ACT-17…ACT-22 — `admission.decide` —
and ACT-21 is the act that seeds it. §19.7 does **not** say which role holds
it; that is GD-5. Field 10 is explicit: *"seed the code without assigning it to
a role."*

Two facts shape how that is possible at all: this repo has **no
permission-catalogue table** (permissions exist only as
`identity_role_permissions` grant rows), and `PermissionCode` is
pattern-validated with **no whitelist**. So "seeding an unassigned code" can
only mean recording it in the file that enumerates the vocabulary.
`backend/scripts/seed_identity_roles.py` therefore declares:

```python
AUTHORIZED_UNASSIGNED_CODES: list[str] = [
    "admission.decide",
]
```

with a comment block giving the four reasons, and `main()` prints a line per
code stating that role composition is GD-5's decision. Consequences, all
asserted by tests:

- every canonical count is unchanged — super_admin **91**, School Admin **91**,
  Teacher **6**, `TOTAL_CANONICAL` **188**;
- the seed stays convergent and idempotent;
- an operator who *does* grant the code later is not pruned by a re-run
  (a test creates an `admissions_manager` role holding it, re-runs `main`, and
  asserts `TOTAL_CANONICAL + 1`);
- no code change is needed when GD-5 rules, because there is no whitelist.

The gate itself is live and enforced by the router regardless of who holds it.
**No other permission code was created** — the act adds zero read codes,
because reading what was decided is a read (`admission.view`).

---

## 5. Field 11 — tests required, item by item

| Field 11 requirement | Where | Result |
|---|---|---|
| Recording a decision creates no group | `test_recording_creates_no_group_and_moves_no_status` (application + API) | byte-identical request and history across all six values |
| The decision is durable and attributed | `test_the_decision_is_durable_across_the_unit_of_work`, `test_the_decision_is_durable_and_attributed` | survives `expire_all()`; carries actor, timestamp, demand context |
| A principal without the gate is refused | `test_recording_requires_admission_decide` | `admission.view` + `admission.create` → **403** |
| Tenant isolation | `test_foreign_request_write_404_and_records_nothing`, `test_the_record_is_tenant_scoped`, `test_the_count_is_tenant_scoped` | 404 on foreign write, per-school records and per-school counts |
| **A principal holding only `admission.create` cannot decline a request** | `test_create_alone_cannot_decline_either` | `/decline` → **403** and the decision POST → **403**, in one test |

The last row is the concrete case §19.7 gives for why the code exists at all,
so it is asserted as a single test covering both surfaces of the one authority.

Beyond field 11, the act adds: eight migration tests (upgrade/downgrade/
re-upgrade, no `version`, nullability, **no recommendation FK**, no column
belonging to another act, legacy-row survival, single head, `down_revision`);
31 repository tests including an exact ten-column equality, a frozen public-API
snapshot `{"add", "get_by_id", "exists_by_id", "list_by_request"}`, and
commit-free `add`; 19 domain tests; 24 application tests; 47 API tests; and 9
frontend tests.

---

## 6. Field 12 — acceptance criteria

| Criterion | Status |
|---|---|
| Recorded with actor, timestamp and the recommendation it responds to | **Met**, read through field 13: actor and timestamp are server-written, and "the recommendation" is recorded as the decision's own inputs (`program_id`, `level_id`, `pending_demand_count`) rather than a foreign key into the table §19.8 refuses |
| Recording has no automatic side effect on groups or enrollments | **Met** — §3.2; enforced by byte-identity tests and by the handler's constructor having no such collaborator |
| History is preserved | **Met** — append-only at every layer: no `update`/`remove` on the port or the repository, no PATCH/DELETE route, no edit control in the UI; a superseded decision is a second row and both are returned oldest-first |

---

## 7. Field 9 / ADR-028 — schema conformance

Additive-only: one new table, no column dropped, no column narrowed, no
existing default changed. `tenant_id` is NOT NULL from the first migration
(field 9). `downgrade()` drops only what `upgrade()` created; a test runs
upgrade → downgrade → re-upgrade and asserts a legacy `admission_requests` row
survives both directions untouched. `alembic heads` is single before and after.

A dedicated test asserts the revision **creates nothing belonging to another
act**: `admission_requests` columns are identical before and after, and no
column named `group_id`/`enrollment_id`/`status` or containing
`approv`/`queue`/`task`/`reminder`/`overdue`/`escalat`/`expir`/`defer_until`/
`applied`/`executed` appears anywhere.

---

## 8. Field 14 — explicit non-goals, confirmed not built

| Non-goal | Confirmed by |
|---|---|
| Executes nothing; a decision to open a group does not open one | §3.2 — byte-identity tests, constructor test, no group repository imported anywhere in the act |
| No approval queue (GOV-07) | No `approv*` or `queue*` column, field, route or response key; `extra="forbid"` refuses `approved`/`execute`/`apply`; the §19.6 forbidden-vocabulary scan runs over the response body |
| No recommendation table (§19.8) | No `recommendation_id` column, no table whose name contains "recommendation", no cross-request or per-program route (`decision_paths == {the one path}`), no `list_by_program_level` on the repository, and a handler/query module scan for `recommend`/`byprogram`/`aggregate` |
| Not ACT-20's demand aggregation | `pending_demand_count` is a bare count with no threshold and no label |
| No new permission vocabulary | §4 — one code, and it is the one §19.7 names |
| No new pipeline state or edge | §19.3 gives the decision no state; the six values are not statuses and no §19.4 edge was added |

---

## 9. Risk named in field 15

> *"Wiring the decision to an automatic group creation collapses the
> recommend-decide separation that is the core of the owner-decided model."*

Four independent defences, any one of which fails loudly:

1. the handler is **given** no group or enrollment collaborator, asserted on
   the constructor's parameter list;
2. the byte-identity tests would fail if the aggregate were touched at all;
3. the event payload is asserted to have no `group_id`, `enrollment_id`,
   `to_status` or `from_status`;
4. the response-key scan refuses `group`/`enrollment`/`approv`/`queue` at the
   HTTP boundary, and the UI copy tells the operator in plain language that
   nothing was carried out.

---

## 10. Residual items and follow-ups

1. **GD-5 — who holds `admission.decide`.** The code is declared and enforced
   but granted to no baseline role. Until GD-5 rules, an operator must grant it
   explicitly. This is deliberate, not an omission.
2. **ACT-20 stays blocked** on the demand-threshold specification. When it
   lands, `pending_demand_count` is the natural input to its read model; the
   decision row must still not gain a foreign key to it (§19.8, field 13).
3. **`AdmissionDetail` is still the pre-A1 three-state screen** for the
   *lifecycle* card — ACT-17 and ACT-18 had no frontend scope, so the
   nine-state pipeline, the contact-attempt log and the follow-up queue have no
   UI yet. ACT-21 did not widen its scope to fix that; the client types are
   already nine-state-correct.
4. **Two decisions recorded in the same unit of work can share `decided_at`**;
   `list_by_request` therefore orders by `(decided_at, id)` so ordering is
   deterministic. The API test that records six decisions in sequence relies on
   this.
5. **`decided_at` microsecond fidelity on sqlite** differs between the POST
   response and a subsequent read, so the round-trip API test compares all
   fields except `decided_at` and asserts that field separately. Production is
   PostgreSQL 17; this is a test-substrate detail, not a contract gap.

---

## 11. Files touched

**New (backend):**

```
alembic/versions/d4e5f6a7b2c3_act21_admission_management_decisions.py
app/domains/admission/value_objects/admission_management_decision_value.py
app/domains/admission/entities/admission_management_decision.py
app/domains/admission/events/admission_management_decision_recorded.py
app/domains/admission/repositories/admission_management_decision_repository.py
app/infrastructure/persistence/admission/admission_management_decisions_table.py
app/infrastructure/persistence/admission/admission_management_decision_mapper.py
app/infrastructure/persistence/admission/admission_management_decision_repository.py
tests/infrastructure/admission/test_admission_management_decisions_migration.py
tests/infrastructure/admission/test_admission_management_decision_repository.py
```

**Modified (backend):** `app/api/v1/admission.py`, `app/schemas/admission.py`,
`app/application/admission/{commands,handlers,queries,dtos}.py`,
`app/domains/admission/{identifiers.py,entities/__init__.py,events/__init__.py,
repositories/__init__.py,value_objects/__init__.py}`,
`app/infrastructure/persistence/admission/admission_request_repository.py`,
`scripts/seed_identity_roles.py`,
`tests/{domains,application}/admission/test_admission_*.py`,
`tests/api/business/test_admission_api.py`,
`tests/infrastructure/identity/test_seed_identity_roles.py`.

**Modified (frontend):** `src/api/client.ts`, `src/screens/AdmissionDetail.tsx`,
`src/screens/Admission.test.tsx`.

---

## 12. Conclusion

ACT-21 is complete and verified. The management decision is a durable,
attributed, append-only business record that **executes nothing** — the
recommend-decide separation field 15 protects is intact at the domain,
application, HTTP and UI layers, each with its own failing-loudly test. The one
permission code §19.7 authorizes is declared and enforced without pre-empting
GD-5's role-composition ruling, and every canonical count is unchanged. Two
plan-text corrections are recorded here: the decision vocabulary is the six
values of ADR-033:466, not the recommendation labels field 6 quotes (§2.3), and
the POST returns 404 rather than 403 on a foreign-tenant request, matching every
other admission write (§3.3).

Backend 3668 passed / 4 skipped, frontend 41 files / 339 tests, typecheck clean,
single migration head `d4e5f6a7b2c3`. Nothing staged or committed.

**Next in the plan's execution order:** item 32, ACT-22 — correct the
enrollment handoff ordering. ACT-20 (item 30) stays blocked on the demand
threshold; items 38–40 stay blocked behind GOV-04/GOV-05/GOV-10; ACT-15 and
ACT-16 run last.
