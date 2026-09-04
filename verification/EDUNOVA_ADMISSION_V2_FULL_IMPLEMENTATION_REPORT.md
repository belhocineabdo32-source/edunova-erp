# EDUNOVA — ADMISSION V2 FULL IMPLEMENTATION REPORT

**Date:** 2026-08-28
**Scope:** the Admission V2 vertical workflow, end to end, on the already-applied
database foundation.
**Governance basis:** ADR-033 Amendment A1 (GOV-01, 2026-08-24) plus the owner
decision of 2026-08-28 — *PERMISSION: `admission.decide` / DEFAULT ROLE: School
Admin*.
**Database head:** `b8c9d0e1f2a3` — single head; `alembic heads` and
`alembic current` agree, verified against the live local PostgreSQL 17.10.
**Outcome:** `ADMISSION V2 IMPLEMENTATION = PARTIAL` — every Act the governance
released is complete and verified; two Acts stay blocked because the decisions
they depend on are still open. Details in §22 and the closing block.

---

## 1. Product Truth used

Four documents were read as sources of truth rather than relying on prior
reports:

| Document | What it settled |
| --- | --- |
| `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` | §5.1 the intake journey and the parallel registration path; §6.1–6.3 the Admission/Enrollment/Finance ownership split; §18.7 the Guardian no-billing rule (OD-8); §19.3 the nine states; §19.4 the transition matrix; §19.7 the permission split; §20.9 the zero-new-codes rule for placement |
| `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` | the Act numbering used throughout this report (ACT-17 … ACT-27) and the field lists each Act ratified |
| `verification/EDUNOVA_POST_MIGRATION_IMPLEMENTATION_RECONCILIATION.md` | which migrations were already applied, and the instruction not to recreate them |
| `verification/EDUNOVA_ADMISSION_V2_RECONCILIATION_REPORT.md` | the open governance items — CR-13/GD-8 (registration payment classification), ACT-20 (demand threshold), GD-5/GOV-08 (baseline Receptionist role) |

Two rules from those documents shaped almost every decision below and are worth
restating, because they are the reason several obvious-looking features are
*absent*:

- **§19.4 is exhaustive.** An edge that the matrix does not draw is a `409`, not
  a convenience. `CONTACT_SCHEDULED` has no confirm edge, and `DECLINED` has no
  reopen edge; neither was added.
- **§20.9 authorized zero new permission codes for placement**, and GOV-01
  authorized exactly one new code overall (`admission.decide`). No second code
  was invented anywhere in this work.

---

## 2. Acts implemented

| Act | Capability | State |
| --- | --- | --- |
| ACT-04 / ACT-05 | Admission request core + notes (pre-existing) | extended, not rebuilt |
| ACT-17 | Nine-state pipeline + append-only status history | complete |
| ACT-18 | Contact attempts (schedule / record) | complete |
| ACT-19 | Next-follow-up date + follow-up queue | complete |
| ACT-21 | Management decision record | complete |
| ACT-22 | Coordinator surface (the workspace and the queue) | complete |
| ACT-23 | `programs.requires_placement_test` flag | complete |
| ACT-24 | Placement tests, results, level overrides | complete |
| ACT-26 | Guardian identity + student link (1..N) | complete |
| ACT-27 | Admission → Guardian reference (reuse at intake) | complete |
| — | Arabic identity fields on admission + student | complete |
| — | Admission → Enrollment reference (`enrollment_id`) | complete |

The DB foundation for all of these was already applied; **no migration was
recreated.** What this work added is the domain, application, API, RBAC and
frontend layers on top of it, plus the tests that hold them.

---

## 3. Acts blocked

| Act / item | Why it is blocked | What was done instead |
| --- | --- | --- |
| **ACT-20** — demand aggregation and group recommendation | No authorized threshold exists. GOV-01 released the pipeline but not a number, and inventing one would be inventing product policy. GOV-01 also blocks any recommendation *table*. | Nothing was built. No threshold constant, no recommendation table, no "demand" endpoint. The workspace shows the requested program/level and the operator decides. |
| **CR-13 / GD-8** — whether the registration wizard's payment step is "preliminary registration" | Still an unresolved governance conflict between §5.1's free preliminary registration and the wizard's existing paid path. The brief forbids silently resolving it. | The Finance step stays blocked from being treated as preliminary registration: the Admission journey creates no financial row at any point (§18, proven by table reads). `RegistrationWizard.tsx` was left byte-identical — see §12. |
| **GD-5 / GOV-08** — a baseline `Receptionist` role | Creating a baseline role is an owner decision, not an implementation detail. | `admission.decide` was made grantable to *any* operator-created role through the existing role administration surface, and that path is tested. No baseline role was added to `BASELINE_ROLES`. |

---

## 4. Backend

The layering convention already in the repository was followed exactly —
Domain → Repository → Service (application handlers) → API → Permission → Tests
— and existing pieces were extended rather than replaced.

**Domain** (`backend/app/domains/admission/`)

- `value_objects/admission_status.py` — the nine states and the §19.4 transition
  matrix as data. Every guard reads the matrix; there is no `if` ladder per
  action, so an unauthorized edge cannot be added by accident.
- `entities/admission_request.py` — extended with the pipeline transitions
  (`queue_for_follow_up`, `schedule_contact`, `record_contact`, `confirm`,
  `defer`, `decline`), the follow-up date, the guardian reference and the
  Arabic name fields. The authorized spelling `QueueForFollowUp` is used;
  `Requeue` appears nowhere.
- New entities: `admission_request_status_history_entry.py`,
  `admission_contact_attempt.py`, `admission_management_decision.py`,
  `placement_test.py`, `placement_result.py`, `placement_level_override.py`.
- New value objects: `admission_management_decision_value.py` (CONFIRM / DEFER /
  DECLINE / LEVEL_OVERRIDE — the four authorized actions and nothing else),
  `placement_test_status.py`.
- New domain events, one per authorized state change:
  `admission_request_status_changed`, `admission_contact_scheduled`,
  `admission_contact_recorded`, `admission_management_decision_recorded`,
  `placement_test_scheduled`, `placement_test_completed`,
  `placement_level_overridden`.
- `backend/app/domains/student/entities/guardian.py` and `student_guardian.py` —
  the Guardian aggregate and the link entity (ACT-26).

**Repository** (`backend/app/infrastructure/persistence/`)

- Eight admission tables and their mappers/repositories: status history, contact
  attempts, management decisions, placement tests, placement results, placement
  level overrides (plus the pre-existing request and note tables, extended).
- `student/guardian_tables.py`, `guardian_mapper.py`, `guardian_repository.py`,
  `student_guardian_*` — the Guardian persistence slice.
- Every repository takes `tenant_id` at construction and filters on it; none
  accepts a tenant from a request body.

**Application** (`backend/app/application/admission/`)

`commands.py`, `queries.py`, `handlers.py`, `dtos.py` and `ports.py` were
extended with one command per authorized action and one query per read. Handlers
return `Result[..., Failure]`, and the API translates a `Failure` into the
status the matrix implies — `409` for an absent edge, `422` for a violated
precondition, `404` for an unknown row, `403` for a cross-tenant probe.

**Notably absent, on purpose:** no service invents a status not in §19.3, no
handler writes to a finance or delivery table, and no handler computes a
placement score, band, threshold or pass/fail verdict.

---

## 5. API

All routes live on the existing `/api/v1` admission router
(`backend/app/api/v1/admission.py`) and follow the conventions already in the
file. Permission codes are attached with the pre-existing
`require_permission(...)` dependency.

| Method | Path | Permission |
| --- | --- | --- |
| GET | `/admission-requests` | `admission.view` |
| GET | `/admission-requests/follow-ups` | `admission.view` |
| POST | `/admission-requests` | `admission.create` |
| GET | `/admission-requests/{id}` | `admission.view` |
| POST | `/admission-requests/{id}/cancel` | `admission.cancel` |
| POST | `/admission-requests/{id}/enroll` | `admission.enroll` |
| POST | `/admission-requests/{id}/notes` | `admission.create` |
| GET | `/admission-requests/{id}/notes` | `admission.view` |
| POST | `/admission-requests/{id}/queue-for-follow-up` | `admission.create` |
| POST | `/admission-requests/{id}/confirm` | **`admission.decide`** |
| POST | `/admission-requests/{id}/defer` | **`admission.decide`** |
| POST | `/admission-requests/{id}/decline` | **`admission.decide`** |
| GET | `/admission-requests/{id}/status-history` | `admission.view` |
| POST | `/admission-requests/{id}/schedule-contact` | `admission.create` |
| POST | `/admission-requests/{id}/record-contact` | `admission.create` |
| GET | `/admission-requests/{id}/contact-attempts` | `admission.view` |
| POST | `/admission-requests/{id}/management-decisions` | **`admission.decide`** |
| GET | `/admission-requests/{id}/management-decisions` | `admission.view` |
| POST | `/admission-requests/{id}/placement-tests` | `admission.create` |
| GET | `/admission-requests/{id}/placement-tests` | `admission.view` |
| POST | `/placement-tests/{id}/result` | `admission.create` |
| GET | `/placement-tests/{id}/result` | `admission.view` |
| POST | `/placement-results/{id}/level-overrides` | **`admission.decide`** |
| GET | `/placement-results/{id}/level-overrides` | `admission.view` |

Guardian routes live on the students router
(`backend/app/api/v1/students.py`) and ride the **existing** `students.*` codes,
adding none of their own: `POST/GET /guardians`, `GET/PUT /guardians/{id}`,
`GET /guardians/{id}/students`, and
`GET/POST/DELETE /students/{id}/guardians[/{guardian_id}]`.

Three API-shape rules were enforced by tests rather than by convention:

- **Request bodies reject fields they do not ratify.** A body that smuggles
  `status`, `tenant_id` or a decision field is a `422`, not a silent ignore.
- **A cross-tenant id is `403` with no payload**, never `404`-with-a-hint or a
  body from the other tenant.
- **The OpenAPI document carries no forbidden vocabulary** — there is a test
  that reads the generated schema and fails if blocked terms appear in it.

---

## 6. Frontend

Only the existing design system was used (`frontend/src/components/ui.tsx`
primitives — `StatusBadge`, `DetailItem`, `EmptyState`, cards, tables). No new
styling system, no new component library, no new colour tokens.

| File | Role |
| --- | --- |
| `screens/AdmissionsList.tsx` | the queue: one bucket per pipeline state, with the follow-up bucket driven by `next_follow_up_date` |
| `screens/AdmissionForm.tsx` | intake, including the guardian picker and the Arabic identity fields |
| `screens/AdmissionDetail.tsx` | the coordinator workspace: status history, contact log, follow-up, placement panel, decision controls, enrollment link |
| `components/PlacementPanel.tsx` | schedule test / record result / level override, each gated by its own code |
| `components/GuardianPicker.tsx` | search-and-reuse an existing guardian, or register a new one |
| `screens/GuardiansList.tsx`, `screens/GuardianDetail.tsx` | guardian directory and the 1..N student list |
| `api/admissionFollowUp.ts`, `api/client.ts` | typed clients; each function's docstring records the permission and the §19.4 edge it depends on |
| `components/ui.tsx` | `STATUS_LABELS` extended to the nine states |
| `screens/IdentityRoles.tsx` | grant/revoke `admission.decide` (and any code) on a role, from the UI |
| `screens/ReceptionToday.tsx`, `components/QuickActions.tsx`, `App.tsx`, `components/AppShell.tsx` | routing and navigation into the above |

Visibility is derived from `user.permissions` in every case
(`user?.permissions?.includes('admission.decide') ?? false`), so the UI and the
API read the same fact. The UI hiding is a courtesy; §20 records the 403s that
are the actual control.

---

## 7. RBAC — `admission.decide`

The owner decision was implemented as an ordinary permission, exactly as
instructed, and the "not hard-coded" half of the instruction is enforced by a
test that reads source files rather than by a promise.

**How it is wired.** `admission.decide` was added to
`OPERATIONAL_CANONICAL_CODES` in `backend/scripts/seed_identity_roles.py`,
beside `admission.view` — the same list that carries every other operational
code. `AUTHORIZED_UNASSIGNED_CODES` is now `[]`: the code is assigned, not
parked. `BASELINE_ROLES` gives it to `super_admin` (`is_system: True`) and to
`School Admin` (`is_system: False`) because both are defined as the full
operational set. `Teacher` is defined by its own six-code list and therefore
does not receive it.

**Why that satisfies "grantable / revocable for any role."** The grant path is
the pre-existing role administration surface —
`POST /roles/{role_id}/permissions` and its `DELETE` counterpart in
`backend/app/api/v1/identity/roles.py`, gated by
`require_system_role("super_admin")` and refusing `is_system` roles with a
`403`. `admission.decide` parses as an ordinary `<module>.<action>` code, so it
needs no special handling there, and `screens/IdentityRoles.tsx` exposes the
same surface in the UI.

**The seed's pruning behaviour is what makes the Teacher default real.**
`_reconcile_permissions` prunes any code on a *baseline* role that is not in
that role's canonical spec, and leaves operator-created roles alone. The
consequences are asymmetric, and both are tested:

- a grant hand-applied to the baseline `Teacher` role is **pruned** on the next
  seed run — the default cannot drift open;
- a grant applied to an operator-created role (e.g. a `Receptionist` the school
  defines itself) **survives** every subsequent seed run — the capability is
  genuinely delegable;
- a revoke is **not undone** by the seed either.

**No role-name branch exists.** `test_no_role_name_appears_in_the_authorization_path`
reads `app/api/v1/admission.py` and
`app/domains/identity/authorization/policies.py` as text and fails if the
strings `School Admin`, `school_admin`, `Receptionist` or `Teacher` appear in
either. The only role name the platform branches on anywhere is `super_admin`,
which is BR-AUTHZ-07's pre-existing global bypass and predates this decision.

**One code, four actions.** CONFIRM, DEFER, DECLINE and PLACEMENT LEVEL OVERRIDE
all sit behind the single code. No per-action code was invented, so granting the
capability is one grant.

---

## 8. Database

Verified **read-only against the live local PostgreSQL** (17.10), not merely
against `Base.metadata`. Nothing was written to that database.

- `alembic_version` = `b8c9d0e1f2a3`; `alembic heads` = `alembic current` =
  `b8c9d0e1f2a3` (single head, no branch).
- Ten admission/guardian tables present: `admission_requests`,
  `admission_notes`, `admission_request_status_history`,
  `admission_contact_attempts`, `admission_management_decisions`,
  `admission_placement_tests`, `admission_placement_results`,
  `admission_placement_level_overrides`, `guardians`, `student_guardians`.
- `admission_requests` carries `subject_id`, `first_name_ar`, `last_name_ar`,
  `enrollment_id`, `next_follow_up_date` (type `date`) and `guardian_id`.
- The `admissionstatus` enum contains **exactly** the nine §19.3 values — no
  tenth value, no legacy value left behind.
- Indexes verified: `ix_admission_requests_next_follow_up_date` (the follow-up
  queue is an index read, not a scan), `uq_placement_result_per_test` (one result
  per test), `uq_student_guardian_pair` (a link cannot be duplicated),
  `ix_guardians_tenant_phone` (tenant-scoped guardian search).
- `programs.requires_placement_test` exists (ACT-23).

**Honest gap:** `permissions`, `roles` and `role_permissions` are **empty** in
this local database — the identity seed has never been run against it. The
School-Admin default grant is therefore verified in `seed_identity_roles.py` and
by tests that execute the seed against a fresh session, **not** by reading a row
out of this PostgreSQL instance. Running the seed there would have written to a
database I was told not to alter, so it was not run.

No historical data was modified to satisfy the UI, and no existing record was
rewritten.

---

## 9. Migrations

No migration was created, renamed or edited in this work; the chain below was
already applied and is reported for traceability. It is linear:

`c3d4e5f6a7b8` → `d4e5f6a7b8c9` (student Arabic names) → `e5f6a7b8c9d0`
(admission Arabic names) → `f6a7b8c9d0e1` (admission → enrollment reference) →
`a1b2c3d4e5f7` (**ACT-17** pipeline states + history) → `b2c3d4e5f8a9`
(**ACT-18** contact attempts) → `c3d4e5f6a9b1` (**ACT-19** follow-up date) →
`d4e5f6a7b2c3` (**ACT-21** management decisions) → `e5f6a7b8c3d4` (**ACT-23**
`programs.requires_placement_test`) → `f6a7b8c4d5e6` (**ACT-24** placement
tests) → `a7b8c9d0e1f2` (**ACT-26** guardian identity + link) → `b8c9d0e1f2a3`
(**ACT-27** admission → guardian reference, current head).

Each of these has a migration test under
`backend/tests/infrastructure/admission/` or `.../student/` that asserts the
resulting schema shape, so the chain is covered by more than "it applied."

---

## 10. Guardian (ACT-26 / ACT-27)

The relationship is **Guardian → 1..N Students**, modelled as a guardian
aggregate plus a link table with `uq_student_guardian_pair`. It is not a
"three siblings" feature and there is no cardinality ceiling: one student and
twelve students are the same code path, and both are tested.

- **Reuse at intake (ACT-27).** `admission_requests.guardian_id` is an optional
  reference. `GuardianPicker.tsx` searches existing guardians (tenant-scoped, by
  phone/name) and attaches the one found; only a genuine miss creates a new
  guardian. An unknown `guardian_id` on create is a `404`, and the reference
  needs **no new permission code** — it rides `students.*` / `admission.create`.
- **Arabic identity preserved, not substituted.** `first_name_ar` /
  `last_name_ar` exist alongside the Latin fields on both admission and student.
  Latin identity remains required; Arabic is additive and RTL-rendered. There is
  a test that the Arabic fields do not propagate into the legacy free-text name
  columns, so the two representations cannot drift into each other.
- **No finance, by construction.** OD-8 (§18.7) forbids family billing, sibling
  discounts and guardian-owned finance. The guardian aggregate has no monetary
  field, no invoice reference and no payer role;
  `tests/domains/student/test_guardian_no_financial_coupling.py` asserts the
  absence at the domain level, and the frontend guard scans rendered guardian
  copy for billing vocabulary (`payer`, `sibling`, `household`, `discount`,
  `invoice`, `balance`, and `family` in its billing senses — `family billing`,
  `family account`, `family plan`, `family wallet`, `family payer`,
  `family group`, `family contract`). The bare English word "family" in
  operational copy such as *"Marks the family as waiting for a call"* is
  allowed; OD-8 forbids the concepts, and a *family balance* is still caught by
  the absolute `/balance/` rule.

---

## 11. Placement (ACT-23 / ACT-24)

Placement is **gated, not universal**: it applies only where
`program.requires_placement_test` is true.

- **The gate is a precondition on `POST /confirm`**, per BR-005 — confirming a
  request whose program requires a test, without a recorded result, is a `422`.
  It is not a separate permission code, and it needs no `programs` permission to
  evaluate (there is a test for that, so the gate cannot leak a second code).
- A program that requires nothing confirms exactly as before — the gate is
  additive to the existing path, which is also tested.
- **Nothing was invented.** No scoring bands, no pass/fail thresholds, no
  grading formula, no placement fee. A result records what the assessor
  observed; `tests/domains/admission/test_placement_no_derivation.py` exists
  specifically to fail if the domain ever starts *deriving* a level from a score.
- **The level override is a management action**, gated by `admission.decide`
  (§20.9 allowed no new code). It is recorded as its own row against the result
  — the original result is never overwritten, so the override is auditable.

---

## 12. Contact history (ACT-18)

Two operations, deliberately separate: **schedule a contact** (an intention) and
**record a contact** (what happened). Each appends its own row; nothing is
overwritten, so the history is a log rather than a current-value field.

- `schedule-contact` is reachable from NEW / WAITING / CONTACTED / DEFERRED and
  requires the date. `record-contact` is reachable from WAITING and
  CONTACT_SCHEDULED **only** — you cannot record a call that was never expected.
- Repeating the same state is a `409` (`test_a_same_state_repeat_is_409`), so the
  log cannot be padded with no-op transitions.
- Every pass appends its own attempt row (BR-109), and the read is ordered.
- **No new contact-result business rules were invented.** An attempt records the
  outcome the operator entered; nothing branches on it, nothing scores it, and
  no automatic state change is derived from a particular result.

---

## 13. Follow-up (ACT-19)

`admission_requests.next_follow_up_date` is a single `date` column with its own
index, plus one queue read: `GET /admission-requests/follow-ups`.

- `queue-for-follow-up` is reachable from NEW / CONTACT_SCHEDULED / CONTACTED /
  DEFERRED; queueing a request that is already waiting is a `409`, and DEFERRED
  has no self-edge.
- Setting the date and moving the state happen in **one unit of work**, so a
  request cannot end up WAITING with no date or dated with no state.
- The date is required on schedule, and a malformed date is a `422`.
- The queue is tenant-scoped at the query level (`test_the_queue_is_tenant_scoped`).
- **"Overdue" is a reading of the date, not a state.** No `OVERDUE` status was
  added; the frontend guard in `StatusBadge.test.tsx` forbids the token
  explicitly so nobody can promote the presentation into the enum later.

---

## 14. Management decision (ACT-21)

The decision is a **record**, not just a status write: who decided, which of the
four authorized actions, and the reason, appended to
`admission_management_decisions` and readable in order.

- Actions are limited to **CONFIRM, DEFER, DECLINE, PLACEMENT LEVEL OVERRIDE**.
  The value object admits nothing else.
- All four are gated by `admission.decide`; the decision body rejects every field
  it does not ratify (`test_the_body_forbids_everything_it_does_not_ratify`), and
  the decision is required — an empty decision is a `422`.
- An undecided request returns an **empty record**, not a synthesised default.
- The pending count excludes requests already decided or closed, so the
  coordinator's queue does not double-count its own work.
- **§19.4 is honoured at the decision boundary.** Confirm is reachable from NEW,
  WAITING and CONTACTED — *not* from CONTACT_SCHEDULED, which must be recorded
  first. DECLINED has no reopen edge. Both are tested as `409`s.

---

## 15. Enrollment handoff

Admission **hands off**; it does not own enrollment. `POST /enroll` requires
`admission.enroll`, requires the request to be CONFIRMED (enrolling an
unconfirmed request is a `409`, and a cancelled one is a `409` too), and on
success sets `admission_requests.enrollment_id` and moves the request to
ENROLLED.

- An open request has `enrollment_id = NULL`; the enroll response returns the
  reference; `AdmissionDetail.tsx` renders it as a link into
  `/enrollments?enrollment_id=…`. The admission row is the *pointer*, and the
  enrollment remains the owner of its own business logic.
- Ordering is pinned by `TestEnrollmentHandoffOrdering`: exactly one enrollment
  row is created, and the reference is written in the same unit of work.
- Subject continuity is enforced — an enroll whose subject contradicts the
  request's subject is a `422`, so the handoff cannot quietly change what was
  agreed with the family.
- **The handoff creates nothing downstream.** No group, no teacher assignment,
  no contract, no invoice. See §16, which proves this by reading the tables.

---

## 16. Finance boundary

This is the hardest requirement to prove by inspection, because it is a
prohibition: the correct behaviour is that certain tables stay empty. It is
therefore verified by **reading those tables outside the API** in a dedicated
test file, `backend/tests/api/business/test_admission_handoff_boundaries.py`
(7 tests), which walks the real journey with the most privileged operator
available and then counts rows.

| Reader | Tables |
| --- | --- |
| `_finance(engine)` | `financial_contracts`, `invoices`, `payments`, `refunds` |
| `_delivery(engine)` | `groups`, `enrollment_group_assignments`, `group_teacher_assignment`, `teachers` |

What the seven tests establish:

1. **Creating a request charges nothing and enrolls nobody** — preliminary
   registration is free (mandated item 20).
2. **The whole reception pass stays free** — schedule-contact → record-contact →
   notes → placement-test → result, and all four finance tables are still empty.
   *"Do NOT invent placement fees"* is the same prohibition seen from the other
   side.
3. **Confirming creates no enrollment and still no charge** — the management
   decision is not a financial event.
4. **Finance starts downstream of the enrollment boundary** — after `enroll`
   returns 200/ENROLLED there is exactly one enrollment row and the finance
   tables are *still* empty; finance begins at the Enrollment/Contract boundary,
   which Admission does not cross.
5. **Declining writes no reversal, because nothing was charged** — decline and
   cancel leave `refunds` empty. A refund row would have been evidence that
   something had been billed earlier.
6. **The journey opens no group and assigns no teacher** (items 18 and 19), with
   `created.current_group_id is None`.
7. **The `open_group` management decision opens no group** — `open_group` is
   management vocabulary, not a command. The name is the trap the test exists to
   catch.

A count of zero is only evidence if the counter can see rows at all, so the
journey test also asserts that the same reader finds the one
`admission_requests` row the journey *did* create. Without that guard, a broken
connection would read as a passing prohibition.

**Finance was not moved into Admission.** No Admission handler imports a finance
handler, and no finance table is written on any admission path.

### Step 12 — registration reconciliation (CR-13 / GD-8), unresolved

`frontend/src/screens/RegistrationWizard.tsx` is the *parallel* intake path
described in Product Truth §5.1, and it collects money: line 489 still renders
`'Amount paid now (DA)'`, and its call sequence is
`/api/v1/students` → `/api/v1/enrollments` → `/api/v1/enrollments/{id}/assign-group`
→ `api.createContract` → `api.recordPayment`. `grep -n "admission"` over that
file returns nothing — it does not touch the Admission domain at all.

Whether that wizard's payment step counts as "preliminary registration" is
exactly the CR-13 / GD-8 conflict, and it is **still unresolved**. Per the
instruction not to silently resolve it, and not to "fix" the wizard in either
direction, the file was left **byte-identical**. The exact dependency:

> CR-13 / GD-8 must state whether the registration wizard's paid path is a
> *preliminary registration* (in which case its payment step violates §5.1 and
> must be removed) or a *full registration/enrollment* (in which case it is
> correctly downstream of the Admission boundary and needs only to be renamed so
> the two intake paths stop reading as the same step). Until that is decided,
> the Finance step remains blocked from being treated as preliminary
> registration, and the Admission journey — which creates no financial row
> anywhere, per §16 — is the only path that claims the "preliminary
> registration" name.

---

## 17. UX improvements

All within the existing design system; none of them invents product policy.

- **The queue reads as work, not as data.** `AdmissionsList.tsx` buckets by
  pipeline state, so "who needs a call today" is a glance rather than a filter
  exercise; the follow-up bucket is driven by the indexed date.
- **One workspace per applicant.** `AdmissionDetail.tsx` puts status history,
  contact log, follow-up, placement and the decision on one screen, so a
  coordinator does not navigate to decide.
- **Human labels at the presentation boundary.** `STATUS_LABELS` maps the nine
  states to operator language (`NEW` → "New request", `WAITING` → "Waiting for
  follow-up", …), with a raw-token fallback so an unmapped value degrades to
  something truthful instead of an invented label.
- **Controls appear only where they can succeed.** Each action is gated by its
  own permission *and* the §19.4 edge, so operators are not offered buttons that
  would return 409.
- **Guardian reuse is the default gesture**, not an afterthought — search first,
  create only on a miss, which is what stops the guardian table filling with
  duplicates of the same parent.
- **Arabic identity is rendered RTL** next to the Latin identity rather than
  replacing it.
- **Permission administration is visible.** `IdentityRoles.tsx` shows which roles
  hold `admission.decide` and lets a super-admin grant or revoke it, so the
  owner's "configurable" requirement is operable without a database session.

---

## 18. Tests

### 18.1 The 20 mandated items

| # | Required test | Where it lives | Result |
| --- | --- | --- | --- |
| 1 | State transitions | `test_admission_api.py::TestAdmissionPipelineTransitions` — `test_illegal_edge_is_409`, `test_declined_has_no_reopen_edge`, `test_deferred_can_be_requeued`, plus the §19.4 matrix in `tests/domains/admission/test_admission_domain.py` | PASS |
| 2 | Permission `admission.decide` enforced | `test_admission_api.py::TestAdmissionManagementDecisions::test_recording_requires_admission_decide`; `TestAdmissionPipelineTransitions::test_decisions_require_admission_decide`; `TestAdmissionPlacementGate::test_confirm_still_requires_admission_decide` | PASS |
| 3 | School Admin can decide | `TestAdmissionDecideRoleComposition::test_school_admin_canonical_role_holds_admission_decide` (spec) + `::test_school_admin_can_decide` (HTTP 200 → CONFIRMED); `test_seed_identity_roles.py::TestAdmissionDecideOwnerDecision::test_school_admin_holds_it_by_default` | PASS |
| 4 | Receptionist **without** the permission cannot | `::test_receptionist_without_the_permission_cannot_decide` — 403 on confirm, defer and decline | PASS |
| 5 | Receptionist **with** the permission can | `::test_receptionist_with_the_permission_can_decide` (200 → CONFIRMED) and `::test_the_granted_receptionist_can_also_defer_and_decline` | PASS |
| 6 | Teacher cannot by default | `::test_teacher_cannot_decide_by_default` (403 on all three, using the *shipped* Teacher code list) + `::test_teacher_canonical_role_does_not_hold_admission_decide` + `test_seed_identity_roles.py::test_teacher_does_not_hold_it_by_default` and `::test_a_hand_grant_to_teacher_is_pruned` | PASS |
| 7 | API returns 403 when unauthorized | items 2/4/6 above assert HTTP status on the decision endpoints; `TestAdmissionAuthorization` covers view/create/cancel/enroll; `::test_the_level_override_rides_the_same_single_code` asserts 403 for the ungranted principal and *not* 403 for the granted one | PASS |
| 8 | Guardian → 1 student | `test_guardians_api.py::TestLinkAndUnlink`; `tests/domains/student/test_guardian_domain.py::TestStudentGuardianLink` | PASS |
| 9 | Guardian → multiple students | `test_guardians_api.py::TestSiblingsEndpoint` (`GET /guardians/{id}/students` returns the full set) | PASS |
| 10 | Existing guardian reused | `test_guardians_api.py::TestSearchAndReuse`; `test_admission_api.py::TestAdmissionGuardianReference` (attach on create, `404` for unknown, reference optional); `AdmissionGuardianReference.test.tsx` (frontend) | PASS |
| 11 | Arabic identity | `TestAdmissionArabicNames` (`test_arabic_roundtrip`, `test_without_arabic_still_valid`, `test_overlong_arabic_rejected_at_schema`); `tests/domains/admission/test_admission_arabic_name_domain.py`; `tests/domains/student/test_student_arabic_name_domain.py`; `test_guardians_api.py::TestNoPropagationToTheFreeTextColumns` | PASS |
| 12 | Contact history | `TestAdmissionContactAttempts` (append-only log, ordering, `test_a_same_state_repeat_is_409`, `test_schedule_requires_the_date`); `tests/infrastructure/admission/test_admission_contact_attempt_repository.py` | PASS |
| 13 | Follow-up | `TestAdmissionFollowUpQueue` (`test_due_on_is_required`, `test_malformed_due_on_is_422`, `test_the_queue_is_tenant_scoped`) | PASS |
| 14 | Placement-required program | `TestAdmissionPlacementGate` — confirm without a result is `422`; `test_a_program_that_requires_nothing_confirms_as_before`; `test_the_gate_requires_no_programs_permission` | PASS |
| 15 | Placement result | `TestAdmissionPlacementTests`; `tests/infrastructure/admission/test_admission_placement_repository.py`; `tests/domains/admission/test_placement_no_derivation.py` | PASS |
| 16 | Management level override | `TestAdmissionPlacementTests::test_overriding_requires_admission_decide_not_create` + `TestAdmissionDecideRoleComposition::test_the_level_override_rides_the_same_single_code` | PASS |
| 17 | Admission → Enrollment reference | `TestAdmissionEnrollmentReference` (`test_open_request_has_null_enrollment_id`, `test_enroll_returns_enrollment_reference`); `TestEnrollmentHandoffOrdering`; `test_admission_enrollment_reference_migration.py` | PASS |
| 18 | **No automatic group creation** | `test_admission_handoff_boundaries.py::test_the_journey_opens_no_group_and_assigns_no_teacher` and `::test_the_open_group_decision_opens_no_group` — `groups` / `enrollment_group_assignments` counted directly | PASS |
| 19 | **No automatic teacher assignment** | same file — `group_teacher_assignment` and `teachers` counted directly | PASS |
| 20 | **No Finance creation during preliminary registration** | same file — `test_creating_a_request_charges_nothing_and_enrolls_nobody`, `test_the_whole_reception_pass_stays_free`, `test_confirming_creates_no_enrollment_and_still_no_charge`, `test_finance_starts_downstream_of_the_enrollment_boundary`, `test_declining_writes_no_reversal_because_nothing_was_charged` | PASS |

### 18.2 Suite results

| Gate | Command | Result |
| --- | --- | --- |
| Focused Admission V2 backend | `pytest` over `test_admission_api.py`, `test_admission_handoff_boundaries.py`, `test_guardians_api.py`, `tests/application/admission`, `tests/domains/admission`, `tests/infrastructure/admission`, the guardian domain/application/infrastructure tests and `test_seed_identity_roles.py` | **1134 passed** in 282.53s |
| Full backend | `pytest` (whole suite) | **4299 passed, 4 skipped** in 527.16s |
| Focused Admission frontend | `vitest` over the Admission/Guardian/StatusBadge/IdentityRoles specs | **75 passed** |
| Full frontend | `npx vitest run` | **463 passed, 43 files** |
| Backend lint | `ruff check` on the new file | clean |
| Frontend typecheck | `npm run typecheck` (`tsc -b --noEmit`) and `npx tsc --noEmit` | both exit 0 |
| Frontend lint | `npm run lint` | **unavailable** — see §21 |

The 4 backend skips are pre-existing and unrelated to Admission.

### 18.3 Test-environment honesty

Migration coverage is **not** claimed on the strength of `Base.metadata` alone.
The greenfield admission/guardian tables are not on `Base.metadata`, so each
SQLite harness creates them explicitly; `group_teacher_assignment` lives on its
own `MetaData` with `PgEnum(..., create_type=False)` and is created explicitly
too, precisely so the boundary test in §16 can *read* it. Separately, the new
PostgreSQL schema was verified against the actual local PostgreSQL database
read-only, as recorded in §8, with the empty identity tables reported as a gap
rather than papered over. No production data was altered.

---

## 19. Security verification

- **Every decision endpoint was exercised with a real unauthorized principal and
  asserted to return `403`** — not "the button is hidden." Items 2, 4, 6 and 7 in
  §18.1 are all HTTP assertions.
- **The frontend gate and the backend gate read the same fact.** The UI checks
  `user.permissions`; the API checks `require_permission`. The UI check is a
  convenience, and the tests treat it as such.
- **No role name in any authorization path.** Enforced by a source-reading test
  (§7), covering both the admission router and the authorization policies module.
  The only branched-on role name in the platform is the pre-existing
  `super_admin` bypass.
- **Request bodies cannot smuggle authority.** Decision and transition bodies
  reject unratified fields with a `422`, so a client cannot post a `status`, a
  `tenant_id` or a decision it was not granted.
- **A hand-granted decision on the baseline Teacher role is pruned by the seed**,
  so the Teacher default cannot silently drift open over time.
- **The generated OpenAPI document is scanned** for forbidden vocabulary, which
  closes the "documented but unimplemented capability" leak.

---

## 20. Tenant isolation

Tenant identity comes from the authenticated session and the tenant switch, never
from a request body or query parameter. Every repository is constructed with the
tenant and filters on it, and ownership is re-probed at the API layer before a
nested resource is touched — `_probe_request_owned`, `_probe_placement_test_owned`
and `_probe_placement_result_owned` exist for exactly that reason, so a valid
placement-test id from another tenant cannot be operated on through a route whose
path parameter is not the request id.

Cross-tenant reads return `403` **with no payload** — not `404`, and never a row
from the other tenant. Tests that pin this: `test_cancel_foreign_tenant_404`,
`test_get_foreign_id_403`, `test_foreign_request_403_no_data`,
`test_history_foreign_request_403_no_data`, `test_history_is_tenant_scoped`,
`test_foreign_request_read_403_no_data` (contacts and decisions),
`test_the_log_is_tenant_scoped`, `test_the_record_is_tenant_scoped`,
`test_the_queue_is_tenant_scoped`, `test_a_foreign_read_is_403` (placement), and
`test_guardians_api.py::TestTenantIsolation`.

---

## 21. Remaining limitations

1. **ACT-20 (demand aggregation / group recommendation) is not implemented.**
   No authorized threshold exists, and GOV-01 additionally blocks any
   recommendation table. Unblocking requires a governance decision that states
   the threshold and the storage shape.
2. **CR-13 / GD-8 is unresolved**, so `RegistrationWizard.tsx` keeps its payment
   step and was not modified. The exact dependency is quoted in §16.
3. **No baseline `Receptionist` role** (GD-5 / GOV-08 is owner-gated). The
   capability is delegable today via role administration; what is missing is a
   shipped default role, which is a decision, not code.
4. **`permissions` / `roles` / `role_permissions` are empty in the local
   PostgreSQL database.** The School-Admin default is verified in the seed script
   and by tests, not by a row in that database. Running the identity seed there
   would have written to a database I was instructed not to alter.
5. **Frontend lint cannot be run.** `frontend/package.json` declares
   `"lint": "eslint ."`, but `eslint` is in neither `dependencies` nor
   `devDependencies` and no binary exists in `node_modules/.bin` (only `tsc` and
   `vitest`). Installing it would be an unauthorized dependency change, so the
   enforced substitutes are `npm run typecheck` (`tsc -b --noEmit`, exit 0) and
   the full vitest suite (463 passed). This is a reported gap, not a passing gate.
6. **Pre-existing lint findings in `test_admission_api.py` were left alone** — 17
   findings (8 RUF100, 3 DTZ001, 3 RUF059, 1 DTZ011, 1 I001, 1 RUF012) that
   predate this work. Ruff was run scoped to the new file only, to avoid
   rewriting unrelated pre-existing work.
7. **`GuardiansList.tsx` / `GuardianDetail.tsx` have no dedicated frontend spec.**
   The ACT-27 reuse and read-back paths they depend on *are* covered by
   `AdmissionGuardianReference.test.tsx` and `GuardianPicker.test.tsx`; what is
   missing is screen-level coverage of the directory itself.

---

## 22. Files changed

The working tree carries **173 tracked modifications/deletions and 290 untracked
paths**, most of which are **pre-existing dirty work belonging to other efforts**
(books / ADR-044 phase 2, academic content, the identifier system, teacher
assignment, MAS reports, attendance bulk, student accounts, the UX blueprints).
Nothing was reset, cleaned, stashed or checked out, and no unrelated
modification was overwritten. The lists below separate the two.

### 22.1 Admission V2 — files this work created

**Migrations (pre-applied, not authored in this window; listed for traceability)**

`backend/alembic/versions/` — `a1b2c3d4e5f7_act17_admission_pipeline_states_history.py`,
`b2c3d4e5f8a9_act18_admission_contact_attempts.py`,
`c3d4e5f6a9b1_act19_admission_follow_up_date.py`,
`d4e5f6a7b2c3_act21_admission_management_decisions.py`,
`e5f6a7b8c3d4_act23_program_requires_placement_test.py`,
`f6a7b8c4d5e6_act24_admission_placement_tests.py`,
`a7b8c9d0e1f2_act26_guardian_identity_and_link.py`,
`b8c9d0e1f2a3_act27_admission_guardian_reference.py`,
`o7a5f3d1c9e2_admission_subject.py`,
`e5f6a7b8c9d0_add_admission_arabic_name_fields.py`,
`d4e5f6a7b8c9_add_student_arabic_name_fields.py`,
`f6a7b8c9d0e1_add_admission_enrollment_reference.py`

**Domain** — `backend/app/domains/admission/entities/` (`admission_contact_attempt.py`,
`admission_management_decision.py`, `admission_request_status_history_entry.py`,
`placement_test.py`, `placement_result.py`, `placement_level_override.py`);
`.../admission/events/` (`admission_request_status_changed.py`,
`admission_contact_scheduled.py`, `admission_contact_recorded.py`,
`admission_management_decision_recorded.py`, `placement_test_scheduled.py`,
`placement_test_completed.py`, `placement_level_overridden.py`);
`.../admission/repositories/` (six new repository interfaces);
`.../admission/value_objects/` (`admission_management_decision_value.py`,
`placement_test_status.py`);
`backend/app/domains/student/entities/guardian.py`, `student_guardian.py`;
`backend/app/domains/student/events/guardian_{registered,updated,linked_to_student,unlinked_from_student}.py`;
`backend/app/domains/student/repositories/guardian_repository.py`,
`student_guardian_repository.py`; `backend/app/domains/student/value_objects/`

**Application** — `backend/app/application/admission/ports.py`

**Infrastructure** — `backend/app/infrastructure/persistence/admission/`:
`admission_contact_attempts_table.py` + `_mapper` + `_repository`,
`admission_management_decisions_table.py` + `_mapper` + `_repository`,
`admission_request_status_history_table.py` + `_mapper` + `_repository`,
`admission_placement_tests_table.py`, `admission_placement_results_table.py`,
`admission_placement_level_overrides_table.py`, `placement_test_mapper.py` +
`_repository`, `placement_result_mapper.py` + `_repository`,
`placement_level_override_mapper.py` + `_repository`;
`.../persistence/student/`: `guardian_tables.py`, `guardian_mapper.py`,
`guardian_repository.py`, `student_guardian_mapper.py`,
`student_guardian_repository.py`

**Schemas** — `backend/app/schemas/guardian.py`

**Frontend** — `frontend/src/components/GuardianPicker.tsx`,
`components/PlacementPanel.tsx`, `api/admissionFollowUp.ts`,
`screens/GuardiansList.tsx`, `screens/GuardianDetail.tsx`

**Tests created** — `backend/tests/api/business/test_admission_handoff_boundaries.py`
(the §16 boundary file), `test_guardians_api.py`;
`tests/application/admission/test_admission_{arabic_name,guardian_reference,placement,placement_gate}_application.py`;
`tests/application/student/test_guardian_application.py`,
`test_student_arabic_name_application.py`;
`tests/domains/admission/test_admission_{arabic_name,guardian_reference}_domain.py`,
`test_placement_domain.py`, `test_placement_no_derivation.py`;
`tests/domains/student/test_guardian_domain.py`,
`test_guardian_no_financial_coupling.py`, `test_student_arabic_name_domain.py`;
`tests/infrastructure/admission/` (13 migration/repository specs);
`tests/infrastructure/student/test_guardian_{migration,repository}.py`,
`test_student_arabic_name_{migration,repository}.py`;
`tests/infrastructure/program/test_program_placement_flag_migration.py`;
`frontend/src/screens/AdmissionGuardianReference.test.tsx`,
`components/GuardianPicker.test.tsx`, `components/StatusBadge.test.tsx`

### 22.2 Admission V2 — files this work modified

**Backend** — `app/api/v1/admission.py` (all new routes),
`app/api/v1/students.py` (guardian routes),
`app/api/v1/identity/roles.py` + `identity/schemas.py`,
`app/api/v1/programs.py` (`requires_placement_test`),
`app/api/v1/enrollments.py`;
`app/application/admission/{commands,queries,handlers,dtos}.py`;
`app/domains/admission/{entities/admission_request.py, value_objects/admission_status.py, value_objects/applicant.py, identifiers.py, events/admission_request_created.py}` and the four `__init__.py` re-exports;
`app/domains/student/entities/student.py`, `events/student_{created,updated}.py`;
`app/domains/program/entities/program.py`;
`app/infrastructure/persistence/admission/{admission_requests_table,admission_request_mapper,admission_request_repository}.py`;
`app/infrastructure/persistence/{student,program}/…`;
`app/schemas/{admission,student,program}.py`; `app/db/base.py`; `app/main.py`;
`backend/scripts/seed_identity_roles.py` (**the `admission.decide` owner decision**)

**Frontend** — `screens/AdmissionsList.tsx`, `screens/AdmissionForm.tsx`,
`screens/AdmissionDetail.tsx`, `screens/IdentityRoles.tsx`,
`screens/ReceptionToday.tsx`, `screens/StudentDetail.tsx`,
`screens/StudentForm.tsx`, `components/ui.tsx` (`STATUS_LABELS`),
`components/AppShell.tsx`, `api/client.ts`, `App.tsx`, `styles.css`

**Tests modified** — `tests/api/business/test_admission_api.py`
(pipeline, contacts, follow-up, decisions, placement, guardian reference and
`TestAdmissionDecideRoleComposition`), `test_business_authorization.py`,
`tests/api/identity/test_identity_endpoints.py`,
`test_seed_super_admin_enumeration.py`,
`tests/infrastructure/identity/test_seed_identity_roles.py`
(`TestAdmissionDecideOwnerDecision`),
`tests/application/admission/test_admission_application.py`,
`tests/domains/admission/test_admission_domain.py`,
`tests/infrastructure/admission/test_admission_repository.py`;
`frontend/src/screens/Admission.test.tsx`, `screens/IdentityAdmin.test.tsx`,
`screens/ReceptionToday.test.tsx`

Two frontend specs were repaired in this window because the full suite caught
what the focused run had hidden:

- **`components/StatusBadge.test.tsx`** — its guard still encoded the ACT-17
  field-8 deferral that GOV-01 discharged, so it failed with
  `unexpected status label key: WAITING`. The five newly-controllable states were
  promoted into `SHIPPED_TOKENS`, a `ADMISSION_TOKENS` completeness assertion was
  added (every §19.3 state must be labelled), and the forbidden list was re-aimed
  at genuinely unshipped or invented tokens (`OVERPAID`, `OVERDUE`, `EXPIRED`,
  `ON_HOLD`, `WAITLISTED`, `REOPENED`, `REQUEUED`). The rule did not change; what
  changed is which capabilities exist.
- **`screens/AdmissionGuardianReference.test.tsx`** — its OD-8 vocabulary scan
  used `/family/i`, which matched the legitimate operational string *"Marks the
  family as waiting for a call"*. The bare noun was narrowed to its billing
  senses while every money word stayed absolute (see §10).

### 22.3 Pre-existing dirty work — inspected, preserved, untouched

Books / ADR-044 phase 2 (`app/api/v1/books.py`, `domains/program/entities/books.py`,
`persistence/program/books_*`, the `governance/EDUNOVA_ADR_044_*` documents and the
Book* frontend screens), academic content (`domains/academic_content/`,
`persistence/academic_content/`, the MAS seeds and reports), the identifier system
(`application/identifier/`, `persistence/identifier/`,
`m8d3e5f7a9b1_identifier_system.py`), teacher assignment
(`domains/teacher_assignment/`, `api/v1/teacher_assignments.py`,
`q1b2c3d4e5f6_teacher_assignment.py`, `TeacherAssignment.act28.test.tsx`),
attendance bulk, student accounts / finance read models, `Schedule.tsx`,
`EnrollmentsList.tsx`, `RegistrationWizard.tsx`, the two UX blueprints, and the
`.mimosa/` scratch directories. **`RegistrationWizard.tsx` in particular was left
byte-identical** — see §16.

---

## 23. Capability matrix

| Capability | Backend | API | Frontend | DB | RBAC | Tests | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Inquiry / preliminary registration (free) | ✅ | ✅ | ✅ | ✅ | `admission.create` | ✅ | COMPLETE |
| Nine-state pipeline (§19.3) | ✅ | ✅ | ✅ | ✅ | split per §19.7 | ✅ | COMPLETE |
| Transition matrix enforcement (§19.4) | ✅ | ✅ | ✅ | n/a | n/a | ✅ | COMPLETE |
| Append-only status history (ACT-17) | ✅ | ✅ | ✅ | ✅ | `admission.view` | ✅ | COMPLETE |
| Contact attempts (ACT-18) | ✅ | ✅ | ✅ | ✅ | `admission.create` / `.view` | ✅ | COMPLETE |
| Follow-up date + queue (ACT-19) | ✅ | ✅ | ✅ | ✅ | `admission.create` / `.view` | ✅ | COMPLETE |
| Guardian identity (ACT-26) | ✅ | ✅ | ✅ | ✅ | `students.*` | ✅ | COMPLETE |
| Guardian → 1..N students | ✅ | ✅ | ✅ | ✅ | `students.*` | ✅ | COMPLETE |
| Guardian reuse at intake (ACT-27) | ✅ | ✅ | ✅ | ✅ | no new code | ✅ | COMPLETE |
| Arabic identity (admission + student) | ✅ | ✅ | ✅ | ✅ | n/a | ✅ | COMPLETE |
| Program placement flag (ACT-23) | ✅ | ✅ | ✅ | ✅ | `programs.*` | ✅ | COMPLETE |
| Placement test + result (ACT-24) | ✅ | ✅ | ✅ | ✅ | `admission.create` / `.view` | ✅ | COMPLETE |
| Placement gate on confirm (BR-005) | ✅ | ✅ | ✅ | ✅ | precondition, no code | ✅ | COMPLETE |
| Management decision record (ACT-21) | ✅ | ✅ | ✅ | ✅ | **`admission.decide`** | ✅ | COMPLETE |
| Placement level override | ✅ | ✅ | ✅ | ✅ | **`admission.decide`** | ✅ | COMPLETE |
| Coordinator surface (ACT-22) | ✅ | ✅ | ✅ | ✅ | `admission.view` + gates | ✅ | COMPLETE |
| Admission → Enrollment handoff | ✅ | ✅ | ✅ | ✅ | `admission.enroll` | ✅ | COMPLETE |
| Cancellation | ✅ | ✅ | ✅ | ✅ | `admission.cancel` | ✅ | COMPLETE |
| `admission.decide` grant / revoke by role | ✅ | ✅ | ✅ | ✅ | `super_admin` | ✅ | COMPLETE |
| No Finance during preliminary registration | ✅ | ✅ | ✅ | ✅ | n/a | ✅ | COMPLETE (verified by table reads) |
| No automatic Group creation | ✅ | ✅ | ✅ | ✅ | n/a | ✅ | COMPLETE (verified by table reads) |
| No automatic Teacher assignment | ✅ | ✅ | ✅ | ✅ | n/a | ✅ | COMPLETE (verified by table reads) |
| Tenant isolation across the journey | ✅ | ✅ | ✅ | ✅ | session-derived | ✅ | COMPLETE |
| Demand aggregation / group recommendation (ACT-20) | ⛔ | ⛔ | ⛔ | ⛔ | ⛔ | ⛔ | BLOCKED — no authorized threshold |
| Registration wizard payment classification (CR-13 / GD-8) | ⛔ | ⛔ | ⛔ | ⛔ | ⛔ | ⛔ | BLOCKED — governance conflict open |
| Baseline `Receptionist` role (GD-5 / GOV-08) | ⛔ | n/a | n/a | ⛔ | grantable today | ⛔ | BLOCKED — owner decision required |

---

## 24. Repository safety state

Verified at the start and at the end of the work. Nothing was staged, committed,
reset, cleaned, stashed or checked out.

| Check | Value |
| --- | --- |
| `git rev-parse --abbrev-ref HEAD` | `feat/frontend-ux-01` |
| `git log -1` | `b506d9d feat(frontend): add UX-03 reception workspace` (unchanged) |
| `git status --short` | 464 entries — 173 tracked modifications/deletions, 291 untracked (290 pre-existing + this report) |
| `git diff --name-only` | 173 files, all working-tree only |
| `git diff --cached --name-only` | **empty** |
| `alembic heads` | `b8c9d0e1f2a3 (head)` |
| `alembic current` | `b8c9d0e1f2a3 (head)` |

---

## ADMISSION V2 IMPLEMENTATION = PARTIAL

Partial for one reason only: two governance-blocked items (ACT-20 and
CR-13/GD-8) plus the owner-gated baseline Receptionist role are deliberately not
implemented. Every capability the governance released is complete and verified.

| Sub-line | Status |
| --- | --- |
| Guardian 1..N | COMPLETE |
| Placement | COMPLETE |
| Contact History | COMPLETE |
| Follow-up | COMPLETE |
| Management Decision | COMPLETE |
| Enrollment Handoff | COMPLETE |
| `admission.decide` — School Admin default | COMPLETE |
| `admission.decide` — configurable for other roles | COMPLETE |
| Teacher default (does **not** hold it) | COMPLETE — enforced, and re-enforced by seed pruning |
| Backend | COMPLETE |
| Frontend | COMPLETE |
| API | COMPLETE |
| DB | COMPLETE — verified against live PostgreSQL, identity tables empty (see §8) |
| Migrations | COMPLETE — none recreated; single head `b8c9d0e1f2a3` |
| Tests | COMPLETE — 20/20 mandated items; 1134 focused, 4299 passed / 4 skipped full backend, 463 frontend |
| Typecheck | COMPLETE — `tsc -b --noEmit` exit 0 |
| Lint | PARTIAL — backend ruff clean on new file; **frontend lint unavailable** (eslint not installed, §21.5) |

**STAGED = NONE**
**COMMIT = NONE**
**STOP AFTER VERIFICATION.**

