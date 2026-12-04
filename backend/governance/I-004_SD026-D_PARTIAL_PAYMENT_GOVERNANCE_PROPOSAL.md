# SD-026-D: Partial Payment Governance Proposal

Governance Decision Proposal for I-004 Path B Dependency Resolution

---

## 1. Metadata

| Field | Value |
|---|---|
| Document Type | Governance Decision Proposal |
| Identifier | I-004-SD026D-PARTIAL-PAYMENT |
| Scope | Governance treatment of partial payment with respect to standard paid Lesson Entitlement sufficiency |
| Status | PROPOSAL — REQUIRES GOVERNANCE DECISION |
| Decision Authority | Project Owner — Operative Architecture Authority |
| Authority Basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` |
| I-004 Path | Path B (SD-026-D dependency must be resolved first) |
| Implementation Authorization | NOT AUTHORIZED |
| Created | 2026-09-15 |
| Version | 1.0 |
| Blocked By | None (this IS the blocking governance decision) |
| Blocks | I-004 Sufficiency Predicate (Decision 1) |

---

## 2. Executive Summary

I-004 Decision 0 selected **Path B**, establishing that the relevant SD-026-D dependency must be resolved before I-004 can return to Sufficiency Governance.

SD-026-D is the single remaining deferred sub-case from I-004's perspective that directly blocks the Sufficiency Predicate. All other SD-026-D sub-cases — discounts, refunds, reversals, cancellation effects, multi-period prepayment, bonus/trial/manual entitlement paths — are deferred to separate future governance decisions and do NOT block I-004.

This document proposes the decision surface for the SD-026-D partial payment question. It presents governance models neutrally, analyzes scenarios, and identifies what remains unresolved. **This document does NOT decide the outcome.**

---

## 3. Governance History / Authority Chain

```
Governance Authority Decision
        │
        ▼
Project Owner = Operative Architecture Authority
        │
        ▼
I-004 Decision 0
        │
        ▼
PATH B selected
        │
        ▼
SD-026-D Partial Payment Governance  ← YOU ARE HERE
        │
        ▼
Future Sufficiency Governance (I-004 Decision 1)
        │
        ▼
Sufficiency Predicate finalized
        │
        ▼
I-004 Implementation (future, separate authorization)
```

---

## 4. Problem Statement

The I-004 Sufficiency Predicate determines when Finance's financial facts are sufficient for Enrollment to create a LessonEntitlement. The predicate requires a governed rule for partial payment.

Currently:

- SD-026-A establishes that a **PAID** invoice carries sufficient financial facts for I-004
- SD-026-A marks **PARTIALLY_PAID** invoices as **OUTSIDE CURRENT SUFFICIENCY DECISION**
- A valid payment can be recorded (PaymentRecorded) against an invoice that remains in PARTIALLY_PAID state
- The entitlement consequence of this payment fact is **governance-undecided**

Without a governance decision on partial payment treatment, the Sufficiency Predicate cannot be finalized. The predicate is blocked because it cannot determine whether:

1. A PaymentRecorded event against a PARTIALLY_PAID invoice constitutes sufficient financial basis for entitlement, OR
2. Only a PAID invoice state constitutes sufficient financial basis, OR
3. Some other governed condition determines sufficiency in partial-payment scenarios

This is the precise governance gap that SD-026-D must fill.

---

## 5. Fixed Governance Facts

The following are already-ratified decisions relevant to this question. None may be altered by this proposal.

| # | Decision | Source | Relevance |
|---|---|---|---|
| 1 | Enrollment owns Lesson Entitlement and its lifecycle | ADR-046 | Entitlement creation is Enrollment's authority |
| 2 | Finance owns monetary truth | ADR-035 | Payment amounts and invoice financial state are Finance's authority |
| 3 | Enrollment applies the governed fee → entitlement mapping | ADR-047 | Sufficiency Predicate is Enrollment's governed rule |
| 4 | Group/session configuration is relevant input | SD-026-A | Not directly relevant to partial payment sufficiency |
| 5 | No universal price → lesson/session mathematical formula | SD-026-B | Payment amount does not derive lesson count |
| 6 | Payment amount does not mathematically derive lesson count | SD-026-C | Amount → lesson derivation is prohibited |
| 7 | Partial Payment treatment is DEFERRED | SD-026-D | This proposal addresses that deferral |
| 8 | Finance supplies authoritative financial facts; Enrollment determines entitlement state | Gate 1 | Separation of financial truth and entitlement decision |
| 9 | Cross-BC facts must not transfer ownership of business truth | Integration Contract Governance | Financial facts remain Finance's truth; entitlement remains Enrollment's truth |
| 10 | Path B selected; SD-026-D dependency must be resolved first | I-004 Decision 0 | This proposal is on the Path B critical path |

---

## 6. Definitions

The following definitions are derived from repository evidence. Where a definition is not formally established by an existing ratified decision, it is marked accordingly.

### 6.1 Payment

A recorded monetary transaction against a specific financial obligation (invoice). Represented in the architecture as a `PaymentRecord` event carrying payment amount, payment method, invoice reference, and timestamp.

**Status:** ESTABLISHED (ADR-035, Integration Contract, I-001 PaymentRecorded event)

### 6.2 Partial Payment

A valid payment whose monetary amount is less than the total outstanding financial amount of the associated invoice/obligation at the time the payment is recorded.

**Status:** GOVERNANCE DEFINITION REQUIRED — The repository establishes that a PARTIALLY_PAID invoice state exists and that SD-026-A marks it OUTSIDE CURRENT SUFFICIENCY DECISION. However, the precise governance definition of "partial payment" (particularly its relationship to the invoice state transition and to cumulative payment tracking) is not formally established.

**Note:** This proposal uses "partial payment" to mean a single payment event whose amount is less than the outstanding financial amount. The treatment of cumulative partial payments across multiple events is analyzed separately (see Section 9).

### 6.3 Financial Basis

The financial foundation upon which a sufficiency determination may be made. In the I-004 architecture, the financial basis consists of Finance's authoritative financial facts (payment records, invoice state, monetary amounts) as supplied to Enrollment via the governed cross-BC integration.

**Status:** GOVERNANCE DEFINITION REQUIRED — The term "financial basis" is used in this proposal to name the conceptual layer between Finance's monetary truth and Enrollment's sufficiency determination. It is not a separately ratified governance concept. Its use here is PROPOSED.

### 6.4 Sufficiency

The governed condition under which Finance's financial facts are considered sufficient for Enrollment to create a LessonEntitlement. The Sufficiency Predicate is the formalization of this concept for I-004.

**Status:** ESTABLISHED as a governance concept (I-001, I-004). The specific predicate is BLOCKED by this proposal.

### 6.5 Standard Paid Lesson Entitlement

A LessonEntitlement created on the basis of a financial payment, as distinct from trial, bonus, manual, or prepayment-based entitlement. This proposal addresses ONLY the standard paid path.

**Status:** PARTIALLY ESTABLISHED — I-001 establishes PaymentRecorded → createLessonEntitlement as the standard path. The scope limitation to "standard paid" is applied by this proposal to constrain the governance question.

---

## 7. Governance Question

**When a valid payment is recorded but the payment is less than the financial amount associated with the relevant obligation/invoice, what is the governance treatment of that partial payment with respect to standard paid Lesson Entitlement sufficiency?**

This question is currently DEFERRED under SD-026-D. This proposal presents the decision surface. The authority must decide the answer.

---

## 8. Governance Models

Three governance models are presented. They are not ranked, scored, or recommended. Each is analyzed for its governance implications.

---

### MODEL A: Partial Payment Is NOT Sufficient

**Meaning:**
A partial payment — a payment whose amount is less than the outstanding financial amount — does NOT constitute sufficient financial basis for standard paid LessonEntitlement creation, regardless of invoice state or any other condition.

**What it permits:**
- Entitlement creation only upon full financial settlement (invoice state PAID or equivalent fully-paid financial fact)
- Clear, simple sufficiency rule: Is the obligation fully paid? Yes → sufficient. No → not sufficient.
- No entitlement fragmentation from partial payments
- No governance dependency on partial-payment tracking complexity

**What it prohibits:**
- Any entitlement creation before the full financial amount is settled
- Partial-payment-triggered entitlement of any kind (including conditional or prorated)
- Enrollment creating entitlement on the basis of an installment payment that does not fully clear the obligation

**What Sufficiency Governance would depend on:**
- Invoice/obligation financial state reaching fully paid
- The PAID state or equivalent fully-paid financial fact as the sufficiency trigger
- No additional conditions beyond full settlement

**What remains unresolved:**
- The treatment of invoice state transitions (e.g., when exactly is an invoice "fully paid" — at the payment event or at the state transition?)
- Whether multiple partial payments that cumulatively reach the full amount constitute "full settlement" at the moment of the final payment, or only when the invoice state transitions to PAID
- The relationship between this model and future SD-026-D sub-cases (e.g., if a cancellation after full payment reverses the entitlement, that is a separate governance decision)

---

### MODEL B: Partial Payment MAY Be Sufficient, Subject to Defined Conditions

**Meaning:**
A partial payment MAY constitute sufficient financial basis for standard paid LessonEntitlement creation, but ONLY when explicitly defined conditions are met. The conditions themselves must be governed.

**What it permits:**
- Potential entitlement creation before full financial settlement, IF conditions are met
- Flexibility to accommodate installment-based educational arrangements
- Conditional sufficiency that could account for partial payment amount, payment history, or other governed criteria

**What it prohibits:**
- Automatic sufficiency from any partial payment
- Partial payment creating sufficiency without the defined conditions being satisfied
- Any condition that violates SD-026-C (payment amount does not mathematically derive lesson count)

**What Sufficiency Governance would depend on:**
- The specific conditions chosen (which must be further governed)
- The governed definition of "sufficient conditions" for partial payment
- Interaction between partial-payment conditions and invoice financial state
- Potentially: payment amount thresholds, payment frequency, invoice state requirements, or other criteria

**What remains unresolved:**
- THE SPECIFIC CONDITIONS — Model B defers the actual conditions to further governance. Selecting Model B does NOT resolve what the conditions are; it only establishes that conditional sufficiency is the governance framework.
- How conditions interact with multiple partial payments
- Whether conditions change as cumulative payments increase
- The relationship between conditions and invoice state transitions
- Whether conditions differ by group configuration, fee type, or other factors

**Critical Note:** Model B is a governance framework, not a governance decision. Selecting Model B requires a subsequent governance decision to define the conditions. This is an additional governance step, not a shortcut.

---

### MODEL C: Partial Payment Establishes Financial Fact, Does NOT Determine Sufficiency

**Meaning:**
A partial payment establishes a financial fact (a payment has been made, of a specific amount, against a specific obligation) but does NOT itself determine whether that fact constitutes sufficient financial basis for entitlement. A separate governed condition — beyond the payment fact alone — is required to bridge from financial fact to sufficiency.

**What it permits:**
- Clear separation: Finance records the payment fact; Enrollment applies a separate governed rule to determine sufficiency
- The sufficiency condition may incorporate the partial payment fact alongside other factors (invoice state, payment history, time, configuration) without any single factor being independently sufficient
- Preserves the Gate 1 separation: Finance supplies facts; Enrollment determines entitlement

**What it prohibits:**
- Any single payment event (partial or full) being automatically sufficient without the separate governed condition being satisfied
- Finance's payment record directly determining entitlement outcome
- Bypassing the sufficiency condition through invoice state alone

**What Sufficiency Governance would depend on:**
- The separate governed condition that bridges financial fact to sufficiency
- The interaction between the financial fact and the separate condition
- The possibility that the separate condition is complex (involving multiple factors)

**What remains unresolved:**
- THE SEPARATE GOVERNED CONDITION — Model C explicitly requires an additional governance decision to define what condition bridges from financial fact to sufficiency. This is not a weakness; it is the model's design.
- Whether the separate condition is simple (e.g., invoice state = PAID) or complex (e.g., combination of factors)
- The governance cost of the additional decision step

---

### Model Comparison (Neutral)

| Dimension | Model A | Model B | Model C |
|---|---|---|---|
| Partial payment sufficiency | NEVER sufficient | CONDITIONALLY sufficient | DOES NOT DETERMINE sufficiency |
| Conditions required | None (full payment only) | Defined conditions (to be governed) | Separate governed condition (to be governed) |
| Additional governance decisions needed | None for this question | Yes — conditions must be defined | Yes — bridging condition must be defined |
| Sufficiency simplicity | High | Low (depends on conditions) | Moderate (depends on bridging condition) |
| Invoice state relevance | PAID = sufficient | Depends on chosen conditions | Depends on bridging condition |
| Payment fact role | Insufficient on its own | May contribute to sufficiency | Financial fact only; sufficiency separate |
| Gate 1 separation | Preserved | Preserved (if conditions respect separation) | Preserved (by design) |

---

## 9. Scenario Matrix

The following scenarios are NON-NORMATIVE illustrations. They do not define business behavior. Outcomes are marked OPEN, GOVERNANCE DECISION REQUIRED, or DEFERRED as appropriate.

---

### Scenario 1: Payment Equals Full Financial Amount

**Situation:** A payment is recorded whose amount equals the total outstanding financial amount of the associated invoice. The invoice transitions to PAID.

| Model | Entitlement Consequence | Status |
|---|---|---|
| Model A | SUFFICIENT — full payment satisfies the sufficiency rule | GOVERNANCE DECISION REQUIRED (but clear under Model A) |
| Model B | SUFFICIENT if defined conditions are met (full payment likely satisfies most conditions) | GOVERNANCE DECISION REQUIRED (conditions not yet defined) |
| Model C | Financial fact established; sufficiency depends on the separate governed condition | GOVERNANCE DECISION REQUIRED (bridging condition not yet defined) |

**Note:** Under all three models, full payment is likely sufficient. The models differ primarily in their treatment of partial payment (Scenarios 2–4). This scenario is included for completeness and baseline comparison.

---

### Scenario 2: Payment Is Less Than the Financial Amount (Single Partial Payment)

**Situation:** A payment of 875 DA is recorded against an invoice of 1750 DA. The invoice transitions to PARTIALLY_PAID.

**NON-NORMATIVE EXAMPLE — DO NOT DERIVE LESSON QUANTITY FROM AMOUNT**

| Model | Entitlement Consequence | Status |
|---|---|---|
| Model A | NOT SUFFICIENT — partial payment does not satisfy the sufficiency rule | GOVERNANCE DECISION REQUIRED (but clear under Model A) |
| Model B | MAY BE SUFFICIENT if defined conditions are met | GOVERNANCE DECISION REQUIRED (conditions not yet defined) |
| Model C | Financial fact established; sufficiency depends on the separate governed condition | GOVERNANCE DECISION REQUIRED (bridging condition not yet defined) |

---

### Scenario 3: A Second Payment Later Increases the Cumulative Paid Amount

**Situation:** After Scenario 2, a second payment of 875 DA is recorded. Cumulative payments: 1750 DA. Invoice transitions to PAID.

**Note:** This scenario involves multiple payment events. The governance treatment of cumulative payments across multiple events is analyzed here only to the extent necessary to understand partial-payment semantics. The full governance treatment of multiple-payment behavior is OUT OF SCOPE for this proposal and remains OPEN for future governance.

| Model | Entitlement Consequence | Status |
|---|---|---|
| Model A | SUFFICIENT at the point cumulative payments reach full amount (invoice = PAID) | GOVERNANCE DECISION REQUIRED (timing of sufficiency: at payment event or at state transition?) |
| Model B | Depends on conditions — does the second payment independently satisfy conditions, or does cumulative history matter? | GOVERNANCE DECISION REQUIRED (conditions not yet defined) |
| Model C | Financial fact updated; sufficiency depends on the separate governed condition applied to updated facts | GOVERNANCE DECISION REQUIRED (bridging condition not yet defined) |

**OPEN Questions:**
- Under Model A: At which point does sufficiency arise — when the second payment is recorded, or when the invoice state transitions to PAID?
- Under Model B: Do conditions evaluate each payment independently or evaluate cumulative payment history?
- Under Model C: Does the bridging condition re-evaluate on each payment event, or only at specific state transitions?

---

### Scenario 4: Cumulative Payments Reach the Financial Amount

**Situation:** Three payments of varying amounts are recorded over time. The cumulative total equals the invoice amount. Invoice transitions to PAID.

| Model | Entitlement Consequence | Status |
|---|---|---|
| Model A | SUFFICIENT when cumulative payments fully settle the obligation | GOVERNANCE DECISION REQUIRED (same timing question as Scenario 3) |
| Model B | Depends on conditions | GOVERNANCE DECISION REQUIRED |
| Model C | Financial fact established; sufficiency depends on bridging condition | GOVERNANCE DECISION REQUIRED |

**OPEN Questions:**
- Is there a maximum number of partial payments before the cumulative behavior requires separate governance?
- Does the time between payments affect the sufficiency determination?
- If an entitlement was created at an intermediate state and later the invoice is fully paid, what is the entitlement consequence? (This overlaps with future SD-026-D sub-cases and is DEFERRED.)

---

### Scenario 5: An Existing Entitlement Already Exists

**Situation:** A LessonEntitlement already exists for the student-group pair (e.g., from a prior payment or a different entitlement path). A new partial payment is recorded.

| Model | Entitlement Consequence | Status |
|---|---|---|
| Model A | No new entitlement from partial payment; existing entitlement unchanged | GOVERNANCE DECISION REQUIRED (does the existing entitlement's sufficiency depend on the current payment?) |
| Model B | Depends on conditions and existing entitlement state | GOVERNANCE DECISION REQUIRED |
| Model C | Financial fact established; impact on existing entitlement depends on bridging condition and entitlement lifecycle rules | GOVERNANCE DECISION REQUIRED |

**OPEN Questions:**
- Does an existing entitlement's sufficiency depend on the current financial state, or was it determined at creation time and remains fixed?
- If an existing entitlement was created under Model A (full payment) and the invoice is later cancelled, what is the entitlement consequence? (This is a cancellation sub-case, DEFERRED to separate future governance.)
- Can multiple entitlements exist for the same student-group pair? (Governed by ADR-046 and I-001 entitlement lifecycle; not a partial-payment question.)

---

## 10. Boundary Analysis

The governance boundaries between Business Communities must be preserved. This proposal does not move ownership across BC boundaries.

### Finance (Monetary Truth)

| Fact | Ownership | Governance |
|---|---|---|
| Payment amount | Finance | ADR-035 |
| Payment method | Finance | ADR-035 |
| Invoice financial state (PENDING / PARTIALLY_PAID / PAID / CANCELLED) | Finance | ADR-035 |
| Outstanding financial amount | Finance | ADR-035 |
| Payment timestamp | Finance | ADR-035 |
| Cumulative payment total | Finance | ADR-035 |

**Finance remains authoritative for all monetary facts. This proposal does not alter Finance's ownership of monetary truth.**

### Enrollment (Entitlement Truth)

| Fact | Ownership | Governance |
|---|---|---|
| LessonEntitlement creation | Enrollment | ADR-046, I-001 |
| Sufficiency Predicate (when financial facts are sufficient) | Enrollment | ADR-047, I-004 |
| Entitlement lifecycle (creation, active, consumed, revoked) | Enrollment | ADR-046 |
| Fee → entitlement mapping | Enrollment | ADR-047 |

**Enrollment remains authoritative for entitlement truth. The Sufficiency Predicate is Enrollment's governed rule. This proposal proposes the decision surface; it does not alter Enrollment's ownership.**

### Group (Session Configuration)

| Fact | Ownership | Governance |
|---|---|---|
| Session schedule | Group | SD-026-A |
| Session capacity | Group | SD-026-A |
| Group configuration | Group | SD-026-A |

**Group remains authoritative for session configuration. This proposal does not alter Group's ownership.**

### Cross-BC Boundary Preservation

| Boundary | Risk | Mitigation |
|---|---|---|
| Finance → Enrollment | Payment fact transferred; entitlement decision must remain with Enrollment | Gate 1, Integration Contract Governance |
| Finance → Enrollment | Invoice state transferred; sufficiency determination must remain with Enrollment | Gate 1, Sufficiency Predicate is Enrollment's rule |
| Enrollment → Finance | No ownership transfer anticipated | N/A |

**This proposal preserves all cross-BC ownership boundaries. No model moves ownership across boundaries.**

---

## 11. Relationship to Sufficiency Governance

### What Resolving SD-026-D Will Unlock

Resolving SD-026-D (partial payment treatment) will unlock the ability to finalize the I-004 Sufficiency Predicate for the **standard paid** Lesson Entitlement path. Specifically:

- The Sufficiency Predicate will be able to determine whether a PaymentRecorded event against a PARTIALLY_PAID invoice constitutes sufficient financial basis
- The Sufficiency Predicate will have a governed rule for all SD-026-A sufficiency classifications (SUFFICIENT, NOT SUFFICIENT, OUTSIDE CURRENT SUFFICIENCY DECISION)
- I-004 can proceed to finalize Decision 1 (Sufficiency Predicate)

### What Resolving SD-026-D Will NOT Automatically Resolve

- **Lesson quantity:** SD-026-C prohibits amount → lesson derivation. Resolving partial payment treatment does not determine lesson count.
- **Multiple payment behavior:** The governance treatment of cumulative partial payments across multiple events requires separate analysis (partially in scope, but specific outcomes remain OPEN).
- **Other SD-026-D sub-cases:** Discounts, refunds, reversals, cancellation effects, multi-period prepayment, bonus/trial/manual entitlement paths are ALL deferred to separate future governance decisions.
- **Entitlement lifecycle:** How an entitlement created under partial payment (if permitted) interacts with subsequent payments, cancellations, or reversals is not resolved by this proposal.
- **Implementation:** Resolving SD-026-D is a governance decision. Implementation authorization is separate and NOT GRANTED by this proposal.

---

## 12. Remaining SD-026-D Dependencies

The following SD-026-D sub-cases remain OUTSIDE this proposal and are deferred to separate future governance decisions. They do NOT block I-004.

| Sub-Case | Status | Blocks I-004? |
|---|---|---|
| Discount treatment | DEFERRED — separate future governance | No |
| Refund treatment | DEFERRED — separate future governance | No |
| Reversal treatment | DEFERRED — separate future governance | No |
| Cancellation effects on existing entitlement | DEFERRED — separate future governance | No |
| Multi-period prepayment | DEFERRED — separate future governance | No |
| Bonus entitlement path | DEFERRED — separate future governance | No |
| Trial entitlement path | DEFERRED — separate future governance | No |
| Manual entitlement path | DEFERRED — separate future governance | No |
| Prepayment allocation/quantity | DEFERRED — separate future governance | No |

**Only the partial payment sufficiency question (this proposal) blocks I-004.**

---

## 13. Decision Surface

The Project Owner — Operative Architecture Authority must decide:

**Which governance treatment applies to a partial payment with respect to standard paid Lesson Entitlement sufficiency?**

The options are:

1. **Model A:** Partial payment is NOT sufficient for standard paid entitlement.
2. **Model B:** Partial payment MAY be sufficient, subject to explicitly defined conditions (which must be further governed).
3. **Model C:** Partial payment establishes a financial fact but does NOT itself determine sufficiency; a separate governed condition is required.
4. **[Authority may also select a materially different model if clearly articulated.]**

The decision must be recorded in the Decision Record Template below.

---

## 14. Decision Record Template

```
Decision:
    [TO BE DECIDED]

Authority:
    Project Owner — Operative Architecture Authority

Decision Date:
    [TO BE RECORDED]

Chosen Model:
    [TO BE DECIDED — Model A / Model B / Model C / Other]

Rationale:
    [TO BE RECORDED BY DECISION AUTHORITY]

If Model B chosen — Conditions:
    [TO BE FURTHER GOVERNED — this proposal does not define conditions]

If Model C chosen — Bridging Condition:
    [TO BE FURTHER GOVERNED — this proposal does not define the bridging condition]

Implementation Authorization:
    NOT GRANTED
```

---

## 15. Non-Decisions

This proposal explicitly does NOT decide:

- The Sufficiency Predicate (I-004 Decision 1 — blocked by this proposal)
- Lesson quantity for any entitlement
- Any amount → lesson mathematical derivation (prohibited by SD-026-C)
- Multiple payment cumulative behavior (OPEN — partially analyzed, not decided)
- Invoice state transition timing effects on sufficiency (OPEN)
- Entitlement lifecycle interactions (governed by ADR-046, not this proposal)
- Any other SD-026-D sub-case (discounts, refunds, reversals, cancellations, multi-period prepayment, bonus/trial/manual paths)
- Implementation authorization (NOT GRANTED)
- Changes to ADR-046 (Enrollment owns LessonEntitlement) — UNCHANGED
- Changes to ADR-047 (Enrollment applies fee → entitlement mapping) — UNCHANGED
- Changes to ADR-035 (Finance owns monetary truth) — UNCHANGED
- Changes to Gate 1 (Finance supplies facts; Enrollment determines entitlement) — UNCHANGED
- Changes to Integration Contract Governance (cross-BC ownership boundaries) — UNCHANGED
- Changes to I-004 Decision 0 (PATH B) — UNCHANGED
- Changes to Governance Authority Decision (Project Owner = Operative Architecture Authority) — UNCHANGED

---

## 16. Final Status

| Artifact | Status |
|---|---|
| SD-026-D Partial Payment Governance | PROPOSAL — REQUIRES GOVERNANCE DECISION |
| I-004 Decision 0 | PATH B |
| Sufficiency Predicate | BLOCKED PENDING THIS GOVERNANCE DECISION |
| I-004 Implementation | NOT AUTHORIZED |
| Source Code | UNCHANGED |
| Tests | UNCHANGED |
| Migrations | UNCHANGED |
| Existing Governance Artifacts | UNCHANGED |

---

## Appendix A: Evidence Trail

| Evidence | Source | Implication |
|---|---|---|
| PARTIALLY_PAID is a valid invoice state | ADR-047, SD-026-A | Partial payment exists as an architectural concept |
| PARTIALLY_PAID is OUTSIDE CURRENT SUFFICIENCY DECISION | SD-026-A | Partial payment sufficiency is governance-undecided |
| PaymentRecorded event exists | I-001, Integration Contract | Payment events are delivered to Enrollment |
| PAID invoice is SUFFICIENT | SD-026-A | Full payment sufficiency is decided |
| SD-026-D is the only remaining I-004 blocker | I-004 Sufficiency Governance Proposal | This proposal is on the I-004 critical path |
| Amount → lesson is prohibited | SD-026-B, SD-026-C | No financial-quantity derivation |
| Invoice state is Finance's truth | ADR-035, Gate 1 | Finance owns invoice lifecycle |
| Sufficiency is Enrollment's rule | ADR-047, I-004 | Enrollment owns the predicate |

---

## Appendix B: Governance Vocabulary Alignment

This proposal uses the following vocabulary consistent with existing governance artifacts:

- **SUFFICIENT** — Financial facts meet the governed sufficiency condition (from SD-026-A)
- **NOT SUFFICIENT** — Financial facts do not meet the governed sufficiency condition (from SD-026-A)
- **OUTSIDE CURRENT SUFFICIENCY DECISION** — The governance decision on this financial state's sufficiency has not yet been made (from SD-026-A)
- **Financial Basis** — PROPOSED term for the layer between Finance's monetary truth and Enrollment's sufficiency determination (not previously ratified)
- **Partial Payment** — PROPOSED governance definition: a valid payment whose amount is less than the outstanding financial amount (not previously ratified as a governance concept)

---

*This document is a governance decision proposal. It does not authorize implementation. It does not modify source code, tests, migrations, or existing governance artifacts. It presents the decision surface for the Project Owner's governance decision.*
