# POST-V2.0.0 — BOARD PILOT READINESS + FRONTEND DISCOVERY DECISION

**Act type:** Governance-only (Board decision — explicit exception/authorization from ROADMAP HOLD for two scoped items)
**Authoritative baseline HEAD:** `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag `v2.0.0`)
**Released product:** EduNova ERP **v2.0.0** (MAJOR; signed + published; post-release checkpoint PASS)
**Precedents:** `verification/POST_V2_0_0_BOARD_ROADMAP_HOLD_RATIFICATION.md` (2026-08-14) · `verification/POST_BCMP015_BOARD_HOLD_DECISION.md` (2026-08-12) — established Board roadmap-decision recording mechanism
**Read-only guarantee:** This act records the decision only. No implementation of A, no Phase-0 Discovery execution of C, no code/schema/API/seed/Docker/frontend changes, no ADR, no BCMP. Only this document + append-only `PROJECT_STATUS.yaml` `next:`/`next_tasks:` pointer updates are created.

---

## 1. Board decision

**DECISION A — AUTHORIZE TECH-ONLY PILOT READINESS WORK** [BOARD-RATIFIED DECISION]

A separate TECH-class readiness act is authorized, limited to:

1. **A1 — Demo/seed business data**
2. **A2 — Docker/deployment packaging**
3. **A3 — Backup/recovery preparation/tooling**

These are **readiness/platform tasks only**. They do **not** constitute a new BCMP or business capability.

**DECISION C — DIRECT FRONTEND/UI INTO FRESH PHASE-0 DISCOVERY** [BOARD-RATIFIED DECISION]

A fresh Phase-0 Discovery for the **Frontend/UI** capability is authorized. This does **not** authorize: frontend implementation, UI coding, API changes, schema changes, migrations, deployment of a frontend, ADR creation for implementation, or ARB approval of implementation.

## 2. Basis (certified evidence)

- EduNova ERP v2.0.0 is RELEASED and verified (commit `f0793947`, signed tag, GitHub Release, post-release checkpoint PASS). [CERTIFIED EVIDENCE]
- Roadmap ratified as HOLD after v2.0.0 (2026-08-14 Decision A — CONTINUE ROADMAP HOLD). [CERTIFIED EVIDENCE]
- Pilot Readiness Audit established: READY = Authentication/Login, Tenant isolation, Users/Roles/Permissions, Students, Subjects/Courses, Groups/Classes, Enrollment, Teaching/Lessons V2, Attendance; PARTIALLY READY = Assessment, Finance; NOT IMPLEMENTED = Reports, Frontend/UI; missing readiness infrastructure = demo/seed business data, Docker/deployment packaging, backup/recovery tooling. [CERTIFIED EVIDENCE]
- The 2026-08-12 HOLD decision provides the "optional hardening available only as separately authorized TECH work" clause — this decision is that separate authorization, scoped to A1–A3. [CERTIFIED EVIDENCE — the clause is a permission-to-ask; this is the grant]

## 3. Governance boundary (unchanged — NOT generalized)

This decision is an **explicit exception/authorization from ROADMAP HOLD only for the two scopes stated**. The following remain unchanged and **NOT AUTHORIZED / DEFERRED**:

- Scheduling / BCMP-013 = **NOT AUTHORIZED** [CERTIFIED EVIDENCE]
- Workflow = **NOT AUTHORIZED** [CERTIFIED EVIDENCE]
- Universal Person = **REJECTED** [CERTIFIED EVIDENCE]
- GroupPriceSet = **DEFERRED** [CERTIFIED EVIDENCE]
- C8 price snapshot = **DEFERRED** [CERTIFIED EVIDENCE]
- Finance v1.2 residuals = **DEFERRED** [CERTIFIED EVIDENCE]
- teaching-advisor = **DEFERRED** [CERTIFIED EVIDENCE]
- Reports = **NOT AUTHORIZED** [CERTIFIED EVIDENCE]
- Assessment → Teaching consumer wiring = **NOT AUTHORIZED** (C-2 remains open) [CERTIFIED EVIDENCE]
- Finance expansion = **NOT AUTHORIZED** [CERTIFIED EVIDENCE]
- BCMP-016 = **PROHIBITED** [CERTIFIED EVIDENCE]

## 4. Strict Teaching boundary

Do not modify: Teaching Event Contract v2, TEACH-002, ADR-042, Teaching events, DomainEvent, Lesson aggregate, tenant propagation. The released v2.0.0 Teaching contract remains frozen. [CERTIFIED EVIDENCE — released state]

## 5. Implementation boundary for A (AUTHORIZED)

The TECH implementation act may address **only**:

- **A1** Demo/seed business data
- **A2** Docker/deployment packaging
- **A3** Backup/recovery readiness

It must **not** expand business functionality. Any requirement discovered during A that requires a new business capability must **STOP and be reported as BOARD DECISION REQUIRED**. [IMPLEMENTATION REQUIREMENT — resulting from Decision A authorization]

## 6. Discovery boundary for C (AUTHORIZED — discovery only)

The Frontend Phase-0 Discovery may inspect: existing API surface, existing domain capabilities, authentication/tenant model, roles/permissions, school workflows, existing API contracts, user journeys required for pilot use, frontend architecture options, deployment implications, security implications. It must **not** implement the frontend. [BOARD-RATIFIED DECISION — C scope]

## 7. Open questions (for Phase-0 C to resolve)

- OQ-1: What is the minimal user-journey set a pilot frontend must support? [OPEN QUESTION]
- OQ-2: Which frontend architecture option fits the existing API/auth/tenant model? [OPEN QUESTION]
- OQ-3: What deployment and security implications does a frontend introduce? [OPEN QUESTION]
- OQ-4: Is frontend a single capability or a family requiring sub-scoping? [OPEN QUESTION]

## 8. Current-state pointer (register excerpt)

`PROJECT_STATUS.yaml` (updated this act, append-only):
- `next[0]`: `BOARD PILOT READINESS + FRONTEND DISCOVERY DECISION 2026-08-14 - Decision A: TECH-only pilot readiness AUTHORIZED (A1 demo/seed data, A2 Docker/deployment packaging, A3 backup/recovery tooling - readiness/platform only, no new BCMP/business capability); Decision C: Frontend/UI fresh Phase-0 Discovery AUTHORIZED (discovery only, no implementation); all other HOLD constraints unchanged (Scheduling/Workflow NOT AUTHORIZED; Universal Person REJECTED; GroupPriceSet/C8/Finance v1.2/teaching-advisor DEFERRED; Reports NOT AUTHORIZED; Assessment wiring NOT AUTHORIZED; Finance expansion NOT AUTHORIZED; BCMP-016 PROHIBITED); Teaching v2 frozen`
- `next_tasks[0]`: `DECISIONS A + C RECORDED 2026-08-14 - NEXT ACT A = TECH PILOT READINESS IMPLEMENTATION (A1/A2/A3); NEXT ACT C = FRONTEND/UI PHASE-0 DISCOVERY; neither executed in the recording act; F-01..F-04 / R-01 / C-1 / C-2 remain open; P/D-1..P/D-5 remain USER-PROVIDED GOVERNANCE CONTEXT`

(All prior `next:`/`next_tasks:` rows retained unchanged — append-only.)

---

## 9. FINAL STATE

- **A = AUTHORIZED** — TECH PILOT READINESS, implementation pending (not performed).
- **C = AUTHORIZED** — FRONTEND/UI FRESH PHASE-0 DISCOVERY, discovery pending (not performed).
- All other roadmap HOLD constraints remain unchanged.
- No implementation is performed by this act.
- No frontend implementation is authorized.
- No new BCMP is created.

✓ **POST-V2.0.0 BOARD PILOT READINESS + FRONTEND DISCOVERY DECISION — RECORDED**
