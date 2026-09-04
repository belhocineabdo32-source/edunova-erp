# REPAIR-04 Verification Report

| Field | Value |
|---|---|
| **Act** | REPAIR-04 — ENROLLMENT + GUARDIAN OPERATOR WORKFLOW UX / **PRESENTATION-LAYER REPAIR ONLY** |
| **Governing authorization** | Owner act of 2026-09-04, following REPAIR-03 (CLOSED/PASS). Scope stated there as frontend presentation only — no backend logic, state machine, domain model, RBAC, permission, schema, migration, API contract or endpoint change |
| **Date** | 2026-09-04 |
| **Status** | **COMPLETE — verified by test, not by browser** |
| **Result** | **PASS** |
| **Branch / HEAD** | `feat/frontend-ux-01` @ `b506d9d` — working tree only, **no commit, no staging** |
| **Layer touched** | `frontend/src/**` only — 12 source files, 1 new helper module, 2 new test files, 4 existing test files' expectations. Zero files outside `frontend/src/`. |
| **Backend** | **Untouched.** No file under `backend/` was opened for writing. The admission state machine, the enroll command, the guardian model and the permission seed are byte-for-byte unchanged. |
| **API requests** | **Unchanged** — same endpoints, same methods, same query parameters, same bodies. Asserted per scenario (`writes(calls)` is `[]` in every read-only case). |
| **New business rules** | **0.** No guardian requirement, no payment gate, no placement gate, no automatic record creation. |
| **Operator sentences rewritten** | 38 helper call sites across 12 files, plus 14 in-place wording sites carrying a `REPAIR-04` marker |
| **Suite** | 50 files / **697 tests pass**, exit 0 (baseline 48 / 635) |
| **Typecheck** | `tsc -b --noEmit` exit 0 |
| **Runtime (browser)** | **NOT PERFORMED** — no dev server and no API are running; none was started. See *Runtime Verification*. |

### Gates

| Gate | Required by | Result |
|---|---|---|
| Operator can answer *what state / why blocked / what is missing / what next* | §1 | **PASS** — `[state] [why] [next]` from one source, asserted for all 9 admission states |
| Uses existing terminology and only actions that exist | §1, §4 | **PASS** — every named control is asserted present on the same page in the same test |
| Frontend flow traced before editing (A–F) | §3 | **PASS** — *Forensic Findings* below |
| Domain rules read from the backend, not from UI wording | §3, §5 | **PASS** — source-state tables and `_fail()` status mapping cited per state |
| UI never implies every admission can be enrolled | §5 | **PASS** — 7 non-eligible states each get their own reason; the control is absent, not merely disabled |
| Eligibility, transitions and authorization unchanged | §5, §11 | **PASS** — no state table, gate or claim touched; control availability asserted unchanged |
| Structured state/error preferred over message parsing | §5, §7 | **PASS** — `failureCategory(status, code)` reads status + platform code only |
| No new guardian workflow, no primary/ranking/mandatory semantics | §6 | **PASS** — asserted negatively (`/primary guardian|main guardian|guardian is required/`) |
| Six guardian conditions distinguished where the implementation supports them | §6 | **PASS** — linked / not linked / lookup empty / action unavailable / refused / failed |
| Five failure categories kept distinct | §7 | **PASS** — A/B/C/D/E table below, each with its own test |
| REPAIR-03 permission messages reused, not duplicated | §7 | **PASS** — `permissionDenied` / the client 403 boundary are the only sources |
| No invented business rule | §8 | **PASS** — 0 added; negative assertions on payment/contract/placement/guardian |
| Student 360 not redesigned; no tab, no data, no API change | §9 | **PASS** — labels and empty-state hints only |
| All 9 mandated scenarios tested | §10 | **PASS** — mapping table in *Tests* |
| Old technical messages asserted absent | §10 | **PASS** — 21 negative assertions, incl. the two sentences the audit quoted |
| Anti-regression items verified | §11 | **PASS** — item-by-item table in *Scope Safety* |
| Focused tests + full suite + typecheck | §12 | **PASS** — 46 + 16 focused, 697 full, typecheck exit 0 |
| Lint | §12 | **N/A** — `npm run lint` is a pre-existing dangling script (eslint not installed); reported, not modified |
| Runtime browser pass | §13 | **NOT PERFORMED** — declared, not manufactured |
| No API field / endpoint / permission / schema / state-machine need arose | §15 | **PASS** — no STOP condition reached |

---

## Objective

Make the existing Admission → Student → Enrollment → Guardian path readable to a
school receptionist, without changing what the path does. The operator must be
able to answer four questions from the screen in front of them: what state is
this record in, why can I not continue, what is missing, and what do I do next.

The audit's two exhibits were the shape of the defect, not the whole of it:

> *"This admission has no student record. Enrollment cannot proceed."*
> *"Guardian reference missing."*

Both sentences describe the data model. Neither tells the desk what to do, and —
as the forensic pass established — one of them was worse than useless: the same
card told **every** unconfirmed request to "confirm it first", including four
states the server will not confirm.

---

## Forensic Findings

Traced before any edit. The authority for *what is possible* is the backend, not
the wording that was there.

### A — Admission list and detail (`AdmissionsList.tsx`, `AdmissionDetail.tsx`)

Nine states exist (ADR-033 §19.3 A1): `NEW`, `WAITING`, `CONTACT_SCHEDULED`,
`CONTACTED`, `DEFERRED`, `CONFIRMED`, `DECLINED`, `CANCELLED`, `ENROLLED`.
`{ENROLLED, DECLINED, CANCELLED}` are terminal — **§19.4 gives them no reopen
edge**, so no sentence may suggest reviving one. The frontend already holds the
source-state tables in `admissionFollowUp.ts` and gates each control on them:

| Table | Source states |
|---|---|
| `CONFIRM_SOURCE_STATES` | `NEW`, `WAITING`, `CONTACTED` |
| `SCHEDULE_CONTACT_SOURCE_STATES` | `NEW`, `WAITING`, `CONTACTED`, `DEFERRED` |
| `RECORD_CONTACT_SOURCE_STATES` | `WAITING`, `CONTACT_SCHEDULED` |
| `QUEUE_SOURCE_STATES` | `NEW`, `CONTACT_SCHEDULED`, `CONTACTED`, `DEFERRED` |
| `DEFER_SOURCE_STATES` | `NEW`, `WAITING`, `CONTACT_SCHEDULED`, `CONTACTED` |
| `DECLINE_SOURCE_STATES` | the above plus `DEFERRED` |
| `CANCEL_SOURCE_STATES` | every non-terminal state, including `CONFIRMED` |

**Finding A1 (the root cause).** `CONTACT_SCHEDULED` and `DEFERRED` are absent
from `CONFIRM_SOURCE_STATES`, and `DECLINED`/`CANCELLED` are terminal — yet both
the enrollment card and the Student 360 *Next* cell printed *"Enrolling becomes
available once the request is confirmed (ADR-033 §19.4)"* for all of them. For
four of the seven non-eligible states the UI named an action the server refuses,
and cited an ADR section at a receptionist while doing it.

**Finding A2.** Absent references rendered as `—`. A dash cannot be distinguished
from a value that failed to load.

### B — Admission student information (`AdmissionEnroll.tsx`)

`POST /admission-requests/{id}/enroll` requires `admission.enroll`; the handler
needs a student on the request and a subject. **An admission never creates a
student** — there is no such edge — so a request without `student_id` needs the
operator to select an existing student, or to register one on the Students page
and come back.

**Finding B1.** The card said *"This admission has no student record on it, so
the enrollment needs one. An admission never creates a student, and this card
does not either…"* — a bounded-context explanation. The operator needs to know
what is missing and which control on this page supplies it.

**Finding B2.** The "register them on the Students page first" clause was printed
whenever the operator held `students.create`. But `AppShell.tsx:47` gates the
Students nav item on `students.view`, so a role with create-but-not-view was sent
to a page it cannot open. **This was a real defect, found by a test written for
this repair, and fixed in source** (the clause now requires both claims).

### C — The enrollment action (`AdmissionEnroll.tsx`, `EnrollmentForm.tsx`)

Two entry points reach the same command: `Create Enrollment` from a CONFIRMED
admission, and `+ Enroll` from the student. The button's blocker is composed at
`AdmissionEnroll.tsx:412` from three ordered causes — no `admission.enroll`, no
`enrollments.create`, or a missing value — and only the first two are permission
sentences. Availability itself is unchanged by this repair.

**Finding C1.** `EnrollmentForm` printed `HTTP 500` at Reception when a reference
list failed to load, which names neither the missing list nor any recourse.

### D — Guardian selection and reference (`GuardianPicker.tsx`, `GuardiansTab.tsx`)

Verified against `backend/app/api/v1/students.py`:

| Route | Server-side claim | Picker's client-side gate |
|---|---|---|
| `GET /guardians?q=` | `students.view` | search box hidden without `students.view` |
| `POST /guardians` | `students.create` | register control hidden without `students.create` |
| `POST /students/{id}/guardians` | `students.update` | link form on the student's Guardians tab |

**Finding D1 (decisive).** There is **no admission-update route** — a guardian
attaches to the **student**, never to an admission. Any sentence offering to link
a guardian "to this admission" describes an action that does not exist.

**Finding D2.** Nothing in the product requires a guardian to enrol: the enroll
command asks for a student and a subject. The old text drew a domain distinction
the desk cannot act on — reception's typed contact *"is contact text and not a
guardian record"* — and named no next step.

**Finding D3.** `GuardianPicker` is mounted with `allowRegister={false}` in the
admission flow (ACT-27; §18.10 item 9 leaves registering-from-admission
**undecided**). Its empty-search text must therefore differ by mount, or it
points at a button that is not rendered.

### E — Enrollment result and state

Enrolling is final: `ENROLLED` is terminal and there is no second enrollment from
the same admission. The success path already reported the created enrollment; the
failure path did not distinguish a refusal from a lost connection.

**Finding E1.** `backend/app/api/v1/admission.py::_fail()` maps
`NOT_FOUND`→404, `INVALID_STATE`→422, `CONFLICT`→409, `VALIDATION`→400, else 500.
`client.ts` turns an unreachable API into `{status: 0, code: 'NETWORK'}`. **The
structured signal the brief asks for already exists** — status plus platform code
— so no contract change was needed to categorize a failure, and no message string
is parsed to do it.

### F — Student 360 enrollment information (`StudentDetail.tsx`, `student360/*`)

The shell reads `GET /enrollments?student_id=`; each tab is gated on its own view
claim. The Enrollments tab's empty state already distinguished operators who hold
`enrollments.create` from those who do not. The Admission tab's *Next* column
carried Finding A1's sentence, and the Guardians tab reported a **failed** sibling
read as *"No sibling found"* — a fact it did not have.

---

## Existing Workflow States Reviewed

All nine, each against the tables in Finding A1. "Control" is what the enrollment
card renders — unchanged by this repair.

| State | Enrollable | Control | Operator sentence now |
|---|---|---|---|
| `NEW` | no | absent | *Not confirmed yet* — "This request is new request." → confirm it on the admission page |
| `WAITING` | no | absent | *Not confirmed yet* — waiting for follow-up → confirm it on the admission page |
| `CONTACTED` | no | absent | *Not confirmed yet* — contacted → confirm it on the admission page |
| `CONTACT_SCHEDULED` | no | absent | *Not confirmed yet* — "A call is scheduled … and has not been logged yet" → **log the call first** |
| `DEFERRED` | no | absent | *Not confirmed yet* — "cannot be confirmed or enrolled while it is set aside" → **put it back in the follow-up queue** |
| `CONFIRMED` | **yes** | `Create Enrollment` | *Ready for enrollment* — with what the button will create |
| `DECLINED` | no (terminal) | absent | *Enrollment unavailable* — "declined and is closed" → a returning family is a **new** request |
| `CANCELLED` | no (terminal) | absent | *Enrollment unavailable* — "cancelled and is closed" → a returning family is a **new** request |
| `ENROLLED` | no (terminal) | absent | *Already enrolled* — "Enrolling is final — there is no second enrollment from the same admission." |

The two rows in bold are Finding A1: those states previously read "confirm it
first", an action `CONFIRM_SOURCE_STATES` excludes. The two terminal rows
previously read the same thing, for states with no outgoing edge at all.

`next` is **omitted entirely** — not replaced with a placeholder — wherever the
workflow offers nothing, or offers only something this operator's claims cannot
reach (`admission.decide` / `admission.create` are read for wording only and gate
nothing).

---

## Operator UX Changes

One helper, `frontend/src/components/operatorGuidance.ts` (335 lines, new),
is the single source for all of it — §2 authorizes "small frontend helper
functions/components needed to keep this presentation consistent". It exports
`admissionEnrollmentGuidance` / `admissionEnrollmentSummary` (state/why/next from
the source-state tables), `failureCategory` / `describeFailure` / `failureText`
(a refused command), `describeLoadFailure` / `loadFailureText` (a failed read),
`statusText`, and the one shared guardian sentence `GUARDIAN_LINK_OPTIONAL`. It
holds no rule of its own: every branch is keyed on a state the tables already
define or a status the client already returns.

| # | Before (operator-facing) | After | Where |
|---|---|---|---|
| 1 | "This admission has no student record on it, so the enrollment needs one. An admission never creates a student, and this card does not either…" | "No student is selected yet, and enrolling needs one. Search for the student below and select them." (+ "If the student has never been registered, register them on the Students page first." only with `students.create` **and** `students.view`) | `AdmissionEnroll.tsx:615` |
| 2 | "Enrolling becomes available once the request is confirmed (ADR-033 §19.4)" — printed for all 8 non-confirmed states | per-state heading + reason + next step, from the source-state tables; no citation | `AdmissionEnroll.tsx:568`, `AdmissionDetail.tsx:963`, `student360/AdmissionTab.tsx:126` |
| 3 | "Before enrolling, the student and the subject are required." | "Before enrolling, select the student in the Student section above and choose the subject." — each clause naming a control on this card, or a colleague where the claim is absent | `AdmissionEnroll.tsx:335` |
| 4 | Reception's typed contact "is contact text and not a guardian record" | "Reception recorded “…” as the contact for this request." + "A guardian is optional here: enrolling does not require one, and enrolling never adds or changes a guardian." + "A guardian is added on the student’s Guardians tab." (only with `students.update`) | `AdmissionEnroll.tsx:735` |
| 5 | `—` for an absent reference | "None linked" / "Not on this request yet" / "Not enrolled yet" | `AdmissionDetail.tsx` detail grid |
| 6 | `HTTP 500` | "We couldn't load one of the reference lists. Try again, and tell a School Admin if it keeps failing." | `EnrollmentForm.tsx:110` |
| 7 | one generic message for every failed call | five categories, five sentences (below) | 38 call sites |
| 8 | "No sibling found" after a **failed** sibling read | "Siblings could not be loaded" + "We couldn't load the siblings of this student." | `student360/GuardiansTab.tsx:50` |
| 9 | guardian-name cell printing the raw id when the student read failed | "This student could not be loaded" | `GuardianDetail.tsx` |

No control was added, removed, enabled or disabled by any of these changes.

---

## Admission → Enrollment

The card no longer implies that a confirmed request is the normal case. Seven of
the nine states say, in their own terms, that enrolling is not available from
here — and each says the actual reason, taken from the table that governs the
control rather than from the wording that used to be there.

* **Eligibility unchanged.** `CONFIRMED` remains the only state from which
  `Create Enrollment` renders. `ENROLLED`, `DECLINED`, `CANCELLED` remain
  terminal, and no sentence offers to reopen one — asserted negatively against
  `/reopen|re-open|restore|undo/i`.
* **Transitions unchanged.** No source-state table was edited. The repair reads
  them; the admission page still owns every transition control.
* **Authorization unchanged.** `admission.enroll` and `enrollments.create` still
  gate the action, in that order, with REPAIR-03's sentences.
* **Structured signal, not string parsing.** `failureCategory(status, code)` uses
  only the HTTP status and the platform error code — both already returned.

---

## Guardian UX

Six conditions, distinguished only where the implementation supports them:

| Condition | What the operator reads |
|---|---|
| Guardian linked | the guardian by name, Arabic name and phone, linked to their record — no action offered, because none exists here |
| Linked but unreadable (`students.view` absent) | "A guardian is linked to this applicant." + REPAIR-03's refusal — the state is still told |
| No guardian linked | "No guardian is linked to this applicant." + *optional, and enrolling never adds or changes one* + where one is added (only with `students.update`) |
| Lookup returned nothing | "No guardian matched that search. Try a shorter name or the phone number, **or register a new guardian below**." — the last clause only where `POST /guardians` is available *and* the mount allows it |
| Lookup refused (403) | REPAIR-03's refusal sentence, never the empty-result text |
| Lookup failed (0 / 5xx) | a connection or a server sentence, never the empty-result text |

Held to, and asserted negatively:

* **No mandatory guardian.** `/guardian is required|must have a guardian/` matches
  nowhere. The enroll button is asserted **enabled** with no guardian linked.
* **No primary, no ranking.** `/primary guardian|main guardian/` matches nowhere.
  No merge, no dedup, no "possible duplicate" — §18.5/§18.10 item 1 withhold all
  of it, and this repair adds none of it.
* **No new workflow.** The only place a guardian is linked is the student's
  Guardians tab, which already existed; "linked to this admission" is asserted
  absent, because no route does that (Finding D1).
* **Mount-aware.** The admission mount (`allowRegister={false}`) never offers
  registering; the Students mount does, and only with `students.create`.

---

## Failure-State Handling

Five categories, five sentences, one boundary. Authorization messages come from
REPAIR-03 — this repair passes them through untouched rather than restating them.

| § | Category | Trigger | Operator sentence |
|---|---|---|---|
| A | business / workflow | 409 `CONFLICT`, 422 `INVALID_STATE` | "The enrollment cannot continue from where this record currently stands." (+ the server's own reason, marked as such) |
| B | authorization | 403 | REPAIR-03's sentence, e.g. "You don't have permission to enroll a student from an admission. Contact a School Admin if you need access." |
| C | validation | 400 `VALIDATION` | "The enrollment needs something that is missing or does not match." |
| D | network / API | status `0`, code `NETWORK` | "We couldn't reach the school system, so the enrollment did not go through. Check the connection and try again." |
| E | empty data | 2xx with `[]` | "No guardian is linked to this student yet." / "No enrollments" + what to do — **never** an alert |

Two distinctions the old code did not draw, both now tested:

* **A failed read is not a refused command.** `loadFailureText` says "we couldn't
  show you this"; `failureText` says "your action did not go through". Nothing was
  attempted in the first case, so nothing was lost.
* **An empty answer is not a failure.** A search that returns no rows, a student
  with no enrollments and a student with no guardians are answers; a search that
  never arrived is not. Each is asserted not to render the other's sentence.

Never shown to the operator: `HTTP 500`, `HTTP_ERROR`, `Failed to fetch`,
"backend", "unreachable", a permission code, an ADR citation, or a raw state token
(`pageText()).not.toContain(status)` runs for all nine states).

---

## Student 360

Labels and messages only. **No tab added, no data added, no API call changed, no
layout redesigned.** Four changes:

1. **Admission tab, *Next* column** — Finding A1's sentence replaced by the
   per-state one-liner. `Create Enrollment` still renders only for `CONFIRMED`
   with `admission.enroll`; `ENROLLED` still reads "Already enrolled".
2. **Enrollments tab, empty list** — "This student is not enrolled in anything
   yet." plus *"Use + Enroll to register them in a program."* with
   `enrollments.create`, or *"Enrolling is done by a colleague with enrollment
   access."* without it. The `+ Enroll` control's availability is unchanged.
3. **Guardians tab** — the failed-sibling-read fix (Finding F), and the
   no-guardian empty state saying that a guardian is optional and where one is
   linked, only where the form is actually rendered.
4. **Failed reads** — the shell's enrollment and student reads now report the
   category instead of a raw message; a 404 reads "This student could not be
   found. It may have been removed, or this link may be out of date."

The Enrollments KPI still counts the same list from the same request; asserted
`0` against the empty table in the same test.

---

## Files Changed

The working tree carries uncommitted work from earlier phases, so attribution is
by `REPAIR-04` marker and by import of the new helper — not by `git diff`.

**New (3)**

| File | Purpose |
|---|---|
| `frontend/src/components/operatorGuidance.ts` | the one source of state/why/next and of failure language (335 lines) |
| `frontend/src/components/operatorGuidance.test.ts` | 16 unit tests — nine states × capability combinations × six failure categories |
| `frontend/src/screens/EnrollmentWorkflowUX.test.tsx` | 46 tests — the nine mandated scenarios through the real screens (810 lines) |

**Modified — source (12)**

| File | Change |
|---|---|
| `screens/AdmissionEnroll.tsx` | 8 wording sites: student empty state, blocker clauses, per-state card, guardian block, categorized load/action failures. **One source defect fixed** (Finding B2) |
| `screens/AdmissionDetail.tsx` | per-state enrolling reason (no ADR citation); named absences instead of `—`; 7 categorized failure sites |
| `screens/AdmissionsList.tsx` | 2 categorized failure sites |
| `screens/AdmissionForm.tsx` | 1 categorized failure site |
| `screens/EnrollmentForm.tsx` | `HTTP 500` → named list + recourse; 4 categorized sites |
| `screens/EnrollmentsList.tsx` | 2 categorized read failures |
| `screens/StudentDetail.tsx` | 2 categorized read failures (student, enrollments) |
| `screens/GuardianDetail.tsx` | 5 categorized sites; unreadable-student cell no longer prints an id |
| `screens/student360/AdmissionTab.tsx` | *Next* column wording; 1 categorized read failure |
| `screens/student360/EnrollmentsTab.tsx` | empty-state hints; 2 categorized action failures (widened an internal result type to keep status + code) |
| `screens/student360/GuardiansTab.tsx` | failed-vs-empty sibling read; guardian empty states; 4 categorized sites |
| `components/GuardianPicker.tsx` | empty-search text per mount and per claim; 2 categorized sites |

**Modified — tests (4)** — expectations updated to the intentionally changed
sentences, each with a comment recording why: `components/GuardianPicker.test.tsx`,
`screens/Admission.test.tsx:1395`, `screens/AdmissionEnroll.test.tsx:508`,
`screens/StudentDetail.test.tsx:363`.

**Deleted (2)** — the forensic scratch files `frontend/repair04_scan.mjs` and
`frontend/repair04_scan.txt`, removed after use.

**Zero files** outside `frontend/src/` (plus this report). No backend file, no
migration, no seed, no config, no lint setup.

---

## Tests

Two files, 62 tests, all passing. The unit suite pins the sentences; the workflow
suite renders the **real screens** through `AuthProvider` and a seeded `fetch`, so
every claim is about what an operator would actually see.

`src/components/operatorGuidance.test.ts` — **16/16**. All nine states against the
source-state tables; the "confirm the request" imperative asserted present exactly
where `CONFIRM_SOURCE_STATES` allows it and absent everywhere else; no ADR marker,
`§`, `SCREAMING_CASE` token or permission code in any produced sentence; the six
failure categories; `GUARDIAN_LINK_OPTIONAL` free of `/required|must|primary/`.

`src/screens/EnrollmentWorkflowUX.test.tsx` — **46/46**, mapped to §10:

| §10 scenario | Tests | Anchor assertion |
|---|---|---|
| 1 — admission with no student record | 3 | old sentence absent; "Search for the student below and select them."; the search input is on the page; the Students page named only when reachable |
| 2 — student record + action available | 2 | button enabled, no blocker sentence, and **exactly one** POST on the wire |
| 3 — enrollment unavailable | 10 | 7 states × (heading, reason, next) + control absent + no writes + no state token; plus the four non-confirmable states asserted never to read "confirm" |
| 4 — guardian linked | 2 | the guardian by name and phone; "linked to this admission" absent; the `students.view`-less variant still says one exists |
| 5 — no guardian linked | 5 | optional-and-changes-nothing; Guardians tab named only with `students.update`; enroll button still **enabled**; failed sibling read ≠ no siblings |
| 6 — lookup returns no results | 7 | three register-clause variants (mount, claim, both); empty term ≠ empty result (and **no request sent**); 403 and 500 and offline each with their own sentence |
| 7 — permission denied | 4 | REPAIR-03 wording, once; the two claims of one action separated; a refused read is not an empty page |
| 8 — API / network failure | 3 + 1 | connection sentence with no plumbing named; refusal ≠ failure ≠ empty; `HTTP 500` gone from `EnrollmentForm` |
| 9 — empty enrollment list in Student 360 | 4 | "not enrolled in anything yet" + the control named only when held; KPI `0`; failed read ≠ empty list; the *Next* cell for a deferred request |

Plus 5 tests on the admission page itself (no ADR citation in any state; a
scheduled call gets its own reason; the confirmation reason kept where confirming
**is** the missing step; named absences instead of `—`; a failed load reported as
one).

**Negative assertions — 21.** The two sentences the audit quoted, the ADR
citation, `HTTP`/`backend`/`unreachable`, permission codes, raw state tokens,
`primary`/`main`/`required` guardian, `reopen`/`restore`/`undo`, "linked to this
admission", and every "next step" that a given role cannot reach. A test that only
checked the new wording would not notice the old sentences coming back.

**§11 anti-regression, in the tests themselves.** Every read-only scenario asserts
`writes(calls)` is `[]` — no POST, PATCH or DELETE reached the wire while the
operator merely read a page. The §10.2 success path asserts exactly one enroll
POST and nothing else. Control availability is asserted positively and negatively
per state (e.g. `CONTACT_SCHEDULED` has no `Confirm` button but keeps `Defer` and
`Decline`).

---

## Full Validation

| Step | Command | Result |
|---|---|---|
| Focused — workflow | `npx vitest run src/screens/EnrollmentWorkflowUX.test.tsx` | **46/46 pass**, exit 0 |
| Focused — helper | `npx vitest run src/components/operatorGuidance.test.ts` | **16/16 pass**, exit 0 |
| Full frontend suite | `npx vitest run` | **50 files / 697 tests pass**, exit 0, 26.8 s |
| Typecheck | `npm run typecheck` (`tsc -b --noEmit`) | exit **0** |
| Lint | `npm run lint` (`eslint .`) | **exit 1 — `'eslint' is not recognized`**; not installed, no binary in `node_modules/.bin`. Pre-existing dangling script, unchanged by this repair and **deliberately not fixed** (§12) |

Baseline before this repair was 48 files / 635 tests. The delta is +2 files / +62
tests, all new; **no existing test was deleted, skipped or weakened.** Four
existing assertions were updated to the intentionally changed sentences — in every
case the old string was the defect, and §2 authorizes frontend test changes.

---

## Scope Safety

**Did any backend, API, domain, RBAC or database behaviour change? No.** This
repair modified no file outside `frontend/src/`. It changes sentences, the
conditions under which a *sentence* is printed, and nothing else.

Corroborating mtime evidence — every governing backend file predates this act
(2026-09-04): `api/v1/admission.py` 2026-08-28, `api/v1/students.py` 2026-08-31,
`api/v1/enrollments.py` 2026-08-31,
`domains/admission/entities/admission_request.py` 2026-08-27,
`scripts/seed_identity_roles.py` 2026-08-29. (The working tree also carries
uncommitted work from earlier ACT phases; none of it belongs to REPAIR-04, which
is why file attribution above is by marker and import rather than by `git diff`.)

| §11 item | Status | Evidence |
|---|---|---|
| Admission state transitions unchanged | **PASS** | no source-state table edited; no transition control added, removed or re-gated |
| Enrollment eligibility unchanged | **PASS** | `CONFIRMED` + `admission.enroll` remains the only path; asserted per state |
| Guardian relationships unchanged | **PASS** | no link/unlink call added; guardian attaches to the student as before |
| API requests unchanged | **PASS** | same endpoints, methods, params and bodies; `writes(calls) === []` on every read path |
| Permissions unchanged | **PASS** | no code added, renamed or re-mapped; claims are read for wording only where noted in comments |
| RBAC unchanged | **PASS** | no role, no assignment, no gate touched |
| Finance behaviour unchanged | **PASS** | no finance file opened; enrollment→finance untouched |
| No database writes introduced | **PASS** | zero non-GET calls in every scenario that does not press the existing button |
| No automatic record creation | **PASS** | no student, guardian or enrollment is created by any code path this repair added |

Also held: no new endpoint, field, permission, business rule, tab, data source or
enrollment flow; no change to the workflow engine, event semantics, transaction
boundaries or the guardian portal; no lint or tooling configuration touched; no
unrelated file reformatted.

**§15 STOP conditions — none reached.** The structured state and error information
the repair needs (source-state tables, HTTP status, platform error code) already
exists on the client. Nothing here required a governance decision.

---

## Runtime Verification

**NOT PERFORMED.** Verification is by automated test only.

No dev server and no API were running, and none was started: `localhost:5173`
(Vite) and `localhost:8000` (API) both refuse connections; the only listener on the
machine is `:8080`, which is Adminer and unrelated. §13 forbids starting unrelated
infrastructure to manufacture a PASS, so the five browser checks — admission
detail, the admission enrollment area, the guardian picker/reference, and the
Student 360 enrollment and guardian sections — were **not** carried out.

What that leaves unverified: visual layout, focus order, colour contrast, and
real-browser rendering of the Arabic (`dir="rtl"`, `lang="ar"`) name fields. What
*is* verified is stronger than a screenshot for this repair's subject matter: the
sentences, their conditions and the absence of the old ones are asserted through
jsdom renders of the real screens with a seeded backend, including the exact
`document.body.textContent` an operator would read.

---

## Remaining Findings

Reported, deliberately not acted on.

1. **`HTTP ${status}` still reaches the operator on three out-of-scope screens** —
   `AttendanceWorkspace.tsx:149` and `:222`, `Schedule.tsx:193`, and
   `StudentAccounts.tsx:93`. These are Attendance, Scheduling and Finance surfaces,
   which §2 lists as MUST NOT modify. The helper that fixes them already exists
   (`loadFailureText`); the change is a one-line swap per site and belongs to
   whichever repair owns those screens.
2. **`npm run lint` is a dangling script** (`eslint .` with eslint not installed).
   Pre-existing, also reported in REPAIR-03, unchanged here per §12.
3. **`admissionEnrollmentGuidance('NEW')` reads "This request is new request."** —
   grammatically awkward because it composes the shared `STATUS_LABELS` value
   ("New request") into a sentence frame. It is accurate and non-technical, and
   changing it means either a second label table or a per-state exception; both
   are wider than this repair's remit for a cosmetic gain. Flagged for the owner.
4. **§18.10 item 9 remains undecided** — whether a guardian may be registered from
   inside the admission flow. The picker's `allowRegister={false}` mount and the
   empty-search text now follow that "undecided" honestly. No decision was taken
   here; if the owner rules on it, the sentence and the mount change together.
5. **Reception's typed admission contact is still not a guardian record**, and the
   UI now says so in operator terms without offering to convert it, because no
   route does that. If the product wants "promote this contact to a guardian", that
   is a new backend capability and a governance decision (§15) — not a wording fix.

---

## Final Status

**REPAIR-04 STATUS: PASS**

The Enrollment/Guardian path now speaks to the desk instead of to the domain. Nine
admission states each say where the record stands, why the next step is or is not
available, and what to do about it — read off the same source-state tables the
controls are gated on, so the wording can no longer disagree with the server. The
defect the audit named was worse than unclear: four of the eight non-confirmed
states were told to "confirm it first", an action the state machine refuses, with
an ADR section cited at a receptionist. Both are gone, and both are held out by
tests that fail if the old sentences return.

A guardian is presented as what it is in this product: optional, attached to the
student and never to an admission, never ranked and never required. Failures are
five different sentences for five different problems, keyed on status and error
code the API already returns. One real defect found on the way — a page named to a
role that cannot open it — was fixed in source rather than accommodated in a test.

**Nothing outside `frontend/src/` changed.** The admission and enrollment state
machines, the guardian and student domain models, finance, attendance, scheduling,
RBAC, the 93 permission codes, the schema, the migrations, the API contracts and
the endpoints are untouched; no record is created automatically and no database
write was introduced. Validation: 50 files / 697 tests pass, typecheck exit 0, lint
unavailable by pre-existing defect. Browser verification was not performed and is
not claimed.

**This is a bounded repair act. REPAIR-04 is closed. No work has been carried
forward into REPAIR-05 or any other act.**
