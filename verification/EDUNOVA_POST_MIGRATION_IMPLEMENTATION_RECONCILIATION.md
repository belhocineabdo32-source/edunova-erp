# EduNova — Post-Migration Implementation Reconciliation

| Field | Value |
|---|---|
| **Date** | 2026-08-28 |
| **Mode** | READ-ONLY ANALYSIS. No code, database, migration, seed, Product Truth or frontend change. |
| **Trigger** | The ten pending Alembic migrations were applied and verified on 2026-08-28 — see `verification/EDUNOVA_POSTGRES_MIGRATION_VERIFICATION.md`. |
| **Sources of truth** | `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` · `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` |
| **Database inspected** | LOCAL DEVELOPMENT PostgreSQL (`edunova`, port 5433). Read-only queries only. |
| **Alembic state** | single head `b8c9d0e1f2a3` = `alembic_version` = `heads`. Pending 0. |
| **Git HEAD** | `b506d9d` *feat(frontend): add UX-03 reception workspace* |

## Question this document answers

The migrations landed. That is a **database** fact. This document asks the
separate question the migration report deliberately did not: **for each
capability the ten migrations unlocked, does the capability actually exist as a
thing a human being can do?**

A capability is assessed across five layers — DATABASE, BACKEND DOMAIN, API,
FRONTEND, TESTS — and the overall status is **not** the best layer or the
average layer. A capability whose table, entity, repository, endpoint and screen
all exist is still not available if no role holds the permission that gates the
endpoint. That case is real here, and it is the principal finding.

Status tokens are restricted to `EXACT / PARTIAL / MISSING / WRONG_MODEL /
BLOCKED / UNKNOWN`. No capability is called complete because its migration
exists. No API or UI behaviour is inferred from the presence of a table.

---

## 1. What the ten migrations actually put in the database

Verified live against `information_schema` / `pg_indexes` / `pg_enum`, not
inferred from the migration scripts.

### 1.1 Eight new tables

| Table | Rows | Tenant scope | Indexes | FKs |
|---|---|---|---|---|
| `admission_request_status_history` | 0 | `tenant_id` NOT NULL | 3 | 1 → `admission_requests` |
| `admission_contact_attempts` | 0 | `tenant_id` NOT NULL | 3 | 1 → `admission_requests` |
| `admission_management_decisions` | 0 | `tenant_id` NOT NULL | 3 | 1 → `admission_requests` |
| `admission_placement_tests` | 0 | `tenant_id` NOT NULL | 2 | 1 → `admission_requests` |
| `admission_placement_results` | 0 | `tenant_id` NOT NULL | 3 | 1 → `admission_placement_tests` |
| `admission_placement_level_overrides` | 0 | `tenant_id` NOT NULL | 2 | 1 → `admission_placement_results` |
| `guardians` | 0 | `tenant_id` **and** `school_id`, both NOT NULL | 2 | 1 → `schools` |
| `student_guardians` | 0 | `tenant_id` NOT NULL | 4 | 2 → `guardians`, `students` |

**TI-1 (tenant-by-construction) holds on all eight**: every table carries its
tenant column NOT NULL from its first migration, so no row can exist unscoped.
`student_guardians` additionally carries `uq_student_guardian_pair
(tenant_id, student_id, guardian_id)` — the link is unique per tenant, and the
uniqueness is tenant-leading rather than global.

### 1.2 Five new columns on `admission_requests`

`first_name_ar` · `last_name_ar` · `enrollment_id` · `next_follow_up_date`
(type `date`) · `guardian_id`. All nullable. `guardian_id` carries an FK to
`guardians`; `enrollment_id` carries **none** (see §7 CF-6).

### 1.3 One column on `programs`

`requires_placement_test boolean NOT NULL DEFAULT false` — backfilled across 8
existing rows without a null violation.

### 1.4 Enum extension

`admissionstatus` now holds nine values, in physical `enumsortorder`:
`NEW, ENROLLED, CANCELLED, WAITING, CONTACT_SCHEDULED, CONTACTED, DEFERRED,
CONFIRMED, DECLINED`. The six added by ACT-17 sort after the three originals
because PostgreSQL appends; this is a physical-ordering artefact and no code
reads enum ordinality.

**The database layer is complete and correct for every capability below.** Every
gap in this document is above the database.

---

## 2. Capability reconciliation

| Capability | DB | Backend | API | Frontend | Tests | Product Truth | Status |
|---|---|---|---|---|---|---|---|
| 1 Admission Arabic identity | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| 2 Admission → Enrollment traceability | PARTIAL | EXACT | EXACT | EXACT | PARTIAL | EXACT | **PARTIAL** |
| 3 Admission status history | EXACT | EXACT | EXACT | MISSING | PARTIAL | EXACT | **PARTIAL** |
| 4 Contact attempts | EXACT | EXACT | EXACT | MISSING | PARTIAL | EXACT | **PARTIAL** |
| 5 Follow-up | EXACT | EXACT | EXACT | PARTIAL | PARTIAL | EXACT | **PARTIAL** |
| 6 Management decisions | EXACT | EXACT | EXACT | EXACT | PARTIAL | EXACT | **BLOCKED** |
| 7 Program placement requirement | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| 8 Placement test | EXACT | EXACT | EXACT | EXACT | PARTIAL | EXACT | **EXACT** |
| 9 Placement result | EXACT | EXACT | EXACT | EXACT | PARTIAL | EXACT | **EXACT** |
| 10 Management level override | EXACT | EXACT | EXACT | EXACT | PARTIAL | EXACT | **BLOCKED** |
| 11 Guardian identity | EXACT | EXACT | EXACT | PARTIAL | PARTIAL | EXACT | **PARTIAL** |
| 12 Guardian → 1..N Students | EXACT | EXACT | EXACT | PARTIAL | PARTIAL | EXACT | **PARTIAL** |
| 13 Admission → Guardian | EXACT | EXACT | EXACT | EXACT | EXACT | EXACT | **EXACT** |
| 14 Admission V2 workflow | EXACT | EXACT | EXACT | PARTIAL | PARTIAL | EXACT | **BLOCKED** |
| 15 Enrollment handoff | PARTIAL | EXACT | EXACT | EXACT | PARTIAL | EXACT | **BLOCKED** |

**How to read the four BLOCKED rows.** In 6, 10, 14 and 15 no layer is broken.
Every cell is EXACT or PARTIAL and the code is the code the acts specified. They
are BLOCKED because the permission code that gates them — `admission.decide` —
is **granted to no role in the database** (§7 CF-1). The blockage is a
role-composition decision GD-5 owns, not a defect in any of the five layers, and
it is not resolvable here.

**Why no cell says `WRONG_MODEL`.** Every capability is implemented in the
context its governing amendment assigns it: guardian identity in the Students BC
(ADR-037 §18), placement in Admission with the one flag on `programs`
(ADR-033 §20), the recommended level *recorded* rather than derived (§20.6), the
placement gate as a guard on the existing `Confirm` rather than a new state
(§20.7). No capability was found modelled in the wrong bounded context.

**Why `Tests` is PARTIAL on eleven rows.** Not because tests are absent — they
are numerous and specific — but because of the dialect and permission substitutions
described in §7 CF-3 and CF-4.

---

## 3. Per-capability evidence

### 1 — Admission Arabic identity · EXACT

`admission_requests.first_name_ar` / `last_name_ar`, nullable. Captured in
[AdmissionForm.tsx:122](frontend/src/screens/AdmissionForm.tsx:122) with
`dir="rtl" lang="ar"`, `maxLength` 100, blank → `null`; rendered as a pair in
[AdmissionDetail.tsx:309](frontend/src/screens/AdmissionDetail.tsx:309). **P-07
is honoured by construction**: the Arabic fields hold independent state, no
cross-field effect, no "derive" control — nothing auto-translates. Latin stays
required, Arabic optional. Tested in `Admission.test.tsx`.

**Provenance note.** These two columns were added by revision `d4e5f6a7b8c9`,
which predates this delta. The capability is listed because it is a named
capability, not because a migration in this batch created it.

### 2 — Admission → Enrollment traceability · PARTIAL

`enrollment_id` exists and is populated by the ENROLLED transition. The forward
link renders at
[AdmissionDetail.tsx:356](frontend/src/screens/AdmissionDetail.tsx:356), and a
request with no `enrollment_id` shows **no dead link**. The enrollment's label
degrades gracefully without `enrollments.view` rather than withholding
navigation — [AdmissionDetail.tsx:88](frontend/src/screens/AdmissionDetail.tsx:88).

`DB = PARTIAL` for one reason: **there is no foreign key on `enrollment_id`**,
while `guardian_id` — a cross-bounded-context reference of exactly the same
shape, added in the same batch — *does* carry one to `guardians`. Traceability
is enforced by application code only. See §7 CF-6.

### 3 — Admission status history · PARTIAL

`admission_request_status_history` is append-only, tenant-scoped, FK'd to the
request. Entity, event, repository interface, mapper and SQLAlchemy repository
all present. `GET /admission-requests/{id}/status-history` is live at
[admission.py:1069](backend/app/api/v1/admission.py:1069) under `admission.view`.

`Frontend = MISSING`. `status-history` appears **nowhere** in `frontend/src` —
not in `api/client.ts`, not on any screen. Every status transition is being
recorded permanently and no user can read it. This is a *recorded deferral*
("the pipeline UI that ACT-17 field 8 deferred",
[client.ts:386](frontend/src/api/client.ts:386)), not an accident.

### 4 — Contact attempts · PARTIAL

Table, entity, repository and three endpoints exist:
`POST .../schedule-contact` ([admission.py:1128](backend/app/api/v1/admission.py:1128)),
`POST .../record-contact` (:1169) and `GET .../contact-attempts` (:1209).

`Frontend = MISSING`, and deliberately so:
[AdmissionDetail.tsx:42](frontend/src/screens/AdmissionDetail.tsx:42) states the
screen "does NOT add a follow-up date input, a status dropdown, a contact-attempt
form", and `Admission.test.tsx:458` asserts the absence rather than promising it.
The reception workflow that these three endpoints exist to serve cannot be
performed through any UI.

### 5 — Follow-up · PARTIAL (the read half works; the write half has no UI)

This is the one pipeline capability with a **functional user-facing read path**,
and my earlier working note that it was unwired was wrong.
[ReceptionToday.tsx:87](frontend/src/screens/ReceptionToday.tsx:87) calls
`GET /api/v1/admission-requests/follow-ups?due_on=<local date>` through the
generic `api.get` rather than a named `client.ts` wrapper — which is why a search
of `client.ts` alone misses it. The date is built from **local** parts, never
`toISOString()`, because near midnight UTC would ask for the wrong business day
(ADR-033 §19.5 refuses to guess the school timezone). Covered by
`ReceptionToday.test.tsx`, including an assertion on the exact query string.

`Frontend = PARTIAL` because the **write** half is absent: `POST
.../queue-for-follow-up` ([admission.py:921](backend/app/api/v1/admission.py:921))
has no control on any screen. The reception cockpit can show you who to call
today; nothing in the product can put a parent on that list.

**Index observation.** `ix_admission_requests_next_follow_up_date` is on
`(next_follow_up_date)` alone. Every other index added by this batch is
tenant-leading. The query filters `tenant_id` *and* the date, so PostgreSQL must
either bitmap-AND with `ix_admission_requests_tenant_id` or filter after the
index scan. Correctness is unaffected; ACT-19's "one indexed server query" claim
is satisfied, but less selectively than the convention elsewhere in the batch.

### 6 — Management decisions · BLOCKED (all five layers present)

`admission_management_decisions` is append-only. `POST` and `GET
/admission-requests/{id}/management-decisions`
([admission.py:1260](backend/app/api/v1/admission.py:1260), :1325) are live.
The UI **is** wired — [client.ts:430](frontend/src/api/client.ts:430) and :439,
with `recordDecision` at
[AdmissionDetail.tsx:283](frontend/src/screens/AdmissionDetail.tsx:283) showing
the notice *"Decision recorded — nothing was executed"*, which is precisely
§19.5's read-model semantics rather than an executor. Tested at
`Admission.test.tsx:515`.

Status is BLOCKED solely because `POST` requires `admission.decide`, held by no
role. See §7 CF-1.

### 7 — Program placement requirement · EXACT (fully end-to-end)

The only capability in this batch that is complete at every layer *and*
reachable by a real role. `programs.requires_placement_test` is a plain boolean
on the same footing as `is_active`; it flows through
[app/schemas/program.py:23](backend/app/schemas/program.py:23), the create and
update bodies at [programs.py:90](backend/app/api/v1/programs.py:90) and :199,
and a checkbox at
[ProgramForm.tsx:131](frontend/src/screens/ProgramForm.tsx:131). Gated by the
pre-existing `programs.*` codes — §20.9's "zero new codes" holds. Tested in
`AcademicConfigUX.test.tsx`, which asserts not only that the flag round-trips
but that it is *the only* placement key in the request body
(`AcademicConfigUX.test.tsx:307`) — i.e. no `PlacementPolicy` object was
smuggled in, as §20.8 forbids.

Nothing in the Program BC reads the flag. The gate is Admission's own guard
(capability 14), which is where §20.7 puts it.

### 8 / 9 — Placement test and placement result · EXACT

`admission_placement_tests` carries a native `placementteststatus` enum (verified
`USER-DEFINED`, `udt_name = placementteststatus`; the `VARCHAR(9)` a SQLAlchemy
inspector prints is generic-dialect rendering of a reflected `sa.Enum`, not what
is in the database). `admission_placement_results` is 1:1 behind the test.

Four endpoints: `POST`/`GET /admission-requests/{id}/placement-tests`
([admission.py:1387](backend/app/api/v1/admission.py:1387), :1438) and
`POST`/`GET /placement-tests/{id}/result` (:1470, :1526). Scheduling and
recording ride on `admission.create`, reads on `admission.view` — both held by
`School Admin`, so **these two capabilities are actually usable today**.

[PlacementPanel.tsx](frontend/src/components/PlacementPanel.tsx) provides the
schedule form, the result form and the result display. P-06 is honoured: a level
is shown as `code · name` resolved through `levels`, and where `levels.view` is
absent the cell reads `— name requires levels.view` rather than printing a UUID
([PlacementPanel.tsx:60-66](frontend/src/components/PlacementPanel.tsx:60)).
**No UUID is used as a primary label anywhere in the new surfaces** — audited
across `PlacementPanel`, `GuardiansTab` and `AdmissionDetail`.

§20.6 holds end to end: `recommended_level_id` is picked by a human from a
`<select>` ([PlacementPanel.tsx:262](frontend/src/components/PlacementPanel.tsx:262))
and `raw_outcome` is free text. Nothing derives a level from a score.
`Admission.test.tsx:673-760` asserts the exact request bodies.

`Tests = PARTIAL` for the dialect reason in §7 CF-3 only.

### 10 — Management level override · BLOCKED

`admission_placement_level_overrides` is append-only behind the result;
`POST`/`GET /placement-results/{id}/level-overrides`
([admission.py:1562](backend/app/api/v1/admission.py:1562), :1619) exist. The
override control is present and correctly gated —
[PlacementPanel.tsx:45](frontend/src/components/PlacementPanel.tsx:45)
`canOverride = permissions.includes('admission.decide')`.

`Admission.test.tsx:809` asserts the POST body carries **none** of
`recommended_level_id`, `previous_level_id`, `decided_at`, `decided_by`,
`overrides_override_id`, `enroll`, `apply`, `group_id`, `version` — the override
records a decision and executes nothing.

BLOCKED for the CF-1 reason: because no role holds `admission.decide`, the
override control is hidden for **every principal that exists**, and the
endpoint returns 403 to all of them except a `super_admin`.

### 11 — Guardian identity · PARTIAL

`guardians` carries `tenant_id` and `school_id` both NOT NULL, plus
`full_name`, optional `full_name_ar`, optional `phone`, `version` for optimistic
concurrency. Four endpoints in the **Students** BC, exactly as ADR-037 §18
requires: `POST /guardians` (`students.create`), `GET /guardians?q=`
([students.py:514](backend/app/api/v1/students.py:514), `students.view`),
`GET /guardians/{id}` (:535) and `PUT /guardians/{id}` (:553, `students.update`).
`_probe_guardian_owned` ([students.py:315](backend/app/api/v1/students.py:315))
returns 403 cross-tenant and 404 for missing — tenant isolation is enforced, and
the two error codes are distinguished so ownership is not leaked by status.

**There is no `guardians.*` permission family and no `DELETE /guardians/{id}`.**
Both absences are correct: §18.8 forbids the code family, §18.10 item 2 retains
an unlinked guardian. Zero permission codes were added by ACT-26 or ACT-27.

`Frontend = PARTIAL`. Guardians are reachable **only** from a student or an
admission — via `GuardianPicker` and the Student 360 Guardians tab. There is no
`/guardians` route in [App.tsx:134](frontend/src/App.tsx:134) and no guardian
directory screen, so `GET /guardians?q=` has no standalone consumer and a
guardian cannot be found, viewed or edited except through a child.

**Search-index observation.** `guardians` has one non-primary index,
`(tenant_id, phone)`. `GuardianRepository.search` ILIKEs `full_name`,
`full_name_ar` *and* `phone`
([guardian_repository.py:112](backend/app/infrastructure/persistence/student/guardian_repository.py:112)).
A leading-wildcard ILIKE cannot use a b-tree, so the name search is a scan
within tenant. Correct, and fine at zero rows; it is the shape that degrades
first as guardians accumulate.

### 12 — Guardian → 1..N Students · PARTIAL

`student_guardians` is the association, with `uq_student_guardian_pair` and
directional indexes both ways (`tenant_id, student_id` and
`tenant_id, guardian_id`) — the 1..N relation is queryable from either end and
both directions are indexed. Four endpoints:
`GET /guardians/{id}/students`, `GET /students/{id}/guardians`,
`POST /students/{id}/guardians` and `DELETE /students/{id}/guardians/{gid}`
([students.py:586](backend/app/api/v1/students.py:586)–:718).

[GuardiansTab.tsx](frontend/src/screens/student360/GuardiansTab.tsx) links and
unlinks, and renders the guardian's *other* students as links
(:227). The action is **Unlink**, never Delete, and there is no guardian-delete
affordance at any layer — §18.10 holds. The list has **no primary guardian**,
because §18.10 item 4 leaves primacy undecided and the UI does not invent it.

`Frontend = PARTIAL` for the same reason as capability 11: the relation is only
navigable **student → guardian → student**. There is no entry point from a
guardian, so a receptionist holding a phone number cannot start from the parent.

### 13 — Admission → Guardian · EXACT

`admission_requests.guardian_id`, nullable, **with** an FK to `guardians`. The
request stores an id and nothing else (§18.6); the name is fetched from the owning
context for display and never denormalised
([AdmissionDetail.tsx:194](frontend/src/screens/AdmissionDetail.tsx:194)).
Resolving it rides on `students.view` (:84) because it is a Students read — no
new code. `GuardianPicker` on the form, `AdmissionGuardianReference.test.tsx` and
`GuardianPicker.test.tsx` on the tests. Reachable by `School Admin` today.

The legacy `guardian_name` / `guardian_phone` free-text columns remain on
`admission_requests` alongside `guardian_id`. Both shapes coexist; §18.6 does not
require the old pair to be dropped, and nothing was dropped.

### 14 — Admission V2 workflow · BLOCKED

All nine states exist in `admissionstatus`. All transitions exist server-side:
`queue-for-follow-up` (:921), `confirm` (:951), `defer` (:1011), `decline`
(:1040), `cancel` (:759), `enroll` (:790). **ACT-25's placement gate is
implemented as §20.7 specifies** — a precondition inside
`ConfirmAdmissionRequestHandler`, given *reader* repositories only so that
"a gate that could write a placement record could satisfy itself" is structurally
impossible ([admission.py:993](backend/app/api/v1/admission.py:993)). It refuses
with **422** naming what is missing, adds no path, no status label and no
permission code, and leaves §19.4's matrix untouched.

`Frontend = PARTIAL`, and the frontend is *honest* about it rather than broken.
[ui.tsx:32](frontend/src/components/ui.tsx:32) `STATUS_LABELS` carries only
`NEW`, `CONFIRMED`, `ENROLLED`, `CANCELLED` for admission and deliberately omits
`WAITING`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED`, `DECLINED`, on the stated
principle that **"a label asserts a capability"**. `Confirm` is the sole
transition exposed on the detail screen. Defer and decline have no control.

So: five of the nine states are reachable by the API and unlabelled in the UI —
and a request *can* be put into them (by a `super_admin` calling `defer`), after
which `StatusBadge` falls back to printing the raw token
([ui.tsx:111](frontend/src/components/ui.tsx:111)). The fallback is graceful, but
it is the one place where server capability and UI vocabulary can visibly diverge.

### 15 — Enrollment handoff · BLOCKED

**ACT-22's ordering is genuinely implemented**, and this is worth stating plainly
because it is the correction the act existed to make. `POST
/admission-requests/{id}/enroll`
([admission.py:790](backend/app/api/v1/admission.py:790)) is dual-path: omit
`enrollment_id` and Admission *requests* the enrollment, which the Enrollment BC
creates through its own ratified surface behind `EnrollmentIntakePort`
(`EnrollmentBcIntakeAdapter`); supply it and the pre-ACT-22 intake runs unchanged,
so existing callers keep working. Admission still writes no `enrollments` row
itself.

The two-permission split is exactly right: `admission.enroll` gates the route
because every shape of it ends an admission, and the *request* path additionally
requires `enrollments.create` via `_require_enrollment_creation` (:596), because
asking another BC to write is that BC's authority to grant. The confirm-existing
path creates nothing and still needs only `admission.enroll` — the shipped
contract is not silently widened.

`DB = PARTIAL` for the missing FK (§7 CF-6). Overall **BLOCKED** for a reason
entirely outside this capability: §19.4 narrowed the source state to `CONFIRMED`,
and reaching `CONFIRMED` requires `admission.decide`. See §5 and §7 CF-1.

---

## 4. Classification A–H

**A — DB only (table exists, nothing above it).** **NONE.** Every one of the
eight new tables has an entity, a repository, a mapper and at least one endpoint.
There is no orphaned table in this batch.

**B — Backend only (domain exists, no API).** **NONE.** Every new entity is
reachable through at least one route. Verified by enumerating all 24 admission
routes and all 8 guardian routes against the domain inventory.

**C — API only (endpoint exists, no UI).** **Eight endpoints.**

| Endpoint | Method | Permission | UI consumer |
|---|---|---|---|
| `/admission-requests/{id}/status-history` | GET | `admission.view` | none |
| `/admission-requests/{id}/contact-attempts` | GET | `admission.view` | none |
| `/admission-requests/{id}/schedule-contact` | POST | `admission.create` | none |
| `/admission-requests/{id}/record-contact` | POST | `admission.create` | none |
| `/admission-requests/{id}/queue-for-follow-up` | POST | `admission.create` | none |
| `/admission-requests/{id}/defer` | POST | `admission.decide` | none |
| `/admission-requests/{id}/decline` | POST | `admission.decide` | none |
| `/guardians` (search) | GET | `students.view` | none¹ |

¹ `GuardianPicker` calls guardian search; there is no standalone directory screen,
so the endpoint has a consumer but no route of its own.

**D — Frontend only (UI with no backend).** **NONE.** No screen calls a route
that does not exist. This is a real negative finding, not an untested one: every
`api.get`/`api.post` path in the new surfaces was matched against the router.

**E — Fully end-to-end and reachable by a real role.** **Five capabilities:**
1 (Arabic identity), 7 (program placement flag), 8 (placement test),
9 (placement result), 13 (admission → guardian). Plus the **read** half of
5 (follow-up queue on Reception Today) and the traceability display of 2.

**F — Broken handoffs.** **One, and it is decisive:**
`CONFIRMED → enroll`. Not broken in code — broken in authorization. §19.4 makes
`CONFIRMED` the sole legal source state for the enrollment request, `Confirm`
requires `admission.decide`, and no role holds it. Every other edge of the
pipeline is either functional or absent-by-design; this one edge is present at
every layer and unreachable, and it is the edge the whole pipeline exists to cross.

**G — Orphaned tables or endpoints.** **No orphaned tables.** Seven orphaned
*endpoints* — the C list minus `/guardians` search, which has a consumer.

**H — UI that cannot use the new DB capabilities.** **Three surfaces:**
1. [AdmissionDetail.tsx](frontend/src/screens/AdmissionDetail.tsx) — exposes
   `Confirm` and the decision record, both `admission.decide`-gated, so for every
   role that exists the buttons are hidden and the screen is read-mostly.
2. [PlacementPanel.tsx](frontend/src/components/PlacementPanel.tsx) — can schedule
   and record (usable), cannot override (hidden for all roles).
3. [GuardiansTab.tsx](frontend/src/screens/student360/GuardiansTab.tsx) plus the
   missing `/guardians` route — the guardian table supports guardian-first
   navigation and no UI offers it.

Additionally, `STATUS_LABELS` cannot name five of the nine states the database
now accepts — a deliberate refusal to assert a capability, recorded here because
it is a real gap between DB and UI vocabulary even though it is the correct choice.

---

## 5. Dependency graph — which edge is functional

```
                        [1] EXACT              [2] EXACT
  ┌───────────┐  guardian_id + FK   ┌──────────┐  student_guardians   ┌──────────┐
  │ ADMISSION │────────────────────>│ GUARDIAN │─────────────────────>│ STUDENTS │
  │  REQUEST  │   GuardianPicker    │ (Students│   GuardiansTab       │  (1..N)  │
  └─────┬─────┘   students.view ✔   │    BC)   │   students.update ✔  └──────────┘
        │                           └──────────┘
        │ [3] EXACT   POST/GET .../placement-tests · admission.create ✔
        v
  ┌───────────┐  [4] EXACT   ┌──────────┐  [5] EXACT   ┌────────────────┐
  │ PLACEMENT │─────────────>│ PLACEMENT│─────────────>│ LEVEL OVERRIDE │
  │   TEST    │  .../result  │  RESULT  │ level-       │  (append-only) │
  └───────────┘  admission.  └────┬─────┘ overrides    └────────────────┘
                 create ✔         │       [5] BLOCKED — admission.decide ✘
                                  │
        ┌─────────────────────────┘
        │ [6] BLOCKED (severed)   recommendation = read model (§19.5),
        v                          NOT a stored producer — ACT-20 unbuilt
  ┌──────────────┐  [7] BLOCKED   ┌───────────────┐
  │ RECOMMENDA-  │  ~~~~~~~~~~~~> │  MANAGEMENT   │  POST .../management-decisions
  │ TION (n/a)   │  dependency    │   DECISION    │  admission.decide ✘
  └──────────────┘  SEVERED §19.5 └───────┬───────┘  records; executes nothing
                                          │
                    [8] BLOCKED  Confirm: NEW/WAITING/CONTACTED -> CONFIRMED
                                 admission.decide ✘  + ACT-25 placement gate (422)
                                          v
                                  ┌───────────────┐
                                  │   CONFIRMED   │  <-- THE SEVERED EDGE
                                  └───────┬───────┘
                    [9] EXACT-in-code, UNREACHABLE-in-practice
                        POST .../enroll · admission.enroll ✔
                        + enrollments.create ✔ (request path)
                                          v
                                  ┌───────────────┐  [10] EXACT
                                  │  ENROLLMENT   │─────────────> enrollment_id
                                  │  (Enrollment  │  no FK (CF-6)  on the request
                                  │      BC)      │
                                  └───────────────┘
```

### Edge status table

| # | Edge | Layers present | Functional today? | Blocker |
|---|---|---|---|---|
| 1 | Admission → Guardian | all five | **YES** | — |
| 2 | Guardian → 1..N Students | all five | **YES** (student-first only) | no `/guardians` route |
| 3 | Admission → Placement test | all five | **YES** | — |
| 4 | Placement test → Placement result | all five | **YES** | — |
| 5 | Placement result → Level override | all five | **NO** | `admission.decide` unassigned |
| 6 | Placement result → Recommendation | n/a | **N/A** | §19.5 severed it — recommendation is a read model, ACT-20 blocked on a threshold spec |
| 7 | Recommendation → Management decision | dependency severed | **NO** | `admission.decide` unassigned (not the severed dependency) |
| 8 | Management decision → Confirm → CONFIRMED | all five | **NO** | `admission.decide` unassigned |
| 9 | CONFIRMED → Enrollment request | all five | **NO** — unreachable upstream | edge 8 |
| 10 | Enrollment → `enrollment_id` traceability | four of five | **YES** once reached | no DB FK |

**Reading of the graph.** The chain has ten edges. Six are functional. The four
that are not fail at **one single cause** — an unassigned permission code — and
they are consecutive: 5, 7, 8, 9. The pipeline is not half-built; it is fully
built and gated shut at one lock, and edge 8 is the lock. Edge 6 is the only
edge that is genuinely absent, and it is *deliberately* absent: §19.5 makes the
recommendation a read model, which is why ACT-21 no longer waits on ACT-20.

---

## 6. Comparison with the Master Implementation Plan

The plan's IMPLEMENTATION ORDER has 42 items. Its two appended post-act
correction blocks (2026-08-27 for ACT-15, 2026-08-28 for ACT-13) are the current
record, and they state something this reconciliation confirms independently:
**the ready set is exhausted.**

### 6.1 Already implemented — code confirms the plan

Order items **1–14, 16 and 27–37** have landed. For the eleven items in
**27–37** — the Phase 6/7/8 acts, i.e. everything this migration batch serves —
I verified implementation directly rather than trusting the status column:

| Item | Act | Verified by |
|---|---|---|
| 27 | ACT-17 pipeline states + history | table + 6 enum values + endpoint + `EDUNOVA_V3_ACT_17_VERIFICATION_REPORT.md` |
| 28 | ACT-18 contact attempts | table + 3 endpoints + ACT-18 report |
| 29 | ACT-19 follow-up + reception queue | column + index + 2 endpoints + `ReceptionToday.tsx` + ACT-19 report |
| 31 | ACT-21 management decision record | table + 2 endpoints + UI + ACT-21 report |
| 32 | ACT-22 enrollment handoff ordering | dual-path `enroll` + `EnrollmentIntakePort` + ACT-22 report |
| 33 | ACT-23 `requires_placement_test` | column + schema + `ProgramForm` + ACT-23 report |
| 34 | ACT-24 test / result / recommended level | 3 tables + 6 endpoints + `PlacementPanel` + ACT-24 report |
| 35 | ACT-25 placement gate on Confirm | reader-only guard in the confirm handler + ACT-25 report |
| 36 | ACT-26 guardian identity and link | 2 tables + 8 endpoints + ACT-26 report |
| 37 | ACT-27 guardian context on Admission | `guardian_id` + FK + `GuardianPicker` + ACT-27 report |
| 7 | ACT-13 surface the repaired record | `AdmissionDetail` + `Admission.test.tsx` + ACT-13 report |

### 6.2 Partially implemented

**None, in the plan's own terms.** Each of these acts met its own acceptance
criteria; the PARTIAL rows in §2 arise from work that the acts explicitly placed
*out of scope* — chiefly "the pipeline UI that ACT-17 field 8 deferred" — not
from acts left half-done. This distinction matters: §2's PARTIALs are **deferred
scope**, not incomplete execution.

### 6.3 Newly unblocked by the applied migrations

**None.** Every act these ten migrations serve had already shipped its code
before the migrations were applied — the code was waiting on the database, not
the reverse. Applying them **unblocked the runtime, not the plan**: eleven acts'
worth of code moved from "cannot execute against PostgreSQL" to "executes".

### 6.4 Still blocked, gates unchanged

| Item(s) | Act(s) | Gate |
|---|---|---|
| 20–26 | GOV-04, GOV-05, GOV-08, GOV-09, GOV-10, GOV-06, GOV-07 | owner decisions OD-4…OD-8, all withheld |
| 30 | ACT-20 demand aggregation | a demand-threshold specification absent from every source (§8.2 G-2) |
| 38 | ACT-29 billing cadence | GOV-04 |
| 39 | ACT-30 pricing producer and carrier | GOV-05 |
| 40 | ACT-31 discount audit fields | GOV-10 |
| 42 | ACT-16 realistic demo data | its own DB-write authorization, which GOV-12 §7 does not grant |
| Phase 11 | entire phase | GOV-06 + GOV-07 |

### 6.5 Incorrectly marked complete

**One documentation gap, no false completions.** No act is marked complete whose
code is absent — I checked the eleven above individually. But **ACT-14
(Student 360, order item 14) has landed in code and has no verification report**,
while every act from ACT-13 onward has one. `frontend/src/screens/student360/`
exists and `GuardiansTab` depends on it, so ACT-14 is load-bearing for
capability 12. `verification/` contains ACT-13, 15, 17, 18, 19, 21, 22, 23, 24,
25, 26, 27 — and no ACT-14. This is a record gap, not an implementation gap.

---

## NEXT EXECUTABLE ACTS

The five highest-priority items that can be implemented **safely** — meaning each
needs no withheld owner decision, invents no business rule, and resolves no
governance conflict. **None of them is implemented here.**

The single highest-*value* change in the system is not on this list, because it is
not safely implementable: granting `admission.decide` to a role is GD-5's to
decide (CF-1). It is recorded as a critical finding, not proposed as work.

### NEXT-1 — Reception pipeline UI, the non-`decide` half · scope M

**Unblocks:** capabilities 3, 4 and the write half of 5; converts three PARTIALs.
**Gate:** none. GOV-01 A1 ratified the states; all four endpoints are shipped and
sit behind `admission.view` / `admission.create`, both held by `School Admin`.

Surface `GET .../status-history` and `GET .../contact-attempts` as read-only
histories, and add controls for `POST .../schedule-contact`,
`POST .../record-contact` and `POST .../queue-for-follow-up`. `STATUS_LABELS`
then earns `WAITING`, `CONTACT_SCHEDULED` and `CONTACTED` — and only those three,
because `DEFERRED` and `DECLINED` are produced by `decide`-gated transitions that
remain unreachable, and [ui.tsx:28](frontend/src/components/ui.tsx:28)'s rule is
that a label asserts a capability. This is the largest gap in the product and the
cheapest large gap to close, because nothing below the UI needs building.

### NEXT-2 — PostgreSQL execution path for the migration and API test suites · scope M

**Unblocks:** the eleven `Tests = PARTIAL` cells. **Gate:** engineering
authorization, the same class the plan attaches to order items 12 and 13.

Every `_is_postgresql()`-gated branch in the ten migrations — the
`autocommit_block()`, `ALTER TYPE ADD VALUE`, native `CREATE TYPE`, the
`server_default` backfill — is currently executed by **no test at all** (CF-3).
Parameterise the 19 migration tests over both dialects, or add a PostgreSQL-only
subset, so the paths that actually run in production are the paths under test.

### NEXT-3 — ACT-14 verification report · scope XS, docs-only

**Unblocks:** the record gap in §6.5. **Gate:** none — Product Truth §27/§30
safe-list item 10 names documentation synchronization safe without further ruling,
and ACT-15 established the method (append a dated outcome, never rewrite in place).

ACT-14 shipped `frontend/src/screens/student360/` and is load-bearing for
capability 12, and it is the only landed act from ACT-13 onward with no report.

### NEXT-4 — Guardian directory: `/guardians` route, list and detail · scope S

**Unblocks:** the `Frontend = PARTIAL` on capabilities 11 and 12; gives
`GET /guardians?q=` its first standalone consumer. **Gate:** none. Adds **no**
permission code (§18.8 forbids a `guardians.*` family — this rides on
`students.view` / `students.update` exactly as the four shipped endpoints do), no
endpoint, no table and no business rule.

Guardian-first navigation is the receptionist's actual entry point — a parent
telephones, and today the only way to reach their record is through a child. Must
**not** add a delete affordance: §18.10 item 2 retains an unlinked guardian, and
there is deliberately no `DELETE /guardians/{id}` to call.

### NEXT-5 — Referential-integrity and index alignment migration · scope XS

**Unblocks:** the two `DB = PARTIAL` cells (capabilities 2 and 15) and the index
inconsistency in §3 capability 5. **Gate:** migration authorization.

One migration, two changes, no data movement: an FK on
`admission_requests.enrollment_id` → `enrollments` (bringing it into line with
`guardian_id`, which received one in the same batch), and replacing
`ix_admission_requests_next_follow_up_date` with a tenant-leading composite
`(tenant_id, next_follow_up_date)` to match every other index this batch added.
Both are safe at current volumes — all affected tables hold 0 or 1 rows — and the
FK direction must be checked against ADR-033 §8 first, since §8 forbids Admission
*writing* enrollments and this only constrains a reference. **If §8 is read as
forbidding the FK, this act is void** and the asymmetry with `guardian_id` should
instead be recorded as intentional. That reading is not settled here.

---

## CRITICAL FINDINGS

### CF-1 — `admission.decide` is granted to no role, so five endpoints are reachable only by a super-admin

**Severity: highest. This is the finding that governs the four BLOCKED rows in §2
and the four consecutive dead edges in §5.**

Evidence, from the live development database:

```
select count(*) from identity_role_permissions
 where permission_code = 'admission.decide';          -->  0

role composition:  super_admin 91  ·  School Admin 91  ·  Teacher 6
```

The five endpoints gated by it — `confirm` (:951), `defer` (:1011), `decline`
(:1040), `POST .../management-decisions` (:1260) and
`POST .../placement-results/{id}/level-overrides` (:1562) — therefore resolve to
403 for every principal in the system except one holding the `super_admin` role,
which passes only through the global bypass at
[policies.py:68](backend/app/domains/identity/authorization/policies.py:68):

```python
if context.is_super_admin or (self._codes <= context.permissions):
```

`is_super_admin` is derived from holding the `super_admin` role name — never from
`principal.is_system` — so there is no accidental second door. There is exactly
one door, and it is the wrong one: **`School Admin`, the intended management
operator, cannot confirm an admission.** In the UI, `canDecide` at
[AdmissionDetail.tsx:78](frontend/src/screens/AdmissionDetail.tsx:78) and
`canOverride` at
[PlacementPanel.tsx:45](frontend/src/components/PlacementPanel.tsx:45) both
evaluate false for every existing role, so the Confirm button, the decision form
and the override control are hidden rather than failing — the product looks
finished and silently offers no path forward.

**This is deliberate, and it is not a bug.**
[seed_identity_roles.py](backend/scripts/seed_identity_roles.py) places the code
alone in a dedicated constant:

```python
AUTHORIZED_UNASSIGNED_CODES: list[str] = [
    "admission.decide",
]
```

with the rationale that it *"appears in no BASELINE_ROLES spec, so this constant
creates no identity_role_permissions row… which role holds `admission.decide` is
a role-design question, and GD-5 owns baseline role composition."* ADR-033 §19.7
authorized the code; nothing authorized its assignment.

**Nothing is resolved here.** Which role should hold it is GD-5's decision, GD-5
is gated on GOV-08, and GOV-08 needs an owner ruling that OD-4…OD-8 withheld.
What this document adds is the consequence: the withheld ruling is not a
documentation gap, it is a **runtime block on the entire GOV-01 decision surface
and, through edge 8, on the admission→enrollment path itself.**

### CF-2 — API exists but UI does not, for seven endpoints

The C list in §4. Status history is written on every transition and readable by
nobody. Contact attempts have three endpoints and no form. `queue-for-follow-up`
has no control, while the queue it populates *is* displayed on Reception Today —
so the product can show an empty list it provides no way to fill.

**These are recorded deferrals, not oversights**, and the code says so at
[client.ts:386](frontend/src/api/client.ts:386) and
[AdmissionDetail.tsx:21](frontend/src/screens/AdmissionDetail.tsx:21): they belong
to "the pipeline UI that ACT-17 field 8 deferred". The absences are asserted by
test (`Admission.test.tsx:458`) rather than left to chance. Classified PARTIAL
rather than WRONG_MODEL for that reason — but seven live endpoints with no
consumer is still the second-largest gap in the system, and NEXT-1 closes most of it.

### CF-3 — the test suite gives false confidence about PostgreSQL

4270 backend tests pass. **Not one of them executes the ten migrations against
PostgreSQL.**

Two distinct substitutions, and they compound:

1. **The 19 migration tests do run Alembic** — `command.upgrade` is genuinely
   called, so this is not an Alembic bypass — but every one builds
   `sqlite:///{db_path}`, e.g.
   `test_admission_pipeline_history_migration.py:94`. Under SQLite,
   `_is_postgresql()` is false, so the `autocommit_block()`, the
   `ALTER TYPE ... ADD VALUE IF NOT EXISTS`, the native `CREATE TYPE` and the
   `server_default` backfill branches **are never entered by any test**.
   `postgresql.ENUM` compiles to `VARCHAR`, so the enum hazards vanish.
2. **The API tests bypass Alembic entirely.** `test_admission_api.py:53` and
   `test_guardians_api.py:73` each build their own `sqlite:///` engine, call
   `Base.metadata.create_all`, and then hand-create the greenfield tables from
   their table objects (`admission_placement_tests_table.create(engine)` and
   nine more) because — as the fixture comment states — those tables are not
   registered on `Base.metadata`. The schema under test is therefore constructed
   by test code, not by the migrations.

Root conftest *is* PostgreSQL (`TEST_DATABASE_URL =
postgresql+psycopg://…/edunova_test`), but it uses `Base.metadata.create_all`,
and `Base.metadata` contains no Admission table at all (ADR-033 §11) — the same
blindness that makes `alembic check` unusable here. So the suite has a PostgreSQL
path and an Admission path and **they do not intersect.**

**Consequence:** the sole evidence that these ten migrations work on PostgreSQL is
the single manual `alembic upgrade head` recorded in
`verification/EDUNOVA_POSTGRES_MIGRATION_VERIFICATION.md`. That evidence is real —
it advanced `d4e5f6a7b8c9 → b8c9d0e1f2a3`, exit 0, 69 → 77 tables, 357 → 357
protected rows — but it is one run by one operator, not a regression guard. A
future edit to any dialect-gated branch would break production and pass CI.

### CF-4 — the tests that prove the permission model also conceal CF-1

`test_admission_api.py:43` defines `ADMIN_CODES` with `"admission.decide"`
included, and mints tokens with `permission_codes=ADMIN_CODES`. The tests are
correct as *contract* tests — `test_decisions_require_admission_decide` (:961)
genuinely proves the endpoint refuses a principal without the code, and that
reception work is *not* gated by it (:980).

But because every test grants the code directly, **no test exercises the role
composition that actually ships.** There is no assertion anywhere that some
baseline role can complete the confirm→enroll path. A test that walked the golden
path using a seeded `School Admin` would fail today, and none exists. This is how
a fully-built, entirely-unreachable pipeline passes 4270 tests.

### CF-5 — no case of UI without backend, and no case of Product Truth divergence

Recorded because both were specifically looked for.

**No screen calls a route that does not exist** (§4 D). Every `api.get` / `api.post`
path in the new surfaces was matched against the router.

**No case was found of the implementation doing something Product Truth says it
should not.** The four governance-sensitive places where divergence was most
likely all hold: the recommended level is *recorded*, never derived (§20.6); the
placement gate is a guard on the existing `Confirm` with no new state, path or
code (§20.7); guardian identity lives in the Students BC with no `guardians.*`
family and no hard delete (ADR-037 §18.8/§18.10); and Arabic name fields
auto-translate nothing (P-07). ACT-23 added one column and zero codes (§20.9);
ACT-26 and ACT-27 added zero codes. The **91 canonical permission codes across 23
families** figure is unchanged by this entire batch, which is the structural
evidence that no act quietly widened its own authority.

### CF-6 — `enrollment_id` has no foreign key while `guardian_id` does

Both are cross-bounded-context references on `admission_requests`, both added in
this batch. `guardian_id` carries an FK to `guardians`; `enrollment_id` carries
none. Admission → Enrollment traceability is enforced by application code only,
so a stale or invalid `enrollment_id` is a database-legal state.

**Not classified as a defect**, because ADR-033 §8 keeps Admission from writing
`enrollments` and an FK could be read as coupling the contexts. But the two
references are shaped identically and treated differently, and one of the two
readings must be wrong. Resolving which is an architectural question this document
does not settle — NEXT-5 states the condition rather than the answer.

### CF-7 — tenant isolation and permission gating: no gaps found

Recorded as a negative finding because it was audited rather than assumed.

**Tenant isolation.** All eight new tables carry their tenant column NOT NULL from
their first migration (TI-1). Every ownership probe was located and read:
`_probe_request_owned` (:541), `_probe_placement_test_owned` (:559),
`_probe_placement_result_owned` (:579), `_require_enrollment_creation` (:596) and
`_probe_guardian_owned` ([students.py:315](backend/app/api/v1/students.py:315)).
All return **403 cross-tenant and 404 for missing**, so existence in another
tenant is not leaked through the status code. `student_guardians` uniqueness is
tenant-leading (`uq_student_guardian_pair`), not global.

**Permissions.** All 24 admission routes and all 8 guardian routes carry an
explicit `require_permission(...)`. None is unauthenticated. The one anomaly is
CF-1 — a code that exists and is granted to nobody — which is the opposite failure
from a missing gate.

### CF-8 — ACT-14 has no verification report

§6.5. `frontend/src/screens/student360/` shipped and `GuardiansTab` depends on it,
making ACT-14 load-bearing for capability 12. It is the only landed act from
ACT-13 onward without a report in `verification/`. NEXT-3.

---

## Limitations of this reconciliation

1. **Static analysis plus read-only queries only.** No endpoint was invoked, no
   UI was rendered, no login was performed. CF-1's consequence — that
   `School Admin` receives 403 from `confirm` — is derived from the grant table,
   the policy code and the dependency wiring, all read directly, but it was not
   demonstrated by an HTTP call. It is a sound inference, not an observation.
2. **Row counts are all zero.** Every new table is empty, so no behaviour that
   depends on data volume, on a populated history, or on concurrent writes could
   be assessed. The index observations in §3 are about shape, not measured plans.
3. **`alembic check` remains unusable as a drift signal** for the reasons in the
   migration report §7.1: `Base.metadata` holds 57 tables and no Admission table,
   so it proposes drops for objects that legitimately exist. Its direction —
   0 `add_table`, 0 `add_column` against 19 `remove_table` — is the only reading
   taken, and it means the database is a strict superset of `target_metadata`.
4. **Frontend behaviour is read from source and tests**, not from a running app.
   Where a screen is described as hiding a control, that is the source's
   conditional, not a rendered DOM.
5. **The plan's status columns were not trusted**, but the plan's *gates* were.
   Whether GOV-04…GOV-10 remain withheld is taken from the plan's own appended
   correction blocks, which are the current record.
6. **Governance conflicts were characterised, never resolved.** CF-1's assignment
   question, CF-6's FK reading and the ACT-20 threshold specification are all left
   exactly where their owners left them.
7. **Capability 1 predates this batch** (revision `d4e5f6a7b8c9`) and is included
   because it is a named capability, not because these migrations created it.

---

## Final state

```
$ git status --short | wc -l          ->  453   (unchanged; pre-existing working tree)
$ git diff --cached --name-only       ->  (empty)
$ git log -1 --oneline                ->  b506d9d feat(frontend): add UX-03 reception workspace
$ alembic heads / current             ->  b8c9d0e1f2a3 (single head, = alembic_version)
$ protected business row counts       ->  unchanged; no write of any kind issued
```

The one file created by this task is this report. Nothing else on disk changed:
the 453 modified paths and the `b506d9d` HEAD are identical to the snapshot taken
before the analysis began, and every database statement issued was a `SELECT`
against `information_schema`, `pg_indexes`, `pg_enum`, `pg_type` or a
`count(*)`.

```
CODE CHANGED = NO
DATABASE CHANGED = NO
MIGRATION CHANGED = NO
SEED CHANGED = NO
FRONTEND CHANGED = NO
STAGED = NONE
COMMIT = NONE
```

STOP.
