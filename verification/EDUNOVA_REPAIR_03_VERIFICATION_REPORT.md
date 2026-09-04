# REPAIR-03 Verification Report

| Field | Value |
|---|---|
| **Act** | REPAIR-03 — OPERATOR-FACING PERMISSION LANGUAGE / **PRESENTATION-LAYER REPAIR ONLY** |
| **Governing authorization** | Owner act of 2026-09-04. Scope stated there as presentation layer only — no permission, RBAC, role, backend-authorization, schema, seed, business-rule, or API-contract change |
| **Date** | 2026-09-04 |
| **Status** | **COMPLETE — verified** |
| **Result** | **PASS** |
| **Branch / HEAD** | `feat/frontend-ux-01` @ `b506d9d` — working tree only, **no commit, no staging** |
| **Layer touched** | `frontend/src/**` only — 58 files. Zero files outside it. |
| **Backend authorization** | **Untouched** — `backend/app/api/v1/identity/dependencies.py` mtime `2026-08-11`, `backend/scripts/seed_identity_roles.py` mtime `2026-08-29`, both predating this act |
| **Canonical permission codes** | 93 in the backend seed — **93 unchanged**: 0 added, 0 removed, 0 renamed |
| **Operator-visible internal identifiers remaining** | **0** |
| **Suite** | 48 files / **635 tests pass**, exit 0 (baseline 47 / 608) |
| **Typecheck** | `tsc -b --noEmit` exit 0 |

### Gates

| Gate | Required by | Result |
|---|---|---|
| No operator-facing internal permission identifier anywhere | §1 | **PASS** — 0 remaining; classified sweep below |
| Wording concise and operational; operator never needs code syntax | §1 | **PASS** — "You don't have permission to view curricula." |
| Frontend swept for all operator-visible permission-code strings | §4.1 | **PASS** — 162 files, 134 containing a canonical code |
| Every permission-denial render site identified | §4.2 | **PASS** — 48 presentation files + 1 API boundary |
| A / B / C classification performed, not blind replacement | §4.3, §4.4 | **PASS** — 25 Category-A candidates adjudicated individually |
| Smallest coherent implementation; one helper, no duplicated switch | §5 | **PASS** — one module, one boundary call site |
| Helper accepts existing code/error info, returns operator text | §5 | **PASS** — `permissionDenied` / `humanizeAuthorizationError` |
| Safe fallback for unknown codes | §5, §6.3 | **PASS** — `GENERIC_DENIAL`, proven by test and by a live 403 |
| Raw identifiers never exposed to the operator | §5, §6.2 | **PASS** — page-level `leakedCodes()` assertions, plus mutation test |
| Known codes render human-readable messages | §6.1 | **PASS** — all 94 phrases asserted |
| Unknown codes use the generic fallback | §6.3 | **PASS** — helper and real-screen 403 |
| Existing authorization behaviour unchanged | §6.4 | **PASS** — status/code preserved; blocked screen still issues no request |
| Existing authorized success states unchanged | §6.5 | **PASS** — authorized render asserted intact |
| Existing 403 tests extended, not duplicated | §6 | **PASS** — `client.test.ts` extended in place (+5) |
| Focused tests + full suite + typecheck run | §7 | **PASS** — all green |
| Lint | §7 | **N/A** — `npm run lint` is a pre-existing dangling script (eslint not installed); reported, not modified |
| Permission codes / roles / RBAC unchanged | §8 | **PASS** |
| Backend authorization / database / seed unchanged | §8 | **PASS** — mtime evidence |
| API contracts, business rules, enrollment, guardian, finance, scheduling unchanged | §8 | **PASS** |
| No scope expansion; no unrelated UX fix | §2, §8 | **PASS** — three in-scope leaks fixed, nothing else |

---

## Objective

Replace the internal permission-code language the application was showing school
staff with operator language. The audit that authorized this act found the
product telling a receptionist things like *"You do not have curricula.view
permission"* — a sentence that can only be read by someone who knows the RBAC
code table. That makes an operations system read as an engineering console.

The required end state, per §1:

- Bad: `You do not have curricula.view permission.`
- Good: `You don't have permission to view curricula.`
- Better, where context allows: `You don't have permission to view curricula. Contact a School Admin if you need access.`

This is a presentation repair. No authorization decision changes: the same
operators are blocked from exactly the same things, and the HTTP status handling
is byte-identical. Only the sentence the blocked operator reads changes.

## Before

The leak had **two independent paths**, and this mattered for the design — fixing
either one alone would have left the product still showing codes.

**STATIC path — codes written into JSX prose.** Presentation files hardcoded or
interpolated the code into the sentence they rendered. Examples as they stood
before this act:

| Location | Rendered text before |
|---|---|
| `screens/AssessmentDetail.tsx:168` | `— name requires students.view` |
| `screens/ContractForm.tsx:181` | `Creating a contract also issues its first invoice, so this needs finance.invoice_create as well as finance.contract_create.` |
| `screens/student360/EnrollmentsTab.tsx:370` | `No group list loaded (groups.view missing) — group changes are unavailable here.` |

**DYNAMIC path — the backend's own 403 body, rendered verbatim.** Two dependency
helpers compose the code list into the message they return:

- `backend/app/api/v1/identity/dependencies.py:499` — `ForbiddenHTTP(f"Permission required: {', '.join(codes)}")`
- `backend/app/api/v1/identity/dependencies.py:520` — `"Any of permissions required: ..."`
- `backend/app/api/v1/admission.py:614` — one literal of the same shape

`ForbiddenHTTP` emits `{code: "FORBIDDEN", message: ...}` nested under `detail`.
The frontend then printed `r.error?.message` straight into an `ErrorState` or an
alert. So *any* endpoint guarded by those helpers leaked its codes to the screen,
whether or not that screen contained a code literal of its own.

Every *other* backend 403 was already human-readable and needed nothing — for
example `"You do not have access to this group"`, `"No active tenant for the
current user"`, `"Admin access required"`. That distinction is load-bearing: the
repair had to rewrite the two code-carrying shapes and leave the rest byte-for-byte
alone.

## Findings

### The forensic sweep (§4)

The sweep matched only **canonical** permission codes — the 93 seeded by
`backend/scripts/seed_identity_roles.py` plus the presentation map's keys — never
an arbitrary dotted JavaScript identifier. An early pass that matched
`/[a-z]+(\.[a-z]+)+/` returned 7,164 lines of ordinary member access and was
useless; narrowing to the named code set is what made the result reviewable.

Final classified state of `frontend/src`:

| Class | Meaning | Lines |
|---|---|---|
| — | Files scanned (`.ts` / `.tsx`) | 162 |
| — | Files containing at least one canonical code | 134 |
| — | Comment-only lines (render nothing) | 122 |
| **B** | Internal constants, gate expressions, the phrase table itself | 442 |
| **C** | Test fixtures | 340 |
| **A** | Candidate operator-visible prose | **25** |

All 25 Category-A candidates were adjudicated by hand. **None is a leak.**

| Kind | Count | Adjudication |
|---|---|---|
| Substring false positives on data fields | 12 | `admission.created_at` contains `admission.create`; `admission.enrollment_id` contains `admission.enroll`; `assessment.results` contains `assessment.result`; `certificate.issued_at` / `revoked_at` / `reissued_*_id` contain `certificate.issue` / `revoke` / `reissue`; `receipt.generated_at` contains `receipt.generate`. Field access on API models, not permission text. |
| JSX comment continuation lines | 5 | `AdmissionDetail.tsx:706`, `:873`; `AdmissionEnroll.tsx:765`; `TeacherDetail.tsx:119-120`. Each is a continuation line inside a `{/* … */}` block whose opening delimiter is on an earlier line, so the line-anchored comment regex missed it. Verified by reading the surrounding block: none renders. |
| RBAC admin console — deliberate exclusion | 8 | `IdentityRoles.tsx:111`, `:183`, `:280-284`, `:350` (`:183` is a gate written `(r.permissions ?? []).includes('admission.decide')`). See below. |

Three other near-miss token families were confirmed as noise, not codes:
`requires_placement_test`, `requires_flag_at_scheduling`,
`NEEDS_ENROLLMENT_STATUSES.includes`.

### The three genuine leaks (Category A, fixed)

An earlier informal pass had missed all three; the classified sweep is what
surfaced them.

1. `screens/AssessmentDetail.tsx:168` — results-table student label.
2. `screens/ContractForm.tsx:181` — a rendered `alert alert-info` naming two finance codes.
3. `screens/student360/EnrollmentsTab.tsx:370` — an empty-state hint naming `groups.view`.

### Deliberately unchanged (Category B / C)

**The RBAC administration console is excluded on purpose.**
`screens/IdentityRoles.tsx` and `screens/IdentityPermissions.tsx` are the screens
where a super admin *reads, types and assigns permission codes*. There the code is
the subject matter, not error prose: `:280-284` is a `{code, label}` catalogue that
already pairs each code with a human label, `:350` is the input placeholder
(`Permission code, e.g. admission.decide`), and `:111` is a 400-validation message
explaining the required `<module>.<action>` syntax to the person entering it.
Humanizing those would break the screen's function, and §2 forbids changing RBAC.
Note that these screens' own *authorization* messages contain no codes already —
e.g. `"Unauthorized — role management requires the super admin role"`.

**Gate expressions and constants are untouched.** `AppShell.tsx` nav `permission:`
fields and its `:331` gate, `QuickActions.tsx`'s `QUICK_ACTIONS`,
`student360/tabs.ts`, every `user?.permissions?.includes(...)` / `has(...)` /
`can(...)`, every `const requiredPermission = isEdit ? 'x.update' : 'x.create'`,
and `PermissionGate` all still carry the canonical codes verbatim. They are the
authorization mechanism; changing them would change who is allowed to do what.

**Test fixtures are untouched.** `FULL_PERMISSIONS`, `SECTION_TABS`, and every
`seedBackend([...])` call still seed real canonical codes, because that is what
makes the gating tests meaningful.

## Changes

### 1. The presentation module — `frontend/src/auth/permissionMessages.ts` (new)

One module, following the repo's existing token→label idiom (`STATUS_LABELS` in
`components/ui.tsx`). Exports:

| Export | Purpose |
|---|---|
| `PERMISSION_PHRASES` | 94 codes → `{ action, object? }` |
| `GENERIC_DENIAL` | `"You don't have permission to perform this action."` |
| `CONTACT_HINT` | `"Contact a School Admin if you need access."` |
| `permissionPhrase` | one code → its phrase record |
| `permissionActionText` | one or many codes → one action clause |
| `permissionDenied` | codes → a full sentence, optional contact hint |
| `permissionRequiredNote` | codes → a short inline note for a table cell |
| `containsKnownPermissionCode` | does a string carry a code we know? |
| `humanizeAuthorizationError` | `(status, message)` → operator message or the input unchanged |

`permissionActionText` groups multiple codes by shared action in first-appearance
order, so a three-code denial collapses into one clause a human would say —
`view subjects, programs and levels` rather than three stacked sentences.

The two wire shapes are recognized by:

```ts
const WIRE_PREFIX = /^\s*(?:permission required|any of permissions required)\s*:\s*/i
const CODE_TOKEN  = /[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+/g
```

`humanizeAuthorizationError` returns its input **verbatim** unless the status is
403 *and* (the wire prefix matches *or* a known code appears). That conjunction is
what keeps the already-human 403s and every non-403 response untouched.

### 2. The dynamic path — one boundary, `frontend/src/api/client.ts`

The rewrite happens **once**, where the wire error is parsed:

```ts
function toApiError(
  status: number, code: string, message: string,
  details: Record<string, unknown> | null | undefined,
): ApiError {
  const humanized = humanizeAuthorizationError(status, message)
  return humanized === message
    ? { code, message, details }
    : { code, message: humanized, details, wireMessage: message }
}
```

Applied at all three error-return sites (`request`, `postBinary`, `getBinary`).

This was a deliberate architectural choice. The alternative — editing every
`r.error?.message` render site — would have meant touching roughly 190 call sites
across the screen layer, which is precisely the "broad frontend redesign" §2
forbids. Fixing it at the parse boundary means every current and future 403 is
covered by construction.

`status` and `code` are preserved unchanged, so no caller that branches on them
behaves differently. The raw wire text is retained on `wireMessage`, a field that
is **never rendered** — it exists for developer diagnostics, which is the
explicit carve-out in §5 ("unless the message is explicitly developer-only and
not rendered in the UI"). The §6.2 page-level assertions prove it never reaches
the DOM.

### 3. The static path — 48 presentation files

Each hardcoded denial sentence now calls the helper: **47** files import
`auth/permissionMessages`, and one — `screens/CertificateEligibility.tsx:179` —
carries a hand-written human sentence ("That needs permission to issue
certificates.") that needs no lookup because its single code is fixed at the call
site. Verified by import census:

```
grep -rl "from '.*auth/permissionMessages'" --include=*.ts --include=*.tsx frontend/src
48 files  (47 presentation + api/client.ts)
```

The three genuine leaks:

| File | After |
|---|---|
| `screens/AssessmentDetail.tsx:168` | `` `— ${permissionRequiredNote('students.view')}` `` |
| `screens/ContractForm.tsx:181` | `Creating a contract also issues its first invoice.` + `permissionDenied('finance.invoice_create', { contact: true })` |
| `screens/student360/EnrollmentsTab.tsx:370` | `permissionDenied('groups.view')` + `Group changes are unavailable without it.` |

On `ContractForm.tsx` the gate at `:43` is
`canIssueInvoice = user?.permissions?.includes('finance.invoice_create') ?? false`,
so naming only the missing claim — not both finance codes — is the correct
message; the contract claim is already held by anyone who reached that form.

One further refinement: `student360/AdmissionTab.tsx:107` was changed from
`permissionDenied('enrollments.view')` to
`permissionRequiredNote('enrollments.view', 'number')`. A table cell that stands in
for a hidden *number* wants a noun-phrase note, not a full sentence.

### 4. `permissionRequiredNote` phrasing

The note form is used at 17 call sites, all of which print a `— ` separator
themselves. The first wording produced a doubled em dash and broke subject-verb
agreement for plural nouns (`permissionRequiredNote('groups.view', 'teachers')` →
*"teachers needs…"*). Corrected in the helper, with no call-site edits, since the
signature did not change:

```ts
export function permissionRequiredNote(
  codes: string | readonly string[],
  noun = 'name',
): string {
  const action = permissionActionText(codes)
  return action
    ? `${noun} hidden without permission to ${action}`
    : `${noun} hidden without permission`
}
```

Reads correctly after the separator the call sites print — *"View enrollment —
number hidden without permission to view enrollments"* — and holds for plural
nouns.

### Files changed

58 files under `frontend/src`, and this report. Nothing else in the repository.

**New (2)**

- `auth/permissionMessages.ts`
- `auth/permissionMessages.test.tsx`

**Modified — API boundary (2)**

- `api/client.ts`
- `api/client.test.ts`

**Modified — tests (6)**

- `components/GuardianPicker.test.tsx`
- `screens/Admission.test.tsx`
- `screens/AdmissionEnroll.test.tsx`
- `screens/AdmissionGuardianReference.test.tsx`
- `screens/Assessment.test.tsx`
- `screens/StudentDetail.test.tsx`

**Modified — presentation (48)**

`components/GuardianPicker.tsx`, `components/PlacementPanel.tsx`,
`components/PlacementSummary.tsx`, `screens/AcademicYearForm.tsx`,
`screens/AdmissionDetail.tsx`, `screens/AdmissionEnroll.tsx`,
`screens/AdmissionForm.tsx`, `screens/AssessmentDetail.tsx`,
`screens/AssessmentForm.tsx`, `screens/AttendanceWorkspace.tsx`,
`screens/BookPackageForm.tsx`, `screens/BookProductForm.tsx`,
`screens/CertificateEligibility.tsx`, `screens/ClassForm.tsx`,
`screens/ConfigForm.tsx`, `screens/ContractForm.tsx`,
`screens/CurriculumForm.tsx`, `screens/EnrollmentForm.tsx`,
`screens/EnrollmentsList.tsx`, `screens/GroupForm.tsx`,
`screens/GuardianDetail.tsx`, `screens/GuardiansList.tsx`,
`screens/InvoicesList.tsx`, `screens/LessonForm.tsx`, `screens/LevelForm.tsx`,
`screens/ProgramForm.tsx`, `screens/RegistrationConfirm.tsx`,
`screens/RegistrationWizard.tsx`, `screens/Schedule.tsx`,
`screens/ScopeForm.tsx`, `screens/SessionForm.tsx`,
`screens/SourceBookForm.tsx`, `screens/SourceBooksList.tsx`,
`screens/StudentAccounts.tsx`, `screens/StudentDetail.tsx`,
`screens/StudentForm.tsx`, `screens/SubjectForm.tsx`,
`screens/TeacherForm.tsx`, `screens/TemplateForm.tsx`,
`screens/TemplatePreview.tsx`, `screens/TemplateVersionForm.tsx`,
`screens/student360/AdmissionTab.tsx`, `screens/student360/AssessmentsTab.tsx`,
`screens/student360/AttendanceTab.tsx`,
`screens/student360/CertificatesTab.tsx`,
`screens/student360/EnrollmentsTab.tsx`, `screens/student360/FinanceTab.tsx`,
`screens/student360/GuardiansTab.tsx`

## Permission Semantics

**No permission semantics were invented, and none were changed.** The map is a
lookup table from an existing code to English. It grants nothing, gates nothing,
and is never consulted by an authorization decision — only by a message.

Coverage, measured against the backend seed as source of truth:

| Measure | Value |
|---|---|
| Canonical codes in `backend/scripts/seed_identity_roles.py` | 93 |
| Phrases in `PERMISSION_PHRASES` | 94 |
| Backend codes **without** a phrase | **0** |
| Codes appearing in frontend gate expressions | 94 |
| Frontend-gated codes **without** a phrase | **0** |
| Phrases not present in the seed | 1 — `curricula.view` |

The single extra key, `curricula.view`, is an alias of the seeded
`curriculum.view` and resolves to the same phrase (`view curricula`). It is
present because §3 of the act names `curricula.view → "view curricula"` as a
required example, and because the two 403-composing backend helpers can emit
either spelling depending on the caller. It is **a phrase-table key, not a
permission**: no role holds it, no seed row defines it, no gate tests for it, and
adding it grants no access. `permissionPhrase('curricula.view')` and
`permissionPhrase('curriculum.view')` are asserted equal in the test suite.

Labels use terminology already in the product, per §3. Where a code had no
obvious existing business label, the transformation is neutral and mechanical
(`<module>.<verb>` → `<verb> <module>`) rather than a new business concept.
Examples: `curricula.view → view curricula`, `levels.view → view levels`,
`students.view → view students`, `groups.view → view groups`. A handful are
compound because the operation is compound and the product already names it that
way — `admission.enroll → enroll a student from an admission`,
`teaching.view → view the schedule`,
`teachers.compensation.view → view teacher compensation`.

The contact hint names **"School Admin"**, the canonical role name in
`backend/scripts/seed_identity_roles.py` — not the act's illustrative "School
Administrator", which is not a role that exists in this system. Telling an
operator to contact a role that does not exist would be its own operational
defect.

## Tests

New focused module `frontend/src/auth/permissionMessages.test.tsx` — **22 tests**,
organized against the six §6 requirements. `frontend/src/api/client.test.ts` was
**extended in place** (+5 tests in a nested `describe`), not duplicated, per §6.

The module's header records the reason its shape matters: a message repair that
quietly relaxed an authorization check would pass a wording test and fail the
product. So every wording assertion is paired with a behaviour assertion.

Key fixtures:

```ts
const CODE_SHAPE = /[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+/
const CODES = Object.keys(PERMISSION_PHRASES)
/** Every canonical code currently visible on the page. */
const leakedCodes = () => CODES.filter((code) => pageText().includes(code))
```

**§6.1 — known codes render human-readable messages.** Every one of the 94 codes
yields a sentence that begins `You don't have permission to`, ends with `.`, and
is never equal to `GENERIC_DENIAL`. The four §3 examples are asserted literally.
Contact hint on and off. Multi-code collapse asserted
(`view subjects, programs and levels`; `…view groups and edit groups.`).

**§6.2 — no raw identifier in the rendered message.** A helper sweep asserts
`not.toContain(code)` and `not.toMatch(CODE_SHAPE)` for all four message forms of
every code, then three **real screen renders** assert `leakedCodes()).toEqual([])`:
`SourceBooksList` blocked statically, `EnrollmentsList` blocked statically, and
`SourceBooksList` driven by an actual 403 body `'Permission required: books.view'`.
Testing the rendered DOM rather than only the helper is what §6 requires.

`CODE_SHAPE` is deliberately *not* used for page-level assertions — ordinary prose
containing a dot ("e.g.", a filename) would raise a false alarm. `leakedCodes()`
matches named codes only, and reports *which* code leaked when it fails.

**§6.3 — unknown codes fall back safely.** `permissionDenied('nope.nothing')` →
`GENERIC_DENIAL`; the note form falls back too; a mixed known/unknown list keeps
only the known clause; `containsKnownPermissionCode` distinguishes the two. A real
screen driven by `'Permission required: books.somethingelse'` renders
`${GENERIC_DENIAL} ${CONTACT_HINT}` and no identifier.

**§6.4 — authorization behaviour unchanged.** The blocked screen still makes **no**
`/book-source-books` request — the gate fires before the fetch, exactly as before.
`humanizeAuthorizationError` leaves the three already-human 403 messages
byte-identical. Every status in `[200, 400, 401, 404, 409, 422, 500]` passes its
message through verbatim, including a status-404 body carrying the very same
`Permission required: teaching.view` text that is rewritten at 403.

**§6.5 — authorized success states unchanged.** The authorized `SourceBooksList`
renders `MAS Level 1` and `MAS`, contains no `No access`, no
`You don't have permission`, no `CONTACT_HINT`, and **did** issue its fetch.
Non-authorization errors (409, 422) render unchanged.

### Negative control — the §6.2 guard has teeth

A wording assertion that cannot fail is worth nothing, so the guard was mutation-
tested. `screens/SourceBooksList.tsx` was backed up and its
`permissionDenied('books.view', { contact: true })` replaced with the literal
`'You need books.view to see this.'`. Running only the §6.2 static test:

```
× leaves no identifier on a statically blocked screen
```

The file was then restored and `:87` confirmed back to
`permissionDenied('books.view', { contact: true })`. The guard detects a
reintroduced leak.

### Extended existing tests

Six pre-existing test files carried **17 assertions** that pinned the old
code-bearing wording. Each was rewritten to the new operator language and paired
with an explicit *"the code is absent"* assertion — so these files now defend the
repair instead of merely tolerating it:

| File | What it now pins |
|---|---|
| `components/GuardianPicker.test.tsx` | `You don't have permission to view students.` + `not.toContain('students.view')` |
| `screens/Admission.test.tsx` | `— name hidden without permission to view programs` / `… view levels`; the enrollment link's exact `textContent` |
| `screens/AdmissionEnroll.test.tsx` | static denial, a composed two-sentence claim, and the **dynamic** 403 path |
| `screens/AdmissionGuardianReference.test.tsx` | `Linked — name hidden without permission to view students` |
| `screens/Assessment.test.tsx` | three note forms + the pre-existing UUID guard, retained |
| `screens/StudentDetail.test.tsx` | a `denial` field added to the `TABS` fixture, so all seven deep-linked tabs pin literal wording |

`StudentDetail.test.tsx`'s fixture change is worth noting: the expected sentence is
now stored **as a literal** in the fixture rather than re-derived by calling the
helper. A test that computes its expectation from the code under test cannot catch
a regression in that code.

The dynamic-path test in `AdmissionEnroll.test.tsx` uses the existing fixture at
`:139`, which returns `{detail: {code: 'FORBIDDEN', message: \`Missing permission: ${code}\`}}`
at status 403 — i.e. the wire body — and asserts the operator sentence appears and
`admission.enroll` does not. That is the whole DYNAMIC path exercised end to end.

## Full Validation

All commands run from `frontend/`.

### Focused REPAIR-03 tests

```
npx vitest run src/auth/permissionMessages.test.tsx src/api/client.test.ts \
  src/components/GuardianPicker.test.tsx src/screens/Admission.test.tsx \
  src/screens/AdmissionEnroll.test.tsx src/screens/AdmissionGuardianReference.test.tsx \
  src/screens/Assessment.test.tsx src/screens/StudentDetail.test.tsx

Test Files  8 passed (8)
     Tests  267 passed (267)
exit 0
```

### Full frontend suite

```
npx vitest run

Test Files  48 passed (48)
     Tests  635 passed (635)
  Duration  37.80s
exit 0
```

Baseline before this act was 47 files / 608 tests. The delta is +1 file
(`permissionMessages.test.tsx`, 22 tests) and +5 tests inside the extended
`client.test.ts`. **Zero failures, zero skips.** The six pre-existing files whose
assertions were rewritten pass at 215/215.

### Typecheck

```
npx tsc -b --noEmit
exit 0
```

### Lint — pre-existing tooling defect, reported not fixed

```
npm run lint
> eslint .
'eslint' is not recognized as an internal or external command
exit 1
```

Investigated precisely, because §7 requires reporting rather than repairing this:

- `frontend/package.json` `devDependencies` contains **no eslint package at all** (only `@testing-library/jest-dom`, `@testing-library/react`, `@types/react`, `@types/react-dom`, `@vitejs/plugin-react`, `jsdom`, `playwright`, `typescript`, `vite`, `vitest`).
- No `eslint.config.*` and no `.eslintrc*` exists in `frontend/` or the repository root.
- `node_modules/.bin` has no eslint binary; `node_modules/eslint` does not exist.
- The string `"eslint"` appears nowhere in `package.json` or `package-lock.json`.

The `lint` script is **dangling** — it invokes a tool the project has never
installed. This predates REPAIR-03 and is unrelated to it. §7 says to run lint
"only if the repository's existing frontend lint setup supports it"; it does not,
so it was not run, and no configuration was added or modified to make it run.
Installing eslint and authoring a config would be a repository-tooling change well
outside a presentation repair.

No unrelated formatting changes were introduced. Every modified file keeps its
existing style.

## Scope Safety

Each §8 item, with its evidence.

| §8 requirement | Result | Evidence |
|---|---|---|
| No permission code changed | **PASS** | 93 seeded codes, 93 present and spelled identically. `seed_identity_roles.py` mtime `2026-08-29`, unmodified. Every frontend gate literal unchanged — the 442 Category-B lines were not edited. |
| No role changed | **PASS** | No role definition, no role→permission mapping, and no role-assignment code touched. The only role *name* appearing in new text is `School Admin` inside a message string. |
| No backend authorization changed | **PASS** | `backend/app/api/v1/identity/dependencies.py` mtime `2026-08-11`; `backend/app/api/v1/admission.py` untouched. The two code-composing 403 helpers still emit exactly what they emitted before — the rewrite is entirely on the client side of the wire. |
| No database change | **PASS** | No migration, no model, no schema file touched. No database connection opened by this act. |
| No seed data change | **PASS** | `backend/scripts/` untouched. `seed_demo_data.py` mtime `2026-09-03 14:29` — REPAIR-02, roughly eight hours before this act began. |
| No API contract change | **PASS** | No route, no request shape, no response shape altered. HTTP status and error `code` are passed through unchanged; `wireMessage` is a client-only field on the parsed `ApiError`, never sent and never rendered. |
| No business rules changed | **PASS** | No validation, no state machine, no computation touched. |
| No enrollment or guardian behaviour changed | **PASS** | `AdmissionEnroll.tsx`, `EnrollmentForm.tsx`, `EnrollmentsTab.tsx`, `GuardianPicker.tsx`, `GuardiansTab.tsx` changed message text only; their gates, requests and state transitions are unchanged, and their existing behavioural tests pass untouched. |
| No finance or scheduling behaviour changed | **PASS** | `ContractForm.tsx`, `InvoicesList.tsx`, `FinanceTab.tsx`, `Schedule.tsx`, `SessionForm.tsx`, `LessonForm.tsx` changed message text only. `ContractForm.tsx:43`'s gate is unchanged; only the sentence it produces differs. |
| No broad frontend redesign | **PASS** | No layout, no component structure, no styling, no routing changed. The dynamic path was fixed at one boundary specifically to avoid touching ~190 render sites. |
| No unrelated UX problem fixed | **PASS** | Three genuine leaks repaired, plus one note-phrasing correction to the helper the repair introduced. Nothing else. |
| REPAIR-04 not begun | **PASS** | No enrollment/guardian *workflow* language was altered — only authorization denial text. |

### Change-attribution method

The working tree carries uncommitted work from prior acts (541 entries repo-wide,
125 under `frontend/`), so `git status` and `git diff` cannot attribute changes to
REPAIR-03 specifically. Attribution therefore uses mtimes anchored on the earliest
REPAIR-03 artifact, `frontend/src/api/client.ts` at `2026-09-03 22:11:32`:

```
find . -newermt '2026-09-03 22:11:00' -type f -not -path "./frontend/src/*" …
./frontend/tsconfig.tsbuildinfo
```

The **only** file modified outside `frontend/src` is `tsconfig.tsbuildinfo`, the
`tsc -b` incremental cache — a build artifact, not source.

```
find frontend/src -newermt '2026-09-03 22:11:00' -type f | wc -l
58
```

Confirming the 58-file list above, and that nothing under `backend/`,
`migrations/`, `scripts/`, or `docs/` was touched.

### Nothing staged, nothing committed

```
git diff --cached --name-only | wc -l
0
```

`HEAD` remains `b506d9d` on `feat/frontend-ux-01`. This report is a new
working-tree file.

## Runtime Limitation

**Runtime browser verification was NOT performed.** No development server was
running during this act, and none was started: port 8080 on this host serves
Adminer, not the frontend. The repair was therefore verified against the rendered
DOM in jsdom rather than in a real browser.

This is a meaningful but bounded limitation, and it is worth being precise about
what it does and does not leave open:

- **Covered by the jsdom evidence.** The §6.2 assertions inspect
  `document.body.textContent` after a full `MemoryRouter → AuthProvider → screen`
  render driven by a mocked `fetch`, including a genuine 403 body flowing through
  the real `client.ts` parse path. Text content, component composition, and the
  authorization gating are all exercised as they are in production.
- **Not covered.** Visual presentation of the new sentences — line wrapping,
  truncation, or overflow inside narrow table cells and alert bars, at real
  viewport widths. The new strings are longer than the identifiers they replace
  (`— name requires students.view` → `— name hidden without permission to view
  students`), so a narrow column could wrap differently than before. No layout,
  width, or styling rule was changed, so this is a typographic question, not a
  correctness one.
- **Also not covered.** Screen-reader announcement of the revised text, and any
  visual regression across the 48 modified presentation files.

A browser pass over the affected screens — particularly `AssessmentDetail`,
`Admission`'s results table, and the Student 360 tabs — is recommended before the
pilot, and is the appropriate scope for whoever runs the next runtime evaluation.

## Final Status

**REPAIR-03 = PASS.**

The two leak paths are closed. Operator-facing authorization messages now read as
school operations language — *"You don't have permission to view curricula.
Contact a School Admin if you need access."* — and **zero** internal permission
identifiers reach the operator, on any screen, from static prose or from a live
backend 403. Unknown codes degrade to a safe generic sentence rather than
exposing the code.

Every authorization decision is byte-for-byte what it was before this act. The 93
canonical permission codes, the roles, the RBAC model, the backend guards, the
schema, the seed data, the API contracts and the business rules are untouched;
the sole change is the sentence a blocked operator reads. All authorized
validation passed: 48 test files / 635 tests green, typecheck clean, with a
mutation test proving the anti-leak guard fails when a leak is reintroduced. The
one pre-existing tooling defect — a dangling `npm run lint` script for an eslint
that was never installed — is reported here and deliberately left unmodified.

**This is a bounded repair act. REPAIR-03 is closed. No work has been carried
forward into REPAIR-04 or any other act.**
