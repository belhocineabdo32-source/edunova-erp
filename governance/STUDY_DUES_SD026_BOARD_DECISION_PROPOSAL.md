# Study Dues — SD-026 Board Decision Proposal

**Document Type:** Governance — Architecture Board Decision Proposal
**Date:** 2026-09-14
**Status:** BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL
**Mode:** GOVERNANCE DECISION ONLY — NO IMPLEMENTATION
**Prerequisites:** STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md (BOARD-READY AFTER HARDENING), ADR-046 (RATIFIED), ADR-035 (FROZEN), ADR-044 (RATIFIED)

---

## 1. Decision Objective

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement. The SD-026 governance analysis has been completed and hardened for internal consistency.

This Board Decision Proposal presents four governance decisions to the Architecture Board:

| Decision | Title | Scope |
|---|---|---|
| **SD-026-A** | Source of Entitlement Count | What determines the number of lesson entitlements created |
| **SD-026-B** | Universal Price → Session Formula | Whether a universal mathematical formula converts payment to sessions |
| **SD-026-C** | Role of Payment Amount | Whether payment amount mathematically determines entitlement count |
| **SD-026-D** | Explicitly Deferred Entitlement Cases | Acknowledgment of unresolved cases deferred to future gates |

**This proposal does NOT:**
- Create an ADR
- Mark SD-026 as RATIFIED
- Implement code, APIs, events, schemas, or database structures
- Resolve partial payment, discount, refund, prepayment allocation, bonus, trial, or manual adjustment behaviors
- Modify ADR-046, ADR-035, ADR-044, or any other ratified decision
- Modify ADR_INDEX

---

## 2. Authoritative Baseline

The following decisions are RATIFIED or FROZEN and MUST NOT be reopened by this proposal.

### 2.1 Ownership Boundaries — Immutable

| Bounded Context | Authoritative For | Source | Status |
|---|---|---|---|
| **Enrollment** | Lesson Entitlement, Entitlement Balance, Entitlement Consumption, Carry-Over, Entitlement-creation rule, Enrollment lifecycle, Group Assignment, Subject Enrollment | ADR-046, ADR-029 | RATIFIED |
| **Finance** | FinancialContract, Invoice, Payment, Refund, Monetary Truth, Financial Settlement, Financial Obligation | ADR-035 | FROZEN |
| **Group / Academic Configuration** | Operational Pricing Configuration Inputs, Session Configuration for offering/period, Level, Subject, Book Requirements | ADR-044 | RATIFIED |
| **Attendance** | LearningSession, AttendanceRecord, Attendance Statuses (PRESENT/LATE/ABSENT/EXCUSED) | ADR-032 | APPROVED |
| **Books** | BookProduct, BookPackage, Book Configuration, Book Catalog, Operational Purchase History | ADR-044 | RATIFIED |

### 2.2 Cross-Cutting Invariants — Immutable

| Invariant | Source |
|---|---|
| Student ≠ Payer | SD-036, ADR-037 |
| Guardian ≠ Billing Account | SD-037, ADR-037 |
| Each concept has exactly one owner | DDD principle |
| No duplicate sources of truth | Architectural invariant |

### 2.3 Confirmed Business Truth — Preserved

| Rule | Status |
|---|---|
| SD-012: Standard paid entitlement requires authoritative financial basis | CONFIRMED |
| SD-013, SD-014: Entitlement is scoped to subject enrollment | CONFIRMED |
| SD-019: Prepayment is allowed | CONFIRMED |
| SD-020: Prepayment may cover multiple periods | CONFIRMED |
| SD-022: Unused entitlement carries over | CONFIRMED |
| SD-023: Carry-over across periods | CONFIRMED |
| SD-024: Session counts vary by period | CONFIRMED |
| SD-031: Group change transfers entitlement | CONFIRMED |
| SD-033: Subject change transfers applicable entitlement | CONFIRMED |

### 2.4 What Remains OPEN / DEFERRED / UNRESOLVED

| Item | Status |
|---|---|
| SD-026 — Fee → Entitlement Mapping (overall) | OPEN — this proposal |
| SD-017 — Unjustified ABSENT behavior | OPEN |
| SD-025 — Variable-session period charging | OPEN |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED |
| Billing Account | DEFERRED (SD-038) |
| Payment Allocation | DEFERRED (SD-040) |

### 2.5 Critical Constraint

The 1750 DA = 8 lessons relationship observed in MAS business evidence is a BUSINESS EXAMPLE, not a universal mathematical formula. This proposal MUST NOT promote this example into a governed invariant.

---

## 3. Proposed Governance Model

### 3.1 Model B — Recommended

**Model B: Group Configuration Inputs + Enrollment-Owned Entitlement Rule**

```
GROUP
  provides configuration inputs:
    - applicable session count for the offering/period
    - operational price for the offering/period
         │
         ▼
FINANCE
  establishes authoritative financial facts:
    - financial obligation
    - payment existence
    - payment amount
    - payment → enrollment association
         │
         ▼
ENROLLMENT
  owns and applies the governed entitlement-creation rule:
    - reads Group configuration inputs
    - receives financial fact from Finance
    - creates lesson entitlement with session count
    - manages entitlement lifecycle
         │
         ▼
LESSON ENTITLEMENT
  - session count for subject enrollment
  - consumed by attendance
  - carried over across periods
  - transferred on group/subject change
```

### 3.2 Conceptual Boundary — Precise

| Boundary | Role |
|---|---|
| **Group** | Provides operational configuration inputs: applicable session count, operational price for the relevant offering/period |
| **Finance** | Establishes authoritative financial facts: financial obligation, payment existence, payment amount |
| **Enrollment** | Owns and applies the governed entitlement-creation rule using Group configuration inputs and Finance financial facts |

### 3.3 What Model B Does NOT Mean

| Incorrect Formulation | Why It Is Wrong |
|---|---|
| "Group owns the payment-to-session mapping" | Group provides inputs; Enrollment owns the rule |
| "Group determines entitlement count" | Group provides session configuration input; Enrollment applies the rule |
| "Price determines sessions" | Group provides price as configuration input; entitlement count comes from session configuration |
| "Payment amount determines sessions" | Payment confirms financial basis; entitlement count comes from configuration input |
| "Finance computes entitlement" | Finance owns monetary truth, not session counts |

---

## 4. Board Decision SD-026-A: Source of Entitlement Count

### 4.1 Title

**Source of Entitlement Count**

### 4.2 Question

What should determine the number of lesson entitlements created for a standard paid subject enrollment?

### 4.3 Context

When a valid payment exists for a subject enrollment, the entitlement-creation rule must produce a session count. This session count determines how many lessons the student is authorized to attend.

The session count must come from a governed source. The payment amount alone should not mathematically derive the count, because different Groups may have different session configurations and prices for the same course.

### 4.4 Options

| Option | Description | Governance Implication |
|---|---|---|
| **A1 — APPROVE RECOMMENDED** | The entitlement count is determined using the applicable Group session-configuration input for the relevant offering/period, while Enrollment owns and applies the entitlement-creation rule. Group configuration = INPUT. Enrollment rule = OWNER/APPLIER. | Supports ADR-044 (Group provides configuration inputs) and ADR-046 (Enrollment owns entitlement and its rule). Consistent with MAS evidence. |
| **A2 — REJECT / REQUEST ALTERNATIVE** | Board rejects A1 and requests a different source for the entitlement count. | Board must specify alternative. |
| **A3 — DEFER** | Board defers this decision to a future governance gate. | Entitlement creation cannot proceed until this is decided. |

### 4.5 Recommended Decision

**A1 — APPROVE RECOMMENDED**

### 4.6 Rationale

- **ADR-046 (RATIFIED):** Enrollment owns Lesson Entitlement. The entitlement-creation rule determines how entitlement comes into existence. Therefore, Enrollment owns and applies this rule.
- **ADR-044 (RATIFIED):** Group owns operational pricing/configuration. Group provides the session configuration input that the entitlement-creation rule uses.
- **ADR-035 (FROZEN):** Finance owns monetary truth. Finance establishes the financial fact (payment exists, payment amount). Finance does NOT compute entitlement count.
- **MAS Evidence:** Different Groups have different session counts and prices (8/2500, 12/3500, 4/1800). The entitlement count varies by Group configuration, not by a universal formula.
- **1750 DA = 8 lessons:** This is a business example, not a universal formula. It must not become the basis for a fixed source of entitlement count.

### 4.7 What This Decision Does NOT Decide

- Whether partial payment creates entitlement (OPEN)
- Whether discounts affect entitlement (OPEN)
- Whether refunds affect entitlement (OPEN)
- The exact entitlement count for prepayment across multiple periods (NOT DECIDED)
- Bonus/trial/manual entitlement paths (NOT DECIDED)
- The mechanics of how Group configuration is referenced (implementation — not governance)

---

## 5. Board Decision SD-026-B: Universal Price → Session Formula

### 5.1 Title

**Universal Price → Session Formula**

### 5.2 Question

Should EduNova define a universal mathematical formula converting payment amount into lesson-session count?

### 5.3 Context

The historical MAS example shows 1750 DA corresponding to 8 lessons. However, MAS later adopted different prices for different Groups (2500 DA / 8 sessions, 3500 DA / 12 sessions, 1800 DA / 4 sessions). There is no consistent price-per-session ratio across Groups.

### 5.4 Options

| Option | Description | Governance Implication |
|---|---|---|
| **B1 — APPROVE** | No universal price → session formula. Entitlement count comes from Group configuration input, not from a mathematical derivation of payment amount. | Consistent with MAS evidence and ADR-044. Preserves Group's configuration authority. |
| **B2 — REJECT / REQUEST FORMULA** | Board requests a universal formula (e.g., payment ÷ rate = sessions). | Would require a universal rate; conflicts with per-Group pricing flexibility. |
| **B3 — DEFER** | Board defers this decision. | Leaves the question open; may block entitlement creation. |

### 5.5 Recommended Decision

**B1 — APPROVE**

### 5.6 Rationale

- **MAS Evidence:** Different Groups have different price/session ratios. No universal ratio exists.
  - A1 Morning: 2500 DA / 8 sessions = 312.5 DA/session
  - A1 Intensive: 3500 DA / 12 sessions = 291.7 DA/session
  - A1 Weekend: 1800 DA / 4 sessions = 450 DA/session
- **Variable periods:** August may have 6 sessions while September has 8, with the same monthly payment. A fixed formula cannot accommodate this.
- **ADR-044:** Group owns operational pricing. A universal formula would override Group's per-Group configuration authority.
- **1750 DA = 8 lessons:** This is one example from one period at one school. It must not become a universal formula.

### 5.7 What This Decision Does NOT Decide

- This decision does NOT determine how partial payments, discounts, or refunds affect entitlement
- This decision does NOT prevent a future school-wide policy from establishing a rate — that would be a separate governance decision
- This decision does not preclude a future separately governed pricing or entitlement formula, should the Architecture Board explicitly approve one

---

## 6. Board Decision SD-026-C: Role of Payment Amount

### 6.1 Title

**Role of Payment Amount**

### 6.2 Question

Does payment amount mathematically determine entitlement count?

### 6.3 Context

Payment is the financial basis for standard paid entitlement creation (SD-012). The question is whether the payment AMOUNT itself is the mathematical source of the entitlement SESSION COUNT, or whether it serves a different role.

### 6.4 Options

| Option | Description | Governance Implication |
|---|---|---|
| **C1 — APPROVE** | Payment establishes an authoritative financial basis/fact. The entitlement count is determined by the governed entitlement-creation rule using applicable Group configuration inputs. Payment amount confirms the financial basis but does NOT mathematically derive the session count. | Clean separation: Finance provides financial fact, Group provides configuration input, Enrollment owns/applies the rule. |
| **C2 — REJECT / REQUEST ALTERNATIVE** | Board determines that payment amount should mathematically derive entitlement count. | Would require Finance to own or co-own entitlement count; conflicts with ADR-035 and ADR-046. |
| **C3 — DEFER** | Board defers this decision. | Leaves the role of payment amount ambiguous. |

### 6.5 Recommended Decision

**C1 — APPROVE**

### 6.6 Rationale

- **ADR-035 (FROZEN):** Finance owns monetary truth. Payment amount is a monetary fact. Finance should not compute session counts.
- **ADR-046 (RATIFIED):** Enrollment owns entitlement. The entitlement count is an Enrollment concern.
- **ADR-044 (RATIFIED):** Group provides configuration inputs. The session count comes from Group's configuration.
- **Variable periods:** Same payment amount (2500 DA) for different session counts (6 in August, 8 in September) proves payment amount is not the mathematical source of session count.
- **MAS Evidence:** Owner explicitly states "Payment is linked to session count only" — the linkage is through configuration, not through a mathematical formula.

### 6.7 Scoping Statement

**This decision is deliberately scoped to standard full-payment entitlement creation.** The following are NOT decided by this option:

| Case | Status | Reason |
|---|---|---|
| Partial payment → entitlement | NOT DECIDED | No MAS evidence; requires separate governance |
| Discount → entitlement | NOT DECIDED | No MAS evidence; requires separate governance |
| Refund → entitlement | NOT DECIDED | Interacts with ADR-040; requires separate governance |
| Minimum payment threshold | NOT DECIDED | No MAS evidence; requires separate governance |
| Prepayment across multiple periods | NOT DECIDED | Entitlement allocation across periods requires separate governance |
| Bonus / trial / manual adjustment | NOT DECIDED | Non-standard paths; require separate governance |

---

## 7. Board Decision SD-026-D: Explicitly Deferred Entitlement Cases

### 7.1 Title

**Explicitly Deferred Entitlement Cases**

### 7.2 Question

Which entitlement sub-cases are explicitly deferred to future governance gates and are NOT resolved by the approval of SD-026-A, SD-026-B, and SD-026-C?

### 7.3 Recommended Decision

The Board explicitly acknowledges that the following cases remain outside the current SD-026 decision and are NOT resolved by approval of SD-026-A/B/C:

### 7.4 Deferred Cases Table

| # | Case | Current Status | Disposition |
|---|---|---|---|
| 1 | Partial payment → entitlement behavior | OPEN | DEFER to V1.1 governance gate |
| 2 | Discount → entitlement effect | OPEN | DEFER to V1.1 governance gate |
| 3 | Refund → entitlement effect | OPEN | DEFER to V1.1 governance gate (after ADR-040 refund semantics are clear) |
| 4 | Multi-period prepayment entitlement quantity/allocation | NOT DECIDED | DEFER — exact entitlement count for multi-period prepayment requires governance decision |
| 5 | Bonus entitlement paths | NOT DECIDED | DEFER to future governance |
| 6 | Trial / free entitlement paths | NOT DECIDED | DEFER to future governance |
| 7 | Manual entitlement adjustment paths | NOT DECIDED | DEFER to future governance |
| 8 | Carry-over limits / mechanics (where still unresolved) | OPEN | DEFER — exact limits/mechanics remain subject to future governance decision under Enrollment ownership |
| 9 | Minimum payment threshold for entitlement | OPEN | DEFER to future governance |
| 10 | Unjustified absence → entitlement behavior | OPEN (SD-017) | DEFER to SD-017 governance gate |
| 11 | Variable-session period charging rule | OPEN (SD-025) | DEFER to SD-025 governance gate |
| 12 | Subject-change price-difference calculation | GOVERNANCE REQUIRED (SD-034) | DEFER to separate governance track |
| 13 | GD-1 billing cadence / period mechanics | UNRESOLVED | DEFER to GD-1 governance gate |
| 14 | Billing Account interaction with entitlement | DEFERRED (SD-038) | DEFERRED — remains deferred |
| 15 | Payment Allocation interaction with entitlement | DEFERRED (SD-040) | DEFERRED — remains deferred |

### 7.5 Options

| Option | Description |
|---|---|
| **D1 — APPROVE DEFERMENT** | Board acknowledges the above cases are deferred and NOT resolved by SD-026-A/B/C approval. |
| **D2 — REQUEST ADDITIONAL GOVERNANCE NOW** | Board requires some or all of the above cases to be resolved before SD-026 can be approved. |
| **D3 — DEFER THE ENTIRE SD-026 DECISION** | Board defers all of SD-026 (A/B/C/D) to a future governance gate. |

### 7.6 Recommended Decision

**D1 — APPROVE DEFERMENT**

### 7.7 Rationale

- The SD-026 analysis establishes the general architectural principle for entitlement creation
- The deferred cases involve specific business-rule behaviors that require additional owner input and governance discussion
- Approving the general principle now does NOT prevent future resolution of the deferred cases
- Deferring the entire SD-026 decision (D3) would block entitlement creation and Session Wallet implementation without governance benefit

---

## 8. Important Distinction

The Board must distinguish between:

**Decision about the source of entitlement count** (SD-026-A/B/C):
- What is the governed source of the session count?
- Is there a universal formula?
- What role does payment amount play?

**Decision about how every payment scenario behaves** (NOT part of SD-026):
- What happens with partial payment?
- What happens with discounts?
- What happens with refunds?
- What happens with prepayment across periods?

Approval of SD-026-A/B/C establishes the general principle. It does NOT decide every payment scenario. The Board may approve the principle and defer the scenario-specific behaviors to future governance gates.

---

## 9. Scenario Status Table

| Scenario | Current Status | Included in SD-026 Decision? |
|---|---|---|
| **S1** — Standard full payment | CONFIRMED | YES — standard paid entitlement follows the governed rule |
| **S2** — Variable/reduced period | SD-024 CONFIRMED: session counts may vary by period. SD-026-A PENDING: Group configuration as the governed source of entitlement count is not yet decided. | YES, only at principle level — IF SD-026-A is approved, session count would vary by Group configuration input |
| **S3** — Prepayment for multiple periods | NOT DECIDED | NO — exact entitlement count for multi-period prepayment requires separate governance |
| **S4** — Partial payment | NOT DECIDED | NO — requires separate governance |
| **S5** — Discount | NOT DECIDED | NO — requires separate governance |
| **S6** — Carry-over | CONFIRMED business truth (SD-022, SD-023); mechanics may remain open | YES only at ownership/principle level — Carry-Over belongs to Enrollment (ADR-046) |
| **S7** — Group change | CONFIRMED (SD-031) | YES — entitlement transfers as-is |
| **S8** — Subject change | CONFIRMED transfer principle (SD-033); price difference open (SD-034) | YES only at transfer principle — entitlement transfers; price difference is separate |
| **S9** — Bonus | NOT DECIDED | NO — non-standard entitlement path; requires separate governance |
| **S10** — Manual adjustment | NOT DECIDED | NO — non-standard entitlement path; requires separate governance |
| **S11** — Refund | NOT DECIDED | NO — requires separate governance |
| **S12** — Multiple subjects | CONFIRMED (SD-003, SD-004) | YES — entitlement-creation rule applies per subject enrollment |

---

## 10. Invariant Decision Impact

If the Board approves SD-026-A, SD-026-B, and SD-026-C, the following invariants from the SD-026 analysis would be established as governed principles. This table shows the expected conceptual impact. The invariants are NOT marked as ratified in advance — they become governed principles upon Board approval.

| Invariant | Current Text | Impact of Approval |
|---|---|---|
| **INV-01** | A standard paid entitlement requires an authoritative financial basis from Finance | PRESERVED — no change |
| **INV-02** | Entitlement is a session count, not a monetary amount | STRENGTHENED — session count follows the governed configuration/rule |
| **INV-03** | Entitlement is scoped to subject enrollment | PRESERVED — no change |
| **INV-04** | Entitlement creation requires an authoritative financial fact from Finance | PRESERVED — no change |
| **INV-05** | The entitlement-creation rule is owned and applied by Enrollment | STRENGTHENED — Board confirms Enrollment as owner/applier of the rule |
| **INV-06** | The governed rule is applied according to applicable financial basis and configuration rules | PRESERVED — no change |
| **INV-07** | Carry-over is separate from entitlement creation | PRESERVED — no change |
| **INV-08** | Group transfer preserves entitlement as-is | PRESERVED — no change |
| **INV-09** | Subject transfer preserves entitlement as-is | PRESERVED — no change |
| **INV-10** | Finance does NOT own entitlement count or the entitlement-creation rule | STRENGTHENED — Board confirms Finance is not the source of entitlement count |
| **INV-11** | Entitlement count may vary by Group configuration inputs and period | STRENGTHENED — Board confirms Group configuration as the input source |
| **INV-12** | No duplicate source of truth for entitlement count | PRESERVED — no change |

**Note:** Approval of SD-026-A/B/C does NOT establish the possible invariants INV-P1 through INV-P4 (partial payment, discount, refund, minimum threshold). Those remain OPEN.

---

## 11. Business Consequences

### 11.1 Positive Consequences of Approving the Recommended Model

| Consequence | Explanation |
|---|---|
| **No universal price/session formula** | Avoids hard-coding 1750 DA = 8 lessons or any fixed rate as a system-wide rule |
| **Preserves BC boundaries** | Group provides inputs, Finance provides facts, Enrollment owns the rule — no boundary violations |
| **Per-Group flexibility** | Different Groups can have different session counts and prices without system changes |
| **Monetary truth stays in Finance** | Finance does not compute session counts; maintains clean ownership |
| **Entitlement truth stays in Enrollment** | Enrollment owns the complete entitlement lifecycle |
| **Supports future evolution** | New pricing models, new session configurations, new Group types can be added without changing the governance model |
| **Consistent with MAS evidence** | Reflects the actual MAS business model where Groups have independent configurations |

### 11.2 Constraints That Remain

| Constraint | Status | Required Action |
|---|---|---|
| Partial payment behavior requires governance | OPEN | Future governance gate |
| Prepayment allocation requires governance | NOT DECIDED | Future governance gate |
| Discount effect on entitlement requires governance | OPEN | Future governance gate |
| Refund effect on entitlement requires governance | OPEN | Future governance gate |
| Non-standard entitlement paths require governance | NOT DECIDED | Future governance gate |
| Billing Account expansion remains separate | DEFERRED | SD-038 |
| Payment Allocation expansion remains separate | DEFERRED | SD-040 |

---

## 12. What This Board Proposal Does NOT Decide

This proposal explicitly does NOT decide:

### 12.1 Technical Implementation

- Database schema or aggregate design beyond already ratified ownership
- Repository design
- API design
- Command design
- Event design
- Event payloads or schemas
- Integration mechanism (sync/async, broker, outbox/inbox)
- Transaction choreography
- Retry or idempotency implementation
- Migration strategy
- UI design
- Reporting implementation

### 12.2 Business Rules

- Partial payment → entitlement behavior
- Discount → entitlement effect
- Refund → entitlement effect
- Multi-period prepayment entitlement quantity/allocation
- Bonus entitlement quantity
- Trial / free entitlement rules
- Manual adjustment rules
- Carry-over limits / mechanics (where still open)
- Minimum payment threshold
- Unjustified absence behavior (SD-017)
- Variable-session period charging (SD-025)
- Subject-change price-difference calculation (SD-034)
- GD-1 billing cadence mechanics
- Billing Account interaction (SD-038)
- Payment Allocation interaction (SD-040)

### 12.3 Governance Actions

- Creation of a new ADR (the Board may later decide whether a formal ADR is required)
- Modification of ADR_INDEX
- Ratification of SD-026 (this proposal prepares for ratification but does not perform it)

---

## 13. Relation to Gate 1

The Gate 1 principle established by the Finance → Enrollment Governance Analysis and Board Decision Proposal is:

> **Finance establishes authoritative financial facts.**
> **Enrollment determines entitlement state according to governed rules.**

SD-026 adds the governance decision about the source/input used by the entitlement rule:

> **Group provides configuration inputs (session count, operational price).**
> **Finance establishes the authoritative financial fact (payment).**
> **Enrollment owns and applies the entitlement-creation rule.**

This proposal does NOT redefine Gate 1. It extends Gate 1 by specifying the configuration input source for the entitlement-creation rule.

---

## 14. Relation to ADR-046

This proposal implements NO ownership change to ADR-046.

ADR-046 remains the authoritative ownership decision:

> **Enrollment BC owns Lesson Entitlement and its lifecycle.**

SD-026 operates entirely within ADR-046's ownership boundary. It specifies HOW Enrollment creates entitlement (using Group configuration inputs and Finance financial facts), not WHO owns entitlement (Enrollment — per ADR-046).

---

## 15. Proposed Architecture Board Resolution

The following is the proposed Board Resolution with explicit decision slots. The Board fills in each slot. The recommended decisions are provided separately for reference.

### 15.1 Decision Slots

```
╔══════════════════════════════════════════════════════════════════════════╗
║                    ARCHITECTURE BOARD RESOLUTION                       ║
║                    SD-026 — Fee → Entitlement Mapping                  ║
║                                                                        ║
║  SD-026-A: Source of Entitlement Count                                 ║
║  [  ] A1 — APPROVE RECOMMENDED                                        ║
║  [  ] A2 — REJECT / REQUEST ALTERNATIVE                               ║
║  [  ] A3 — DEFER                                                      ║
║                                                                        ║
║  SD-026-B: Universal Price → Session Formula                           ║
║  [  ] B1 — APPROVE (no universal formula)                             ║
║  [  ] B2 — REJECT / REQUEST FORMULA                                   ║
║  [  ] B3 — DEFER                                                      ║
║                                                                        ║
║  SD-026-C: Role of Payment Amount                                      ║
║  [  ] C1 — APPROVE (payment confirms basis, does not derive count)    ║
║  [  ] C2 — REJECT / REQUEST ALTERNATIVE                               ║
║  [  ] C3 — DEFER                                                      ║
║                                                                        ║
║  SD-026-D: Explicitly Deferred Cases                                   ║
║  [  ] D1 — APPROVE DEFERMENT                                          ║
║  [  ] D2 — REQUEST ADDITIONAL GOVERNANCE NOW                          ║
║  [  ] D3 — DEFER THE ENTIRE SD-026 DECISION                           ║
║                                                                        ║
║  Board Notes:                                                          ║
║  ________________________________________________________________      ║
║  ________________________________________________________________      ║
║  ________________________________________________________________      ║
║                                                                        ║
║  Date: ________________                                                ║
║  Signature: ________________                                           ║
╚══════════════════════════════════════════════════════════════════════════╝
```

### 15.2 Recommended Resolution (For Reference — NOT the Board's Decision)

```
╔══════════════════════════════════════════════════════════════════════════╗
║                  RECOMMENDED RESOLUTION (not decided)                   ║
║                                                                        ║
║  SD-026-A: A1 — APPROVE                                                ║
║    Group provides session-configuration input for the relevant          ║
║    offering/period. Enrollment owns and applies the entitlement-        ║
║    creation rule.                                                       ║
║                                                                        ║
║  SD-026-B: B1 — APPROVE                                                ║
║    No universal price → session mathematical formula.                   ║
║    Entitlement count comes from Group configuration input.              ║
║                                                                        ║
║  SD-026-C: C1 — APPROVE                                                ║
║    Payment amount confirms financial basis. It does NOT                 ║
║    mathematically derive entitlement session count.                     ║
║                                                                        ║
║  SD-026-D: D1 — APPROVE DEFERMENT                                      ║
║    Partial payment, discount, refund, prepayment allocation,            ║
║    bonus, trial, manual adjustment, and other deferred cases            ║
║    are NOT resolved by this decision and remain OPEN/DEFERRED.          ║
║                                                                        ║
╚══════════════════════════════════════════════════════════════════════════╝
```

### 15.3 If All Recommended Decisions Are Approved

If the Board approves A1 + B1 + C1 + D1, the following governance state results:

| Aspect | Governance State |
|---|---|
| Source of entitlement count | Group configuration input (per offering/period) |
| Entitlement rule owner | Enrollment |
| Financial fact provider | Finance |
| Universal formula | Does not exist |
| Payment amount role | Confirms financial basis; does not derive session count |
| SD-026 overall | APPROVED at principle level; specific scenarios deferred |
| Next step | Finance → Enrollment Integration Contract Governance may proceed after the required Gate 1 governance approval and SD-026 approval are both recorded |

### 15.4 Post-Decision Actions

| Action | Owner | Prerequisite |
|---|---|---|
| Record Board decision in governance log | Governance | Board approval |
| Determine whether formal ADR is required | Architecture Board | Board approval |
| Proceed with Integration Contract governance (Finance → Enrollment) | Architecture | SD-026 approval + Gate 1 approval |
| Resolve deferred cases in future governance gates | Governance | Owner input and Board schedule |

---

## 16. Explicit Non-Decisions

This Board Decision Proposal explicitly DOES NOT decide the following. Each is called out to prevent accidental resolution.

| # | Non-Decision | Status | Reason |
|---|---|---|---|
| ND-1 | 1750 DA = 8 lessons as a universal formula | NOT DECIDED | Business example, not governance rule |
| ND-2 | Any fixed payment-to-lesson ratio | NOT DECIDED | No universal formula exists |
| ND-3 | Partial payment → entitlement behavior | NOT DECIDED | OPEN; deferred by SD-026-D |
| ND-4 | Discount → entitlement effect | NOT DECIDED | OPEN; deferred by SD-026-D |
| ND-5 | Refund → entitlement effect | NOT DECIDED | OPEN; deferred by SD-026-D |
| ND-6 | Unjustified absence → entitlement behavior | NOT DECIDED | SD-017 OPEN |
| ND-7 | Maximum carry-over limit | NOT DECIDED | School policy configuration |
| ND-8 | Minimum payment threshold for entitlement | NOT DECIDED | OPEN; deferred by SD-026-D |
| ND-9 | GD-1 billing cadence mechanics | NOT DECIDED | GD-1 UNRESOLVED |
| ND-10 | Billing Account interaction with entitlement | NOT DECIDED | SD-038 DEFERRED |
| ND-11 | Payment Allocation interaction with entitlement | NOT DECIDED | SD-040 DEFERRED |
| ND-12 | SD-034 subject-change price difference mechanism | NOT DECIDED | GOVERNANCE REQUIRED |
| ND-13 | Integration mechanism (events, commands, APIs, payloads) | NOT DECIDED | DOWNSTREAM decision |
| ND-14 | Entitlement expiration or validity period | NOT DECIDED | No MAS evidence |
| ND-15 | Entitlement can be negative | NOT DECIDED | OPEN |
| ND-16 | Entitlement for a period with zero sessions | NOT DECIDED | Edge case |
| ND-17 | Entitlement when student is newly enrolled mid-period | NOT DECIDED | OPEN |
| ND-18 | Entitlement when enrollment is cancelled mid-period | NOT DECIDED | OPEN |
| ND-19 | Entitlement when Group configuration changes mid-period | NOT DECIDED | OPEN |
| ND-20 | Entitlement when student transfers groups mid-period | NOT DECIDED | SD-031 covers transfer; timing is OPEN |
| ND-21 | Entitlement when payment is reversed | NOT DECIDED | OUT OF SCOPE |
| ND-22 | Entitlement when invoice is cancelled | NOT DECIDED | OPEN |
| ND-23 | Entitlement for trial periods or free lessons | NOT DECIDED | Future governance |
| ND-24 | Entitlement for multiple subjects from single payment | NOT DECIDED | SD-010 DEFERRED |
| ND-25 | Database schema | NOT DECIDED | Implementation |
| ND-26 | Aggregate design | NOT DECIDED | Implementation |
| ND-27 | API design | NOT DECIDED | Implementation |
| ND-28 | Event design / payloads | NOT DECIDED | Implementation |
| ND-29 | Integration mechanism | NOT DECIDED | Implementation |
| ND-30 | Transaction choreography | NOT DECIDED | Implementation |

---

## Final Status

```
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                        ║
║   BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL  ║
║                                                                        ║
║   SD-026 (Fee → Lesson Entitlement Mapping)                            ║
║   Four governance decisions presented to the Board:                    ║
║                                                                        ║
║   SD-026-A: Source of Entitlement Count                                ║
║   SD-026-B: Universal Price → Session Formula                          ║
║   SD-026-C: Role of Payment Amount                                     ║
║   SD-026-D: Explicitly Deferred Cases                                  ║
║                                                                        ║
║   Recommended: A1 + B1 + C1 + D1                                      ║
║   Model B: RECOMMENDED (not ratified)                                  ║
║   SD-026: PENDING BOARD DECISION (not ratified)                        ║
║   No implementation authorized                                          ║
║   No ADR created                                                       ║
║                                                                        ║
╚══════════════════════════════════════════════════════════════════════════╝
```
