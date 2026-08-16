# EDUNOVA ERP — FRONTEND PILOT MVP — HARDENING & RE-EVALUATION REPORT

**Act:** Bounded hardening H-1/H-2/H-3 + mandatory browser re-evaluation (ADR-043 scope)
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` · branch `chore/tech-003-repository-hygiene` · tag v2.0.0 intact · ADR-043 ARB-RATIFIED
**Date:** 2026-08-14
**Release boundary:** no tag, no release, no version bump, no v2.1.0 — v2.0.0 unchanged. No migration, no domain change, no Teaching v2/TEACH-002/ADR-042 change. Throwaway PostgreSQL (`edunova_pilot_eval`) used and dropped; dev DB untouched (head `c2a3b4c5d6e7`).

---

## 1. H-1 Implementation Result — DONE (with one dev-runtime correction)

- **Central route mapping added to `src/api/client.ts`**: `resolvePath()` maps frontend logical paths to the actual router registrations verified against `app/main.py` — identity routers (`/api/v1/auth/login|refresh|logout`, `/api/v1/users/me`, `/api/v1/tenants/switch`) keep the `/api/v1` prefix; every business route (`/students`, `/groups`, `/enrollments`, `/lessons`, `/sessions`, `/attendance`, …) is served at the root. Applied centrally inside `request()` — no per-screen path hacks. Every pilot endpoint re-verified against source (main.py include_router registrations + attendance/enrollments router decorators).
- **Dev proxy updated in `vite.config.ts`**: the six business prefixes are proxied to the backend alongside `/api`.
- **H-1 dev-runtime correction (browser-found)**: the first proxy revision also intercepted *page navigations* (`Accept: text/html`) — direct URL entry to `/students` returned the backend's 401/405 instead of the SPA. Fixed with a `bypass` returning `/index.html` for HTML navigations on every proxied prefix. Verified live: HTML navigation → SPA served; API XHR → proxied (401 when unauthenticated).

## 2. H-2 Implementation Result — DONE

- Canonical API-boundary attendance statuses added to `src/api/client.ts`: `AttendanceStatusValue = 'present' | 'late' | 'absent' | 'excused'`, `ATTENDANCE_STATUSES` (value + separate display label), `attendanceStatusLabel()`. Source-verified: `app/models/attendance.py` (`AttendanceStatus = present/late/absent/excused` — the legacy schema boundary; ADR-032 §10) and live-verified in the previous evaluation (uppercase name-tokens are rejected by the API).
- `Attendance.tsx` now submits lowercase values and renders display labels separately from API values. No second attendance status model; backend contract untouched.

## 3. H-3 Implementation Result — DONE

- `Attendance.tsx` now: loads the enrollment list (when the user holds `enrollments.view`) and renders an enrollment **selector** showing enrollment id · student id · status; shows an **“Acting on enrollment …” context line** with the ACTIVE badge; always shows the rule hint “Attendance can only be recorded for an active enrollment…” ; **disables the Record button** for non-ACTIVE enrollments and explains why.
- Roles without `enrollments.view` (Teacher) keep a manual enrollment-id input and still see the ACTIVE-enrollment rule + backend error surfacing — no new permission requirement introduced.
- `alert-info` CSS added (one design-token-consistent class). No domain/API/DB/business-rule change.

## 4. Files Changed

| File | Change |
|---|---|
| `frontend/src/api/client.ts` | H-1 `resolvePath` + H-2 status contract (`AttendanceStatusValue`, `ATTENDANCE_STATUSES`, `attendanceStatusLabel`, `recorded_at` on `AttendanceRecord`) |
| `frontend/vite.config.ts` | H-1 business-prefix proxies + HTML-navigation bypass |
| `frontend/src/screens/Attendance.tsx` | H-2 lowercase submission/display + H-3 enrollment-selector/ACTIVE-badge/disabled-record UX |
| `frontend/src/styles.css` | `alert-info` class |
| `frontend/src/api/client.test.ts` | Path-resolution + H-2 assertions (strengthened, none deleted) |
| `frontend/src/screens/Attendance.test.tsx` | NEW — H-2 submission contract, H-3 ACTIVE/PENDING/fallback UX (4 tests) |
| `frontend/scripts/pilot-evaluate.mjs` | NEW — Playwright browser evaluation script (`npm run pilot:eval`) |
| `frontend/package.json` | `playwright` devDependency + `pilot:eval` script (evaluation tooling only) |
| `verification/PILOT_BROWSER_EVALUATION/` | NEW — browser evidence (result.json + 7 screenshots) |

## 5. Frontend Tests — **21 passed (4 files), 0 failed**

- Existing: ApiClient 5 (assertions corrected to the verified contract), AuthContext 3, AppShell/PermissionGate 5 — **none weakened or deleted** (path assertions strengthened to the true routes).
- New: resolvePath ×3, ATTENDANCE_STATUSES ×1, Attendance screen ×4 (lowercase submission; ACTIVE enables / PENDING disables; enrollments.view fallback).
- H-2 coverage includes all four API values: present, late, absent, excused.

## 6. Backend Tests — **2,542 passed / 0 failed** (full suite; baseline unchanged — zero backend modifications; pilot suite `test_pilot_backend.py` green)

## 7. Typecheck — `tsc -b --noEmit` **clean** (exit 0)

## 8. Production Build — **clean** (`vite build`: 194.66 kB JS / 7.39 kB CSS, gzip 60.59 kB / 1.97 kB)

## 9. J1 Browser Result — **BLOCKED AT LOGIN (L-1)** — evidence in `PILOT_BROWSER_EVALUATION/02-j1-login-result.png`

Login form renders (screenshot `00-boot-login.png`); submitting `admin@edunova.com` / `Admin123!` fails with the on-screen alert **“Request failed (422)”**. Root cause (live-verified against the running backend): the frontend sends `{username, password}`; the certified backend `LoginRequest` (`app/api/v1/identity/schemas.py`) requires `{email, password}` → 422 VALIDATION_ERROR. **`{email, password}` returns 200** (verified live). Classification: **STOP — outside the named H-1/H-2/H-3 corrections — AUTHORIZATION REQUIRED** (the fix itself is a one-field frontend-only correction inside ADR-043's J1 journey; no backend/domain/governance change). **Not implemented in this act** per the Failure Rule.

## 10–12. J2/J3/J4 Browser Results — **NOT REACHED (blocked by L-1)**

All three entry points verified in the browser as far as authentication allows: direct URLs `/groups`, `/lessons`, `/attendance` correctly redirect to `/login` (route guard evidence). Journeys themselves could not execute because no session can be established (L-1).

## 13. Authentication Result — **FAIL (frontend defect L-1)** — backend authentication verified working (200 with `{email,password}`); the frontend's login payload is wrong. JWT handling itself unchanged (in-memory only, verified: no localStorage/sessionStorage usage in `src/`).

## 14. Tenant Isolation Result — **PASS (unchanged)**

Frontend still never supplies `tenant_id` as an authority: `src/` grep shows `tenant_id` only as DTO display (`AuthContext` state copy from login response, `AppShell` topbar display). Server-side resolution via JWT claims unchanged; backend 403 paths pre-certified.

## 15. Permission Result — **PASS at contract level; browser role test blocked by L-1**

Frontend nav permissions unchanged and unit-tested (Teacher-like subset hides Groups/Lessons). H-3's enrollment-list UI degrades correctly for roles without `enrollments.view` (tested). Full browser role walk (School Admin vs Teacher) could not run — login blocked.

## 16. Console/Runtime Errors

- **422 on login** — L-1 (see §9). The only business-blocking error.
- **2× 404** — missing favicon (no favicon declared in `index.html`; browser auto-requests `/favicon.ico`). Cosmetic.
- **0 page errors, 0 uncaught exceptions, 0 failed XHRs** beyond the above.
- First proxy revision produced 401/405 on deep-link navigations — fixed within H-1 (§1).

## 17. Remaining P0 Findings

**One:** L-1 login payload mismatch (`username` → `email`; one-line frontend fix in `AuthContext.tsx`). Classified: **STOP — outside named H-1/H-2/H-3 — AUTHORIZATION REQUIRED**; frontend-only, inside ADR-043, no backend/domain/governance impact.

## 18. Remaining P1 Findings

None new. (Previous U-3 attendance-enrollment context is addressed by H-3 at the UI level; the H-3 rule hint + disabled state cover it.)

## 19. Remaining P2/P3 Findings

- P2: student search `search` param best-effort (backend ignores it); refresh-token silent rotation not wired.
- P3: favicon missing (console 404s); dashboard count fetch.

## 20. Overall Pilot Verdict

**PILOT BLOCKED**

- H-1/H-2/H-3 are **implemented and verified** (21 frontend tests incl. new H-2/H-3 coverage; typecheck; production build; 2,542 backend tests; dev proxy verified live; route guard verified in-browser; tenant/permission boundaries unchanged).
- The **mandatory browser execution of J1–J4 is blocked by L-1** — the login form cannot establish a session, so no authenticated journey can run in the browser. Evidence captured (screenshots + result.json in `verification/PILOT_BROWSER_EVALUATION/`).

**STOP — AUTHORIZATION REQUIRED:** L-1 (login payload field: `username` → `email` in `AuthContext.tsx`). It is outside the named H-1/H-2/H-3 corrections; per the act's Failure Rule it was **not implemented**. It is a bounded, frontend-only, one-field correction inside ADR-043's J1 journey (no migration, no domain change, no new endpoint, no new capability, no Teaching v2/v2.0.0 impact). **Next act:** authorize L-1 (as bounded hardening H-4 or equivalent), implement it, then re-run `npm run pilot:eval` for the full J1–J4 browser pass.

No release. No tag. No version bump. v2.0.0 remains unchanged.
