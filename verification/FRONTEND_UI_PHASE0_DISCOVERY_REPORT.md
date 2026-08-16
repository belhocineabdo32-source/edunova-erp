# EDUNOVA ERP — FRONTEND/UI PHASE-0 DISCOVERY REPORT

## 1. Discovery Metadata

- **HEAD:** `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` — verified [CERTIFIED EVIDENCE]
- **Branch:** `chore/tech-003-repository-hygiene`
- **Release:** v2.0.0 (tag intact → `f0793947`) [CERTIFIED EVIDENCE]
- **Discovery authorization:** Board Decision C — FRONTEND/UI FRESH PHASE-0 DISCOVERY (`verification/POST_V2_0_0_BOARD_PILOT_READINESS_FRONTEND_DISCOVERY_DECISION.md`) [BOARD-RATIFIED DECISION]
- **Working tree:** 4 tracked modifications (pre-existing state docs + group fix from prior authorized acts); untouched by this discovery [CERTIFIED EVIDENCE]
- **Date:** 2026-08-14
- **Mode:** READ-ONLY — zero mutations. Sole artifact: this report.

## 2. Executive Summary

EduNova ERP v2.0.0 exposes a **complete, certified, tenant-isolated REST API** (auth, users/roles, students, subjects, programs/levels, groups, enrollments, lessons/teaching v2, attendance, assessment, finance, admission — 100+ endpoints) suitable for a pilot UI. **No frontend/mobile implementation exists** (frontend/ and mobile/ are empty; zero UI assets, dependencies, or API clients). A frontend pilot is **technically feasible** against the existing API, but **not immediately implementable** due to: (1) **no CORS middleware** (backend change required), (2) **no current-user endpoint** (frontend cannot reliably fetch its own identity/claims), (3) **no pagination** on list endpoints, (4) a **governance gate** (Decision C authorizes discovery only — implementation requires a further Board decision + ADR + ARB per Constitution §12). All four are classified **BOARD DECISION REQUIRED / BACKEND CHANGE REQUIRED** — none is frontend-implementable alone.

## 3. Current Frontend State

- `frontend/` = **0 files** (empty directory) [CERTIFIED EVIDENCE]
- `mobile/` = **0 files** (empty directory) [CERTIFIED EVIDENCE]
- No UI assets, components, prototypes, routes, design systems, dependencies, or config files anywhere in the repository (only `.opencode/package.json` — tooling, unrelated) [CERTIFIED EVIDENCE]
- **No authentication UI, no API client, no frontend framework** — NOT IMPLEMENTED [CERTIFIED EVIDENCE]

## 4. Backend/API Capability Matrix

| Capability | API | Domain | UI Readiness | Status | Governance |
|---|---|---|---|---|---|
| Authentication (login/refresh/logout) | `/auth/login`, `/auth/refresh`, `/auth/logout` | Identity (certified) | READY | READY | Authorized (existing) |
| Tenant switch | `/tenants/switch` | Identity | READY | READY | Authorized (existing) |
| Users | `/users` CRUD + activate/roles/sessions | Identity | READY | READY | Authorized (existing) |
| Roles/permissions | `/roles` CRUD + assign/revoke | Identity | READY | READY | Authorized (existing) |
| Students | `/students` CRUD (4) | Student (certified) | READY | READY | Authorized (existing) |
| Subjects | `/subjects` CRUD (4) | Subject (certified) | READY | READY | Authorized (existing) |
| Programs/Levels | `/programs`, `/levels` (5+5) | Program (certified) | READY | READY | Authorized (existing) |
| Groups | `/groups` (6) | Group (certified) | READY | READY | Authorized (existing) |
| Enrollments | `/enrollments` (13) | Enrollment (certified) | READY | READY | Authorized (existing) |
| Teaching/Lessons | `/lessons` (10) | Teaching v2 (certified) | READY | READY | Authorized (existing) |
| Attendance | `/sessions`, `/attendance` (4) | Attendance (certified) | READY | READY | Authorized (existing) |
| Assessment | `/assessments` (10) | Assessment (certified) | PARTIAL (no consumer wiring; C-2 open) | PARTIALLY READY | Authorized (existing); C-2 open |
| Finance | `/finance/*` (14) | Finance AR (certified) | PARTIAL (recording-only) | PARTIALLY READY | Authorized (existing) |
| Admission | `/admission-requests` (6) | Admission (certified) | READY | READY | Authorized (existing) |
| Reports/Dashboard | — | — | NOT IMPLEMENTED | NOT IMPLEMENTED | **NOT AUTHORIZED** |
| Frontend | — | — | — | NOT IMPLEMENTED | **NOT AUTHORIZED (Decision C = discovery only)** |

"Backend endpoint exists" ≠ "frontend feature authorized" — all UI work remains gated by Decision C's discovery-only boundary. [CERTIFIED EVIDENCE + BOARD-RATIFIED DECISION]

## 5. Authentication & Tenant Model

**Verified flow:** [CERTIFIED EVIDENCE — `app/api/v1/identity/auth.py`, `app/infrastructure/identity/jose_token.py`, `dependencies.py`]

```
User → POST /auth/login → {access_token, refresh_token, tenant_id} (JWT HS256)
     → JWT claims: tenant_id, role NAMES, permissions, snapshot_version
     → get_current_tenant (403 if no active tenant)
     → tenant-scoped repos (ADR-027: tenant = school id)
     → /auth/refresh, /auth/logout, /tenants/switch
```

- **Login mechanism:** username/password → JWT access + refresh tokens; login response includes `tenant_id` [CERTIFIED EVIDENCE — auth.py:62-71]
- **Token mechanism:** HS256 JWT with `tenant_id` + role names + permission snapshot claims [CERTIFIED EVIDENCE — jose_token.py:74-75]
- **Tenant resolution:** server-side from JWT claim — **frontend does NOT send tenant_id explicitly**; `get_current_tenant` enforces [CERTIFIED EVIDENCE — dependencies.py:345-354]
- **Authorization:** permission-gated endpoints (`require_permission`) + super_admin bypass; role matrix in `seed_identity_roles.py` [CERTIFIED EVIDENCE]
- **Current-user endpoint:** **NOT VERIFIED IN REPOSITORY** — no `/users/me` or claims endpoint exists; frontend must rely on login response + endpoint permissions for identity [CERTIFIED EVIDENCE — grep found none]
- **Logout/expiry:** `/auth/logout` exists; refresh-token flow present [CERTIFIED EVIDENCE]

## 6. Roles & Permissions

| Role | Capability | API permission (seed) | UI implication | Evidence |
|---|---|---|---|---|
| super_admin | Full platform (27 canonical codes; informational — bypasses policies) | all | Full admin UI | seed_identity_roles.py:43-67 |
| School Admin | Full business modules (55 canonical codes) | students/groups/enrollments/lessons/attendance/assessment/finance `.create/.update/.view` | Full school UI | seed:23 |
| Teacher | Student + attendance (8 codes) | `students.view`, `attendance.view/record`, `teaching.view/update` | Teacher UI (lessons, attendance) | seed:24 |

No new roles invented. If a UI requirement exceeds this model → **BOARD DECISION REQUIRED / BACKEND CHANGE REQUIRED**. [CERTIFIED EVIDENCE]

## 7. Pilot User Journeys

| Journey | Existing API | Missing Capability | UI Work | Governance | Status |
|---|---|---|---|---|---|
| Login | `/auth/login` + tenant claim | current-user endpoint | login form, token store | Authorized | **Ready (UI-only + 1 backend gap)** |
| Dashboard | — | aggregated/report endpoint | layout, cards | **NOT AUTHORIZED** (Reports) | **Blocked by governance** |
| Student list/details | `/students` GET | pagination | table, detail view | Authorized | **Ready (UI-only + pagination gap)** |
| Group list/details | `/groups` GET | pagination | table, detail | Authorized | **Ready (UI-only + pagination gap)** |
| Enrollment | `/enrollments` (13) | — | forms, list | Authorized | **Ready (UI-only)** |
| Lesson completion | `/lessons/{id}/complete` + start/cancel | — | teacher lesson screen | Authorized | **Ready (UI-only)** |
| Attendance | `/sessions`, `/attendance` | — | session + record screen | Authorized | **Ready (UI-only)** |
| Assessment visibility | `/assessments` GET | consumer wiring (C-2 open) | read-only list | Authorized (read) / C-2 open | **Partial** |
| Finance visibility | `/finance/contracts`, `/invoices` GET | — | read-only list | Authorized | **Ready (UI-only)** |

**Smallest useful pilot (existing API only):** Login → Student list/detail → Group list → Lesson start/complete (teaching) → Attendance record. [RECOMMENDATION — evidence-based, not authorized]

## 8. API Contract Assessment

- **Endpoint consistency:** consistent REST patterns; routers registered centrally (`main.py` include_router ×20) [CERTIFIED EVIDENCE]
- **Request/response DTOs:** Pydantic models with `extra="forbid"` (422 on unknown fields — e.g., subjects/classes) [CERTIFIED EVIDENCE]
- **Pagination:** **NOT PRESENT** — list endpoints return full arrays (0 limit/offset/page params in students/groups) [CERTIFIED EVIDENCE — grep = 0]
- **Filtering/sorting:** minimal (e.g., `/lessons?status=&group_id=&teacher_id=`); not uniform [CERTIFIED EVIDENCE]
- **Error structure:** structured `ErrorResponse(code, message, details)` via exception handlers (400 VALIDATION_ERROR, 401 UNAUTHORIZED, 403, 404, 409, 422) [CERTIFIED EVIDENCE — `identity/exceptions.py:26-39`, handlers registered in main.py:56-59]
- **HTTP status conventions:** consistent (400/401/403/404/409/422 verified in lessons.py) [CERTIFIED EVIDENCE]
- **Tenant isolation:** server-side only; no client tenant param [CERTIFIED EVIDENCE]
- **Stable identifiers:** UUIDs for aggregates; string codes for program/level (VO-wrapped) [CERTIFIED EVIDENCE]
- **Date/time:** `datetime`/`date` Pydantic (ISO) [CERTIFIED EVIDENCE — student dtos]
- **Enum representation:** string tokens in DTOs (`status: str`) [CERTIFIED EVIDENCE — group dtos]
- **OpenAPI:** auto-generated by FastAPI (default docs route); no custom security scheme advertised (INFO per BCMP-001R) [CERTIFIED EVIDENCE]
- **Gaps (frontend-relevant):** no pagination, no uniform filtering, no current-user endpoint, no CORS, no OpenAPI security scheme [CERTIFIED EVIDENCE]

## 9. Tenant-Isolation Assessment

- Tenant identity originates **server-side** (JWT claim) — frontend must NOT send tenant_id explicitly [CERTIFIED EVIDENCE]
- Tenant switch exists (`/tenants/switch`); login response carries tenant_id [CERTIFIED EVIDENCE]
- **No authenticated-user endpoint exposes tenant/claims** — the frontend has tenant from login only [CERTIFIED EVIDENCE]
- Accidental cross-tenant UI leakage: **low risk** — server enforces 403; frontend must never render tenant from client input [CERTIFIED EVIDENCE + RECOMMENDATION]
- No tenant behavior change authorized. [BOARD-RATIFIED DECISION]

## 10. Frontend Architecture Options

| Architecture | Pros | Cons | Integration | Auth | Deployment | Complexity | Pilot suitability | Governance |
|---|---|---|---|---|---|---|---|---|
| React + TypeScript (Vite) | lightweight, fast dev, large ecosystem | needs API client + auth wiring | REST fetch/axios → FastAPI | JWT in memory/HttpOnly cookie (backend change for cookie) | static build + nginx | LOW-MEDIUM | **HIGH** (smallest pilot) | Requires Board implementation decision + ADR |
| Next.js | SSR/SEO, file routing | heavier, Node runtime | REST + optional BFF | JWT; SSR token handling complex | Node server/container | MEDIUM | MEDIUM | Same |
| Vue 3 + Vite | simple, good docs | smaller ecosystem | REST | JWT | static | LOW-MEDIUM | HIGH | Same |

**RECOMMENDATION — NOT POLICY:** React + TypeScript (Vite) — smallest pilot footprint, static deployment, JWT-in-memory + refresh flow. **No architecture is selected by this discovery** — selection is a future implementation decision. [RECOMMENDATION]

## 11. Preliminary UI Information Architecture

| Section | Classification |
|---|---|
| Authentication (login/tenant switch) | **READY FOR UI** |
| Dashboard | **BACKEND GAP** (no aggregated endpoint; Reports NOT AUTHORIZED) |
| Students | **READY FOR UI** |
| Groups | **READY FOR UI** |
| Teaching/Lessons | **READY FOR UI** |
| Attendance | **READY FOR UI** |
| Assessment | **PARTIAL** (read-only; C-2 open) |
| Finance | **PARTIAL** (read-only) |
| Reports | **NOT AUTHORIZED** |
| Admission | **READY FOR UI** (optional for pilot) |

## 12. Pilot MVP Boundary

- **A. Frontend-only work:** login form, student list/detail, group list/detail, lesson start/complete screen, attendance screen, API client, token storage, routing, layout [RECOMMENDATION — future scope]
- **B. Existing API consumption:** all of the above maps to existing endpoints (auth, students, groups, lessons, attendance) [CERTIFIED EVIDENCE]
- **C. Backend changes required:** CORS middleware; current-user endpoint; pagination (optional for MVP) — all **BACKEND CHANGE REQUIRED / BOARD DECISION REQUIRED** [CERTIFIED EVIDENCE]
- **D. New business capabilities:** Dashboard/Reports — **NOT AUTHORIZED** [BOARD-RATIFIED DECISION]
- **E. Governance-required work:** Board implementation decision for the frontend (Decision C covers discovery only) + ADR + ARB per Constitution §12 [REPOSITORY GOVERNANCE POLICY]

## 13. Security Discovery

- **JWT storage:** no backend constraint; frontend must choose (in-memory recommended; localStorage XSS-sensitive) — **frontend decision, no repo evidence mandates** [OPEN QUESTION]
- **XSS:** no backend mitigation for a UI (frontend framework responsibility) [CERTIFIED EVIDENCE]
- **CSRF:** token-in-header auth (Bearer) is CSRF-resistant by design [CERTIFIED EVIDENCE — Bearer JWT]
- **CORS:** **NOT CONFIGURED** — browser frontend would be blocked; **BACKEND CHANGE REQUIRED** [CERTIFIED EVIDENCE — no CORSMiddleware in main.py]
- **Token expiration/refresh:** refresh flow exists; frontend must implement silent refresh [CERTIFIED EVIDENCE]
- **Authorization/tenant:** server-enforced (403); frontend must not trust client-side only [CERTIFIED EVIDENCE]
- **Sensitive data exposure:** API returns business data per permission; frontend must not cache sensitive fields insecurely [RECOMMENDATION]
- **Error leakage:** structured ErrorResponse; frontend should map codes to user messages, not leak details [RECOMMENDATION]
- **Security headers:** none configured (HSTS/X-Content-Type etc.) — **BACKEND CHANGE REQUIRED** for production UI [CERTIFIED EVIDENCE]

## 14. Deployment Discovery

- Docker backend packaging exists (A2: Dockerfile + docker-compose); **no frontend container/static hosting exists** [CERTIFIED EVIDENCE]
- A future frontend deployment would require: static build artifact + nginx (or Node for Next.js) + reverse-proxy to the FastAPI backend + CORS/proxy config [RECOMMENDATION — future scope]
- No deployment changes authorized in this discovery. [BOARD-RATIFIED DECISION]

## 15. Testing Strategy

**RECOMMENDATION — future, not implemented:** unit tests (components/utils), component tests, API integration tests (against existing 2,534-suite backend), end-to-end tests (login → student → lesson), authentication tests (token/refresh/expiry), tenant-isolation tests (cross-tenant 403 in UI flows), role/permission tests (Teacher vs Admin UI visibility). No testing architecture exists for frontend (none authorized). [RECOMMENDATION]

## 16. Risks / Blockers

| # | Risk | Class | Type |
|---|---|---|---|
| R-1 | No CORS middleware — browser frontend blocked | **BLOCKER** (for any browser UI) | technical/backend-change |
| R-2 | No current-user endpoint — identity/claims not fetchable post-login | **HIGH** | technical/backend-change |
| R-3 | Frontend implementation not authorized (Decision C = discovery only) | **BLOCKER** (governance) | governance |
| R-4 | No pagination — large list performance | MEDIUM | technical/backend-change |
| R-5 | Dashboard/Reports unavailable | MEDIUM | product/governance (NOT AUTHORIZED) |
| R-6 | JWT storage strategy unmandated | MEDIUM | security (frontend decision) |
| R-7 | Security headers absent | MEDIUM | security/backend-change |
| R-8 | Assessment/finance partial (C-2 open) | LOW | product (future) |
| R-9 | No frontend testing precedent | LOW | technical (future) |

## 17. Recommended Future Implementation Scope

**RECOMMENDATION — NOT POLICY:** smallest pilot MVP = React+TS (Vite) SPA consuming the existing API for: login/tenant switch, student list/detail, group list/detail, lesson start/complete, attendance record. **Backend pre-requisites (before or with the UI):** CORS middleware (allow-list config), current-user endpoint, optional pagination — each **BOARD DECISION REQUIRED / BACKEND CHANGE REQUIRED**. Excluded: dashboard/reports (NOT AUTHORIZED), assessment consumer wiring (C-2), finance expansion, frontend beyond MVP.

## 18. Governance Classification

- **IMPLEMENTATION AUTHORIZED: NO** [BOARD-RATIFIED DECISION — Decision C is discovery-only]
- **NEW BCMP AUTHORIZED: NO** [BOARD-RATIFIED DECISION]
- **ADR AUTHORIZED: NO** [BOARD-RATIFIED DECISION]
- **API CHANGE AUTHORIZED: NO** (CORS/current-user/pagination would each need authorization) [BOARD DECISION REQUIRED]
- **DATABASE CHANGE AUTHORIZED: NO** [BOARD-RATIFIED DECISION]
- **RELEASE CHANGE AUTHORIZED: NO** [BOARD-RATIFIED DECISION]

## 19. Exact Next Act

**BOARD DECISION REQUIRED** — the Board must decide whether to (a) authorize a frontend implementation act (with a defined MVP boundary + architecture selection) and (b) authorize the minimal backend changes the UI requires (CORS middleware, current-user endpoint, optional pagination). Per Constitution §12, implementation would require a Decision Matrix → ADR → ARB path. **No implementation is authorized by this discovery.**

## 20. Final Verdict

**PHASE-0 DISCOVERY COMPLETE — IMPLEMENTATION BLOCKED BY IDENTIFIED GOVERNANCE/TECHNICAL GAPS**

The backend API is pilot-UI-ready for a bounded MVP (auth, students, groups, lessons, attendance all map to existing certified endpoints). The blockers are: governance (Decision C = discovery only; implementation needs a further Board decision + ADR + ARB) and three backend changes (CORS, current-user endpoint, pagination) — none frontend-implementable alone, all requiring separate authorization. Zero mutations performed; sole artifact = this report.
