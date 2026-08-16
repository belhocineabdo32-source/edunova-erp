# EDUNOVA ERP — H-4 LOGIN FIX & FULL BROWSER PILOT RE-EVALUATION

**Act:** H-4 bounded frontend pilot hardening (one-field login payload correction) + mandatory full browser re-evaluation
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` · branch `chore/tech-003-repository-hygiene` · tag v2.0.0 intact · ADR-043 ARB-RATIFIED
**Date:** 2026-08-14
**Release boundary:** no release, no tag, no version bump. v2.0.0 unchanged. No backend/domain/schema/migration change. Throwaway PostgreSQL (`edunova_pilot_eval`) used and dropped; dev DB untouched (head `c2a3b4c5d6e7`). No credentials committed (env-only; verified by grep).

---

## 1. H-4 Implementation — DONE

`frontend/src/auth/AuthContext.tsx`: login payload changed from `{ username, password }` to `{ email: username, password }` — matching the certified backend `LoginRequest` (`app/api/v1/identity/schemas.py`, `email: EmailStr` + `password`). One field, one file. No backend change, no redesign, no new endpoint.

## 2. Exact Files Changed

| File | Change |
|---|---|
| `frontend/src/auth/AuthContext.tsx` | H-4 login payload field `username` → `email` (+ contract comment) |
| `frontend/src/auth/AuthContext.test.tsx` | H-4 assertion added: login body `=== { email, password }`, no `username` key |
| `frontend/scripts/pilot-evaluate.mjs` | Full J1–J4 + roles + tenant-isolation browser evaluation script (env credentials only); client-side (popstate) navigation for the teacher direct-access test (in-memory JWT — full reload logs out by design) |
| `verification/PILOT_BROWSER_EVALUATION/setup_eval_env.py` | NEW — deterministic throwaway-PG eval setup (db/api phases; credentials env-only) |
| `verification/PILOT_BROWSER_EVALUATION/` | Browser evidence: result.json + 16 screenshots |

## 3. Frontend Tests — **21 passed (4 files), 0 failed**

Includes the new H-4 body assertion in AuthContext.test.tsx. None weakened/deleted.

## 4. Backend Tests — **2,542 passed / 0 failed** (full suite; baseline unchanged; zero backend modifications)

## 5. Typecheck — `tsc -b --noEmit` clean (exit 0)

## 6. Build — `vite build` clean (194.66 kB JS / 7.39 kB CSS)

## 7. J1 Browser Result — **PASS** (Chrome via Playwright, headless)

Login (`admin@edunova.com`) → landed `/dashboard`; **/users/me** loaded (nav + topbar render from server claims); Students nav → **STU-DEMO1 + STU-DEMO2** rows; student detail → **“Demo Student One”** with enrollment + attendance sections. Screenshots 10–12.

## 8. J2 Browser Result — **PASS** (School Admin)

Groups nav → **G-A1 · status PLANNING** (live PG groupstatus enum proof) → group detail **“Group A1”** with student/enrollment context. Screenshots 13–14.

## 9. J3 Browser Result — **PASS** (School Admin)

Lessons nav → lesson list → Open → **SCHEDULED** → **Start lesson** → IN_PROGRESS (Complete form) → topic/materials filled → **Complete lesson** → **COMPLETED**. Teaching v2 state machine exercised live in the browser; no Teaching v2/event change. Screenshots 15–18.

## 10. J4 Browser Result — **PASS** (School Admin)

Attendance nav → sessions table → enrollment selector showed **“… · student … · ACTIVE”** → “Acting on enrollment” context + ACTIVE badge (Record enabled) → status `present` → **“Attendance recorded”** notice → **persisted row “Present”** in the records table. H-3 UX verified live. Screenshots 19–21.

## 11. Authentication — **PASS**

H-4 fix live-verified: `{email, password}` → 200 → JWT → `/users/me` claims → authenticated SPA. In-memory token behavior verified (full reload returns to login — ADR-043 design; no storage).

## 12. Tenant Isolation — **PASS**

Teacher in **tenant B** (separate school): Students screen shows **“No students”**; **zero tenant-A students visible**; nav renders from tenant-B claims. Server-side tenant resolution only — frontend never supplies `tenant_id` as authority (grep-verified: only DTO display uses). Screenshot 25.

## 13. Permissions — **PASS** (with L-2 finding on super_admin enumeration)

| Role | Browser nav | Actions verified |
|---|---|---|
| School Admin | Dashboard, Students, Groups, Lessons, Attendance (all 5 ✓) | J2/J3/J4 full execution incl. record |
| Teacher | Dashboard, Students, Lessons, Attendance (Groups hidden ✓) | Direct `/groups` → **403 “Request failed (403)”** (rejected, client-side nav); attendance manual-enrollment-id fallback works (no `enrollments.view` required) |
| super_admin | Dashboard, Students only (see L-2) | J1 executed |

## 14. Console/Runtime Errors

- `404` ×1 — missing favicon (P3 cosmetic).
- `403` ×2 — the teacher's two `/groups` attempts (expected rejection evidence).
- **0 page errors, 0 uncaught exceptions.** 67 API responses captured; only the two expected 403s.

## 15. Screenshots/Evidence

`verification/PILOT_BROWSER_EVALUATION/`: result.json + 16 screenshots (10–12 J1; 13–14 J2; 15–18 J3; 19–21 J4; 22–24 roles; 25 tenant isolation; 10b School Admin dashboard).

## 16. Remaining Findings

**P0:** none.

**L-2 (P1) — super_admin permission enumeration gap (backend-side, NOT fixed — STOP per Failure Rule).** `/users/me` returns super_admin's “informational” canonical permission list (28 codes, seeded pre-pilot) which lacks `groups.view`, `teaching.view`, `attendance.view`, `enrollments.view`, etc. The API **allows** super_admin everything (global bypass at check time), but the frontend nav — correctly showing only backend-reported permissions — offers super_admin just Dashboard + Students. Root cause: backend identity seed/canonical list (`scripts/seed_identity_roles.py` super_admin spec) is stale for the pilot BC codes. **Classification: STOP — OUTSIDE H-4 AUTHORIZATION** (backend change required; the frontend is behaving exactly as specified by ADR-043's permission model). Recommended next act: authorize a bounded backend identity-seed correction (add pilot BC codes to super_admin's canonical list — or Board chooses to leave super_admin enumeration as-is since School Admin covers the pilot).

**P2:** student search param best-effort (backend ignores `search`); refresh-token silent rotation not wired.

**P3:** favicon missing (console 404); dashboard counts fetch full lists.

## 17. Final Verdict

**PILOT PASS WITH FINDINGS**

All four journeys (J1–J4) executed successfully in a real browser against the real PostgreSQL backend with seeded demo data — authentication, /users/me, tenant isolation (cross-tenant verified), permission-aware navigation (School Admin full; Teacher restricted with rejected 403), Teaching v2 lesson lifecycle, and attendance recording with persistence all verified live. The single remaining finding (L-2) is a backend-side super_admin permission-enumeration staleness that does not block the pilot (School Admin covers all pilot journeys); it requires a separate backend authorization and was correctly left untouched under the H-4 Failure Rule.

**STOP — OUTSIDE H-4 AUTHORIZATION:** L-2 (backend identity seed: super_admin canonical permission list missing pilot BC codes). Not fixed; classified for Board/next-act authorization.

No release. No tag. No version bump. v2.0.0 remains `f0793947`. Dev DB untouched. Project scale 10.79.0.
