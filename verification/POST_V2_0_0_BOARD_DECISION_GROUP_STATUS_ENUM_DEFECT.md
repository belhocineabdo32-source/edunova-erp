# POST-V2.0.0 — BOARD DECISION: GROUP STATUS PG ENUM DEFECT

**Act type:** Governance-only (Board decision — defect governance classification)
**Authoritative baseline HEAD:** `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (tag `v2.0.0`)
**Precedents:** `verification/POST_V2_0_0_BOARD_PILOT_READINESS_FRONTEND_DISCOVERY_DECISION.md` · `verification/POST_V2_0_0_BOARD_ROADMAP_HOLD_RATIFICATION.md` — established Board decision recording mechanism
**Read-only guarantee:** This act records the decision only — zero implementation, zero mutations.

---

## 1. Evidence verification (source-of-truth checks)

- **ADR-021 allowed-change clause (verbatim):** "The following are permitted without changing the major version: **Critical production bug fixes** … Provided that: **Business behavior remains unchanged.**" [REPOSITORY GOVERNANCE POLICY]
- **Defect in released v2.0.0:** `git show v2.0.0:backend/app/infrastructure/persistence/group/group_table.py:36` → `Column("status", String(20), nullable=False)` with comment "PG enum groupstatus — storage vocabulary is the enum NAME tokens". [CERTIFIED EVIDENCE]
- **Live PG schema:** `groups.status` = `USER-DEFINED` enum `groupstatus` (verified against dev PG `information_schema`). [CERTIFIED EVIDENCE]
- **Origin:** BCMP-003 (commit `78c854a`) introduced the DDD table declaration; initial migration `ff5db1e83255:341` created the enum; BCMP-003 migration explicitly "no enum changes". [CERTIFIED EVIDENCE]
- **Domain enum correct:** `GroupStatus` members = exact PG name-tokens (BCMP-003R verified `enum_range(NULL::groupstatus)` identical). [CERTIFIED EVIDENCE]
- **Precedent:** `academic_year_tables.py:33-37` — `PgEnum(..., name="academicyearstatus", create_type=False)` — the established in-repo pattern for enum-backed DDD columns. [CERTIFIED EVIDENCE]
- **No prior classification:** BCMP-003R and all verification artifacts do not flag or resolve this defect classification (its "String(20)" reference is the GroupCode VO, not status). [CERTIFIED EVIDENCE]
- **No contradiction** between the reported defect and repository evidence.

## 2. BOARD DECISION

**DECISION: OPTION A — CRITICAL PRODUCTION BUG FIX — AUTHORIZED** [BOARD-RATIFIED DECISION]

The Board classifies the group-status persistence-declaration mismatch as a **critical production bug fix** under ADR-021's allowed-change clause, because:
- The defect is confirmed in the released v2.0.0 state (Group creation fails on the production-representative PostgreSQL persistence path with DatatypeMismatch). [CERTIFIED EVIDENCE]
- The correction aligns the ORM persistence declaration with an **already-existing** PostgreSQL enum. [CERTIFIED EVIDENCE]
- **Business behavior remains unchanged** (domain enum, API contract, mapper semantics all correct and untouched). [CERTIFIED EVIDENCE]
- No new capability is introduced; no domain/API contract changes; no migration expected (the enum already exists; `create_type=False` pattern). [RECOMMENDATION — consistent with evidence]

## 3. Exact authorization scope (limited)

The resulting implementation authorization is limited to:

1. **`group_table.py` status declaration** → the existing PostgreSQL `groupstatus` enum using the established `PgEnum(..., name="groupstatus", create_type=False)` pattern (academic_year precedent).
2. **Additive PostgreSQL-backed Group creation smoke test** (certified `smoke_classes_pg.py` pattern) to prevent recurrence.
3. **Re-enable the A1 Group demo seed** only after the fix is verified.
4. **Run relevant Group tests and the repository-standard suite.**
5. **Verify no API/domain/schema contract changed.**
6. **Verify no migration was generated or required.**
7. **Verify the Teaching v2 contract remains untouched.**
8. **Update state documentation** using repository conventions.

**Nothing else is authorized.** No migration unless implementation independently proves one is technically required. No API/domain behavior change. No expansion of A1/A2/A3.

## 4. Explicit prohibitions (unchanged)

Do NOT: modify migrations / create a migration / modify domain code / modify API / modify schemas / modify existing tests / create ADR / create RFC / create BCMP / modify Teaching v2 / modify TEACH-002 / modify ADR-042 / modify Docker / modify backup tooling / modify frontend / modify v2.0.0 release / create a tag / create a release / activate Scheduling / activate Workflow / create BCMP-016. [BOARD-RATIFIED DECISION]

## 5. Relationship to ADR-021

This decision invokes ADR-021's **Allowed Changes** clause ("Critical production bug fixes … Provided that: Business behavior remains unchanged") — the fix is a persistence-declaration alignment with the existing live schema; business behavior is unchanged. The full RFC → Architecture Review → ADR → ARB path (Option B) is **not** required for this classification. [REPOSITORY GOVERNANCE POLICY + BOARD-RATIFIED DECISION]

## 6. Relationship to existing A1 authorization

- The defect was discovered during A1 validation; A1's Group seed was disabled pending this decision. [CERTIFIED EVIDENCE]
- This decision **extends the A1 authorization** to include the group persistence-declaration correction (item 1), the additive PG smoke test (item 2), and re-enabling the Group seed (item 3) — **only after fix verification**. It does not otherwise expand A1/A2/A3. [BOARD-RATIFIED DECISION]

## 7. Explicit statement

**No implementation occurs in this act.** This document records the decision and authorization scope only. ZERO MUTATIONS.

## 8. Exact next act

**IMPLEMENTATION — GROUP STATUS PG ENUM DEFECT FIX** (per the §3 authorization scope): (1) `group_table.py` status → `PgEnum(groupstatus, create_type=False)`; (2) additive PG-backed Group creation smoke test; (3) verify (full suite + PG smoke, no migration/API/domain change, Teaching v2 untouched); (4) re-enable A1 Group demo seed; (5) state documentation sync. Not executed in this act.

---

**FINAL GATE: BOARD DECISION RECORDED — ZERO IMPLEMENTATION.**
