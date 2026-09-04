# EDUNOVA ADR-044 PHASE 2 BOOKS CONFIGURATION — RATIFICATION ANNEX

**Status:** **RATIFIED** (2026-08-17) — append-only annex to `governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_PROPOSAL.md` (proposal text unchanged; this annex records the ratification decision ONLY)
**Ratified by:** Board / School Owner representative (per authorization act of 2026-08-17)
**Baseline:** `62b70e6` · **Verification:** `verification/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_RATIFICATION_REPORT.md`
**Rule:** the proposal is ratified EXACTLY as recorded — PROPOSED items become ratified governance direction; **items marked OPEN remain OPEN** (they do NOT become implementation requirements by this ratification); no reinterpretation, expansion, or silent resolution.

---

## 1. Ratified scope (exactly the proposal §1 — configuration catalog ONLY)

1. **Publisher Source Books**
2. **Operational Book Products**
3. **Book Packages**
4. **Book Package Items**
5. **Level → Book Product assignment**
6. **Level → Book Package assignment**

Tenant-scoped, additive. **Ratified as governance direction; NOTHING is implemented by this ratification.**

## 2. Ratified exclusions (exactly the proposal §2 — all remain excluded)

Book Sales; `BookSale` / `BookSaleItem`; payment linkage; Finance mutations (BR-FIN-035); pricing surfaces; GroupPriceSet (ADR-030 R-7, unchanged-deferred); inventory/stock; lost/replacement books; refunds/cancellations; book-specific receipts; reports/data sources for sales; Assessment Configuration; Employee/HR/Payroll, QR, T6/T7, Scheduling.

## 3. ADR-044 ratified decisions — preserved verbatim, NOT reopened

| Decision | Preserved statement |
|---|---|
| **Q4** | Level → 0..N Book Products; bookless programs supported |
| **Q5** | A Book Product belongs to exactly ONE Level; Publisher Source Book ≠ School Operational Book Product |
| **Q6** | Level → 0..N Book Packages; a package is a commercial grouping of products for ONE Level; does not replace products |
| **Q7** | Operational pricing ownership is Group-side, Finance-consumed — **pricing NOT authorized for Phase 2 implementation** |
| **Q11** | Effective dating: user-set Effective From; prepare-ahead; no automatic replacement |
| **Q12** | Historical meaning preservation: past events retain their configuration context; later purchases never reinterpret earlier history |

## 4. Q-B1–Q-B9 — classifications ratified EXACTLY as proposed

| # | Classification (as ratified) | OPEN parts preserved |
|---|---|---|
| Q-B1 | **RATIFIED (direction):** source-book minimum identity = required human-readable **title** + optional **free-text publisher reference** | Author/edition/year/language and all richer metadata remain **OPEN** |
| Q-B2 | **RATIFIED:** ISBN **EXCLUDED from Phase 2** — no ISBN fields; alternatives (optional metadata later / separate future decision) and rationale preserved from the proposal | Future ISBN handling remains open for a future act |
| Q-B3 | **RATIFIED (direction):** Book Product = tenant-scoped operational record referencing exactly ONE Source Book, ONE Level (Q5), own operational name/code/display order, optional Phase-1 Scope link | — |
| Q-B4 | **RATIFIED (direction):** membership only — package contains 0..N products, each at most once; effective dating at package level | **Quantity/cardinality remains OPEN** |
| Q-B5 | **RATIFIED:** assignments are configuration links per Q4/Q6 exactly (0..N valid; product/package → exactly ONE Level); assignment is configuration, **not obligation** | — |
| Q-B6 | **RATIFIED (invariant only):** Effective From, prepare-ahead, no auto-replacement, historical meaning preserved — schema/API mechanics to Technical Design | Mechanics OPEN (Technical Design) |
| Q-B7 | **RATIFIED (principle only):** configuration changes never reinterpret historical transactions/events; future records capture event-time context (Q12) | Implementation mechanics NOT decided here |
| Q-B8 | **RATIFIED (direction only, per Q17):** School Owner ultimate; delegated administration via School Admin/custom roles under existing RBAC; backend authoritative | **Exact permission matrix remains OPEN — no codes, no roles created by this ratification** |
| Q-B9 | **RATIFIED (recorded boundaries):** catalog/product/package configuration → Academic Configuration; Enrollment authoritative; pricing Group-owned/Finance-consumed (NOT implemented); payment Finance-owned; receipts = ADR-045 T5 over Finance payments (NOT part of Phase 2); **BookSale ownership: OUT OF SCOPE / NOT RATIFIED** | BookSale ownership remains undecided |

## 5. Finance boundary
Finance remains authoritative and **UNCHANGED** (BR-FIN-035). Phase 2 ratifies a consume-nothing/mutate-nothing catalog. Payments: Finance-owned. Receipts: ADR-045 T5 remains the document-engine receipt mechanism — **no book-specific receipt implementation in Phase 2**.

## 6. Tenant isolation
Preserved and **mandatory** for every future book-configuration record, API, storage, and UI surface.

## 7. Historical preservation
All four historical conflicts recorded in the proposal remain **append-only** (ADR-002 "mandatory book package" vs Q4 0..N; stale PROJECT_STATUS `AssignBookPackageCommand` legacy block; DOMAIN_EVENT_CATALOG planned `BookPackageAssigned`; ARCHITECTURE_HISTORY original Program-aggregate narrative). No historical text rewritten — ADR-031, ADR-002, PROJECT_STATUS history, DOMAIN_EVENT_CATALOG, and ARCHITECTURE_HISTORY are untouched. **ADR-044 is recorded as the later ratified Books direction** where applicable.

## 8. Implementation gate
Ratification of governance direction ≠ implementation authority. Next steps, in order:
1. **Technical Design act** — NOT STARTED (schema/API/RBAC decisions per concept; resolves the OPEN mechanics/matrix items or explicitly defers them).
2. **Separate explicit implementation authorization act** (Phase-1 Q1–Q3 pattern).

## 9. Final status

```
ADR-044 Phase 2 Books Configuration: RATIFIED
Technical Design:                   NOT STARTED
Implementation:                     NOT AUTHORIZED
Application:                        NO CHANGES
Dependencies:                       NOT INSTALLED
Migrations:                         NOT CREATED
APIs:                               NOT CREATED
Permissions:                        NOT CREATED
Book Sales:                         NOT AUTHORIZED
Pricing:                            NOT AUTHORIZED
Inventory:                          NOT AUTHORIZED
Finance:                            UNCHANGED
```
