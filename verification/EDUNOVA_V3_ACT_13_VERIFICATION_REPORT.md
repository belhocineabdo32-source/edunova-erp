# ACT-13 — Surface the repaired Admission record — VERIFICATION REPORT

**Act** ACT-13 — surface the repaired Admission record
**Plan** `verification/EDUNOVA_V3_MASTER_IMPLEMENTATION_PLAN.md` §679–696, execution order **item 7**, scope **M**
**Class** READY — plan field 5: *"Owner decisions required: **None.** Each field this act displays was authorized by the act that created it."*
**Gate** ACT-04, ACT-05 and ACT-06 — **all three landed** before this act began (verified by code inspection, §3 below)
**Product Truth basis** `verification/EDUNOVA_PRODUCT_TRUTH_V3.md` §3.3, §7 E-4, §23 **P-06**, **P-07**, **P-11**; §30 safe-list items 3, 4, 6, 7, 8 **and the caution attached to them**
**Date** 2026-08-28
**Status** **COMPLETE — verified**
**Migration head** `b8c9d0e1f2a3` — **unchanged** (plan field 9: no database or migration changes)
**Backend changes** **none** (plan field 7) — no file under `backend/` was opened for writing
**Permissions** **none new** (plan field 10) — zero new permission codes

---

## 1. The four gates

| Gate | Command | Result | ACT-15 close | Delta |
|---|---|---|---|---|
| 1 — backend suite | `python -m pytest -q` (in `backend/`) | **4270 passed, 4 skipped** (792.08s) | 4270 / 4 | **0** |
| 2 — frontend typecheck | `npx tsc --noEmit` | clean, no output | clean | **0** |
| 3 — frontend tests | `npx vitest run` | **43 files, 442 tests passed** (22.80s) | 43 / 428 | **+14 tests** |
| 4 — single alembic head | `python -m alembic heads` | **`b8c9d0e1f2a3 (head)`** — one head | `b8c9d0e1f2a3` | **0** |

The backend delta is the load-bearing one. ACT-13 is a frontend act by construction — field 7 says *"None. Everything it displays was delivered by ACT-04, ACT-05 and ACT-06"* — so an unchanged backend count is the evidence that the act stayed inside its own layer. Anything else would mean the frontend had needed a contract that did not already exist, which would have made this a different act requiring a different authorization.

The +14 on gate 3 is entirely `src/screens/Admission.test.tsx` (46 → 60 tests). No test file was added; no existing test was deleted, skipped or weakened. Exactly one existing assertion was **changed** rather than added, and §5.2 records why.

---

## 2. Why this act was still open

ACT-13 was **skipped in the execution run, not blocked**. A code-marker audit across execution-order items 1–16 found every act carrying between 1 and 25 files bearing its marker — and `ACT-13` carrying **zero**. It is class READY with no owner decision required and no governance gate, so nothing was waiting on it: it had simply been passed over while the acts around it landed.

Its three prerequisites were verified present before any code was written, because field 13 makes them hard dependencies (*"ACT-04, ACT-05 and ACT-06 must all land first"*):

| Prerequisite | What ACT-13 needed from it | Evidence |
|---|---|---|
| ACT-04 | the Arabic pair on the request | `backend/app/schemas/admission.py:33–34` (create) and `:63–64` (response) — `first_name_ar: str \| None = Field(default=None, max_length=100)` |
| ACT-05 | forward traceability to the enrollment | `backend/app/schemas/admission.py:74` and `:117` — `enrollment_id: str \| None = None` |
| ACT-06 | the note **read** endpoint | `backend/app/api/v1/admission.py:878–899` — `GET /admission-requests/{request_id}/notes`, `response_model=list[AdmissionNoteResponse]`, gated on `admission.view` |

So the backend contract was complete and the gap was entirely in the presentation layer. Three concrete absences were confirmed by search before implementation:

1. `AdmissionForm.tsx` — no `_ar`, no `dir=`, no `lang=`. The Arabic pair ACT-04 added **could not be captured at all**.
2. `AdmissionDetail.tsx` — no Arabic display; no note history; and the enrollment cell was a link to the whole list (`<Link to="/enrollments">View in enrollments</Link>`), not to the enrollment.
3. `client.ts` — `AdmissionRequest` and `AdmissionCreatePayload` both lacked `first_name_ar`/`last_name_ar`, so the fields were unreachable from TypeScript even had a screen wanted them; and there was **no** `listAdmissionNotes` — ACT-06's read half had no client at all.

---

## 3. Files touched

| File | Lines | What changed |
|---|---|---|
| `frontend/src/api/client.ts` | 1880 | `first_name_ar`/`last_name_ar` on `AdmissionRequest` and `AdmissionCreatePayload`; new `AdmissionNote` interface; `addAdmissionNote` retyped to it; new `listAdmissionNotes(id)` |
| `frontend/src/screens/AdmissionForm.tsx` | 303 | the two RTL Arabic inputs, their state, their prefill and their place in the payload |
| `frontend/src/screens/AdmissionDetail.tsx` | 540 | Arabic secondary line; forward enrollment link with a resolved label; the note-history card |
| `frontend/src/screens/EnrollmentsList.tsx` | 150 | `?enrollment_id=` narrowing — the target of the forward link (§4.2 explains why this fifth file was necessary) |
| `frontend/src/screens/Admission.test.tsx` | 1320 | 14 new tests, one changed assertion, and four mock additions |

Five files. Field 8 names three; §4.2 records why the fourth is a consequence of field 8's own wording and not an expansion of scope, and the fifth is the test file, which field 11 requires.

**Nothing under `backend/` was written.** Field 7 says the backend needed no change, and it did not: every value this act displays was already on the wire.

---

## 4. Field 8, item by item

### 4.1 The Arabic name — capture and display

Field 8 asks for *"Arabic name inputs with `dir="rtl" lang="ar"`, following the four existing Student surfaces."* The precedent was read rather than guessed: `StudentForm.tsx:273,277` (`<input id="first_name_ar" className="input" dir="rtl" lang="ar" maxLength={100} …>`), `StudentDetail.tsx:141–142`, `StudentAccounts.tsx:285` and `RegistrationWizard.tsx:377–378`. The new inputs are attribute-for-attribute the same, including the Arabic labels `الاسم بالعربية` and `اللقب بالعربية`, so the two screens do not diverge on the same field.

**P-07 is the constraint that shaped the implementation, not a caveat added afterwards.** P-07 forbids deriving Arabic from Latin *in terms* — no transliteration, no auto-fill. Three things follow, and all three are enforced by construction rather than by convention:

1. `firstNameAr`/`lastNameAr` are independent state. No effect watches `firstName`/`lastName`, and no `onChange` writes across the two pairs.
2. There is no derive control of any kind — the act adds no "fill from Latin", "translate" or "romanise" affordance, and a test enumerates the absence.
3. A blank Arabic input sends `null`, not `''`, and not a value built from the Latin pair.

One judgment call is worth recording. The form prefills from `?studentId=`, and that prefill now carries the student's Arabic name across as well. **This is not P-07 derivation**: nothing is generated from the Latin pair; a *stored* Arabic value moves from the student record to the request that references it, exactly as `email` and `phone` already do. A student with no Arabic name prefills blank.

Display follows the `StudentAccounts` pattern rather than the `StudentDetail` one — Latin as the heading, Arabic as an RTL line beneath it — because field 8 says "Latin primary with Arabic secondary" and that is what a primary/secondary pair looks like. The line is rendered only when at least one Arabic value exists, so a Latin-only request shows **nothing** there. That absence is the point: the alternative to showing nothing is showing a guess.

### 4.2 The forward enrollment link — and the fifth file

Field 8 asks for *"a forward link to the enrollment where `enrollment_id` is set"*. What stood there before was a link to `/enrollments` — the whole list — carrying no reference to the enrollment in question. The comment above it said so plainly: *"There is no enrollment detail route, so this points at the list rather than printing the raw id as a label."*

That comment identified a real constraint: `App.tsx:103` registers `/enrollments` and there is no `/enrollments/:id`. Three options were available.

| Option | Rejected / taken | Why |
|---|---|---|
| Leave the list link, relabel it | rejected | It is not a forward link. The operator arrives at a list of every enrollment in the tenant and has to find the row themselves — the reference on the record is discarded at exactly the moment it would be useful. |
| Point at `/enrollments?enrollment_id=…` without honouring the param | rejected | Worse than doing nothing. The URL would claim a narrowing that no code performs, so the operator lands on the full list while the address bar says otherwise. A link that lies is the failure mode this codebase's honesty rules exist to prevent. |
| Point at `?enrollment_id=…` **and** honour it | **taken** | The link carries the reference and the destination uses it. |

So `EnrollmentsList.tsx` gained an `?enrollment_id=` branch: when present it reads `GET /api/v1/enrollments/{id}` — the endpoint `ContractDetail.tsx:36` already uses, gated on the `enrollments.view` the screen already requires — and renders that single row in the same table. This is **narrowing, not a new detail route**: no route was added, no component was created, and the screen keeps one rendering path. It also gained the same "showing one / show all" escape hatch the existing `?group_id=` roster filter offers, because a narrowed view that does not say it is narrowed is its own small dishonesty.

**Why this is not scope expansion.** Field 8's own wording requires it. "A forward link to the enrollment" is unsatisfiable in `AdmissionDetail.tsx` alone, because a link's meaning is half-owned by its destination. The fourth file adds no backend change (field 7 holds), no migration (field 9 holds), no permission code (field 10 holds), and no pipeline state (field 14 holds). It is the minimum edit that makes the third file's link true.

**P-06 is honoured in the label.** The link text is the enrollment *number* (`ENR-2026-0007`), resolved by one read of the owner's endpoint — never the uuid. Where the principal lacks `enrollments.view` the label degrades honestly to `View enrollment — number requires enrollments.view` and the link is **still offered**: the id on the record is a fact, the destination performs its own permission check on arrival, and withholding navigation on a guess about the next screen would hide a legal action.

**Where the reference is absent there is no link at all** — the cell reads `—`. That is field 12's "a request with no enrollment shows no dead link", and it is asserted in both directions rather than once.

### 4.3 The note history

Field 8 asks for *"the note history from the new read endpoint"*. ACT-06 shipped `GET /admission-requests/{id}/notes` and nothing consumed it: the client had `addAdmissionNote` (write) with no read counterpart, so the screen let an operator record notes it could never show them again.

The card is gated on `admission.view`, matching the route's own dependency, and sits **below** the "Add note" box — which is gated on `admission.create`, a different authority. A principal who may read but not write sees the history and no form; a principal with neither sees no card and issues no request.

Three properties make it read-only rather than merely un-edited:

- **No edit and no delete affordance.** Notes are add-only (OD-1), there is no update or delete route behind either control, and an affordance the backend refuses is worse than none. A test enumerates the absent buttons and asserts the card contains no textbox at all.
- **Order is the server's.** `created_at` ascending, unmodified by the client, so the oldest note stays first and the list reads as a record rather than a feed. After a successful add the screen **re-reads** the table rather than pushing the POST response onto the array — an add-only history is only trustworthy if what is shown came back from the table.
- **Empty and unknown are different facts.** `notes === null` means the read has not succeeded and the card says the history could not be loaded; `notes.length === 0` means nothing has been recorded and the card says *that*. Collapsing the two would let a failed read masquerade as an empty history, which on an append-only record is the more damaging of the two errors.

Field 12's "an empty history shows an honest placeholder rather than a blank" is therefore satisfied by a placeholder that distinguishes *which* kind of nothing it is.

---

## 5. Field 11 — the required tests

Field 11 names four. Each maps to named assertions in `frontend/src/screens/Admission.test.tsx`, all inside `describe('AdmissionDetail / AdmissionForm — the repaired record (ACT-13)')`.

| Field 11 requirement | Test | What it proves |
|---|---|---|
| an Arabic name round-trips through the form | `round-trips an Arabic name from the form to the record` | the typed Arabic reaches the POST body verbatim **and** comes back on the detail screen the form navigates to |
| the enrollment link appears only when the reference exists | `shows no enrollment link while the reference is absent` + `links forward to the one enrollment, and arrives on it` | both directions: `—` with no reference; a live link with one |
| notes render | `renders the history in the order the server gave it, appending each note` | two notes, both present, oldest first, second did not replace first |
| an empty history shows an honest placeholder rather than a blank | `shows an honest placeholder for an empty note history` | the sentence is present and no empty table stands in for it |
| RTL attribute assertions matching the Student precedent | `carries the RTL attributes of the Student precedent on both inputs` + `marks the displayed Arabic name as Arabic and RTL` | `dir="rtl"`, `lang="ar"`, `maxLength=100` on both inputs; `dir`/`lang` on the display line; the Latin input stays LTR |

Nine further tests were added beyond the five field 11 names, covering field 12's acceptance criteria and field 14's non-goals as executable assertions rather than review commitments. Fourteen new tests in total.

### 5.1 What was added to the mock, and why each addition was necessary

The test harness needed four extensions, each of which makes a property *observable* rather than merely mocked:

| Addition | Why |
|---|---|
| `noteRows` array; notes `GET` split from `POST` | the mock previously answered `201` with a fixed object for **both** verbs, so a read was indistinguishable from a write. Splitting them lets append-only be observed: `POST` appends, `GET` replays, and a screen that rendered the POST response instead of re-reading would fail the ordering assertion. |
| `admissionArabic`, and `POST /admission-requests` storing what it was sent | makes the round-trip a round-trip. Without it the assertion could only check that the request body was well formed, not that the value survives to the screen. Holding it apart from `admissionRow` also lets a test put a **Latin-only** request on the screen and assert the absence of the secondary line. |
| `GET /enrollments/{ENROLLMENT}` returning `enrollment_number: 'ENR-2026-0007'` | the forward link's label is a resolved human identifier; P-06 forbids the uuid. A test asserts the number is shown **and** that the uuid appears nowhere. |
| `GET /students?…` returning a list | the enrollments screen the link lands on resolves student names for its rows. The fallback answered `{}`, which would have crashed the destination — so the previous mock could not have hosted an arrival test at all. |
| `<Route path="/enrollments">` in the render harness | a link is only proved live by **arriving**. The test clicks it and asserts the destination narrowed to one row. |

### 5.2 The one changed assertion

`enrols in one step after confirmation` previously asserted `getByRole('link', { name: 'View in enrollments' })`. That link no longer exists, because §4.2 replaced it. The assertion was **strengthened rather than relaxed**: it now asserts the resolved label, the exact `href` carrying the enrollment id, and that the uuid appears nowhere on the screen. No other existing assertion was touched, and none was skipped, loosened or deleted.

---

## 6. Field 12 — acceptance criteria

| Criterion | Disposition | Evidence |
|---|---|---|
| No auto-translation, which P-07 forbids in terms | ✅ | `never fills one script from the other, and offers nothing that would` — typing Latin leaves both Arabic inputs empty; typing Arabic leaves Latin unchanged; seven derive-control name patterns are absent; nothing is sent on a keystroke |
| Latin remains required and Arabic optional | ✅ | `keeps Latin required and Arabic optional` — Arabic-only submission is refused client-side with **zero** API calls; Latin-only submission succeeds and sends `first_name_ar: null, last_name_ar: null` (blank and whitespace-only both become `null`, not `''`) |
| A request with no enrollment shows no dead link | ✅ | `shows no enrollment link while the reference is absent` — no link, and the cell reads `—`. Paired with `links forward to the one enrollment, and arrives on it`, which proves the positive case is not merely present but lands correctly |
| The note history is read-only, with no edit or delete affordance | ✅ | `offers no way to edit or delete a note` — six button-name patterns absent, and `queryAllByRole('textbox')` inside the card is `0` |

All four hold, and each is asserted rather than argued.

---

## 7. Field 14 and field 15 — the non-goals, and the risk they guard against

Field 15 is unusually specific: *"This screen is where the blocked workflow is most tempting to approximate. A follow-up date input, or a status dropdown offering `WAITING`, would build the forbidden capability in the one layer nobody thinks of as the domain."*

That risk is real precisely **because** ACT-13 is presentation work. The Admission *record* is unblocked; the Admission *workflow* is blocked by GOV-01. A screen that displays the record correctly is hygiene; a screen that offers one more control becomes the pipeline, and does so in the layer least likely to be reviewed as domain logic. So field 14's non-goals were converted into a test — `adds no pipeline capability while surfacing the record` — rather than left as a promise:

| Field 14 non-goal | How the absence is asserted |
|---|---|
| adds no pipeline state | every `<select>` on the screen is enumerated and none offers **any** of the nine lifecycle statuses. Scoped this way deliberately: ACT-21's decision select legitimately exists, and its six ratified values are disjoint from the status vocabulary, so the check is that no select offers a *status* — not that no select exists |
| no status filter beyond the three that exist | same assertion; no `WAITING`, `CONTACT_SCHEDULED` or `DEFERRED` option is reachable anywhere |
| no follow-up date field | every `input[type="date"]` is enumerated and the list is **exactly** `['Scheduled date (optional)']` — ACT-24's placement input, named rather than tolerated by luck |
| no contact-attempt form | no label matches `/contact\|attempt\|next call/i`; no `record contact` or `schedule contact` button |
| no recommendation panel | no label matches `/recommend/i` outside ACT-24's placement region. The scan excludes that region explicitly, because a *recommended level* is a placement fact ACT-24 shipped, not the ACT-20 demand recommendation this act must not build |
| no management-decision control | ACT-21's control is untouched — ACT-13 added none, removed none, and changed none of its markup |

The strongest evidence for field 15, though, is negative and structural: **this act added no `api.post` call and no mutating handler of any kind.** Its three additions are one `GET` (`listAdmissionNotes`), two display bindings and one `<Link>`. There is nothing in the diff that could move a status, because nothing in the diff writes.

---

## 8. Fields 5, 6, 9, 10, 13 — discharged

| Field | Requirement | Disposition |
|---|---|---|
| 5 — owner decisions | **None.** *"Each field this act displays was authorized by the act that created it."* | Nothing was withheld and nothing was assumed. Each of the three surfaced fields traces to a landed act: Arabic → ACT-04, `enrollment_id` → ACT-05, notes → ACT-06. |
| 6 — ADR/governance | None new; bounded by the §30 caution | Honoured as written: *"Displaying a field that exists is hygiene; displaying a state that does not exist is pipeline work."* §7 above is the audit of that line. |
| 9 — database/migration | None | Head `b8c9d0e1f2a3`, unchanged. No file under `alembic/` was opened. |
| 10 — permissions | None new | Zero new codes. The act consumes four existing ones — `admission.view` (notes), `admission.create` (the form and the add box), `students.view` (guardian resolve, untouched), `enrollments.view` (the enrollment label) — and creates none. |
| 13 — dependencies | ACT-04, ACT-05, ACT-06 must all land first; also after ACT-02 and ACT-03 | All verified present (§2). ACT-02's P-06 discipline is not merely preserved but extended: the enrollment link, which previously carried no identifier at all, now carries a human-readable number and still shows no uuid. |

---

## 9. What ACT-13 leaves undecided

Four things are deliberately still open, and none of them is a defect in this act:

1. **The admission workflow itself.** `WAITING`, `CONTACT_SCHEDULED` and `DEFERRED` remain unreachable from the UI because GOV-01 has not ratified the transitions into them. ACT-13 made the record legible; it did not make the pipeline operable, and §7 is the proof it did not do so accidentally.
2. **A real enrollment detail route.** The forward link narrows `EnrollmentsList` to one row via `?enrollment_id=`, reading the same already-gated `GET /api/v1/enrollments/{id}` that `ContractDetail.tsx:36` uses. That is honest — the link lands on the enrollment it names — but it is one row of a table, not a detail screen. When an enrollment detail route exists, this link should point at it; the query-param path is then dead code to remove, not a contract to preserve.
3. **Arabic beyond the applicant's name.** ACT-13 surfaces the two fields ACT-04 created. It does not introduce an Arabic rendering of anything else on the screen, and it does not touch UI-language selection. P-07 is satisfied by construction here; it is not thereby satisfied project-wide.
4. **Note authorship as a name.** The history's *By* column shows `created_by` as the server sends it. Where that is a uuid, the column shows a uuid — inside a table cell, not as the row's primary label, so P-06 is not breached, but it is not resolved either. Resolving it needs a principal-lookup endpoint that is out of this act's scope.

One consequence worth stating plainly: because the note history re-reads after every append rather than pushing the response onto local state, ordering is always the server's. If the server's `created_at ASC` ordering ever changed, this screen would follow it rather than mask it — which is the correct failure mode for an add-only history.

---

```
ACT-13 = COMPLETE — VERIFIED

Execution-order item 7 · class READY · scope M
Gate: ACT-04 + ACT-05 + ACT-06 — all confirmed landed before implementation

Backend suite ....... 4270 passed, 4 skipped ...... delta 0
Frontend typecheck .. clean ....................... delta 0
Frontend tests ...... 43 files, 442 passed ........ delta +14
Alembic heads ....... b8c9d0e1f2a3 (single) ....... delta 0

Files touched ....... 5 (4 source, 1 test) · 0 under backend/
Migrations .......... 0
New permissions ..... 0
New endpoints ....... 0
New mutations ....... 0

Surfaced: the Arabic name pair (P-07 by construction), the forward link to
the enrollment (P-06 preserved), the add-only note history (OD-1/BR-108).
Not surfaced: any pipeline state, status filter, follow-up date, contact
form, recommendation panel or management-decision control — each asserted
absent by test, per field 15.
```







