# EDUNOVA ERP — FRONTEND PILOT MVP — DECISION MATRIX + ADR PREPARATION

**Mode:** GOVERNANCE / READ-ONLY — Decision Matrix + ADR basis only. No implementation.
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0) · branch `chore/tech-003-repository-hygiene`
**Board authorization:** `verification/POST_V2_0_0_BOARD_FRONTEND_PILOT_MVP_AUTHORIZATION.md` (OPTION A)
**Date:** 2026-08-14

---

## 1. Governance Context

- Board Decision C (discovery) → Phase-0 Discovery → Board Decision OPTION A (Pilot MVP authorized) → **this act: Decision Matrix + ADR preparation** → next: ARB → implementation. [BOARD-RATIFIED DECISION + REPOSITORY GOVERNANCE POLICY — Constitution §12]
- This act is analysis only: no frontend/backend code, no CORS//users/me/pagination, no ADR file creation, no ARB, no release. [BOARD-RATIFIED DECISION]

## 2. Board Authorization Verification

Independently verified `POST_V2_0_0_BOARD_FRONTEND_PILOT_MVP_AUTHORIZATION.md`: [CERTIFIED EVIDENCE]
- **OPTION A — FRONTEND PILOT MVP AUTHORIZED** recorded ✅
- Frontend scope: React+TS+Vite; J1–J4; 10 screens ✅
- Backend scope: CORS, GET /users/me, pilot-scoped pagination ✅
- Testing: frontend component/API/auth/permission/tenant/E2E; backend CORS/users-me/pagination/full suite ✅
- Security: JWT, server-side tenant isolation, roles/permissions, no client tenant_id ✅
- Prohibitions: Reports/Scheduling/Workflow/Finance expansion/Assessment wiring/BCMP-016/new capability/DB changes/migrations/Teaching v2/TEACH-002/ADR-042/release/tag ✅
- Governance: Decision Matrix → ADR → ARB required before implementation ✅

## 3. Phase-0 Evidence Verification

Independently re-verified against source (not blindly trusted): [CERTIFIED EVIDENCE]

| Claim | Verified |
|---|---|
| frontend/ + mobile/ empty | ✅ 0 files |
| CORS absent | ✅ 0 CORSMiddleware in main.py |
| /users/me absent | ✅ 0 routes |
| Pagination absent | ✅ 0 limit/offset in students/groups/lessons/attendance |
| Auth endpoints | ✅ /auth/login, /auth/refresh, /auth/logout (auth.py:30,77,117) |
| Tenant switch | ✅ /tenants/switch (tenants.py:72) |
| Login response tenant | ✅ tenant_id=result.tenant_id (auth.py:71,111) |
| JWT tenant claim | ✅ claims["tenant_id"] (jose_token.py:75) |
| Pilot endpoints | ✅ students(4)/groups(6)/lessons(10)/attendance(4) with certified router prefixes |
| Permission model | ✅ students.view/create/update; groups.view/create/update; attendance.view/create/record; teaching.view/create/update (seed) |
| Docker (A2) + seed (A1) + backup (A3) + group fix | ✅ present |

No discrepancy between the previous package and source.

## 4. Decision Matrix

| Item | Question | Evidence | Assessment | Risk | Decision |
|---|---|---|---|---|---|
| DM-01 | Business value of a bounded pilot UI | Backend certified; zero UI exists; pilot evaluates the product | Positive — bounded first UI | LOW | **PASS** |
| DM-02 | Pilot scope containment | Board-defined J1–J4, 10 screens | Tight, explicit | LOW | **PASS** |
| DM-03 | Backend readiness | 3 gaps identified (CORS, /users/me, pagination); all additive | Ready with 3 additive changes | MEDIUM | **CONDITIONAL** (3 changes must be authorized — already in Board scope) |
| DM-04 | Frontend architecture | React+TS+Vite selected by Board | Suitable (Phase-0 comparison) | LOW | **PASS** |
| DM-05 | Authentication | JWT login/refresh/logout + tenant claim verified | Ready | LOW | **PASS** |
| DM-06 | Tenant isolation | Server-side tenant from JWT; 403 enforcement; no client tenant_id | Ready; frontend must not become authority | MEDIUM | **PASS** (with security condition) |
| DM-07 | Authorization | Permission-gated endpoints + role matrix | Ready | LOW | **PASS** |
| DM-08 | API contract stability | Certified v2.0.0 endpoints; DTOs stable; error convention consistent | Stable | LOW | **PASS** |
| DM-09 | Security | JWT storage, CORS, headers, XSS/CSRF analysis | CORS + headers = backend changes (authorized); JWT storage = frontend decision | MEDIUM | **CONDITIONAL** |
| DM-10 | Testing | Frontend + backend test matrix defined (Board scope) | Comprehensive | LOW | **PASS** |
| DM-11 | Deployment | A2 Docker backend exists; frontend static deployment future | Backend deployable; frontend deploy = follow-up | MEDIUM | **CONDITIONAL** |
| DM-12 | Maintainability | React+TS standard; small MVP | High | LOW | **PASS** |
| DM-13 | Release impact | Additive; no DB/domain/Teaching change; release = separate act | No release required by pilot | LOW | **PASS** |
| DM-14 | Governance compliance | Board decision + this matrix → ADR → ARB | Compliant | LOW | **PASS** |
| DM-15 | Scope containment | Non-goals explicit (Reports/Scheduling/Workflow/etc.) | Contained | LOW | **PASS** |

**Matrix result: PASS with 3 CONDITIONAL items** (backend readiness changes — already within the Board's authorized scope; security; deployment) — none BLOCKED. [CERTIFIED EVIDENCE + RECOMMENDATION]

## 5. Business Boundary

The Pilot is **primarily a UI layer over existing certified backend capabilities** — NOT a new business capability, NOT a new BCMP. [CERTIFIED EVIDENCE — all pilot screens map to existing endpoints]
- No screen requires a new business capability. [CERTIFIED EVIDENCE]
- Dashboard shell = navigation only (no Reports/business logic). [BOARD-RATIFIED DECISION — shell authorized; Reports content NOT]
- If any screen later requires new business logic → **BOARD DECISION REQUIRED**. [RECOMMENDATION]

## 6. Proposed Technical Architecture

- **Selected:** React + TypeScript + Vite (Board-selected). [BOARD-RATIFIED DECISION]
- **Integration:** REST fetch/axios → FastAPI (Bearer JWT header) [RECOMMENDATION]
- **Authentication:** JWT in-memory + refresh flow; login response tenant for context [RECOMMENDATION — JWT storage is a frontend decision, no repo mandate]
- **API client:** typed fetch wrapper or axios instance; error mapping from ErrorResponse codes [RECOMMENDATION]
- **Routing:** React Router (client-side) [RECOMMENDATION]
- **State management:** minimal (context for auth/tenant; local state per screen) [RECOMMENDATION]
- **Error handling:** map API codes (VALIDATION_ERROR/UNAUTHORIZED/FORBIDDEN/NOT_FOUND/CONFLICT) to user messages [RECOMMENDATION]
- **Form validation:** client-side validation mirroring API constraints [RECOMMENDATION]
- **Testing:** Vitest + React Testing Library + Playwright (E2E) [RECOMMENDATION]
- **Environment config:** Vite env vars for API base URL; secrets never in frontend [RECOMMENDATION]
- **Deployment:** static build + nginx reverse-proxy to backend (follow-up, separately authorized) [RECOMMENDATION]
- **NOT implemented in this act.** [BOARD-RATIFIED DECISION]

## 7. Backend Readiness Boundary

| Change | Purpose | Expected config/endpoint | Expected files | API impact | OpenAPI impact | Security impact | Tests | DB impact |
|---|---|---|---|---|---|---|---|---|
| A. CORS | browser access | `CORSMiddleware` allow-list (env origins) | `app/main.py` | none (headers) | none | allow-list only; never `*`+credentials | CORS test | none |
| B. GET /users/me | identity/context for pilot | `GET /users/me` → claims from ICurrentUser | `identity/users.py` + DTO | additive endpoint | +1 path | reads authenticated claims only | endpoint tests | none |
| C. Pagination | pilot list endpoints only | `limit`/`offset` on students/groups/lessons/sessions lists | list handlers + DTOs | additive params | +params | none | pagination tests | none |

**No migration required** — all three are application-layer additive changes. If any change proves to need a migration → **STOP → BOARD DECISION REQUIRED**. [CERTIFIED EVIDENCE + RECOMMENDATION]

## 8. API Contract Matrix

| Pilot Feature | Endpoint | Method | Auth | Permission | Tenant Source | DTO | Pagination | Status |
|---|---|---|---|---|---|---|---|---|
| Login | `/auth/login` | POST | public | — | JWT claim (login response) | LoginResponse | — | **EXISTING** |
| Refresh | `/auth/refresh` | POST | refresh token | — | JWT | TokenResponse | — | **EXISTING** |
| Logout | `/auth/logout` | POST | auth | — | JWT | — | — | **EXISTING** |
| Tenant switch | `/tenants/switch` | POST | auth | — | JWT | SwitchTenantResponse | — | **EXISTING** |
| Students list | `/students` | GET | Bearer | students.view | server (JWT) | list[StudentResponse] | **PROPOSED** | EXISTING + pagination |
| Student detail | `/students/{id}` | GET | Bearer | students.view | server | StudentResponse | — | **EXISTING** |
| Groups list | `/groups` | GET | Bearer | groups.view | server | list[GroupResponse] | **PROPOSED** | EXISTING + pagination |
| Group detail | `/groups/{id}` | GET | Bearer | groups.view | server | GroupResponse | — | **EXISTING** |
| Lessons list | `/lessons` | GET | Bearer | teaching.view | server | list[LessonDTO] | **PROPOSED** | EXISTING + pagination |
| Lesson start | `/lessons/{id}/start` | POST | Bearer | teaching.update | server | LessonDTO | — | **EXISTING** |
| Lesson complete | `/lessons/{id}/complete` | POST | Bearer | teaching.update | server | LessonDTO | — | **EXISTING** |
| Sessions list | `/sessions` | GET | Bearer | attendance.view | server | list[LearningSessionResponse] | **PROPOSED** | EXISTING + pagination |
| Record attendance | `/attendance` | POST | Bearer | attendance.record | server | AttendanceResponse | — | **EXISTING** |
| Current user | `/users/me` | GET | Bearer | — | server (JWT) | **PROPOSED DTO** | — | **PROPOSED IMPLEMENTATION** |

`/users/me` and pagination marked **PROPOSED IMPLEMENTATION** (do not exist). All other endpoints verified existing. [CERTIFIED EVIDENCE]

## 9. Authentication / Tenant / Authorization

- **Auth:** JWT HS256; login → access+refresh; claims include tenant_id, role names, permission snapshot. [CERTIFIED EVIDENCE]
- **Tenant:** server-side from JWT claim; frontend never sends tenant_id; login response carries tenant; `/tenants/switch` for switching. [CERTIFIED EVIDENCE]
- **Authorization:** permission-gated endpoints; super_admin bypass; roles: super_admin/School Admin/Teacher (verified seed). [CERTIFIED EVIDENCE]
- **Frontend role:** presentation only — never an authority for tenant/permissions. [BOARD-RATIFIED DECISION]

## 10. Security Architecture

- JWT in-memory storage recommended; refresh flow; logout clears tokens [RECOMMENDATION]
- CORS allow-list (env-configurable origins; never `*` with credentials) [RECOMMENDATION — backend change authorized]
- Tenant isolation: server-enforced 403; UI hides cross-tenant content but never trusts client state [RECOMMENDATION]
- Permission enforcement: server-side; UI visibility maps to permission codes [RECOMMENDATION]
- Error handling: map ErrorResponse codes to user messages; no raw detail leakage [RECOMMENDATION]
- Sensitive student data: no insecure caching; minimal fields rendered [RECOMMENDATION]
- CSRF: Bearer-token auth is CSRF-resistant [CERTIFIED EVIDENCE]
- Security headers: recommended backend addition (separate authorization if beyond pilot scope) [RECOMMENDATION]
- No insecure shortcuts for development convenience [BOARD-RATIFIED DECISION]

## 11. Testing Matrix

| Category | Purpose | Scope | Acceptance criterion |
|---|---|---|---|
| Frontend component | screen behavior | 10 screens | renders + interactions correct |
| Frontend API integration | API client ↔ endpoints | pilot endpoints | typed requests/responses; error mapping |
| Frontend auth | login/refresh/logout/token | auth flow | token stored/cleared; expiry handled |
| Frontend permission | role-based visibility | Teacher vs Admin UI | permission-gated rendering |
| Frontend tenant isolation | no cross-tenant leakage | tenant switch | only current tenant data shown |
| E2E journeys | J1–J4 end-to-end | login→data→action | journeys complete against API |
| Backend CORS | allow-list behavior | CORS config | intended origins only; no wildcard+credentials |
| Backend /users/me | claims endpoint | GET /users/me | returns authenticated identity/context; 401 unauth |
| Backend pagination | pilot list endpoints | students/groups/lessons/sessions | limit/offset works; stable |
| Regression | full suite | repository-standard | **2,534 baseline remains green** |

[RECOMMENDATION — no tests created]

## 12. Pilot Acceptance Criteria

1. User can authenticate (login → token → tenant context) [CERTIFIED EVIDENCE-supported]
2. Authenticated tenant is preserved across requests (server-side) [CERTIFIED EVIDENCE-supported]
3. Unauthorized user cannot access protected resources (401/403) [CERTIFIED EVIDENCE-supported]
4. Student list loads; student detail loads [existing endpoints]
5. Group list/detail works [existing endpoints]
6. Lesson start/complete works [existing endpoints]
7. Attendance view/record works [existing endpoints]
8. No tenant_id is client-controlled [existing model]
9. Pagination works where authorized (pilot endpoints) [PROPOSED]
10. CORS permits only intended origins [PROPOSED]
11. GET /users/me returns authenticated context; 401 unauthenticated [PROPOSED]
12. Full repository suite remains green (2,534 baseline) [certified baseline]

## 13. Alternatives Considered

- **React+TS+Vite (selected):** lowest complexity, static deploy, high pilot suitability [BOARD-RATIFIED DECISION]
- Next.js: SSR/SEO; heavier runtime; medium pilot suitability
- Vue 3+Vite: simple; high suitability; smaller ecosystem
- (From Phase-0 comparison table — no re-selection here) [CERTIFIED EVIDENCE]

## 14. ADR Draft Basis

**Suggested title:** ADR-043 — EduNova Frontend Pilot MVP

**ADR NUMBER:** **ADR-043** — verified unambiguous: highest registered ADR is ADR-042 (ADR_INDEX); 18 ADR files present; next sequential = ADR-043. [CERTIFIED EVIDENCE]

**ADR content basis (preparation only — NO ADR file created):**
1. **Status:** PROPOSED (awaiting Decision Matrix → ADR → ARB)
2. **Context:** v2.0.0 backend certified; zero UI; Board OPTION A authorized bounded pilot
3. **Decision:** implement React+TS+Vite pilot MVP (J1–J4) + 3 backend readiness changes
4. **Scope:** 10 screens; CORS; /users/me; pilot-scoped pagination
5. **Architecture:** React+TS+Vite SPA; REST client; client routing; minimal state
6. **Backend readiness changes:** A/B/C as defined in §7
7. **Authentication:** JWT in-memory + refresh; server-side tenant
8. **Tenant isolation:** server-enforced; no client tenant_id
9. **Authorization:** existing permission-gated endpoints; UI visibility mapping
10. **Security:** §10 architecture
11. **Testing:** §11 matrix
12. **Deployment:** static build + nginx (follow-up, separately authorized)
13. **Alternatives:** §13
14. **Consequences:** additive; no DB/domain/Teaching change; release separate
15. **Explicit non-goals:** §15
16. **Governance sequence:** Decision Matrix (this act) → ADR → ARB → implementation
17. **Conditions:** §16
18. **Release boundary:** no release/tag/SemVer change

## 15. Explicit Non-Goals

NOT included: Reports · Scheduling · Workflow · Finance expansion · Assessment→Teaching consumer wiring · new BCMP · new domain capability · Teaching Event Contract changes · TEACH-002 changes · ADR-042 changes · database migrations · unrelated API redesign. [BOARD-RATIFIED DECISION]

## 16. Risks and Conditions

- **Conditions:** CORS allow-list (never wildcard+credentials); /users/me additive only (no new identity model); pagination pilot-scoped only; JWT never stored insecurely; frontend never tenant/permission authority. [BOARD-RATIFIED DECISION]
- **Risks:** CORS misconfig (MEDIUM, mitigable); JWT storage choice (MEDIUM); frontend deployment not yet packaged (MEDIUM, follow-up); pagination scope creep (LOW, bounded). [RECOMMENDATION]

## 17. Governance Assessment

- Decision Matrix: **PASS** (3 CONDITIONAL items all within the Board-authorized scope). [CERTIFIED EVIDENCE + RECOMMENDATION]
- No BLOCKED items. [CERTIFIED EVIDENCE]
- The matrix supports moving to ADR. [RECOMMENDATION]

## 18. Exact Next Act

**ADR-043 creation** (per repository convention — the next sequential ADR number is verified as ADR-043), followed by ARB review, then implementation. ADR creation and ARB are separate acts — NOT performed here.

---

## FINAL GATE

**READY FOR ADR**

- Decision Matrix PASS (3 CONDITIONAL items already within Board scope; zero BLOCKED)
- ADR number verified as ADR-043 (unambiguous from ADR_INDEX + file count)
- Full ADR content basis prepared (§14)
- NO IMPLEMENTATION PERFORMED. NO ARB PERFORMED. NO RELEASE CHANGED.
