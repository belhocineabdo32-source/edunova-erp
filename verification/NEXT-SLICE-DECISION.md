# EDUNOVA — NEXT SLICE DECISION (EVIDENCE-BASED, LIMITED AUDIT)

**Date:** 2026-09-10
**Baseline consolidation:** `verification/EDUNOVA-V1-COMPLETION-AUDIT.md`
**Scope of this audit:** exactly three domains — (1) Subject / Academic Catalog, (2) Schedule / Lessons / Learning Sessions, (3) Finance AR. No other domain was inspected except where a direct dependency had to be verified.
**Method:** read the actual repository (backend routes/application/domain/infrastructure, frontend screens/routes/API client) and ran only the smallest focused frontend verification needed to confirm disputed facts. No full test suite. No code, test, migration, permission, schema or config change. No git state change.
**Rule applied throughout:** the completion-audit status labels were treated as claims to be re-verified, not as evidence.

---

## 0. Verification facts actually executed

Focused frontend run (the only test execution performed):

```
npx vitest run src/api/academicContext.test.ts src/screens/AcademicConfigUX.test.tsx \
  src/screens/Schedule.test.tsx src/screens/SessionForm.test.tsx \
  src/screens/AttendanceWorkspace.test.tsx src/screens/Finance.test.tsx
```

```
Test Files  6 passed (6)
     Tests  134 passed (134)
```

| File | Tests | Result |
|---|---|---|
| `frontend/src/api/academicContext.test.ts` | 26 | passed |
| `frontend/src/screens/AcademicConfigUX.test.tsx` | 22 | passed |
| `frontend/src/screens/Schedule.test.tsx` | 35 | passed |
| `frontend/src/screens/SessionForm.test.tsx` | 9 | passed |
| `frontend/src/screens/AttendanceWorkspace.test.tsx` | 29 | passed |
| `frontend/src/screens/Finance.test.tsx` | 13 | passed |

Backend tests were **inspected only** (file names and test symbols), not run — running the suite was explicitly out of scope. Where a backend claim is made below it is backed by source reading, not by a green run, and is labelled as such.

Frontend routes confirmed in `frontend/src/App.tsx`: `/schedule` (106), `/lessons` (126–128), `/attendance/sessions/new` (130), `/attendance/workspace` (131), `/academics/catalog` (155), `/subjects` (157–159), `/programs` (160–163), `/curricula/:id/levels` (166–168), `/levels/:id/scopes` (169–171), `/finance/accounts` (107), `/finance/contracts` (149–151), `/finance/invoices` (152–153).

---

# DOMAIN 1 — SUBJECT / ACADEMIC CATALOG

## A. Current capabilities

| Capability | Backend | API | Frontend | Permission | Tests | Status |
|---|---|---|---|---|---|---|
| Subject CRUD | `backend/app/api/v1/subjects.py` | `GET/POST /api/v1/subjects`, `GET/PUT /api/v1/subjects/{id}` | `SubjectsList.tsx`, `SubjectForm.tsx` (`/subjects`) | `subjects.view` / `subjects.create` / `subjects.update` | `backend/tests/api/business/test_subjects_api.py`, `tests/domains/subject/`, `tests/application/subject/`, `tests/infrastructure/subject/` | IMPLEMENTED |
| Program CRUD | `backend/app/api/v1/programs.py` | `GET/POST /api/v1/programs`, `GET/PUT/DELETE /api/v1/programs/{id}` | `ProgramsList.tsx`, `ProgramForm.tsx` (`/programs`) | `programs.view/create/update/delete` | `tests/api/business/test_programs_api.py`, `tests/application/program/test_program_application.py`, `tests/domains/program/test_program_domain.py` | IMPLEMENTED |
| **Program → Subject reference** (`R-2.2`) | `program_table.py`, `models/program.py`, `domains/program/entities/program.py`, `application/program/{commands,dtos,handlers}.py`, `schemas/program.py`, `api/v1/programs.py` | `subject_id` on Program body + `PUT` `exclude_unset` | `ProgramForm.tsx` Subject select | reuses `programs.create` / `programs.update`; reads with `subjects.view` | `test_programs_api.py::TestProgramSubjectReference` (13), `test_program_application.py::TestProgramSubjectReference`, `test_program_subject_reference_migration.py`, `AcademicConfigUX.test.tsx` R-2.2 block | IMPLEMENTED |
| Curriculum CRUD | `api/v1/curricula.py` | `GET/POST /api/v1/curricula`, `GET/PUT/DELETE /{id}` | `CurriculaList.tsx`, `CurriculumForm.tsx` | `curriculum.view/create/update/delete` | `tests/api/business/test_curricula_api.py`, `tests/domains/program/test_curriculum_scope_domain.py` | IMPLEMENTED |
| Level CRUD | `api/v1/levels.py` | `GET/POST /api/v1/levels`, `GET/PUT/DELETE /{id}` | `LevelsList.tsx`, `LevelForm.tsx` | `levels.view/create/update/delete` | `tests/api/business/test_levels_api.py` | IMPLEMENTED |
| Scope CRUD (units) | `api/v1/scopes.py` | `GET/POST /api/v1/scopes`, `GET/PUT/DELETE /{id}` | `ScopesList.tsx`, `ScopeForm.tsx` | `scopes.view/create/update/delete` | `tests/api/business/test_scopes_api.py` | IMPLEMENTED |
| Academic Catalog browse (Subject → Program → Level → Package) | reads only | `/subjects`, `/programs`, `/curricula`, `/levels`, `/book-packages`, `/book-products`, `/book-source-books` | `AcademicCatalog.tsx` (`/academics/catalog`) | union of read codes | (no dedicated screen test file found; behaviour asserted in `AcademicConfigUX.test.tsx`) | IMPLEMENTED |
| Group academic-chain validation | `application/group/handlers.py:97-128`, `api/v1/groups.py:355-393` | `POST/PUT /api/v1/groups` | `GroupForm.tsx` | `groups.create` / `groups.update` | `GroupsWorkspace.act30.test.tsx` | IMPLEMENTED |
| Inactive-item selector integrity | `frontend/src/api/academicContext.ts` | n/a | `ProgramForm`, `GroupForm`, `AdmissionForm`, `EnrollmentForm`, `AssessmentForm` | n/a | `academicContext.test.ts` (26) | IMPLEMENTED |
| Legacy NULL `subject_id` handling | `program.subject_id` nullable by design | n/a | `AcademicCatalog.tsx` "No subject recorded" group; `ProgramForm` "Not recorded" option | n/a | `AcademicConfigUX.test.tsx:435-556` | IMPLEMENTED |

## B. Evidence (exact)

**Program → Subject, backend.**
- Column: `backend/app/models/program.py:100` — `subject_id: Mapped[str | None] = mapped_column(...)`, nullable `VARCHAR(36)`, documented at `:62-64` as a *reference-identity anchor only*, mirroring the ratified ADR-036 R-4 contract for `enrollments.subject_id` / `groups.subject_id`.
- Aggregate: `backend/app/domains/program/entities/program.py:82-86` — `subject_id: str \| None = None`, with the explicit statement that NULL is *"a first-class value meaning 'not recorded', not a defect to be filled in by guesswork; the aggregate never derives it from `name`"*. `apply_update` (`:144-150`) treats it as a plain detail edit and permits retraction to `None`.
- Command/DTO/schema: `application/program/commands.py:27`, `dtos.py:23`, `schemas/program.py:30` and `:55`.
- Router wiring: `api/v1/programs.py:106` (response), `:221` (create command).
- **Same-tenant validation:** `application/program/handlers.py:187-202` `_ProgramReferenceValidator.validate_subject` — resolves through `LegacySubjectRepository` and rejects when `subject is None or subject.school_id != tenant_id`, message `"Subject {id} not found in tenant"`. Invoked on create at `:292` and on update at `:352-354`. Docstring at `:169-170` states the intent exactly: without it the system *"would silently accept a cross-tenant `subject_id`"*.
- **Tenant scoping of reads/writes:** `infrastructure/persistence/program/program_repository.py:47-49` `_scoped` applies `program_table.c.tenant_id`; `:66-68`, `:93-94`, `:102-103`, `:120-121` raise when a tenant is absent. Same shape in `infrastructure/persistence/subject/subject_repository.py:49-51`, `:142-143`, `:152-153`.
- **Cross-tenant access is 403, not 404:** `api/v1/programs.py:125-127` `_probe_owned` (ID-008A F4 pattern).

**Program → Subject, tests (inspected, not run).**
- `backend/tests/api/business/test_programs_api.py::TestProgramSubjectReference` — includes `test_create_defaults_the_reference_to_null` (587), `test_create_with_a_subject_reference` (596), `test_the_reference_round_trips_through_get_and_list` (610), `test_update_assigns_the_reference` (643), `test_explicit_null_retracts_the_reference` (660), `test_omitting_subject_id_leaves_the_reference_untouched` (682), `test_unknown_subject_is_rejected_on_create` (708), `..._on_update` (722), `test_cross_tenant_subject_is_rejected_on_create` (737), `..._on_update` (759), `test_two_tenants_may_reference_their_own_same_named_subject` (778), `test_a_deactivated_subject_is_still_a_valid_reference_target` (818), `test_a_deactivated_program_keeps_its_reference` (840), `test_the_reference_is_an_id_only_with_no_subject_payload_nested` (867), `test_the_reference_does_not_change_the_delete_guard` (895).
- `backend/tests/application/program/test_program_application.py::TestProgramSubjectReference` — `test_create_defaults_the_reference_to_none` (471), `test_an_unrelated_update_does_not_revalidate_a_stored_reference` (586), `test_a_subject_from_another_tenant_is_a_validation_failure` (636).
- Migration proof: `backend/tests/infrastructure/program/test_program_subject_reference_migration.py`; migration `backend/alembic/versions/t3c4d5e6f7a8_r2_program_subject_reference.py` (untracked, R-2).

**Inactive selector behaviour.**
- `frontend/src/api/academicContext.ts`: `INACTIVE_MARKER = ' (inactive)'` (39), `creatableOptions` (163) — offers `item.is_active !== false || item.id === currentValue`, i.e. a deactivated item stays offerable *only* while it is the stored value; `isRetainedInactive` (173) drives the retention notice.
- `ProgramForm.tsx:91-95` builds `subjectOptions` / `retainedInactiveSubject`; `:190-194` renders the retention message *"This subject is deactivated. It stays selected so saving the program does not retract the assignment; it is not offered to a new program."*
- `ProgramForm.tsx:124-128` — **the payload omits `subject_id` entirely when the operator lacks `subjects.view`**, precisely so a form that could not display the Subject list cannot silently retract an assignment.

**Legacy NULL `subject_id` — no backfill.**
- `subject_id` defaults to `None` in `ProgramBase` (`schemas/program.py:30`), `Program.create` (`entities/program.py:86, 102`), and the command (`commands.py:27`).
- `AcademicCatalog.tsx:144-155` groups Programs by real `subject_id` and appends an explicit unassigned group via `UNASSIGNED_SUBJECT_KEY` (`academicContext.ts:42`) / `UNASSIGNED_SUBJECT_LABEL = 'No subject recorded'` (`:45`). Programs with no Subject are shown, not dropped — the file header (`:15-30`) records that the previous hard-coded `SUBJECT_OF_PROGRAM` map silently dropped `PRG-PL1`.
- A deactivated Subject remains a legal reference target (test at `test_programs_api.py:818`); a deactivated Program keeps its reference (`:840`).
- **Confirmed: no code path backfills NULL `subject_id`.** No migration, script, or seed writes it by inference. `backend/scripts/seed_mas_academic_reference.py` and `seed_demo_data.py` are modified in the working tree but do not perform a subject backfill (they seed subjects and reference data).

**Tests actually run and green:** `academicContext.test.ts` (26) and `AcademicConfigUX.test.tsx` (22).

## C. Operational workflow

```
Subject  ──(program.subject_id, R-2.2)──►  Program
Program  ──(curriculum.program_id)────►  Curriculum
Curriculum ──(level.curriculum_id)───►  Level
Level    ──(scope.level_id)──────────►  Scope (units)
Subject / Program / Level ────────────►  Group  (groups.subject_id / program_id / level_id)
```

Operator path, verified in code: `/subjects` → `/programs` (Subject chosen in `ProgramForm`) → `/programs/:id/curricula` → `/curricula/:id/levels` → `/levels/:id/scopes`; browse at `/academics/catalog`.

**Where the operator can get stuck — assessed, and it is not a blocker.**
1. A Program whose Subject was never recorded stays "No subject recorded" and is grouped under that heading in the Catalog (`AcademicCatalog.tsx:144-155`). The operator cannot accidentally lose it, but the Catalog cannot present it under a Subject — by design, because NULL is a first-class value and the aggregate "never derives it from `name`".
2. `GroupForm.tsx:129` narrows the Program list by the chosen Subject through `programsForSubject`, whose default `unassigned` policy is `'include'` (`academicContext.ts:272-280`): **an unassigned Program remains selectable**, so a group can still be built for a legacy Program. The `'exclude'` policy exists as an option and is *not* the default — verified in source.
3. Nothing in the workflow dead-ends. No screen requires a value the data model cannot supply.

## D. Missing CURRENT functionality

**None found.** Every Subject → Program → Curriculum → Level → Scope → Group step has a backend implementation, a route, a permission, and a frontend surface; the Program→Subject reference is persisted, tenant-validated, retractable, and tested at domain, application, API, and frontend layers.

## E. Governance blockers

- **Implementation gap:** none.
- **Governance decision:** none open that is CURRENT-blocking. The one historically deferred relationship (Subject→Program) was resolved by act **R-2.2** and is now persisted and enforced; the deferral was lifted, not worked around.
- **NOT_DEFINED:** nothing in this domain that CURRENT PILOT depends on. (Placement-test **scoring**, bands, fees and level-mapping are explicitly left undecided by ADR-033 §20.6/§20.10 and are FUTURE; they are not counted as missing.)

### SUBJECT VERDICT

> **NO CURRENT IMPLEMENTATION BLOCKER**

---

# DOMAIN 2 — SCHEDULE / LESSONS / LEARNING SESSIONS

## A. Current capabilities

| Capability | Backend | API | Frontend | Permission | Tests | Status |
|---|---|---|---|---|---|---|
| Group → Schedule (group timetable) | `api/v1/lessons.py` | `GET /api/v1/lessons?group_id=` | `GroupDetail.tsx:419-440` | `teaching.view` | `GroupDetail.test.tsx` | IMPLEMENTED |
| Weekly Schedule (interim) | `api/v1/lessons.py` | `GET /api/v1/lessons?from=&to=` | `Schedule.tsx` (`/schedule`) | `teaching.view` | `Schedule.test.tsx` (35) | IMPLEMENTED |
| Lesson lifecycle | `api/v1/lessons.py:278-392` | `POST /lessons/{id}/{start,complete,cancel,postpone,reschedule}`, `PUT /lessons/{id}/teacher`, `POST /lessons/{id}/note` | `LessonView.tsx` | `teaching.update` | `test_lessons_api.py::TestLessonsLifecycle` | IMPLEMENTED |
| Group → New Session (F3) | `api/v1/attendance.py:234-263` | `POST /api/v1/sessions` | `SessionForm.tsx` (`/attendance/sessions/new?group_id=`) | `attendance.create` | `SessionForm.test.tsx` F3-2…F3-5c | IMPLEMENTED |
| Session → Attendance (atomic register) | `attendance.py:300-371`, `application/attendance/handlers.py:260-363` | `POST /api/v1/sessions/{id}/attendance` | `AttendanceWorkspace.tsx:485-520` | `attendance.record` | `test_attendance_bulk_api.py`, `AttendanceWorkspace.test.tsx` 12/13/15 | IMPLEMENTED |
| Session list (paged) | `attendance.py:208-231`, `handlers.py:379-403` | `GET /api/v1/sessions?limit=&offset=` | `AttendanceWorkspace.tsx:148` | `attendance.view` | `test_attendance_api.py::TestSessionsPagination`, `TestSessionsPaginationTenantIsolation` | IMPLEMENTED |
| Attendance read-back per enrollment | `attendance.py:374-391` | `GET /api/v1/enrollments/{id}/attendance` | `AttendanceWorkspace.tsx:334-345` | `attendance.view` | `test_attendance_api.py` | IMPLEMENTED |
| **F3** Group → Session context | — | — | `SessionForm.tsx:21-71, 105-122`; `GroupDetail.tsx:485-492` | same `attendance.create` | `SessionForm.test.tsx` F3-2…F3-5c; `AttendanceWorkspace.test.tsx` F3-6…F3-8c | IMPLEMENTED |
| **F4** Schedule/Lesson → exact session preselect | — | — | `AttendanceWorkspace.tsx:267-295`; `Schedule.tsx:332-339`; `LessonView.tsx:143-150` | same `attendance.view` | `Schedule.test.tsx` F4-S1/S2; `AttendanceWorkspace.test.tsx` F4-1…F4-5 | IMPLEMENTED |
| Recurrence / holiday / make-up / conflict / resource engine | — | — | — | — | — | FUTURE (out of CURRENT scope) |

## B. Evidence (exact)

**Group → Schedule.** `frontend/src/screens/GroupDetail.tsx:102` reads `GET /api/v1/lessons?group_id=` and renders the group's timetable at `:419-440`. `backend/app/api/v1/lessons.py:217-220` dispatches `group_id` to `ListLessonsByGroupHandler`, with `date_from`/`date_to` bounds (`:181-199`). Group-scoped read is asserted in `GroupsWorkspace.act30.test.tsx` and `GroupDetail.test.tsx:136`.

**Schedule → Lesson.** `Schedule.tsx` queries `GET /api/v1/lessons` bounded to the displayed week — `from: isoDay(days[0])`, `to: isoDay(days[6])` inclusive at both ends (`:184-188`, ACT-09/S-6). Each lesson card links to `/lessons/{id}` (`:331`). Week navigation rewrites `?week=` (`:259-269`). Filters (group / teacher / subject) narrow the *already-fetched* week client-side (`:242-250`) and are explicitly documented as never an authorization boundary.

**Lesson → Session.** **There is no lesson-id → session join anywhere, and this is deliberate.** `learning_sessions.lesson` is free text: `backend/app/domains/attendance/entities/learning_session.py` is asserted by `test_attendance_domain.py::test_lesson_is_free_text` (210), and `AttendanceWorkspace.tsx:449-452` states the boundary explicitly — *"the join ADR-032 §9 forbids is `learning_sessions.lesson`, which nothing here touches."* The handoff is therefore by **group + local date + local start time**, which is exactly what F4 implements.

**Lesson → Attendance handoff (F4 source).**
- `Schedule.tsx:332-339` and `LessonView.tsx:143-150` both build `/attendance/workspace?group_id={group}&date={lessonDay}&time={localTime(start_time)}`.
- `AttendanceWorkspace.tsx:274-283` `preselectTarget` matches on **all three** (same group, same displayed day via `sessionDay`, same displayed time via `sessionTime`) and returns a session **only when exactly one row matches** — `return matches.length === 1 ? matches[0] : null`. Docstring at `:267-273`: *"Zero matches, several matches, or missing context are all left to the operator: never a guess."*
- `:288-295` consumes the hints one-shot and writes `session_id` into the URL, deleting `date`/`time` so a later manual change is never re-fought.
- `:436-441` / `:443-458`: changing group or session clears the stale `date`/`time` hints.

**Group → New Session (F3 source).**
- `GroupDetail.tsx:485-492` renders `New Session` → `/attendance/sessions/new?group_id={group.id}`, gated on `attendance.create`.
- `SessionForm.tsx:38` reads the carried id; `:41` seeds `groupId` state from it; `:63-67` **drops** a carried group the operator is not offered, so it is never submitted unseen; `:105-122` reads the created session's `id` **and** `group_id` **from the POST response** and navigates to `/attendance/workspace?group_id=…&session_id=…` with `replace: true`.
- `AttendanceWorkspace.tsx:522-537` (F3-6/F3-7): an explicit `?session_id=` is selected outright and outranks F4 date/time matching.

**Session → Attendance (atomic write).** `AttendanceWorkspace.tsx:485-505` posts the whole register in **one** call to `POST /api/v1/sessions/{session_id}/attendance` with `{ entries: [...] }`. The backend validates the entire roster before writing and commits once (`handlers.py:293-363`), rolling back on any failure (`:355-359`); an already-recorded pair is a **CONFLICT, never an update** (`:326-331`) because attendance corrections are rejected vocabulary (A-3). A concurrent-write `IntegrityError` is surfaced as 409 with *"no attendance was saved"* (`api/v1/attendance.py:359-370`).

**F3 behaviour — verified.** Tests present and green: `SessionForm.test.tsx` F3-2 (opened from a group, that group already selected), F3-3 (opened globally, nothing preselected), F3-4 (carried group is a starting point, not a lock), F3-5 (creating opens its own register, named by the response), F3-5b (an unoffered carried group is dropped, never submitted unseen), F3-5c (carrying a group does not widen access); `AttendanceWorkspace.test.tsx` F3-6, F3-7, F3-8, F3-8b, F3-8c.

**F4 behaviour — verified.** Tests present and green: `Schedule.test.tsx` F4-S1 (links carry group + date + time), F4-S2 (link absent without `attendance.view`); `AttendanceWorkspace.test.tsx` F4-1 (exact match preselects), F4-2 (zero match → no preselection), F4-3 (multiple match → no preselection), F4-4 (missing context → no preselection), F4-5 (manual override clears the hint).

**Session selection and date/time/group context — verified, with one honest limitation.**
- `GET /api/v1/sessions` accepts `limit`/`offset` only (`attendance.py:208-215`). It has **no `group_id` parameter**, so `AttendanceWorkspace.tsx:253-260` narrows **client-side** over the page it fetched (`limit: 100`, `:148`); the comment at `:255-257` acknowledges this: *"narrowing is a client-side refinement over the page the server returned — never an authorization boundary, and no invented query parameter."*
- Consequence: the picker is bounded to the newest 100 sessions tenant-wide and narrowed in the browser. This is a **known, disclosed** interim limitation, substantially mitigated by F3/F4 — both of which now hand the workspace an explicit `session_id` rather than asking the operator to find it.
- This limitation is recorded here because the audit found it, **not** because fixing it is in scope: adding a server-side `?group_id=` filter to `/sessions` would be a **new API contract**, not a ratified CURRENT requirement, and is therefore not proposed.

## C. Operational workflow

```
Group ──► Schedule (group timetable, /lessons?group_id=)
Group ──► New Session (F3: ?group_id= carried) ──► POST /sessions ──► open register
Schedule/Lesson ──► Attendance (F4: group + date + time) ──► exact session, or operator picks
Session ──► Attendance (atomic roster) ──► POST /sessions/{id}/attendance
Lesson ──► lifecycle (start / complete / cancel / postpone / reschedule / teacher / note)
```

**Where the operator can get stuck — and why it is not a blocker.**
1. If a lesson's date/time does not correspond to any existing session, F4 deliberately preselects nothing (`returns.length === 1 ? … : null`) and the operator selects from the picker. Using the F3 path (`Group → New Session`) removes the search entirely — the session is created and opened by id. **Workable today; no dead end.**
2. If more than 100 sessions exist in the tenant, the oldest fall outside the fetched page and cannot be reached from the picker without paging. The direct links (F3/F4, and any `?session_id=` link) remain exact. **Degraded, not blocked.**
3. `SessionForm` requires `attendance.create`, and `AttendanceWorkspace` requires `attendance.view`; a user with only one of the two sees an honest notice or a working view-only register rather than a broken screen.

## D. Missing CURRENT functionality

**None confirmed.** Group→Schedule, Schedule→Lesson, Lesson→Attendance, Group→New Session, Session→Attendance, F3, F4, session selection, and date/time/group context are all present, tested, and green.

Two items are explicitly **not** counted as missing CURRENT functionality:
- the server-side `?group_id=` session filter — an unratified API contract change, not a ratified CURRENT requirement;
- the teacher "my lessons" default (ACT-08) — blocked on the identity↔teacher relationship (**D-2**), which is a governance/NOT_DEFINED matter, not an implementation omission.

Explicitly out of scope and **not** proposed: recurrence engine, holiday engine, make-up rules, conflict engine, resource scheduling.

## E. Governance blockers

- **Implementation gap:** none that blocks CURRENT PILOT. The `/sessions` page-bound is a disclosed scaling limitation with a workable manual path.
- **Governance decision:** the teacher-identity link (**D-2**, `EDUNOVA_IDENTITY_V2_DECISION_PACK.md`) blocks only the "default the Schedule filter to the teacher's own lessons" enhancement. D-2 is a decision about **who owns the principal→teacher relationship**, recorded as `NOT_DECIDED`. It must not be resolved by inventing a join in code.
- **NOT_DEFINED:** recurrence, holidays, make-up policy, conflict resolution and room/resource scheduling. ADR-032 §9 additionally bars reading `learning_sessions.lesson` as a lesson id. None of these is required for the CURRENT interim capability, which is why the interim design routes the handoff through group + date + time instead.

### SCHEDULE VERDICT

**CURRENT INTERIM SCHEDULING = IMPLEMENTED and verified. No CURRENT PILOT blocker.**

---

# DOMAIN 3 — FINANCE AR

## A. Current capabilities

| Capability | Backend | API | Frontend | Permission | Tests | Status |
|---|---|---|---|---|---|---|
| Contract create (+ first invoice) | `api/v1/finance.py:379-420`, `handlers.py:188-265` | `POST /api/v1/finance/contracts` | `ContractForm.tsx` | **both** `finance.contract_create` **and** `finance.invoice_create` | `test_finance_api.py`, `test_finance_application.py::TestCreateContract`, `test_finance_domain.py::TestContractCreate`, `Finance.test.tsx` | IMPLEMENTED |
| Contract read / list | `finance.py:360-376`, `:423-444` | `GET /finance/contracts`, `GET /finance/contracts/{id}` | `ContractsList.tsx`, `ContractDetail.tsx` | `finance.contract_view` | same | IMPLEMENTED |
| Contract by enrollment | `finance.py:484-505` | `GET /finance/enrollments/{id}/contract` | `ContractForm.tsx:92-100` (duplicate guard) | `finance.contract_view` | `test_finance_application.py:611-635` | IMPLEMENTED |
| Contract cancel (ACTIVE → CANCELLED, terminal) | `finance.py:447-481`, `handlers.py:268-346` | `POST /finance/contracts/{id}/cancel` | `ContractDetail.tsx:53-62` | `finance.contract_cancel` | `test_finance_application.py::TestCancelContract`, `test_refund_application.py::TestCancelGuardConditionalized` | IMPLEMENTED |
| Invoice issue | inside CreateContract | (no standalone route) | — | issuance rides `finance.invoice_create` | `test_finance_domain.py::TestInvoiceIssuance` | IMPLEMENTED |
| Invoice read / list / by contract | `finance.py:508-569` | `GET /finance/invoices`, `/invoices/{id}`, `/contracts/{id}/invoices` | `InvoicesList.tsx`, `InvoiceDetail.tsx` | `finance.invoice_view` | `test_finance_api.py` | IMPLEMENTED |
| **Payment record** | `finance.py:572-603`, `handlers.py:349-406` | `POST /finance/invoices/{id}/payments` | `InvoiceDetail.tsx:74-94` | `finance.payment_record` | `test_finance_api.py`, `test_finance_domain.py::TestPaymentApplication`, `Finance.test.tsx` | IMPLEMENTED |
| Payment list | `finance.py:606-625` | `GET /finance/invoices/{id}/payments` | `InvoiceDetail.tsx:150-160` | `finance.payment_view` | same | IMPLEMENTED |
| **Balance / remaining** | `student_account_read_model.py:55-132` | `GET /finance/student-accounts` | `StudentAccounts.tsx`, `student360/FinanceTab.tsx` | **both** `finance.contract_view` **and** `finance.invoice_view` | `test_finance_student_accounts_api.py` | IMPLEMENTED |
| **Refund recording** (BCMP-014 / ADR-040) | `finance.py:666-715`, `handlers.py:648-772`, `domains/finance/entities/refund.py` | `POST /finance/refunds` | `InvoiceDetail.tsx:96-121, 213-242` | `finance.refund_create` | `test_refund_api.py`, `test_refund_application.py`, `test_refund_domain.py` | IMPLEMENTED |
| Refund read / list | `finance.py:718-781` | `GET /finance/refunds/{id}`, `/invoices/{id}/refunds`, `/contracts/{id}/refunds` | `InvoiceDetail.tsx:192-211` | `finance.refund_view` | same | IMPLEMENTED |
| Payment receipt | `receipts` router (ADR-045 T5) | `POST /api/v1/receipts/generate` | `InvoiceDetail.tsx:29-41, 156-158` | `receipt.generate` | ADR-045 T5 report | IMPLEMENTED |
| **Enrollment → Contract entry (handoff)** | — | — | `AdmissionEnroll.tsx:1318` only | `finance.contract_create` | `AdmissionEnroll.test.tsx:459` | **PARTIAL** |
| Payer model / Billing Account / allocation / receipts-as-model / installments / billing cadence / cash register / treasury / expenses / payroll / general accounting | — | — | — | — | — | FUTURE / REJECTED |

## B. Evidence (exact)

**Contract → Invoice (one command).** `application/finance/handlers.py:211-265` `CreateContractHandler.handle`: validates the enrollment reference, refuses a second contract for the same enrollment (`:219-231`, `find_by_enrollment` → CONFLICT), then creates `FinancialContract` **and** `Invoice.create(... number=f"INV-{str(contract.id)[:8].upper()}", amount=total)` in one unit of work, publishing contract + invoice events post-commit (`:255-260`). Total formula `base − discount + fee` at `:241-245`. The route requires **both** claims (`api/v1/finance.py:386-389`) — documented at `:393-396` as *"the command IS the invoice issuance — ADR-035 §10"*.

**Invoice → Payment (balance correctness).** `domains/finance/entities/invoice.py`:
- `create` sets `balance = amount` (`:65`) and status `PENDING` (`:43`).
- `apply_payment(amount)` (`:85-132`): rejects `amount < 0` (`:94-97`); **rejects `amount > self.balance`** (`:98-102`) — this is the invariant that makes overpayment unreachable; decrements balance and sets `PAID` **exactly when `new_balance == 0`**, else `PARTIALLY_PAID` (`:103-108`); enforces the status transition (`:109-113`); records `InvoiceSettled` only when settled (`:117-131`).
- Handler `RecordPaymentHandler` (`handlers.py:370-406`) tenant-checks the invoice (`:376-379`), validates the method against the ratified set (`:380-388`), applies the payment, creates the `Payment` fact, commits once, and publishes `PaymentRecorded` (+ `InvoiceSettled`) post-commit (`:400-405`).
- Method vocabulary is a hard pattern: `schemas/finance.py:48` `^(CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET)$`.

**Payment → Balance (roll-up).** `infrastructure/persistence/finance/student_account_read_model.py:55-132` — a single SQL aggregate: `SUM(invoices.balance)` as `remaining_amount` (`:91-93`) and a **per-invoice clamped** `SUM(amount − balance)` as `paid_amount` (`:64-70`, `:94-96`), one row per contract (`:82-112`). Tenant filter is mandatory (`:109`, and the class docstring at `:45-50` states an unscoped aggregate would be a cross-tenant total, which ADR-027 does not admit). The module docstring (`:7-17`) states it is read-only by construction and that `invoices.due_date` is deliberately **never selected** because an overdue/ageing figure would implement one side of GD-1 (GOV-04).

**Refund recording (money-out fact).**
- `domains/finance/entities/refund.py` — a `Refund` is an **immutable fact** with a single status token `REFUND_STATUS_RECORDED` (`:17`, `:50`) and **no mutation surface** (`:33-35`); domain guards `amount > 0` (A-1) and non-blank `reason` (RT-3) at `:76-83`.
- `handlers.py:684-772` `CreateRefundHandler.handle`, in order: idempotency replay returns the existing record (`:687-693`, A-7); tenant 404 for invoice (`:694-700`) and contract (`:701-709`); **refunds only on ACTIVE contracts** → 409 (`:710-723`, ADR-040 §10); computes `refundable = SUM(payments) − SUM(prior refunds)` per invoice (`:724-732`, RT-1); zero/negative refundable → VALIDATION 400 (`:733-743`); `amount > refundable` → VALIDATION 400 (`:744-753`, A-2); inserts and publishes `RefundRecorded` post-commit (`:754-772`).
- Route `POST /finance/refunds` (`finance.py:666-715`) returns **201** for a fresh record and **200** for an idempotency replay (`:708-715`).
- Database-level dedup: `uq_refund_idempotency_per_tenant` on `(tenant_id, idempotency_key)` — `finance_tables.py:130-134`.

**Cancel guard conditionalized by refunds.** `CancelContractHandler` (`handlers.py:296-346`) walks each invoice and blocks with CONFLICT when `refunded_total < paid_total` (`:318-331`). So a fully-refunded contract becomes cancellable, while uncovered payments keep the certified 409 — proven by `test_refund_application.py::TestCancelGuardConditionalized` (`test_cancel_still_409_when_partially_refunded`, `test_full_refund_unlocks_cancel`, `test_uncovered_payments_still_409`, `test_refund_then_cancel_two_commands`).

**Frontend chain, verified.**
- `App.tsx:149-153` routes: `/finance/contracts`, `/finance/contracts/new`, `/finance/contracts/:contractId`, `/finance/invoices`, `/finance/invoices/:invoiceId`; `:107` `/finance/accounts`. `AppShell.tsx:80-82` gates each nav item on its own read code.
- `ContractForm.tsx:127-163` writes only the certified payload (`enrollment_id`, `currency`, `base_amount`, `discount_amount`, `registration_fee`, `due_date`); `:142-145` mirrors the backend's non-negative-total rule client-side; `:238` disables submit when the operator lacks `enrollments.view`/**`invoice_create`** or the enrollment already has a contract.
- `InvoiceDetail.tsx:165-190` shows the Record-payment form only with `finance.payment_record` **and** `balance !== 0`; `:213-242` shows Record-refund only with `finance.refund_create`; `:156-158` shows the Receipt action only with `receipt.generate`.
- `financeFormat.ts:53-61` derives the displayed financial status (UNPAID / PARTIALLY_PAID / PAID) from paid and remaining, and `:45-48` records that **no OVERPAID member exists or may be added**, because `amount <= balance` makes `remaining < 0` unreachable.

**Tests actually run and green:** `Finance.test.tsx` — 13 passed.
Backend finance test files inspected: `test_finance_api.py`, `test_refund_api.py`, `test_finance_student_accounts_api.py`, `test_finance_application.py`, `test_refund_application.py`, `test_finance_domain.py`, `test_refund_domain.py`, `tests/infrastructure/finance/*`.

### The one gap found: the enrollment → contract entry point

`ContractForm.tsx` is the receiving end of an ACT-29 handoff and **already accepts `?enrollment_id=`** (`:51`, `:82-87` reads the enrollment by id, `:187-194` acknowledges the handoff, `:195-201` offers the existing contract instead of a duplicate).

That handoff is offered from **exactly one screen**:

| Surface | Offers `…/finance/contracts/new?enrollment_id=`? | Evidence |
|---|---|---|
| `AdmissionEnroll.tsx` | **Yes** | `:1318`; asserted by `AdmissionEnroll.test.tsx:459` |
| `ContractsList.tsx` | Link exists but **without** the id | `:53` → `/finance/contracts/new` |
| `QuickActions.tsx` | Link exists but **without** the id | `:36` → `/finance/contracts/new` |
| `RegistrationConfirm.tsx` (terminal screen of the enrollment flow) | **No** | no `finance`/`contract` token in the file; only links at `:82` (back to Student) and `:116` (group) |
| `EnrollmentsList.tsx` | **No** | actions at `:92`, `:104`, `:113` link only to Student and Group |
| `StudentDetail.tsx` | **No** | `finance` appears only in an unrelated permission-hint sentence (`:193`) |
| `student360/FinanceTab.tsx` | **No** | empty state only; see below |

Worse than a missing link, the Finance tab's empty state **asserts a behaviour the system does not have**:

`frontend/src/screens/student360/FinanceTab.tsx:170`
```
emptyHint="A contract is created for an enrollment when the registration is confirmed."
```

ACT-29 states the opposite in `ContractForm.tsx:22-26`: *"Enrolling a student creates no contract, no invoice and no payment."* So an operator who has just confirmed a registration, opens the student's Finance tab, and reads that hint is told the money record already exists when it does not — the exact kind of invented assertion the project's own rules forbid, in the first step of the Contract → Invoice → Payment → Balance → Refund chain.

Operator impact: the enrollment path terminates without a finance action. The operator is **not** technically stuck — Contracts → `+ New Contract` → pick the enrollment from the dropdown works, since `ContractForm.tsx:104-121` lists enrollments and reads the handed-off one by id even when it is off the first page — but the context is lost and a true statement is replaced by a false one.

## C. Operational workflow

```
AdmissionEnroll ──► /finance/contracts/new?enrollment_id=  ──┐
RegistrationConfirm ─────────────────────────────(no path)───┤   ← gap
EnrollmentsList / StudentDetail ─────────────────(no path)───┤   ← gap
Contracts "+ New Contract" / QuickActions ───────────────────┘
                                                              ▼
              POST /finance/contracts  ──► Contract (ACTIVE) + Invoice (PENDING, balance = amount)
                                                              ▼
              POST /finance/invoices/{id}/payments ──► Payment ──► balance ↓
                                                              ▼
              balance == 0 ?  PAID (+ InvoiceSettled) : PARTIALLY_PAID
                                                              ▼
              GET /finance/student-accounts ──► paid / remaining per contract
                                                              ▼
              POST /finance/refunds (≤ refundable) ──► Refund (RECORDED, immutable)
                                                              ▼
              refunds ≥ payments on every invoice ──► cancel becomes possible
```

**Where the operator gets stuck — exactly one point.** From the enrollment flow's terminal screen there is no route into Finance, and the Student 360 Finance tab supplies a sentence that tells the operator a contract already exists. Everything downstream of contract creation is coherent and gated correctly.

## D. Missing CURRENT functionality

Only one item qualifies as **missing-but-CURRENT**, and it is frontend-only:

1. **The enrollment → contract handoff is not offered from the enrollment surfaces.** `RegistrationConfirm` (the terminal screen), `EnrollmentsList` and `Student360/FinanceTab` provide no path to `/finance/contracts/new?enrollment_id=` even though the receiving form is already built, certified and tested.
2. **`FinanceTab.tsx:170` states a contract is created on confirmation when it is not** — a false assertion that must be corrected, not implemented.

Explicitly **not** counted as missing CURRENT (per the task's Finance rule and the ratified authority): payer model, Billing Account, payment allocation, discounts, receipts-as-a-model, installments, billing cadence, cash register, treasury, expenses, payroll, general accounting. Also **not** CURRENT: every overdue/ageing/delinquency/reminder figure — blocked by **GD-1 (GOV-04)** and deliberately excluded from the ACT-11 read model (`student_account_read_model.py:11-17`).

## E. Governance blockers

- **Implementation gap:** exactly one — the enrollment → contract handoff above (item D.1), plus the inaccurate hint (D.2).
- **Governance decision:** none that blocks CURRENT Finance V1. GD-1/GOV-04 (overdue/ageing) is a *future* capability decision, and its absence is correctly implemented as absence, not as a stub.
- **NOT_DEFINED:** pricing ownership, billing cadence, discount policy and the payer model (GD-8 / CR-13 / OD-8). `ContractForm.tsx:35-37` records that because these are undecided, **every amount is typed by a human and no price is suggested, computed or remembered**. That is the correct behaviour and must not be pre-empted by code.

### FINANCE VERDICT

**CURRENT Finance V1 (Contract → Invoice → Payment → Balance → Refund recording) = IMPLEMENTED and verified. The chain itself is complete; its first step has a single entry-path gap.**

---

# NEXT-SLICE-DECISION

**1. Is Subject blocking CURRENT PILOT?**
**NO.** Every step is implemented, tenant-validated and tested; `program.subject_id` (R-2.2) is persisted, validated same-tenant, retractable, and rendered with inactive-item retention. NULL is a first-class "not recorded" value, never backfilled. **NO CURRENT IMPLEMENTATION BLOCKER.**

**2. Is Schedule blocking CURRENT PILOT?**
**NO.** The CURRENT interim capability is complete and verified: Group → Schedule, Schedule → Lesson, Lesson → Attendance, Group → New Session (F3), and exact session preselect (F4) all exist and are green (73 focused tests across three files). The remaining limitation (no server-side `?group_id=` on `/sessions`) is disclosed, mitigated by F3/F4, and is an unratified API change rather than a CURRENT requirement. Recurrence, holidays, make-up, conflict and resource scheduling are FUTURE and not required.

**3. Is Finance AR blocking CURRENT PILOT?**
**NO** — the certified chain itself is complete and correct (contract creation issues the invoice atomically; `amount <= balance` makes overpayment unreachable; settlement is exact at `balance == 0`; refunds are immutable, capped at `refundable`, idempotent and DB-deduplicated; the cancel guard is conditionalized by refund coverage). **But** its first step — the enrollment → contract entry — is reachable from one screen only, and the Student 360 Finance tab asserts a contract is created on confirmation when it is not.

**4. Which ONE should be implemented first?**

> **FINANCE**

**5. Why?**

All three domains are substantively implemented and were verified green under focused runs — so this is not a choice between working and broken, but a choice of where a small, ratified, verifiable slice removes real operator friction. Subject and Schedule have **no** remains; their domains close out with "no implementation blocker", and the items nominally "left" in each are governance/NOT_DEFINED (D-2 teacher identity; recurrence and holiday policy) or unratified API changes. Turning either into code now would mean inventing authority. Finance is different: the gap found there is **already-ratified behaviour that has not been surfaced**. `ContractForm` already accepts and honours `?enrollment_id=`; the ACT-29 handoff contract already exists and is already asserted in `AdmissionEnroll.test.tsx`; and the receiving form already refuses duplicates and names the missing `finance.invoice_create` claim upfront. What is missing is three entry points and one false sentence. Because the finance chain's *first* step is where an operator stands immediately after confirming a registration, this is the highest-value, lowest-risk, fully-evidenced slice — and it fixes a statement that currently contradicts ACT-29 in the product itself.

**6. Exact first implementation slice**

```
Finance — enrollment → contract handoff completion (frontend only)

1. RegistrationConfirm.tsx — add a permission-gated link
   → /finance/contracts/new?enrollment_id={enrollmentId}
   gated on finance.contract_create, reusing the existing ACT-29 handoff
   contract (no new endpoint, no new permission, no schema change).

2. EnrollmentsList.tsx — same link on the enrollment row action.

3. student360/FinanceTab.tsx — replace the empty-state hint
   ("A contract is created for an enrollment when the registration is
   confirmed.") with a truthful one, and offer the same handoff when the
   caller holds finance.contract_create.

Explicitly NOT in this slice: any backend, schema, migration, permission,
pricing, cadence, payer, allocation, ageing or receipt-model change.
```

---

## Closing notes on method and limits

- **Not run:** the full backend suite (out of scope, as instructed). Backend claims rest on source reading plus the named existing test files; the backend was not modified, so no test result is claimed for it.
- **Run:** the six focused frontend test files above (134 tests, 0 failures) — the smallest verification sufficient to confirm the disputed facts in the three domains.
- **Not changed:** no application, frontend, backend, migration, permission, test or config file. `EDUNOVA-V1-COMPLETION-AUDIT.md` was not touched. `frontend/tsconfig.tsbuildinfo` was not touched.
- **Not verified, and stated as such:** no claim is made about domains outside the three named. The teacher-identity item (D-2) and the `/sessions` group filter are recorded as governance/unratified respectively, not as implementation gaps.
