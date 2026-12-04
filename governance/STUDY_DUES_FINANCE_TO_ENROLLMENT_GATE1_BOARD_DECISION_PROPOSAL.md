# Study Dues — Gate 1: Finance → Enrollment Integration Governance Board Decision Proposal

---

## 1. Document Control

| Field | Value |
|---|---|
| Document Type | Governance — Board Decision Proposal |
| Date | 2026-09-14 |
| Status | BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL |
| Mode | GOVERNANCE DECISION ONLY — NO IMPLEMENTATION |
| Target | Architecture Board |
| Prerequisites | ADR-046 (RATIFIED), ADR-047 (RATIFIED), STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_ARCHITECTURE_REVIEW.md, STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md |

**This document does NOT modify any existing ADR or governance document.**

---

## 2. Executive Summary

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement. Finance BC owns Monetary Truth. ADR-047 has been ratified, establishing the fee → entitlement governance rule (SD-026-A/B/C approved; SD-026-D deferred).

A governance gap remains: the **Finance → Enrollment integration governance principle** — the business-level rule that governs how financial facts from Finance interact with entitlement state in Enrollment — has not been formally approved by the Architecture Board.

This proposal presents that principle for explicit Board approval:

> **"Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."**

The Board is asked to approve or reject this principle. Approval would complete the governance foundation required before Integration Contract Governance can proceed.

**Gate 1 is currently PENDING.** This document is the proposal. It does not assume Board approval.

---

## 3. Governance Context

### 3.1 The Governance Sequence

The Study Dues governance work has progressed through multiple stages:

| Stage | Artifact | Status |
|---|---|---|
| Business Truth | STUDY_DUES_BUSINESS_TRUTH.md | 43 rules established |
| Architecture Review | STUDY_DUES_ARCHITECTURE_REVIEW.md | Boundaries identified |
| Ownership Analysis | STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md | Ownership classified |
| Entitlement Ownership | ADR-046 | RATIFIED — ARCHITECTURE BOARD APPROVED |
| Fee → Entitlement Mapping | ADR-047 | RATIFIED — ARCHITECTURE BOARD APPROVED |
| Finance → Enrollment Analysis | STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md | BOARD-READY ANALYSIS |
| Integration Contract Analysis | STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md | BOARD-READY ANALYSIS |
| **Gate 1 Decision** | **This document** | **PENDING — PROPOSAL** |

### 3.2 What Gate 1 Must Decide

Gate 1 must decide the **business governance principle** governing the Finance → Enrollment relationship. It must NOT decide technical integration mechanisms.

The central question:

**"What governance principle governs how Finance's authoritative financial facts interact with Enrollment's entitlement state?"**

---

## 4. Decisions Already Ratified

The following decisions are RATIFIED and must NOT be reopened by Gate 1:

### 4.1 ADR-046 — Lesson Entitlement Ownership

| Aspect | Decision | Status |
|---|---|---|
| Enrollment owns Lesson Entitlement | ADR-046 | RATIFIED |
| Enrollment owns Entitlement Balance | ADR-046 | RATIFIED |
| Enrollment owns Entitlement Consumption | ADR-046 | RATIFIED |
| Enrollment owns Carry-Over | ADR-046 | RATIFIED |
| Enrollment owns Entitlement Transfer Semantics | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Attendance owns Attendance Records/Statuses | ADR-032 | APPROVED |
| Group owns Operational Pricing Configuration | ADR-044 | RATIFIED |

### 4.2 ADR-047 — Fee → Lesson Entitlement Mapping

| Aspect | Decision | Status |
|---|---|---|
| SD-026-A: Group provides session-configuration input; Enrollment owns/applies the entitlement-creation rule | A1 — APPROVED | RATIFIED |
| SD-026-B: No universal mathematical formula converting payment amount to session count | B1 — APPROVED | RATIFIED |
| SD-026-C: Payment amount confirms financial basis; does NOT mathematically derive session count | C1 — APPROVED | RATIFIED |
| SD-026-D: Partial payment, discount, refund, prepayment allocation, bonus, trial, manual — explicitly deferred | D1 — APPROVED DEFERMENT | RATIFIED |

### 4.3 Other Ratified Decisions

| Decision | Source | Status |
|---|---|---|
| Financial obligation anchored to enrollment | SD-005, ADR-035 | RATIFIED |
| Payment recorded against invoice | SD-008, ADR-035 | RATIFIED |
| Prepayment allowed | SD-009 | CONFIRMED |
| Payment creates entitlement (business trigger) | SD-012 | CONFIRMED |
| Entitlement scoped to subject enrollment | SD-013, SD-014 | CONFIRMED |
| Financial debt does not automatically block attendance | SD-028 | CONFIRMED |
| Student ≠ Payer | SD-036, ADR-037 | RATIFIED |
| Guardian ≠ Billing Account | SD-037, ADR-037 | RATIFIED |
| Group change transfers entitlement | SD-031 | CONFIRMED |
| Subject change transfers applicable entitlement | SD-033 | CONFIRMED |
| Refund ownership and semantics | ADR-040 | RATIFIED |

---

## 5. Problem / Governance Gap

### 5.1 The Gap

ADR-046 established entitlement ownership. ADR-047 established the fee → entitlement governance rule. However, the **integration governance principle** — how Finance's authoritative financial facts interact with Enrollment's entitlement state across BC boundaries — has not been formally approved.

Without Gate 1 approval:

- Integration Contract Governance cannot proceed
- The exact cross-boundary semantics remain undefined
- The relationship between financial fact and entitlement evaluation lacks formal governance authorization

### 5.2 What Must Be Decided

The Board must decide whether to formally approve the governance principle:

> **"Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."**

### 5.3 What Must NOT Be Decided Here

This proposal does NOT decide:

- Payment automatically creates entitlement (it does not — the entitlement-creation rule must be applied)
- The specific sufficiency condition (the exact condition under which a financial fact permits entitlement creation)
- Partial payment entitlement behavior (deferred — SD-026-D)
- Prepayment entitlement quantity (deferred — SD-026-D)
- Refund entitlement effects (deferred — future integration contract governance)
- Technical integration mechanisms

---

## 6. Gate 1 Decision Statement

The Board is asked to decide:

**Whether to formally ratify the following Finance → Enrollment governance principle:**

> **"Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."**

### 6.1 What This Does Mean

- Finance is the sole authoritative source for monetary truth, payment facts, financial obligations, and invoice/payment/refund financial state
- Enrollment is the sole authoritative source for entitlement truth, entitlement balance, entitlement consumption, carry-over, and transfer semantics
- Enrollment applies the ratified ADR-047 entitlement-creation rule using Group session-configuration input and Finance financial facts
- The two concepts (financial fact and entitlement state) are explicitly separated

### 6.2 What This Does NOT Mean

- "Payment automatically creates entitlement" — The entitlement-creation rule must be applied; financial fact is an input, not an automatic trigger
- "Finance computes entitlement" — Finance owns monetary truth, not entitlement logic
- "Payment amount determines session count" — ADR-047 B1 established this is not the case
- "A universal price → session formula exists" — ADR-047 B1 established no such formula exists
- Gate 1 approves technical integration — It does not; it approves only the governance principle

### 6.3 The Critical Separation

| Concept | Owner | What Gate 1 Decides |
|---|---|---|
| Financial fact (payment existence, amount, validity) | Finance | Finance is the authoritative source |
| Entitlement state (balance, consumption, lifecycle) | Enrollment | Enrollment is the authoritative source |
| Entitlement-creation rule | Enrollment | Enrollment applies the ADR-047 rule |
| Configuration input (session count, operational price) | Group | Group provides input |
| Sufficiency condition (when fact is sufficient) | DEFERRED | Gate 1 does NOT decide this |

---

## 7. Proposed Governance Principle

### 7.1 The Principle

> **"Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."**

### 7.2 Finance — What It Owns

Finance is the authoritative source for:

| Fact | Governance Source |
|---|---|
| Monetary truth | ADR-035 (FROZEN) |
| Payment truth (existence, amount, method, timing) | ADR-035 (FROZEN) |
| Financial obligations (amount, state) | ADR-035 (FROZEN) |
| Invoice state (PENDING / PARTIALLY_PAID / PAID / CANCELLED) | ADR-035 (FROZEN) |
| Refund correctness and financial adjustment | ADR-040 (RATIFIED) |
| Payment → Invoice association | ADR-035 (FROZEN) |
| FinancialContract → Enrollment association | ADR-035 (FROZEN) |

Finance does NOT own:
- Entitlement truth
- Entitlement balance
- Entitlement consumption
- Carry-over
- The entitlement-creation rule
- Session count determination

### 7.3 Enrollment — What It Owns

Enrollment is the authoritative source for:

| Fact | Governance Source |
|---|---|
| Entitlement truth | ADR-046 (RATIFIED) |
| Entitlement balance | ADR-046 (RATIFIED) |
| Entitlement consumption | ADR-046 (RATIFIED) |
| Carry-over | ADR-046 (RATIFIED) |
| Entitlement transfer semantics | ADR-046 (RATIFIED) |
| Entitlement-creation rule (applies it) | ADR-047 (RATIFIED) |
| Enrollment lifecycle | ADR-029 (APPROVED) |
| Group assignment | ADR-029 (APPROVED) |
| Subject enrollment | ADR-029 (APPROVED) |

Enrollment does NOT own:
- Monetary truth
- Payment facts
- Financial obligations
- Invoice state
- Refund mechanics
- Session configuration (receives from Group)

### 7.4 Group — What It Provides

Group provides configuration inputs:

| Input | Governance Source |
|---|---|
| Session configuration for offering/period | ADR-047 (RATIFIED) |
| Operational pricing for offering/period | ADR-044 (RATIFIED) |
| Level, Subject, Book Requirements | ADR-044 (RATIFIED) |

Group does NOT own:
- Entitlement truth
- Entitlement balance
- Payment truth
- Monetary truth
- The entitlement-creation rule (provides input, does not own the rule)

### 7.5 Attendance — Remains Independent

Attendance remains the authoritative owner of:

| Fact | Governance Source |
|---|---|
| LearningSession | ADR-032 (APPROVED) |
| AttendanceRecord | ADR-032 (APPROVED) |
| Attendance Statuses (PRESENT / LATE / ABSENT / EXCUSED) | ADR-032 (APPROVED) |

Attendance does NOT own entitlement. Attendance records trigger entitlement consumption decisions, but Enrollment owns the consumption logic.

---

## 8. Boundary Analysis

### 8.1 Financial Truth vs. Entitlement Truth vs. Configuration Input

| Dimension | Financial Truth | Entitlement Truth | Configuration Input |
|---|---|---|---|
| Owner | Finance | Enrollment | Group |
| What it covers | Payment, invoice, obligation, refund | Entitlement balance, consumption, carry-over, transfer | Session count, operational price, level, subject |
| ADR source | ADR-035 (FROZEN) | ADR-046 (RATIFIED) | ADR-044 (RATIFIED) |
| Crosses boundary? | Yes — Finance → Enrollment | Yes — Enrollment consumes Finance facts | Yes — Group → Enrollment |
| Gate 1 role | Finance establishes it | Enrollment determines state using it | Enrollment uses it as input |

### 8.2 Why Finance Must Not Directly Mutate Entitlement

If Finance owned entitlement, Finance would need to understand:

- Enrollment scope (SD-013, SD-014) — Finance does not own subject enrollment
- Attendance consumption semantics (SD-015, SD-016) — Finance does not own attendance status
- Group transfer (SD-031) — Finance does not own group assignment
- Subject change (SD-033) — Finance does not own subject enrollment lifecycle
- Carry-over (SD-022, SD-023) — Finance does not own period mechanics

This would cross Finance's boundary into academic operations and violate the single-source-of-truth principle.

### 8.3 Why Enrollment Must Not Own Monetary Truth

Enrollment does not and should not own:

- How much a student has paid
- Invoice state
- Financial obligation amounts
- Refund mechanics

Enrollment references payment **validity** — the fact that a sufficient financial basis exists — without owning monetary amounts. This preserves the Finance boundary.

### 8.4 Why Group Must Not Own Entitlement

Group provides configuration inputs (session count, operational price). Group does not own:

- Entitlement truth
- Entitlement balance
- The entitlement-creation rule (Group provides input; Enrollment owns and applies the rule)

ADR-047 explicitly established that Group provides inputs, not that Group owns the rule.

---

## 9. What Finance Owns

Finance is the authoritative source for all monetary truth. The following facts are owned by Finance and must not be contradicted or duplicated by any other BC:

| Fact | Classification | Source |
|---|---|---|
| Payment existence | RATIFIED | ADR-035 |
| Payment amount | RATIFIED | ADR-035 |
| Payment method | RATIFIED | ADR-035 |
| Payment → Invoice association | RATIFIED | ADR-035 |
| Invoice state | RATIFIED | ADR-035 |
| Invoice amount | RATIFIED | ADR-035 |
| FinancialContract existence | RATIFIED | ADR-035 |
| FinancialContract → Enrollment association | RATIFIED | ADR-035 |
| Financial obligation amount | RATIFIED | ADR-035 |
| Refund existence and amount | RATIFIED | ADR-040 |
| Outstanding balance | CONFIRMED | SD-027 |

Finance is the sole source for these facts. No other BC may create, contradict, or duplicate them.

---

## 10. What Enrollment Owns

Enrollment is the authoritative source for all entitlement truth. The following facts are owned by Enrollment and must not be contradicted or duplicated by any other BC:

| Fact | Classification | Source |
|---|---|---|
| Entitlement existence | RATIFIED | ADR-046 |
| Entitlement balance | RATIFIED | ADR-046 |
| Entitlement consumption | RATIFIED | ADR-046 |
| Carry-over state | RATIFIED | ADR-046 |
| Entitlement-creation rule (application) | RATIFIED | ADR-047 |
| Enrollment lifecycle | APPROVED | ADR-029 |
| Group assignment | APPROVED | ADR-029 |
| Subject enrollment | APPROVED | ADR-029 |

Enrollment references financial facts (from Finance) and configuration inputs (from Group) as inputs to the entitlement-creation rule. Enrollment does not own monetary amounts.

---

## 11. What Group Provides

Group provides configuration inputs that are used by Enrollment's entitlement-creation rule:

| Input | Classification | Source |
|---|---|---|
| Session configuration for offering/period | RATIFIED | ADR-047 |
| Operational pricing for offering/period | RATIFIED | ADR-044 |
| Level | RATIFIED | ADR-044 |
| Subject | RATIFIED | ADR-044 |
| Book Requirements | RATIFIED | ADR-044 |

Group does NOT own:
- Entitlement truth
- Entitlement balance
- The entitlement-creation rule
- Payment truth
- Monetary truth

---

## 12. What Gate 1 Does NOT Decide

Gate 1 decides the governance principle only. It does NOT decide:

### 12.1 Business Rules NOT Decided

| Item | Status | Reason |
|---|---|---|
| Partial payment entitlement behavior | DEFERRED (SD-026-D) | Requires separate governance |
| Discount entitlement effect | DEFERRED (SD-026-D) | Requires separate governance |
| Refund entitlement effect | DEFERRED | Requires integration contract governance |
| Reversal entitlement effect | DEFERRED | Requires integration contract governance |
| Invoice cancellation entitlement effect | DEFERRED | Requires integration contract governance |
| Overpayment entitlement behavior | DEFERRED | Requires separate governance |
| Multi-period prepayment allocation | NOT DECIDED (SD-026-D) | Requires separate governance |
| Bonus entitlement paths | NOT DECIDED (SD-026-D) | Non-standard; requires governance |
| Trial / free entitlement paths | NOT DECIDED (SD-026-D) | Non-standard; requires governance |
| Manual adjustment paths | NOT DECIDED (SD-026-D) | Non-standard; requires governance |
| SD-017 unjustified absence | OPEN | Requires separate governance |
| SD-034 subject-change price difference | GOVERNANCE REQUIRED | Requires separate governance |
| GD-1 billing cadence / period mechanics | UNRESOLVED | Requires separate governance |
| Billing Account | DEFERRED | Requires separate governance |
| Payment Allocation | DEFERRED | Requires separate governance |
| Minimum payment threshold | NOT DECIDED | Requires governance |
| Entitlement expiration / validity | NOT DECIDED | Requires governance |

### 12.2 Technical Decisions NOT Made

| Item | Status |
|---|---|
| Event names | NOT DECIDED |
| Event payloads | NOT DECIDED |
| Event schemas | NOT DECIDED |
| Command vs Event | NOT DECIDED |
| API contracts | NOT DECIDED |
| Synchronous vs Asynchronous | NOT DECIDED |
| Message broker | NOT DECIDED |
| Outbox / Inbox | NOT DECIDED |
| Retry mechanism | NOT DECIDED |
| Idempotency implementation | NOT DECIDED |
| Consistency model | NOT DECIDED |
| Transaction choreography | NOT DECIDED |
| Database schema | NOT DECIDED |
| Aggregate structure | NOT DECIDED |
| Repository design | NOT DECIDED |

---

## 13. Business Invariants Protected

The following invariants MUST be preserved by any future integration contracts. Gate 1 ratifies the principle; integration contracts must implement these invariants:

| # | Invariant | Source |
|---|---|---|
| 1 | Finance remains authoritative for monetary truth | ADR-035 (FROZEN) |
| 2 | Enrollment remains authoritative for entitlement truth | ADR-046 (RATIFIED) |
| 3 | Group remains the configuration input provider | ADR-044 (RATIFIED), ADR-047 (RATIFIED) |
| 4 | Payment amount does not mathematically derive session count | ADR-047 B1 (RATIFIED) |
| 5 | No universal price → session formula exists | ADR-047 B1 (RATIFIED) |
| 6 | Standard paid entitlement requires an authoritative financial basis | ADR-047 C1 (RATIFIED), SD-012 (CONFIRMED) |
| 7 | Enrollment applies the entitlement-creation rule | ADR-047 A1 (RATIFIED) |
| 8 | Group change does not re-run entitlement creation | ADR-047 (RATIFIED), SD-031 |
| 9 | Subject change does not re-run entitlement creation | ADR-047 (RATIFIED), SD-033 |
| 10 | Carry-over does not re-run entitlement creation | ADR-047 (RATIFIED), SD-022, SD-023 |
| 11 | Financial debt does not automatically block attendance | SD-028 (CONFIRMED) |
| 12 | No second source of truth is created | ADR-046 (RATIFIED), architectural invariant |
| 13 | Group provides configuration inputs; Enrollment owns/applies the rule; Finance establishes financial facts | ADR-047 (RATIFIED) |

---

## 14. Payment / Financial Basis Semantics

This section separates distinct concepts that must NOT be collapsed.

### 14.1 Financial Fact

Finance establishes the following financial facts authoritatively:

- **Payment existence:** A payment has been recorded
- **Payment amount:** The monetary value of the payment
- **Payment → Invoice association:** The payment is linked to a specific invoice
- **Invoice state:** The current state of the invoice (PENDING / PARTIALLY_PAID / PAID / CANCELLED)
- **FinancialContract → Enrollment association:** The financial contract is linked to a specific enrollment

These facts are owned by Finance. No other BC may create or contradict them.

### 14.2 Financial Basis

The **financial basis** is the authoritative financial fact established by Finance that is relevant to standard paid entitlement creation.

ADR-047 establishes that Finance provides the authoritative financial basis and that Enrollment applies the entitlement-creation rule. It does not fully define the integration-level semantic condition by which that financial basis is recognized as sufficient across the BC boundary.

The exact semantic definition and contract-level interpretation of the financial basis remain subject to Gate 1 and subsequent Integration Contract Governance.

### 14.3 Entitlement Eligibility

**Entitlement eligibility** is the question of whether a given financial basis is sufficient for Enrollment to create entitlement. Gate 1 establishes that:

- Finance provides the financial basis
- Enrollment determines entitlement eligibility using the entitlement-creation rule
- The exact sufficiency condition for standard paid entitlement follows the ratified ADR-047 rule

For non-standard entitlement paths (bonus, trial/free, manual), eligibility follows separately governed rules that are NOT resolved by Gate 1 or ADR-047.

### 14.4 Entitlement Creation

**Entitlement creation** is the act of establishing an entitlement with a session count for a subject enrollment. This is owned by Enrollment. Enrollment applies the entitlement-creation rule using:

- The financial basis from Finance
- The session-configuration input from Group

### 14.5 Entitlement Balance

**Entitlement balance** is the remaining unconsumed entitlement. This is owned and maintained by Enrollment throughout the entitlement lifecycle (consumption, carry-over, transfer).

### 14.6 What Gate 1 Establishes

| Concept | What Gate 1 Decides | What Remains Open |
|---|---|---|
| Financial fact | Finance is the authoritative source | — |
| Financial basis | Finance establishes it for standard paid entitlement | The exact integration-level semantic meaning for Gate 1 / Integration Contract Governance |
| Entitlement eligibility | Enrollment determines it using governed rules | Specific sufficiency conditions for non-standard paths |
| Entitlement creation | Enrollment applies the ADR-047 rule | Implementation mechanism |
| Entitlement balance | Enrollment owns and maintains it | Carry-over mechanics (GD-1) |

### 14.7 What Gate 1 Does NOT Invent

Gate 1 does NOT define:

- "Sufficient payment" numerically
- A payment threshold
- A formula converting payment to entitlement quantity
- Allocation behavior for multi-period prepayment
- Partial payment entitlement rules
- Refund entitlement correction rules
- Reversal entitlement rules
- Cancellation entitlement rules
- Overpayment entitlement rules
- Bonus / trial / manual entitlement rules
- Multiple children / Billing Account rules
- Payment Allocation rules

These remain governed by ADR-047 SD-026-D (deferred), existing governance, and future governance gates.

---

## 15. Relationship to ADR-047

### 15.1 What ADR-047 Already Established

ADR-047 (RATIFIED) established:

| Decision | Status |
|---|---|
| SD-026-A: Group provides session-configuration input; Enrollment owns/applies the entitlement-creation rule | A1 — APPROVED |
| SD-026-B: No universal mathematical formula converting payment amount to session count | B1 — APPROVED |
| SD-026-C: Payment amount confirms financial basis; does NOT derive session count | C1 — APPROVED |
| SD-026-D: Deferred sub-cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual) | D1 — APPROVED DEFERMENT |

### 15.2 What Gate 1 Adds

Gate 1 does NOT replace ADR-047. Gate 1 does NOT reopen A1/B1/C1/D1.

ADR-047 defines the entitlement-creation rule and ownership boundary. Gate 1 establishes the **Finance → Enrollment integration governance principle** required to make that rule operable across BC boundaries.

| ADR-047 | Gate 1 |
|---|---|
| Defines the entitlement-creation rule | Establishes the governance principle for how financial facts interact with entitlement |
| Establishes Group input / Enrollment rule / Finance fact boundary | Establishes that Finance is the authoritative source for financial facts used by Enrollment |
| Ratifies no universal formula | Does not introduce a formula |
| Defers SD-026-D cases | Does not resolve SD-026-D cases |

### 15.3 Critical Clarification

**ADR-047 does not itself ratify Gate 1.** ADR-047 ratified the fee → entitlement mapping rule. Gate 1 is a separate governance decision that must be independently approved.

---

## 16. Relationship to ADR-046

ADR-046 (RATIFIED) established that Enrollment BC owns Lesson Entitlement and its lifecycle.

Gate 1 is fully compatible with ADR-046:

- Gate 1 preserves Enrollment's ownership of entitlement truth
- Gate 1 preserves Finance's ownership of monetary truth
- Gate 1 does not transfer any ownership between BCs
- Gate 1 establishes the integration governance principle that makes ADR-046's ownership operable across BC boundaries

ADR-046 remains the authoritative decision for Lesson Entitlement ownership.

---

## 17. Relationship to Integration Contract Governance

### 17.1 The Governance Sequence

```
ADR-046
  → Entitlement ownership established
  ↓
ADR-047
  → Fee → entitlement governance rule ratified
  ↓
Gate 1 (this proposal)
  → Finance → Enrollment integration governance principle
  ↓
Future Integration Contract Governance Decision
  → Exact business contract semantics
  ↓
Future Technical Design
  → Technical mechanism (events, commands, APIs, payloads)
  ↓
Implementation Authorization
  → Code, schema, migrations
```

### 17.2 Gate 1 Is a Prerequisite, Not the Final Contract

Gate 1 approves the governance principle. It does NOT define:

- The exact cross-boundary semantics (Integration Contract Governance)
- The technical mechanism (Technical Design)
- The implementation (Implementation Authorization)

Gate 1 is therefore a **prerequisite** for Integration Contract Governance, not a substitute for it.

---

## 18. Deferred / Open Cases

The following cases remain explicitly deferred or open. Gate 1 does NOT resolve them.

### 18.1 ADR-047 SD-026-D Deferred Cases

| Case | Status | Disposition |
|---|---|---|
| Partial payment → entitlement behavior | DEFERRED | Future governance gate |
| Discount → entitlement effect | DEFERRED | Future governance gate |
| Refund → entitlement effect | DEFERRED | Future integration contract governance |
| Multi-period prepayment allocation | NOT DECIDED | Future governance gate |
| Bonus entitlement paths | NOT DECIDED | Future governance (non-standard) |
| Trial / free entitlement paths | NOT DECIDED | Future governance (non-standard) |
| Manual adjustment paths | NOT DECIDED | Future governance (non-standard) |
| Carry-over limits / mechanics (where unresolved) | OPEN | Future governance under Enrollment ownership |
| Minimum payment threshold | OPEN | Future governance |

### 18.2 Other Open / Deferred Cases

| Case | Status | Source |
|---|---|---|
| SD-017 — Unjustified ABSENT behavior | OPEN | STUDY_DUES_BUSINESS_TRUTH.md |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED | STUDY_DUES_BUSINESS_TRUTH.md |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED | STUDY_DUES_BUSINESS_TRUTH.md |
| Billing Account | DEFERRED | SD-038 |
| Payment Allocation | DEFERRED | SD-040 |
| Entitlement expiration / validity | NOT DECIDED | — |
| Payment reversal | DEFERRED | — |
| Invoice cancellation entitlement effect | DEFERRED | — |
| Multiple subjects from one payment | NOT DECIDED | SD-010 DEFERRED |

---

## 19. Options Considered

### OPTION A — Finance Owns Both Financial Truth and Entitlement

**Description:** Finance owns monetary truth AND owns the entitlement-creation rule and entitlement state.

**Evaluation:**

| Criterion | Assessment |
|---|---|
| DDD boundary integrity | VIOLATES — Finance would need to understand enrollment scope, attendance consumption, group transfer, subject change, carry-over |
| Existing ADRs | CONTRADICTS ADR-046 (Enrollment owns entitlement) |
| Ownership clarity | POOR — Finance becomes responsible for academic operations |
| Source-of-truth principle | VIOLATES — Finance becomes dual-owner |
| Billing Account / Payment Allocation evolution | DIFFICULT — Finance would need entitlement context for allocation |
| Coupling | HIGH — Finance couples to all entitlement semantics |
| Governance consistency | INCONSISTENT with ADR-046 |
| Operational realism | POOR — Finance teams do not manage academic entitlement |

**Verdict:** REJECTED — contradicts ADR-046.

### OPTION B — Enrollment Owns Both Entitlement and Financial Truth

**Description:** Enrollment owns entitlement state AND owns monetary truth / payment facts.

**Evaluation:**

| Criterion | Assessment |
|---|---|
| DDD boundary integrity | VIOLATES — Enrollment would own monetary truth, duplicating Finance |
| Existing ADRs | CONTRADICTS ADR-035 (Finance owns monetary truth) |
| Ownership clarity | POOR — Enrollment becomes responsible for financial operations |
| Source-of-truth principle | VIOLATES — duplicate monetary truth |
| Billing Account / Payment Allocation evolution | POOR — Enrollment would need full financial context |
| Coupling | HIGH — Enrollment couples to all financial semantics |
| Governance consistency | INCONSISTENT with ADR-035 |
| Operational realism | POOR — academic teams do not manage payments |

**Verdict:** REJECTED — contradicts ADR-035.

### OPTION C — Group Owns the Payment-to-Entitlement Rule and Entitlement

**Description:** Group owns the entitlement-creation rule AND owns entitlement state, using payment facts from Finance.

**Evaluation:**

| Criterion | Assessment |
|---|---|
| DDD boundary integrity | VIOLATES — Group would need to understand enrollment scope, attendance consumption, carry-over |
| Existing ADRs | CONTRADICTS ADR-046 (Enrollment owns entitlement) and ADR-047 (Enrollment owns/applies the rule) |
| Ownership clarity | POOR — Group becomes responsible for academic entitlement lifecycle |
| Source-of-truth principle | VIOLATES — entitlement truth moved from Enrollment to Group |
| Billing Account / Payment Allocation evolution | DIFFICULT — Group would need full entitlement and financial context |
| Coupling | VERY HIGH — Group couples to financial and entitlement semantics |
| Governance consistency | INCONSISTENT with ADR-046 and ADR-047 |
| Operational realism | POOR — configuration teams do not manage entitlement lifecycle |

**Verdict:** REJECTED — contradicts ADR-046 and ADR-047.

### OPTION D — Finance Establishes Authoritative Financial Facts; Enrollment Determines Entitlement State According to Governed Rules

**Description:** Finance owns monetary truth and provides financial facts. Enrollment owns entitlement state and applies the entitlement-creation rule. Group provides configuration inputs.

**Evaluation:**

| Criterion | Assessment |
|---|---|
| DDD boundary integrity | PRESERVED — each BC maintains its own boundary |
| Existing ADRs | CONSISTENT with ADR-035, ADR-046, ADR-047, ADR-029, ADR-044 |
| Ownership clarity | CLEAR — Finance owns facts, Enrollment owns entitlement, Group provides input |
| Source-of-truth principle | PRESERVED — one source per concept |
| Billing Account / Payment Allocation evolution | SUPPORTED — ownership boundaries remain stable as new concepts are introduced |
| Coupling | LOW — BCs interact through governed integration contracts |
| Governance consistency | CONSISTENT with all ratified ADRs |
| Operational realism | STRONG — matches actual business operations |

**Verdict:** RECOMMENDED.

### OPTION E — Create a New Study Dues BC

**Description:** Create a new bounded context that owns the relationship between Finance and Enrollment, including the entitlement-creation rule.

**Evaluation:**

| Criterion | Assessment |
|---|---|
| DDD boundary integrity | UNCLEAR — introduces a new BC without clear evidence of a distinct ubiquitous language |
| Existing ADRs | NOT supported by any existing governance — no ADR establishes a Study Dues BC |
| Ownership clarity | POOR — creates a third owner for concepts already governed |
| Source-of-truth principle | VIOLATES — introduces a new source of truth for entitlement or financial facts |
| Billing Account / Payment Allocation evolution | UNCLEAR — may or may not help |
| Coupling | MEDIUM — introduces a mediating BC |
| Governance consistency | INCONSISTENT — no governance evidence supports this |
| Operational realism | UNCLEAR — no business evidence for a separate team/operation |

**Verdict:** REJECTED — no governance evidence supports creating a new BC.

---

## 20. Recommended Option

### 20.1 Recommendation

**OPTION D** is recommended.

### 20.2 Rationale

| Source | How It Supports Option D |
|---|---|
| ADR-035 (FROZEN) | Finance owns monetary truth — Option D preserves this |
| ADR-046 (RATIFIED) | Enrollment owns entitlement — Option D preserves this |
| ADR-047 (RATIFIED) | Group provides input, Enrollment owns/applies rule, Finance provides basis — Option D implements this exactly |
| ADR-029 (APPROVED) | Enrollment owns enrollment lifecycle — Option D preserves this |
| ADR-044 (RATIFIED) | Group owns operational pricing/configuration — Option D preserves this |
| STUDY_DUES_BUSINESS_TRUTH.md | 43 business rules — Option D is compatible with all |
| Integration Contract Governance Analysis | Identifies Finance → Enrollment fact flow — Option D provides the governance principle for that flow |

### 20.3 Why Option D and Not Others

- **Options A, B, C** contradict existing ratified ADRs (ADR-046, ADR-035, ADR-047)
- **Option E** has no governance evidence and introduces unnecessary complexity
- **Option D** preserves all existing bounded contexts, ownership decisions, and source-of-truth invariants

### 20.4 Existing Bounded Contexts Preserved

| BC | Ownership Preserved by Option D |
|---|---|
| Finance | Monetary truth, financial obligations, payment, invoice, refund |
| Enrollment | Entitlement truth, entitlement balance, consumption, carry-over, transfer, entitlement-creation rule application |
| Group | Operational pricing configuration, session configuration input |
| Attendance | Attendance records, attendance statuses |
| Books | Book catalog, book configuration, operational purchase history |
| Students | Student identity, guardian identity |
| Admission | Admission lifecycle |
| Program | Program configuration |
| Teacher | Teacher domain |

---

## 21. Board Resolution Proposal

> **PROPOSED RESOLUTION — Gate 1: Finance → Enrollment Integration Governance Principle**
>
> **Status:** PENDING — REQUIRES EXPLICIT BOARD APPROVAL
>
> ---
>
> **The Architecture Board is asked to decide:**
>
> **APPROVED / REJECTED / DEFERRED**
>
> ---
>
> **Decision:**
>
> The Architecture Board approves the governance principle that:
>
> **"Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."**
>
> ---
>
> **Clarifications:**
>
> 1. Finance remains authoritative for monetary truth (ADR-035).
> 2. Enrollment remains authoritative for entitlement truth (ADR-046).
> 3. Enrollment applies the ratified ADR-047 entitlement-creation rule using Group session-configuration input and Finance financial facts.
> 4. Group provides the relevant configuration input (session configuration, operational price).
> 5. Payment amount does not mathematically derive lesson count (ADR-047 B1).
> 6. No universal price → lesson formula is established (ADR-047 B1).
> 7. Deferred SD-026-D cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual) remain unresolved.
> 8. Gate 1 does not define technical integration mechanisms.
> 9. Future Integration Contract Governance must define the exact cross-boundary semantics.
> 10. No implementation authorization is granted by this decision.
> 11. Non-standard entitlement paths (bonus, trial/free, manual) remain deferred under ADR-047 / SD-026-D.
> 12. Standard paid entitlement requires an authoritative financial basis from Finance.
>
> ---
>
> **Board Decision Block:**
>
> | Field | Value |
> |---|---|
> | Status | PENDING |
> | Decision | [TO BE APPROVED / REJECTED / DEFERRED] |
> | Date | [TO BE RECORDED] |
> | Rationale | [TO BE RECORDED] |

---

## 22. Consequences

### 22.1 Positive Consequences

| Consequence | Explanation |
|---|---|
| Ownership remains clear | Finance owns facts, Enrollment owns entitlement, Group provides input |
| Finance boundary remains protected | Finance does not compute or manage entitlement |
| Enrollment remains authoritative for entitlement | Entitlement lifecycle stays in Enrollment |
| Group remains configuration provider | Group provides inputs without owning entitlement |
| No duplicate source of truth | Each concept has exactly one owner |
| Future integration can proceed | The governance principle provides a stable foundation for Integration Contract Governance |
| ADR-047 rule becomes operable | The entitlement-creation rule can be applied across BC boundaries under a ratified principle |
| Billing Account / Payment Allocation evolution supported | Ownership boundaries remain stable as new concepts are introduced |

### 22.2 Negative Consequences / Remaining Work

| Consequence | Explanation |
|---|---|
| Detailed integration semantics still require governance | Integration Contract Governance must define exact cross-boundary semantics |
| SD-026-D deferred cases remain | Partial payment, discount, refund, prepayment allocation, bonus, trial, manual paths require future governance |
| SD-017 remains open | Unjustified ABSENT behavior requires separate governance |
| SD-034 remains governance-required | Subject-change price difference requires separate governance |
| GD-1 remains unresolved | Billing cadence / period mechanics require separate governance |
| Technical integration design remains future work | Events, commands, APIs, payloads, schemas, brokers remain undecided |
| Billing Account remains deferred | Requires future governance |
| Payment Allocation remains deferred | Requires future governance |

### 22.3 Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Integration Contract Governance takes too long | MEDIUM | Board should prioritize Gate 1 approval to unblock |
| SD-026-D cases create ambiguity for V1 | MEDIUM | V1 can proceed with standard paid entitlement only; non-standard paths deferred |
| Future governance conflicts with Gate 1 principle | LOW | The principle is flexible enough to accommodate future governance decisions |
| Billing Account / Payment Allocation changes the model | LOW | Ownership boundaries remain stable; correlation identity may expand |

---

## 23. Non-Decisions

This proposal explicitly does NOT decide:

| Item | Status | Reason |
|---|---|---|
| Event names | NOT DECIDED | Implementation mechanism |
| Event payloads | NOT DECIDED | Implementation mechanism |
| Event schemas | NOT DECIDED | Implementation mechanism |
| Command vs Event | NOT DECIDED | Integration mechanism choice |
| API contracts | NOT DECIDED | Integration mechanism choice |
| Synchronous vs Asynchronous | NOT DECIDED | Integration mechanism choice |
| Message broker | NOT DECIDED | Infrastructure choice |
| Outbox / Inbox | NOT DECIDED | Infrastructure choice |
| Retry mechanism | NOT DECIDED | Implementation detail |
| Idempotency implementation | NOT DECIDED | Implementation detail |
| Consistency model | NOT DECIDED | Architecture decision |
| Transaction choreography | NOT DECIDED | Architecture decision |
| Database schema | NOT DECIDED | Implementation detail |
| Aggregate structure | NOT DECIDED | Implementation detail |
| Repository design | NOT DECIDED | Implementation detail |
| SD-026-D deferred cases | DEFERRED | Requires future governance |
| SD-017 (ABSENT behavior) | OPEN | Requires governance decision |
| SD-034 (price-difference calculation) | GOVERNANCE REQUIRED | Requires governance decision |
| GD-1 (billing cadence) | UNRESOLVED | Requires governance decision |
| Billing Account | DEFERRED | Known but deferred |
| Payment Allocation | DEFERRED | Known but deferred |
| Partial payment entitlement rule | DEFERRED (SD-026-D) | Requires future governance |
| Prepayment entitlement quantity | DEFERRED (SD-026-D) | Requires future governance |
| Refund → Entitlement mechanics | DEFERRED | Future integration contract |
| Invoice cancellation → Entitlement mechanics | DEFERRED | Future integration contract |
| Payment reversal | DEFERRED | Future governance |
| 1750 DA = 8 lessons as universal formula | NOT DECIDED | Business example only (ADR-047) |

---

## 24. Traceability

| Decision / Principle | Source ADR / Rule | Gate 1 Relevance | Status |
|---|---|---|---|
| Enrollment owns Lesson Entitlement | ADR-046 | Ownership basis for entitlement truth | RATIFIED |
| Fee → entitlement mapping rule | ADR-047 (SD-026-A/B/C) | Entitlement-creation rule and boundary | RATIFIED |
| Finance owns monetary truth | ADR-035 | Financial fact ownership | FROZEN |
| Enrollment owns enrollment lifecycle | ADR-029 | Enrollment scope, group assignment, subject enrollment | APPROVED |
| Attendance owns attendance records | ADR-032 | Attendance independence | APPROVED |
| Group owns operational pricing/config | ADR-044 | Configuration input ownership | RATIFIED |
| Books owns book catalog/config | ADR-044 | Book configuration ownership | RATIFIED |
| Finance → Enrollment principle | Gate 1 (this proposal) | Integration governance principle | PENDING |
| Partial payment → entitlement | SD-026-D | Deferred by ADR-047 | DEFERRED |
| Discount → entitlement | SD-026-D | Deferred by ADR-047 | DEFERRED |
| Refund → entitlement | SD-026-D / ADR-040 | Deferred by ADR-047 | DEFERRED |
| Prepayment allocation | SD-026-D | Deferred by ADR-047 | NOT DECIDED |
| Bonus / trial / manual entitlement | SD-026-D | Deferred by ADR-047 | NOT DECIDED |
| Unjustified ABSENT | SD-017 | Separate governance gate | OPEN |
| Subject-change price difference | SD-034 | Separate governance track | GOVERNANCE REQUIRED |
| Billing cadence / period mechanics | GD-1 | Separate governance gate | UNRESOLVED |
| Billing Account | SD-038 | Deferred | DEFERRED |
| Payment Allocation | SD-040 | Deferred | DEFERRED |

---

## 25. Approval Record

| Field | Value |
|---|---|
| Status | BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL |
| Decision | [TO BE APPROVED / REJECTED / DEFERRED] |
| Date | [TO BE RECORDED] |
| Rationale | [TO BE RECORDED] |
| Recorded by | [TO BE RECORDED] |

**Gate 1 has NOT been approved. This document is the proposal requiring explicit Board action.**

---

## 26. Next Governance Step

If Gate 1 is approved, the next governance step is:

**Integration Contract Governance Decision** — a future governance act that formalizes the exact business semantics of the Finance → Enrollment cross-boundary interaction.

This future act will:

- Define the exact business contract semantics for Finance → Enrollment
- Define the exact business contract semantics for Attendance → Enrollment
- Determine whether separate ADRs are needed for specific integration contracts
- Answer the Integration Contract Governance Analysis Board Questions (Section 17 of STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md)
- Resolve the MUST BE DECIDED items in the Integration Contract Governance Analysis

**This proposal does NOT authorize that next step.** The Board must explicitly authorize it after Gate 1 approval.

**Implementation, API design, event design, database design, and coding are NOT the next governance step.** They follow after Integration Contract Governance and Technical Design.

---

**Gate 1 Board Decision Proposal complete. No implementation was performed. No existing ADRs or governance documents were modified.**
