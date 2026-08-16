# ADR-043 — Frontend Pilot MVP (React/TypeScript/Vite + Minimal Backend Readiness)

| | |
|---|---|
| **Status** | **PROPOSED → ARB-RATIFIED — 2026-08-14** (created PROPOSED after Board Decision OPTION A + Decision Matrix PASS; ARB ratification 2026-08-14 — `verification/ADR_043_ARB_RATIFICATION.md` — Decision: RATIFIED; implementation authorized ONLY within ADR-043 scope; **not** a release authorization) |
| **Date** | 2026-08-14 |
| **Governing** | BCMP Constitution v1.0 (FROZEN) — §12 chain (Decision Matrix → ADR → ARB → authorized implementation); `docs/git/VERSIONING_POLICY.md`; ADR-021 (Core Domain Freeze); ADR-027 (tenancy = school 1:1); ADR-042 (Teaching Event Contract v2 — ARB-RATIFIED, frozen); Board Decision OPTION A (`verification/POST_V2_0_0_BOARD_FRONTEND_PILOT_MVP_AUTHORIZATION.md`); Phase-0 Discovery (`verification/FRONTEND_UI_PHASE0_DISCOVERY_REPORT.md`); Decision Matrix + ADR Preparation (`verification/FRONTEND_PILOT_MVP_DECISION_MATRIX_AND_ADR_PREPARATION.md`) |
| **Sequence** | ADR-042 → ADR-043 (18 → **19 PROPOSED**) |
| **Precedes** | ARB review/ratification (separate governance act); then authorized implementation |
| **Type** | Bounded Pilot implementation — UI layer over existing certified backend capabilities + three additive backend readiness changes |

**Mode: GOVERNANCE ONLY.** This document contains no code, no schema changes, no migrations, no tests, no API changes, no frontend files, no CI changes, no commits. It records the Board-authorized Pilot decision for the governance chain. ARB ratification is required before implementation; nothing in this ADR authorizes implementation or release.

---

## 1. Status

**PROPOSED** — created per the governance sequence Decision Matrix → ADR → ARB. **ARB ratification NOT yet performed.** Implementation NOT authorized by this ADR. Release NOT authorized.

## 2. Context

EduNova ERP v2.0.0 is released and certified (CERTIFIED WITH FINDINGS; ADR-042 ARB-RATIFIED; Teaching Event Contract v2 frozen). The backend exposes **100+ certified, tenant-isolated, permission-gated REST endpoints** (auth, users/roles, students, subjects, programs/levels, groups, enrollments, lessons/teaching v2, attendance, assessment, finance, admission). The repository contains **zero frontend/mobile implementation** (`frontend/` and `mobile/` are empty). The Board authorized a bounded first Pilot UI (OPTION A) after a complete Phase-0 Discovery; the Decision Matrix returned PASS — READY FOR ADR.

## 3. Decision

Implement the **Frontend Pilot MVP** — a React + TypeScript + Vite SPA — as a **UI layer over existing certified backend capabilities**, together with exactly **three additive backend readiness changes** (CORS middleware, `GET /users/me`, pilot-scoped pagination). This is a bounded first Pilot, NOT the complete EduNova ERP UI. [BOARD-RATIFIED DECISION — OPTION A]

## 4. Decision Drivers

1. Zero existing UI; backend fully certified and pilot-ready. [CERTIFIED EVIDENCE]
2. Board Decision OPTION A authorizes the bounded pilot. [BOARD-RATIFIED DECISION]
3. Phase-0 verified the three backend gaps (CORS, /users/me, pagination) as additive. [CERTIFIED EVIDENCE]
4. Tenant/permission model is server-side — the frontend must not become authoritative. [CERTIFIED EVIDENCE + REPOSITORY GOVERNANCE POLICY]
5. Smallest useful pilot: J1–J4 journeys over existing certified endpoints. [RECOMMENDATION — evidence-based]

## 5. Scope

**Authorized pilot journeys:** J1 Authentication → Students · J2 Groups → Students · J3 Lesson Start/Complete · J4 Attendance. [BOARD-RATIFIED DECISION]

**Authorized screens (10):** 1. Login · 2. Dashboard/Navigation Shell · 3. Students List · 4. Student Detail · 5. Groups List · 6. Group Detail · 7. Lesson View · 8. Lesson Start · 9. Lesson Completion · 10. Attendance View/Recording. [BOARD-RATIFIED DECISION]

**Dashboard is navigation/shell only** — MUST NOT become a Reports dashboard; Reports are NOT authorized. [BOARD-RATIFIED DECISION]

## 6. Architecture

- **Frontend:** React + TypeScript + Vite (SPA) — Board-selected. [BOARD-RATIFIED DECISION]
- **Integration:** REST client (fetch/axios) consuming existing certified FastAPI endpoints with Bearer JWT. [RECOMMENDATION — no repo mandate for client library]
- **Authentication:** JWT in-memory handling + refresh flow; login response supplies tenant context. [RECOMMENDATION — JWT storage is a frontend decision; no insecure storage mandated]
- **Routing/state:** client-side routing; minimal state (auth/tenant context + per-screen local state). [RECOMMENDATION]
- **Error handling:** map existing `ErrorResponse(code, message, details)` conventions to user messages; no raw detail leakage. [RECOMMENDATION — verified error convention]
- **Form validation:** client-side, mirroring API constraints; no business-rule duplication. [RECOMMENDATION]
- **Deployment:** static build + reverse proxy (follow-up, separately authorized). [RECOMMENDATION]
- **No business rules duplicated in the frontend** — it consumes certified API contracts only. [BOARD-RATIFIED DECISION]

## 7. Backend Readiness

Exactly three additive application/API changes — the only backend changes authorized:

**A. CORS middleware**
- Purpose: browser access to the FastAPI backend.
- Design: explicit allow-list (env-configured origins); no permissive `*`-with-credentials shortcut.
- Expected location: `app/main.py` (CORSMiddleware registration).
- Impact: headers only; no API contract/OpenAPI change; no DB change.

**B. `GET /users/me`**
- Purpose: authenticated current-user identity/context for the pilot.
- Design: additive endpoint returning claims from the existing `ICurrentUser` (tenant, roles, permissions); reuses existing JWT/tenant/permission model; **no new identity model**.
- Expected location: `app/api/v1/identity/users.py` + a response DTO.
- Impact: additive endpoint (+1 OpenAPI path); tenant remains server-resolved; frontend never authoritative for tenant_id/permissions.

**C. Pagination**
- Purpose: pilot-required list endpoints only.
- Design: `limit`/`offset` on the pilot list endpoints (students list, groups list, lessons list, sessions list); no repository-wide pagination redesign; preserve existing behavior where possible.
- Impact: additive query params (+OpenAPI params); no DB/migration change.

**Migration/schema rule:** No database migration is authorized; no schema change is authorized. If implementation analysis discovers that any of A/B/C requires a database migration, a domain-contract modification, a new business capability, a new BCMP, or unrelated API redesign → **STOP and mark it as requiring a separate Board decision. Do not implement it.** [BOARD-RATIFIED DECISION + REPOSITORY GOVERNANCE POLICY]

## 8. API Contract

All pilot screens consume **existing certified endpoints** (verified in Phase-0): [CERTIFIED EVIDENCE]

| Feature | Endpoint | Permission |
|---|---|---|
| Login | `POST /auth/login` | public |
| Refresh/logout | `POST /auth/refresh`, `POST /auth/logout` | auth |
| Tenant switch | `POST /tenants/switch` | auth |
| Students list/detail | `GET /students`, `GET /students/{student_id}` | students.view |
| Groups list/detail | `GET /groups`, `GET /groups/{group_id}` | groups.view |
| Lessons list | `GET /lessons` | teaching.view |
| Lesson start | `POST /lessons/{lesson_id}/start` | teaching.update |
| Lesson complete | `POST /lessons/{lesson_id}/complete` | teaching.update |
| Attendance sessions | `GET /sessions` | attendance.view |
| Record attendance | `POST /attendance` | attendance.record |
| **Current user (proposed)** | `GET /users/me` | auth — **PROPOSED IMPLEMENTATION** |
| **Pagination (proposed)** | `limit`/`offset` on pilot lists | — **PROPOSED IMPLEMENTATION** |

DTOs: existing certified DTOs (`StudentResponse`, `GroupResponse`, `LessonDTO`, `LearningSessionResponse`, `AttendanceResponse`). `/users/me` DTO is proposed. No endpoint or DTO is invented beyond the verified inventory. [CERTIFIED EVIDENCE]

## 9. Authentication / Tenant Isolation

- JWT HS256; claims include `tenant_id`, role names, permission snapshot (verified `jose_token.py:75`). [CERTIFIED EVIDENCE]
- Tenant resolved **server-side** from JWT; frontend never sends tenant_id as authority; login response carries tenant; `/tenants/switch` for switching. [CERTIFIED EVIDENCE]
- Server-enforced tenant isolation (403 cross-tenant) preserved. [CERTIFIED EVIDENCE]
- The frontend is **presentation only** — it never decides tenant identity or permissions. [BOARD-RATIFIED DECISION]

## 10. Security

- Preserve: JWT authentication, existing role/permission model, server-side tenant resolution, backend-enforced tenant isolation, existing authorization boundaries. [BOARD-RATIFIED DECISION]
- No secrets exposed to the browser; no credentials in frontend config; no weakening of backend permission checks. [BOARD-RATIFIED DECISION]
- CORS: explicit allow-list only. [BOARD-RATIFIED DECISION]
- JWT/session handling defined at the frontend level only (in-memory + refresh; no insecure storage). [RECOMMENDATION — no repo-mandated storage]
- No unsupported backend security behavior is invented; all security statements are repository-supported. [CERTIFIED EVIDENCE]

## 11. Testing / Acceptance Criteria

**Baseline regression target:** existing repository full suite = **2,534 passed / 0 failed** — must be preserved. Existing tests MUST NOT be weakened or deleted to obtain green. [CERTIFIED EVIDENCE]

- **Frontend tests:** component tests, API integration tests, authentication tests, authorization/permission tests, tenant-isolation tests, user-journey/E2E tests (J1–J4). [BOARD-RATIFIED DECISION]
- **Backend tests:** CORS tests, `/users/me` tests, pagination tests, affected existing tests, full repository suite. [BOARD-RATIFIED DECISION]
- **Acceptance criteria:** user authenticates; tenant preserved; unauthorized access blocked (401/403); student/group/lesson/attendance flows work; no client-controlled tenant_id; CORS allow-list only; `/users/me` returns authenticated context; pagination works on pilot endpoints; full suite remains green. [RECOMMENDATION — evidence-supported]

## 12. Explicit Non-Goals / Prohibitions

NOT authorized: Reports · Scheduling / BCMP-013 · Workflow · Finance expansion · Assessment→Teaching consumer wiring · GroupPriceSet · C8 price snapshot · Finance v1.2 residuals · teaching-advisor · Universal Person · BCMP-016 · any new BCMP · any new business capability · domain redesign · database/schema changes · migrations · unrelated API redesign · Teaching v2 changes · TEACH-002 changes · ADR-042 changes · v2.0.0 release/tag modification. Teaching Event Contract v2 is frozen; v2.0.0 remains unchanged. [BOARD-RATIFIED DECISION]

## 13. Governance Sequence

Constitution §12: Decision Matrix (PASS) → **ADR-043 (this act)** → **ARB (required next gate)** → authorized implementation → testing → certification if required → release governance. ADR-043 creation does NOT authorize implementation; the Board's OPTION A records authorization to proceed through the governance sequence, not a bypass of ADR/ARB. [REPOSITORY GOVERNANCE POLICY]

## 14. Conditions / Risks

- **Conditions:** CORS allow-list only; `/users/me` additive (no new identity model); pagination pilot-scoped; frontend never tenant/permission authority; no insecure shortcuts; no migration unless separately authorized (STOP otherwise). [BOARD-RATIFIED DECISION]
- **Risks:** CORS misconfiguration (MEDIUM — allow-list mitigates); JWT storage choice (MEDIUM — in-memory recommended); frontend deployment packaging (MEDIUM — follow-up); pagination scope creep (LOW — bounded). [RECOMMENDATION]

## 15. Consequences

- **Positive:** first usable UI; validates the product for pilot evaluation; backend remains authoritative; no domain/DB/Teaching change.
- **Bounded:** three additive backend changes; frontend adds a new deployment surface (follow-up); requires ARB before implementation. [RECOMMENDATION]

## 16. Ratification / ARB Status

**ARB-RATIFIED — 2026-08-14.** The Architecture Board ratified ADR-043 (`verification/ADR_043_ARB_RATIFICATION.md` — Decision: RATIFIED; all 15 review criteria PASS; no contradictions). **Implementation is now authorized ONLY within ADR-043's scope** (React+TS+Vite SPA, J1–J4, 10 screens; CORS allow-list; GET /users/me; pilot-scoped pagination; defined testing). This does NOT authorize: Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment→Teaching wiring, any new BCMP/capability/domain, DB changes/migrations, unrelated API redesign, Teaching v2/TEACH-002/ADR-042 changes, release/tag changes. STOP → separate Board decision if any of these is discovered during implementation.

---

**ADR-043 — PROPOSED — awaiting ARB review/ratification.**
