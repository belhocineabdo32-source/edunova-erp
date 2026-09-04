# REPAIR-01 Verification Report — Frontend ↔ API contract: identity route prefix restoration

| Field | Value |
|---|---|
| **Act** | REPAIR-01 — FRONTEND ↔ API CONTRACT REPAIR / IDENTITY ROUTE PREFIX RESTORATION |
| **Governing authorization** | Owner act of 2026-09-03, issued on the FRONTEND V2 Operational Reconciliation Audit finding **R-01…R-05** (P0). Scope is stated there as **NARROW DEFECT REPAIR — NO PRODUCT CHANGE, NO DOMAIN CHANGE** |
| **Date** | 2026-09-03 |
| **Status** | **COMPLETE — verified** |
| **Result** | **PASS** |
| **Branch / HEAD** | `feat/frontend-ux-01` @ `b506d9d` — working tree only, **no commit** |
| **Migration head** | **not applicable** — no migration added, `backend/alembic/` untouched. Not re-queried: §7 forbids connecting to the database |

---

## Repair

FRONTEND ↔ API CONTRACT REPAIR — IDENTITY ROUTE PREFIX RESTORATION

The six identity routers registered under `prefix="/api/v1"` are now reachable
from the frontend. No backend route was added, renamed, removed or re-gated.

---

## Root Cause

`frontend/src/api/client.ts::resolvePath` maps the frontend's logical paths onto
the backend's two mounting conventions: business routers are mounted at the
**root** (`app/main.py:94-123`), the six identity routers are mounted under
**`/api/v1`** (`app/main.py:125-130`).

The pre-repair implementation expressed the identity side as an allow-list of
five individual **paths**:

```ts
const IDENTITY_PATHS = new Set<string>([
  '/auth/login', '/auth/refresh', '/auth/logout', '/users/me', '/tenants/switch',
])
export function resolvePath(path: string): string {
  if (!path.startsWith(IDENTITY_API_PREFIX)) return path
  const rest = path.slice(IDENTITY_API_PREFIX.length)
  return IDENTITY_PATHS.has(rest) ? path : rest
}
```

The file's own comment named the correct rule — "the identity routers
(auth/users/roles/sessions/authorization/tenants) are mounted under the /api/v1
prefix" — six **families**. The code enumerated five **paths**. Every identity
route outside those five therefore fell into the `else` branch, had `/api/v1`
stripped, and was requested at a root path that no router serves:

| Frontend call site | Pre-repair request | Backend route that exists | Pre-repair outcome |
|---|---|---|---|
| `IdentityRoles.tsx:36,54,74,90,119,135,149` | `/roles*` | `/api/v1/roles*` (`identity/roles.py:46` — 8 routes) | **404** |
| `IdentityPermissions.tsx:19` | `/permissions` | `/api/v1/permissions` (`identity/authorization.py:26`) | **404** |
| `IdentityUsers.tsx:58` (POST), `:32` (by-email) | `/users`, `/users/by-email/…` | `/api/v1/users*` (`identity/users.py:35`) | **404** |
| `IdentityUserDetail.tsx:39,50,74` | `/users/{id}`, `/{id}/roles`, `/{id}/activate` | `/api/v1/users/{id}*` | **404** |
| `IdentityUserDetail.tsx:57` | `/sessions/user/{id}` | `/api/v1/sessions/user/{id}` (`identity/sessions.py:22,41`) | **404** — root `/sessions` is the Teaching BC's learning sessions and has no `/user/{id}` |
| `AppShell.tsx:143` | `/tenants` | `/api/v1/tenants` (`identity/tenants.py:26`) | **404** |

The pre-repair function was re-executed in isolation (`node -e`, the old
allow-list reproduced verbatim — the repository file was **not** reverted) to
confirm the mapping rather than infer it:

```
/api/v1/roles                    OLD -> /roles
/api/v1/roles/assign             OLD -> /roles/assign
/api/v1/permissions              OLD -> /permissions
/api/v1/users                    OLD -> /users
/api/v1/users/by-email/a%40b.co  OLD -> /users/by-email/a%40b.co
/api/v1/sessions/user/u-9        OLD -> /sessions/user/u-9
/api/v1/tenants                  OLD -> /tenants
```

The defect was **not** RBAC (the request never reached an authorization
dependency — router matching failed first), **not** a missing backend
capability, **not** a route rename, **not** a stale frontend path (the screens
name the correct absolute paths), and **not** a permission or governance
question. It was one mapping function.

### Why the test suite stayed green

Two independent reasons, both verified:

1. `client.test.ts` asserted `resolvePath` for the three `auth` paths,
   `/users/me`, `/tenants/switch` and eight business paths — and **never** for
   `/api/v1/roles`, `/permissions`, `/users` (collection), `/tenants` or
   `/sessions/user/{id}`. The broken families had no assertion.
2. `IdentityAdmin.test.tsx`'s fetch mock matches URLs **suffix-anchored**
   (`u.endsWith('/roles')`, `/\/sessions\/user\/[^/]+$/`). `/roles` and
   `/api/v1/roles` both satisfy it, so the mock could not detect the prefix
   loss. Same for `AppShell.test.tsx`, `App.routing.test.tsx` and
   `AuthContext.test.tsx`.

---

## Scope

Only identity route prefix restoration and regression tests.

The repair replaces the five-**path** allow-list with the five identity route
**families** plus the one explicit collision rule the `sessions` name requires.
It is confined to the existing `resolvePath` mechanism: no new abstraction, no
route registry, no renamed function, no change to `request()`, `get()`, `post()`,
`put()`, `delete()`, `postBinary()` or `getBinary()`, and no change to any
screen, hook, DTO or type.

```ts
const IDENTITY_ROUTE_FAMILIES = ['/auth', '/users', '/roles', '/permissions', '/tenants'] as const
const LEARNING_SESSION_ROUTE = /^\/sessions(?:\/[^/]+\/attendance)?$/

function isIdentityRoute(route: string): boolean {
  if (route === '/sessions' || route.startsWith('/sessions/')) {
    return !LEARNING_SESSION_ROUTE.test(route)
  }
  return IDENTITY_ROUTE_FAMILIES.some((f) => route === f || route.startsWith(`${f}/`))
}

export function resolvePath(path: string): string {
  if (!path.startsWith(IDENTITY_API_PREFIX)) return path
  const rest = path.slice(IDENTITY_API_PREFIX.length)
  const route = rest.split('?')[0]
  return isIdentityRoute(route) ? path : rest
}
```

Three properties of this shape were required by the actual backend, not chosen
for style:

**1. Families, not paths.** `identity/users.py` alone registers seven routes and
`identity/roles.py` eight. An allow-list of paths is the defect; enumerating
families is what the file's comment already claimed.

**2. Prefix matching must be segment-exact.** `route === f || route.startsWith(f + '/')`
— so `/teachers`, `/templates` and `/students/{id}/roles` are **not** captured
by `/tenants`, `/templates`… or by any identity family. Asserted.

**3. The route is classified without its query string.** `ApiClient.get()`
appends the query string *before* `resolvePath` runs (`client.ts:140-148`), so
`/api/v1/sessions?limit=100` reaches the function as one string. Classifying on
`rest.split('?')[0]` and then returning the untouched original preserves the
query on both planes. Without this, the two learning-session reads
(`AttendanceWorkspace.tsx:140`, `student360/AttendanceTab.tsx:42`) — which do
pass `{ limit: 100 }` and which worked before this act — would have regressed.

### The `sessions` namespace collision (act §5)

Two concepts share the word, and **neither backend route was renamed**:

| Backend router | Mount | Routes |
|---|---|---|
| `app/api/v1/identity/sessions.py:22` | `prefix="/api/v1"` → `/api/v1/sessions` | `GET /user/{user_id}`, `GET /user/{user_id}/active`, `GET /{session_id}` |
| `app/api/v1/attendance.py:82` (no prefix) | root | `GET /sessions`, `POST /sessions`, `POST /sessions/{session_id}/attendance` |

Enumerated from the source; a repository-wide search for `"/sessions` outside
`identity/` returns only those three `attendance.py` lines, so the two sets above
are the complete `sessions` namespace.

The two sets do not overlap, so the distinction is decidable from the path shape
alone, and `LEARNING_SESSION_ROUTE` encodes exactly the root set — the
collection and its attendance sub-resource. Everything else under `/sessions`
is identity, which covers all three identity routes including
`GET /api/v1/sessions/{session_id}`, a shape the frontend does not currently
call but which the mapping now resolves correctly rather than ambiguously.

The three learning-session call sites keep root URLs; the one identity call site
keeps the prefix. Both directions are asserted in the same test.

---

## Files Changed

| File | Change |
|---|---|
| `frontend/src/api/client.ts` | `resolvePath` repaired: `IDENTITY_PATHS` (5-path allow-list) replaced by `IDENTITY_ROUTE_FAMILIES` + `LEARNING_SESSION_ROUTE` + `isIdentityRoute`; query-string-safe classification. **Lines 30-55.** Nothing else in the 1900-line file was touched |
| `frontend/src/api/client.test.ts` | Regression suite added: `describe('resolvePath — REPAIR-01 identity prefix regression')` (13 tests, act items A–J plus the collision, query-string and near-miss cases) and 2 request-layer tests inside the existing `describe('ApiClient')`. The pre-existing `describe('resolvePath (H-1 route mapping)')` block is **unchanged** |
| `verification/EDUNOVA_REPAIR_01_VERIFICATION_REPORT.md` | **new** — this report |

**Exactly three files. Two of them code, one of them documentation.**

No screen, component, hook, context, style, type or DTO was modified. No backend
file. No test other than `client.test.ts`.

### Change size, stated honestly

`git status --porcelain` for the touched area:

```
 M frontend/src/api/client.test.ts
 M frontend/src/api/client.ts
?? verification/EDUNOVA_REPAIR_01_VERIFICATION_REPORT.md
```

Tree-wide the counts moved from **332 `??` / 188 `M` / 2 `D`** to
**333 `??` / 189 `M` / 2 `D`** — `+1` untracked (this report) and `+1` modified
(`client.test.ts`, which matched HEAD before this act). Every other dirty entry
is pre-existing work this act did not touch, as required by §13.

`git diff --numstat` reports `client.ts` at **+842 / −31**. That figure is
against the committed HEAD (`b506d9d`, 2026-08-17) and is **almost entirely
pre-existing uncommitted Frontend V2 work in the same file** — the REPAIR-01
edit is the block at `client.ts:30-63`: **34 lines replacing 14**
(`IDENTITY_PATHS` and the old four-line `resolvePath`). `client.test.ts` is
**+163 / −0**, all of it the new regression coverage; the pre-existing
assertions in that file were not edited.

---

## Tests

| Gate | Command | Result |
|---|---|---|
| Focused path-resolution suite | `npx vitest run src/api/client.test.ts` | **25 passed** (was 10 — `+15`) |
| Identity / auth / shell / routing | `npx vitest run src/screens/IdentityAdmin.test.tsx src/auth/AuthContext.test.tsx src/components/AppShell.test.tsx src/App.routing.test.tsx` | **4 files, 40 passed** — `IdentityAdmin` 24, `AuthContext` 3, `AppShell` 12, `App.routing` 1 |
| Full frontend suite | `npx vitest run` | **47 files, 608 tests passed**, 0 failed, 27.03s |
| Frontend typecheck | `npx tsc -b --noEmit` | **clean**, exit 0 |
| Frontend lint | `npx eslint …` | **NOT AVAILABLE** — see below |

`608` is the observed post-act figure. The suite was not re-measured before the
edit in this act, so the `593` baseline is arithmetic (`608 − 15`), not an
observation; the observed and exact part is `client.test.ts`, **10 → 25**.

**Lint could not be run, and this is a pre-existing repository condition, not
something this act introduced.** `package.json` declares `"lint": "eslint ."`,
but there is no `eslint.config.*` (nor a legacy `.eslintrc.*`) anywhere in
`frontend/` or the repository root, and no `eslint` binary in
`frontend/node_modules/.bin`. The invocation fails with *"ESLint couldn't find an
eslint.config.* file"*. Installing or authoring a lint config is outside this
act's authorized file scope (§3), so it was not done. The two changed files
follow the surrounding style: no semicolons, single quotes, two-space indent,
same comment idiom.

### The 24 IdentityAdmin tests specifically

These are the tests that exercise the repaired surfaces end-to-end through the
real `ApiClient` (they stub `fetch`, not `api`). They passed **before** the
repair — because their mock is suffix-anchored, as recorded under Root Cause —
and they pass **after** it. That is the correct outcome for this act: the repair
must not change what the screens do, only which URL the client asks for. The new
assertions that *do* fail without the repair are the 15 added to
`client.test.ts`.

---

## Regression Coverage

Every assertion pins the **exact** resolved string. None asserts merely that the
function returned without error.

### Identity families — must keep `/api/v1`

| Act item | Logical path | Asserted resolved path |
|---|---|---|
| **A** | `/api/v1/roles` | `/api/v1/roles` |
| **A** | `/api/v1/roles/r-1` | `/api/v1/roles/r-1` |
| **A** | `/api/v1/roles/r-1/permissions` | `/api/v1/roles/r-1/permissions` |
| **A** | `/api/v1/roles/r-1/permissions/students.view` | `/api/v1/roles/r-1/permissions/students.view` |
| **A** | `/api/v1/roles/assign` | `/api/v1/roles/assign` |
| **A** | `/api/v1/roles/revoke` | `/api/v1/roles/revoke` |
| **B** | `/api/v1/permissions` | `/api/v1/permissions` |
| **B** | `/api/v1/permissions/check` | `/api/v1/permissions/check` |
| **C** | `/api/v1/users` | `/api/v1/users` |
| **C** | `/api/v1/users/u-9` | `/api/v1/users/u-9` |
| **C** | `/api/v1/users/u-9/roles` | `/api/v1/users/u-9/roles` |
| **C** | `/api/v1/users/u-9/activate` | `/api/v1/users/u-9/activate` |
| **C** | `/api/v1/users/u-9/sessions` | `/api/v1/users/u-9/sessions` |
| **D** | `/api/v1/users/by-email/admin%40example.com` | unchanged, encoding preserved |
| **E** | `/api/v1/sessions/user/u-9` | `/api/v1/sessions/user/u-9` |
| **E** | `/api/v1/sessions/user/u-9/active` | `/api/v1/sessions/user/u-9/active` |
| **E** | `/api/v1/sessions/s-1` | `/api/v1/sessions/s-1` (identity `GET /{session_id}`) |
| **F** | `/api/v1/tenants` | `/api/v1/tenants` |
| **G** | `/api/v1/users/me` | `/api/v1/users/me` — no regression |
| **H** | `/api/v1/tenants/switch` | `/api/v1/tenants/switch` — no regression |
| **I** | `/api/v1/auth/login`, `/refresh`, `/logout` | unchanged — no regression |

### Root-mounted business families — must stay at the root (act item J)

`students` · `groups` · `groups/{id}/teachers` · `enrollments` · `curricula` ·
`levels` · `scopes` · `programs` · `classes` · `academic-years` · `lessons` ·
`attendance` · `sessions` · `teachers` · `admission-requests` · `assessments` ·
`placement-tests` · `placement-results` · `finance/contracts` ·
`finance/invoices` · `finance/invoices/{id}/payments` · `subjects` · `templates` ·
`reports` · `documents` · `receipts` · `certificates` — **27 paths, each asserted
to resolve to its exact root form.** Plus the pre-existing block's
`students/{id}`, `enrollments/{id}/attendance`, `lessons/{id}/start`,
`lessons/{id}/complete`, and the non-prefixed passthrough `/students → /students`.

### Collision, query-string and near-miss cases

| Case | Asserted |
|---|---|
| Learning-session list | `/api/v1/sessions` → `/sessions` |
| Learning-session attendance write | `/api/v1/sessions/s-1/attendance` → `/sessions/s-1/attendance` |
| Identity user sessions | `/api/v1/sessions/user/u-9` → `/api/v1/sessions/user/u-9` |
| Query string, business | `/api/v1/sessions?limit=100` → `/sessions?limit=100` |
| Query string, business | `/api/v1/students?limit=20&offset=0` → `/students?limit=20&offset=0` |
| Query string, identity | `/api/v1/roles?limit=50` → `/api/v1/roles?limit=50` |
| Query string, identity | `/api/v1/users/me?x=1` → `/api/v1/users/me?x=1` |
| Near-miss family | `/api/v1/teachers` → `/teachers` (not captured by `/tenants`) |
| Near-miss family | `/api/v1/templates` → `/templates` |
| Near-miss sub-path | `/api/v1/students/u-1/roles` → `/students/u-1/roles` (not captured by `/roles`) |

### Request-layer coverage (the URL actually handed to `fetch`)

Classification alone would not prove reachability, so two tests assert
`fetch.mock.calls[n][0]` through the real `ApiClient`: `GET /api/v1/roles`,
`GET /api/v1/permissions`, `GET /api/v1/tenants`,
`GET /api/v1/sessions/user/u-9`, `POST /api/v1/users`,
`GET /api/v1/users/by-email/a%40b.co`, `DELETE /api/v1/roles/r-1` — and, in the
opposite direction, `GET /sessions?limit=100` and
`POST /sessions/s-1/attendance`.

---

## Backend

**NO BACKEND CODE CHANGED.**

No file under `backend/` was opened for writing during this act. `backend/app/main.py`,
`backend/app/api/v1/identity/*` and `backend/app/api/v1/attendance.py` were **read
only**, to confirm the registered routes matched the audit before any edit was made.
Neither router prefix was altered; in particular neither `sessions` router was
renamed, as §5 requires.

The working tree does contain substantial pre-existing backend changes — 125
tracked files with diffs and 282 untracked entries under `backend/` — and **all of
them predate this act and were preserved untouched** (§13). The `LF will be
replaced by CRLF` notices emitted by `git diff` are line-ending warnings about
reading the working copy, not modifications.

## Database

**NO DATABASE MUTATIONS.**

No connection was opened to PostgreSQL. No seed script was executed, no row was
inserted, updated or deleted, no migration was generated, applied or downgraded.
The ACT-16 dev-DB debris was **not** removed and `students.tenant_id` was **not**
touched, per §7. All 20 working-tree entries under `backend/alembic/` are
pre-existing untracked files; the migration head was not re-queried because doing
so would require a database connection, which §7 forbids.

## Product Behavior

**NO PRODUCT RULES CHANGED.**

The repair changes which URL the HTTP client asks for. It does not change any
request body, response shape, DTO, validation rule, workflow, state machine,
enrollment rule, financial calculation, scheduling scope, dashboard KPI or piece
of UX copy. Screens that were previously failing their identity reads will now
receive real data instead of a 404 — that is the restoration of already-designed
behavior, not a new product decision.

## Permissions

**NO PERMISSIONS CHANGED.**

No permission code was added, renamed or removed; no role was created or altered;
no role–permission mapping changed; no authorization check was relaxed, tightened
or bypassed. Requests that now reach `/api/v1/roles`, `/api/v1/permissions`,
`/api/v1/users`, `/api/v1/sessions/...` and `/api/v1/tenants` are evaluated by
exactly the same backend guards that were already in place — they were simply
never reached before.

## Out of Scope

Deliberately **not** acted on. Each was observed, left exactly as found, and
remains open:

| § 7 item | Status |
|---|---|
| Demo data / lesson & session dates | Not changed |
| Permission-code strings in user-facing copy (`curricula.view`, `levels.view`, `attendance.record`, …) | Not changed |
| `AdmissionEnroll` enrollment narration | Not rewritten |
| `student_id` on Finance DTOs | Not added |
| Dashboard KPIs | Not added or changed |
| Schedule scope | Not changed |
| Identity design — permissions, roles, role semantics, identity governance | Not changed |
| `students.tenant_id` | Not touched |
| Database — connect / seed / delete debris / update data | None performed |
| Frontend V2 Phase 5, and Phase 1–4 redesign | Not started, not redesigned |
| Unrelated visual components | Not modified |
| `GOV-04`…`GOV-10`, `ADR-046` | Not created |
| `D-1` / `D-2` / `D-3A` | Not resolved |
| Product Truth V3/V4 conflict | Not resolved |

Two further deliberate omissions, both outside §3's authorized file scope:

- **Trackers not updated.** `PROJECT_STATUS.yaml`, `CHANGELOG.md` and `HANDOFF.md`
  are untouched. Documentation synchronisation is its own act (audit **Repair 7** /
  `PT-C5`); folding it in here would be acting on another finding.
- **ESLint config not authored.** The missing `eslint.config.*` is a pre-existing
  repository condition, not something this act introduced, and creating one is
  neither a `resolvePath` repair nor a regression test.

Also preserved as found: the two pre-existing working-tree deletions
`frontend/src/screens/Attendance.tsx` and `frontend/src/screens/Attendance.test.tsx`
(`D` in `git status`) were not restored, re-deleted or otherwise disturbed.

**No commit, no staging, no stash, no reset, no checkout, no clean.** The
repository is left dirty exactly as it was, plus this act's three files.

## Final Result

**PASS.**

Every gate that can be run in this environment passed: the focused
path-resolution suite (25 tests), the identity/auth/shell/routing suites (40
tests), the full frontend suite (47 files / 608 tests) and `tsc -b --noEmit`
(exit 0). Lint is unavailable for a pre-existing reason unrelated to this change,
and runtime verification was **not performed** because the API is not running —
neither is claimed as passed. No §11 STOP condition was reached: the registered
backend routes matched the audit exactly, the `sessions` collision proved
decidable from the existing contract without renaming either route, and no
permission, schema or business-route semantic change was required.

**REPAIR-01 is CLOSED / PASS — 34 lines of path-classification logic replaced in
one function, 15 new exact-path regression assertions, 0 backend changes, 0
database mutations, 0 migration changes, 0 permission changes, 0 product-rule
changes, 0 unrelated frontend changes, 0 commits. The six identity route families
that already existed on the backend are now reachable from the frontend; the 27
root-mounted business families and the three previously-working identity paths
are proven unaffected.**







