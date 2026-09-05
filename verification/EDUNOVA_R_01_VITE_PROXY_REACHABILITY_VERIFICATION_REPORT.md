# EDUNOVA — R-1 — VITE PROXY REACHABILITY REPAIR — VERIFICATION REPORT

**Act:** R-1 (narrowly scoped implementation act)
**Date:** 2026-09-05
**Branch:** `refs/heads/feat/frontend-ux-01`
**Baseline commit (unchanged by this act):** `e701e957b97a629171cbef8d6aa87e64137090e4`
**Nature of the act:** REACHABILITY repair only. No backend implementation.

---

## A. R-1 STATUS

**PASS.**

The Vite development proxy allowlist now covers every root-mounted backend
route family the frontend actually calls. Nine prefixes were added, all nine
verified against the real backend router registration first. Two candidates
carried over from PA-01 were verified as non-existent in the backend and were
deliberately **not** added.

Runtime validation confirms the repair end to end: all nine families now
return the backend's own response (`server: uvicorn`, HTTP 401
`{"code":"UNAUTHORIZED","message":"Authentication required"}`) through
`http://localhost:5173`, byte-identical to the response the backend gives
directly on `:8000`. Before the repair the same requests never left the dev
server.

---

## B. BACKEND ROUTE FAMILIES VERIFIED (STEP 1)

Route truth was derived statically from the actual registration, not from the
inherited PA-01 list:

1. `backend/app/main.py` — every `app.include_router(...)` call.
2. every `APIRouter(prefix=...)` declaration across `backend/app/api/v1/`.
3. the decorator paths of the routers declared with **no** prefix.
4. the `reports.py` router factory (`CATEGORY_PATHS`), which produces two
   routers from one builder.

### B.1 Mount topology

- **28 root-mounted segments** — every business router is registered with a
  bare `app.include_router(x)`, so its paths live at the ROOT.
- **6 identity segments** — `auth`, `users`, `roles`, `permissions`,
  `sessions`, `tenants` are registered with `prefix="/api/v1"`
  (`app/main.py:125-130`).

### B.2 The candidates named in the mandate — A / B / C

| CANDIDATE | A. backend route exists | B. actual mounted prefix | C. Vite proxy covered it before R-1 |
|---|---|---|---|
| `/curriculum` | **NO** | (none) | no |
| `/reports` | yes | `/reports` (`reports.py:144` via `CATEGORY_PATHS["report"]`) | no |
| `/templates` | yes | `/templates` (`templates.py:71`) | no |
| `/documents` | yes | `/documents` (`documents.py:62`) | no |
| `/certificates` | yes | `/certificates` (`certificates.py:88`) | no |
| `/receipts` | yes | `/receipts` (`receipts.py:64`) | no |
| `/terms` | **NO** | (none) | no |

### B.3 Families PA-01 never named, found by reading the real router table

| SEGMENT | DECLARED IN | EVIDENCE |
|---|---|---|
| `/guardians` | `students.py` (root-mounted, no prefix) | `students.py:537,558,576` — there is no `guardians.py` |
| `/operational-forms` | `reports.py` (second router from the same factory) | `reports.py:289` `operational_forms_router = _build_router("operational_form")` |
| `/placement-tests` | `admission.py` (root-mounted, no prefix) | `admission.py:1480,1536` `"/placement-tests/{placement_test_id}/result"` |
| `/placement-results` | `admission.py` (root-mounted, no prefix) | `admission.py:1572,1629` `"/placement-results/{placement_result_id}/level-overrides"` |

### B.4 Frontend demand for each family

The mandate required each prefix to be *both* real in the backend *and* needed
for frontend reachability. The frontend never writes bare backend paths — it
calls everything as `/api/v1/...` and `resolvePath()` (`client.ts`) strips the
prefix for non-identity families — so demand was measured on the logical
`/api/v1/<family>` form across `frontend/src/**`:

| FAMILY | CALLER FILES | REPRESENTATIVE CALLERS |
|---|---|---|
| `/templates` | 9 | `TemplatesList.tsx`, `TemplateForm.tsx`, `ConfigForm.tsx`, `CertificatesList.tsx` |
| `/guardians` | 5 | `GuardianPicker.tsx`, `GuardianDetail.tsx`, `StudentForm.tsx`, `AdmissionEnroll.tsx` |
| `/certificates` | 5 | `CertificatesList.tsx`, `CertificateDetail.tsx`, `CertificateEligibility.tsx`, `student360/CertificatesTab.tsx` |
| `/receipts` | 4 | `ReceiptsList.tsx`, `ReceiptDetail.tsx`, `InvoiceDetail.tsx` |
| `/documents` | 3 | `DocumentsList.tsx`, `DocumentDetail.tsx` |
| `/placement-tests` | 2 | `api/client.ts` |
| `/placement-results` | 2 | `api/client.ts` |
| `/reports` | via `ConfigList`/`ConfigForm`/`ConfigRunner` | `` `/api/v1/${category}` `` with `category="reports"` (`App.tsx:191-194`) |
| `/operational-forms` | via the same three screens | same template literal with `category="operational-forms"` (`App.tsx:195-198`) |

`/reports` and `/operational-forms` are reached through one interpolated path
(`ConfigList.tsx:28`, `ConfigForm.tsx:59,113,114`, `ConfigRunner.tsx:28,54,64`),
which is why a literal-string census under-counts them.

---

## C. VITE PROXY PREFIXES ADDED (STEP 2)

Nine prefixes were appended to `server.proxy` in `frontend/vite.config.ts`.
Every new entry has the same shape as the twenty-one already present: same
`target` (`process.env.VITE_API_URL || 'http://localhost:8000'`),
`changeOrigin: true`, no `rewrite`, and the same HTML-`Accept` `bypass` that
keeps SPA deep links working.

| # | PREFIX ADDED | BACKEND SOURCE OF THE MOUNT |
|---|---|---|
| 1 | `/guardians` | `students.py:537,558,576` on the root-mounted students router |
| 2 | `/placement-tests` | `admission.py:1480,1536` |
| 3 | `/placement-results` | `admission.py:1572,1629` |
| 4 | `/templates` | `templates.py:71` (ADR-045 T1) |
| 5 | `/reports` | `reports.py:144` via `CATEGORY_PATHS["report"]` (T2) |
| 6 | `/operational-forms` | `reports.py:289` `_build_router("operational_form")` (T3) |
| 7 | `/documents` | `documents.py:62` (T4) |
| 8 | `/receipts` | `receipts.py:64` |
| 9 | `/certificates` | `certificates.py:88` (T5) |

**Prefix count: 21 → 30. Diff: +19 / −0 lines** (nine entries plus ten comment
lines). Blob `cca657d6d3d5f78ff63196ede1b06d70c9486e53` →
`ce58cdc1395a62a8f924a210f04022badbd31899`; 54 → 72 lines.

### C.1 Preservation checks on the modified file

| INVARIANT | RESULT |
|---|---|
| pre-existing 21 prefixes, unchanged and in their original order | preserved |
| ADR-044 Books entries `/book-source-books`, `/book-products`, `/book-packages` | untouched |
| `/api` entry (identity `/api/v1/...` handling) | untouched, still first |
| `rewrite` keys anywhere in the proxy | 0 — paths forwarded verbatim |
| duplicate keys | 0 |
| shadowing pairs (one key a prefix of another) | 0, so appending is order-safe |
| `changeOrigin: true` / `bypass` / `process.env.VITE_API_URL` | 30 / 30 / 30 |
| any change outside `server.proxy` | none |

---

## D. PREFIXES INTENTIONALLY **NOT** ADDED

| CANDIDATE | WHY NOT ADDED |
|---|---|
| `/curriculum` (singular) | No such mount exists — no `"/curriculum"` decorator path and no `APIRouter(prefix="/curriculum")` anywhere in `backend/app/`. The real family is `/curricula`, which was **already** proxied before R-1. The PA-01 item that produced this candidate is a *permission-scope* naming observation (`AdmissionEnroll.tsx:115,788` gate on `curricula.view`), not a routing defect. Adding `/curriculum` would proxy a URL nothing can serve. |
| `/terms` | No such mount exists — no `terms.py`, no `APIRouter(prefix="/terms")`, no `"/terms"` decorator path. Academic-term data is served under `/academic-years`, already proxied. |
| identity families `/auth`, `/users`, `/roles`, `/permissions`, `/sessions`, `/tenants` | Already reachable: they are mounted with `prefix="/api/v1"` (`app/main.py:125-130`) and the pre-existing `/api` entry matches every `/api/v1/...` URL. A dedicated entry would be redundant, and for `/sessions` actively harmful — see F.3. |

This is the mandate's rule honored literally: a candidate that does not exist in
the backend gets no proxy entry merely to satisfy PA-01's inherited list.

---

## E. FILES CHANGED

| FILE | STATE | DETAIL |
|---|---|---|
| `frontend/vite.config.ts` | modified | +19 / −0; 21 → 30 proxy prefixes; 72 lines, 7 861 B, blob `ce58cdc1395a62a8f924a210f04022badbd31899` |
| `frontend/src/api/proxyRouting.test.ts` | **new** | 432 lines, 17 396 B, blob `978434d47d5af8101bb6d6216888b369d83a3a33` — proxy classification only |
| `verification/EDUNOVA_R_01_VITE_PROXY_REACHABILITY_VERIFICATION_REPORT.md` | **new** | this report |

No other file was created, modified, renamed or deleted.

### E.1 Disclosure — `frontend/tsconfig.tsbuildinfo`

The mandate forbade modifying `frontend/tsconfig.tsbuildinfo` and separately
required a TypeScript validation gate. Those two instructions collide in this
repository: the `typecheck` script is `tsc -b`, and TypeScript **build mode
writes `tsconfig.tsbuildinfo` even with `--noEmit`**, and even though
`tsconfig.json` declares neither `composite` nor `incremental`. Running the
mandated gate therefore rewrote the file (`fc6da353…`, 5 920 B →
`6dbbf336…`, 5 953 B).

It was restored **byte-identical** to its pre-R-1 content from the Phase 0
off-remote backup and hash-verified back to
`fc6da353c52f1b9a028b3a50f522e3fc291686dd`. Git could not supply the original
bytes — `git hash-object` had been run without `-w`, so they were never written
to the object store; the backup was the only source.

The file's ` M` entry in `git status` is **pre-existing**: it predates R-1
(the tracked index blob is `72d2c6eb…`) and R-1 leaves it exactly as it found
it.

---

## F. TESTS ADDED (STEP 3)

One new file, `frontend/src/api/proxyRouting.test.ts` — **87 tests, all
passing**. No existing test was modified, weakened, or deleted.

### F.1 The tests read the *real* configuration

Assertions run against the actual `server.proxy` object exported by
`frontend/vite.config.ts`, not a transcription of it. Two mechanics were needed:

- **`import.meta.glob('../../vite.config.ts', { eager: true })`** rather than a
  direct `import`. A direct import pulls `vite.config.ts` into the TypeScript
  program (`tsconfig.json` has `include: ["src"]`); because `@types/node` is not
  a dependency, that emits **30 × `TS2591 Cannot find name 'process'`** and
  would have broken the very typecheck gate this act must pass. `glob` resolves
  at Vite transform time and never enters the TS program — so the test reads the
  live config with no change to `tsconfig.json` and no new dependency.
- **`// @vitest-environment node`** on line 1. Loading `vite.config.ts` pulls in
  `@vitejs/plugin-react` → esbuild, whose startup invariant
  `new TextEncoder().encode("") instanceof Uint8Array` is false under jsdom.

Classification is not approximated. The test reimplements Vite's own matcher
verbatim and iterates the keys in insertion order, first match wins:

```ts
function doesProxyContextMatchUrl(context: string, url: string): boolean {
  return (context[0] === '^' && new RegExp(context).test(url)) || url.startsWith(context)
}
```

URLs are produced by the application's own `resolvePath()` from
`src/api/client.ts`, so every case exercises the real chain **logical path →
`resolvePath` → matched proxy key**, not a hand-written URL that might differ
from what the app actually emits.

### F.2 Coverage against the seven areas the mandate required

| # | REQUIRED COVERAGE | SUITE | TESTS |
|---|---|---|---|
| 1 | every newly added route family | *the 9 newly proxied families reach their backend mount* | 18 |
| 2 | existing identity families | *identity families still keep /api/v1 and ride the /api entry* | 12 |
| 3 | existing root learning-session routes | *root-mounted learning sessions keep their existing behaviour* | 2 |
| 4 | existing attendance / session routes | *attendance and the rest of the Teaching BC do not regress* | 19 |
| 5 | ADR-044 Books prefixes | *ADR-044 Books prefixes keep routing to their own entries* | 7 |
| 6 | query strings | *a query string changes neither the wire path nor the entry* | 12 |
| 7 | the `/sessions` ambiguity | *the /sessions ambiguity resolves to two different backend paths* | 3 |
| + | allowlist shape — order, no duplicates, no shadowing | *the proxy allowlist itself* | 4 |
| + | per-entry invariants — target, `changeOrigin`, no `rewrite`, bypass | *every entry forwards verbatim to the one backend origin* | 4 |
| + | SPA deep links through `bypass` | *the bypass keeps SPA deep links working after the new entries* | 3 |
| + | negative controls | *nothing was broadened beyond the verified backend segments* | 3 |
| | | **TOTAL** | **87** |

Assertions are exact-object equality on both halves of the result —
`expect(wire('/api/v1/templates/t-1')).toEqual({ url: '/templates/t-1', key:
'/templates' })` — the wire path *and* the matched key. No suffix, substring or
"contains" check is used anywhere, so a wrong-but-similar match cannot pass. The
allowlist test is a whole-array equality (`toEqual([...PRE_R1_KEYS,
...R1_ADDED_KEYS])`), so any future edit that reorders or drops one of the 30
keys fails loudly.

The negative controls prove nothing was broadened: dev-server paths (`/`,
`/index.html`, `/src/main.tsx`, `/assets/…`, `/@vite/client`, `/@react-refresh`,
`/node_modules/.vite/deps/react.js`, `/favicon.ico`, `/vite.svg`) still match no
entry, and the two rejected candidates `/curriculum` and `/terms` match **none**
while `/curricula` still matches `/curricula`.

### F.3 The `/sessions` ambiguity

`/sessions` is the one segment that means two different things:

- identity mounts user-session reads at `/api/v1/sessions` (`prefix="/api/v1"`);
- the Teaching BC mounts LEARNING sessions at the ROOT (`attendance.py`, no
  prefix) — which is why a bare `/sessions` proxy entry already existed pre-R-1.

`resolvePath()` disambiguates before the proxy ever sees the URL: the
`LEARNING_SESSION_ROUTE = /^\/sessions(?:\/[^/]+\/attendance)?$/` branch strips
`/api/v1` only for the learning shapes and keeps it for everything else. The
suite pins both directions:

| LOGICAL PATH | WIRE URL | PROXY ENTRY |
|---|---|---|
| `/api/v1/sessions` | `/sessions` | `/sessions` (learning, root-mounted) |
| `/api/v1/sessions/s-1/attendance` | `/sessions/s-1/attendance` | `/sessions` (learning) |
| `/api/v1/sessions/user/u-9` | `/api/v1/sessions/user/u-9` | `/api` (identity) |

…and pins the matcher itself with
`expect(doesProxyContextMatchUrl('/sessions', '/api/v1/sessions/user/u-9'))
.toBe(false)`: because Vite matches from the start of the path, the bare
`/sessions` entry cannot capture an identity URL. That is also why section D's
decision holds — a `/sessions` entry added *for identity* would be
indistinguishable from the learning entry and would break one of the two.

---

## G. TEST RESULTS

### G.1 The new file

`npx vitest run src/api/proxyRouting.test.ts` → **exit 0 · Test Files 1 passed
(1) · Tests 87 passed (87)** · 1.69 s.

### G.2 Mutation check — the tests are real regression guards

To prove the 87 tests depend on the repair rather than passing vacuously, the
pre-R-1 `vite.config.ts` (blob `cca657d6…`, 21 prefixes) was temporarily put
back and the same suite re-run:

| CONFIG UNDER TEST | RESULT |
|---|---|
| pre-R-1 — 21 prefixes | **27 failed / 60 passed (87)** |
| R-1 — 30 prefixes | **87 passed (87)** |

The 27 that flip are exactly the assertions about the nine new families and the
allowlist shape. The 60 that pass either way are the pre-existing-behaviour
guards — passing under both configurations is their purpose.

Both files were restored from copies held **outside** the repository and
hash-verified afterwards: `vite.config.ts` back to
`ce58cdc1395a62a8f924a210f04022badbd31899` and `proxyRouting.test.ts` back to
`978434d47d5af8101bb6d6216888b369d83a3a33` (both re-confirmed at the end of the
act).

### G.3 Whole frontend suite

`npx vitest run` → **Test Files 1 failed | 50 passed (51) · Tests 1 failed | 783
passed (784)** · 59.95 s.

The single failure is **pre-existing and unrelated to R-1**:

```
FAIL src/screens/Schedule.act08.test.tsx
  > Schedule — ACT-08 teacher identity boundary
  > never claims the current principal is a teacher
  AssertionError: expected 'loginScheduleSaturday 5 Sept — Friday…' not to contain 'u1'
```

It is a date-dependent substring collision, not a routing fault. The assertion
is `expect(container.textContent).not.toContain('u1')`; today is Saturday
2026-09-05, so the rendered week is *Saturday 5 Sept — Friday 11 Sept* and the
Thursday day-chip renders `Thu` + `10` = `Thu10`, which contains `u1`. Proven
independent of this act by re-running that one file with the pre-R-1
`vite.config.ts` in place **and** `proxyRouting.test.ts` removed — byte-for-byte
the same failure. Repairing it is outside R-1's scope ("unrelated frontend
fixes" are forbidden), so it is recorded here and left alone.

---

## H. TYPESCRIPT AND LINT

| GATE | COMMAND | RESULT |
|---|---|---|
| project typecheck, build mode | `npm run typecheck` → `tsc -b --noEmit` | **exit 0** |
| project typecheck, direct | `npx tsc --noEmit -p tsconfig.json` | **exit 0** — re-run as the last gate of the act; unlike build mode it does not write `tsconfig.tsbuildinfo` (verified still `fc6da353…` afterwards) |
| build-mode compile | `npx tsc -b` | **exit 0** |
| lint | `npm run lint` → `eslint .` | **UNAVAILABLE — explicitly not a pass** |

**ESLint is not installed in this repository.** `node_modules/.bin/` contains no
`eslint` binary, there is no `eslint.config.*` or `.eslintrc*` in `frontend/` or
at the repo root, and `eslint` is absent from `package.json`, so `npm run lint`
fails with `'eslint' is not recognized as an internal or external command`. Per
the mandate that is reported as an unavailable gate rather than claimed as a
pass. No ESLint dependency or configuration was added — doing so would be
outside R-1's allowed changes.

The new test file introduces no `any`, no `@ts-ignore` and no `eslint-disable`.
Its proxy-entry shape is declared locally (`type ProxyEntry = { … }`), so nothing
under `src/` gains a compile-time dependency on Vite's own types.

---

## I. RUNTIME RESULTS (STEP 4)

Both servers were started locally and both were stopped again at the end of the
act. Before booting the backend, `app/main.py` was checked and confirmed to have
**no startup hook, no `create_all`, and no Alembic invocation**, so starting it
could not touch the database schema. **Zero database writes were made.**

- backend — `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1
  --port 8000`; `/health` → **200**
- frontend — the Vite dev server on `http://localhost:5173`

### I.1 Probe A — with the backend deliberately down

This is the discriminator between "the dev server answered" and "the proxy
handed the request on":

| REQUEST via `:5173` | STATUS | MEANING |
|---|---|---|
| the 9 new families | **500** | matched a proxy entry, forwarded, `ECONNREFUSED` from the target |
| `/curriculum`, `/terms` | **404** | matched nothing — the dev server answered; the request never left it |

Before R-1 the nine families behaved like the second row. That transition on its
own demonstrates the allowlist repair took effect.

### I.2 Probe B — backend up: identical responses through both paths

Every path was requested twice — once through the dev server
(`http://localhost:5173/<path>`) and once straight at the backend
(`http://127.0.0.1:8000/<path>`) — and the two responses compared:

| PATH | VIA `:5173` | DIRECT `:8000` | BACKEND REACHED |
|---|---|---|---|
| `/guardians` | 401 | 401 | yes |
| `/placement-tests` | 401 | 401 | yes |
| `/placement-results` | 401 | 401 | yes |
| `/templates` | 401 | 401 | yes |
| `/reports` | 401 | 401 | yes |
| `/operational-forms` | 401 | 401 | yes |
| `/documents` | 401 | 401 | yes |
| `/receipts` | 401 | 401 | yes |
| `/certificates` | 401 | 401 | yes |
| identity, e.g. `/api/v1/users` | 401 | 401 | yes — unchanged by R-1 |
| `/curricula` (pre-existing entry) | 401 | 401 | yes — unchanged by R-1 |
| `/attendance` | 405 | 405 | yes — GET is not allowed on that path |
| `/finance` | 404 | 404 | yes — no bare `GET /finance` route exists |

The 401s returned through `:5173` carry the backend's own signature —
`server: uvicorn` and body
`{"code":"UNAUTHORIZED","message":"Authentication required"}` — byte-identical to
the direct `:8000` response. A Vite 404 has neither. The `405` and `404` rows are
equally strong evidence: those are the backend's own routing decisions,
reproduced exactly through the proxy.

### I.3 SPA deep links still work

Seven of the nine new prefixes are also client-side routes, so a browser opening
`http://localhost:5173/certificates` must receive the SPA, not a proxied API
response. Each entry's `bypass` returns `/index.html` when `Accept` contains
`text/html`. Verified live: `/templates`, `/reports`, `/operational-forms`,
`/documents`, `/receipts`, `/certificates` and `/guardians` — plus the
pre-existing `/students` and `/` — all return **200 `text/html`** serving
`index.html`, while the same paths with `Accept: application/json` return the
backend's 401.

### I.4 Cleanup

Both servers were terminated (`taskkill`, PIDs 20596 and 9108); nothing was left
listening. The two background-task "exit code 1" notices are that termination,
not a server failure.

---

## J. PRODUCTION REVERSE-PROXY STATUS — **UNKNOWN**

R-1 repaired *development* reachability only. Production reachability cannot be
asserted, and the mandate forbids inventing the configuration. The evidence, all
from inside the repository:

| SOURCE | FINDING |
|---|---|
| tracked-file search for nginx / Apache / Caddy / Traefik / Cloudflare / ingress / `*.conf` | **no such file exists** (re-verified: zero matches) |
| `docker-compose.yml` | two services only — `db` (line 17) and `app` (line 33), plus the `edunova_pgdata` volume; no proxy service and no static-frontend service |
| `Dockerfile` | packages the backend alone: `CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]` |
| `docs/operations/DEPLOYMENT_RUNBOOK.md:166` | "No reverse proxy / TLS / process supervision is configured in this repository; those are deployment-vehicle decisions outside this runbook (no such infrastructure exists today)." |
| `docs/architecture/adr/ADR-043-frontend-pilot-mvp.md:52` | records the dev proxy as the pilot's transport assumption |

Consequence to carry forward, not fixed here: whatever serves the built frontend
in production must route the same 30 root prefixes to the backend origin.
Nothing in this repository does that today, and R-1 did not create it.

---

## K. DOWNSTREAM CONDITIONS EXPOSED BUT **NOT** FIXED

A reachability repair makes previously invisible application-level responses
visible. Per the mandate these are recorded, not repaired:

| CONDITION | OBSERVED | ASSESSMENT |
|---|---|---|
| all nine new families require authentication | 401 `{"code":"UNAUTHORIZED","message":"Authentication required"}` on unauthenticated requests | **expected, not a defect** — it is the proof that the backend's own auth layer was reached |
| `GET /finance` | 404 | there is no bare collection route on that segment; the real endpoints are deeper. Not a proxy fault, not touched |
| `GET /attendance` | 405 Method Not Allowed | that path is not a GET collection; correct backend behaviour, not touched |
| `curricula.view` permission-scope naming at `AdmissionEnroll.tsx:115,788` | unchanged | a permission-vocabulary question, not routing; it belongs to a permissions/governance act, not to R-1 |
| `Schedule.act08.test.tsx` date-dependent assertion | 1 pre-existing test failure | diagnosed in G.3, left alone as an unrelated frontend fix |

No 500-class application error occurred once the backend was up. Whether each
family behaves correctly *after* authentication is a functional question that
R-1 neither tested nor was authorized to test.

---

## L. SCOPE CONFIRMATION

| FORBIDDEN AREA | STATUS |
|---|---|
| backend code | **untouched** — `git status -- backend` is empty |
| database, schema, data | **untouched** — zero writes; `app/main.py` verified to have no `create_all` and no Alembic call before the server was started |
| migrations | **untouched** — `git status -- alembic` is empty |
| domain logic, permissions, RBAC | **untouched** |
| Product Truth, governance decisions, ADRs, docs | **untouched** — `git status -- docs` is empty |
| Admission → Student, Guardian model, Finance, Curriculum model | **untouched** — only URL prefixes were added |
| UI redesign, unrelated frontend fixes | **none** — the pre-existing `Schedule.act08` failure was diagnosed and deliberately left alone |
| generated files | **none added or edited**; `frontend/tsconfig.tsbuildinfo` is byte-identical to its pre-R-1 content (`fc6da353c52f1b9a028b3a50f522e3fc291686dd`, re-verified) — see E.1 |
| Git history | **unchanged** — HEAD is still `e701e957b97a629171cbef8d6aa87e64137090e4` on `refs/heads/feat/frontend-ux-01` |
| commit | **none** — nothing staged (`git diff --cached` empty) |
| push, fetch, remote configuration | **none** |

### L.1 Final working-tree state

```
 M frontend/tsconfig.tsbuildinfo      pre-existing; restored to pre-R-1 bytes
 M frontend/vite.config.ts            R-1, +19 / -0
?? frontend/src/api/proxyRouting.test.ts
?? verification/EDUNOVA_R_01_VITE_PROXY_REACHABILITY_VERIFICATION_REPORT.md
```

`git diff --stat` → `frontend/vite.config.ts | 19 +++++++++++++++++++` and the
one pre-existing `tsconfig.tsbuildinfo` line. Nothing is staged; nothing is
committed.

### L.2 Standing risk restated — outside R-1's authority to fix

`backend/.env` with live values is committed in ancestor `7727b63`, so **any push
of this branch would publish credentials.** Rotation of `SECRET_KEY` and both
database passwords, or a history rewrite across the branch tips that carry that
commit, must precede any push. R-1 changed nothing about this and no push was
made.

---

**R-1 COMPLETE — STOP.** No further act, including R-2, was performed.















