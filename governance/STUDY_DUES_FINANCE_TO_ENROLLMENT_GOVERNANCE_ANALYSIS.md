# Study Dues — Finance → Enrollment Governance Analysis

**Document Type:** Governance — Integration Contract Decision Analysis
**Date:** 2026-09-14
**Status:** BOARD-READY ANALYSIS — PENDING GOVERNANCE DECISION
**Mode:** GOVERNANCE / ARCHITECTURE ANALYSIS ONLY — NO IMPLEMENTATION
**Prerequisites:** ADR-046 (RATIFIED), STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md

---

## 1. Purpose

ADR-046 has been ratified. Enrollment BC owns Lesson Entitlement, Entitlement Balance, Entitlement Consumption, and Carry-Over. Finance BC owns FinancialContract, Invoice, Payment, Refund, Monetary Truth, and Financial Settlement.

This document answers the Gate 1 governance question:

**"What authoritative financial fact is sufficient for Enrollment to create or support Lesson Entitlement?"**

This is a governance-level analysis. It determines the business semantics of the Finance → Enrollment interaction. It does NOT design the technical integration, select an event, define a payload, or implement anything.

---

## 2. Governance Baseline

The following are RATIFIED and MUST NOT be reopened:

| Decision | Source | Status |
|---|---|---|
| Enrollment owns Lesson Entitlement | ADR-046 | RATIFIED |
| Finance owns Monetary Truth | ADR-035 | FROZEN |
| Finance owns FinancialContract, Invoice, Payment, Refund | ADR-035 | FROZEN |
| Student ≠ Payer | SD-036, ADR-037 | RATIFIED |
| Guardian ≠ Billing Account | SD-037, ADR-037 | RATIFIED |
| Financial obligation is anchored to enrollment | SD-005, ADR-035 | RATIFIED |
| Payment is recorded against invoice | SD-008, ADR-035 | RATIFIED |
| Prepayment is allowed | SD-009 | CONFIRMED |
| Entitlement is scoped to subject enrollment | SD-013, SD-014 | CONFIRMED |
| Financial debt does not automatically block attendance | SD-028 | CONFIRMED |

The following MUST remain open:

| Item | Status |
|---|---|
| SD-026 — Fee → Entitlement Mapping | OPEN |
| SD-017 — Unjustified ABSENT behavior | OPEN |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED |
| Billing Account | DEFERRED |
| Payment Allocation | DEFERRED |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED |

---

## 3. Finance Authority

Finance is the authoritative source for the following facts. Each is classified against current governance evidence.

| Fact | Classification | Governance Evidence |
|---|---|---|
| Payment existence | RATIFIED | ADR-035: Payment is a first-class entity in the Finance aggregate |
| Payment amount | RATIFIED | ADR-035: Payment carries amount; payment reduces invoice balance |
| Payment method | RATIFIED | ADR-035: Six payment methods (CASH/CHEQUE/CARD/BANK_TRANSFER/ONLINE/WALLET) |
| Payment → Invoice association | RATIFIED | ADR-035: Payment.invoice_id FK; payment is recorded against invoice |
| Invoice state | RATIFIED | ADR-035: PENDING / PARTIALLY_PAID / PAID / CANCELLED |
| Invoice amount | RATIFIED | ADR-035: Invoice carries total amount |
| FinancialContract existence | RATIFIED | ADR-035: FinancialContract is the top-level financial entity |
| FinancialContract → Enrollment association | RATIFIED | ADR-035: FinancialContract.enrollment_id FK (NOT NULL) |
| Financial obligation amount | RATIFIED | ADR-035: FinancialContract.base_amount |
| Outstanding amount | CONFIRMED | SD-027: Outstanding exists but is blocked by GD-1 for formal governance |
| Refund | RATIFIED | ADR-040: RefundRecorded event ratified; refund is within Finance boundary |
| Payment reversal | OUT OF SCOPE | Not part of current governance; reversal semantics are deferred |
| Prepayment | CONFIRMED | SD-009: Prepayment is allowed; V1 blocks overpayment (intentional V1 simplification) |
| Payment covers multiple obligations | DEFERRED | SD-010: Known but deferred for V1 |
| Multiple invoices per payment | DEFERRED | SD-038/SD-040: Billing Account / Payment Allocation deferred |

**Finance is NOT authoritative for:**

| Fact | Owner | Reason |
|---|---|---|
| Entitlement | Enrollment | ADR-046 |
| Entitlement balance | Enrollment | ADR-046 |
| Entitlement quantity | Enrollment (per SD-026 rule) | ADR-046 |
| Entitlement scope | Enrollment | ADR-013, SD-014 |
| Attendance status | Attendance | ADR-032 |

---

## 4. Enrollment Authority

Enrollment is the authoritative source for:

| Fact | Classification | Governance Evidence |
|---|---|---|
| Lesson Entitlement lifecycle | RATIFIED | ADR-046 |
| Entitlement balance | RATIFIED | ADR-046 |
| Entitlement consumption | RATIFIED | ADR-046 |
| Carry-Over | RATIFIED | ADR-046 |
| Entitlement scope (per subject enrollment) | RATIFIED | ADR-046, SD-013, SD-014 |
| Enrollment lifecycle | RATIFIED | ADR-029 |
| Group assignment | RATIFIED | ADR-029 |
| Subject enrollment | RATIFIED | ADR-029 |

**Enrollment is NOT authoritative for:**

| Fact | Owner | Reason |
|---|---|---|
| Payment existence | Finance | ADR-035 |
| Payment amount | Finance | ADR-035 |
| Invoice state | Finance | ADR-035 |
| Financial obligation | Finance | ADR-035 |
| Monetary truth | Finance | ADR-035 |

---

## 5. Financial Fact vs Entitlement Eligibility

This section is critical. The governance evidence supports a clear separation between two distinct concepts:

### 5.1 Financial Fact

The **financial fact** is what Finance establishes authoritatively:

- A payment exists for a specific enrollment
- The payment has a specific amount
- The payment is recorded against a specific invoice
- The invoice has a specific state
- The financial obligation has a specific amount

**This is Finance's authority.** Finance establishes the financial fact. No other BC may create or contradict a financial fact.

### 5.2 Entitlement Eligibility

**Entitlement eligibility** is what Enrollment determines based on:

- The financial fact (from Finance)
- The applicable entitlement rules (governed separately)

**This is Enrollment's authority.** Enrollment determines whether, when, and how much entitlement to create based on the financial fact and the applicable rules.

### 5.3 The Critical Separation

The governance evidence supports this separation:

| Concept | Owner | Source |
|---|---|---|
| Financial fact existence | Finance | ADR-035 |
| Financial fact sufficiency for entitlement | Governance decision | SD-026 (OPEN) |
| Entitlement creation | Enrollment | ADR-046 |
| Entitlement quantity | Enrollment (per governed rule) | SD-026 (OPEN) |
| Entitlement scope | Enrollment | SD-013, SD-014 |

**This separation is required because:**

1. SD-026 (fee → entitlement mapping) is OPEN — the exact relationship between payment amount and entitlement quantity is not yet governed
2. Finance does not own entitlement — Finance cannot and should not determine entitlement quantity
3. Enrollment does not own monetary truth — Enrollment cannot and should not determine payment sufficiency

The Finance → Enrollment contract must communicate the **financial fact**. The **entitlement eligibility** is determined by Enrollment applying the governed rule to that fact.

### 5.4 Why This Distinction Matters

Without this separation:

- If Finance determined entitlement quantity, Finance would need to own entitlement (violating ADR-046)
- If Enrollment determined payment sufficiency, Enrollment would need to own monetary truth (violating ADR-035)
- If the contract collapsed both concepts, the contract itself would become a second source of truth (violating the no-duplicate-truth invariant)

The separation preserves both ownership boundaries and leaves SD-026 open for future governance.

---

## 6. Payment States

Each payment state has specific financial truth and entitlement implications.

### 6.1 Unpaid Invoice

| Dimension | Classification |
|---|---|
| Financial truth | Invoice exists; no payment recorded against it |
| Entitlement implication | No financial fact exists to support entitlement creation |
| Governance status | RATIFIED (ADR-035) |
| Unresolved question | None — no entitlement is expected without a financial fact |

### 6.2 Partially Paid Invoice

| Dimension | Classification |
|---|---|
| Financial truth | Payment exists; invoice balance is partially reduced |
| Entitlement implication | NOT DECIDED — depends on SD-026 and future governance |
| Governance status | SD-026 OPEN |
| Unresolved question | Does partial payment create partial entitlement? Does it create full entitlement? Does it create no entitlement until full payment? |

**Important:** Current governance does NOT establish that partial payment automatically creates entitlement. This depends on SD-026 and potentially on Billing Account / Payment Allocation governance.

### 6.3 Fully Paid Invoice

| Dimension | Classification |
|---|---|
| Financial truth | Payment exists; invoice balance is zero |
| Entitlement implication | NOT DECIDED — the financial fact exists, but the entitlement rule is governed by SD-026 |
| Governance status | SD-026 OPEN |
| Unresolved question | Does full payment automatically create entitlement? What quantity? What scope? |

**Important:** Even full payment does not automatically create entitlement without a governed rule (SD-026). The financial fact is necessary but may not be sufficient by itself.

### 6.4 Prepayment

| Dimension | Classification |
|---|---|
| Financial truth | Payment exists exceeding current invoice amount; overpayment exists |
| Entitlement implication | CONFIRMED that prepayment is allowed (SD-009); NOT DECIDED how it maps to entitlement |
| Governance status | SD-009 CONFIRMED; SD-026 OPEN |
| Unresolved question | How does prepayment map to entitlement quantity? Multiple periods? Proportional? |

### 6.5 Overpayment

| Dimension | Classification |
|---|---|
| Financial truth | Payment exceeds invoice amount |
| Entitlement implication | CONFIRMED that overpayment is allowed in principle (SD-009); V1 blocks overpayment (intentional simplification) |
| Governance status | SD-009 CONFIRMED; V1 restriction is intentional |
| Unresolved question | Same as prepayment — how does excess payment map to entitlement? |

### 6.6 Refund

| Dimension | Classification |
|---|---|
| Financial truth | RefundRecorded exists within Finance (ADR-040); financial correction is authoritative in Finance |
| Entitlement implication | NOT DECIDED — what happens to entitlement after refund? |
| Governance status | Refund is RATIFIED (ADR-040); entitlement effect is NOT DECIDED |
| Unresolved question | Should entitlement be reduced after refund? How? When? What if entitlement was already consumed? |

### 6.7 Payment Reversal

| Dimension | Classification |
|---|---|
| Financial truth | OUT OF SCOPE — payment reversal is not part of current governance |
| Entitlement implication | NOT DECIDED |
| Governance status | OUT OF SCOPE |
| Unresolved question | Entire payment reversal semantics are deferred |

### 6.8 Cancelled Invoice

| Dimension | Classification |
|---|---|
| Financial truth | Invoice state = CANCELLED (ADR-035) |
| Entitlement implication | NOT DECIDED — what happens to entitlement if the underlying invoice is cancelled? |
| Governance status | Invoice cancellation is RATIFIED (ADR-035); entitlement effect is NOT DECIDED |
| Unresolved question | Should entitlement be revoked if the invoice that supported it is cancelled? |

---

## 7. Prepayment

Prepayment is CONFIRMED as business truth (SD-009):

- A guardian/payer may pay more than the current obligation
- Prepayment creates or maintains entitlement/credit

**What this means for Finance → Enrollment:**

The financial fact for prepayment is:

- Payment exists
- Payment amount exceeds the current invoice amount
- The excess amount is a prepayment

**What remains undecided:**

| Question | Status |
|---|---|
| How many future periods does prepayment cover? | OPEN — depends on GD-1 (period definition) |
| How is entitlement quantity calculated from prepayment? | OPEN — depends on SD-026 |
| How is prepayment allocated across periods? | DEFERRED — depends on Payment Allocation governance |
| How is prepayment represented in the financial fact? | DOWNSTREAM — integration contract decision |

**What the Finance → Enrollment contract must communicate:**

At minimum, the contract must communicate that a financial fact exists with a prepayment component. The exact semantics of how that prepayment maps to entitlement are governed by SD-026 and GD-1, not by the integration contract.

---

## 8. Partial Payment

Partial payment exists in the Finance model:

- A payment is recorded against an invoice
- The payment amount is less than the invoice amount
- The invoice state becomes PARTIALLY_PAID

**Can current governance establish that partial payment automatically creates entitlement?**

**No.** Current governance does NOT establish this.

| Evidence | Implication |
|---|---|
| SD-009 says prepayment is allowed | Does not establish partial payment → entitlement |
| SD-012 says payment creates entitlement | Does not specify partial payment behavior |
| SD-026 is OPEN | Fee → entitlement mapping is undecided |
| ADR-035 FROZEN | Finance owns the payment fact but does not own entitlement semantics |

**The explicit statement:** Whether partial payment creates entitlement, and if so in what quantity, is NOT decided by current governance. This depends on SD-026 and potentially on Billing Account / Payment Allocation governance.

---

## 9. Refund / Reversal / Correction

### 9.1 Refund

Finance remains authoritative for the financial correction (ADR-040 — RefundRecorded is ratified).

The future integration contract must eventually define:

- What happens to entitlement when a refund occurs
- Whether entitlement is reduced
- Whether already-consumed entitlement is affected
- The timing and sequencing of the financial correction relative to the entitlement correction

**NOT DECIDED:** The exact effect of refund on entitlement. This is a downstream integration contract decision.

### 9.2 Payment Reversal

OUT OF SCOPE. Payment reversal is not part of current governance.

### 9.3 Invoice Cancellation

Finance remains authoritative for invoice cancellation (ADR-035 — CANCELLED state is ratified).

The future integration contract must eventually define:

- What happens to entitlement when the supporting invoice is cancelled
- Whether entitlement is revoked
- Whether already-consumed entitlement is affected

**NOT DECIDED:** The exact effect of invoice cancellation on entitlement.

### 9.4 The Governance Principle

For all financial corrections:

- Finance remains authoritative for the financial fact
- Enrollment remains authoritative for the entitlement
- The future integration contract must define the business semantics of financial corrections and their effect on entitlement
- The exact mechanism is NOT decided by this analysis

---

## 10. Payment Allocation and Billing Account Dependencies

### 10.1 Payment Allocation

Payment Allocation is DEFERRED (SD-010, SD-040).

**Governance limitation for Finance → Enrollment:**

When Payment Allocation is introduced:

- One payment may cover multiple invoices
- One payment may cover multiple enrollments
- One payment may cover multiple children

This creates a governance question: if a single payment covers multiple enrollments, how is the payment fact communicated to each enrollment's entitlement owner?

**This limitation is acknowledged but NOT solved by this analysis.** Payment Allocation governance is deferred.

### 10.2 Billing Account

Billing Account is DEFERRED (SD-038, SD-039).

**Governance limitation for Finance → Enrollment:**

When Billing Account is introduced:

- A Billing Account may cover multiple students
- Financial responsibility may span multiple enrollments
- Payment scoping may need to account for family-level billing

This creates a governance question: how does the financial fact identification account for Billing Account context?

**This limitation is acknowledged but NOT solved by this analysis.** Billing Account governance is deferred.

### 10.3 Impact on Current Analysis

The current analysis assumes the simplest case: one payment against one invoice for one enrollment. This is consistent with the current V1 implementation (ADR-035 — each payment is against one invoice, one enrollment).

When Payment Allocation and Billing Account are introduced, the Finance → Enrollment contract may need to communicate additional scoping information. This is a future governance concern, not a current blocker.

---

## 11. Identity and Correlation Concepts

The following entities must be conceptually identifiable across the Finance → Enrollment boundary:

### 11.1 Conceptually Required Identities

| Identity | Owner | Why Required |
|---|---|---|
| Enrollment | Enrollment | The financial obligation is anchored to enrollment (SD-005) |
| Subject Enrollment | Enrollment | Entitlement is scoped to subject enrollment (SD-013, SD-014) |
| FinancialContract | Finance | The top-level financial entity |
| Invoice | Finance | Payment is recorded against invoice (SD-008) |
| Payment | Finance | The authoritative financial fact |

### 11.2 Important Identity Distinctions

| Distinction | Source |
|---|---|
| Student ≠ Payer | SD-036, ADR-037 |
| Guardian ≠ Billing Account | SD-037, ADR-037 |

**Do NOT collapse these identities.** The financial fact is identified by enrollment, not by student. The payer is not the student. The billing account is not the guardian.

### 11.3 Technical Payload Distinction

This analysis identifies **conceptually required identities** — the entities that must be recognizable across the boundary. The exact technical representation (field names, types, serialization) is a downstream integration contract decision.

---

## 12. Source-of-Truth Rules

The future Finance → Enrollment contract MUST NOT create a second source of truth.

| Rule | Finance | Enrollment |
|---|---|---|
| Money received | Authoritative | Consumer (informational only) |
| Financial obligation | Authoritative | — |
| Invoice state | Authoritative | — |
| Outstanding financial balance | Authoritative | — |
| Entitlement | — | Authoritative |
| Entitlement balance | — | Authoritative |
| Entitlement consumption | — | Authoritative |
| Carry-over | — | Authoritative |

The contract communicates a financial fact from Finance to Enrollment. It must not:

- Duplicate financial truth in Enrollment
- Duplicate entitlement truth in Finance
- Create a third source of truth in the contract itself

---

## 13. Business Invariants

The following invariants are affected by or relevant to the Finance → Enrollment interaction:

| # | Invariant | Source | Preserved How |
|---|---|---|---|
| 1 | Finance owns monetary truth | ADR-035 | Finance establishes the financial fact; Enrollment consumes it |
| 2 | Enrollment owns entitlement truth | ADR-046 | Enrollment determines entitlement based on the financial fact |
| 3 | Financial obligation is anchored to enrollment | SD-005, ADR-035 | The financial fact is identified by enrollment |
| 4 | Payment is recorded against invoice | SD-008, ADR-035 | Within Finance boundary |
| 5 | Prepayment is allowed | SD-009 | Financial fact includes prepayment component |
| 6 | Entitlement is scoped to subject enrollment | SD-013, SD-014 | Enrollment determines scope independently |
| 7 | Debt does not automatically block attendance | SD-028 | The contract must not introduce a financial gate |
| 8 | No duplicate source of truth | ADR-046 | Contract communicates fact, does not duplicate ownership |
| 9 | Payment must not create duplicate entitlement | SD-015 (implicit) | Enrollment must process idempotently |
| 10 | Financial correction must not silently leave invalid entitlement | — | Future contract must define correction semantics |
| 11 | Student ≠ Payer | SD-036, ADR-037 | Financial fact is identified by enrollment, not student |
| 12 | Guardian ≠ Billing Account | SD-037, ADR-037 | Not collapsed in the contract |

---

## 14. Governance Decision Matrix

| Question | Current Governance Answer | Status | Dependency |
|---|---|---|---|
| What financial fact is authoritative? | Payment existence, amount, invoice association | RATIFIED | ADR-035 |
| What makes the financial fact sufficient for entitlement? | NOT DECIDED — depends on governed entitlement rules | OPEN | SD-026 |
| Does payment automatically create entitlement? | NOT DECIDED — SD-012 says "may create or support" but the rule is OPEN | OPEN | SD-026 |
| Does partial payment create entitlement? | NOT DECIDED | OPEN | SD-026 |
| Does full payment create entitlement? | NOT DECIDED — the financial fact exists but the rule is OPEN | OPEN | SD-026 |
| Does prepayment create entitlement? | CONFIRMED that prepayment creates/maintains entitlement (SD-009); quantity is OPEN | CONFIRMED (existence) / OPEN (quantity) | SD-026, GD-1 |
| How is entitlement quantity determined? | NOT DECIDED | OPEN | SD-026 |
| How is entitlement scope determined? | Scoped to subject enrollment (SD-013, SD-014) | CONFIRMED | ADR-046 |
| What happens after refund? | NOT DECIDED | DOWNSTREAM | Future integration contract |
| What happens after payment reversal? | NOT DECIDED | OUT OF SCOPE | Deferred |
| What happens after invoice cancellation? | NOT DECIDED | DOWNSTREAM | Future integration contract |
| What identity must correlate payment to enrollment? | FinancialContract.enrollment_id (ADR-035) | RATIFIED | ADR-035 |
| What happens when Billing Account is introduced? | NOT DECIDED | DEFERRED | Billing Account governance |
| What happens when Payment Allocation is introduced? | NOT DECIDED | DEFERRED | Payment Allocation governance |

---

## 15. Open Questions

The following questions remain open and are NOT answered by this analysis:

| # | Question | Status |
|---|---|---|
| 1 | What specific Finance fact constitutes the authoritative basis for entitlement evaluation? | PARTIALLY ANSWERED — financial fact is identified; sufficiency is OPEN |
| 2 | Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact? | OPEN — depends on SD-026 |
| 3 | Does partial payment create entitlement? | OPEN — depends on SD-026 |
| 4 | Does prepayment create entitlement immediately or only according to period/rule governance? | OPEN — depends on SD-026, GD-1 |
| 5 | How should refunds/reversals affect already-created entitlement? | DOWNSTREAM — future integration contract |
| 6 | What correlation identity is required between Finance and Enrollment? | PARTIALLY ANSWERED — enrollment_id is required; additional identity is DOWNSTREAM |
| 7 | Which decisions must wait for SD-026? | Questions 1–4 above |
| 8 | Which decisions must wait for Billing Account / Payment Allocation? | Scoping of financial fact to multiple enrollments |
| 9 | Which questions require a dedicated ADR? | To be determined by Board |

---

## 16. Recommendation

The Finance → Enrollment Governance Analysis is complete. The analysis establishes:

**What is decided:**

- Finance establishes the authoritative financial fact (payment existence, amount, invoice association)
- Enrollment determines entitlement state based on that fact and the applicable entitlement rules
- The financial fact is identified by enrollment (FinancialContract.enrollment_id)
- Student ≠ Payer and Guardian ≠ Billing Account are preserved in the contract boundary

**What is NOT decided:**

- The specific financial fact that constitutes sufficiency for entitlement (SD-026)
- Entitlement quantity determination (SD-026)
- Partial payment entitlement semantics (SD-026)
- Prepayment entitlement quantity (SD-026, GD-1)
- Refund/reversal entitlement effects (downstream integration contract)
- Billing Account / Payment Allocation scoping (deferred)

**Proposed Governance Principle:**

"Finance establishes the authoritative financial fact. Enrollment determines entitlement state based on that fact and the applicable entitlement rules."

**Evaluation:** This principle is supported by current governance evidence. It:

- Preserves Finance ownership of monetary truth (ADR-035)
- Preserves Enrollment ownership of entitlement truth (ADR-046)
- Keeps SD-026 open (does not decide the mapping rule)
- Does not create a duplicate source of truth

**Classification:** GOVERNANCE PRINCIPLE / RECOMMENDATION — not an implementation decision.

The Board should review this analysis and answer the Board Questions (Section 17) to advance Gate 1 governance.

---

## 17. Board Decision Required

The following questions require Board decisions:

1. **What Finance fact constitutes the authoritative financial basis for entitlement evaluation?** Is it payment existence alone? Payment existence plus a minimum amount? Invoice state? This determines what information Enrollment needs from Finance.

2. **Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact?** The current analysis identifies the financial fact but leaves the trigger condition open.

3. **Does partial payment create entitlement? If so, under what rule?** This is currently OPEN and depends on SD-026.

4. **Does prepayment create entitlement immediately or only according to period/rule governance?** SD-009 confirms prepayment creates/maintains entitlement, but the timing and quantity are OPEN.

5. **How should refunds/reversals affect already-created entitlement?** Finance remains authoritative for the financial correction. The effect on entitlement is a downstream integration contract decision.

6. **What correlation identity is required between Finance and Enrollment?** The enrollment_id association is established (ADR-035). Additional identity requirements are DOWNSTREAM.

7. **Which decisions must wait for SD-026?** Entitlement quantity, partial payment semantics, prepayment quantity — all depend on SD-026.

8. **Which decisions must wait for Billing Account / Payment Allocation governance?** Scoping of financial fact to multiple enrollments depends on these deferred items.

9. **Which questions require a dedicated ADR?** To be determined by the Board after reviewing this analysis.

---

## 18. Non-Decisions

This analysis explicitly does NOT decide:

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
| Refund entitlement effect | DOWNSTREAM | Future integration contract |
| Invoice cancellation entitlement effect | DOWNSTREAM | Future integration contract |

---

## 19. Next Governance Step

The next governance step is:

**Gate 1 Board Decision** — the Board reviews this analysis and answers the Board Questions (Section 17) to establish the governance boundary for the Finance → Enrollment interaction.

This decision will:

- Classify the financial fact sufficiency rule
- Determine whether SD-026 must be resolved before or alongside the integration contract
- Establish the governance principle as approved or modified
- Identify which questions require a dedicated ADR

**This document does NOT authorize that next step.** The Board must explicitly authorize it.

---

**Finance → Enrollment Governance Analysis complete. No implementation was performed.**
