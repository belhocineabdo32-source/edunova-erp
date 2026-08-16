# POST-BCMP-015 — BOARD ROADMAP HOLD DECISION

**Act type:** Governance-only (Board roadmap decision)
**Authoritative baseline HEAD:** `fbc6dde`
**BCMP-015 status:** IMPLEMENTED + CERTIFIED + STAGE-7 COMPLETE (30/30 PASS, 0 FAIL, 0 BLOCKING)
**ADR-041:** FROZEN · **ADR-040:** FROZEN · **BCMP-013 Scheduling:** NOT AUTHORIZED
**Discovery:** `verification/POST_BCMP015_ROADMAP_DISCOVERY.md` — COMPLETE (recommendation: HOLD)
**Read-only guarantee:** No implementation / no Phase-0 Discovery / no new ADR / no BCMP number /
no schema-API-test-migration-seed changes. Only this document + an append-only `PROJECT_STATUS.yaml`
`next:`/`next_tasks:` pointer update were created.

---

## 1. Board decision

The Board formally records the post-BCMP-015 business roadmap as **HOLD**.

1. No business capability currently has sufficient evidence to justify a new Phase-0 Discovery.
2. **BCMP-013 Scheduling** remains **NOT AUTHORIZED**.
3. **Workflow** remains **NOT AUTHORIZED**.
4. **Universal Person** remains **REJECTED**.
5. **GroupPriceSet** remains **DEFERRED**.
6. **C8 price snapshot** remains **DEFERRED**.
7. **Finance v1.2 residuals** remain **DEFERRED**.
8. **Teaching-advisor** remains **DEFERRED**.
9. **Do NOT create BCMP-016.**
10. Business roadmap enters **HOLD** pending new evidence of business demand / policy / governance need.

---

## 2. Optional hardening (NOT promoted to a milestone)

The following remain **OPTIONAL** only (`verification/POST_BCMP015_ROADMAP_DISCOVERY.md` §13):

- observability
- login rate-limiting
- tooling pin drift
- stale `app/models/teacher.py` ORM artifact cleanup
- `scripts/t004_pg_smoke.py` cleanup

These are NOT promoted into a milestone by this act. No implementation authorization is implied.

---

## 3. Governance posture

- This HOLD decision updates only the established governance register current-state pointer
  (`PROJECT_STATUS.yaml` `next:` / `next_tasks:`), preserving all append-only historical milestone
  rows. No historical milestone record was rewritten.
- **Not modified:** ADR-040, ADR-041, Constitution, the BCMP-013 reservation, or any certified
  implementation history.
- **No new ADR** is required for HOLD.
- The `next` capability path remains reserved under BCMP Constitution §12 (fresh Decision Matrix +
  ADR + ARB approval) for any future, evidence-backed business capability.

---

## 4. Current-state pointer (register excerpt)

`PROJECT_STATUS.yaml`:
- `next[209]`: `POST-BCMP-015 ROADMAP: HOLD (Board decision 2026-08-12) — no business capability has
  sufficient evidence for a new Phase-0 Discovery; next business capability NONE AUTHORIZED; BCMP-013
  Scheduling NOT AUTHORIZED; Workflow NOT AUTHORIZED; Universal Person REJECTED; GroupPriceSet / C8
  price snapshot / Finance v1.2 residuals / teaching-advisor DEFERRED; do NOT create BCMP-016;
  business roadmap enters HOLD pending new evidence of business demand / policy / governance need`
- `next_tasks[214]`: `POST-BCMP-015 ROADMAP HOLD RECORDED 2026-08-12 (Board decision) — BCMP-013
  Scheduling NOT AUTHORIZED; BCMP-016 NOT CREATED; Workflow NOT AUTHORIZED; Universal Person REJECTED;
  GroupPriceSet / C8 price snapshot / Finance v1.2 residuals / teaching-advisor DEFERRED; optional
  hardening available only as separately authorized TECH work`

(Entries `next[208]` BCMP-015 STAGE-7 COMPLETE, `next[210]` BCMP-013 NOT AUTHORIZED, `next[211]`
GroupPriceSet deferred are retained unchanged.)

---

## 5. FINAL STATE

POST-BCMP-015 ROADMAP:

**HOLD**

- Next business capability: **NONE AUTHORIZED**
- BCMP-013: **NOT AUTHORIZED**
- BCMP-016: **NOT CREATED**
- Optional hardening: **AVAILABLE ONLY AS SEPARATE, EXPLICITLY AUTHORIZED TECH WORK**

✓ **POST-BCMP-015 ROADMAP HOLD — COMPLETE**
