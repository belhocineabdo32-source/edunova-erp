# EDUNOVA — ENROLLMENT V2 FULL RECONSTRUCTION & IMPLEMENTATION REPORT

**Work item:** ACT-29 (Enrollment V2)
**Date:** 2026-08-29
**Objective:** one operational path — `CONFIRMED ADMISSION → ENROLLMENT → ACADEMIC
SELECTION → GROUP → TEACHER/SCHEDULE HANDOFF → FINANCE HANDOFF` — in which the
employee never re-enters information the system already holds.
**Alembic:** current = head = `b8c9d0e1f2a3` (unchanged by this work).
**Tree:** pre-existing dirty work left untouched; nothing staged, nothing committed.

---

## 1. Product Truth references

Every decision below is a ruling that already existed, not a new one. The
reconstruction consisted largely of making the UI stop contradicting them.

| Ruling | Source | What it forced here |
|---|---|---|
| Admission **requests**, the Enrollment BC **creates** | ADR-033 §8 / ACT-22 | The button posts to `POST /admission-requests/{id}/enroll`; the enrollment card creates no enrollment row itself. |
| Intake materializes **no student** (E-1) | Product Truth V3 (E-1) | The card offers a student *search and reuse*, never a registration form. |
| The created enrollment carries **no group** (E-5) | Product Truth V3 (E-5) | Assigning a group is a second, separately authorized command reported on its own line. |
| CONFIRMED → ENROLLED is the only intake edge, and it is terminal | ADR-033 §19.3/§19.4 | The CTA appears only on CONFIRMED; an already-ENROLLED request links instead of repeating. |
| The academic path on the handoff is **immutable** | `RequestEnrollmentHandler` (422 on divergence) | Subject/program/curriculum/level are shown as facts, with no editable control. |
| Placement has **no score** — a recommended level plus free text | ADR-033 §20.6 | The placement panel prints the recorded outcome; no score, band, grade or points exists to print. |
| Overrides are append-only, unranked, attributed to management | ADR-033 §20.6 / ACT-21 | Recommendation and final level are shown side by side; the override never moves the enrollment. |
| A group declares a capacity **range**, not free seats (G-7) | Product Truth V3 (G-7) | The table says "declared capacity" and states in words that it is not a live seat count. |
| Groups are not opened, teachers are not assigned, by enrolling (G-1, T-2/T-4/T-5) | Product Truth V3 | Zero writes to `/groups` and `/groups/{id}/teachers` on this path. |
| Guardian → 1..N students; relationship is not a rank | ADR-037 §18, §18.10 item 4 | Sibling *count* only, no ordering, no "primary" badge, and no new permission code (§18.9). |
| `POST /finance/contracts` **is** the first invoice issuance | ADR-035 §10 | Finance is a link the operator takes; the card names both required claims before the click. |
| One contract per enrollment | ADR-035 §5 | The form pre-flights the contract read and offers the existing one instead of a second. |
| Pricing ownership, billing cadence, discounts, payer model | GD-1, GD-3/GD-4, GD-8, GD-12, CR-13 | No amount is suggested, computed or remembered anywhere on this path. |
| Statuses read as words (P-11) | Product Truth V3 (P-11) | No raw enum token reaches the screen, before or after the handoff. |
| No uuid is a label (S360-6) | Product Truth V3 (S360-6) | Ids live in hrefs only; every visible reference is a code, number or name. |
| level ↔ program consistency via curriculum | ADR-030 §4 invariant 3 | The three-column group filter can be AND-ed safely: an incoherent group cannot be created (400). |

Read as indexes, not re-derived: `EDUNOVA_PRODUCT_TRUTH_V3.md`,
`EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md`,
`EDUNOVA_ADMISSION_V2_FULL_IMPLEMENTATION_REPORT.md`, and the shipped
Admission V2 code. The Admission implementation was **not** redone.

---

## 2. Current state before this work — the audit (execution steps 1–5)

The findings below come from reading the shipped code and the ratified sources,
not from the broken screens.

**2.1 The handoff was a one-click act with nothing to see.**
`AdmissionDetail` enrolled a confirmed request through a `window.confirm` and a
single `requestAdmissionEnrollment` call. It was honest about what it did, but
the desk could not see the student, the guardian, the academic path, the
placement reading or a compatible group before an irreversible, terminal
transition — and had nowhere to pick the group up afterwards, since E-5 creates
the enrollment without one. Worse, the older shape of that control asked the
operator to *select an existing enrollment id*, i.e. to go to the Enrollment
screen, create a row there, and hand its uuid back to Admission.

**2.2 Enrollment was a second Student Registration form.**
`EnrollmentForm` asked for subject, program, curriculum and level again, from a
student who had just been through an admission that recorded all four. On the
admission path those four are immutable (the server answers 422 to any
divergence), so re-asking them offered an action the server rejects.

**2.3 Compatible groups were computed in the browser.**
Both surfaces read one unfiltered, paginated page of `/groups` and filtered it
client-side. A compatible group past the first page was invisible — the desk
would conclude "no group carries this level" and be wrong.

**2.4 The student's own admission history was unreachable from the student.**
`admission_requests.enrollment_id` (the forward link ADR-033 §19.5 stores) had
no reader on the student side. Answering "how did this student arrive?" meant
searching the Admissions list by name — the guesswork the stored id exists to
avoid — because no query could return one student's requests.

**2.5 Raw tokens and uuids leaked into the operator's vocabulary.**
Group states had no labels (`PLANNING`, `OPEN`, `ARCHIVED` printed raw), the
enrollment status picker offered enum tokens, and the guardian relationship
printed `FATHER`/`MOTHER`.

**2.6 The Finance handoff broke on the two things it could not see.**
`ContractForm` populated its enrollment picker from one unfiltered page, so a
freshly created enrollment was frequently absent from it; it named only
`finance.contract_create` while the server also requires
`finance.invoice_create` (creating a contract *is* issuing its first invoice);
and a second contract for the same enrollment surfaced as a raw `CONFLICT`
carrying the enrollment uuid.

---

## 3. Implemented changes

### 3.1 Created

| File | Size | What it is |
|---|---|---|
| `frontend/src/screens/AdmissionEnroll.tsx` | 921 lines | **ENROLL STUDENT** — the whole handoff on one card, progressively disclosed. |
| `frontend/src/components/PlacementSummary.tsx` | 168 lines | The placement reading (recommendation, outcome text, override) shared by the admission workspace and the enrollment card, so one reading exists. |
| `frontend/src/screens/student360/AdmissionTab.tsx` | 6.7 KB | Student 360 → Admission panel: the missing link in `Student → Admission → Enrollment`. |
| `frontend/src/screens/AdmissionEnroll.test.tsx` | 25 tests | The mandated acceptance set, written as prohibitions. |

### 3.2 Modified — backend (two reads narrowed, nothing else)

| File | Change |
|---|---|
| `backend/app/api/v1/admission.py` | `GET /admission-requests` takes an optional `student_id`. |
| `backend/app/application/admission/queries.py` | `ListAdmissionRequestsQuery.student_id: str \| None = None`. |
| `backend/app/application/admission/handlers.py` | Equality on the existing identity link inside the tenant-scoped read. |
| `backend/app/api/v1/groups.py` | `GET /groups` takes optional `subject_id`, `program_id`, `level_id`. |
| `backend/app/application/group/queries.py` | `ListGroupsQuery` carries the three optional criteria. |
| `backend/app/application/group/handlers.py` | Filters **before** the route paginates, so a narrowed page is a page of matches. |

### 3.3 Modified — frontend

| File | Change |
|---|---|
| `frontend/src/App.tsx` | Route `/admissions/:admissionId/enroll` → `AdmissionEnroll`. |
| `frontend/src/screens/AdmissionDetail.tsx` | The one-click enrol is gone; a **Create Enrollment** CTA opens the card, shown only for `CONFIRMED` and only with `admission.enroll`, with a plain sentence for the other states. |
| `frontend/src/screens/EnrollmentForm.tsx` | Stays the *student-first* enrolment (no admission behind it): status offered in words, guardian shown as context from the student's own links, groups narrowed by the server, and a pointer to the confirmed admission when one exists — because that path carries the placement and the academic path and this one cannot. |
| `frontend/src/screens/student360/tabs.ts` | Registers the Admission tab under `admission.view`. |
| `frontend/src/screens/student360/GuardiansTab.tsx` | Relationship reads as a word; the list states it is not ordered by importance. |
| `frontend/src/screens/ContractForm.tsx` | Receives the handoff: `?enrollment_id=` prefill, a **by-id** read so paging cannot lose it, a pre-flight one-contract-per-enrollment check that offers the existing contract, and both required finance claims named before the click. |
| `frontend/src/components/ui.tsx` | The six group states joined `STATUS_LABELS` (exactly what `group_status.py` produces — no invented state). |

Tests modified: `Finance.test.tsx` (13), `EnrollmentForm.test.tsx` (14),
`StudentDetail.test.tsx` (60), `Admission.test.tsx` (76).

## 4. Backend

The audit's answer to "are the existing Enrollment APIs sufficient?" was **yes for every
command and no for two reads**. So no endpoint, no command, no handler, no aggregate, no
status and no permission code was created. What changed is that two existing list reads
learned to narrow, because the browser had been doing the narrowing on one page of rows.

| Change | File | Shape |
| --- | --- | --- |
| Optional `student_id` on the admission-request list | `app/api/v1/admission.py:636`, `ListAdmissionRequestsQuery` | one equality inside the already tenant-scoped read (`app/application/admission/handlers.py:1466`) |
| Optional `subject_id` / `program_id` / `level_id` on the group list | `app/api/v1/groups.py:240-242`, `ListGroupsQuery` | three independent equalities applied **before** `dtos[offset:offset + limit]` (`app/application/group/handlers.py:363-374`) |

Properties that make these safe rather than convenient:

* **Additive and default-off.** Omitting the parameters reproduces the list that shipped,
  byte for byte — pinned by `test_omitting_the_filters_is_the_list_that_shipped` and by the
  pre-existing list tests, which were not edited.
* **No new authority.** Both filters run inside the same `require_permission` gate and the
  same tenant scope as the unfiltered read. A filter is a `WHERE`, not a claim:
  `test_the_filter_releases_no_permission_code_of_its_own` proves `admission.view` alone
  still answers 200 and no permission answers 403.
* **Filtering precedes pagination.** This is the defect the frontend could not fix: a
  compatible group on page 2 was invisible. `test_the_filter_runs_before_the_page_so_a_late_match_is_found`
  seeds 19 groups that sort ahead of the target and proves the target is now found.
* **Not a compatibility engine.** The three group columns are the academic path and nothing
  else — capacity, lifecycle state and staffing are deliberately outside the predicate
  (`test_no_academic_criterion_reads_capacity_status_or_a_teacher`), because inventing a
  "compatible" rule is inventing product.
* **The path stays coherent by the domain's own rule, not by the filter's.** A group cannot
  hold `program-a` with a level belonging to another curriculum: `_ReferenceValidator`
  (`app/application/group/handlers.py:73`) enforces ADR-030 §4 invariant 3 and
  `groups.py:200` maps it to 400. `test_the_three_columns_are_a_coherent_path_not_a_free_mix`
  pins that 400, so the filter never has to police what the aggregate already refuses.
* **Nothing else in `app/` moved.** No migration, no model, no ordering change, no default
  page-size change.

## 5. API surface used by the chain

Every row already existed. The `student_id` / academic-path parameters are the only additions;
the two marked **new param** are the whole API delta of this work.

| Step | Call | Permission |
| --- | --- | --- |
| Read the confirmed request | `GET /admission-requests/{id}` | `admission.view` |
| Student's admission history (Student 360) | `GET /admission-requests?student_id=` — **new param** | `admission.view` |
| Placement record | `GET /admission-requests/{id}/placement-tests`, `GET /placement-tests/{id}/result`, `GET /placement-results/{id}/level-overrides` | `admission.view` (all three) |
| Management decisions | `GET /admission-requests/{id}/management-decisions` | `admission.view` |
| Student identity | `GET /students/{id}` | `students.view` |
| Guardian context | `GET /students/{id}/guardians`, `GET /guardians/{id}`, `GET /guardians/{id}/students` | `students.view` (ADR-037 §18.9 — no new code) |
| Academic labels | `GET /subjects`, `/programs`, `/curricula`, `/levels` | `subjects.view`, `programs.view`, `curricula.view`, `levels.view` |
| Compatible groups | `GET /groups?subject_id=&program_id=&level_id=` — **new params** | `groups.view` |
| Who teaches that group | `GET /groups/{group_id}/teachers` | `groups.view` |
| Teacher names | `GET /teachers` | `teachers.view` |
| **Create the enrollment** | `POST /admission-requests/{id}/enroll` | `admission.enroll` **and** `enrollments.create` |
| Attach a group | `POST /enrollments/{id}/assign-group` | `enrollments.update` |
| Read it back | `GET /enrollments/{id}` | `enrollments.view` |
| Is it already priced? | `GET /finance/enrollments/{id}/contract` | `finance.contract_view` |
| Finance's own act | `POST /finance/contracts` | `finance.contract_create` **and** `finance.invoice_create` |

Two rows carry a second claim, and both are the server's rule, not the card's invention:
enrolling through Admission also creates in the Enrollment BC (ADR-033 §19.4), and creating a
contract *is* issuing its first invoice (ADR-035 §10). The card names each second claim before
the click instead of letting the operator discover it as a 403.

`src/api/client.ts` was not modified by this work (mtime 15:38, before the 22:13–23:35 ACT-29
band): every method the card needs already existed.

## 6. Frontend

**One card, not a form.** `src/screens/AdmissionEnroll.tsx` (921 lines) is reached from the
confirmed admission at `/admissions/:admissionId/enroll` (`src/App.tsx:144`). It has exactly
one primary action. Everything above that action is *what the system already knows*, shown as
read-only context; the only decision offered is the optional group.

Progressive disclosure, in the order the desk reads it:

| Section | Content | Editable? |
| --- | --- | --- |
| Student (`:438`) | Latin name, Arabic name, student number, date of birth | no |
| Guardian (`:548`) | name, relationship in words, contact, sibling count, link to the profile | no |
| Academic path (`:629`) | Subject → Program → Curriculum → Level, as names | no — immutable (§19.3) |
| Placement (`:685`) | `PlacementSummary`: recommended / final / override, outcome notes | no |
| Group (`:696`) | server-narrowed compatible groups, one optional choice | the only input |
| Outcome (`:829`) | enrollment number, status in words, group or honest absence, Finance link | — |

Two states pre-empt the action rather than failing it: `Already enrolled` (`:402`) links to the
existing enrollment instead of offering a second one, and `Not confirmed yet` (`:423`) explains
in words that enrolling opens at CONFIRMED (§19.4).

Nothing typed twice: the card sends `admission_request_id` and, if chosen, a `group_id`. It
never sends a name, a date, a guardian, or an academic id copied out of a text box.

Display rules honoured throughout: no uuid is ever a label (ids appear only as `to=` targets
and as React keys), every enum passes through `STATUS_LABELS` / `GUARDIAN_RELATIONSHIP_LABELS`
in `src/components/ui.tsx`, and server failures are rendered as sentences — the `CONFLICT`
code that previously reached the operator carrying a uuid is now the sentence that the
enrollment already has a contract.

Supporting frontend edits, all small and in the same idiom as their files:

* `AdmissionDetail.tsx:865-880` — the CTA. `Create Enrollment` appears only when the request
  is CONFIRMED **and** the principal holds `admission.enroll`; other states get one sentence
  saying when it opens.
* `EnrollmentForm.tsx:38-56` — the direct-entry route stops being a second registration form:
  status in words, groups narrowed by the server, guardian as context carrying nothing
  financial, and a pointer to the confirmed admission instead of re-asking its data.
* `student360/AdmissionTab.tsx` + `student360/tabs.ts` — the missing link in the chain.
* `GuardiansTab.tsx`, `ContractForm.tsx`, `ui.tsx` — relationship labels, the handed-off
  enrollment read by id rather than hunted in a page, and the two missing group-state labels.

## 7. Guardian context

The card treats the guardian as **context to recognise, never as a party to a transaction**.

* `Guardian → 1..N Students` is read as written. The line says `1 student` or `N students`
  from the actual `GET /guardians/{id}/students` answer — no count is assumed, and three
  siblings are nowhere in the code.
* The guardian name is a link to `/guardians/{id}`, so the profile is one click away and is
  not re-implemented here.
* The student's own guardians are listed with the relationship in words
  (`GUARDIAN_RELATIONSHIP_LABELS`), under an explicit note that *there is no primary among
  them — the relationship is a fact, not a rank* (ADR-037 §18.10 item 4). `FATHER` appearing
  before `MOTHER` in the label map is alphabetical, and the file says so.
* Arabic guardian names render `lang="ar" dir="rtl"`, unaltered.
* **Nothing financial is derived from the guardian.** No payer, no family account, no sibling
  discount, no billing party, no aggregate balance — the words do not appear in the card, and
  `5 — a guardian with several students says how many, and no money follows from it` asserts
  their absence rather than trusting review.
* Three honest states instead of one silent blank: a linked guardian the principal may not
  read says *"Reading it requires students.view"*; no linked record but reception text says the
  text is *"contact text and not a guardian record"*; and either way *"Enrolling neither
  creates nor changes a guardian; the guardian screens own that."*

## 8. Admission handoff

`POST /admission-requests/{id}/enroll` is unchanged. What changed is everything around it.

Before: a `window.confirm` on a one-line row, with nothing shown and — earlier still — a prompt
asking the operator to paste an enrollment uuid. After: a card that shows the student, the
Arabic identity, the guardian, the academic path, the placement decision and the compatible
groups, then performs the handoff in one action.

* **The CTA is state- and permission-gated at the source** (`AdmissionDetail.tsx:865`):
  CONFIRMED + `admission.enroll`, otherwise one sentence naming the precondition (§19.4).
* **The second claim is named before the click**, not discovered as a 403: the card states that
  the Enrollment BC is what creates, so `enrollments.create` is required too.
* **CONFIRMED → ENROLLED is terminal** and the card behaves that way: an already-enrolled
  request shows the outcome and links to the enrollment rather than offering the action twice.
* **Traceability runs both ways.** Forward: `admission_requests.enrollment_id` now has a
  reader — the Student 360 Admission panel follows it to the enrollment *by its number*.
  Backward: the enrollment card and `EnrollmentForm` point at the confirmed admission. No uuid
  is printed in either direction.

## 9. Academic path and placement

**Academic path.** Subject → Program → Curriculum → Level, prefilled from the admission and
displayed as names, with the curriculum *derived* from the level rather than asked for. It is
not editable — and that is not a UI simplification: `RequestEnrollmentHandler` refuses a handoff
whose subject, program or level diverges from the admission's (422, §19.3), so an editable field
would offer an action the server rejects. No uuid, no internal code as a primary label, no
"FK", "id" or table name anywhere in the labels.

**Placement** is read through `src/components/PlacementSummary.tsx` (168 lines, read-only: no
write, no picker, no button). `PlacementPanel` on the admission screen remains the one place a
placement is recorded or overridden (§20.6 / ACT-24).

* **No score exists, so none is shown.** ADR-033 §20.6 gives a `recommended_level_id` and a
  free-text `raw_outcome`. The outcome is printed as text — never parsed, compared, banded or
  coloured. No number is invented, and nothing is recomputed: the card reads rows, it never
  reruns placement.
* **An override sits beside the recommendation, never over it.** Both lines are always shown:
  `Recommended level` keeps its own value and `Final level` is suffixed `· management override`
  or `· as recommended`.
* **Attribution is honest without inventing a person.** The actor on the row is an internal
  user id, which is not printed (S360-6) and is not resolved to a name that the payload does
  not contain. An override is by definition an `admission.decide` act — verified: the write
  `POST /placement-results/{id}/level-overrides` is gated `admission.decide` — so "management
  override" is a statement about the authority exercised, not a guess about a person.
* **Append-only and unranked.** When several overrides exist, the panel says so, keeps them all,
  and states that none is marked as the winner; the most recently recorded is the one displayed.
* **A record is not a command.** If the enrollment's level differs from the placement's final
  level, the panel says the enrollment is on the other level and that neither a result nor an
  override moves an enrollment — changing it is a separate decision on the enrollment (§20.6).
* Degraded states are sentences, not blanks: no test scheduled; a test with no result yet
  (a 404 on the result while the test is SCHEDULED is the expected answer, not a failure);
  and *"Placement requires admission.view"* for a principal without the read.

## 10. Group handoff

Columns shown: `Group | Level | Subject | Declared capacity | Status | Use`. All human-readable.

* **"Compatible" means the academic path, and the server decides it.** The list is
  `GET /groups?subject_id&program_id&level_id` taken from the admission. The browser no longer
  filters one page of rows, which is what previously hid a valid group on page 2.
* **Capacity is the declared range, never free seats.** The column header and an explicit note
  say so — G-7 gives `min_capacity`–`max_capacity` and no live occupancy figure exists, so none
  is displayed or computed.
* **No group uuid is ever rendered.** Ids exist only as React keys and as the value posted in
  `assign-group`; every visible cell is a name or a code.
* **Enrolling creates no group.** There is no create control on the card and no create call in
  it; `13 — enrolling creates no group` asserts the absence server-side too, backed by the
  table-count tests in `test_admission_handoff_boundaries.py`.
* **Choosing a group is a second, explicit command.** The enrollment is created with no group
  (E-5); `POST /enrollments/{id}/assign-group` (`enrollments.update`) is a separate act the
  operator takes. If they hold `admission.enroll` but not `enrollments.update`, the enrollment
  is still created and the outcome says the group must be assigned from the group screens.
* **An empty list is a sentence**, not an empty table: no group matches this path yet.

## 11. Teacher boundary

* Teachers are read only where the contract provides them: `GET /groups/{group_id}/teachers`
  (`groups.view`) with roles `PRIMARY | CO_TEACHER | SUBSTITUTE`, names resolved via
  `GET /teachers` (`teachers.view`).
* **A group carries no teacher and no schedule of its own** (T-2/T-4/T-5), so an unstaffed
  group says exactly that: *"No teacher is assigned to this group yet."* No placeholder, no
  "TBD teacher", no inferred owner.
* **Enrolling never assigns a teacher.** The card states that the teacher is read from the
  group's own assignments and is never assigned by enrolling, and that the schedule and the
  roster live on the group. Assignment stays a `groups.update` act on the group screens.
* Nothing about pay, contracts or hours appears — the payroll boundary is untouched.

## 12. Finance boundary

**The handoff is a link an operator takes, never a call the card makes.**

After a successful enrollment the outcome card says, in words, that enrolling created no
contract, no invoice and no payment, and offers
`/finance/contracts/new?enrollment_id={id}` — a navigation. The receiving screen
(`ContractForm`) reads the handed-off enrollment **by id** (`Finance.test.tsx`: *"prefills the
enrollment handed off from the enrollment card, reading it by id"*), which fixed a real defect:
the old prefill hunted the enrollment in one page of an unfiltered list and silently failed
when it was not on it.

* **One contract per enrollment** (ADR-035 §5), so the card pre-flights
  `GET /finance/enrollments/{id}/contract`: if Finance has already priced the enrollment the
  block links to the existing contract instead of offering to create a second one. Absence is a
  404 and is treated as "not priced yet", not as an error.
* **Both claims are named.** `POST /finance/contracts` needs `finance.contract_create` **and**
  `finance.invoice_create`, because creating the contract issues its first invoice (§10). The
  gate is `has('finance.contract_create') && has('finance.invoice_create')`
  (`AdmissionEnroll.tsx:81-98`) — the earlier version claimed only the first and let the
  operator meet the second as a 403.
* **Nothing financial is created, computed or implied by enrolling**: no contract, no invoice,
  no payment, no schedule, no price, no discount, no cash session, no receipt.
* **Undecided things stay undecided.** Billing cadence, pricing ownership, discount authority,
  the payer model, CR-13 and GD-8 are not resolved, defaulted or hinted at anywhere in this
  work. No amount is displayed and no total is summed.
* Payroll, Cash/Treasury, Expenses, Family Billing, Sibling Discount and the Pricing Engine
  were not modified — confirmed by the modified-file list in §3.

## 13. Student 360

The chain `Student → Admission → Enrollment → Group → Schedule → Attendance → Assessments →
Finance` had one broken link: a student's admission history was unreachable and the stored
`admission_requests.enrollment_id` had no reader. `src/screens/student360/AdmissionTab.tsx`
closes it with **one read** — `GET /admission-requests?student_id={id}` under `admission.view`,
registered in `student360/tabs.ts` beside the existing tabs.

* It **does not duplicate the Admission screen**: no editing, no confirm/defer/decline, no
  notes, no contact attempts, no placement panel. It lists the student's requests, each stage in
  words, the Arabic identity as written, and follows the forward link to the enrollment by
  number.
* `Create Enrollment` appears there too, only for a CONFIRMED request and only with
  `admission.enroll` — and it navigates to the card; the panel enrolls nothing itself.
* It carries nothing financial and invents no placement score.
* Tab visibility keeps riding the existing permission filter (`visibleTabs` / `resolveTabId`),
  so a principal without `admission.view` simply never sees the tab. There is no Schedule tab
  because a schedule belongs to the group, not to the student (T-4).

## 14. RBAC

**No role name is hard-coded anywhere in this work.** Every gate is a permission-code check
against the principal's own claims — `AdmissionEnroll.tsx:81-98`:

```
canEnroll           = has('admission.enroll')
canCreateEnrollment = has('enrollments.create')
canAssignGroup      = has('enrollments.update')
canHandoffFinance   = has('finance.contract_create') && has('finance.invoice_create')
```

plus `admission.view`, `students.view`, `groups.view`, `teachers.view` and the four catalogue
reads for the context sections. The brief's four audiences fall out of the existing bundles
without the code knowing their names: reception can enrol, a school admin can also assign the
group, a teacher holding only `groups.view`/`students.view` sees the card read-only and is never
offered the action, and Finance receives the link and performs its own gated act.

Two properties worth stating: **the UI gate never replaces the server gate** — every hidden
control corresponds to a `require_permission` on the endpoint, so hiding is courtesy and the
403 is the rule; and **partial authority degrades honestly** rather than failing late. A
principal who may enrol but not assign a group gets the enrollment plus a sentence pointing at
the group screens; one who may enrol but lacks `finance.invoice_create` is told the second
claim before clicking, not after.

No permission code was created, renamed or widened by this work. `admission.enroll`,
`enrollments.create/update/view`, `groups.view`, `students.view`, `finance.contract_view/
contract_create/invoice_create` all pre-date it, and guardian reads keep riding `students.view`
(ADR-037 §18.9 releases none).

## 15. Tests — the mandated twenty

Frontend rows are `src/screens/AdmissionEnroll.test.tsx` unless named otherwise; the test
titles carry the requirement number, so the mapping is checkable in the file itself.

| # | Requirement | Test |
| --- | --- | --- |
| 1 | Confirmed admission → create enrollment | `1 — a confirmed admission enrolls in one action, and the Enrollment BC is what creates` |
| 2 | Existing student reused | `2 — the existing student is reused, never registered a second time` |
| 3 | Existing guardian context preserved | `3 — the guardian on the admission is carried as context, in words` |
| 4 | Guardian with one student | `4 — a guardian with one student says one student` |
| 5 | Guardian with several students | `5 — a guardian with several students says how many, and no money follows from it` |
| 6 | Arabic identity preserved | `6 — the Arabic identity survives the handoff untouched`; `preserves the Arabic identity as written` (`StudentDetail.test.tsx`) |
| 7 | Academic path prefills | `7 — the admission’s academic path prefills and is never re-asked`; `points at the confirmed admission instead of asking for the same data again` (`EnrollmentForm.test.tsx`) |
| 8 | Placement displayed | `8 — the placement result is shown as recorded, with no score invented` |
| 9 | Management override displayed | `9 — a management override is shown beside the recommendation, both kept` |
| 10 | Groups human-readable | `10 — compatible groups are narrowed server-side and read as names`; `asks the server for the compatible groups, and shows what a group declares` (`EnrollmentForm.test.tsx`); backend `TestGroupsAcademicPathFilter` (6 tests) |
| 11 | Group uuid never shown | `11 — a group uuid is never a label` |
| 12 | Teacher not invented | `12 — a teacher is never invented: an unstaffed group says so`; `12 — a staffed group names the teacher it actually has, and no salary` |
| 13 | No automatic group creation | `13 — enrolling creates no group`; backend `test_admission_handoff_boundaries.py` table counts |
| 14 | No automatic teacher assignment | `14 — a chosen group is a second, explicit command, and no teacher is assigned by it`; same backend boundary counts |
| 15 | Enrollment → Finance handoff | `15 — the enrollment hands off to Finance as a link the operator takes`; `15 — an enrollment Finance already priced links to the contract instead`; `prefills the enrollment handed off from the enrollment card, reading it by id` (`Finance.test.tsx`) |
| 16 | No payment created by enrolling | `16 — no contract, no invoice and no payment is created by enrolling`; backend boundary counts |
| 17 | Admission → Enrollment traceability | `17 — traceability runs both ways, by name and never by uuid`; `follows the stored forward link to the enrollment by its number` (`StudentDetail.test.tsx`) |
| 18 | Unauthorized actions refused | `18 — without admission.enroll the action is not offered and nothing is sent`; `18 — the server’s second claim on this path is named before the click`; `18 — a refusal from the server is reported, and nothing is claimed to have happened`; server-side `TestAdmissionAuthorization::test_requires_enroll_permission`, `TestEnrollmentHandoffOrdering::test_request_path_requires_enrollments_create`, `TestEnrollmentsAuthorization` (4), `test_the_filter_releases_no_permission_code_of_its_own` |
| 19 | Tenant isolation | Server-side, where it is enforced: `TestEnrollmentsTenantIsolation` (3), `TestEnrollmentsGroupRosterTenantIsolation` (3), `TestEnrollmentHandoffOrdering::{test_created_enrollment_belongs_to_the_acting_tenant, test_foreign_references_cannot_be_enrolled_through_admission}`, `TestAdmissionCrud::test_enroll_foreign_tenant_enrollment_404`, `TestEnrollmentAcademicIntegrity::test_cross_tenant_student_rejected`, plus the two new filters: `test_it_cannot_reach_another_tenants_request`, `test_it_cannot_see_another_tenants_group` |
| 20 | Human-readable status labels | `20 — every status reads as words, before and after the handoff`; `20 — an unconfirmed admission says so in words and offers no enrollment`; `20 — an already-enrolled admission is terminal, and links rather than repeats`; `offers the initial status in words, never as the raw enum token` (`EnrollmentForm.test.tsx`); `names each request and its stage in words, never as a token or an id` (`StudentDetail.test.tsx`) |

Requirements 18 and 19 are proved where they are enforced — in the API suites — because a
frontend assertion about a 403 or a foreign tenant proves the mock, not the rule. The card's own
18-rows cover the complementary half: that an unauthorized action is not offered, that the
second claim is named up front, and that a refusal is reported without claiming success.

### 15.1 New backend coverage added by this work

The two ACT-29 query filters had shipped with **no tests at all** (`grep -rn ACT-29 tests/`
returned nothing). Eleven were added:

`tests/api/business/test_admission_api.py` — `TestAdmissionRequestsStudentFilter` (5):
`test_only_the_named_students_requests_come_back`,
`test_a_request_that_named_no_student_never_matches`,
`test_an_unknown_student_is_an_empty_list_not_an_error`,
`test_the_filter_releases_no_permission_code_of_its_own`,
`test_it_cannot_reach_another_tenants_request`.

`tests/api/business/test_groups_api.py` — `TestGroupsAcademicPathFilter` (6):
`test_omitting_the_filters_is_the_list_that_shipped`,
`test_one_criterion_narrows_on_that_column_alone`,
`test_the_three_columns_are_a_coherent_path_not_a_free_mix`,
`test_no_academic_criterion_reads_capacity_status_or_a_teacher`,
`test_the_filter_runs_before_the_page_so_a_late_match_is_found`,
`test_it_cannot_see_another_tenants_group`.

Both classes seed their own tenants and principals and touch no existing fixture, so the suites
they join keep their previous results.

## 16. Verification runs

| Check | Command | Result |
| --- | --- | --- |
| Whole backend API suite | `python -m pytest tests/api -q` | **1023 passed** (369.52 s, exit 0) |
| Enrollment-relevant suites | admission, enrollments, handoff, guardians, groups, finance | **418 passed** |
| Frontend suite | `npm run test` (vitest) | **509 passed / 44 files** |
| Types | `npm run typecheck` (`tsc -b --noEmit`) | clean, no output |
| Lint | `npm run lint` | **unavailable** — `'eslint' is not recognized as an internal or external command`; the script exists, the binary is not installed in this environment. Not a finding of this work and not something it should install. |
| Migrations | `alembic current` / `heads` | `b8c9d0e1f2a3 (head)` — current = head, unchanged |
| Staging | `git diff --cached` | empty |

Per-file frontend counts for the suites this work touched or added:
`AdmissionEnroll.test.tsx` **25**, `Finance.test.tsx` **13**, `EnrollmentForm.test.tsx` **14**,
`StudentDetail.test.tsx` **60**, `Admission.test.tsx` **76**.

## 17. Security and tenant isolation

* **Every read and write on the chain is permission-gated at the endpoint.** The two new query
  parameters ride inside existing gates and release no code of their own.
* **Tenant scope is the repository's, not the filter's.** Both new predicates are equalities
  added *inside* reads that were already tenant-scoped, so a cross-tenant id yields an empty
  list rather than another tenant's row — asserted from both directions in the two isolation
  tests, and unchanged for the commands, which keep their pre-existing 404/422 behaviour.
* **No id enumeration surface was added.** An unknown `student_id` is `200 []`, not a 404 that
  would confirm or deny existence, and not an error.
* **No new input reaches the domain.** The card posts an admission id and, optionally, a group
  id; every other value on screen is read-only context the server already owns.
* **No secrets, tokens or internal identifiers are rendered.** Uuids appear only as link
  targets and React keys; internal user ids behind placement rows are deliberately not printed.
* **Server messages are translated, not echoed.** The raw `CONFLICT` code carrying a uuid that
  the operator used to see is now a sentence about the existing contract.
* **Isolation of concerns held:** no cross-BC write was introduced. Enrolling touches Admission
  and Enrollment; Finance and Scheduling are reached only by navigation.

## 18. Database

**No migration was created, and none was needed.** `alembic current` = `heads` =
`b8c9d0e1f2a3`, unchanged by this work. No model, column, index, constraint or table-registry
entry was added or altered; no historical row was modified, backfilled or deleted.

The audit did not find a schema gap. Everything the card shows already existed in the schema —
including `admission_requests.enrollment_id`, which was stored but had no reader; supplying the
reader was a frontend and query concern, not a schema one. The two query filters are `WHERE`
clauses over existing indexed foreign keys.

## 19. Limitations and things deliberately not done

1. **The Admission implementation was not redone.** Admission V2 stays PARTIAL for the reasons
   its own report records — the remainder are governance boundaries, not defects.
2. **No compatibility engine.** "Compatible group" means the academic path. Capacity, lifecycle
   state and staffing are shown but do not filter, because no authorized rule ranks them.
3. **No live seat count.** Only the declared `min`–`max` range exists (G-7); occupancy is not
   computed or estimated anywhere.
4. **No placement score, band or comparison** — none exists (§20.6). Multiple overrides are
   listed unranked; the latest recorded is displayed as a stated display choice, not a rule.
5. **Retake semantics remain undecided** (§20.10 item 4): nothing marks a test as "the current
   one" in the domain, so the panel only says which row it is showing.
6. **Finance stops at a link.** No pricing, cadence, discount, payer or family-billing decision
   is implied; CR-13 and GD-8 remain open.
7. **No schedule surface.** A schedule belongs to the group (T-4); the card points there.
8. **Lint could not be run** — eslint is not installed in this environment.
9. **`verification/EDUNOVA_POST_MIGRATION_IMPLEMENTATION_RECONCILIATION.md` was used as an
   index, not read in full**, per the token-efficiency instruction. Nothing in this report
   depends on a claim from a part of it that was not read.

## 20. Capability matrix

`n/a` means the layer is genuinely not involved, not that it was skipped.

| Capability | Backend | API | Frontend | DB | RBAC | Tests | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Confirmed admission → Create Enrollment | existing | existing | new card + CTA | n/a | `admission.enroll` + `enrollments.create` | 1, 18, 20 + API suites | COMPLETE |
| Student reuse (no second registration) | existing | existing | read-only context | n/a | `students.view` | 2 | COMPLETE |
| Guardian context (1..N, no money) | existing | existing | guardian section | n/a | `students.view` (§18.9) | 3, 4, 5 | COMPLETE |
| Arabic identity preserved | existing | existing | `lang/dir` throughout | n/a | inherited | 6 | COMPLETE |
| Academic path prefill (immutable) | existing (422 on divergence) | existing | cascading names | n/a | 4 catalogue reads | 7 | COMPLETE |
| Placement display + override | existing | existing | `PlacementSummary` | n/a | `admission.view` | 8, 9 | COMPLETE |
| Compatible groups, human-readable | **filter added** | **3 new params** | group table | n/a | `groups.view` | 10, 11 + `TestGroupsAcademicPathFilter` | COMPLETE |
| Teacher shown, never invented | existing | existing | honest absence | n/a | `groups.view`, `teachers.view` | 12 ×2 | COMPLETE |
| No auto group / auto teacher | existing | existing | no such control | n/a | `enrollments.update` for the explicit act | 13, 14 + boundary counts | COMPLETE |
| Status in words | existing | existing | `STATUS_LABELS` (+2 group states) | n/a | inherited | 20 ×5 | COMPLETE |
| Enrollment → Finance handoff | existing | existing | link + pre-flight | n/a | `contract_create` + `invoice_create` | 15 ×3, 16 | COMPLETE |
| Admission ↔ Enrollment traceability | existing | **`student_id` param** | both directions, by name | n/a | `admission.view` | 17 + `TestAdmissionRequestsStudentFilter` | COMPLETE |
| Student 360 chain | existing | existing | `AdmissionTab` + registry | n/a | per-tab codes | 8 `StudentDetail` tests | COMPLETE |
| Tenant isolation | existing | existing | n/a | n/a | enforced server-side | 8 API classes + 2 new | COMPLETE |
| Finance internals (pricing, cadence, discounts, payer) | untouched | untouched | untouched | untouched | untouched | n/a | OUT OF SCOPE (governance) |
| Schedule surface | untouched | untouched | pointer only | untouched | untouched | n/a | OUT OF SCOPE (T-4) |

## 21. Final status

```
ENROLLMENT V2 = COMPLETE

Admission handoff = COMPLETE   — one CTA on a CONFIRMED request, gated by admission.enroll;
                                 the second claim (enrollments.create) named before the click;
                                 CONFIRMED → ENROLLED terminal and treated as terminal.
Guardian context  = COMPLETE   — 1..N as recorded, relationship in words, no rank, link to the
                                 profile, nothing financial derived.
Academic prefill  = COMPLETE   — subject → program → curriculum → level as names, read-only
                                 because the server refuses divergence (§19.3).
Placement         = COMPLETE   — recommendation and override both shown, no score invented,
                                 no rerun, attribution by authority not by name.
Group             = COMPLETE   — server-narrowed, names only, declared capacity range, no uuid,
                                 no auto-creation, assignment a separate explicit command.
Teacher boundary  = COMPLETE   — read from the group's assignments, honest absence, never
                                 assigned by enrolling, no pay data.
Finance handoff   = COMPLETE   — a link the operator takes; one-contract pre-flight; both
                                 claims named; no contract, invoice or payment created.
Student 360       = COMPLETE   — Admission tab closes the chain with one read and duplicates
                                 no screen.
Backend           = COMPLETE   — two read filters added; no new endpoint, command, status,
                                 aggregate or permission code.
API               = COMPLETE   — additive optional parameters only; defaults reproduce the
                                 lists that shipped.
Frontend          = COMPLETE   — single ENROLL STUDENT card with progressive disclosure; no
                                 uuid labels, no raw enum tokens, no technical errors surfaced.
Database          = UNCHANGED  — no schema gap found; no model, column or constraint touched;
                                 no historical data modified.
Migrations        = NONE       — alembic current = heads = b8c9d0e1f2a3.
Tests             = PASS       — backend tests/api: 1023 passed; frontend: 509 passed /
                                 44 files; 11 new backend tests close the ACT-29 filter gap;
                                 all 20 mandated requirements mapped in §15.
Typecheck         = PASS       — tsc -b --noEmit clean.
Lint              = UNAVAILABLE — 'eslint' is not recognized as an internal or external
                                 command; the script exists, the binary is not installed.
STAGED = NONE
COMMIT = NONE
STOP AFTER VERIFICATION.
```



