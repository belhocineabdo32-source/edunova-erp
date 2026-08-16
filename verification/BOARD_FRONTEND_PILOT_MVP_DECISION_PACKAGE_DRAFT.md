# EDUNOVA ERP — BOARD FRONTEND PILOT MVP DECISION PACKAGE

**Mode:** GOVERNANCE / READ-ONLY PREPARATION — NOT an implementation authorization
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Predecessor:** `verification/FRONTEND_UI_PHASE0_DISCOVERY_REPORT.md` (COMPLETE) · Board Decision C
**Date:** 2026-08-14

---

## 1. Decision Requested

**Should EduNova authorize implementation of the first bounded Frontend Pilot MVP, together with only the minimal backend readiness changes required to make that pilot usable?**

This package presents the evidence, options, and a clearly-labeled recommendation. It does NOT make the decision.

## 2. Verified Current State

- Product release: v2.0.0 (tag intact → `f0793947`) · Certification: CERTIFIED WITH FINDINGS · ADR-042: ARB-RATIFIED · Teaching v2 frozen · Roadmap: HOLD [CERTIFIED EVIDENCE]
- Decision A implemented (A1 demo seed + A2 Docker + A3 backup) · Decision C (Phase-0 Discovery) complete [CERTIFIED EVIDENCE]
- Group PG enum defect fixed (group_table.py → PgEnum groupstatus, create_type=False) [CERTIFIED EVIDENCE]
- Prohibitions unchanged: Scheduling/BCMP-013, Workflow, Universal Person, GroupPriceSet, C8, Finance v1.2, teaching-advisor, Reports, Assessment→Teaching wiring, Finance expansion, BCMP-016 [BOARD-RATIFIED DECISION]

## 3. Phase-0 Discovery Verification

Independently re-verified against the repository (not blindly trusted): [CERTIFIED EVIDENCE]

| Claim | Verified |
|---|---|
| frontend/ = empty | ✅ 0 files |
| mobile/ = empty | ✅ 0 files |
| CORS middleware absent | ✅ 0 matches in main.py |
| Current-user endpoint absent | ✅ no `/me`/`/current` route |
| Pagination absent | ✅ 0 limit/offset in students/groups |
| Group PG fix present | ✅ group_table.py:25 PgEnum groupstatus |
| A1 seed + A3 backup + PG smoke present | ✅ 3 scripts |
| A2 Docker present | ✅ Dockerfile + compose + dockerignore |
| Auth flow (login/refresh/logout, tenant in JWT) | ✅ auth.py:71,111; jose_token.py:75 |
| 100+ endpoints | ✅ students(4)/groups(6)/lessons(10)/attendance(4)/enrollments(13)/assessment(10)/finance(14)/admission(6)/subjects(4)/programs(5)/levels(5)/classes(4) |

No material claim contradicted.

## 4. Proposed Pilot MVP

Smallest practical first UI pilot (evidence-supported only): **React + TypeScript (Vite) SPA** consuming existing certified APIs for: **Login → Student list/detail → Group list/detail → Lesson start/complete → Attendance record/view**. [RECOMMENDATION — NOT POLICY; scope per §18]

## 5. Pilot Screen / API Matrix

| Screen | Existing endpoint(s) | Existing DTO | Existing permission | Backend readiness | Frontend work | Additional backend work | Governance |
|---|---|---|---|---|---|---|---|
| Login | `/auth/login`, `/auth/refresh`, `/auth/logout` | LoginResponse | none (public) | READY | form, token store | **CORS** | Authorized (existing) |
| Tenant switch | `/tenants/switch` | SwitchTenantResponse | auth | READY | selector | none | Authorized (existing) |
| Student list | `GET /students` | list[StudentResponse] | students.view | READY | table | **pagination (optional)** | Authorized (existing) |
| Student detail | `GET /students/{id}` | StudentResponse | students.view | READY | detail view | none | Authorized (existing) |
| Group list | `GET /groups` | list[GroupResponse] | groups.view | READY | table | **pagination (optional)** | Authorized (existing) |
| Group detail | `GET /groups/{id}` | GroupResponse | groups.view | READY | detail view | none | Authorized (existing) |
| Lesson start | `POST /lessons/{id}/start` | LessonDTO | teaching.update | READY | button/action | none | Authorized (existing) |
| Lesson complete | `POST /lessons/{id}/complete` | LessonDTO | teaching.update | READY | form (topic/materials) | none | Authorized (existing) |
| Attendance sessions | `GET /sessions` | list[LearningSessionResponse] | attendance.view | READY | session list | **pagination (optional)** | Authorized (existing) |
| Record attendance | `POST /attendance` | AttendanceResponse | attendance.record | READY | record form | none | Authorized (existing) |

All screens map to existing certified endpoints/DTOs/permissions. Backend gaps = CORS (required), current-user endpoint (recommended), pagination (optional). [CERTIFIED EVIDENCE]

## 6. Backend Readiness Requirements

| Gap | Why needed | Existing support | Smallest fix | Files likely | API contract impact | OpenAPI impact | DB/migration impact | Security | Tests | Governance |
|---|---|---|---|---|---|---|---|---|---|---|
| **CORS** | browser UI blocked without it | none | `CORSMiddleware` with allow-list (env-configured origins) | `app/main.py` | none (headers only) | none | none | must allow-list, not `*` with credentials | CORS test | **BOARD DECISION REQUIRED** (backend/API change) |
| **Current-user endpoint** | frontend cannot fetch own identity/claims post-login | JWT claims exist server-side | `GET /users/me` returning claims (tenant, roles, perms) from `ICurrentUser` | new endpoint in `identity/users.py` + DTO | **additive** (new endpoint) | +1 path | none | minimal (reads authenticated claims) | endpoint tests | **BOARD DECISION REQUIRED** (API change) |
| **Pagination** | large lists unusable | none | `limit`/`offset` query params on list endpoints | students/groups/sessions list handlers + DTOs | **additive** (params + meta) | +params | none | none | pagination tests | **BOARD DECISION REQUIRED** (API change; optional for MVP) |

All three are **minimal additive backend/API changes** — no DB/migration/domain impact. None is automatically included in a frontend authorization. [CERTIFIED EVIDENCE + RECOMMENDATION]

## 7. Frontend Architecture Options

| Option | Complexity | API integration | Auth integration | Tenant | Deployment | Maintainability | Testing | Pilot suitability |
|---|---|---|---|---|---|---|---|---|
| **React + TS + Vite** | LOW | fetch/axios → FastAPI | JWT in-memory + refresh | from login response/JWT | static build + nginx | HIGH | Vitest/RTL/Playwright | **HIGHEST** |
| Next.js | MEDIUM | REST + optional BFF | JWT; SSR token complexity | same | Node/container | MEDIUM | same | MEDIUM |
| Vue 3 + Vite | LOW-MED | fetch/axios | JWT | same | static | HIGH | same | HIGH |

**RECOMMENDATION — NOT POLICY:** React + TypeScript + Vite (smallest pilot footprint, static deployment, JWT-in-memory). Architecture selection is a future implementation decision — not made here. [RECOMMENDATION]

## 8. Authentication / Tenant Model

- JWT HS256; claims include `tenant_id`, role names, permission snapshot [CERTIFIED EVIDENCE — jose_token.py:75]
- Tenant resolved **server-side** from JWT — frontend never sends tenant_id explicitly [CERTIFIED EVIDENCE — dependencies.py:345-354]
- Login response carries `tenant_id`; `/tenants/switch` exists [CERTIFIED EVIDENCE — auth.py:71,111]
- Frontend would consume: login → store tokens → attach Bearer header → use login-response tenant for context; refresh via `/auth/refresh` [RECOMMENDATION]
- **No current-user endpoint** — frontend identity/claims not fetchable post-login (backend gap §6) [CERTIFIED EVIDENCE]

## 9. Roles / Permissions

| Role | Pilot-relevant permissions | UI implication |
|---|---|---|
| super_admin | bypasses policies | full UI |
| School Admin | students.view/create/update; groups.view/create/update; attendance.view/create/record; teaching.view/create/update | full pilot UI |
| Teacher | students.view; attendance.view/record; teaching.view/update | teacher UI (lessons, attendance, student view) |

[EVIDENCE: seed_identity_roles.py:102-166]. No new roles invented. UI visibility maps directly to these codes. [CERTIFIED EVIDENCE]

## 10. Pilot User Journeys

| Journey | Screens | API calls | Permissions | Tenant boundary | Backend deps | Missing capability | Testing |
|---|---|---|---|---|---|---|---|
| J1: Login → students | login, student list, student detail | /auth/login, GET /students, GET /students/{id} | students.view | server-side (JWT) | CORS | none (pagination optional) | auth + list + detail E2E |
| J2: Groups → students in group | login, group list, group detail | /auth/login, GET /groups, GET /groups/{id} | groups.view | server-side | CORS | none | group E2E |
| J3: Lesson start/complete | login, lesson list?, lesson action | /auth/login, GET /lessons, POST start, POST complete | teaching.update | server-side | CORS | lesson list filter (exists) | lesson E2E |
| J4: Attendance | login, session list, record | /auth/login, GET /sessions, POST /attendance | attendance.view/record | server-side | CORS | none | attendance E2E |

All journeys map to existing APIs; no invented endpoints. [CERTIFIED EVIDENCE]

## 11. Security Assessment

- **JWT/token storage:** frontend decision (in-memory recommended; localStorage XSS-sensitive) — no repo mandate [OPEN QUESTION]
- **XSS:** framework responsibility; no backend mitigation exists [CERTIFIED EVIDENCE]
- **CSRF:** Bearer-token auth is CSRF-resistant by design [CERTIFIED EVIDENCE]
- **CORS:** absent — must be configured (allow-list; never `*` with credentials) [CERTIFIED EVIDENCE; **BACKEND CHANGE REQUIRED**]
- **Tenant isolation:** server-enforced (403); frontend must not trust client-side only [CERTIFIED EVIDENCE]
- **Role/permission enforcement:** server-enforced; UI visibility is presentation only [CERTIFIED EVIDENCE]
- **Sensitive student info:** frontend must not cache sensitive fields insecurely [RECOMMENDATION]
- **Error exposure:** structured ErrorResponse; UI maps codes to user messages [CERTIFIED EVIDENCE + RECOMMENDATION]
- **Logout/expiry:** /auth/logout + refresh flow exist; silent refresh needed [CERTIFIED EVIDENCE]
- **Security headers:** none configured (HSTS etc.) — **BACKEND CHANGE REQUIRED** for production UI [CERTIFIED EVIDENCE]
- Security work beyond the pilot scope → **BOARD DECISION REQUIRED** where it touches backend [RECOMMENDATION]

## 12. Testing Requirements

- **Frontend (future):** component tests, API integration tests, authentication tests, permission-visibility tests, tenant-isolation tests, critical E2E journeys (J1-J4)
- **Backend (future):** CORS test, current-user endpoint tests, pagination tests
- No tests created by this package. [RECOMMENDATION]

## 13. Release / Version Impact

- Proposed pilot = **additive frontend** + optional additive backend changes (CORS, current-user, pagination) — no product-behavior change, no DB schema change, no domain change, no Teaching v2 change [CERTIFIED EVIDENCE]
- **Release SemVer:** technical implementation ≠ release authorization. Whether a future release is needed is a separate release-governance act (VERSIONING_POLICY.md). No release assumed. [REPOSITORY GOVERNANCE POLICY]

## 14. Governance Classification

- Frontend implementation: **NOT AUTHORIZED** (Decision C = discovery only) [BOARD-RATIFIED DECISION]
- Backend changes (CORS/current-user/pagination): **BOARD DECISION REQUIRED** (each is an API change) [CERTIFIED EVIDENCE + REPOSITORY GOVERNANCE POLICY]
- New capabilities (Reports/dashboard content, assessment wiring, finance expansion): **NOT AUTHORIZED** [BOARD-RATIFIED DECISION]
- Constitution §12 governs any implementation: Decision Matrix → ADR → ARB [REPOSITORY GOVERNANCE POLICY]

## 15. Decision Options

### OPTION A — AUTHORIZE FRONTEND PILOT MVP
- Bounded pilot UI (React+TS+Vite or Board-selected) consuming existing APIs
- Required backend readiness changes: CORS, current-user endpoint, pagination (explicitly listed)
- No new business capability, no Reports, no Scheduling, no Workflow, no Finance expansion, no Assessment consumer wiring
- Followed by Decision Matrix → ADR → ARB → implementation

### OPTION B — CONTINUE HOLD
- No frontend implementation; no backend changes

### OPTION C — AUTHORIZE DISCOVERY ONLY
- If the Board finds the implementation boundary insufficiently defined (e.g., requires deeper architecture/ADR pre-work)

## 16. Recommendation

**RECOMMENDATION — NOT POLICY: OPTION A**, with the smallest safe scope: (1) React+TS+Vite SPA for the J1–J4 journeys; (2) the three additive backend readiness changes (CORS allow-list, `GET /users/me`, pagination) — each explicitly authorized; (3) no new business capability. The evidence fully supports a bounded pilot; the backend is UI-ready; the gaps are minimal and additive. The recommendation is not authorization — the Board decides. [RECOMMENDATION]

## 17. Explicit Prohibitions

No frontend code · no backend code · no CORS/current-user/pagination implementation · no API/OpenAPI changes · no DB/schema/migrations · no ADR · no Architecture Review · no BCMP · no Scheduling/Workflow · no Reports · no Assessment wiring · no Finance expansion · no Teaching v2/TEACH-002/ADR-042 changes · no release/tag/SemVer change · no deployment. [BOARD-RATIFIED DECISION + REPOSITORY GOVERNANCE POLICY]

## 18. Exact Scope If OPTION A Is Selected

1. Frontend SPA (Board-selected architecture) for: login/tenant switch, student list/detail, group list/detail, lesson start/complete, attendance record/view
2. Backend readiness (additive only): CORS middleware (env allow-list), `GET /users/me` (claims from ICurrentUser), pagination on list endpoints
3. Tests: frontend component/API/auth/permission/tenant/E2E; backend CORS/current-user/pagination
4. Explicitly excluded: dashboard/reports, assessment wiring, finance expansion, scheduling, workflow
5. Deployment packaging for the frontend (static artifact) as a follow-up, separately authorized

## 19. Required Governance Sequence After Board Decision

Verified against repository governance: **Board Decision → Decision Matrix → ADR → ARB → Implementation → Testing → (Certification if required) → (Release governance if applicable)** — per Constitution §12 and ADR-021. The Board authorization does NOT automatically authorize unrelated capabilities; each listed backend change must be within the explicit authorization. [REPOSITORY GOVERNANCE POLICY]

## 20. Final Gate

**BOARD DECISION REQUIRED — NO IMPLEMENTATION AUTHORIZED BY THIS PACKAGE**

---

*Prepared by independent governance analyst. Zero mutations — sole artifact: this package. No frontend code, no backend code, no API/schema/migration changes, no ADR, no BCMP, no release changes, no tags, no deployment.*
