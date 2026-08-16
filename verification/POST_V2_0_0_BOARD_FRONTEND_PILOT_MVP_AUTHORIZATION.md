# POST-V2.0.0 — BOARD FRONTEND PILOT MVP AUTHORIZATION

**Act type:** Governance-only (Board decision — OPTION A: authorize bounded Frontend Pilot MVP + minimal backend readiness)
**Authoritative baseline HEAD:** `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag `v2.0.0`)
**Decision basis:** `verification/BOARD_FRONTEND_PILOT_MVP_DECISION_PACKAGE_DRAFT.md` · `verification/FRONTEND_UI_PHASE0_DISCOVERY_REPORT.md` · Board Decision C (discovery)
**Precedents:** `verification/POST_V2_0_0_BOARD_PILOT_READINESS_FRONTEND_DISCOVERY_DECISION.md` · `verification/POST_V2_0_0_BOARD_ROADMAP_HOLD_RATIFICATION.md` — established Board decision recording mechanism
**Read-only guarantee:** This act records the decision only. No frontend/backend code, no dependencies, no CORS/`/users/me`/pagination implementation, no ADR, no ARB, no BCMP, no release. Only this document + append-only `PROJECT_STATUS.yaml` `next:`/`next_tasks:` pointer updates are created.

---

## 1. Decision

**OPTION A — FRONTEND PILOT MVP AUTHORIZED** [BOARD-RATIFIED DECISION]

This is authorization for the **bounded first Pilot implementation only** — NOT authorization for the complete EduNova ERP.

## 2. Evidence basis

- Phase-0 Discovery (`verification/FRONTEND_UI_PHASE0_DISCOVERY_REPORT.md`) — backend 100+ certified tenant-isolated endpoints; frontend/ and mobile/ empty; three backend readiness gaps (CORS, current-user endpoint, pagination) identified. [CERTIFIED EVIDENCE]
- Decision package (`verification/BOARD_FRONTEND_PILOT_MVP_DECISION_PACKAGE_DRAFT.md`) — pilot screen/API matrix, journeys J1–J4, architecture options, governance classification. [CERTIFIED EVIDENCE]
- Independently re-verified this act: HEAD `f0793947`, tag v2.0.0 intact, frontend/mobile empty, CORS absent, no current-user endpoint, no pagination. [CERTIFIED EVIDENCE]

## 3. Authorized frontend scope

- **Architecture:** React + TypeScript + Vite (selected for the Pilot MVP). [BOARD-RATIFIED DECISION]
- **Pilot journeys:** J1 Authentication→Students · J2 Groups→Students · J3 Lesson Start/Complete · J4 Attendance. [BOARD-RATIFIED DECISION]
- **Screens (10):** Login · Pilot Dashboard/navigation shell · Students list · Student detail · Groups list · Group detail · Lesson view/start · Lesson completion · Attendance view · Attendance recording. [BOARD-RATIFIED DECISION]
- Only functionality required for these journeys is authorized. [BOARD-RATIFIED DECISION]

## 4. Authorized backend readiness scope

**A. CORS middleware/configuration** — required for browser-based frontend access (allow-list; preserve existing auth). [BOARD-RATIFIED DECISION]

**B. `GET /users/me`** — return the authenticated user's identity/context required by the Pilot; respect the existing tenant and authorization model; **do not introduce a new identity model**. [BOARD-RATIFIED DECISION]

**C. Pagination** — for the specific list endpoints required by the Pilot only; **no repository-wide pagination redesign** unless separately authorized. [BOARD-RATIFIED DECISION]

## 5. Authorized testing

- **Frontend:** component tests, API integration tests, authentication tests, permission tests, tenant-isolation tests, critical E2E pilot journeys (J1–J4).
- **Backend:** CORS tests, `/users/me` tests, pagination tests, existing affected tests, repository-standard full suite.
- Testing must not weaken or remove existing tests. [BOARD-RATIFIED DECISION]

## 6. Security constraints

Implementation must preserve: JWT authentication, existing tenant resolution, server-side tenant isolation, existing roles, existing permissions, **no client-supplied tenant_id**, existing authorization boundaries. The frontend must **NOT** become an authority for tenant identity or permissions. No private keys, secrets, passwords, or credentials exposed. [BOARD-RATIFIED DECISION + REPOSITORY GOVERNANCE POLICY]

## 7. Explicit prohibitions (unchanged)

**NOT AUTHORIZED:** Reports · Scheduling · BCMP-013 · Workflow · Finance expansion · Assessment→Teaching consumer wiring · GroupPriceSet · C8 price snapshot · Finance v1.2 residuals · teaching-advisor · Universal Person · BCMP-016 · any new BCMP · new business capability · new domain model · unrelated backend refactoring · unrelated API redesign · database schema changes · migrations · Teaching Event Contract changes · TEACH-002 changes · ADR-042 changes · release/tag changes. Existing prohibitions and deferred capabilities remain unchanged. [BOARD-RATIFIED DECISION]

## 8. Release boundary

No release · no product release · no tag · no v2.0.0 modification · no release SemVer change. Release remains governed separately by VERSIONING_POLICY.md. [BOARD-RATIFIED DECISION + REPOSITORY GOVERNANCE POLICY]

## 9. Governance sequence

This Board decision authorizes the bounded implementation act. However: **no ADR is created by this act; no ARB is performed by this act**. The repository governance sequence must be respected: if repository policy requires a **Decision Matrix and ADR** before implementation, that is the **required next governance gate** — this Board decision alone does not replace required ADR/ARB steps. [REPOSITORY GOVERNANCE POLICY — Constitution §12]

## 10. Conditions

1. Implementation proceeds only after the required governance gate (Decision Matrix → ADR → ARB) if Constitution §12 requires it for this change class. [REPOSITORY GOVERNANCE POLICY]
2. Backend changes limited to the three authorized items (CORS, `/users/me`, pilot-scoped pagination). [BOARD-RATIFIED DECISION]
3. Frontend limited to the 10 authorized screens / J1–J4 journeys. [BOARD-RATIFIED DECISION]
4. Teaching v2, TEACH-002, ADR-042, v2.0.0 remain frozen/unchanged. [BOARD-RATIFIED DECISION]

## 11. Exact next act

**Required governance gate:** Decision Matrix → ADR → ARB per Constitution §12 (if required for this change class), then the **frontend pilot MVP implementation act** (React+TS+Vite SPA for J1–J4 + the three backend readiness changes + tests). Not executed in this act.

---

**FINAL STATE:** BOARD DECISION = OPTION A — RECORDED · FRONTEND PILOT IMPLEMENTATION = NOT YET PERFORMED · BACKEND READINESS IMPLEMENTATION = NOT YET PERFORMED · ADR = NOT CREATED BY THIS ACT · ARB = NOT PERFORMED BY THIS ACT · RELEASE = UNCHANGED · v2.0.0 = UNCHANGED
