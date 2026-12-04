# Finance Business Truth Reconciliation — V1.1 Target

**Document Type:** Governance Reconciliation Report
**Date:** 2026-09-13
**Mode:** READ / AUDIT / RECONCILIATION ONLY — NO CODE IMPLEMENTATION
**Author:** Senior Domain Architect & Governance Auditor
**Status:** PROPOSED → PENDING BOARD RATIFICATION

---

## 1. Executive Summary

This reconciliation compares three layers of the EduNova Finance business model:

- **A. HISTORICAL / RATIFIED BUSINESS TRUTH** — what MAS Academy originally decided the ERP should model
- **B. CURRENT IMPLEMENTED V1** — what has been deliberately implemented (Finance V1 AR)
- **C. FUTURE TARGET V1.1** — what must eventually be implemented to restore/complete the ratified business model

**Key finding:** The current V1 implementation is technically correct and intentionally narrow. It does NOT represent the complete Finance business model. The original MAS business truth included a Family/Billing Account payer model, Payment Allocation across siblings, book charges, and financial obligations — all of which were deliberately deferred (not rejected) by ADR-035 for V1.

**Critical clarification:** ADR-035 rejected the *island implementation* (which had 0 production artifacts), not the *business concepts*. The original design is preserved as Product Vision (Tier T3). The concepts are NOT superseded — they are DEFERRED pending governance ratification.

**Contradictions found:** None in the current V1 implementation. The V1 correctly implements a narrow AR slice. However, the source hierarchy documents contain ambiguity about whether certain concepts are "superseded" vs "deferred." This report resolves that ambiguity.

---

## 2. Scope

This reconciliation covers:

- Student, Guardian, Billing Account / Family payer relationships
- Study Contract ownership and Finance relationship
- Payment Allocation across children/siblings
- Books ↔ Finance integration boundary
- Book Purchase History preservation
- Prepaid lesson cycles
- Current FIN-01 closure meaning
- Finance V1 vs V1.1 scope boundary
- B1–B6 Books governance decisions

**Out of scope:** Any code implementation, schema changes, or migration work.

---

## 3. Evidence Reviewed

| Source | Path | Classification |
|---|---|---|
| ADR-035 Finance Modernization | `docs/architecture/adr/ADR-035-finance-domain-modernization.md` | FROZEN — Binding |
| ADR-037 Students Domain | `docs/architecture/adr/ADR-037-students-domain-modernization.md` | FROZEN — Binding |
| ADR-040 Finance v1.1 Refunds | `docs/architecture/adr/ADR-040-finance-v1-1-refunds.md` | FROZEN — Binding |
| ADR-044 Configuration-Driven Academic Model | `docs/architecture/adr/ADR-044-*.md` | RATIFIED — Direction |
| Product Truth V4 | `verification/EDUNOVA_PRODUCT_TRUTH_V4.md` | Source hierarchy Tier T4 |
| Finance Deep Product Audit | `verification/EDUNOVA_V3_FINANCE_DEEP_PRODUCT_AUDIT.md` | T3 — Historical analysis |
| Finance v1.1 Discovery Report | `verification/FINANCE_V1_1_DISCOVERY_REPORT.md` | T2 — Ratified governance |
| Finance v1.1 Implementation Report | `verification/FINANCE_V1_1_IMPLEMENTATION_REPORT.md` | CLOSED — BCMP-014 |
| Finance Frontend Exposure Report | `verification/FINANCE_FRONTEND_EXPOSURE_REPORT.md` | CLOSED — Complete |
| Finance UX Implementation Report | `verification/EDUNOVA_FINANCE_UX_IMPLEMENTATION_REPORT.md` | CLOSED — Implemented |
| FIN-01 Integration Report | `verification/FIN-01-FINANCE-INTEGRATION-FINAL-REPORT.md` | CLOSED — READY FOR REVIEW |
| Finance Books Owner Decision Gate | `verification/FINANCE-BOOKS-OWNER-DECISION-GATE.md` | HOLD — Owner decisions needed |
| Domain Event Catalog | `governance/DOMAIN_EVENT_CATALOG.md` | T2 — Ratified |
| Enrollment Boundary Review | `governance/ENROLLMENT_BOUNDARY_REVIEW.md` | T2 — Ratified |
| Finance Certification Report | `certification/FINANCE_CERTIFICATION_REPORT_FINAL.md` | SUPERSEDED — Island era |

---

## 4. Historical MAS Business Truth

The original MAS Academy business model (source: `@3300206`, preserved in Product Truth V4) established:

> *"The student is not the customer; the payer is the Family / Billing Account."*

The designed flow was:

```
Billing Account (Family Account)
    → Study Contract per child
    → Invoices
    → Payments
    → Payment Allocations
```

A single payment (e.g., 10,000 DZD) was designed to be allocated across siblings' contracts, with support for:
- Partial payment
- Prepayment
- Discounts (8 types including sibling, scholarship)
- Carry-over balance
- Sponsor/company/association payer

**Classification:** This is the **ratified product vision** (Tier T3 in the source hierarchy). It is NOT binding on V1 but is the target architecture for the eventual complete Finance model.

---

## 5. Current Finance V1 Reality

Finance V1 implements a deliberately narrow AR slice:

| Concept | V1 Status | Evidence |
|---|---|---|
| FinancialContract (enrollment-anchored) | ✅ IMPLEMENTED | `financial_contracts` table, 3 tables total |
| Invoice (flat, no line items) | ✅ IMPLEMENTED | `invoices` table |
| Payment (per-invoice) | ✅ IMPLEMENTED | `payments` table |
| Refund (recording only) | ✅ IMPLEMENTED | `refunds` table (BCMP-014) |
| BillingAccount | ❌ NOT IMPLEMENTED | ADR-035: island fiction, rejected |
| PaymentAllocation | ❌ NOT IMPLEMENTED | ADR-035: island fiction, rejected |
| StudyContract (as entity) | ❌ NOT IMPLEMENTED | Mapped to FinancialContract; no separate entity |
| Payer model | ❌ NOT DEFINED | OD-8: held open |
| Family billing | ❌ NOT IMPLEMENTED | ADR-037: forbidden vocabulary |
| Sibling discount | ❌ NOT IMPLEMENTED | ADR-037: forbidden vocabulary |
| Pricing engine | ❌ NOT IMPLEMENTED | GD-8: not decided |
| Book Sale | ❌ NOT IMPLEMENTED | ADR-044: STOPPED pending decisions |

**FIN-01 verification** confirmed: the operator CAN complete Enrollment → Contract → Invoice → Payment. This is a technical verification of the current V1 integration slice, NOT a statement that the Finance business model is complete.

---

## 6. Target Finance V1.1 Business Model

V1.1 must eventually restore/complete the ratified business model:

| Concept | V1.1 Target | Status |
|---|---|---|
| Billing Account / Family payer | Restore from product vision | OPEN — requires Discovery + ADR |
| Payment Allocation | Restore from product vision | OPEN — requires Discovery + ADR |
| Pricing model | Establish pricing ownership | OPEN — requires Board decision |
| Book Sale → Finance bridge | Connect Books to financial obligations | OPEN — requires Board decision |
| Financial obligations | Model obligation lifecycle | OPEN — requires Discovery |
| Discounts (sibling, scholarship, etc.) | Establish discount model | OPEN — requires Board decision |
| Prepaid lesson cycles | Establish payment cycle model | OPEN — REQUIRES FORMAL RATIFICATION (see §14) |

**Critical distinction:** V1.1 is NOT a "fix" of V1. V1 is correct for what it implements. V1.1 is the business-model expansion that was intentionally deferred.

---

## 7. Decision Matrix

| ID | Decision / Business Rule | Historical Evidence | Current V1 State | Target V1.1 State | Owner / Bounded Context | Status | Conflict? | Required Governance Action | Implementation Impact |
|---|---|---|---|---|---|---|---|---|---|
| **FIN-BTR-001** | Student ≠ Payer | Product Truth V4: "student is not the customer" | Student is the enrollment anchor; no payer field | Restore payer distinction | Finance / Enrollment | DEFERRED | No | Discovery + ADR | New BillingAccount entity or equivalent |
| **FIN-BTR-002** | Guardian ≠ Billing Account | ADR-037: guardian = two text columns, not a financial entity | Guardian is free-text on students; no financial role | Restore separation | Finance / Students | DEFERRED | No | Discovery + ADR | New BillingAccount entity; guardian stays academic |
| **FIN-BTR-003** | Family Billing Account | Product Truth V4: "Billing Account (Family Account)" | NOT_IMPLEMENTED | Restore | Finance | DEFERRED | No | Discovery + ADR | New entity + UI |
| **FIN-BTR-004** | Multiple children per Billing Account | Product Truth V4: one billing account, multiple students | NOT_IMPLEMENTED | Restore | Finance | DEFERRED | No | Discovery + ADR | Many-to-many relationship |
| **FIN-BTR-005** | Payment Allocation | Product Truth V4: single payment across siblings | REJECTED by ADR-035 (island fiction) | Restore | Finance | DEFERRED | No | Discovery + ADR | New PaymentAllocation entity |
| **FIN-BTR-006** | Study Contract ownership | Product Truth V4: Enrollment owns StudyContract; Finance consumes | FinancialContract anchored by enrollment_id (reference-only FK) | Current V1 is CORRECT — FinancialContract is the enrollment's financial shadow | Finance / Enrollment | CURRENT_V1 | No | None (already correct) | No change |
| **FIN-BTR-007** | Books tied to Level | ADR-044 Q5: BookProduct belongs to ONE Level | BookProduct has level_id | Already correct | Books | RATIFIED | No | None (already correct) | No change |
| **FIN-BTR-008** | Books tied to Subject | ADR-044: BookProduct → Level → Curriculum → Program → Subject | Books are Level-scoped; Subject via Program | Already correct (via academic chain) | Books | RATIFIED | No | None (already correct) | No change |
| **FIN-BTR-009** | Books purchased at beginning of Level | MAS business requirement | NOT_IMPLEMENTED | Establish in V1.1 | Books / Finance | OPEN | No | Board decision | Book Sale entity |
| **FIN-BTR-010** | Books included in financial obligations | Product Truth V4: "required Books" as part of financial obligation | NOT_IMPLEMENTED | Establish in V1.1 | Finance / Books | OPEN | No | Board decision | Finance bridge |
| **FIN-BTR-011** | Sibling book obligations | ADR-037: sibling = query, not entity; ADR-044 Q12 | NOT_IMPLEMENTED | Preserve historical context | Books | DEFERRED | No | Board decision | Book Purchase History |
| **FIN-BTR-012** | Book Purchase History | ADR-044 Q12: "L2 purchase never overwrites L1 purchase" | NOT_IMPLEMENTED | Establish in V1.1 | Books | OPEN | No | Board decision | New entity |
| **FIN-BTR-013** | Finance owns monetary truth | ADR-035: Finance = AR, single-writer | ✅ CORRECT | Maintain | Finance | RATIFIED | No | None | No change |
| **FIN-BTR-014** | Books does not own payment truth | ADR-035 + Books governance | ✅ CORRECT | Maintain | Books / Finance | RATIFIED | No | None | No change |
| **FIN-BTR-015** | Operational pricing belongs to Group | ADR-044: "Group owns operational pricing; Finance consumes" | NOT_IMPLEMENTED (pricing undecided) | Establish | Group / Finance | OPEN | No | Board decision | Pricing model |
| **FIN-BTR-016** | Prepaid lesson cycle | Product Truth V4 mentions "prepayment" | NOT_IMPLEMENTED | Establish in V1.1 | Finance / Attendance | OPEN | No | REQUIRES FORMAL RATIFICATION | Payment cycle model |
| **FIN-BTR-017** | 8-lesson cycle status | NOT_FOUND in any governance document | N/A | NOT_DEFINED | Finance / Attendance | OPEN | No | REQUIRES FORMAL RATIFICATION | Cannot confirm without evidence |
| **FIN-BTR-018** | FIN-01 CLOSED meaning | FIN-01 report | Technical verification of V1 integration | FIN-01 remains CLOSED | Finance | CLOSED | No | None | FIN-01 verified V1 flow, not V1.1 completeness |
| **FIN-BTR-019** | Finance V1 vs V1.1 boundary | ADR-035 (V1) + Product Truth V4 (V1.1) | V1 = AR only | V1.1 = expanded business model | Finance | OPEN | No | Board decision | Scope boundary |
| **FIN-BTR-020** | Book Sales implementation gate | ADR-044 + Finance-Books Decision Gate | STOPPED | Blocked until governance decisions | Books / Finance | BLOCKED | No | 6 owner decisions needed | Cannot implement until resolved |

---

## 8. Student / Guardian / Billing Account Model

### What the evidence establishes:

**Student:** The learner. Has `id`, `student_code`, `first_name`, `last_name`, `gender`, `guardian_name`, `guardian_phone`. No financial fields.

**Guardian:** Two free-text columns on `students` (`guardian_name`, `guardian_phone`). ADR-037 explicitly states: "Guardian is NOT a financial entity." Guardian is an academic/communication concept only. No `guardian_id` FK exists on any finance table.

**Billing Account / Family Account:** Does NOT exist in the current implementation. Was part of the original MAS business vision (Product Truth V4) but was rejected for V1 by ADR-035 as "island fiction." The rejection targeted the *implementation* (which had 0 production artifacts), not the *business concept*. The concept is preserved as future target.

**Relationship:**
- Student → Guardian: free-text fields (academic/communication)
- Student → Enrollment: FK relationship (enrollment owns student reference)
- Enrollment → FinancialContract: FK reference (Finance consumes, does not own)
- FinancialContract → no BillingAccount (does not exist in V1)

**The original design's "Father pays, Mother is contact, Children are students" scenario** is NOT representable in V1. V1 assumes each enrollment has its own independent contract. This is an intentional V1 simplification, not a contradiction.

---

## 9. Family + Sibling Financial Model

### What the evidence establishes:

**Family as financial unit:** The original MAS design (Product Truth V4) established that a single Billing Account could represent a family, with one payment covering multiple children's obligations.

**Sibling as query:** ADR-037 explicitly states: "Siblings are a query over the link, never a table." The `student_guardians` table enables the query. No `sibling` entity, no `family_id`, no `sibling_count` exists.

**Sibling discount:** ADR-037 lists `sibling_discount` as forbidden vocabulary. No discount model exists.

**Current V1 reality:** Each enrollment has an independent contract. There is no family grouping, no shared billing, and no sibling allocation. This is an intentional V1 simplification.

**V1.1 target:** The family/sibling financial model must eventually be restored through governance ratification. The `student_guardians` table already provides the academic relationship that the financial model could build upon.

---

## 10. Study Contract Ownership

### What the evidence establishes:

**Historical:** The original design had a "StudyContract" as a first-class entity owned by Enrollment.

**Current V1:** `FinancialContract` is the V1 implementation. It is anchored by `enrollment_id` (NOT NULL FK). The enrollment is the authoritative owner; Finance is a consumer. The `StudyContractRequested` event is emitted by Enrollment on activation, and Finance subscribes to create the `FinancialContract`.

**ADR-035 relationship:** The term "StudyContract" maps to `FinancialContract` in V1. The enrollment anchor was preserved from the original design. The FinancialContract is Finance's shadow of the enrollment's financial obligation.

**Ownership chain (current V1):**
```
Enrollment (owns) → FinancialContract (consumed by Finance)
FinancialContract (owns) → Invoice (1:1 per contract)
Invoice (owns) → Payment (N per invoice)
```

**This is architecturally correct.** Finance does not own the enrollment or the study contract; it owns the financial facts derived from them.

---

## 11. Books ↔ Level ↔ Subject Model

### What the evidence establishes:

**ADR-044 (ratified, implementation NOT authorized):**
- BookProduct belongs to exactly ONE Level (Q5)
- Level → Curriculum → Program → Subject is the academic chain
- BookProduct → BookSourceBook is the publisher reference
- BookPackage groups BookProducts per Level

**Current implementation:** All configuration entities exist and are operational (12 API endpoints, 6 frontend screens). No pricing, no quantity, no inventory, no sale.

**Level/Subject relationship:** A book's Level and Subject are already established through the academic chain. This is NOT a governance gap.

---

## 12. Books ↔ Finance Boundary

### What the evidence establishes:

**ADR-035 explicitly states:** Finance owns monetary truth. Books own catalog/configuration/purchase-history operational truth. The two domains are completely isolated in V1.

**Finance has:** contracts, invoices, payments, refunds
**Finance does NOT have:** any reference to books, products, prices, or book sales

**Books have:** source books, products, packages, membership (items)
**Books do NOT have:** price, cost, quantity, stock, inventory, or sale

**The bridge:** Does NOT exist. Model D (books = catalog only, no Finance) is the current state. A future Finance ↔ Books bridge requires explicit governance decisions before implementation.

**Critical rule:** Books must NOT become a second financial system. Finance owns monetary truth. Books own operational/configuration truth. The bridge must connect them without duplicating ownership.

---

## 13. Payment / Allocation Model

### What the evidence establishes:

**Current V1:** One payment settles exactly one invoice. No allocation entity exists. The payment is scoped to: `invoice_id`, `amount`, `method`, `reference`, `paid_at`.

**Payment allocation:** Was rejected by ADR-035 as "island fiction." However, the original MAS design (Product Truth V4) required allocation: a single payment covering multiple children's obligations.

**V1.1 target:** Payment Allocation must eventually be restored if the family payer model is ratified. The current single-invoice payment model works for V1 (one contract per enrollment), but breaks down when one payment must cover multiple enrollments.

**The gap is intentional:** V1 deliberately chose a simpler model. V1.1 must address allocation when the family model is restored.

---

## 14. Prepaid Lesson Cycle

### What the evidence establishes:

**"Prepaid" — NOT FOUND:** The term "prepaid" does not appear in any governance or ADR document. Zero matches across the entire codebase.

**"8 lesson" / "8-lesson" — NOT FOUND:** No reference to an 8-lesson educational cycle exists. The only match was "eight lessons" in `BCMP_PROGRAM_CHECKPOINT_002.md` referring to governance lessons learned, not educational lessons.

**Product Truth V4 mentions "prepayment"** as part of the original billing model, but does not specify a cycle count or lesson-based entitlement model.

**Classification:** The prepaid lesson cycle and 8-lesson cycle are **NOT FOUND in any ratified governance document**. They may exist in prior conversation history (outside the repository) but have never been formally ratified. They are:

**OPEN — REQUIRES FORMAL RATIFICATION**

If the owner wishes to establish a prepaid lesson cycle, it requires:
1. A formal decision document specifying the cycle rules
2. A governance ratification
3. An ADR or equivalent architectural record
4. Implementation authorization

This report does NOT confirm or deny the 8-lesson cycle — it reports that no evidence exists in the repository to support it.

---

## 15. Book Purchase History

### What the evidence establishes:

**ADR-044 Q12 (ratified direction):** "Level-2 book purchase never overwrites Level-1 purchase history." This establishes the principle of historical preservation but does not specify the implementation.

**Operational Scenarios document:** Lists "book purchase history scenario (MAS L1 purchase → L2 purchase)" as preserved under Q12.

**Current implementation:** No Book Purchase History entity exists. The books domain is purely catalog/configuration.

**V1.1 target:** A Book Purchase History entity must eventually be established to preserve:
- Student
- Level
- Subject/book product
- Purchase context
- Date
- Financial reference
- Quantity (if later ratified)
- Price snapshot (if later ratified)

These fields are NOT invented — they are the minimum required by the Q12 preservation principle.

---

## 16. B1–B6 Reconciliation

### B1: Quantity per sale item

**Original proposal:** Quantity on BookPackageItem or Book Sale line item.
**Evidence:** Q-B4 is explicitly OPEN. No quantity field exists anywhere in the books domain.
**Conflict with MAS business truth:** No — the MAS model required books as part of financial obligations, which implies quantity, but no specific quantity rule was ratified.
**Final status:** OPEN — requires Board decision.
**Required clarification:** Is quantity 1-per-sale-item or variable? Does package composition imply quantity?
**V1.1 governance:** YES — required before Book Sale implementation.

### B2: Snapshot unit price

**Original proposal:** Store price at transaction time.
**Evidence:** No price field exists anywhere in books domain.
**Conflict with MAS business truth:** No — pricing was always intended but never specified.
**Final status:** OPEN — requires Board decision.
**Required clarification:** Where is the price recorded? On the BookProduct? At transaction time? Manual entry?
**V1.1 governance:** YES — required before Book Sale implementation.

### B3: Basic inventory

**Original proposal:** Stock tracking.
**Evidence:** Zero inventory/stock fields anywhere. Books domain is purely catalog.
**Conflict with MAS business truth:** No — inventory was never ratified for CURRENT PILOT.
**Final status:** OPEN — requires Board decision.
**Required clarification:** Is inventory tracking required for CURRENT PILOT? Or deferred?
**V1.1 governance:** MAYBE — depends on Board decision.

### B4: Standalone Book Sale → Finance invoice/payment

**Original proposal:** Book Sale creates its own invoice independent of enrollment.
**Evidence:** ADR-035 rejected billing accounts and payment allocations. ADR-044 STOPPED Book Sales pending decisions. Finance is enrollment-anchored (enrollment_id is mandatory FK). Invoice has no line items.
**Conflict with MAS business truth:** YES — this would disconnect Books from the family/student financial obligation model, which contradicts Product Truth V4's "required Books" as part of financial obligations.
**Final status:** REJECTED as stated. A Book Sale that is independent of enrollment contradicts the ratified business model.
**Required clarification:** If Book Sale must connect to enrollment, how does it integrate with the family payer model?
**V1.1 governance:** YES — must be reconsidered against family payer model.

### B5: Student required, enrollment optional

**Original proposal:** A sale requires a student but not necessarily an enrollment.
**Evidence:** ADR-037 establishes guardian/student as academic concepts. ADR-044 establishes books as Level-scoped (which implies enrollment context). Finance is enrollment-anchored.
**Conflict with MAS business truth:** PARTIAL — "student required" is correct, but "enrollment optional" contradicts the academic chain (books are Level-scoped, and Level implies enrollment). However, there may be edge cases (e.g., buying books before enrollment).
**Final status:** REQUIRES CLARIFICATION — student required is correct; enrollment optional needs Board decision.
**V1.1 governance:** YES — Board must decide whether books can be purchased without enrollment.

### B6: Academic context optional

**Original proposal:** Books can be sold without Level/Subject context.
**Evidence:** ADR-044 establishes that BookProduct belongs to exactly ONE Level. Level implies Program → Subject. The academic chain is already established.
**Conflict with MAS business truth:** YES — making academic context optional contradicts the ratified Q5 (BookProduct belongs to ONE Level). A book without academic context would lose its Level/Subject relationship, which is fundamental to the book model.
**Final status:** REJECTED as stated. Academic context (Level at minimum) is a required attribute of BookProduct.
**Required clarification:** The question is not whether books have academic context (they do, by design), but whether a sale can happen outside the academic chain.
**V1.1 governance:** YES — the sale context must respect the existing academic hierarchy.

---

## 17. Contradictions Found

### In the source hierarchy documents:

| Contradiction | Location | Resolution |
|---|---|---|
| DOMAIN_EVENT_CATALOG.md lists `BillingAccountCreated` etc. as Internal events | Line 139–143 | These are historical catalog entries from the island era. They are NOT implemented and should be marked SUPERSEDED or removed from the active catalog. |
| ADR-035 rejects "refund workflow" but ADR-040 implements refund recording | ADR-035 §11 vs ADR-040 | NOT a contradiction. ADR-035 rejected the island's refund workflow. ADR-040 added a minimal refund recording fact. The vocabulary "refund" was later added to the approved list. |
| Finance Certification Report (old) certifies BillingAccount/CashSession | `certification/FINANCE_CERTIFICATION_REPORT_FINAL.md` | SUPERSEDED by ADR-035. Historical document only. |

### In the business model:

| Contradiction | Evidence | Resolution |
|---|---|---|
| "Student is not the customer" vs V1 makes each enrollment independently financed | Product Truth V4 vs ADR-035 | INTENTIONAL DEFERRAL — V1 chose simpler model; V1.1 must restore family model |
| Books are Level-scoped (ADR-044) but Book Sales would need to work without enrollment | ADR-044 Q5 vs B5 proposal | B5's "enrollment optional" is rejected; books have academic context by design |

---

## 18. Open Questions

| # | Question | Governing Decision Needed |
|---|---|---|
| 1 | Does the family payer model require a new BillingAccount entity, or can it be represented differently? | Board |
| 2 | How does Payment Allocation work when one payment covers multiple enrollments? | Board + Architecture |
| 3 | Must every Book Sale create an invoice, or can it be a cash-only operational record? | Board |
| 4 | Is inventory tracking required for CURRENT PILOT? | Board |
| 5 | Can a book be purchased without an enrollment? | Board |
| 6 | Is the prepaid lesson cycle formally ratified? If so, where is the evidence? | Board — REQUIRES FORMAL RATIFICATION |
| 7 | Is the 8-lesson cycle formally ratified? If so, where is the evidence? | Board — NOT FOUND in repository |
| 8 | Should the DOMAIN_EVENT_CATALOG.md be updated to mark billing events as SUPERSEDED? | Governance |
| 9 | Should the old Finance Certification Reports be marked SUPERSEDED explicitly? | Governance |
| 10 | What is the exact scope boundary between V1 and V1.1? | Board |

---

## 19. Ratified Decisions

| ID | Decision | Source | Status |
|---|---|---|---|
| ADR-035 | Finance = AR only (3 tables) | FROZEN | ✅ RATIFIED |
| ADR-040 | Refund recording only (additive) | FROZEN | ✅ RATIFIED |
| ADR-044 Q5 | BookProduct belongs to ONE Level | RATIFIED | ✅ RATIFIED |
| ADR-044 Q12 | L2 purchase never overwrites L1 purchase history | RATIFIED | ✅ RATIFIED |
| OD-8 | No payer, no family invoice, no discount hook | FROZEN | ✅ RATIFIED (for V1) |
| E-14 | Guardian/financial-payer distinction held open | FROZEN | ✅ RATIFIED (deferred) |
| FIN-01 | V1 integration flow verified | CLOSED | ✅ VERIFIED |

---

## 20. Deferred Decisions

| ID | Decision | Source | Deferral Reason |
|---|---|---|---|
| Family payer model | Product Truth V4 | ADR-035 deferred for V1 | Requires Discovery + ADR |
| Payment Allocation | Product Truth V4 | ADR-035 rejected island | Requires Discovery + ADR |
| Pricing model | GD-8, CR-13 | Not decided | Requires Board decision |
| Book Sale finance bridge | ADR-044 | STOPPED pending decisions | Requires 6 owner decisions |
| Discounts (sibling, scholarship) | Product Truth V4 | ADR-035 deferred | Requires Board decision |
| Prepaid lesson cycle | Not found in repository | No formal evidence | REQUIRES FORMAL RATIFICATION |

---

## 21. Superseded Decisions

| ID | Decision | Superseded By | Notes |
|---|---|---|---|
| Island BillingAccount | ADR-035 | 0 production artifacts | Historical only; concept preserved as vision |
| Island PaymentAllocation | ADR-035 | 0 production artifacts | Historical only; concept preserved as vision |
| Island CashSession | ADR-035 | 0 production artifacts | Historical only |
| Island LedgerEntry | ADR-035 | 0 production artifacts | Historical only |
| Old Finance Certification | ADR-035 | New AR-only certification | Old reports still in certification/ directory |

---

## 22. V1 vs V1.1 Scope Boundary

| Aspect | V1 Scope | V1.1 Scope |
|---|---|---|
| **Finance anchor** | Enrollment (mandatory FK) | Enrollment + optional BillingAccount |
| **Contract granularity** | One contract per enrollment | One contract per obligation (may group) |
| **Payment model** | One payment → one invoice | One payment → multiple invoices (allocation) |
| **Pricing** | Manual entry | Pricing engine or rule-based |
| **Books** | Catalog/configuration only | Book Sale → financial obligation |
| **Discounts** | Manual `discount_amount` scalar | Typed discounts with rules |
| **Payer** | Not modeled | BillingAccount / Family Account |
| **Receipts** | Basic generation (ADR-045 direction) | Full receipt model with templates |
| **Overdue/ageing** | Not implemented (GD-1) | If Board decides |

---

## 23. Bounded Context Responsibility Matrix

| Context | Owns | Reads | References | Must NOT Mutate |
|---|---|---|---|---|
| **Academic / Program** | Subject, Program, Level, Curriculum, book configuration | — | — | Finance, Students, Books sale |
| **Enrollment** | Enrollment, academic relationship, StudyContractRequested event | — | FinancialContract (via enrollment_id) | Finance facts, Book purchases |
| **Group** | Operational pricing/policies (where ratified) | — | — | Finance |
| **Books** | BookSourceBook, BookProduct, BookPackage, BookPackageItem, book requirements, Book Purchase History (when ratified) | Level, Program, Subject | — | Finance (monetary truth), Payment, Invoice |
| **Finance** | BillingAccount (V1.1), FinancialContract, Invoice, Payment, PaymentAllocation (V1.1), Refund, monetary truth, balances | Enrollment, Student (for name resolution) | Enrollment (FK reference) | Enrollment, Books (catalog), Teaching, Attendance |
| **Attendance** | Attendance records, lesson consumption | — | — | Finance (must remain financially agnostic unless governance says otherwise) |
| **Workflow** | Process/authorization coordination | — | — | Domain state |

---

## 24. Traceability Impact

| Document | Action Needed | Priority |
|---|---|---|
| `DOMAIN_EVENT_CATALOG.md` | Mark `BillingAccountCreated` etc. as SUPERSEDED (lines 139–143, 151–153) | Medium |
| `certification/FINANCE_CERTIFICATION_REPORT_FINAL.md` | Add prominent SUPERSEDED banner (island-era certification) | Low |
| `PROJECT_STATUS.yaml` | No change needed (V1 status is accurate) | None |
| `HANDOFF.md` | No change needed (this reconciliation is a new entry) | None |
| `CHANGELOG.md` | Add reconciliation entry | Low |
| ADR-035 | No change needed (already FROZEN, accurate) | None |
| ADR-044 | No change needed (already RATIFIED, accurate) | None |
| `FINANCE-BOOKS-OWNER-DECISION-GATE.md` | Already HOLD; no change needed | None |

---

## 25. Future Implementation Prerequisites

Before any V1.1 Finance implementation begins, the following must be ratified:

| # | Prerequisite | Type | Blocking |
|---|---|---|---|
| 1 | Family payer model (BillingAccount concept) | Board decision | YES |
| 2 | Payment Allocation rules | Board decision + Architecture | YES |
| 3 | Pricing model (where price is stored) | Board decision | YES for Book Sales |
| 4 | Book Sale entity shape | Board decision + Architecture | YES for Book Sales |
| 5 | Finance ↔ Books bridge model | Board decision + Architecture | YES for Book Sales |
| 6 | Inventory tracking scope | Board decision | MAYBE |
| 7 | Prepaid lesson cycle formal ratification | Board decision | Only if cycle model is adopted |
| 8 | Discount model scope | Board decision | YES for discounts |

---

## 26. Final Governance Verdict

### A. Is the original MAS Finance business model sufficiently established by project evidence?

**YES.** The original MAS business model is documented in `EDUNOVA_PRODUCT_TRUTH_V4.md` (Tier T4 source hierarchy). The source hierarchy is clear: ADRs override product discussion on conflicts, but the original design is preserved as Product Vision and never deleted.

### B. Which parts are currently implemented in Finance V1?

Finance V1 implements:
- FinancialContract (enrollment-anchored AR)
- Invoice (flat, per-contract)
- Payment (per-invoice, 6 methods)
- Refund recording (ADR-040)
- Basic receipt generation (ADR-045 direction)
- F5 enrollment → contract handoff (3 surfaces)

### C. Which parts are intentionally deferred?

All family/payer/allocation concepts from the original MAS model are intentionally deferred:
- BillingAccount / Family Account
- Payment Allocation across siblings
- Pricing engine
- Book Sale finance bridge
- Discounts
- Prepaid lesson cycles

### D. Which parts conflict with current implementation?

**None.** The V1 implementation is correct for its intentionally narrow scope. The only "conflict" is that V1 does not implement the full business model — but this is by design, not by error.

### E. Does Finance V1.1 need to restore/extend the Billing Account + family payer model?

**YES — eventually.** The original MAS design requires it. But it must be restored through formal governance (Discovery + ADR), not by assumption. The current V1 AR model works for individual enrollment financing. The family model is needed when multiple children share financial obligations.

### F. Should Books financial integration be implemented now?

**NO.** The Finance + Books Owner Decision Gate already determined this: 6 NOT_DEFINED decisions block implementation. No code can proceed until the owner specifies what a "sale" is, what it costs, whether inventory matters, and how it connects to Finance.

### G. Can FIN-01 remain CLOSED?

**YES.** FIN-01 CLOSED means "technical verification of current V1 integration slice is complete." Finance V1.1 is a future business-model expansion. These are distinct gates. FIN-01 verified that the operator can complete Enrollment → Contract → Invoice → Payment. V1.1 will address the broader business model.

### H. What exact governance gate must be passed before V1.1 implementation begins?

**FIN-BTR-V1.1-GATE: BLOCKED — GOVERNANCE GAP**

The following decisions must be made by the Board before any V1.1 code is written:

1. **Family payer model:** Does the ERP require a BillingAccount entity? If so, what is its shape?
2. **Payment Allocation:** How does one payment cover multiple enrollments?
3. **Pricing model:** Where is price stored? At product level? At transaction time? Manual?
4. **Book Sale entity:** What is the minimum viable Book Sale for CURRENT PILOT?
5. **Finance ↔ Books bridge:** Must every Book Sale create an invoice?
6. **Prepaid lesson cycle:** Is this formally ratified? Where is the evidence?

**These are business decisions, not technical decisions.** They cannot be resolved by implementation.

---

## FIN-BTR-V1.1-GATE

**Status: BLOCKED — GOVERNANCE GAP**

Six owner decisions are required before V1.1 implementation can begin. The business model is sufficiently established by project evidence, but the specific V1.1 implementation decisions have not been made.

**No code changes, no schema changes, no migrations, no new entities.**

The next step is Board consultation to resolve the open governance questions.
