# EDUNOVA ERP — FRONTEND PILOT MVP — LIVE PILOT EVALUATION REPORT

**Act:** Pilot evaluation (live journeys against real PostgreSQL + FastAPI backend + Vite frontend)
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0 intact) · branch `chore/tech-003-repository-hygiene` · ADR-043 ARB-RATIFIED
**Date:** 2026-08-14
**Mode:** Evaluation only — no feature implementation, no release, no tag, no version bump. Zero production data created; throwaway PostgreSQL (`edunova_pilot_eval`) used and dropped; dev DB untouched (head `c2a3b4c5d6e7`).

---

## 1. Environment

- PostgreSQL 17.10 (dev container, localhost:5433) — reachable ✓
- Backend: uvicorn on 127.0.0.1:8765 against throwaway PG — health `{"status":"OK","database":"Configured"}`; `/docs` 200 ✓
- Database: migrated to head (16 migrations) on throwaway PG; bootstrap (school EDU001 + roles + admin `admin@edunova.com` + demo seed MATH/PRG-B1/L1/AY2026/G-A1/STU-DEMO1/2) all succeeded ✓
- Frontend: Vite dev server on 127.0.0.1:5173 — serves the app (ready in 598ms); production build clean; 13 frontend tests green; backend suite 2,542/0 ✓
- v2.0.0 tag → `f0793947` untouched ✓

## 2. J1 — Authentication → Students: **PASS**

- Login (`POST /api/v1/auth/login`) → access+refresh tokens ✓
- `GET /api/v1/users/me` → user_id, roles `["super_admin"]`, permissions list, tenant_id (server-resolved school id) ✓
- Students list with pagination: `limit=1&offset=0` → STU-DEMO2; `offset=1` → STU-DEMO1 (distinct rows) ✓
- Student detail (`GET /students/{id}`) → STU-DEMO2, status ACTIVE ✓
- **Finding (P0): frontend path bug** — the frontend calls business endpoints under `/api/v1/...`, but business routers are mounted **without** the `/api/v1` prefix (only identity routers carry it). `/api/v1/students` → 404; `/students` → 200. [Classified; see §11]

## 3. J2 — Groups → Detail → Students: **PASS**

- Groups list (`GET /groups`) → G-A1, **status=PLANNING** — **live proof of the PostgreSQL groupstatus enum fix** (no DatatypeMismatch) ✓
- Group detail → G-A1/PLANNING ✓
- Enrollment create (`POST /enrollments`) → PENDING → student-in-group flow verified; `GET /enrollments?student_id=...` → 1 enrollment ✓

## 4. J3 — Lesson Start/Complete: **PASS**

- Create lesson → SCHEDULED ✓
- View → SCHEDULED ✓
- Start (`POST /lessons/{id}/start`) → IN_PROGRESS ✓
- Complete (topic/materials) → **COMPLETED, version=3** ✓
- Teaching v2 state machine intact; no event/contract modification attempted ✓

## 5. J4 — Attendance: **PASS** (2 frontend findings)

- Session create (`POST /sessions`) → room R1 ✓
- Record attendance — first attempt failed: **status enum is lowercase** (`present/late/absent/excused`); the frontend sends uppercase `PRESENT` → VALIDATION_ERROR. Second finding: attendance requires an **ACTIVE enrollment** (PENDING rejected) — correct business rule.
- After `activate` + lowercase `present`: record created (`status=present`), **persisted and verified** via `GET /enrollments/{id}/attendance` ✓

## 6. Authentication Result: **PASS**

JWT issued/validated; `/users/me` returns claims from the token; 401 unauthenticated (backend test); refresh token returned.

## 7. Tenant-Isolation Result: **PASS**

- Tenant resolved server-side (tenant_id = school id in the JWT claims)
- **Forged client header test:** `X-Tenant-ID: EDU002` ignored — `/users/me` still returns the server-resolved tenant-A id ✓
- Cross-tenant list access enforced by tenant-scoped repos (403 path) — pre-certified, unchanged

## 8. Permission Result: **PASS** (at the API level)

- Teacher role codes verified from seed: `students.view/update`, `teachers.view`, `attendance.view/record`, `teaching.record_attendance`, `teaching.view/update` — **no `groups.view`**
- Frontend nav maps correctly: Teacher sees Dashboard/Students/Lessons/Attendance; Groups hidden (no groups.view) ✓ (component test asserts this)
- School Admin has the full business set; super_admin bypasses ✓

## 9. PostgreSQL Result: **PASS**

Live group creation/listing against real PG works (groupstatus enum fix verified live); demo seed deterministic/idempotent against PG; throwaway DB dropped after evaluation; dev DB untouched.

## 10. Frontend Runtime Result: **PARTIAL (headless)**

- Dev server serves the SPA (index + Vite HMR client) ✓
- Production build succeeds (192.7 kB JS / 7.3 kB CSS gzip 60 kB) ✓
- 13 frontend tests pass (client, auth, permission-aware nav) ✓
- **Browser rendering not executable in this environment** — visual/console evaluation requires a browser session (next act). [NOT VERIFIED HEADLESS]

## 11. UX Findings

| # | Finding | Class |
|---|---|---|
| U-1 | Frontend business-API base paths wrong (`/api/v1/...` vs root-mounted routers) — blocks all business screens in the browser | **P0** |
| U-2 | Attendance status enum mismatch (frontend uppercase vs API lowercase `present/late/absent/excused`) | **P0** |
| U-3 | Attendance UX lacks the activate-enrollment step context (recording against PENDING fails by rule; UI should surface the business error) | **P1** |
| U-4 | Student search sends `search` param the backend ignores (client-visible only) | **P2** |
| U-5 | Dashboard counts fetch full lists (no count endpoint) — acceptable for pilot scale | **P3** |
| U-6 | Refresh-token silent rotation not wired (held client-side; refresh available) | **P2** |
| U-7 | Visual/console inspection pending browser session | **P2** |

## 12. API / Runtime Findings

- No backend HTTP errors outside the two frontend-caused issues (U-1 path, U-2 enum).
- DTO assumptions verified correct otherwise (student/group/lesson/enrollment/attendance shapes matched).
- Pagination verified live (distinct windows); defaults sane.

## 13. P0/P1/P2/P3 Classification

- **P0:** U-1 (path prefix) · U-2 (attendance enum)
- **P1:** U-3 (activate-context in attendance UX)
- **P2:** U-4 (search param) · U-6 (refresh rotation) · U-7 (browser session)
- **P3:** U-5 (count fetch)

## 14. Recommended Bounded Hardening

| # | Item | Scope | Classification |
|---|---|---|---|
| H-1 | Fix frontend API base paths: business endpoints at root, identity under `/api/v1` | Frontend-only | **Inside ADR-043** (bounded correction; no backend change) |
| H-2 | Map attendance status values to the API's lowercase enum | Frontend-only | **Inside ADR-043** |
| H-3 | Surface the ACTIVE-enrollment rule in the attendance UI (show backend error; guide activation) | Frontend-only | **Inside ADR-043** |
| H-4 | Browser-based visual/console evaluation (run dev servers + browser session) | Evaluation | **Inside ADR-043** (evaluation act, no code) |

## 15. Items Requiring Board Authorization

**None discovered.** No journey required a new endpoint, schema change, domain change, or new capability. All fixes are frontend-only corrections within the authorized 10-screen scope.

## 16. Items Explicitly Outside ADR-043

Reports · Scheduling/BCMP-013 · Workflow · Finance expansion · Assessment→Teaching wiring · GroupPriceSet · C8 · Finance v1.2 · teaching-advisor · Universal Person · BCMP-016 · any new BCMP/capability — **none touched, none required by the journeys.** Teaching v2/TEACH-002/ADR-042/v2.0.0 unchanged.

## 17. Overall Pilot Verdict

**PILOT PASS WITH FINDINGS**

The backend is live-verified end-to-end for all four journeys against real PostgreSQL with correct tenant isolation, permissions, and Teaching v2 semantics. The frontend is built, tested, and served — but two P0 frontend bugs (API base paths; attendance enum casing) prevent the browser UI from fully functioning until fixed. Both are frontend-only, inside ADR-043, and require no backend/governance change.

**Next act:** bounded frontend hardening H-1/H-2/H-3 (frontend-only corrections inside ADR-043) followed by browser-based re-evaluation (H-4). No release, no tag, no version change.
