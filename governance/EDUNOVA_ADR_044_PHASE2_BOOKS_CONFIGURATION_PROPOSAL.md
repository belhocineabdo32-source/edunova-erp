# EDUNOVA ADR-044 PHASE 2 — BOOKS CONFIGURATION (GOVERNANCE PROPOSAL)

**Status:** **PROPOSED — NOT RATIFIED** (governance/documentation only; zero application changes)
**Date:** 2026-08-17
**Baseline:** `62b70e6` (feat(frontend): add identity administration UI)
**Parent ADR:** ADR-044 — Configuration-Driven Academic Model (RATIFIED 2026-08-15, architecture direction only; Phase 0 Q1–Q17 DECIDED; Phase 1 Q1–Q3 IMPLEMENTED)
**Basis:** `BOOKS DISCOVERY & GOVERNANCE AUDIT` (2026-08-17, repository-grounded) — zero book entities/tables/migrations/APIs/permissions/frontend/tests exist today
**Historical constraint honored:** ADR-031 froze `book_package`/`BookPrice`/`AssignBookPackageToLevel` vocabulary "without a new ADR"; ADR-044 is that new ADR and reopened the direction. This proposal does NOT revive ADR-031/ADR-002 semantics — it derives exclusively from ADR-044 (the later ratified direction).

---

## 1. Scope (what a future Phase 2 act would authorize)

The **configuration catalog only**, tenant-scoped, additive:

1. **Publisher Source Book** — the original publisher material (ADR-044 §8bis).
2. **Operational Book Product** — the school-specific operational product (ADR-044 §8bis/Q5).
3. **Book Package** — commercial grouping of products for ONE Level (Q6).
4. **Book Package Item** — product membership within a package (implied by Q6; minimum semantics proposed in Q-B4).
5. **Level ↔ Book Product assignment** — Q4/Q5.
6. **Level ↔ Book Package assignment** — Q6.

## 2. Non-scope (explicitly EXCLUDED — nothing below is proposed, implied, or authorized)

- Book Sales; `BookSale` / `BookSaleItem`
- Payment linkage of any kind
- Finance mutations (BR-FIN-035 — Finance is authoritative and UNCHANGED)
- Pricing surfaces (Q7 records ownership only — Group-side; NO pricing is implemented or proposed here)
- GroupPriceSet (ADR-030 R-7 — remains deferred, unchanged)
- Inventory / stock
- Lost / replacement book scenarios
- Refunds / cancellations for books
- Book-specific receipts (T5 receipts remain Finance-payment-driven only)
- Reports / data sources for sales
- Assessment Configuration (separate gap; separate act)
- Employee/HR/Payroll, QR, T6/T7, Scheduling

## 3. Source & rationale

The discovery audit (2026-08-17) established: (a) no book capability exists in the ERP; (b) ADR-044 Phase 0 already ratified the Books *direction* (Q4–Q7) plus the cross-cutting invariants (Q11/Q12); (c) ADR-044 §10 requires "separate ratified schema/API decisions for each reopened concept" and a separate implementation act; (d) the Phase-1 register names "Phase 2 (Books)" as the next phase requiring its own authorization act. This proposal is the requested Phase-2 governance instrument: it fixes scope, records open questions, and defines the implementation gate — **it ratifies nothing and authorizes nothing by itself.**

## 4. Existing ratified decisions — restated, NOT reopened

| Decision | Statement (per ADR-044 §11) | This proposal |
|---|---|---|
| **Q4** | Level → 0..N Book Products (zero or many; bookless programs supported) | Restated exactly; not modified |
| **Q5** | A Book Product belongs to exactly ONE Level; Book Product is an operational school product; **Publisher Source Book ≠ School Operational Book Product** | Restated exactly; not modified |
| **Q6** | Level → 0..N Book Packages; each package belongs to exactly ONE Level; a package is a commercial grouping of Book Products and does NOT replace them | Restated exactly; not modified |
| **Q7** | Book Products AND Packages may have operational pricing; **Group owns operational pricing; Finance consumes** (BR-FIN-035 preserved) | Restated exactly; **pricing NOT implemented in Phase 2** |
| **Q11** | User-set Effective From per new version; future versions may be prepared in advance; no automatic replacement | Restated exactly; Q-B6 defines only the invariant level |
| **Q12** | Every historical record preserves the configuration context valid at event time; a Level-2 purchase never overwrites/reinterprets Level-1 purchase history | Restated exactly; Q-B7 records the principle only |

## 5. New governance questions Q-B1–Q-B9 (PROPOSED answers or OPEN — nothing decided here)

### Q-B1 — Source Book metadata (minimum identity)
**Finding:** no ratified decision exists for publisher metadata (audit §C-4). No publisher/author/edition fields are treated as facts.
**Proposal (smallest viable identity):** a Publisher Source Book is a tenant-scoped record requiring only a human-readable **title**; an optional **free-text publisher reference** is the only additional field proposed. Author/edition/year/language and all richer metadata remain **OPEN** (may be added later by a separate decision; never fabricated now).
**Classification:** PROPOSED — OPEN pending ratification.

### Q-B2 — ISBN
**Finding:** zero repository decisions on ISBN (audit §C-5).
**Proposal:** **exclude ISBN from Phase 2.** Rationale: the catalog identity does not depend on it (Q5 identity is operational, not bibliographic), and no school requirement for it is recorded. If needed at sale time, ISBN returns as *optional metadata* via a separate decision.
**Classification:** PROPOSED (exclusion); alternatives (optional metadata now / separate future decision) recorded for the ratifier.

### Q-B3 — Operational Book Product identity
**Proposal:** a Book Product is a tenant-scoped operational record that (a) references exactly ONE Publisher Source Book, (b) belongs to exactly ONE Level (Q5), (c) carries its own operational name/code and display order (mirroring the ratified Level/Scope conventions), and (d) MAY reference the existing Phase-1 Level Scopes for its content scope (Units 1–7 / Units 8–15 pattern, ADR-044 §8bis). The distinguishing facts vs the Source Book are **Level assignment + scope + operational naming** — never new publisher facts.
**Classification:** PROPOSED — derived from Q5/§8bis; OPEN pending ratification.

### Q-B4 — Package composition (BookPackageItem minimum semantics)
**Proposal:** membership only — a package contains 0..N products (each product at most once per package; duplicates/copies are a commercial rule that is **NOT** ratified → OPEN). Effective dating applies at the package (version) level per Q-B6, not per item, unless Technical Design proves otherwise. No quantity field, no pricing on items (Q7 excluded).
**Classification:** membership PROPOSED; quantity/cardinality **OPEN**.

### Q-B5 — Level assignment semantics
**Proposal:** both assignments are pure configuration links respecting Q4/Q6 exactly: Level → 0..N Book Products (each product → exactly ONE Level, Q5); Level → 0..N Book Packages (each package → exactly ONE Level, Q6). Zero assignments is valid (bookless). Assignment is configuration, **not obligation** — nothing operational (eligibility, requirement, sale) is implied by assignment in Phase 2.
**Classification:** PROPOSED — direct restatement of Q4/Q5/Q6 as configuration semantics.

### Q-B6 — Effective dating (governance invariant only)
**Proposal (invariant level):** every book-configuration concept that can change meaningfully carries an Effective From set by the user; future versions may be prepared in advance; activating/changing never automatically replaces an existing version; between versions, historical meaning is preserved. **Exact schema/API mechanics (columns, versioning model, API parameters) are explicitly left to Technical Design.**
**Classification:** PROPOSED — invariant per Q11.

### Q-B7 — Historical preservation
**Proposal:** configuration changes (new versions, reassignments, deactivations) must never reinterpret historical transactions or events; when future acts authorize sales/enrollment linkage, those records must capture the configuration context valid at event time (Q12). **Implementation mechanics (snapshot tables, embedded context, or other) are NOT decided here.**
**Classification:** PROPOSED — principle per Q12; mechanics OUT (Technical Design / future act).

### Q-B8 — RBAC direction
**Finding:** no `books.*` permission family exists (audit §A/§C-24); **this proposal creates no permission codes and no roles.**
**Direction (per ADR-044 Q17):** book-configuration surfaces are school configuration — ultimate ownership = School Owner, delegated administration via School Admin / custom roles under the existing RBAC model; the backend stays authoritative and tenant-scoped. A dedicated permission family for books configuration WILL be required at implementation time; **the exact codes and matrix are OPEN** (to be ratified with the Phase-2 schema/API act — not invented here).
**Classification:** direction PROPOSED (Q17-derived); permission matrix **OPEN**.

### Q-B9 — Ownership boundaries (recorded, not changed)
| Concern | Owner | Phase 2 status |
|---|---|---|
| Book catalog / product / package configuration | Academic Configuration (Program→Curriculum→Level chain) | proposed here (catalog only) |
| Student academic relationship | Enrollment domain (authoritative, unchanged) | untouched |
| Operational pricing | **Group-owned, Finance-consumed (Q7/BR-FIN-035)** | NOT implemented here |
| Payment truth | Finance | untouched |
| Receipts | Document Engine T5 over Finance payments | NOT part of Phase 2 |
| BookSale ownership | — | **OUT OF SCOPE / NOT RATIFIED** |

## 6. Tenant isolation
Mandatory and unchanged: every book-configuration record is tenant-scoped; every future API/storage/UI surface must enforce tenant isolation exactly as the existing certified surfaces do. No cross-tenant configuration, read, or assignment.

## 7. Finance boundary (BR-FIN-035 preserved)
Phase 2 Books Configuration **consumes nothing from Finance and mutates nothing in Finance**. Pricing ownership (Group) is recorded, not implemented. Payments, invoices, refunds, receipts are untouched. Any future book→payment linkage requires its own explicit act.

## 8. Historical conflict preservation (append-only; nothing rewritten)
1. **ADR-002 (blueprint)** "every level has a **mandatory** book package; books part of registration cost" — historical, superseded in direction by **ADR-044 Q4** (0..N, bookless supported). Text preserved.
2. **PROJECT_STATUS.yaml `AssignBookPackageCommand`** (legacy reference-domain block, 2026-07-26 blueprint-era certification) — stale register entry; ADR-031 REJECTED the fabricated command; no such command exists in ERP code. Preserved as history; not current truth.
3. **DOMAIN_EVENT_CATALOG `BookPackageAssigned`** (planned, handler never implemented) — design-time artifact using pre-freeze vocabulary; any future event design must derive from ADR-044 (and its Phase-2 ratification), not from this catalog row. Preserved as history.
4. **ARCHITECTURE_HISTORY** original golden Program aggregate narrative (Level/BookPackage/AssessmentPlan sub-entities) — superseded design narrative. Preserved as history.

Where applicable, **ADR-044 is the later ratified Books direction**; the items above remain as historical records only.

## 9. Implementation gate
This proposal authorizes NOTHING. Implementation of Phase 2 requires, in order:
1. Board ratification of this proposal (including decisions on Q-B1–Q-B9 or their explicit deferral).
2. A Technical Design act: ratified schema/API/RBAC decisions per reopened concept (per ADR-044 §10).
3. A separate explicit implementation authorization act (the Phase-1 Q1–Q3 pattern: additive migrations, tenant-safe, tests, verification reports, registers).

## 10. Final status

```
ADR-044 Phase 2 Books Configuration: PROPOSED — NOT RATIFIED
Implementation:                     NOT AUTHORIZED
Application:                        NO CHANGES
Dependencies:                       NOT INSTALLED
Migrations:                         NOT CREATED
APIs:                               NOT CREATED
Permissions:                        NOT CREATED
Book Sales:                         NOT AUTHORIZED
Pricing:                            NOT AUTHORIZED
Finance:                            UNCHANGED
```
