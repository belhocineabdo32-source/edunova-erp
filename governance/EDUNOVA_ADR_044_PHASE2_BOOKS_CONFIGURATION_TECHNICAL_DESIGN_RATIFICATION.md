# EDUNOVA ADR-044 PHASE 2 BOOKS CONFIGURATION — TECHNICAL DESIGN RATIFICATION ANNEX

**Status:** **RATIFIED** (2026-08-17) — append-only annex to `governance/EDUNOVA_ADR_044_PHASE2_BOOKS_CONFIGURATION_TECHNICAL_DESIGN.md` (design text unchanged; this annex records the ratification decision ONLY)
**Ratified by:** Board / School Owner representative (per authorization act of 2026-08-17)
**Governance chain:** ADR-044 Phase 2 Books Configuration **RATIFIED** → Technical Design **PROPOSED** (`…_TECHNICAL_DESIGN.md`, verified PASS in `…_TECHNICAL_DESIGN_REPORT.md`) → **this ratification**
**Baseline:** `62b70e6` · **Rule:** the Technical Design is ratified **exactly as recorded** — every **[RATIFIED]** restatement, **[TD]** mechanics choice, and **OPEN** marker stands as written; nothing reopened, expanded, or resolved.

---

## 1. Ratified technical direction (as recorded in the design)

- **Domain/database model (§A/§B):** four aggregates in Academic Configuration — `BookSourceBook`, `BookProduct`, `BookPackage`, `BookPackageItem` — with four additive, tenant-scoped tables (`book_source_books`, `book_products`, `book_packages`, `book_package_items`) following the Phase-1 column conventions; Level assignment via the single `level_id` ownership column (no link tables).
- **Effective dating (§C):** user-set `effective_from` on product/package **version rows**; prepare-ahead chains; deterministic current-version resolution (greatest `effective_from ≤ today` among ACTIVE); backdating below the current cutover rejected; explicit retirement with deterministic fallback; **no system-initiated replacement**.
- **Historical preservation (§D/§E):** version rows immutable once effective; package composition pins `product_version_id`; future consumers reference concrete version ids — historical meaning is structurally non-reinterpretable. No BookSale tables.
- **API/frontend contracts (§I/§J):** `/book-source-books`, `/book-products` (+versions), `/book-packages` (+versions/composition) with `at=` as-of reads; catalog screens with version timelines, effective-date UX, cascade pickers, server-driven tenant isolation.
- **Validation (§K), migration strategy (§L — one additive, downgrade-capable migration), testing strategy (§M — incl. the mandatory historical-preservation test), dependency graph (§N), threat model (§O), non-goals (§P).**

## 2. Preserved constraints (unchanged by this ratification)

1. **Q4/Q5/Q6/Q7/Q11/Q12 exactly as ratified** — 0..N bookless products; product → exactly ONE Level with Source ≠ Operational; package = grouping for ONE Level; pricing Group-side/Finance-consumed and NOT implemented; user-set effective dating; historical meaning immutable.
2. **Q-B1 richer source-book metadata remains OPEN.**
3. **Q-B2 ISBN remains EXCLUDED from Phase 2** — no ISBN field anywhere.
4. **Q-B4 quantity/cardinality remains OPEN.**
5. **Q-B8 exact permission matrix remains OPEN.**
6. **BookSale remains OUT OF SCOPE / NOT RATIFIED.**
7. **Finance remains authoritative** (BR-FIN-035; unchanged).
8. **Tenant isolation remains mandatory.**
9. **Historical meaning remains immutable.**
10. **No system-initiated configuration replacement.**

## 3. Recorded interpretation constraints (binding on any future implementation act)

1. **Membership-only `BookPackageItem` without quantity is a TECHNICAL IMPLEMENTATION CHOICE ONLY.** It is ratified as the Phase-2 representation per the design's **[TD]** marking and **MUST NOT be recorded or treated as a governance decision closing Q-B4**. Q-B4 (quantity/cardinality) remains OPEN at governance level; a future quantity decision may add it without reopening this design.
2. **Effective-dating fallback (§C.5 — retirement falls back to the previous still-ACTIVE version ≤ today) MUST NOT be interpreted as automatic replacement.** It is only the deterministic resolution of the applicable existing version after an explicit, user-initiated retirement. The system never creates, activates, or retires versions on its own (Q11 preserved).

## 4. What this ratification does NOT do

- Does **not** authorize implementation (a separate explicit implementation authorization act is required — the Phase-1 pattern).
- Does **not** decide the Q-B8 permission matrix, the Q-B4 quantity question, or the Q-B1 metadata set — all remain OPEN.
- Does **not** create any code, model, migration, API, test, dependency, permission, or role.
- Does **not** authorize Book Sales, pricing, inventory, receipts, payments, refunds, ISBN, Assessment, Attendance, QR, or Payroll.

## 5. Final status

```
ADR-044 Phase 2 Books Configuration: RATIFIED
Technical Design:                   RATIFIED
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
