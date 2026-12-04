# EduNova Generic Financial & Entitlement Configuration Governance Review

**Document Type:** Governance Review — Reconciliation + Genericity Analysis
**Scope:** Multi-institution / multi-education-model Finance + Entitlement configuration
**Status:** GOVERNANCE REVIEW — REQUIRES PROJECT OWNER DECISION
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Implementation Authorization:** NOT AUTHORIZED
**Created:** 2026-09-18
**Revision:** 2.0

**This document does NOT modify source code, tests, migrations, existing governance decisions, frozen specifications, or implementation state. It is a governance reconciliation and genericity review.**

---

### ALIGNMENT STATUS REFERENCE (Added 2026-09-19, Updated 2026-09-19)

**G-DEC-1 through G-DEC-5 Resolution:**
G-DEC-1 through G-DEC-5 were previously presented in this review and in `I-004_GDEC_GENERICITY_CONFIGURATION_GOVERNANCE_PROPOSAL.md` as pending Project Owner decisions. They are now **formally RATIFIED** by `I-004_GDEC_RATIFICATION_DECISION.md` (Revision 1.0, RATIFIED).

| Decision | Selected Option | Status |
|----------|----------------|--------|
| G-DEC-1 | C — Unit type configurable per Group | [A] RATIFIED |
| G-DEC-2 | B — Unit quantity configurable per Group | [A] RATIFIED |
| G-DEC-3 | A — Financial Basis adopted as governed cross-BC concept | [A] RATIFIED |
| G-DEC-4 | B — Group owns amount + unit type + unit quantity; metadata separate | [A] RATIFIED |
| G-DEC-5 | A — Pricing effective-dated AND versioned | [A] RATIFIED |

**Scope of Ratification — What IS Resolved:**
- G-DEC-1 through G-DEC-5 are resolved as above

**Scope of Ratification — What is NOT Resolved:**
- Proportional calculation (PC-DEC-1 through PC-DEC-4) — remains unresolved
- SD-026-D / partial payment (PP-DEC-1 through PP-DEC-3) — remains deferred
- Entitlement lifecycle decisions (EL-DEC-1 through EL-DEC-4) — remains open
- Naming decisions (NM-DEC-1 through NM-DEC-3) — remains open
- I-004 sufficiency predicate (I-004-D1) — remains blocked
- PriceSnapshot implementation (BD-009, ADR-020 D6) — remains deferred

**Implementation Authorization:** The ratification does NOT authorize implementation. I-004 implementation remains NOT AUTHORIZED. Code, tests, and migrations remain unchanged.

**This status reference does not rewrite, reinterpret, or alter the original review. It is a historical/status alignment reference only.**

**Layer Classification Convention:**
Every concept in this document is classified as one of:
- **[A] RATIFIED CURRENT ARCHITECTURE** — binding, implemented, certified, or frozen
- **[B] GOVERNANCE PROPOSAL** — presented for decision, not yet ratified
- **[C] BUSINESS DIRECTION / OWNER-EXPRESSED FUTURE MODEL** — owner intent, not ratified
- **[D] OPEN / DEFERRED DECISION** — acknowledged but not yet decided
- **[H] HISTORICAL / SUPERSEDED** — was once current, now superseded by later governance

---

## 1. Executive Summary

### 1.1 Purpose

This review re-evaluates EduNova's Finance + Entitlement governance from the perspective that EduNova is a **multi-institution / multi-education-model platform**. MAS Académie is ONE tenant / institution example — not the universal template.

### 1.2 Key Correction from Revision 1

Revision 1 reconstructed the Finance baseline from ADR-035 alone, without incorporating the subsequent FIN-001 correction and FIN-002 blueprint that explicitly superseded the Invoice-based architecture. Revision 2 corrects this by establishing the full chronological governance chain.

### 1.3 Chronological Governance Chain

```
FIN-000 (Business Discovery, 2026-07-28)
    ↓ identified Invoice/StudyContract from existing implementation
ADR-035 (Finance Domain Modernization, FROZEN)
    ↓ earlier V1 architecture decision
FIN-001 (Architecture Review)
    ↓ explicit correction of Finance architecture
FIN-002 (Blueprint, frozen)
    ↓ frozen blueprint on corrected architecture
FIN-003 (Domain Layer Implementation, 2026-07-29)
    ↓ replaced legacy aggregates with BillingAccount/CashSession
FIN-005/FIN-007 (Verification/Audit, 2026-07-29)
    ↓ certified BillingAccount/CashSession as aggregates
```

### 1.4 Layer Classification Summary

| Concept | Layer | Source |
|---|---|---|
| BillingAccount (Finance Aggregate Root) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation, FIN-007 certification |
| CashSession (Finance Aggregate Root) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation, FIN-007 certification |
| Ledger (Single Source of Truth) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| PaymentRequest (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| Payment (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| PaymentAllocation (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| Refund (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| CreditTransfer (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| FinancialDiscount (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| LedgerEntry (owned by BillingAccount) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| CashMovement (owned by CashSession) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint, FIN-003 implementation |
| Receipt (generated document) | [A] RATIFIED | FIN-001 correction, FIN-002 blueprint |
| Invoice (Finance Aggregate Root) | [H] HISTORICAL / SUPERSEDED | Was V1 architecture per ADR-035; superseded by FIN-001/FIN-002 |
| FinancialContract (Finance Aggregate Root) | [H] HISTORICAL / SUPERSEDED | Was V1 architecture per ADR-035; superseded by FIN-001/FIN-002 |
| Study Contract ownership → Enrollment | [A] RATIFIED | FIN-001 correction; Finance consumes reference only |
| Group owns operational pricing | [A] RATIFIED | ADR-044 |
| Enrollment owns LessonEntitlement | [A] RATIFIED | ADR-046 |
| Enrollment owns fee → entitlement mapping | [A] RATIFIED | ADR-047 |
| SD-026-A: Group provides session-configuration input | [A] RATIFIED | ADR-047 |
| SD-026-B: No universal price→session formula | [A] RATIFIED | ADR-047 |
| SD-026-C: Payment amount does not derive session count | [A] RATIFIED | ADR-047 |
| SD-026-D: Partial payment treatment deferred | [D] DEFERRED | ADR-047 |
| I-004 Decision 0: Path B selected | [A] DECIDED | I-004 Decision 0 |
| I-004 Implementation | NOT AUTHORIZED | — |
| Proportional calculation model | [C] BUSINESS DIRECTION | Owner directive; NOT ratified |
| Financial Basis concept | [A] RATIFIED | G-DEC-3 |
| Entitlement unit type configurability | [A] RATIFIED | G-DEC-1 = C |
| Entitlement unit quantity configurability | [A] RATIFIED | G-DEC-2 = B |

### 1.5 Project Owner Business Direction (NOT Yet Ratified)

The Project Owner has articulated the following business direction:

> The fixed relationship "1750 DA = 8 lessons" is NOT a universal EduNova rule. Instead, each institution configures:

```
X monetary amount ↔ Y configured entitlement units
```

**[C] BUSINESS DIRECTION — NOT RATIFIED**

Examples:
- 1750 DA ↔ 8 lessons (MAS language)
- 1950 DA ↔ 10 lessons (MAS language, different pricing)
- 6000 DA ↔ 6 cooking sessions (cooking school)
- 3000 DA ↔ 4 tutoring sessions (tutoring center)
- 25000 DA ↔ 1 nursery period (nursery)

The **Unit Lesson Value** is:

```
Unit Value = Configured Amount / Configured Unit Quantity
```

**[C] BUSINESS DIRECTION — NOT RATIFIED**

Example: 1950 / 8 = 243.75 DA per lesson

A partial payment contributes proportionally according to the configured basis:
- 1950 DA ↔ 8 lessons
- 975 DA ↔ 4 lessons

A payment greater than one configured basis creates additional entitlement/credit:
- 3900 DA ↔ 16 lessons

Unused entitlement may carry forward according to governed carry-over rules.

**This business direction is NOT automatically ratified.** It is the input for governance decisions that the Project Owner must explicitly make.

---

## 2. Governance Source Hierarchy

### 2.1 Source Hierarchy Principle

**[A] RATIFIED:** Per EDUNOVA_PRODUCT_TRUTH_V4, the governance source hierarchy is:

```
Owner decisions (highest authority)
    ↓
Ratified governance documents
    ↓
ADRs
    ↓
Original discussion / business evidence
```

### 2.2 Chronological Governance Precedence

When an earlier artifact contradicts a later explicitly approved correction:

```
Earlier decision
    ↓
explicit correction / supersession
    ↓
frozen subsequent blueprint
    ↓
later certified implementation / governance
```

The earlier artifact is classified as:
- **[H] HISTORICAL** — if the later artifact explicitly replaces it
- **[H] SUPERSEDED** — if the later artifact explicitly overrides it
- **[H] OVERRIDDEN** — if the later artifact explicitly contradicts it

### 2.3 Application to Finance Architecture

| Artifact | Date | Classification | Relationship to Later Artifacts |
|---|---|---|---|
| FIN-000 (Business Discovery) | 2026-07-28 | [H] HISTORICAL | Identified Invoice/StudyContract from existing implementation; these were the V1 aggregates |
| ADR-035 (Finance Domain Modernization) | Earlier | [H] SUPERSEDED for aggregate structure | Defined Invoice as Finance aggregate; rejected BillingAccount/CashSession; FROZEN but later corrected |
| FIN-001 (Architecture Review) | After ADR-035 | [A] CORRECTION | Explicitly corrected Finance architecture: removed Invoice aggregate, introduced BillingAccount/CashSession |
| FIN-002 (Blueprint) | After FIN-001 | [A] FROZEN | Frozen blueprint on corrected architecture |
| FIN-003 (Domain Layer Implementation) | 2026-07-29 | [A] IMPLEMENTED | Implemented BillingAccount/CashSession, replacing legacy aggregates |
| FIN-005 (Verification) | 2026-07-29 | [A] CERTIFIED | Verified BillingAccount/CashSession as aggregates |
| FIN-007 (Audit) | 2026-07-29 | [A] CERTIFIED | Certified BillingAccount/CashSession as aggregates |

---

## 3. Chronological Finance Decision Chain

### 3.1 Phase 1: Business Discovery (FIN-000)

**Date:** 2026-07-28
**Status:** COMPLETED

FIN-000 conducted business discovery for the Finance BC. It identified **two existing aggregates from the current implementation**: Invoice (7-state lifecycle) and Study Contract (3-state lifecycle).

**Classification:** [H] HISTORICAL — These were the V1 aggregates discovered from the existing codebase. They were later superseded.

### 3.2 Phase 2: Earlier Architecture Decision (ADR-035)

**Status:** FROZEN

ADR-035 defined the Finance V1 architecture:
- Invoice as Finance aggregate root
- FinancialContract as Finance aggregate root
- Payment as Finance aggregate root
- Refund as recording-only
- Rejected BillingAccount, CashSession, PaymentRequest, PaymentAllocation, CreditTransfer, FinancialDiscount, LedgerEntry, General Ledger

**Classification:** [H] SUPERSEDED for aggregate structure — ADR-035's aggregate structure was explicitly corrected by FIN-001 and frozen in FIN-002.

**Note on "FROZEN":** ADR-035 is marked FROZEN, meaning it was a binding decision at the time. However, FROZEN does not mean immune from later correction. The FIN-001 correction and FIN-002 frozen blueprint explicitly superseded ADR-035's aggregate structure. ADR-035's other principles (Finance owns monetary truth, AR-only scope, single-writer principle) remain valid.

### 3.3 Phase 3: Explicit Correction (FIN-001)

**Status:** [A] CORRECTION

FIN-001 explicitly corrected the Finance architecture:

- Study Contract ownership removed from Finance; Enrollment owns it
- Invoice Aggregate removed
- BillingAccount becomes Finance Aggregate Root
- CashSession becomes Finance Aggregate Root
- Ledger becomes Single Source of Truth
- BillingAccount does not store current_balance, outstanding_balance, or available_credit
- Receipt is a generated document, not an Aggregate
- PaymentRequest replaces Invoice as the financial request concept
- PaymentAllocation is part of the Finance model
- FinancialDiscount is part of the Finance model
- CreditTransfer is part of the Finance model
- LedgerEntry is part of the Finance model

### 3.4 Phase 4: Frozen Blueprint (FIN-002)

**Status:** [A] FROZEN

FIN-002 froze the corrected architecture as the Finance blueprint. It explicitly defines:

- BillingAccount Aggregate Root
- CashSession Aggregate Root
- PaymentRequest
- Payment
- PaymentAllocation
- Refund
- CreditTransfer
- FinancialDiscount
- LedgerEntry
- CashMovement
- Receipt as generated document
- Ledger as SSoT

### 3.5 Phase 5: Implementation (FIN-003)

**Date:** 2026-07-29
**Status:** COMPLETED

FIN-003 implemented the FIN-002 blueprint:

> "Replaced legacy FIN-000 aggregates (Invoice, StudyContract) with a fully blueprint-compliant Finance domain layer."

- 2 aggregate roots: BillingAccount, CashSession
- 9 entities: BillingContact, PaymentRequestLineItem, FinancialDiscount, PaymentAllocation, Payment, Refund, CreditTransfer, LedgerEntry, CashMovement
- 31 domain events
- 47 invariants enforced
- 5 state machines

**Classification:** [A] IMPLEMENTED — The corrected architecture is implemented in the domain layer.

### 3.6 Phase 6: Certification (FIN-005, FIN-007)

**Date:** 2026-07-29
**Status:** CERTIFIED

FIN-005 verified and FIN-007 certified the Finance BC:

- BillingAccount: 3-state lifecycle, 16 public methods, Ledger SSoT, all invariants enforced
- CashSession: 6-state lifecycle, 7 public methods, all invariants enforced
- 38/38 business rules implemented
- 46/47 active invariants enforced and tested
- 210 passing tests

**Classification:** [A] CERTIFIED — The corrected architecture is certified.

### 3.7 ADR-035's Current Status

ADR-035 remains FROZEN as a historical document. Its contributions that remain valid:

| ADR-035 Principle | Still Valid? | Reason |
|---|---|---|
| Finance owns monetary truth | YES | Preserved in FIN-001/FIN-002 |
| Finance is AR-only (not accounting) | YES | Preserved in FIN-001/FIN-002 |
| Single-writer principle | YES | Preserved in FIN-001/FIN-002 |
| Invoice as aggregate root | NO | Superseded by BillingAccount (FIN-001/FIN-002) |
| FinancialContract as aggregate root | NO | Superseded; Study Contract ownership belongs to Enrollment |
| Payment as aggregate root | NO | Superseded; Payment is now owned by BillingAccount |
| Rejection of BillingAccount | NO | Superseded by FIN-001/FIN-002 |
| Rejection of CashSession | NO | Superseded by FIN-001/FIN-002 |
| Rejection of Ledger | NO | Superseded by FIN-001/FIN-002 |

---

## 4. Correct Current Finance Baseline

### 4.1 Aggregate Roots [A]

The current Finance bounded context has exactly **two aggregate roots**:

| Aggregate Root | Lifecycle | Status |
|---|---|---|
| **BillingAccount** | 3-state (ACTIVE / INACTIVE / CLOSED) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| **CashSession** | 6-state (OPEN / RECEIVING_PAYMENTS / CLOSED / AUDITED / NEEDS_INVESTIGATION / RECONCILED) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |

### 4.2 BillingAccount Ownership [A]

BillingAccount owns:

| Owned Concept | Type | Status |
|---|---|---|
| PaymentRequest | Entity (7-state lifecycle) | [A] RATIFIED |
| Payment | Entity | [A] RATIFIED |
| PaymentAllocation | Entity | [A] RATIFIED |
| Refund | Entity | [A] RATIFIED |
| CreditTransfer | Entity | [A] RATIFIED |
| FinancialDiscount | Entity | [A] RATIFIED |
| LedgerEntry | Entity | [A] RATIFIED |
| BillingContact | Entity (where applicable) | [A] RATIFIED |

### 4.3 CashSession Ownership [A]

CashSession owns:

| Owned Concept | Type | Status |
|---|---|---|
| CashMovement | Entity | [A] RATIFIED |
| Opening state | State | [A] RATIFIED |
| Closing state | State | [A] RATIFIED |
| Variance/Reconciliation state | State | [A] RATIFIED |

### 4.4 Ledger [A]

**[A] RATIFIED:** Ledger is the Single Source of Truth.

- Balances are **derived** from ledger entries
- BillingAccount MUST NOT store: current_balance, outstanding_balance, available_credit
- `get_derived_balance()`, `get_derived_outstanding()`, `get_derived_credit()` all derive from `ledger_entries`

### 4.5 Receipt [A]

**[A] RATIFIED:** Receipt is a generated financial document.

- Not an Aggregate Root
- No independent lifecycle
- No independent identity

### 4.6 Study Contract Ownership [A]

**[A] RATIFIED (FIN-001 correction):** Study Contract ownership belongs to Enrollment.

- Finance consumes StudyContractId/reference only
- Finance does NOT own academic Study Contract lifecycle
- Finance reads the enrollment anchor but never writes to enrollments
- Enrollment never writes to Finance aggregates

### 4.7 What Finance Owns [A]

| Concept | Owner | Status |
|---|---|---|
| BillingAccount (aggregate root) | Finance | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| CashSession (aggregate root) | Finance | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| PaymentRequest | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Payment | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| PaymentAllocation | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Refund | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| CreditTransfer | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| FinancialDiscount | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| LedgerEntry | Finance (owned by BillingAccount) | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Ledger (SSoT) | Finance | [A] RATIFIED, IMPLEMENTED, CERTIFIED |
| Monetary truth (AR amounts, derived balances) | Finance | [A] RATIFIED |

### 4.8 What Finance Does NOT Own [A]

| Concept | Owner | Status |
|---|---|---|
| Enrollment | Enrollment | [A] RATIFIED |
| Study Contract | Enrollment | [A] RATIFIED (FIN-001) |
| Attendance | Attendance | [A] RATIFIED |
| Academic configuration | Program / Subject | [A] RATIFIED |
| Book catalog | Books | [A] RATIFIED |
| Entitlement (LessonEntitlement) | Enrollment | [A] RATIFIED (ADR-046) |
| Pricing configuration | Group | [A] RATIFIED (ADR-044) |

### 4.9 What Finance Understands [A]

Finance understands:
- Monetary amounts (on PaymentRequest, Payment, etc.)
- Payment methods and references
- Payment allocation across obligations
- Financial discounts
- Refunds
- Credit transfers
- Ledger entries (immutable audit trail)
- Derived balances (from ledger)
- Cash movements and sessions

Finance does NOT understand:
- What the monetary amount pays FOR (lessons? sessions? modules? periods?)
- How many entitlement units the amount covers
- What happens after payment (entitlement creation, attendance consumption)
- The relationship between money and educational units
- The semantic meaning of entitlement units

---

## 5. Superseded Historical Architecture

### 5.1 What Was Superseded

The following were part of the V1 architecture (ADR-035 era) and have been superseded by FIN-001/FIN-002:

| Historical Concept | Superseded By | Classification |
|---|---|---|
| Invoice (Finance Aggregate Root) | BillingAccount + PaymentRequest | [H] SUPERSEDED |
| FinancialContract (Finance Aggregate Root) | BillingAccount (Study Contract ownership → Enrollment) | [H] SUPERSEDED |
| Payment (Finance Aggregate Root) | Payment (owned by BillingAccount) | [H] SUPERSEDED as aggregate root; Payment entity preserved as child of BillingAccount |
| `invoices.balance` column | Ledger-derived balances | [H] SUPERSEDED |
| Invoice lifecycle (PENDING → PARTIALLY_PAID → PAID / CANCELLED) | PaymentRequest lifecycle (7 states) | [H] SUPERSEDED |

### 5.2 Historical Terminology

Documents that use the following terms in the context of current Finance architecture are using **historical/superseded terminology**:

| Term | Current Equivalent | Context |
|---|---|---|
| "Invoice" (as aggregate) | PaymentRequest (owned by BillingAccount) | Historical when used as current aggregate |
| "FinancialContract" (as aggregate) | BillingAccount (with Enrollment-owned Study Contract reference) | Historical when used as current aggregate |
| "Invoice lifecycle" | PaymentRequest lifecycle | Historical |
| "invoices.balance" | Ledger-derived balance | Historical |
| "Invoice PENDING/PARTIALLY_PAID/PAID" | PaymentRequest DRAFT/SENT/PARTIALLY_PAID/PAID/OVERDUE/CANCELLED/REFUNDED | Historical |

### 5.3 Documents Using Historical Terminology

The following governance documents use historical Finance terminology and should be read with this understanding:

| Document | Historical Usage | Correct Reading |
|---|---|---|
| STUDY_DUES_BUSINESS_TRUTH.md | References Invoice, FinancialContract | Read as V1 historical context |
| STUDY_DUES_ARCHITECTURE_REVIEW.md | References Invoice, FinancialContract | Read as V1 historical context |
| FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md | Lists Invoice, FinancialContract as current; BillingAccount as "NOT IMPLEMENTED" | Read as V1 reconciliation; V1.1 scope acknowledges but the implementation followed FIN-002 blueprint |
| ADR-035 | Defines Invoice/FinancialContract as aggregates | [H] SUPERSEDED for aggregate structure |

---

## 6. Genericity Analysis

### 6.1 Finance Core [A]

Finance Core includes monetary truth and financial operations.

| Finance Core Concept | Generic? | Layer |
|---|---|---|
| BillingAccount (aggregate root) | YES | Finance Core |
| CashSession (aggregate root) | YES | Finance Core |
| PaymentRequest | YES | Finance Core |
| Payment | YES | Finance Core |
| PaymentAllocation | YES | Finance Core |
| Refund | YES | Finance Core |
| CreditTransfer | YES | Finance Core |
| FinancialDiscount | YES | Finance Core |
| LedgerEntry | YES | Finance Core |
| Ledger (SSoT) | YES | Finance Core |
| Derived balances | YES | Finance Core |
| Receipt (generated) | YES | Finance Core |

**Finance Core is already generic.** It operates on monetary amounts without knowledge of what those amounts pay for.

### 6.2 Finance MUST NOT Understand [A]

Finance MUST NOT understand the semantic meaning of:
- lesson
- session
- module
- class
- period

Finance only records monetary facts. The relationship between money and educational units is governed by other bounded contexts.

### 6.3 MAS-Specific Leakage Into Governance Documents

| Document | Leakage | Impact |
|---|---|---|
| STUDY_DUES_BUSINESS_TRUTH | "1750 DA per subject", "8 lessons per subject" as SD-001/SD-002 | Other institutions cannot use these as rules |
| STUDY_DUES_BUSINESS_TRUTH | "Study Fee / Study Dues" terminology | Assumes a tuition-fee model |
| STUDY_DUES_BUSINESS_TRUTH | "Monthly fee" references | Assumes monthly billing |
| ADR-046 | "Lesson Entitlement" entity name | Assumes lessons are the unit |
| ADR-047 | "Fee → Lesson Entitlement Mapping" | Assumes lessons are the output |
| I-004 | "LessonEntitlement" entity name | Assumes lessons are the unit |

### 6.4 Classification of Historical MAS Values

| Value | Classification | Status |
|---|---|---|
| 1750 DA per subject | [C] MAS-specific business example | NOT a universal Finance invariant |
| 8 lessons per subject | [C] MAS-specific business example | NOT a universal Entitlement invariant |
| 1950 DA per subject | [C] MAS-specific business example | NOT a universal Finance invariant |
| Monthly billing cycle | [C] MAS-specific configuration | NOT a universal billing invariant |
| "Study Fee" / "Study Dues" | [C] MAS-specific terminology | NOT a universal naming convention |

---

## 7. Pricing Configuration Boundary

### 7.1 Current State [A]

Group is designated as the owner of operational pricing (ADR-044, BR-FIN-035). However:
- No group price field exists in the codebase (ADR-030 R-7, ADR-035 §R-7)
- No GroupPriceSet event exists
- Contract amounts are entered manually by the operator
- PriceSnapshot is deferred (BD-009, ADR-020 D6)

**[A] RATIFIED DESIGN, NOT IMPLEMENTED**

### 7.2 Pricing Configuration Sub-Layer [A/D — MIXED]

Pricing configuration sits between Finance Core and Entitlement:

| Aspect | Question | Status |
|---|---|---|
| What is the price? | Monetary amount for an offering | Group-owned pricing configuration [A] RATIFIED (G-DEC-4) — not yet implemented in V1 |
| What does the price cover? | Unit type and unit quantity | Unit type: Group-configurable [A] RATIFIED (G-DEC-1); Unit quantity: Group-configurable [A] RATIFIED (G-DEC-2) — not yet implemented |
| When does the price apply? | Effective date range | [A] RATIFIED — pricing is effective-dated (G-DEC-5) — implementation deferred |
| Who sets the price? | Group (ADR-044 ratified) | [A] RATIFIED |
| How is the price stored? | Group field / PriceSnapshot / Manual | [D] OPEN — PriceSnapshot remains deferred |

### 7.3 Multi-Institution Pricing Examples [C — ILLUSTRATIVE]

| Institution | Unit Type | Financial Basis | Billing Period |
|---|---|---|---|
| MAS Language | lesson | 1750 DA ↔ 8 lessons | Monthly |
| Tutoring Center | session | 3000 DA ↔ 4 sessions | Flexible |
| Nursery | period | 25000 DA ↔ 1 period | Monthly |
| Professional Training | module | 50000 DA ↔ 12 modules | Per-course |
| Cooking School | class | 8000 DA ↔ 4 classes | Per-course |

**[C] ILLUSTRATIVE — NOT RATIFIED**

---

## 8. Financial Basis Analysis

### 8.1 Definition [A — RATIFIED GOVERNED CONCEPT]

The **Financial Basis** is the governed cross-BC relationship between a monetary amount and an entitlement quantity for a specific institution/offering/period.

**[A] RATIFIED — Financial Basis is adopted as a governed cross-BC concept (G-DEC-3).**

**Ownership boundaries (ratified):**
- Finance owns monetary facts (amount paid, payment recorded)
- Group provides/configures pricing inputs (amount, unit type, unit quantity)
- Enrollment owns entitlement semantics/mapping
- Cross-BC integration governs transfer of facts between Finance and Enrollment

### 8.2 Financial Basis Decomposition [D]

The Financial Basis decomposes into sub-concepts with potentially different owners:

| Sub-Concept | Possible Owner | Current Source | Layer |
|---|---|---|---|
| **Pricing configuration** (amount ↔ unit type, unit quantity) | Group (ADR-044) or Pricing Config | ADR-044 | Pricing Config |
| **Financial fact** (payment recorded, amount paid) | Finance (BillingAccount) | FIN-001/FIN-002 | Finance Core |
| **Entitlement basis** (unit type, unit quantity, enrollment reference) | Enrollment (ADR-046) | ADR-046 | Entitlement |
| **Mapping rule** (how financial facts translate to entitlement) | Enrollment (ADR-047) | ADR-047 | Entitlement |
| **Cross-BC reference/contract** (how Finance facts reach Enrollment) | Governed by Integration Contract | Integration Contract Governance | Cross-BC |

### 8.3 Financial Basis Ownership [A — RATIFIED BOUNDARIES]

Financial Basis is a governed cross-BC concept. Ownership is distributed across boundaries:

| Sub-Concept | Owner | Source | Status |
|---|---|---|---|
| **Pricing configuration** (amount, unit type, unit quantity) | Group | ADR-044, G-DEC-4 | [A] RATIFIED |
| **Financial fact** (payment recorded, amount paid) | Finance (BillingAccount) | FIN-001/FIN-002 | [A] RATIFIED |
| **Entitlement basis** (unit type, unit quantity, enrollment reference) | Enrollment | ADR-046, G-DEC-1/2 | [A] RATIFIED |
| **Mapping rule** (how financial facts translate to entitlement) | Enrollment | ADR-047 | [A] RATIFIED |
| **Cross-BC reference/contract** (how Finance facts reach Enrollment) | Governed by Integration Contract | Integration Contract Governance | [A] RATIFIED |

**[A] RATIFIED — Financial Basis ownership boundaries are established. Detailed downstream governance/implementation remains incomplete where applicable.**

---

## 9. Entitlement Boundary

### 9.1 Current State [A]

The entitlement is named "LessonEntitlement" (ADR-046, I-004) and is scoped to "subject enrollment" (SD-013, SD-014).

**[A] RATIFIED:**
- Enrollment owns LessonEntitlement (ADR-046)
- Group provides session-configuration input (SD-026-A)
- No universal price→session formula (SD-026-B)
- Payment amount does not derive session count (SD-026-C)
- 1750 DA = 8 lessons is example, not rule (ADR-047 R-5)

### 9.2 Entitlement Unit Type [A/D — MIXED]

| Question | Options | Status |
|---|---|---|
| Is "entitlement unit type" a configurable concept? | YES — configurable per Group | [A] RATIFIED (G-DEC-1 = C) |
| Is "entitlement unit quantity" a configurable concept? | YES — configurable per Group | [A] RATIFIED (G-DEC-2 = B) |
| Should "LessonEntitlement" be renamed? | Keep / Rename | [D] OPEN — NM-DEC-1 remains OPEN |
| Is entitlement anchored per enrollment or per subject enrollment? | Per enrollment / Per subject enrollment / Configurable | [D] OPEN — not decided by G-DEC-1..5 |

**Ownership preserved:**
- LessonEntitlement ownership → Enrollment [A] RATIFIED (ADR-046)
- LessonEntitlement naming → [D] OPEN (NM-DEC-1)

**This review does NOT rename entities or introduce new implementations.**

### 9.3 Unit Type Examples [C — ILLUSTRATIVE]

| Institution | Unit Type | Meaning |
|---|---|---|
| MAS Language | lesson | A scheduled class session |
| Tutoring Center | session | A one-on-one or small-group session |
| Nursery | period | A care period |
| Professional Training | module | A training module |
| Cooking School | class | A hands-on cooking class |

**[C] ILLUSTRATIVE — unit type configurability IS ratified (G-DEC-1 = C); specific unit types above are examples, not hard-coded values**

---

## 10. Proportional Calculation Conflict

### 10.1 Current Ratified Principle [A]

**SD-026-C (APPROVED, RATIFIED):** "Payment amount confirms the financial basis; it does NOT derive session count."

**ADR-047 R-4 (RATIFIED):** "Payment confirms basis, does not derive count."

### 10.2 Project Owner's Proportional Model [C — NOT RATIFIED]

```
Unit Value = Configured Amount / Configured Unit Quantity
Contribution Units = Financial Contribution / Unit Value
```

**[C] BUSINESS DIRECTION / GOVERNANCE CANDIDATE — NOT RATIFIED**

### 10.3 The Exact Governance Conflict

The proportional model derives entitlement quantity from payment amount:
```
Contribution Units = Financial Contribution / Unit Value
```

SD-026-C explicitly states: "Payment amount does NOT derive session count."

**These two statements are in direct tension.**

| Statement | Source | Status |
|---|---|---|
| "Payment amount does NOT derive session count" | SD-026-C | [A] RATIFIED |
| "Contribution Units = Financial Contribution / Unit Value" | Owner direction | [C] NOT RATIFIED |

**Resolution requires explicit governance.** This review does NOT:
- Decide whether they are compatible
- Reinterpret SD-026-C
- Select a resolution path

### 10.4 Proportional Calculation Governance Decisions [D]

| # | Decision | Status |
|---|---|---|
| PC-DEC-1 | Is proportional calculation the governed model? | [D] OPEN |
| PC-DEC-2 | Is proportional calculation compatible with SD-026-C? | [D] OPEN (governance conflict) |
| PC-DEC-3 | How are fractional units handled? | [D] OPEN |
| PC-DEC-4 | What is the minimum payment threshold? | [D] OPEN |

---

## 11. Partial Payment

### 11.1 Current Governance State

- SD-026-D: Partial payment treatment is DEFERRED [D]
- I-004 Decision 0: PATH B selected — resolve SD-026-D first [A]
- Three models presented: A (NOT sufficient), B (conditionally sufficient), C (financial fact) [B]
- Proportional calculation is NOT ratified [C]

### 11.2 Partial Payment Under Current Architecture [A]

| Scenario | Payment | Finance Records | Entitlement Created |
|---|---|---|---|
| Full payment | Full amount | PaymentRequest: PAID | Determined by Group config (SD-026-A) |
| Partial payment | Less than full | PaymentRequest: PARTIALLY_PAID | [D] DEFERRED (SD-026-D) |
| Overpayment | More than full | V1: REJECTED | [D] DEFERRED |

### 11.3 Partial Payment Governance Questions [D]

| # | Question | Status |
|---|---|---|
| PP-1 | Does partial payment create any entitlement? | [D] OPEN (SD-026-D) |
| PP-2 | If yes, is the entitlement proportional? | [D] OPEN (requires PC-DEC-1) |
| PP-3 | Is proportional compatible with SD-026-C? | [D] OPEN (governance conflict) |
| PP-4 | Are fractional units allowed? | [D] OPEN |
| PP-5 | Is there a minimum payment threshold? | [D] OPEN |

---

## 12. Multiple Payments

### 12.1 Current State [A]

Multiple payment handling is governed by:
- PaymentRequest tracks balance [A]
- PARTIALLY_PAID state exists [A]
- PaymentAllocation supports distributing payments [A]

### 12.2 Governance Questions [D]

| # | Question | Status |
|---|---|---|
| MP-1 | Does each payment independently contribute to entitlement? | [D] OPEN |
| MP-2 | Does cumulative payment determine total entitlement? | [D] OPEN |
| MP-3 | Is entitlement created per-payment or per-cumulative-basis? | [D] OPEN |
| MP-4 | Can entitlement exceed the configured unit quantity? | [D] OPEN |

---

## 13. Prepayment

### 13.1 Current State [A]

- SD-009: Prepayment is ALLOWED [A]
- SD-019: Prepayment creates entitlement [A]
- SD-020: Prepayment may cover multiple periods [A]
- SD-026-D: Multi-period prepayment quantity is DEFERRED [D]

### 13.2 Governance Questions [D]

| # | Question | Status |
|---|---|---|
| PRE-1 | Does prepayment use proportional calculation? | [D] OPEN |
| PRE-2 | How is multi-period prepayment entitlement calculated? | [D] OPEN (SD-026-D) |
| PRE-3 | Is prepayment allocation across offerings governed? | [D] OPEN |

---

## 14. Overpayment

### 14.1 Current State [A]

V1 REJECTS overpayment (Finance Deep Product Audit).

### 14.2 Owner's Vision [C — NOT RATIFIED]

> "A payment greater than one configured basis may create additional entitlement/credit."

**[C] BUSINESS DIRECTION — NOT RATIFIED**

### 14.3 Governance Questions [D]

| # | Question | Status |
|---|---|---|
| OP-1 | Is overpayment allowed beyond V1? | [D] OPEN |
| OP-2 | If allowed, does overpayment create proportionally more entitlement? | [D] OPEN |
| OP-3 | Is residual credit tracked? | [D] OPEN |
| OP-4 | Does excess credit carry forward? | [D] OPEN |

---

## 15. Carry-Over

### 15.1 Current State [A]

- SD-022: Unused entitlement carries over [A]
- SD-023: Carry-over across periods [A]
- GD-1: Billing cadence / period mechanics [D] UNRESOLVED
- Carry-over limits/mechanics: [D] OPEN (ADR-047 ND-8)

### 15.2 Carry-Over Under Multi-Institution [C — ILLUSTRATIVE]

| Institution | Unit Type | Carry-Over Meaning |
|---|---|---|
| MAS Language | lesson | Unused lessons carry to next month |
| Tutoring Center | session | Unused sessions carry to next period |
| Nursery | period | Period does NOT carry (atomic) |
| Professional Training | module | Unused modules carry to next phase |
| Short Course | session | Course is fixed; no carry-over |

**[C] ILLUSTRATIVE — NOT RATIFIED**

### 15.3 Governance Questions [D]

| # | Question | Status |
|---|---|---|
| CO-1 | Is carry-over governed per institution or universally? | [D] OPEN |
| CO-2 | Is carry-over governed per unit type? | [D] OPEN |
| CO-3 | Is there a maximum carry-over limit? | [D] OPEN |
| CO-4 | Does carry-over expire? | [D] OPEN |

---

## 16. Price Changes / Effective Dating

### 16.1 Current State [A]

- BD-009: Price changes are not retroactive [A]
- ADR-020 D6: PriceSnapshot deferred [D]
- Group owns operational pricing (ADR-044) [A]

### 16.2 Governance Questions [D]

| # | Question | Status |
|---|---|---|
| PC-CHANGE-1 | Are existing entitlements affected by price changes? | [D] OPEN |
| PC-CHANGE-2 | Is PriceSnapshot needed for entitlement traceability? | [D] OPEN |
| PC-CHANGE-3 | Are entitlements tied to the configuration under which they were created? | [D] OPEN |

---

## 17. Multi-Institution Scenarios

### 17.1 Scenario 1: MAS Language School [C — ILLUSTRATIVE]

| Aspect | Configuration |
|---|---|
| Institution type | Language school |
| Unit type | lesson |
| Financial basis | 1750 DA ↔ 8 lessons |
| Billing period | Monthly |
| Entitlement anchoring | Per subject enrollment |
| Carry-over | Yes |
| Partial payment | [D] OPEN (SD-026-D) |

### 17.2 Scenario 2: Cooking Course [C — ILLUSTRATIVE]

| Aspect | Configuration |
|---|---|
| Institution type | Cooking school |
| Unit type | class |
| Financial basis | 8000 DA ↔ 4 classes |
| Billing period | Per-course |
| Carry-over | No |

### 17.3 Scenario 3: Tutoring Center [C — ILLUSTRATIVE]

| Aspect | Configuration |
|---|---|
| Institution type | Tutoring center |
| Unit type | session |
| Financial basis | 3000 DA ↔ 4 sessions |
| Billing period | Flexible |
| Carry-over | Yes |

### 17.4 Scenario 4: Nursery [C — ILLUSTRATIVE]

| Aspect | Configuration |
|---|---|
| Institution type | Nursery |
| Unit type | period |
| Financial basis | 25000 DA ↔ 1 period |
| Billing period | Monthly |
| Carry-over | No |

### 17.5 Scenario 5: Professional Training [C — ILLUSTRATIVE]

| Aspect | Configuration |
|---|---|
| Institution type | Professional training |
| Unit type | module |
| Financial basis | 50000 DA ↔ 12 modules |
| Billing period | Per-course |
| Carry-over | Yes |

### 17.6 What Remains in Finance Core (All Scenarios) [A]

| Finance Core Concept | Unchanged | Status |
|---|---|---|
| Payment recording (via BillingAccount) | YES | [A] RATIFIED |
| PaymentRequest lifecycle | YES | [A] RATIFIED |
| PaymentAllocation | YES | [A] RATIFIED |
| Ledger (SSoT) | YES | [A] RATIFIED |
| Derived balances | YES | [A] RATIFIED |
| Refund recording | YES | [A] RATIFIED |
| CreditTransfer | YES | [A] RATIFIED |
| CashSession | YES | [A] RATIFIED |

**Finance Core is already generic.** The gaps are in Pricing Configuration and Entitlement unit type abstraction.

---

## 18. BC Ownership Matrix

| Concept | Owner | Source | Layer | Generic? |
|---|---|---|---|---|
| BillingAccount | Finance | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| CashSession | Finance | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| PaymentRequest | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| Payment | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| PaymentAllocation | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| Refund | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| CreditTransfer | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| FinancialDiscount | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| LedgerEntry | Finance (BillingAccount) | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| Ledger (SSoT) | Finance | FIN-001/FIN-002/FIN-003 [A] | Finance Core | YES |
| Monetary truth | Finance | FIN-001/FIN-002 [A] | Finance Core | YES |
| Study Contract ownership | Enrollment | FIN-001 [A] | Cross-BC | YES |
| Pricing configuration | Group | ADR-044 [A] | Pricing Config | YES (design) |
| Entitlement unit type (configuration) | Group | G-DEC-1 [A] / ADR-044 [A] | Pricing Config | RATIFIED — configurable per Group |
| Entitlement unit quantity (configuration) | Group | G-DEC-2 [A] / ADR-044 [A] | Pricing Config | RATIFIED — configurable per Group |
| Entitlement ownership (LessonEntitlement) | Enrollment | ADR-046 [A] | Entitlement | YES |
| LessonEntitlement naming | — | [D] OPEN | Entitlement | NM-DEC-1 remains OPEN |
| Entitlement lifecycle | Enrollment | ADR-046 [A] | Entitlement | YES |
| Sufficiency predicate | Enrollment | ADR-047 [A] | Entitlement | YES |
| Attendance | Attendance | ADR-032 [A] | Attendance | YES |
| Session configuration | Group | ADR-044 [A] | Academic Config | YES |
| Student | Student | ADR-037 [A] | People | YES |
| Enrollment | Enrollment | ADR-029 [A] | Enrollment | YES |
| Program / Level / Subject | Program / Subject | ADR-001, ADR-036 [A] | Academic Config | YES |

---

## 19. Finance vs Enrollment Responsibility

| Responsibility | Finance | Enrollment | Status |
|---|---|---|---|
| Record payment | AUTHORITATIVE (via BillingAccount) | — | [A] RATIFIED |
| PaymentRequest lifecycle | AUTHORITATIVE | — | [A] RATIFIED |
| PaymentAllocation | AUTHORITATIVE | — | [A] RATIFIED |
| Ledger (SSoT) | AUTHORITATIVE | — | [A] RATIFIED |
| Derived balances | AUTHORITATIVE (derived from Ledger) | — | [A] RATIFIED |
| Study Contract ownership | CONSUMES reference | AUTHORITATIVE | [A] RATIFIED (FIN-001) |
| Pricing configuration | READS (consumes) | — | [A] RATIFIED (ADR-044) |
| Entitlement unit type configuration | DOES NOT OWN / DOES NOT INTERPRET | CONFIGURES (Group); APPLIES (Enrollment) | [A] RATIFIED — G-DEC-1 |
| Entitlement creation | SUPPLIES financial fact | AUTHORITATIVE | [A] RATIFIED (ADR-046) |
| Entitlement lifecycle | — | AUTHORITATIVE | [A] RATIFIED (ADR-046) |
| Entitlement consumption | — | AUTHORITATIVE | [A] RATIFIED (ADR-046) |
| Carry-over | — | AUTHORITATIVE | [A] RATIFIED (ADR-046) |
| Sufficiency determination | SUPPLIES facts | AUTHORITATIVE | [A] RATIFIED (ADR-047) |
| Proportional calculation | — | NOT YET DECIDED | [D] OPEN |
| Unit type meaning | DOES NOT UNDERSTAND | UNDERSTANDS | [A] RATIFIED — Enrollment owns entitlement semantics |

---

## 20. SD-026 Impact

### 20.1 SD-026 Decisions Already Ratified [A]

| Decision | Status | Multi-Institution Impact |
|---|---|---|
| SD-026-A: Group provides session-configuration input | [A] APPROVED | PRESERVED — "session" could become "unit type" (governance question) |
| SD-026-B: No universal price→session formula | [A] APPROVED | PRESERVED — generic model also has no universal formula |
| SD-026-C: Payment amount does not derive lesson count | [A] APPROVED | PRESERVED WITHOUT REINTERPRETATION — proportional model is in tension |
| SD-026-D: Partial payment deferred | [D] DEFERRED | UNCHANGED |

### 20.2 SD-026-C Preservation [A]

**This review preserves SD-026-C exactly as ratified:**

"Payment amount confirms the financial basis; it does NOT derive session count."

**This review does NOT reinterpret SD-026-C.** The tension with the proportional model is identified as a governance conflict (Section 10.3) requiring explicit Project Owner resolution.

---

## 21. ADR-047 Impact

### 21.1 ADR-047 Decisions Already Ratified [A]

| Decision | Status | Multi-Institution Impact |
|---|---|---|
| R-1: Entitlement count from Group config | [A] RATIFIED | PRESERVED |
| R-2: Enrollment owns rule; Group provides inputs; Finance provides facts | [A] RATIFIED | PRESERVED |
| R-3: No universal formula | [A] RATIFIED | PRESERVED |
| R-4: Payment confirms basis, does not derive count | [A] RATIFIED | PRESERVED WITHOUT REINTERPRETATION |
| R-5: 1750 DA = 8 lessons is example, not rule | [A] RATIFIED | PRESERVED — generic model treats amounts as configurable |
| R-6: Entitlement count may vary by Group config and period | [A] RATIFIED | PRESERVED |
| R-7: Group change transfers entitlement as-is | [A] RATIFIED | PRESERVED |
| R-8: Subject change transfers applicable entitlement | [A] RATIFIED | PRESERVED |
| R-9: Carry-over is separate from creation | [A] RATIFIED | PRESERVED |
| R-10: Standard paid entitlement requires authoritative financial basis | [A] RATIFIED | PRESERVED |

### 21.2 ADR-047 Does NOT Require Revision [A]

Any proportional mapping is a future governance decision and does NOT modify ADR-047.

---

## 22. I-004 Impact

### 22.1 I-004 Current State [A]

| Aspect | Status |
|---|---|
| Path B selected | [A] UNCHANGED |
| SD-026-D remains unresolved | [D] UNCHANGED |
| Sufficiency predicate blocked | [D] UNCHANGED |
| I-004 implementation NOT AUTHORIZED | NOT AUTHORIZED — UNCHANGED |
| PaymentRecorded → Enrollment integration | [A] UNCHANGED |
| LessonEntitlement entity | [A] UNCHANGED |

### 22.2 Proportional Model Does NOT Resolve I-004 [C — NOT RATIFIED]

**This review does NOT state that proportional calculation resolves SD-026-D or I-004.**

The proportional model is a candidate governance model only. If ratified, it would be one input to the SD-026-D decision. It does not bypass the SD-026-D process.

---

## 23. Existing Ratified Decisions

| Decision | Source | Layer | Status |
|---|---|---|---|
| Finance owns monetary truth (AR only) | ADR-035 [A] | Finance Core | PRESERVED |
| BillingAccount is Finance aggregate root | FIN-001/FIN-002/FIN-003 [A] | Finance Core | CURRENT |
| CashSession is Finance aggregate root | FIN-001/FIN-002/FIN-003 [A] | Finance Core | CURRENT |
| Ledger is SSoT | FIN-001/FIN-002/FIN-003 [A] | Finance Core | CURRENT |
| Study Contract ownership belongs to Enrollment | FIN-001 [A] | Cross-BC | CURRENT |
| Enrollment owns LessonEntitlement | ADR-046 [A] | Entitlement | PRESERVED |
| Enrollment applies fee → entitlement mapping | ADR-047 [A] | Entitlement | PRESERVED |
| Group owns operational pricing | ADR-044 [A] | Pricing Config | PRESERVED |
| No universal price→session formula | SD-026-B [A] | Entitlement | PRESERVED |
| Payment amount does not derive lesson count | SD-026-C [A] | Entitlement | PRESERVED |
| Gate 1: Finance supplies facts; Enrollment determines entitlement | Gate 1 [A] | Cross-BC | PRESERVED |
| Integration Contract Governance | Integration Contract [A] | Cross-BC | PRESERVED |
| Governance Authority Decision | EDUNOVA_GOVERNANCE_AUTHORITY_DECISION [A] | Governance | PRESERVED |
| I-004 Decision 0: Path B | I-004_DECISION_0 [A] | Governance | PRESERVED |
| Cross-BC facts must not transfer ownership | Integration Contract [A] | Cross-BC | PRESERVED |

---

## 24. Open Governance Decisions

> **HISTORICAL DECISION SURFACE — SUPERSEDED FOR G-DEC-1 THROUGH G-DEC-5**
>
> This section preserves the original governance decision surface for historical traceability. G-DEC-1 through G-DEC-5 were subsequently ratified by `I-004_GDEC_RATIFICATION_DECISION.md` (Revision 1.0). The ratified current state is recorded in the Alignment Status Reference (line 16) and Section 17 of the GDEC Proposal. The options below must not be treated as currently open Project Owner decisions.

### 24.1 Genericity & Configuration [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| G-DEC-1 | Is "entitlement unit type" a configurable concept? | Determines institutional unit flexibility | Entitlement |
| G-DEC-2 | Is "entitlement unit quantity" a configurable concept? | Determines institutional quantity flexibility | Entitlement |
| G-DEC-3 | Is "Financial Basis" (amount ↔ units) adopted as a governed concept? | Establishes generic pricing/entitlement relationship | Pricing Config |
| G-DEC-4 | Who owns the pricing configuration? | Determines configuration ownership | Pricing Config |
| G-DEC-5 | Is pricing effective-dated? | Determines historical price preservation | Pricing Config |

### 24.2 Proportional Calculation [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| PC-DEC-1 | Is proportional calculation the governed model? | Determines partial payment behavior | Entitlement |
| PC-DEC-2 | Is proportional calculation compatible with SD-026-C? | Determines governance consistency | Entitlement |
| PC-DEC-3 | How are fractional units handled? | Determines rounding behavior | Entitlement |
| PC-DEC-4 | What is the minimum payment threshold? | Determines minimum viable payment | Entitlement |

### 24.3 Entitlement Lifecycle [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| EL-DEC-1 | Is carry-over governed per institution or universally? | Determines carry-over flexibility | Entitlement |
| EL-DEC-2 | Is carry-over governed per unit type? | Determines carry-over semantics | Entitlement |
| EL-DEC-3 | Is there a maximum carry-over limit? | Determines carry-over bounds | Entitlement |
| EL-DEC-4 | Are existing entitlements affected by price changes? | Determines entitlement immutability | Entitlement |

### 24.4 Naming [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| NM-DEC-1 | Should "LessonEntitlement" be renamed? | Determines entity naming | Entitlement |
| NM-DEC-2 | Should "Study Dues" be renamed? | Determines governance terminology | Governance |
| NM-DEC-3 | Should "Study Fee" be renamed? | Determines governance terminology | Governance |

### 24.5 Partial Payment [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| PP-DEC-1 | SD-026-D: Partial payment governance model (A/B/C) | Blocks I-004 | Entitlement |
| PP-DEC-2 | If Model B: What are the conditions? | Determines partial payment behavior | Entitlement |
| PP-DEC-3 | If Model C: What is the bridging condition? | Determines sufficiency mechanism | Entitlement |

### 24.6 I-004 [D]

| # | Decision | Impact | Layer |
|---|---|---|---|
| I-004-D1 | What is the sufficiency predicate? | Determines entitlement creation trigger | Entitlement |
| I-004-IA | Is I-004 implementation authorized? | Determines implementation scope | Entitlement |

---

## 25. Decision Dependency Map

```
G-DEC-1..5
        │
        ▼
RATIFIED GENERICITY / PRICING CONFIGURATION BASELINE
        │
        ├──→ Proportional Calculation Governance
        │       PC-DEC-1..4
        │
        ├──→ Partial Payment Governance
        │       SD-026-D / PP-DEC-1..3
        │
        ├──→ Entitlement Lifecycle Governance
        │       EL-DEC-1..4
        │
        └──→ Naming Governance
                NM-DEC-1..3
```

### 25.1 Independent Decisions

These decisions can be taken at any time (G-DEC-3 is now RATIFIED — retained for historical traceability):

| Decision | Reason Independent |
|---|---|
| ~~G-DEC-3 (Financial Basis concept)~~ | **RATIFIED** — no longer an open decision |
| PC-DEC-2 (SD-026-C compatibility) | Standalone governance question |
| NM-DEC-1, NM-DEC-2, NM-DEC-3 (naming) | Standalone governance questions |
| EL-DEC-1, EL-DEC-2, EL-DEC-3 (carry-over) | Standalone governance questions |

---

## 26. Contradictions

| # | Contradiction | Layer A | Layer B | Severity | Resolution |
|---|---|---|---|---|---|
| C-1 | Proportional calculation (amount → units) is in tension with SD-026-C (amount does not derive session count) | [C] Owner direction | [A] Ratified rule | HIGH | PC-DEC-2 required |
| C-2 | "LessonEntitlement" entity name assumes lessons are the unit; multi-institution requires configurable unit type | [A] Implemented entity | [C] Multi-institution direction | LOW | NM-DEC-1 required |
| C-3 | STUDY_DUES_BUSINESS_TRUTH presents MAS-specific values as "business rules"; multi-institution treats them as configuration | [A] Governance document | [C] Multi-institution direction | LOW | Classification correction |

**Note:** Revision 1's C-2 (BillingAccount vs ADR-035) and C-5 (Ledger vs ADR-035) are NOT current contradictions. ADR-035's aggregate structure was superseded by FIN-001/FIN-002. See Section 3.7.

---

## 27. Gaps

| # | Gap | Severity | Layer | Resolution |
|---|---|---|---|---|
| GAP-1 | No runtime/implementation representation of the ratified configurable entitlement unit type | HIGH | Entitlement | G-DEC-1 ratified; implementation NOT AUTHORIZED |
| GAP-2 | Financial Basis is ratified as a governed concept, but detailed downstream governance/implementation remains incomplete | HIGH | Pricing Config | G-DEC-3 ratified; downstream governance pending |
| GAP-3 | No proportional calculation governance exists | HIGH | Entitlement | PC-DEC-1, PC-DEC-2 required |
| GAP-4 | Group pricing ownership is ratified, but pricing configuration is not fully implemented | MEDIUM | Pricing Config | G-DEC-4 ratified; implementation NOT AUTHORIZED |
| GAP-5 | No carry-over governance per unit type exists | MEDIUM | Entitlement | EL-DEC-2 required |
| GAP-6 | No price change / effective dating governance exists | MEDIUM | Entitlement | EL-DEC-4 required |

---

## 28. Explicit Non-Decisions

This review explicitly DOES NOT decide:

- The proportional calculation model
- The fractional unit handling
- The minimum payment threshold
- The partial payment governance model (A/B/C)
- The carry-over governance rules
- The price change / effective dating model
- The entity naming (LessonEntitlement vs Entitlement) — NM-DEC-1 remains OPEN
- The governance terminology (Study Dues vs Financial Obligation)
- Any implementation authorization
- Any code changes
- Any test changes
- Any migration changes
- Any modification to existing ratified governance decisions
- Any reinterpretation of SD-026-C

**Note:** The Financial Basis ownership boundaries and entitlement unit type/quantity configurability were decided by G-DEC-1 through G-DEC-5 and are now RATIFIED.

---

## 29. Project Owner Decision Surface

> **HISTORICAL DECISION SURFACE — SUPERSEDED FOR G-DEC-1 THROUGH G-DEC-5**
>
> This section preserves the original governance decision surface for historical traceability. G-DEC-1 through G-DEC-5 were subsequently ratified by `I-004_GDEC_RATIFICATION_DECISION.md` (Revision 1.0). The ratified current state is recorded in the Alignment Status Reference (line 16) and Section 17 of the GDEC Proposal. The options below must not be treated as currently open Project Owner decisions.

The Project Owner — Operative Architecture Authority is asked to decide on the following. No sequence is imposed; the dependency map (Section 25) shows prerequisites.

### 29.1 Genericity & Configuration

| # | Question | Options |
|---|---|---|
| G-DEC-1 | Is "entitlement unit type" a configurable concept? | YES / NO / DEFER |
| G-DEC-2 | Is "entitlement unit quantity" a configurable concept? | YES / NO / DEFER |
| G-DEC-3 | Is "Financial Basis" (amount ↔ units) adopted as a governed concept? | YES / NO / DEFER |
| G-DEC-4 | Who owns the pricing configuration? | GROUP / PROGRAM / INSTITUTION-LEVEL / NEW BC / DEFER |

### 29.2 Proportional Calculation

| # | Question | Options |
|---|---|---|
| PC-DEC-1 | Is proportional calculation the governed model? | YES / NO / CONFIGURABLE-PER-INSTITUTION / DEFER |
| PC-DEC-2 | Is proportional calculation compatible with SD-026-C? | YES / NO / REQUIRES-SD-026-C-CLARIFICATION / DEFER |
| PC-DEC-3 | How are fractional units handled? | ROUND-DOWN / ROUND-UP / ROUND-NEAREST / CONFIGURABLE / DEFER |
| PC-DEC-4 | What is the minimum payment threshold? | AMOUNT / PERCENTAGE / UNITS / NO-MINIMUM / DEFER |

### 29.3 SD-026-D & Partial Payment

| # | Question | Options |
|---|---|---|
| PP-DEC-1 | Which governance model for partial payment? | MODEL-A / MODEL-B / MODEL-C / OTHER / DEFER |
| PP-DEC-2 | If Model B: What are the conditions? | [AFTER MODEL SELECTION] |
| PP-DEC-3 | If Model C: What is the bridging condition? | [AFTER MODEL SELECTION] |

### 29.4 I-004

| # | Question | Options |
|---|---|---|
| I-004-D1 | What is the sufficiency predicate? | [DEPENDS ON SD-026-D RESULT] |
| I-004-IA | Is I-004 implementation authorized? | YES / NO / PARTIAL / DEFER |

### 29.5 Entitlement Lifecycle

| # | Question | Options |
|---|---|---|
| EL-DEC-1 | Is carry-over governed per institution or universally? | PER-INSTITUTION / UNIVERSAL / CONFIGURABLE / DEFER |
| EL-DEC-2 | Is carry-over governed per unit type? | YES / NO / DEFER |
| EL-DEC-3 | Is there a maximum carry-over limit? | YES / NO / CONFIGURABLE / DEFER |
| EL-DEC-4 | Are existing entitlements affected by price changes? | YES / NO / DEFER |

### 29.6 Naming

| # | Question | Options |
|---|---|---|
| NM-DEC-1 | Should "LessonEntitlement" be renamed? | KEEP / RENAME / DEFER |
| NM-DEC-2 | Should "Study Dues" be renamed? | KEEP / RENAME / DEFER |
| NM-DEC-3 | Should "Study Fee" be renamed? | KEEP / RENAME / DEFER |

---

## 30. Final Governance Status

| Artifact | Layer | Status |
|---|---|---|
| Generic Financial & Entitlement Configuration Governance Review | Governance | REVISION 2 — REQUIRES PROJECT OWNER DECISION |
| Finance Architecture (BillingAccount/CashSession) | Finance Core | [A] RATIFIED (FIN-001/FIN-002), IMPLEMENTED (FIN-003), CERTIFIED (FIN-007) |
| Finance Architecture (Invoice/FinancialContract) | Finance Core | [H] SUPERSEDED by FIN-001/FIN-002 |
| I-004 Decision 0 | Governance | [A] PATH B |
| SD-026-D Partial Payment Governance | Entitlement | [D] DEFERRED — PROPOSAL EXISTS |
| Sufficiency Predicate | Entitlement | [D] BLOCKED PENDING SD-026-D |
| I-004 Implementation | Entitlement | NOT AUTHORIZED |
| Finance BC Ownership | Finance Core | [A] UNCHANGED (FIN-001/FIN-002) |
| Enrollment BC Ownership | Entitlement | [A] UNCHANGED (ADR-046) |
| Group Configuration Ownership | Pricing Config | [A] UNCHANGED (ADR-044) |
| ADR-047 | Entitlement | [A] UNCHANGED |
| Gate 1 | Cross-BC | [A] UNCHANGED |
| Integration Contract Governance | Cross-BC | [A] UNCHANGED |
| Governance Authority Decision | Governance | [A] UNCHANGED |
| Proportional Calculation | Entitlement | [C] OWNER DIRECTION — NOT RATIFIED; IN TENSION WITH SD-026-C |
| Financial Basis | Cross-BC / Pricing Config | [A] RATIFIED — G-DEC-3 |
| Source Code | Implementation | UNCHANGED |
| Tests | Implementation | UNCHANGED |
| Migrations | Implementation | UNCHANGED |

### Corrections from Revision 1

| # | Correction |
|---|---|
| CORR-1 | Recognized FIN-001 correction and FIN-002 frozen blueprint as superseding ADR-035's aggregate structure |
| CORR-2 | Classified BillingAccount/CashSession as [A] RATIFIED CURRENT ARCHITECTURE (was [C] Owner Vision) |
| CORR-3 | Classified Ledger as [A] RATIFIED (was [A] REJECTED per ADR-035) |
| CORR-4 | Classified Invoice as [H] HISTORICAL/SUPERSEDED (was [A] CURRENT AGGREGATE ROOT) |
| CORR-5 | Classified FinancialContract as [H] HISTORICAL/SUPERSEDED (was [A] CURRENT AGGREGATE ROOT) |
| CORR-6 | Classified Payment as [A] owned by BillingAccount (was [A] AGGREGATE ROOT) |
| CORR-7 | Removed false contradictions C-2 (BillingAccount vs ADR-035) and C-5 (Ledger vs ADR-035) |
| CORR-8 | Added Chronological Finance Decision Chain (Section 3) documenting the full governance history |
| CORR-9 | Added Superseded Historical Architecture (Section 5) documenting what was replaced |
| CORR-10 | Added Governance Source Hierarchy (Section 2) with chronological precedence principle |
| CORR-11 | Corrected ADR-035 status: FROZEN but superseded for aggregate structure; other principles preserved |
| CORR-12 | Added Finance Architecture Clarification is NOT needed — architecture is clarified by FIN-001/FIN-002 |
| CORR-13 | Removed FIN-CL-1 through FIN-CL-4 decisions (architecture is already clarified) |
| CORR-14 | Updated all Finance references to use BillingAccount/CashSession terminology |

### Remaining Contradictions

| # | Contradiction | Severity |
|---|---|---|
| C-1 | Proportional calculation ↔ SD-026-C tension | HIGH |
| C-2 | "LessonEntitlement" naming ↔ multi-institution unit type | LOW |
| C-3 | MAS values in governance ↔ multi-institution configuration | LOW |

### Remaining Governance Decisions

| Category | Count | Critical |
|---|---|---|
| Genericity & Configuration (G-DEC-1..5) | 0 remaining | RATIFIED — all five decisions closed |
| Proportional Calculation (PC-DEC) | 4 | PC-DEC-2 (SD-026-C compatibility) |
| Entitlement Lifecycle (EL-DEC) | 4 | EL-DEC-1 (carry-over governance) |
| Naming (NM-DEC) | 3 | None critical |
| Partial Payment (PP-DEC) | 3 | PP-DEC-1 (SD-026-D model) |
| I-004 | 2 | I-004-D1 (sufficiency predicate) |
| **TOTAL** | **16 remaining** | **2 critical** |

### Acceptance Criteria

| Criterion | Status |
|---|---|
| FIN-001 correction recognized | ✅ Section 3.3 |
| FIN-002 frozen blueprint recognized | ✅ Section 3.4 |
| BillingAccount is current Finance Aggregate Root | ✅ Section 4.1 |
| CashSession is current Finance Aggregate Root | ✅ Section 4.1 |
| Ledger is current SSoT | ✅ Section 4.4 |
| Invoice is NOT current Finance Aggregate Root | ✅ Section 5.1 (classified [H] SUPERSEDED) |
| Payment is NOT Aggregate Root | ✅ Section 4.2 (owned by BillingAccount) |
| FinancialContract is NOT current Finance Aggregate Root | ✅ Section 5.1 (classified [H] SUPERSEDED) |
| PaymentRequest is part of current Finance model | ✅ Section 4.2 |
| PaymentAllocation is part of current Finance model | ✅ Section 4.2 |
| FinancialDiscount is part of current Finance model | ✅ Section 4.2 |
| CreditTransfer is part of current Finance model | ✅ Section 4.2 |
| Receipt is generated document | ✅ Section 4.5 |
| Study Contract belongs to Enrollment | ✅ Section 4.6 |
| ADR-035 correctly placed in historical chronology | ✅ Section 3.2, 3.7 |
| No false "Owner Vision vs current ADR-035" contradiction | ✅ Section 26 (removed) |
| Proportional calculation remains UNRATIFIED | ✅ Section 10.2 [C] |
| SD-026-C remains unchanged | ✅ Section 20.2 |
| SD-026-D remains unresolved | ✅ Section 11.1 |
| ADR-046 remains unchanged | ✅ Section 23 |
| ADR-047 remains unchanged | ✅ Section 21.2 |
| I-004 remains unauthorized | ✅ Section 22.1 |
| No code changes | ✅ |
| No test changes | ✅ |
| No migration changes | ✅ |
| No frozen artifact changes | ✅ |
| No governance decision made | ✅ |
| No new implementation authorized | ✅ |

---

**Document version:** Revision 2.0
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-18
**Status:** GOVERNANCE REVIEW — REQUIRES PROJECT OWNER DECISION
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** NOT AUTHORIZED
**I-004 Implementation:** NOT AUTHORIZED
**Files modified:** NONE
**Code modified:** NONE
**Tests modified:** NONE
**Migrations modified:** NONE
**Existing governance artifacts modified:** NONE
