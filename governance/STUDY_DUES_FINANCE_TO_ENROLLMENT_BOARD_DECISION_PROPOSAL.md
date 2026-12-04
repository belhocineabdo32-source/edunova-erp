# Study Dues — Finance → Enrollment Board Decision Proposal

**Document Type:** Governance — Board Decision Proposal
**Date:** 2026-09-14
**Status:** BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL
**Mode:** GOVERNANCE DECISION ONLY — NO IMPLEMENTATION
**Prerequisites:** ADR-046 (RATIFIED), STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_BUSINESS_TRUTH.md

---

## 1. Decision Objective

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement. Finance BC owns Monetary Truth.

This Board Decision Proposal answers:

**"What authoritative financial fact is sufficient for Enrollment to evaluate/create Lesson Entitlement?"**

This is a GOVERNANCE decision. It determines the business semantics of the Finance → Enrollment interaction at the governance level.

**This proposal does NOT:**
- Create an integration contract
- Create events, commands, or APIs
- Modify application code or database schema
- Design payloads, schemas, or brokers
- Resolve SD-026 (fee → entitlement mapping)
- Decide partial payment entitlement rules
- Decide prepayment entitlement quantity
- Decide refund entitlement effects

---

## 2. Governance Baseline

### 2.1 Already RATIFIED — Must NOT Be Reopened

| Decision | Source | Status |
|---|---|---|
| Enrollment owns Lesson Entitlement lifecycle | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Finance owns FinancialContract, Invoice, Payment, Refund | ADR-035 | FROZEN |
| Finance owns RefundRecorded event | ADR-040 | RATIFIED |
| Enrollment owns Enrollment lifecycle | ADR-029 | APPROVED |
| Attendance owns Attendance Records | ADR-032 | APPROVED |
| Student ≠ Payer | SD-036, ADR-037 | RATIFIED |
| Guardian ≠ Billing Account | SD-037, ADR-037 | RATIFIED |
| Financial obligation is anchored to Enrollment | SD-005, ADR-035 | RATIFIED |
| Payment is recorded against Invoice | SD-008, ADR-035 | RATIFIED |
| Prepayment is allowed | SD-009 | CONFIRMED |
| Entitlement is scoped to Subject Enrollment | SD-013, SD-014 | CONFIRMED |
| Debt does not automatically block attendance | SD-028 | CONFIRMED |
| Payment creates lesson entitlement | SD-012 | CONFIRMED |
| Group change transfers entitlement | SD-031 | CONFIRMED |
| Subject change transfers applicable entitlement | SD-033 | CONFIRMED |

### 2.2 Must Remain Open

| Item | Status |
|---|---|
| SD-026 — Fee → Entitlement Mapping | OPEN |
| SD-017 — Unjustified ABSENT behavior | OPEN |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |
| Billing Account | DEFERRED |
| Payment Allocation | DEFERRED |

### 2.3 Critical Constraint

SD-026 is OPEN. Therefore this proposal MUST NOT decide:

- 1750 DA = 8 lessons as a universal formula
- Any fixed payment-to-lesson ratio
- Partial payment → proportional entitlement
- Prepayment → specific entitlement quantity
- Payment amount = entitlement quantity

---

## 3. Decision A — Authoritative Financial Fact

### 3.1 The Question

**What financial truth does Finance authoritatively establish that is relevant to entitlement creation?**

### 3.2 Analysis

Finance owns the following facts as classified by ADR-035 (FROZEN) and confirmed by the Finance → Enrollment Governance Analysis:

| Fact | Classification | Governance Evidence |
|---|---|---|
| Payment existence | RATIFIED | ADR-035: Payment is a first-class entity in the Finance aggregate |
| Payment amount | RATIFIED | ADR-035: Payment carries amount; reduces invoice balance |
| Payment → Invoice association | RATIFIED | ADR-035: Payment.invoice_id FK |
| Invoice state (PENDING/PARTIALLY_PAID/PAID/CANCELLED) | RATIFIED | ADR-035: Invoice status vocabulary |
| Invoice amount | RATIFIED | ADR-035: Invoice carries total amount |
| FinancialContract existence | RATIFIED | ADR-035: Top-level financial entity |
| FinancialContract → Enrollment association | RATIFIED | ADR-035: FinancialContract.enrollment_id FK (NOT NULL) |
| Financial obligation amount | RATIFIED | ADR-035: FinancialContract.base_amount |
| Refund existence and amount | RATIFIED | ADR-040: RefundRecorded event |
| Payment method | RATIFIED | ADR-035: 6 methods (CASH/CHEQUE/CARD/BANK_TRANSFER/ONLINE/WALLET) |
| Outstanding amount | CONFIRMED | SD-027: Blocked by GD-1 for formal governance |

### 3.3 Finding — Decision A

**The authoritative financial fact is the set of payment facts that Finance establishes authoritatively:** payment existence, payment amount, payment–invoice association, and invoice state.

This is a descriptive finding, not a selection of a single "trigger." Finance establishes these facts; Finance is the sole authoritative source for them. No other BC may create or contradict these facts.

**This finding is SUPPORTED by all governance sources and requires no new Board decision.** It is a statement of existing RATIFIED ownership.

---

## 4. Decision B — Financial Sufficiency / Entitlement Eligibility

### 4.1 The Question

**When is the authoritative financial fact sufficient for Enrollment to evaluate/create Lesson Entitlement?**

### 4.2 The Critical Separation

Decision A and Decision B are deliberately separated:

- **Decision A** asks: What does Finance authoritatively establish? → Answered by ADR-035 (FROZEN).
- **Decision B** asks: When is that fact sufficient for Enrollment to act? → NOT fully answered by current governance.

### 4.3 Analysis

| Evidence | What It Establishes | What It Does NOT Establish |
|---|---|---|
| SD-012: "Payment creates lesson entitlement" | Payment is the business trigger for entitlement | The exact condition under which payment is sufficient |
| SD-026: Fee → Entitlement Mapping | The mapping mechanism is OPEN | Any specific formula or condition |
| SD-009: Prepayment is allowed | Prepayment creates/maintains entitlement | The quantity of entitlement from prepayment |
| ADR-046 §13: "Finance may provide the authoritative financial fact that causes entitlement creation" | Finance provides the fact | The sufficiency condition |
| ADR-046 §13: "The exact authoritative financial fact that permits entitlement creation is a downstream decision" | The sufficiency condition is a downstream decision | The answer itself |

### 4.4 Finding — Decision B

**The exact condition of financial sufficiency for entitlement creation CANNOT be fully decided now because SD-026 is OPEN.**

What CAN be decided now:

| Aspect | Can Be Decided? | Reason |
|---|---|---|
| Finance is the source of the financial fact | YES | ADR-035 FROZEN |
| The financial fact is payment-related | YES | SD-012 CONFIRMED |
| Enrollment receives the financial fact | YES | ADR-046 RATIFIED |
| Enrollment determines entitlement based on the fact and applicable rules | YES | ADR-046 RATIFIED |
| The specific sufficiency condition (what makes a payment "enough") | NO | SD-026 OPEN |
| The specific entitlement quantity from a given payment | NO | SD-026 OPEN |

**The Board CAN decide the governance principle now. The Board CANNOT decide the specific sufficiency condition until SD-026 is resolved.**

---

## 5. Candidate Options

### OPTION A — Payment Existence Is the Authoritative Financial Basis

**Meaning:** The existence of a valid payment for an enrollment is the financial fact that permits Enrollment to evaluate entitlement.

**What it would decide:**
- Finance establishes payment existence
- Enrollment receives the payment existence fact
- Enrollment applies its governed rules to determine entitlement

**What it would leave open:**
- SD-026: The specific mapping from payment to entitlement quantity
- Partial payment entitlement behavior
- Prepayment entitlement quantity
- Refund entitlement effects

**Advantages:**
- Simplest governance decision
- Preserves Finance ownership of monetary truth
- Preserves Enrollment ownership of entitlement
- Does not require SD-026 to be resolved first
- Consistent with SD-012 ("payment creates entitlement")

**Risks:**
- If payment existence alone is the trigger, what happens with partial payment? This depends on SD-026.
- The sufficiency condition is left entirely to SD-026, which may take time to resolve.

**Governance dependencies:** None — can be decided now.

**Boundary impact:** None — preserves all existing boundaries.

### OPTION B — Invoice Settlement/Sufficiency Is the Authoritative Financial Basis

**Meaning:** The invoice reaching a specific state (e.g., PAID) is the financial fact that permits Enrollment to evaluate entitlement.

**What it would decide:**
- Invoice state (specifically PAID) is the trigger for entitlement
- Only fully-paid invoices create entitlement

**What it would leave open:**
- SD-026: Entitlement quantity from a paid invoice
- Prepayment behavior (prepayment does not settle an invoice to PAID in the current model)
- Partial payment behavior

**Advantages:**
- Clear, binary condition (invoice is PAID or not)
- Aligns with the Invoice state vocabulary (ADR-035)

**Risks:**
- **Contradicts SD-009 (Prepayment):** Prepayment is allowed and creates entitlement, but prepayment does not necessarily settle the current invoice to PAID. Under this option, prepayment could not create entitlement until the invoice it overpays is settled — which may never happen if the student is paying ahead.
- **Contradicts SD-020 (Prepayment may cover multiple periods):** If prepayment covers future periods, those invoices may not yet exist.
- Requires SD-026 to resolve the prepayment exception.

**Governance dependencies:** Would need to accommodate prepayment exception (SD-009, SD-020).

**Boundary impact:** None — but introduces a semantic tension with prepayment rules.

### OPTION C — A Governed Financial-Sufficiency Concept Is Required

**Meaning:** A new governance concept (e.g., "financial sufficiency") must be defined before entitlement can be created. This concept would be governed separately and would define the exact condition.

**What it would decide:**
- The Board will create a new governance concept for financial sufficiency
- Entitlement creation depends on this concept being defined

**What it would leave open:**
- The content of the concept itself
- All of SD-026
- The timeline for resolving this concept

**Advantages:**
- Explicitly names the governance gap
- Forces the Board to address the sufficiency question before implementation

**Risks:**
- Delays the governance decision
- May create a governance bottleneck if the concept takes too long to define
- Introduces a new governance artifact without clear evidence that it is needed beyond SD-026

**Governance dependencies:** Creates a new dependency.

**Boundary impact:** None.

### OPTION D — Defer the Sufficiency Decision Until SD-026 Is Resolved

**Meaning:** The Board decides the governance principle now (Finance establishes the fact; Enrollment determines entitlement) but explicitly defers the sufficiency condition to SD-026.

**What it would decide:**
- The governance principle (Section 14 of this proposal)
- The separation between financial fact and entitlement eligibility
- Finance and Enrollment ownership boundaries

**What it would leave open:**
- The specific sufficiency condition (deferred to SD-026)
- All SD-026 dependent questions

**Advantages:**
- Preserves all existing governance decisions
- Does not force a premature sufficiency decision
- Allows SD-026 to be resolved with full context
- Clean separation of concerns
- The governance principle provides a stable foundation regardless of what SD-026 decides

**Risks:**
- SD-026 resolution timeline is uncertain
- Implementation cannot begin until SD-026 is resolved (this is already the case — SD-026 blocks entitlement creation)

**Governance dependencies:** SD-026 must be resolved before implementation.

**Boundary impact:** None.

### OPTION E — Payment Existence + Enrollment Association Is Sufficient

**Meaning:** The existence of a valid payment associated with a specific enrollment via FinancialContract.enrollment_id is the financial fact that is sufficient for Enrollment to evaluate entitlement. The sufficiency condition is delegated to SD-026, but the correlation identity is established now.

**What it would decide:**
- FinancialContract.enrollment_id is the correlation identity
- Payment existence for a given enrollment is the financial fact
- Enrollment applies governed rules (SD-026) to determine entitlement

**What it would leave open:**
- The specific entitlement quantity (SD-026)
- Partial payment behavior (SD-026)
- Prepayment quantity (SD-026, GD-1)
- Refund effects (downstream integration contract)

**Advantages:**
- Establishes the correlation identity (already exists in the schema per ADR-035)
- Preserves the governance principle
- Does not decide SD-026
- Consistent with all ratified ADRs
- Viable for V1 implementation (one payment, one invoice, one enrollment)

**Risks:**
- Same as Option A — the sufficiency condition is deferred
- When Billing Account and Payment Allocation are introduced, the correlation identity may need expansion (acknowledged, not solved here)

**Governance dependencies:** SD-026 must be resolved before implementation.

**Boundary impact:** None for V1. Acknowledges future expansion for Billing Account / Payment Allocation.

---

## 6. Payment-State Analysis

### 6.1 Unpaid Invoice

| Dimension | Classification |
|---|---|
| What Finance knows | Invoice exists; no payment recorded against it |
| What Enrollment needs to know | No financial fact exists for this enrollment |
| Entitlement implication governed? | Yes — no entitlement without payment (SD-012) |
| Board decision possible now? | Yes — no entitlement expected |
| Blocking dependency | None |

### 6.2 Partially Paid Invoice

| Dimension | Classification |
|---|---|
| What Finance knows | Payment exists; invoice balance partially reduced; invoice state = PARTIALLY_PAID |
| What Enrollment needs to know | A payment fact exists; the payment amount is known |
| Entitlement implication governed? | **NO** — SD-026 is OPEN; partial payment entitlement behavior is undecided |
| Board decision possible now? | **NO** — depends on SD-026 |
| Blocking dependency | SD-026 (fee → entitlement mapping) |

**The explicit statement:** Whether partial payment creates entitlement, and if so in what quantity, is NOT decided by current governance. The Board CANNOT decide this now without resolving SD-026.

### 6.3 Fully Paid Invoice

| Dimension | Classification |
|---|---|
| What Finance knows | Payment exists; invoice balance is zero; invoice state = PAID |
| What Enrollment needs to know | A financial fact exists for this enrollment |
| Entitlement implication governed? | **PARTIALLY** — the financial fact exists; the entitlement rule (SD-026) is OPEN |
| Board decision possible now? | The financial fact is identifiable; the entitlement rule is not |
| Blocking dependency | SD-026 (fee → entitlement mapping) |

**The explicit statement:** Even full payment does not automatically create entitlement without a governed rule (SD-026). The financial fact is necessary but the entitlement rule is OPEN.

### 6.4 Prepayment

| Dimension | Classification |
|---|---|
| What Finance knows | Payment exists; payment amount exceeds current invoice; overpayment/prepayment exists |
| What Enrollment needs to know | A financial fact exists with a prepayment component |
| Entitlement implication governed? | **PARTIALLY** — SD-009 confirms prepayment creates/maintains entitlement; quantity is OPEN |
| Board decision possible now? | Existence: YES. Quantity: NO. |
| Blocking dependency | SD-026 (quantity), GD-1 (period mechanics) |

### 6.5 Overpayment

| Dimension | Classification |
|---|---|
| What Finance knows | Payment exceeds invoice amount |
| What Enrollment needs to know | Same as prepayment |
| Entitlement implication governed? | Same as prepayment — existence YES, quantity NO |
| Board decision possible now? | Existence: YES. Quantity: NO. |
| Blocking dependency | Same as prepayment |

### 6.6 Refund

| Dimension | Classification |
|---|---|
| What Finance knows | RefundRecorded exists; financial correction is authoritative (ADR-040) |
| What Enrollment needs to know | A financial correction has occurred |
| Entitlement implication governed? | **NO** — the effect of refund on entitlement is NOT decided |
| Board decision possible now? | **NO** — defer to subsequent integration contract governance gate |
| Blocking dependency | Future integration contract governance |

### 6.7 Payment Reversal

| Dimension | Classification |
|---|---|
| What Finance knows | OUT OF SCOPE — not part of current governance |
| Entitlement implication governed? | NO |
| Board decision possible now? | NO |
| Blocking dependency | Entire payment reversal semantics are deferred |

### 6.8 Cancelled Invoice

| Dimension | Classification |
|---|---|
| What Finance knows | Invoice state = CANCELLED (ADR-035) |
| What Enrollment needs to know | The financial fact that supported entitlement may no longer be valid |
| Entitlement implication governed? | **NO** — the effect of invoice cancellation on entitlement is NOT decided |
| Board decision possible now? | **NO** — defer to subsequent integration contract governance gate |
| Blocking dependency | Future integration contract governance |

---

## 7. Prepayment

### 7.1 What Is Established

SD-009 is CONFIRMED: prepayment is allowed. SD-019 is CONFIRMED: prepayment creates entitlement. SD-020 is CONFIRMED: prepayment may cover multiple periods.

### 7.2 What Cannot Be Decided Now

| Question | Status | Reason |
|---|---|---|
| How many future periods does prepayment cover? | OPEN | Depends on GD-1 (period definition) |
| How is entitlement quantity calculated from prepayment? | OPEN | Depends on SD-026 |
| How is prepayment allocated across periods? | DEFERRED | Depends on Payment Allocation governance |
| How is prepayment represented in the financial fact? | DOWNSTREAM | Integration contract decision |

### 7.3 Board Position

The Board CAN decide that prepayment creates/maintains entitlement (this is already CONFIRMED business truth per SD-009). The Board CANNOT decide the quantity or period allocation without resolving SD-026 and GD-1.

---

## 8. Partial Payment

### 8.1 Critical Board Issue

This is one of the most consequential questions for the Finance → Enrollment interaction.

### 8.2 What Current Governance Supports

| Candidate Rule | Supported by Governance? | Evidence |
|---|---|---|
| A. No entitlement until full payment | NOT established | No governance source says this |
| B. Partial entitlement proportional to payment | NOT established | No governance source says this; SD-026 is OPEN |
| C. Full entitlement on any payment | NOT established | No governance source says this |
| D. Another rule | NOT established | Requires governance decision |
| E. Cannot be decided until SD-026 | **YES** | SD-026 is OPEN; the fee → entitlement mapping is undecided |

### 8.3 Finding

**Partial payment entitlement behavior CANNOT be decided now.** It depends on SD-026 (fee → entitlement mapping), which is OPEN.

The Board must NOT invent a partial payment rule. The Board must resolve SD-026 before or alongside the integration contract that governs this behavior.

---

## 9. Refund / Cancellation / Reversal

### 9.1 Refund

Finance remains authoritative for the financial correction (ADR-040 — RefundRecorded is ratified).

The Board must decide:

**A. Decide the business semantic now** — or

**B. Defer it to the subsequent Finance → Enrollment integration contract governance gate**

**Recommendation: Option B — Defer.**

**Reason:** The entitlement effect of a refund involves multiple concerns that are not yet governed:

- Should entitlement be reduced after refund?
- What if entitlement has already been consumed?
- What is the timing of the entitlement correction relative to the financial correction?
- What happens if the refund is for a partial amount?
- What happens if the refund covers a period that has already been partially consumed?

These questions require a dedicated governance analysis that considers the interaction between Finance (refund), Enrollment (entitlement), and potentially Attendance (consumption). Collapsing them into this proposal would conflate the financial-fact question with the entitlement-correction question.

### 9.2 Invoice Cancellation

Same reasoning as refund. Defer to subsequent integration contract governance gate.

### 9.3 Payment Reversal

OUT OF SCOPE. Not part of current governance.

---

## 10. Identity and Correlation

### 10.1 Current Correlation Identity

The existing Finance schema provides:

- `FinancialContract.enrollment_id` (NOT NULL FK → `enrollments.id`) — ADR-035 FROZEN
- `Payment.invoice_id` (FK → `invoices.id`) — ADR-035 FROZEN
- `Invoice.contract_id` (FK → `financial_contracts.id`) — ADR-035 FROZEN

This establishes the correlation chain: **Payment → Invoice → FinancialContract → Enrollment.**

### 10.2 Is This Sufficient for V1?

**Yes.** For V1 (one payment, one invoice, one enrollment):

- A payment is associated with an enrollment via the Invoice → FinancialContract → Enrollment chain
- Enrollment can identify which enrollment the payment belongs to
- This is sufficient for the financial fact to reach Enrollment

### 10.3 Identity Distinctions

| Distinction | Source | Preserved How |
|---|---|---|
| Student ≠ Payer | SD-036, ADR-037 | The financial fact is identified by enrollment, not by student |
| Guardian ≠ Billing Account | SD-037, ADR-037 | Not collapsed in the correlation |

### 10.4 Future Considerations

When Billing Account and Payment Allocation are introduced:

- One payment may cover multiple enrollments
- The correlation identity may need to account for Billing Account context
- This is a future governance concern, NOT a current blocker

### 10.5 Finding

The existing `FinancialContract.enrollment_id` correlation is sufficient for V1. No new correlation identity is required at this governance stage.

---

## 11. SD-026 Dependency

### 11.1 What SD-026 Blocks

SD-026 (Fee → Entitlement Mapping) blocks the following decisions:

| Decision | Blocked by SD-026? |
|---|---|
| Payment existence as the financial fact | NO — this can be decided now |
| Enrollment receives the financial fact | NO — this can be decided now |
| Entitlement quantity from a given payment | YES |
| Partial payment entitlement behavior | YES |
| Prepayment entitlement quantity | YES |
| Whether full payment creates full entitlement | YES |

### 11.2 The Governance Implication

The Board CAN decide the governance principle and the financial-fact ownership NOW. The Board CANNOT decide the sufficiency condition until SD-026 is resolved.

This is NOT a blocking problem. It is the correct governance sequence:

1. **Now (this proposal):** Decide the governance principle and financial-fact ownership
2. **Next:** Resolve SD-026 (fee → entitlement mapping)
3. **Then:** Design the integration contract with the sufficiency condition defined

---

## 12. Governance Boundary Analysis

### 12.1 What Is Decided by Existing Governance

| Aspect | Decided By | Status |
|---|---|---|
| Finance owns monetary truth | ADR-035 | FROZEN |
| Enrollment owns entitlement truth | ADR-046 | RATIFIED |
| Payment existence is a Finance fact | ADR-035 | FROZEN |
| Payment creates entitlement (business trigger) | SD-012 | CONFIRMED |
| Entitlement is scoped to subject enrollment | SD-013, SD-014 | CONFIRMED |
| Prepayment creates/maintains entitlement | SD-009, SD-019 | CONFIRMED |
| Correlation: FinancialContract.enrollment_id | ADR-035 | FROZEN |

### 12.2 What This Proposal Adds

| Aspect | Proposed Decision |
|---|---|
| The governance principle | "Finance establishes the authoritative financial fact. Enrollment determines entitlement state based on that fact and the applicable governed entitlement rules." |
| The separation between financial fact and entitlement eligibility | Explicitly separated |
| The correlation identity for V1 | FinancialContract.enrollment_id (already exists) |

### 12.3 What This Proposal Defers

| Aspect | Deferred To |
|---|---|
| Specific sufficiency condition | SD-026 |
| Partial payment entitlement | SD-026 |
| Prepayment entitlement quantity | SD-026, GD-1 |
| Refund → entitlement effects | Future integration contract governance gate |
| Invoice cancellation → entitlement effects | Future integration contract governance gate |
| Payment reversal | OUT OF SCOPE |
| Billing Account correlation | Billing Account governance |
| Payment Allocation correlation | Payment Allocation governance |

---

## 13. Recommended Decision

### 13.1 Recommendation

**The Board should decide the governance principle now while explicitly deferring the sufficiency/entitlement-mapping decision to SD-026.**

### 13.2 Rationale

| Factor | Assessment |
|---|---|
| Is the governance principle supported by evidence? | YES — all governance sources support it |
| Does deciding the principle now create any risk? | NO — it preserves all existing boundaries |
| Does deciding the principle now force a premature sufficiency decision? | NO — the principle explicitly separates fact from sufficiency |
| Can the principle be decided without resolving SD-026? | YES — the principle is independent of SD-026 |
| Does deferring the sufficiency decision create a problem? | NO — SD-026 must be resolved before implementation regardless |
| Is there evidence that a different approach is needed? | NO — no governance source contradicts this approach |

### 13.3 Why Not Decide Everything Now

Deciding the sufficiency condition now would require resolving SD-026, which is OPEN in both Business Truth and Formal Governance status. Resolving SD-026 requires:

- A decision on the exact fee → entitlement mapping mechanism
- A decision on who owns that rule
- A decision on what source provides the rule
- A decision on how the rule interacts with operational pricing

These are governance decisions that have not yet been made. Forcing them into this proposal would conflate two distinct governance questions:

1. What financial fact is authoritative? (This proposal)
2. When is that fact sufficient for entitlement? (SD-026)

---

## 14. Proposed Governance Principle

### 14.1 The Principle

> **"Finance establishes the authoritative financial fact. Enrollment determines entitlement state based on that fact and the applicable governed entitlement rules."**

### 14.2 Evaluation

| Criterion | Assessment |
|---|---|
| SUPPORTED | ✅ SUPPORTED |

### 14.3 Why SUPPORTED

This principle is supported by ALL governance sources:

| Source | How It Supports |
|---|---|
| ADR-035 (FROZEN) | Finance owns monetary truth — Finance establishes the financial fact |
| ADR-046 (RATIFIED) | Enrollment owns entitlement — Enrollment determines entitlement state |
| SD-012 (CONFIRMED) | Payment creates entitlement — the financial fact triggers entitlement evaluation |
| SD-026 (OPEN) | The mapping rule is OPEN — Enrollment applies whatever rule is governed |
| STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md | Explicitly proposed this principle; analysis supports it |
| STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md | Identifies the Finance → Enrollment fact flow; does not contradict |

### 14.4 Why Not "SUPPORTED WITH MODIFICATION"

No modification is required. The principle:

- Preserves Finance ownership of monetary truth
- Preserves Enrollment ownership of entitlement
- Does not decide SD-026
- Does not create a duplicate source of truth
- Does not prescribe any implementation mechanism
- Is consistent with all ratified ADRs

### 14.5 What the Principle Decides

- Finance is the source of the financial fact (already decided by ADR-035)
- Enrollment is the source of the entitlement decision (already decided by ADR-046)
- The two concepts are separate (financial fact ≠ entitlement eligibility)
- Enrollment applies governed rules to the financial fact (leaves SD-026 open)

### 14.6 What the Principle Does NOT Decide

- The specific sufficiency condition
- The specific entitlement quantity
- Any implementation mechanism
- Any integration contract detail

---

## 15. Explicit Non-Decisions

This proposal explicitly does NOT decide:

| Item | Status | Reason |
|---|---|---|
| Event name | NOT DECIDED | Implementation mechanism |
| Event payload | NOT DECIDED | Implementation mechanism |
| Command vs Event | NOT DECIDED | Integration mechanism choice |
| API call | NOT DECIDED | Integration mechanism choice |
| Synchronous vs Asynchronous | NOT DECIDED | Integration mechanism choice |
| Message broker | NOT DECIDED | Infrastructure choice |
| Outbox / Inbox | NOT DECIDED | Infrastructure choice |
| Retry mechanism | NOT DECIDED | Implementation detail |
| Idempotency implementation | NOT DECIDED | Implementation detail |
| Consistency model | NOT DECIDED | Architecture decision |
| Transaction choreography | NOT DECIDED | Architecture decision |
| Database schema | NOT DECIDED | Implementation detail |
| Aggregate structure | NOT DECIDED | Implementation detail |
| API design | NOT DECIDED | Implementation detail |
| SD-026 (fee → entitlement mapping) | OPEN | Requires governance decision |
| SD-017 (ABSENT behavior) | OPEN | Requires governance decision |
| GD-1 (billing cadence) | UNRESOLVED | Requires governance decision |
| SD-034 (price-difference calculation) | GOVERNANCE REQUIRED | Requires governance decision |
| Billing Account | DEFERRED | Known but deferred for V1 |
| Payment Allocation | DEFERRED | Known but deferred for V1 |
| Entitlement quantity determination | OPEN | Depends on SD-026 |
| Partial payment entitlement rule | OPEN | Depends on SD-026 |
| Prepayment entitlement quantity | OPEN | Depends on SD-026, GD-1 |
| Refund → Entitlement mechanics | DOWNSTREAM | Future integration contract |
| Invoice cancellation → Entitlement mechanics | DOWNSTREAM | Future integration contract |
| Payment reversal | OUT OF SCOPE | Deferred |
| Specific sufficiency condition | DEFERRED TO SD-026 | SD-026 is OPEN |
| 1750 DA = 8 lessons as universal formula | NOT DECIDED | Examples are non-normative (SD-021) |

---

## 16. Board Questions

The following questions require Board decisions:

1. **Does the Board approve the proposed governance principle?** "Finance establishes the authoritative financial fact. Enrollment determines entitlement state based on that fact and the applicable governed entitlement rules."

2. **Does the Board confirm that payment existence is the relevant financial fact for entitlement evaluation?** This is consistent with SD-012 ("payment creates entitlement") and ADR-035 (Finance owns payment).

3. **Does the Board confirm that the specific sufficiency condition is deferred to SD-026?** The principle establishes the fact; SD-026 determines when the fact is sufficient.

4. **Does the Board confirm that partial payment entitlement behavior is deferred to SD-026?** Current governance does not establish a partial payment rule.

5. **Does the Board confirm that prepayment entitlement quantity is deferred to SD-026 and GD-1?** SD-009 confirms prepayment creates entitlement; the quantity is governed by SD-026.

6. **Does the Board confirm that refund/cancellation entitlement effects are deferred to the subsequent integration contract governance gate?** These involve cross-BC correction semantics that require dedicated analysis.

7. **Does the Board confirm that the existing FinancialContract.enrollment_id correlation is sufficient for V1?** Billing Account and Payment Allocation may require correlation expansion in the future.

8. **Does the Board authorize the next governance step: resolve SD-026 (fee → entitlement mapping)?** SD-026 must be resolved before implementation can begin.

9. **Does the Board identify any additional questions that require a dedicated ADR?** The Board should assess whether the sufficiency condition, partial payment, or refund effects warrant separate ADR treatment.

---

## 17. Proposed Board Resolution

> **RESOLUTION — Finance → Enrollment Financial Fact Governance**
>
> **The Architecture Board hereby decides:**
>
> 1. **Finance Authoritative Fact:** Finance establishes the authoritative financial fact relevant to entitlement creation. This fact includes payment existence, payment amount, payment–invoice association, and invoice state. Finance is the sole authoritative source for these facts.
>
> 2. **Enrollment Authority:** Enrollment determines entitlement state based on the financial fact and the applicable governed entitlement rules. Enrollment is the sole authoritative source for entitlement truth.
>
> 3. **Governance Principle:** "Finance establishes the authoritative financial fact. Enrollment determines entitlement state based on that fact and the applicable governed entitlement rules." — APPROVED.
>
> 4. **SD-026 Status:** The specific sufficiency condition (what makes a financial fact sufficient for entitlement creation) is DEFERRED to SD-026 (Fee → Entitlement Mapping), which remains OPEN.
>
> 5. **Partial Payment:** Partial payment entitlement behavior is DEFERRED to SD-026. Current governance does not establish a partial payment entitlement rule.
>
> 6. **Prepayment:** Prepayment creates/maintains entitlement (SD-009 — CONFIRMED). The specific entitlement quantity from prepayment is DEFERRED to SD-026 and GD-1.
>
> 7. **Refund/Correction:** Refund and invoice cancellation entitlement effects are DEFERRED to the subsequent Finance → Enrollment integration contract governance gate.
>
> 8. **Identity Boundary:** The existing FinancialContract.enrollment_id correlation is sufficient for V1. Billing Account and Payment Allocation may require correlation expansion in the future.
>
> 9. **Non-Decisions:** This resolution does NOT decide: event names, payloads, schemas, APIs, brokers, sync/async, outbox/inbox, retries, transaction choreography, database changes, aggregate structure, SD-026, SD-017, GD-1, SD-034, Billing Account, Payment Allocation, partial payment rules, prepayment quantity, refund entitlement effects, or any implementation mechanism.
>
> **Next Governance Gate:** SD-026 (Fee → Entitlement Mapping) must be resolved before implementation can begin.

---

## 18. Consequences

### 18.1 Positive Consequences

1. **Governance principle established.** The Finance → Enrollment interaction has a clear governance foundation.
2. **Separation preserved.** Financial fact and entitlement eligibility are explicitly separated.
3. **SD-026 remains open.** The Board does not force a premature mapping decision.
4. **All boundaries preserved.** Finance, Enrollment, Attendance boundaries unchanged.
5. **V1 viable.** The existing correlation identity (enrollment_id) is sufficient for V1.
6. **Clear next step.** SD-026 resolution is identified as the next governance gate.

### 18.2 Negative Consequences

1. **SD-026 remains a blocker.** Implementation cannot begin until SD-026 is resolved. (This was already the case.)
2. **Partial payment behavior is undefined.** The Board cannot specify partial payment rules until SD-026 is resolved.
3. **Refund effects are undefined.** The Board cannot specify refund → entitlement rules until the subsequent governance gate.

### 18.3 Risks

| Risk | Severity | Mitigation |
|---|---|---|
| SD-026 takes too long to resolve | MEDIUM | Board should prioritize SD-026 resolution |
| SD-026 resolution conflicts with the governance principle | LOW | The principle is flexible enough to accommodate any SD-026 outcome |
| Billing Account / Payment Allocation changes the correlation model | LOW | Acknowledged; future governance concern |

---

## 19. Next Governance Gate

The next governance gate is:

**SD-026 — Fee → Entitlement Mapping**

This governance act will:

- Define the exact relationship between payment amount and entitlement quantity
- Determine the sufficiency condition for entitlement creation
- Resolve partial payment entitlement behavior
- Resolve prepayment entitlement quantity
- Enable the subsequent integration contract design

**This proposal does NOT authorize that next step.** The Board must explicitly authorize it.

---

**Finance → Enrollment Board Decision Proposal complete. No implementation was performed.**
