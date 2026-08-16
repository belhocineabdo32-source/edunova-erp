# ADR-043 — ARB RATIFICATION

## Architecture Review Board — Ratification Verdict — Governance Act (2026-08-14)

- **Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag v2.0.0) — unchanged by this act
- **Subject:** ADR-043 — Frontend Pilot MVP (React/TypeScript/Vite + Minimal Backend Readiness) — Status: PROPOSED
- **Precedents:** ADR-040/041/042 ARB ratification acts · Constitution §12 (verdict recorded in ADR_INDEX + PROJECT_STATUS version bump, appended not edited)
- **Mode:** read-only review + ratification record — zero implementation, zero code/API/schema/migration/frontend changes, no release/tag changes

---

## 1. Review scope

ADR-043 reviewed against: Constitution §12 · Board Frontend Pilot MVP authorization (`verification/POST_V2_0_0_BOARD_FRONTEND_PILOT_MVP_AUTHORIZATION.md`) · Decision Matrix (`verification/FRONTEND_PILOT_MVP_DECISION_MATRIX_AND_ADR_PREPARATION.md`) · Phase-0 Discovery (`verification/FRONTEND_UI_PHASE0_DISCOVERY_REPORT.md`) · certified v2.0.0 architecture · auth/tenant/permission model · frozen Teaching v2/TEACH-002/ADR-042 boundaries.

## 2. Verification results (all PASS)

| Criterion | Result |
|---|---|
| Board OPTION A represented exactly | ✅ (6 references) |
| React + TypeScript + Vite scope correct | ✅ |
| J1–J4 journeys correctly bounded | ✅ |
| Exactly 10 authorized screens | ✅ |
| Dashboard = navigation shell only; Reports prohibited | ✅ |
| Exactly three backend readiness changes (CORS allow-list, GET /users/me, pilot-scoped pagination) | ✅ (exactly A/B/C, no expansion) |
| No DB migration/schema/domain changes authorized | ✅ |
| JWT, tenant isolation, roles/permissions remain server-authoritative | ✅ |
| Frontend never supplies/controls tenant_id or permissions | ✅ |
| Testing requirements complete (frontend + backend + 2,534 baseline) | ✅ |
| All explicit prohibitions intact | ✅ |
| No new BCMP/capability introduced (UI layer over existing capabilities) | ✅ |
| v2.0.0 and Teaching v2 remain frozen | ✅ |
| No release/tag change authorized | ✅ |
| Implementation NOT authorized by the ADR itself | ✅ |
| API table matches verified source endpoints (no invented endpoints) | ✅ |

**No contradictions, no missing governance requirements, no scope expansion, no unauthorized implementation implications.**

## 3. ARB DECISION

**RATIFIED** [BOARD-RATIFIED DECISION]

ADR-043 is **RATIFIED** as the governing decision for the Frontend Pilot MVP. **Implementation is now authorized ONLY within ADR-043's scope** (React+TS+Vite SPA, J1–J4, 10 screens; CORS allow-list middleware; GET /users/me; pilot-scoped pagination; the defined testing). This ratification does NOT authorize: Reports, Scheduling/BCMP-013, Workflow, Finance expansion, Assessment→Teaching wiring, any new BCMP/capability/domain, DB changes/migrations, unrelated API redesign, Teaching v2/TEACH-002/ADR-042 changes, release/tag changes.

## 4. Implementation boundary (exact)

- Frontend: React + TypeScript + Vite SPA; screens 1–10; journeys J1–J4; Dashboard = navigation shell only.
- Backend (additive only): CORS allow-list middleware; `GET /users/me`; pagination on pilot-required list endpoints.
- Tests: frontend component/API/auth/permission/tenant-isolation/E2E + backend CORS//users/me/pagination + affected + full suite (2,534 baseline preserved; no existing tests weakened).
- STOP → separate Board decision if any of: migration required, domain contract change, new business capability, new BCMP, unrelated API redesign, Teaching v2/TEACH-002/ADR-042 change, v2.0.0 change.

## 5. Governance status

- ADR-043: **PROPOSED → ARB-RATIFIED** [BOARD-RATIFIED DECISION]
- Implementation: AUTHORIZED within the §4 boundary (by this ratification + prior Board OPTION A)
- Release: NOT AUTHORIZED · v2.0.0: UNCHANGED · Teaching v2: FROZEN
- Registers updated per Constitution §12 (ADR_INDEX + PROJECT_STATUS version bump, appended not edited)

---

**✓ ADR-043 ARB-RATIFIED — implementation authorized only within the ADR-043 scope.**
