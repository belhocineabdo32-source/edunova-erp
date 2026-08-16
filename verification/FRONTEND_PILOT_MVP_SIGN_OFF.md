# EDUNOVA ERP — FRONTEND PILOT MVP — FORMAL SIGN-OFF

**Act:** Governance sign-off (sign-off only — zero application/domain/database changes)
**Date:** 2026-08-14
**Repository:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0) · branch `chore/tech-003-repository-hygiene`

---

## 1. Source of Truth

| Artifact | Status |
|---|---|
| ADR-043 — Frontend Pilot MVP | **ARB-RATIFIED** (`docs/architecture/adr/ADR-043-frontend-pilot-mvp.md`; `verification/ADR_043_ARB_RATIFICATION.md`, 15/15 PASS) |
| Implementation | Complete (React+TS+Vite SPA, 10 screens, 3 backend readiness changes) |
| Live Pilot Evaluation | `verification/FRONTEND_PILOT_MVP_EVALUATION_REPORT.md` — PILOT PASS WITH FINDINGS |
| Hardening & Re-evaluation | `verification/FRONTEND_PILOT_MVP_HARDENING_AND_RE_EVALUATION_REPORT.md` (H-1/H-2/H-3) |
| H-4 Login Fix & Full Browser Re-evaluation | `verification/H4_LOGIN_FIX_AND_BROWSER_RE_EVALUATION_REPORT.md` — PILOT PASS WITH FINDINGS |
| Browser evidence | `verification/PILOT_BROWSER_EVALUATION/` (result.json + 16 screenshots) |

## 2. Verified Acceptance Checklist

| Criterion | Result |
|---|---|
| J1 — Auth → Students (login, /users/me, list, detail) | **PASS** (browser) |
| J2 — Groups → Detail → Students | **PASS** (browser) |
| J3 — Lesson Start/Complete (SCHEDULED → IN_PROGRESS → COMPLETED) | **PASS** (browser) |
| J4 — Attendance View/Record/Persist (ACTIVE-enrollment rule honored) | **PASS** (browser) |
| Authentication (H-4: `{email, password}` per certified `LoginRequest`) | **PASS** |
| Tenant isolation (tenant-B user sees no tenant-A data; server-side resolution) | **PASS** |
| Permission enforcement (School Admin full; Teacher restricted, `/groups` → 403) | **PASS** |
| Browser evaluation (Playwright/chrome, real PG + seeded demo data) | **PASS** |
| Frontend tests | **21 passed (4 files), 0 failed** |
| Backend tests | **2,542 passed, 0 failed** (unchanged baseline) |
| TypeScript typecheck | **Clean** |
| Production build | **Clean** (194.66 kB JS / 7.39 kB CSS) |
| No secrets committed | **Verified** (grep-clean; eval credentials env-only) |
| No migration | **Verified** (zero alembic changes) |
| No domain contract change | **Verified** |
| No new capability / new BCMP | **Verified** |
| Teaching v2 / TEACH-002 / ADR-042 | **Unchanged (FROZEN)** |
| v2.0.0 tag / release | **Unchanged** — no release, no tag |

## 3. Scope Compliance (ADR-043 boundary)

- React + TypeScript + Vite SPA — exactly the 10 authorized screens; Dashboard remains a navigation shell only.
- Backend limited to exactly: ① CORS allow-list (`CORS_ORIGINS`), ② `GET /api/v1/users/me`, ③ pilot-scoped pagination (limit/offset on the 4 pilot list endpoints).
- H-1, H-2, H-3, H-4 — implemented and verified.
- No Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment wiring, GroupPriceSet, C8, Finance v1.2, teaching-advisor, Universal Person, BCMP-016, or any new BCMP/capability was touched.

## 4. Known Finding (Non-Blocking)

**L-2 — super_admin permission enumeration gap.**
super_admin's canonical permission enumeration (informational role list returned by `/users/me`) does **not** include:
- `groups.view`
- `teaching.view`
- `attendance.view`
- `enrollments.view`

Consequence: the permission-aware navigation (which correctly renders only backend-reported permissions) shows super_admin Dashboard + Students only. Backend authorization checks still bypass for super_admin, and the **School Admin role covers every pilot journey** — L-2 does not block the pilot.

**L-2 is recorded as a KNOWN, NON-BLOCKING finding. It was NOT fixed in this act. L-2 remediation — including any backend permission-seed modification — requires separate Board authorization.**

## 5. Final Verdict

# FRONTEND PILOT MVP = SIGNED OFF

**PILOT PASS WITH FINDINGS** — one known, non-blocking finding (L-2) recorded for future Board consideration.

## 6. Final State

| Item | State |
|---|---|
| ADR-043 | **ARB-RATIFIED** (unchanged — no sign-off status exists in the ADR convention; ratification remains the authoritative ADR state) |
| FRONTEND PILOT MVP | **SIGNED OFF** |
| J1–J4 | **PASS** |
| L-2 | **KNOWN FINDING / NON-BLOCKING** |
| IMPLEMENTATION | **COMPLETE** |
| RELEASE | **UNCHANGED** |
| TAG | **UNCHANGED** (v2.0.0 = `f0793947`) |
| v2.0.0 | **UNCHANGED** |
| TEACHING v2 / TEACH-002 / ADR-042 | **FROZEN / UNCHANGED** |
| Open governance items | F-01…F-04, R-01, C-1, C-2 remain open; P/D-1…P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT |

**STOP.** Pilot sign-off complete. No L-2 remediation and no new feature implementation proceeds without separate authorization.
