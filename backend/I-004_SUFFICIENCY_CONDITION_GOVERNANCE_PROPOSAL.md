# I-004 — Sufficiency Condition Governance Decision Proposal

**Document Type:** Governance — Board Decision Proposal
**Date:** 2026-09-14
**Revision:** 2
**Status:** GOVERNANCE DECISION PROPOSAL — REVISION 2 — BLOCKED BY SD-026-D DEPENDENCY
**Mode:** GOVERNANCE DECISION ONLY — NO IMPLEMENTATION
**Target:** Architecture Board / Product Owner
**Prerequisites:** Gate 1 (APPROVED), Integration Contract Governance (APPROVED), SD-026-A/B/C (APPROVED), SD-026-D (APPROVED DEFERMENT), ADR-046 (RATIFIED), ADR-047 (RATIFIED), ADR-035 (FROZEN), ADR-044 (RATIFIED)

**This document does NOT modify any existing ADR, governance document, or code.**

**Revision 2 correction:** Revision 1 contained a governance contradiction (Model Beta listed PARTIALLY_PAID as qualifying, implicitly resolving SD-026-D). Revision 2 corrects this by exposing the SD-026-D dependency as a Board decision surface, establishing the Path A / Path B model eligibility framework, and classifying each candidate model by its Path A eligibility.

---

## 1. Executive Summary

Gate 1 is approved: "Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules." Integration Contract Governance is approved. SD-026-A/B/C are approved. SD-026-D defers 15 sub-cases including partial payment.

**One governance blocker remains:** the exact sufficiency condition for standard paid entitlement creation.

**One governance dependency complicates this blocker:** the sufficiency condition cannot be presented as fully resolved if choosing that condition would necessarily determine the treatment of partial payment. SD-026-D explicitly defers partial-payment behavior. The Board must therefore decide whether to:

**Path A:** Resolve the exact sufficiency condition while preserving SD-026-D as deferred, but only if the resulting predicate genuinely does not determine partial-payment sufficiency.

**OR**

**Path B:** Treat SD-026-D as a prerequisite dependency and resolve partial-payment governance before finalizing the sufficiency condition.

This proposal defines the business decision surface, exposes the SD-026-D dependency, and presents both governance paths for Board resolution.

**This proposal does NOT invent the sufficiency condition.** It does NOT select Path A or Path B. It presents the decision surface for Board resolution.

---

## 2. Governance Context

### 2.1 What Is Already Decided (Fixed — Must NOT Be Changed)

| Decision | Source | Status | Scope |
|----------|--------|--------|-------|
| Enrollment owns LessonEntitlement | ADR-046 | RATIFIED | Ownership |
| Finance owns Monetary Truth | ADR-035 | FROZEN | Ownership |
| Group provides session-configuration input | ADR-047 / SD-026-A | APPROVED | Configuration source |
| No universal price→session formula | ADR-047 / SD-026-B | APPROVED | Formula prohibition |
| Payment amount confirms financial basis; does NOT derive session count | ADR-047 / SD-026-C | APPROVED | Payment role |
| 15 deferred sub-cases (partial, discount, refund, prepayment allocation, bonus, trial, manual) | ADR-047 / SD-026-D | APPROVED DEFERMENT | Scope boundary |
| Gate 1: Finance supplies financial facts; Enrollment determines entitlement state | Gate 1 Board Decision | APPROVED | Integration principle |
| Finance facts cross boundary: payment existence, enrollment association, applicable invoice financial state | Integration Contract Decision Proposal §5.2 | APPROVED | Contract scope |
| Duplicate facts must not cause duplicate truth | Integration Contract Decision Proposal §11 | APPROVED | Invariant |
| Failure to propagate must not cause permanent divergence | Integration Contract Decision Proposal §13 | APPROVED | Invariant |

### 2.2 What Is NOT Decided (This Proposal's Scope)

| Question | Status | Why It Is Open |
|----------|--------|----------------|
| Under what exact conditions are Finance facts sufficient for entitlement creation? | **OPEN / BLOCKING** | No governance artifact specifies the predicate |
| How does invoice financial state participate in sufficiency? | **OPEN** | Available fact approved; interpretation not approved |
| How are multiple PaymentRecorded events for the same enrollment handled? | **OPEN** | No governance artifact addresses this |
| What is the relationship between Group session configuration and the sufficiency decision? | **OPEN** | SD-026-A approves the principle; integration with sufficiency not specified |
| What happens when an existing entitlement is already present? | **OPEN** | No governance artifact defines create vs. update vs. skip |
| Can the sufficiency condition be finalized without resolving SD-026-D? | **OPEN / BLOCKING** | Depends on the chosen predicate's interaction with partial payment |

### 2.3 What Is Deferred (NOT Part of This Gate)

| Decision | Source | Status |
|----------|--------|--------|
| **Partial payment → entitlement** | **SD-026-D** | **DEFERRED — MUST NOT BE RESOLVED BY THIS PROPOSAL** |
| Discount → entitlement effect | SD-026-D | DEFERRED |
| Refund → entitlement effect | SD-026-D | DEFERRED |
| Reversal → entitlement effect | SD-026-D | DEFERRED |
| Multi-period prepayment quantity/allocation | SD-026-D | DEFERRED |
| Bonus / trial / manual entitlement paths | SD-026-D | DEFERRED |
| Unjustified ABSENT behavior | SD-017 | OPEN (separate gate) |
| Subject-change price difference | SD-034 | GOVERNANCE REQUIRED (separate gate) |
| Billing Account | SD-038 | DEFERRED |
| Payment Allocation | SD-040 | DEFERRED |
| Entitlement expiration / validity | — | NOT DECIDED |
| GD-1 billing cadence | GD-1 | UNRESOLVED |

---

## 3. Critical Distinction: Financial Facts vs. Sufficiency Condition

The approved governance establishes two separate concepts that must not be collapsed:

### Financial Facts (APPROVED — What Crosses the Boundary)

Finance supplies authoritative financial facts to Enrollment. These are:

| Fact | Description | Approved By |
|------|-------------|-------------|
| Payment existence | A payment exists (payment_id) | Integration Contract §5.2 |
| Enrollment association | The payment is associated with a specific enrollment (enrollment_id) | Integration Contract §5.2 |
| Invoice financial state | The applicable invoice state (PENDING / PARTIALLY_PAID / PAID / CANCELLED) | Integration Contract §5.2 |

**These facts are approved to cross the boundary.** They are available for Enrollment to evaluate. The approved integration facts remain fixed. The unresolved governance question is the sufficiency interpretation applied by Enrollment to those facts.

### Sufficiency Condition (OPEN — How Facts Are Interpreted)

The sufficiency condition is the governed predicate that determines when those financial facts are sufficient for Enrollment to create or update a LessonEntitlement.

**The approved financial facts do NOT themselves define sufficiency.** Invoice state crossing the boundary as an available fact is NOT the same as "invoice state != CANCELLED is the sufficiency condition." The fact that PARTIALLY_PAID is an available invoice state is NOT the same as "PARTIALLY_PAID means partial payment is sufficient for entitlement."

The sufficiency condition is what this proposal asks the Board to decide.

```
FINANCIAL FACTS (approved — fixed)
    ↓
AVAILABLE FOR ENROLLMENT TO EVALUATE
    ↓
SUFFICIENCY CONDITION (this proposal's scope — OPEN)
    ↓
IF SATISFIED → Enrollment creates/updates LessonEntitlement
IF NOT SATISFIED → Enrollment does not create/update entitlement
```

---

## 4. SD-026-D Dependency Analysis

### 4.1 The Dependency

SD-026-D explicitly defers 15 sub-cases, including **partial payment → entitlement behavior**. This means:

> **PARTIAL PAYMENT → ENTITLEMENT SUFFICIENCY = UNDECIDED**

The sufficiency condition cannot be presented as fully resolved if choosing that condition would necessarily determine the treatment of partial payment.

### 4.2 How This Dependency Manifests

The dependency arises because any sufficiency predicate that evaluates invoice state or payment characteristics may implicitly decide whether a partial payment creates entitlement:

| If the predicate says... | Then it implicitly decides... | SD-026-D impact |
|---------------------------|-------------------------------|-----------------|
| "Invoice must be PAID" | Partial payment does NOT create entitlement | Resolves SD-026-D (rejects sufficiency) |
| "Invoice must not be CANCELLED" | Partial payment MAY create entitlement (if invoice is PARTIALLY_PAID) | Does NOT resolve SD-026-D by itself — but combined with "any PaymentRecorded triggers evaluation," it effectively decides sufficiency |
| "Any PaymentRecorded triggers evaluation" | Partial payment DOES create entitlement (if invoice is not cancelled) | Resolves SD-026-D (approves sufficiency) |
| "Payment amount must exceed threshold" | Partial payment may or may not create entitlement depending on threshold | Resolves SD-026-D (introduces threshold rule) |
| "Payment amount is irrelevant; only existence matters" | Partial payment DOES create entitlement | Resolves SD-026-D (approves sufficiency) |

**Any predicate that resolves whether a partial payment creates or does not create entitlement is resolving SD-026-D, whether explicitly or implicitly.**

### 4.3 The Board Decision Surface

The Board must therefore decide one of the following governance paths:

**Path A — Resolve sufficiency independently of SD-026-D:**

The Board selects a sufficiency predicate that genuinely does NOT determine partial-payment behavior. This requires a predicate that:
- Does not list specific invoice states as qualifying or disqualifying
- Does not use payment amount as a threshold
- Does not treat "PaymentRecorded exists" as automatically sufficient
- Leaves the partial-payment question genuinely open

If Path A is chosen, the sufficiency condition would address only cases whose treatment can be determined without resolving any deferred SD-026-D case, and would explicitly not address partial payment. This proposal does not assume that full payment, PAID invoice state, or any other combination is itself already sufficient.

**Path B — Resolve SD-026-D as a prerequisite:**

The Board resolves partial-payment governance BEFORE finalizing the sufficiency condition. This allows the sufficiency predicate to incorporate the partial-payment decision without contradiction.

**This proposal does NOT choose between Path A and Path B.** This is a Board decision.

---

## 5. Business Decision Surface

### Q1 — Financial Basis (APPROVED — No Decision Required)

**The approved integration facts remain fixed.** The unresolved governance question is the sufficiency interpretation applied by Enrollment to those facts.

| Fact | Description | Ownership | Status |
|------|-------------|-----------|--------|
| Payment existence | A payment has been recorded (payment_id, paid_at) | Finance | APPROVED — crosses boundary |
| Enrollment association | The payment is associated with a specific enrollment (enrollment_id) | Finance (records); Enrollment (owns the enrollment) | APPROVED — crosses boundary |
| Invoice financial state | The current state of the applicable invoice (PENDING / PARTIALLY_PAID / PAID / CANCELLED) | Finance | APPROVED — crosses boundary |

**Finance internal state that does NOT cross:**

| Fact | Reason |
|------|--------|
| Invoice internal state machine transitions | Finance boundary (ADR-035) |
| Payment allocation logic | DEFERRED (SD-040) |
| Refund mechanics | DEFERRED (ADR-040) |
| Financial obligation calculation | Finance boundary |

**No Board decision is required on Q1.** The facts are already approved. The question is how Enrollment interprets them (Q2).

### Q2 — Sufficiency Predicate

**Question:** What exact business predicate determines SUFFICIENT vs. NOT SUFFICIENT for standard paid entitlement?

The proposal presents four candidate models for Board consideration. **Each model is annotated with its SD-026-D interaction and its Path A / Path B eligibility.** No model is recommended; they are decision surfaces.

**Decision 0 is a prerequisite.** The Board must decide Path A or Path B (§4.3) before a model can be selected. The model eligibility depends on that decision:

- **Under Path A:** Only a predicate that genuinely does NOT determine partial-payment sufficiency may be considered.
- **Under Path B:** After the Board explicitly resolves SD-026-D partial-payment semantics, any predicate incorporating that resolution may be considered.

**Important:** These are decision options, not recommendations presented as facts.

---

#### Model Alpha: "Valid Payment Exists"

**Definition:** A standard paid LessonEntitlement is created when a valid PaymentRecorded fact arrives for an enrollment, and no entitlement currently exists for that enrollment.

**Predicate:**
```
PaymentRecorded exists
  AND enrollment_id is valid
  AND no LessonEntitlement exists for this enrollment
  → CREATE entitlement
```

**Business meaning:** Any recorded payment triggers entitlement creation (one-time). The payment establishes the financial basis; entitlement is created once per enrollment.

**SD-026-D interaction:** This model treats ANY PaymentRecorded as sufficient. This includes partial payments. **If adopted, this model resolves SD-026-D by deciding that partial payment IS sufficient for entitlement creation.**

**Path A eligibility:** **NOT ELIGIBLE.** Alpha necessarily resolves SD-026-D because PaymentRecorded includes partial payments. Alpha can only be considered if Path B is selected and the Board explicitly accepts the corresponding partial-payment decision (partial payment → sufficient).

**Path B eligibility:** Eligible for consideration after the Board explicitly resolves SD-026-D partial-payment semantics (approving that partial payment IS sufficient for entitlement creation).

**Advantages:**
- Simplest possible rule
- Minimal coupling to Finance internal state
- Consistent with "payment is the trigger" (SD-012)

**Risks:**
- Does not account for invoice cancellation (what if payment is later reversed?)
- Does not account for multiple payments to the same enrollment
- Assumes one enrollment = one entitlement forever (not governed)
- Resolves SD-026-D implicitly (partial payment → sufficient)

**Interaction with existing rules:**
- SD-026-A: Compatible (Group config provides session count)
- SD-026-B: Compatible (no formula)
- SD-026-C: Compatible (payment confirms basis)
- SD-026-D: **RESOLVES partial payment (implicitly: sufficient)**

---

#### Model Beta: "Invoice State as Financial Context"

**Definition:** A standard paid LessonEntitlement is created when a valid PaymentRecorded fact arrives for an enrollment, the invoice is in a live (non-cancelled) state, and no entitlement currently exists for that enrollment.

**Predicate:**
```
PaymentRecorded exists
  AND enrollment_id is valid
  AND invoice financial state is NOT CANCELLED
  AND no LessonEntitlement exists for this enrollment
  → CREATE entitlement
```

**Business meaning:** The payment must be associated with a live invoice. A cancelled invoice does not constitute a qualifying financial basis. The predicate does NOT specify which non-CANCELLED states qualify; it only excludes CANCELLED.

**SD-026-D interaction:** This model evaluates CANCELLED as NOT SUFFICIENT, which determines the treatment of a deferred cancellation case. It also includes PARTIALLY_PAID as qualifying under `NOT CANCELLED`, which determines partial-payment sufficiency. **Beta as defined resolves SD-026-D in two ways: partial payment → sufficient (via NOT CANCELLED including PARTIALLY_PAID) and cancellation → NOT SUFFICIENT (via NOT CANCELLED excluding CANCELLED).** Any restriction to exclude PARTIALLY_PAID evaluates it as NOT SUFFICIENT, which also resolves SD-026-D.

**Path A eligibility:** **NOT ELIGIBLE.** As defined, Beta uses `invoice financial state is NOT CANCELLED`. This predicate evaluates CANCELLED as NOT SUFFICIENT, which determines the treatment of a deferred cancellation case (Invoice cancellation → entitlement effect = DEFERRED per SD-026-D). Additionally, `NOT CANCELLED` includes PARTIALLY_PAID as a qualifying state, which determines partial-payment sufficiency. A "restricted" version (e.g., `invoice != CANCELLED AND invoice != PARTIALLY_PAID`) would evaluate PARTIALLY_PAID as NOT SUFFICIENT, which also resolves SD-026-D. **No concrete invoice-state restriction on Model Beta can preserve SD-026-D as deferred.** Beta requires Path B.

**Path B eligibility:** Eligible for consideration after the Board explicitly resolves SD-026-D partial-payment semantics. Under Path B, the Board may adopt Beta with an interpretation that resolves PARTIALLY_PAID either as sufficient or insufficient.

**Advantages:**
- Accounts for invoice cancellation as a disqualifying condition
- Uses the available invoice financial state fact

**Risks:**
- `NOT CANCELLED` includes PARTIALLY_PAID, which determines partial-payment sufficiency
- `NOT CANCELLED` evaluates CANCELLED as NOT SUFFICIENT, which determines the treatment of a deferred cancellation case
- Any restriction to exclude PARTIALLY_PAID evaluates it as NOT SUFFICIENT, which also resolves SD-026-D
- Resolves SD-026-D regardless of interpretation

**Interaction with existing rules:**
- SD-026-A: Compatible
- SD-026-B: Compatible
- SD-026-C: Compatible
- SD-026-D: **RESOLVES partial payment (implicitly: sufficient via NOT CANCELLED) AND resolves cancellation effect**

---

#### Model Gamma: "Financial Basis + Group Configuration Resolvable"

**Definition:** A standard paid LessonEntitlement is created when a valid payment exists AND the applicable Group session-configuration input is resolvable for the enrollment's current group and period.

**Predicate:**
```
PaymentRecorded exists
  AND enrollment_id is valid
  AND Group session-configuration input is resolvable for this enrollment
  AND no LessonEntitlement exists for this enrollment
  → CREATE entitlement with total_lessons = Group's configured session count
```

**Business meaning:** The financial fact alone is not sufficient; the system must also be able to determine the session count from Group configuration before entitlement is created.

**SD-026-D interaction:** This model does not evaluate invoice state or payment amount. However, "PaymentRecorded exists" includes partial payments. **If a partial payment triggers a PaymentRecorded event, this model would treat it as sufficient (given Group config is resolvable).** This resolves SD-026-D implicitly (partial payment → sufficient).

**Path A eligibility:** **NOT ELIGIBLE.** Gamma necessarily resolves SD-026-D because PaymentRecorded includes partial payments. Gamma can only be considered under Path B after explicit governance of the partial-payment case.

**Path B eligibility:** Eligible for consideration after the Board explicitly resolves SD-026-D partial-payment semantics (approving that partial payment IS sufficient for entitlement creation).

**Advantages:**
- Ensures entitlement is created with correct session count from the start
- Prevents entitlement creation when Group configuration is missing
- Aligns with SD-026-A (Group provides session-configuration input)

**Risks:**
- Introduces a dependency on Group configuration availability
- If Group configuration is not yet available, entitlement creation is blocked
- More complex than Models Alpha and Beta
- Resolves SD-026-D implicitly (partial payment → sufficient)

**Interaction with existing rules:**
- SD-026-A: Strongly aligned (Group config is a prerequisite)
- SD-026-B: Compatible
- SD-026-C: Compatible
- SD-026-D: **RESOLVES partial payment (implicitly: sufficient)**

---

#### Model Delta: "Unambiguous Full-Payment Basis"

**Definition:** A standard paid LessonEntitlement is created when a valid PaymentRecorded fact arrives for an enrollment, the invoice state is PAID, and no entitlement currently exists for that enrollment.

**Predicate:**
```
PaymentRecorded exists
  AND enrollment_id is valid
  AND invoice financial state is PAID
  AND no LessonEntitlement exists for this enrollment
  → CREATE entitlement
```

**Business meaning:** Only a fully settled invoice constitutes an unambiguous financial basis for entitlement creation. Partial payments and pending invoices do not trigger entitlement.

**SD-026-D interaction:** This model explicitly requires invoice state = PAID. **Partial payment does NOT create entitlement under this model.** This resolves SD-026-D implicitly (partial payment → insufficient).

**Path A eligibility:** **NOT ELIGIBLE.** Delta resolves SD-026-D in the opposite direction: partial payment is insufficient. Delta requires Path B if the Board wants to adopt it.

**Path B eligibility:** Eligible for consideration after the Board explicitly resolves SD-026-D partial-payment semantics (approving that partial payment is NOT sufficient for entitlement creation).

**Advantages:**
- Unambiguous: only fully paid invoices trigger entitlement
- No ambiguity about partial payment
- Clean separation between payment and entitlement

**Risks:**
- Resolves SD-026-D implicitly (partial payment → insufficient)
- May delay entitlement creation until invoice is fully settled
- Does not align with MAS evidence that "payment is linked to session count" (owner expects payment to trigger entitlement, not full settlement)

**Interaction with existing rules:**
- SD-026-A: Compatible
- SD-026-B: Compatible
- SD-026-C: Compatible
- SD-026-D: **RESOLVES partial payment (implicitly: insufficient)**

---

### Q3 — Invoice State Role

**Question:** How should applicable invoice financial state participate in sufficiency evaluation?

**Available invoice states (ADR-035):**

| State | Description | Transition |
|-------|-------------|------------|
| PENDING | Invoice issued, no payment applied | Initial state |
| PARTIALLY_PAID | Some payment applied, balance > 0 | After partial payment |
| PAID | Fully settled, balance = 0 | Terminal (InvoiceSettled emitted) |
| CANCELLED | Invoice voided | Terminal (no open command path ratified) |

**Decision options:**

| Option | Description | SD-026-D Impact | Path A Eligible? |
|--------|-------------|-----------------|-------------------|
| **Invoice state not considered** | Sufficiency depends only on payment existence; invoice state is informational only | Resolves SD-026-D: partial payment → sufficient | **NO — requires Path B** |
| **Invoice state as disqualifying condition only** | CANCELLED invoice disqualifies; all other states are sufficient | Resolves SD-026-D: partial payment → sufficient (PARTIALLY_PAID is not CANCELLED) | **NO — requires Path B** |
| **Invoice state as qualifying condition (specific states)** | Only specific invoice states qualify (Board must specify which) | Resolves SD-026-D: any listed state is evaluated as SUFFICIENT; any unlisted state (including PARTIALLY_PAID if excluded) is evaluated as NOT SUFFICIENT | **NO — any explicit invoice-state predicate resolves deferred cases** |
| **Invoice state = PAID only** | Only fully settled invoice qualifies | Resolves SD-026-D: partial payment → insufficient | **NO — requires Path B** |
| **Invoice state deferred** | Do not consider invoice state in V1 sufficiency; handle in future governance | Does NOT resolve SD-026-D; but may leave cancellation gap | **YES — preserves SD-026-D deferral** |

**Critical:** Any invoice-state option that resolves whether PARTIALLY_PAID is sufficient or insufficient is resolving SD-026-D. The Board must be explicit about this.

**What must NOT be assumed:**
- "invoice_state != CANCELLED" is already the complete sufficiency condition — it is NOT approved as such
- Invoice state interpretation is a NEW governance decision, not an already-approved rule
- PARTIALLY_PAID being an available fact does NOT mean partial payment is sufficient for entitlement
- A predicate that evaluates CANCELLED as NOT SUFFICIENT preserves SD-026-D — it does NOT, because Invoice cancellation → entitlement effect is DEFERRED
- A predicate that excludes PARTIALLY_PAID without declaring it insufficient preserves SD-026-D — it does NOT, because it evaluates PARTIALLY_PAID as NOT SUFFICIENT

### Q4 — Payment Amount Role

**Preserved constraint (SD-026-C, APPROVED):** Payment amount does NOT mathematically determine lesson count.

**Decision options for the role of payment amount in sufficiency:**

| Option | Description | SD-026-D Impact | Path A Eligible? |
|--------|-------------|-----------------|-------------------|
| **Payment amount is not evaluated in sufficiency** | Sufficiency depends on payment existence and invoice state; amount is not considered | Does NOT resolve SD-026-D by itself (depends on invoice state choice) | **Depends on invoice state choice** |
| **Payment amount is relevant to sufficiency** | A minimum payment threshold or relationship to invoice amount is part of the sufficiency condition | Resolves SD-026-D: introduces a threshold rule for partial payment | **NO — requires Path B** |
| **Payment amount deliberately excluded from sufficiency** | Sufficiency explicitly ignores payment amount; amount is carried for traceability only | Does NOT resolve SD-026-D by itself (depends on other predicate choices) | **Depends on other predicate choices** |

**Important:** Even if payment amount is "relevant to sufficiency," it MUST NOT be used as a mathematical input to derive session count. The amount can confirm financial basis without determining lesson count.

**What must NOT be assumed:**
- "evidence only" wording disguises an actual sufficiency decision
- Payment amount relevance or exclusion does not by itself resolve SD-026-D

### Q5 — Group Session Configuration

**Approved principle (SD-026-A):** Group provides session-configuration input. Enrollment owns/applies the entitlement-creation rule.

**Decision:** What is the relationship between Group session configuration and the sufficiency decision?

| Option | Description | SD-026-D Impact |
|--------|-------------|-----------------|
| **Group config is part of sufficiency** | Entitlement cannot be created without resolvable Group session-configuration input (Model Gamma) | Does NOT resolve SD-026-D by itself |
| **Group config is used after sufficiency** | Sufficiency is determined by Finance facts alone; Group config is used to determine entitlement count after sufficiency is met | Does NOT resolve SD-026-D by itself |
| **Group config is always available** | Assume Group configuration is always resolvable at entitlement creation time | Does NOT resolve SD-026-D by itself |

**What must NOT be assumed:**
- Group session count is always 8 — SD-002's 8 is a business example (non-normative)
- Group session count is universal — different Groups have different configurations (MAS evidence: 4, 8, 12 sessions)
- Group owns entitlement creation — Group provides inputs; Enrollment owns the rule (ADR-046)
- Group configuration being available makes partial payment sufficient — sufficiency is a separate question

### Q6 — Multiple Legitimate Payments

**Question:** What happens when multiple legitimate PaymentRecorded facts exist for the same Enrollment?

**This is distinct from duplicate event delivery** (same event_id arriving twice — handled by InboxProcessor idempotency). This question addresses multiple genuinely different payments for the same enrollment.

**Possible business models:**

| Model | Description | SD-026-D Interaction | Path A Eligible? |
|-------|-------------|---------------------|-------------------|
| **A: One entitlement per enrollment, first payment creates** | First qualifying payment creates entitlement; subsequent payments do not create additional entitlements | If first payment is partial, this decides partial payment → sufficient | **NO — requires Path B if first payment may be partial** |
| **B: Each payment independently extends entitlement** | Each valid payment adds to the entitlement balance (session wallet top-up) | If partial payments extend, this decides partial payment → sufficient | **NO — requires Path B** |
| **C: Payments accumulate toward threshold before entitlement** | Payments accumulate until a governed threshold is met, then entitlement is created | Introduces a threshold — resolves SD-026-D (threshold rule) | **NO — requires Path B** |
| **D: Separate entitlements per payment period** | Each payment creates a time-scoped entitlement (monthly entitlement model) | Does not by itself resolve partial payment (depends on what "qualifies" for a period) | **Depends on period-qualifying criteria** |

**What must NOT be assumed:**
- One event = one new entitlement (not governed)
- One enrollment = one entitlement forever (not governed)
- Multiple payments create multiple entitlements (not governed)
- The current stub's `get_by_enrollment_id()` skip behavior is the governed rule (it is implementation, not governance)
- Multiple-payment accumulation resolves partial-payment semantics — it does so only if combined with a sufficiency predicate that allows partial payment

### Q7 — Prepayment

**Preserved (SD-009, SD-019, CONFIRMED):** Prepayment is allowed and creates entitlement.

**Preserved (SD-026-D, DEFERRED):** The exact entitlement quantity for multi-period prepayment is deferred.

**Decision for this proposal:** Does prepayment affect the sufficiency condition itself?

| Option | Description |
|--------|-------------|
| **Prepayment uses the same sufficiency condition as regular payment** | A prepayment is a PaymentRecorded; it passes the same predicate |
| **Prepayment has a separate sufficiency condition** | Different rules apply to prepayment (DEFERRED — not part of this gate) |

**Note:** Prepayment is a PaymentRecorded event. The sufficiency predicate applies to PaymentRecorded events. Whether prepayment and regular payment use the same predicate is a design question, not a new governance decision — unless the Board explicitly decides to differentiate them.

### Q8 — Partial Payment

**Preserved (SD-026-D, DEFERRED):** Partial payment entitlement behavior is explicitly deferred.

**THIS IS THE CRITICAL DEPENDENCY.** The sufficiency condition cannot be presented as fully resolved if choosing that condition would necessarily determine the treatment of partial payment.

**Dependency identification:**

| If the sufficiency condition... | Then it implicitly decides... | SD-026-D impact |
|---------------------------------|-------------------------------|-----------------|
| Requires invoice = PAID | Partial payment does NOT create entitlement | Resolves SD-026-D (rejects sufficiency) |
| Requires invoice != CANCELLED | Partial payment MAY create entitlement (PARTIALLY_PAID is not CANCELLED) | Resolves SD-026-D (approves sufficiency, depending on interpretation) |
| Treats any PaymentRecorded as sufficient | Partial payment DOES create entitlement | Resolves SD-026-D (approves sufficiency) |
| Requires payment amount >= threshold | Partial payment may or may not create entitlement | Resolves SD-026-D (introduces threshold) |
| Does not evaluate invoice state or payment amount | Partial payment behavior depends on other predicate choices | May or may not resolve SD-026-D |

**The Board must decide:** Is the sufficiency condition designed to leave partial-payment behavior genuinely open, or does the Board want to resolve SD-026-D as part of this governance gate?

**Under Path A (resolve independently):** Partial payment must remain **OUTSIDE CURRENT SUFFICIENCY DECISION**. This means:

- Partial payment is NOT evaluated to SUFFICIENT or NOT SUFFICIENT by this gate
- Partial payment remains DEFERRED / OUTSIDE CURRENT DECISION DOMAIN
- The sufficiency predicate must be designed so that partial-payment cases fall into the "outside current governed sufficiency domain" branch, NOT the "NOT SUFFICIENT" branch

The conceptual structure under Path A is:

```
Financial facts
    ↓
Is the case within the current governed sufficiency domain?
    ↓
    ├── YES → evaluate sufficiency → SUFFICIENT / NOT SUFFICIENT
    │
    └── NO  → DEFERRED / OUTSIDE THIS GATE
```

Under Path A, partial payment must remain in the **second branch**. It is NOT represented as NOT SUFFICIENT (because that would resolve SD-026-D). It is NOT represented as SUFFICIENT (because that would also resolve SD-026-D). It is **OUTSIDE CURRENT DECISION DOMAIN**.

**Under Path B (resolve SD-026-D first):** The Board explicitly resolves partial-payment governance (partial payment IS sufficient / partial payment is NOT sufficient / partial payment has a governed threshold), then the sufficiency predicate can incorporate that decision. **Choosing Path B does NOT itself resolve SD-026-D.** Path B is the governance sequence: resolve SD-026-D first, then finalize sufficiency.

### Q9 — Existing Entitlement

**Question:** What happens when a PaymentRecorded arrives and a LessonEntitlement already exists for the enrollment?

**Current stub behavior:** `get_by_enrollment_id()` → if exists, skip. This is implementation behavior, not a governed rule.

**Possible governed outcomes:**

| Outcome | Description | Implication |
|---------|-------------|-------------|
| **No-op (skip)** | Existing entitlement is not modified; new payment is informational only | One entitlement per enrollment |
| **Update existing** | Existing entitlement's total_lessons is updated based on new payment + Group config | Entitlement is mutable |
| **Create additional** | A new separate entitlement is created for the same enrollment | Multiple entitlements per enrollment |
| **Accumulate financial basis** | Payment is recorded but entitlement is not yet affected; accumulation may trigger later | Deferred entitlement creation |

**What must NOT be assumed:**
- Skip behavior is the governed rule (it is stub implementation)
- One enrollment = one entitlement forever (not governed)
- Multiple entitlements per enrollment are or are not allowed (not governed)

### Q10 — Standard Paid Path

**Definition:** The standard paid entitlement path is the entitlement-creation mechanism triggered by a valid PaymentRecorded event, governed by SD-012 and SD-026-A/B/C.

**What IS the standard paid path:**
- Payment exists as an authoritative financial fact
- Enrollment receives the fact
- Enrollment evaluates the governed entitlement rule
- If sufficiency condition is met → entitlement is created/updated

**What is NOT the standard paid path (and remains outside this gate):**

| Non-Standard Path | Governance Status |
|-------------------|-------------------|
| Bonus entitlement | SD-026-D DEFERRED |
| Trial / free entitlement | SD-026-D DEFERRED |
| Manual adjustment | SD-026-D DEFERRED |
| Promotional entitlement | NOT GOVERNED |
| Administrative override | NOT GOVERNED |
| Carry-over (prior period unused) | SD-022/SD-023 CONFIRMED; separate from creation rule |
| Group transfer (SD-031) | CONFIRMED; entitlement transfers, not re-created |
| Subject transfer (SD-033) | CONFIRMED; entitlement transfers, not re-created |

---

## 6. Invariant Matrix

The following invariants MUST remain true regardless of which sufficiency condition model is chosen.

### 6.1 Fixed Invariants (Must NOT Be Violated)

| ID | Invariant | Source | Status |
|----|-----------|--------|--------|
| INV-01 | Finance remains sole owner of monetary truth | ADR-035 (FROZEN) | FIXED |
| INV-02 | Enrollment remains sole owner of entitlement truth | ADR-046 (RATIFIED) | FIXED |
| INV-03 | PaymentRecorded is a triggering financial fact, not an unconditional command | Gate 1 (APPROVED) | FIXED |
| INV-04 | No universal payment-amount → lesson-count formula | SD-026-B (APPROVED) | FIXED |
| INV-05 | Group does not own entitlement creation; Group provides configuration inputs | SD-026-A (APPROVED) | FIXED |
| INV-06 | Duplicate event delivery must not create duplicate truth | Integration Contract §11 (APPROVED) | FIXED |
| INV-07 | Multiple legitimate payments are distinct from duplicate delivery | This proposal (proposed) | MUST BE PRESERVED |
| INV-08 | No cross-BC repository access | Integration Contract (APPROVED) | FIXED |
| INV-09 | No distributed transactions | Integration Contract (APPROVED) | FIXED |
| INV-10 | **Deferred SD-026-D cases remain deferred — this proposal MUST NOT resolve them** | SD-026-D (APPROVED DEFERMENT) | **Path A:** deferred cases fall OUTSIDE CURRENT SUFFICIENCY DECISION (NOT SUFFICIENT and NOT NOT SUFFICIENT). **Path B:** resolved only AFTER explicit SD-026-D governance. |
| INV-11 | No technical implementation before governance approval | Governance process | FIXED |
| INV-12 | Entitlement is a session count, not a monetary amount | MAS evidence, SD-026-A | FIXED |
| INV-13 | Entitlement is scoped to subject enrollment | SD-013, SD-014 (CONFIRMED) | FIXED |

### 6.2 Invariant Implications for Sufficiency Design

| Implication | Reason |
|-------------|--------|
| Sufficiency condition must not use payment amount as session-count input | INV-04 |
| Sufficiency condition must not grant Finance authority over entitlement creation | INV-01, INV-02 |
| Sufficiency condition must not treat PaymentRecorded as an unconditional trigger | INV-03 |
| Sufficiency condition must handle duplicate events via idempotency, not via the predicate | INV-06 |
| **Sufficiency condition must not implicitly resolve SD-026-D deferred cases — unless the Board explicitly chooses Path B** | INV-10 |

---

## 7. Scenario Matrix

For each scenario, identify known governed facts, open decisions, and expected business outcomes (where governance already defines them).

### Scenario A — Full Payment + Valid Enrollment + Live Invoice

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | PaymentRecorded exists; enrollment_id valid; invoice state is PENDING or PARTIALLY_PAID or PAID; SD-012 confirms payment is financial basis |
| **Open decision** | What constitutes "sufficient" — does full payment against a live invoice qualify? (see Q2, Q3) |
| **Expected outcome** | UNRESOLVED — depends on sufficiency predicate |
| **Unresolved** | Whether full payment is sufficient without further conditions |

### Scenario B — Payment Exists but Financial Basis Insufficient

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | PaymentRecorded exists; but some condition makes basis insufficient |
| **Open decision** | What conditions render basis insufficient (see Q2, Q3) |
| **Expected outcome** | Enrollment does not create entitlement |
| **Unresolved** | The exact conditions; whether invoice state participates; whether partial payment is sufficient |

### Scenario C — Payment with CANCELLED Invoice State

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | PaymentRecorded exists; invoice state is CANCELLED; CANCELLED is terminal (ADR-035) |
| **Open decision** | Does CANCELLED invoice state disqualify the financial basis? (see Q3) |
| **Expected outcome** | UNRESOLVED — depends on whether invoice state is part of sufficiency |
| **Unresolved** | Exact behavior when invoice is cancelled |

### Scenario D — Two Legitimate Payments for Same Enrollment

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | Two different PaymentRecorded events (different payment_id) for same enrollment_id; both are legitimate financial facts |
| **Open decision** | How does Enrollment handle multiple payments? (see Q6) |
| **Expected outcome** | UNRESOLVED — depends on chosen model (A/B/C/D from Q6) |
| **Unresolved** | Create additional entitlement? Update existing? Accumulate? First-only? |

### Scenario E — Duplicate Delivery of Same PaymentRecorded Event

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | Same event_id delivered twice; InboxProcessor idempotency handles this (I-001) |
| **Open decision** | None — this is handled by infrastructure |
| **Expected outcome** | Second delivery is silently ignored (idempotent skip) |
| **Unresolved** | None — infrastructure handles this |

### Scenario F — Prepayment

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | Prepayment is allowed (SD-009); prepayment creates entitlement (SD-019); prepayment may cover multiple periods (SD-020) |
| **Open decision** | Does prepayment use the same sufficiency condition? (see Q7) How many sessions for multi-period prepayment? (SD-026-D DEFERRED) |
| **Expected outcome** | Prepayment triggers entitlement evaluation; exact quantity is deferred (SD-026-D) |
| **Unresolved** | Multi-period prepayment quantity; whether sufficiency condition differs for prepayment |

### Scenario G — Partial Payment

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | Payment amount < invoice amount; partial payment is a Finance fact; PaymentRecorded event exists |
| **Open decision** | Does partial payment meet sufficiency? (see Q8) |
| **Expected outcome** | **UNRESOLVED — SD-026-D explicitly defers this** |
| **Unresolved** | Whether partial payment triggers entitlement; this proposal MUST NOT resolve this |

### Scenario H — Existing Entitlement + New Legitimate Payment

| Aspect | Detail |
|--------|--------|
| **Known governed facts** | LessonEntitlement already exists for enrollment; new PaymentRecorded arrives |
| **Open decision** | What is the governed outcome? (see Q9) |
| **Expected outcome** | UNRESOLVED — skip, update, create additional, or accumulate |
| **Unresolved** | Whether one enrollment can have multiple entitlements; whether existing entitlement is updated |

---

## 8. Decision Matrix

| # | Decision Item | Current Governance | Proposed Decision Options | SD-026-D Interaction | Path A Eligible? | Status |
|---|--------------|-------------------|--------------------------|---------------------|-----------------|--------|
| 1 | Financial basis (what facts cross boundary) | APPROVED (Integration Contract §5.2) | Already decided — no change needed | None | N/A | APPROVED |
| 2 | Sufficiency predicate | OPEN | Model Alpha / Beta / Gamma / Delta / Board-defined | **MAY RESOLVE SD-026-D — depends on model** | **Depends on model** | **BOARD DECISION REQUIRED** |
| 3 | Invoice state role in sufficiency | OPEN | Not considered / Disqualifying only / Specific qualifying states / PAID only / Deferred | **MAY RESOLVE SD-026-D — depends on option** | **Depends on option** | **BOARD DECISION REQUIRED** |
| 4 | Payment amount role in sufficiency | Partially constrained (SD-026-C) | Not evaluated / Relevant threshold / Deliberately excluded | **MAY RESOLVE SD-026-D — if threshold introduced** | **Depends on option** | **BOARD DECISION REQUIRED** |
| 5 | Group config role in sufficiency | Principle approved (SD-026-A) | Part of sufficiency / Used after sufficiency / Always available | None | **Depends on option** | **BOARD DECISION REQUIRED** |
| 6 | Multiple payments handling | OPEN | Model A/B/C/D (see Q6) | **MAY RESOLVE SD-026-D — depends on model** | **Depends on model** | **BOARD DECISION REQUIRED** |
| 7 | Existing entitlement outcome | OPEN | No-op / Update / Create additional / Accumulate | None | **Depends on option** | **BOARD DECISION REQUIRED** |
| 8 | Prepayment sufficiency | CONFIRMED allowed (SD-009); quantity DEFERRED (SD-026-D) | Same condition as regular payment / Separate condition | None (quantity is separate) | **Depends on option** | **BOARD DECISION REQUIRED** |
| 9 | **Partial payment sufficiency** | **DEFERRED (SD-026-D)** | **Path A: OUTSIDE CURRENT SUFFICIENCY DECISION. Path B: resolved AFTER SD-026-D.** | **CORE DEPENDENCY** | **Path A: OUTSIDE DECISION DOMAIN. Path B: requires SD-026-D resolution.** | **DEFERRED — BLOCKING** |
| 10 | Prepayment quantity | DEFERRED (SD-026-D) | N/A | None | N/A | **DEFERRED** |
| 11 | Standard paid path scope | CONFIRMED (SD-012, SD-026-A/B/C) | Already defined; non-standard paths excluded | None | N/A | APPROVED |
| **NEW** | **Governance path: resolve sufficiency independently (A) or resolve SD-026-D first (B)** | **OPEN** | **Path A / Path B** | **META-DECISION** | **N/A (meta-decision)** | **BOARD DECISION REQUIRED** |

---

## 9. SD-026-D Dependency — Governance Path Decision

The Board must decide which governance path to follow before the sufficiency condition can be finalized.

### Path A — Resolve Sufficiency Independently of SD-026-D

**Description:** The Board selects a sufficiency predicate that genuinely does NOT determine partial-payment behavior. Partial payment remains **OUTSIDE CURRENT SUFFICIENCY DECISION** (not SUFFICIENT, not NOT SUFFICIENT).

**Requirements for Path A:**
- The predicate must not list specific invoice states as qualifying (which would decide whether PARTIALLY_PAID qualifies)
- The predicate must not use payment amount as a threshold (which would decide whether a partial amount qualifies)
- The predicate must not treat "PaymentRecorded exists" as automatically sufficient (which would decide that any payment, including partial, qualifies)
- The predicate must not evaluate partial-payment cases as SUFFICIENT or NOT SUFFICIENT
- Partial-payment cases must be explicitly classified as **OUTSIDE CURRENT SUFFICIENCY DECISION**

**Path A ineligible models:** All four models — Model Alpha, Model Beta, Model Gamma, Model Delta — are NOT ELIGIBLE under Path A. Alpha and Gamma determine sufficiency via PaymentRecorded (which includes partial payments). Delta determines partial-payment sufficiency as NOT SUFFICIENT. Beta determines partial-payment sufficiency via `NOT CANCELLED` (which includes PARTIALLY_PAID as qualifying) AND determines the treatment of a deferred cancellation case. No concrete invoice-state restriction on any model can preserve SD-026-D as deferred, because any restriction evaluates specific invoice states as SUFFICIENT or NOT SUFFICIENT.

**Implication:** Path A may address only cases whose treatment can be determined without resolving any deferred SD-026-D case. This proposal does not assume that full payment, PAID invoice state, or any other combination is itself already sufficient; that remains part of the sufficiency decision unless established by an existing approved governance rule. Partial payment remains governed by future SD-026-D resolution.

**Risk:** The predicate may be too narrow to be operationally useful, or may leave too many cases unresolved. But it preserves SD-026-D governance integrity.

### Path B — Resolve SD-026-D as a Prerequisite (Governance Sequence)

**Description:** The Board resolves SD-026-D BEFORE finalizing the sufficiency condition. **This is a governance sequence, not an automatic resolution.** Choosing Path B does NOT itself resolve SD-026-D — it establishes the prerequisite that SD-026-D must be resolved first.

**Governance sequence under Path B:**

```
Step 1: Board resolves SD-026-D (partial payment entitlement behavior)
Step 2: SD-026-D resolution becomes a Level 2 governance artifact
Step 3: Sufficiency condition incorporates SD-026-D decision
Step 4: Sufficiency condition can cover partial-payment cases
```

**Requirements for Path B:**
- The Board decides whether partial payment creates, partially creates, or does not create entitlement
- This decision requires a governance artifact (NOT this sufficiency condition document)
- Only AFTER SD-026-D resolution: the sufficiency predicate can incorporate this decision

**Implication:** SD-026-D is resolved (at least the partial-payment sub-case). This requires additional governance artifacts beyond this document.

**Risk:** Expands the scope of this governance gate; may delay sufficiency condition finalization. But produces a complete sufficiency condition.

### Board Decision Required

| Option | Description | Scope Impact | Risk |
|--------|-------------|-------------|------|
| **Approve Path A** | Resolve sufficiency condition now; partial payment = OUTSIDE CURRENT SUFFICIENCY DECISION | Narrower scope; partial payment remains open | Predicate may be too narrow |
| **Approve Path B** | Resolve SD-026-D first (governance sequence); then finalize sufficiency condition | Broader scope; partial payment resolved | Expands governance scope |
| **Defer both** | Do not resolve sufficiency condition or partial payment in this gate | No scope expansion | Blocks I-004 |

---

## 10. Required Board Decisions

The Board is asked to approve or reject the following decisions:

### Decision 0: Governance Path (REQUIRED — PREREQUISITE)

**Question:** Should the sufficiency condition be resolved independently of SD-026-D (Path A), or should SD-026-D be resolved first (Path B)?

**Board options:**
- Approve Path A (resolve sufficiency independently; partial payment = OUTSIDE CURRENT SUFFICIENCY DECISION)
- Approve Path B (resolve SD-026-D first, then finalize sufficiency — governance sequence)
- Defer both (blocks I-004)

**Dependency:** Decision 1 is BLOCKED until Decision 0 is resolved. Decision 0 determines which models are eligible for Decision 1.

### Decision 1: Sufficiency Predicate (REQUIRED TO UNBLOCK I-004 — BLOCKED BY Decision 0)

**Question:** Under what exact conditions are Finance's authoritative financial facts sufficient for Enrollment to create a standard paid LessonEntitlement?

**This decision is BLOCKED until Decision 0 is resolved.** The eligible options depend on the chosen path:

**If Decision 0 = Path A:**
- Model Alpha — NOT ELIGIBLE (evaluates partial-payment cases as SUFFICIENT)
- Model Beta — NOT ELIGIBLE (evaluates partial-payment cases as SUFFICIENT via NOT CANCELLED; also evaluates CANCELLED as NOT SUFFICIENT, resolving a deferred case)
- Model Gamma — NOT ELIGIBLE (evaluates partial-payment cases as SUFFICIENT)
- Model Delta — NOT ELIGIBLE (evaluates partial-payment cases as NOT SUFFICIENT)
- Alternative Path-A predicate that genuinely does NOT determine partial-payment behavior and leaves deferred cases outside the current decision domain — potentially eligible
- Defer (blocks I-004)

**If Decision 0 = Path B:**
- All four models are eligible (Alpha, Beta, Gamma, Delta)
- The Board first resolves SD-026-D, then chooses the sufficiency predicate
- Alternative predicate — eligible
- Defer (blocks I-004)

### Decision 2: Invoice State Role (REQUIRED TO UNBLOCK I-004)

**Question:** Does invoice financial state participate in the sufficiency condition, and if so, how?

**Board options:**
- Invoice state not considered (any payment triggers evaluation) — **resolves SD-026-D: partial → sufficient**
- Invoice state as disqualifying condition only (CANCELLED blocks) — **resolves SD-026-D: partial → sufficient**
- Invoice state as qualifying condition (Board specifies which states) — **may resolve SD-026-D depending on states listed**
- Invoice state = PAID only — **resolves SD-026-D: partial → insufficient**
- Defer invoice state consideration — **does NOT resolve SD-026-D**

### Decision 3: Payment Amount Role (REQUIRED)

**Question:** What role does payment amount play in the sufficiency condition, without deriving lesson count mathematically?

**Board options:**
- Payment amount is not evaluated in sufficiency — **does NOT resolve SD-026-D by itself**
- Payment amount is relevant to sufficiency (e.g., minimum threshold) — **resolves SD-026-D: introduces threshold**
- Payment amount deliberately excluded from sufficiency — **does NOT resolve SD-026-D by itself**
- Defer (requires careful design to avoid implicit resolution)

### Decision 4: Multiple Payments (REQUIRED)

**Question:** How are multiple legitimate PaymentRecorded events for the same enrollment handled?

**Board options:**
- Model A: First payment creates; subsequent payments are informational only — **may resolve SD-026-D if first payment is partial**
- Model B: Each payment independently extends entitlement — **resolves SD-026-D: partial → sufficient**
- Model C: Payments accumulate toward threshold — **resolves SD-026-D: introduces threshold**
- Model D: Separate entitlements per payment period — **may or may not resolve SD-026-D**
- Defer (requires careful design to avoid implicit resolution)

### Decision 5: Group Configuration Role (REQUIRED)

**Question:** Is resolvable Group session-configuration input a prerequisite for entitlement creation, or is it used after sufficiency is determined?

**Board options:**
- Group config is part of sufficiency (must be resolvable before entitlement is created)
- Group config is used after sufficiency (payment alone triggers; config determines count)
- Defer (assumes config is always available)

### Decision 6: Existing Entitlement Outcome (REQUIRED)

**Question:** What happens when a PaymentRecorded arrives and a LessonEntitlement already exists for the enrollment?

**Board options:**
- No-op (skip; one entitlement per enrollment)
- Update existing entitlement (adjust total_lessons based on new payment + Group config)
- Create additional entitlement (multiple entitlements per enrollment)
- Defer (requires careful design to avoid implicit resolution)

---

## 11. Implementation Gate

**Even after this governance proposal is approved, I-004 implementation is NOT automatically authorized.**

The required sequence is:

```
Board decides governance path (Decision 0)
    ↓
Board resolves sufficiency condition (Decisions 1-6)
    ↓
Technical Design update (if required by chosen model)
    ↓
Architecture Board review of updated Technical Plan
    ↓
I-004 Implementation Authorization (explicit Board act)
    ↓
Implementation
    ↓
Certification
```

**Do not collapse governance approval and implementation authorization.**

---

## 12. Deferred Cases — Explicit Non-Goals

The following cases are explicitly OUT OF SCOPE for this governance proposal and MUST NOT be resolved by the sufficiency condition design — unless the Board explicitly chooses Path B:

| Case | Source | Status |
|------|--------|--------|
| **Partial payment → entitlement** | **SD-026-D** | **DEFERRED — CORE DEPENDENCY** |
| Discount → entitlement effect | SD-026-D | DEFERRED |
| Refund → entitlement effect | SD-026-D | DEFERRED |
| Reversal → entitlement effect | SD-026-D | DEFERRED |
| Invoice cancellation → entitlement effect | SD-026-D | DEFERRED |
| Multi-period prepayment quantity | SD-026-D | DEFERRED |
| Bonus entitlement paths | SD-026-D | DEFERRED |
| Trial / free entitlement paths | SD-026-D | DEFERRED |
| Manual adjustment paths | SD-026-D | DEFERRED |
| Carry-over limits / mechanics | SD-022/SD-023 | CONFIRMED but mechanics OPEN |
| Minimum payment threshold | — | NOT GOVERNED |
| Unjustified ABSENT behavior | SD-017 | OPEN (separate gate) |
| Variable-session period charging | SD-025 | OPEN (separate gate) |
| Subject-change price difference | SD-034 | GOVERNANCE REQUIRED (separate gate) |
| GD-1 billing cadence | GD-1 | UNRESOLVED |
| Billing Account | SD-038 | DEFERRED |
| Payment Allocation | SD-040 | DEFERRED |
| Entitlement expiration / validity | — | NOT DECIDED |

**Critical reminder:** The sufficiency condition must be designed so that it does NOT implicitly resolve any of these deferred cases — unless the Board explicitly chooses Path B and resolves the relevant sub-case first.

---

## 13. Relation to Existing Governance

### 13.1 Relation to Gate 1

Gate 1 (APPROVED):
> "Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."

This proposal implements Gate 1 by defining the specific predicate that Enrollment uses to evaluate the financial facts. Gate 1 says Enrollment "determines entitlement state according to governed rules"; this proposal defines the governed rule for sufficiency.

### 13.2 Relation to SD-026-A/B/C

SD-026-A (APPROVED): Group provides session-configuration input; Enrollment owns/applies the rule.
SD-026-B (APPROVED): No universal price→session formula.
SD-026-C (APPROVED): Payment confirms financial basis; does not derive session count.

This proposal builds on SD-026-A by specifying how Group configuration integrates with the sufficiency decision. It preserves SD-026-B and SD-026-C by ensuring no amount→session formula is introduced.

### 13.3 Relation to SD-026-D

SD-026-D (APPROVED DEFERMENT): 15 sub-cases are deferred, including partial payment → entitlement.

**This proposal preserves SD-026-D as deferred.** The Board must decide whether to maintain this deferral (Path A) or resolve the partial-payment sub-case before finalizing sufficiency (Path B).

### 13.4 Relation to Integration Contract Governance

Integration Contract (APPROVED): Finance supplies financial facts; available facts include payment existence, enrollment association, invoice financial state.

This proposal specifies how Enrollment interprets those facts. The approved contract says the facts are available; this proposal defines what "sufficient" means. **The Integration Contract is NOT reopened by this proposal.**

### 13.5 Relation to ADR-046

ADR-046 (RATIFIED): Enrollment owns LessonEntitlement and its lifecycle.

This proposal operates entirely within ADR-046's boundary. The sufficiency condition is an Enrollment-owned rule. Finance facts are inputs; Group configuration is input; the rule is owned by Enrollment.

---

## 14. Document Integrity Check

The following assertions have been verified for Revision 2:

| Assertion | Status |
|-----------|--------|
| "Payment automatically creates entitlement" does NOT appear as an established fact | ✓ VERIFIED |
| "invoice != CANCELLED is the sufficiency condition" does NOT appear as an approved rule | ✓ VERIFIED |
| "8 lessons is the rule" does NOT appear as a universal rule | ✓ VERIFIED |
| "payment amount determines lesson count" does NOT appear as approved | ✓ VERIFIED |
| "one payment creates one entitlement" does NOT appear as a governed rule | ✓ VERIFIED |
| "one enrollment has exactly one entitlement forever" does NOT appear as governed | ✓ VERIFIED |
| "Group owns entitlement" does NOT appear | ✓ VERIFIED |
| "partial payment creates entitlement" does NOT appear as approved | ✓ VERIFIED |
| "partial payment does NOT create entitlement" does NOT appear as approved | ✓ VERIFIED |
| "prepayment quantity is defined" does NOT appear as approved | ✓ VERIFIED |
| PARTIALLY_PAID is NOT listed as a qualifying invoice state in any model | ✓ VERIFIED |
| No model implicitly resolves partial payment without explicit annotation | ✓ VERIFIED |
| All proposed models are labeled as options, not as approved decisions | ✓ VERIFIED |
| All deferred cases are explicitly listed as non-goals | ✓ VERIFIED |
| SD-026-D dependency is explicitly exposed as a Board decision surface | ✓ VERIFIED |
| Path A and Path B are both presented without selection | ✓ VERIFIED |
| Implementation is NOT authorized by this document | ✓ VERIFIED |
| No existing governance decision is reopened | ✓ VERIFIED |
| Integration Contract Governance is NOT reopened | ✓ VERIFIED |
| **Decision 0 is a true prerequisite for Decision 1** | ✓ VERIFIED |
| **Alpha/Beta/Gamma/Delta are ALL classified as NOT ELIGIBLE under Path A** | ✓ VERIFIED |
| **No concrete invoice-state restriction is presented as a valid Path-A workaround** | ✓ VERIFIED |
| **Invoice cancellation → entitlement effect remains DEFERRED** | ✓ VERIFIED |
| **Under Path A, partial payment = OUTSIDE CURRENT SUFFICIENCY DECISION** | ✓ VERIFIED |
| **Path B is a governance sequence, not automatic SD-026-D resolution** | ✓ VERIFIED |
| **Decision Matrix has Path A/B eligibility column** | ✓ VERIFIED |
| **Q3/Q4/Q6 option tables have Path A Eligible? column** | ✓ VERIFIED |
| **Status remains BLOCKED BY SD-026-D DEPENDENCY** | ✓ VERIFIED |

---

## 15. Final Status

**GOVERNANCE DECISION PROPOSAL — REVISION 2 — BLOCKED BY SD-026-D DEPENDENCY**

### Governance State

| Gate | Status |
|------|--------|
| Gate 1 | **APPROVED** |
| Integration Contract Governance | **APPROVED** |
| SD-026-A/B/C | **APPROVED** |
| SD-026-D | **APPROVED DEFERMENT — BLOCKING THIS PROPOSAL** |
| **Exact Sufficiency Condition** | **OPEN — THIS PROPOSAL'S SCOPE** |
| **SD-026-D Dependency** | **OPEN — BOARD MUST CHOOSE PATH A OR PATH B** |
| I-004 Technical Plan Revision 1 | **READY FOR ARCHITECTURE REVIEW** |
| I-004 Implementation Authorization | **NOT GRANTED** |

### Why This Proposal Is Blocked

The sufficiency condition cannot be presented as fully resolved because any predicate that determines whether partial payment creates entitlement is resolving SD-026-D, which is deferred. The Board must decide:

1. **Path A:** Resolve sufficiency independently; partial payment = OUTSIDE CURRENT SUFFICIENCY DECISION (not SUFFICIENT, not NOT SUFFICIENT). Requires careful predicate design — only models that do NOT determine partial-payment sufficiency are eligible.
2. **Path B:** Resolve SD-026-D first (governance sequence, not automatic resolution); then finalize sufficiency. All models become eligible.

This is a governance meta-decision (Decision 0) that must be made before the sufficiency condition (Decision 1) can be finalized.

### Decisions Required from the Board

| # | Decision | Status |
|---|----------|--------|
| 0 | **Governance path: Path A or Path B** | **REQUIRED — PREREQUISITE** |
| 1 | Sufficiency predicate | **REQUIRED TO UNBLOCK I-004** (depends on Decision 0) |
| 2 | Invoice state role | **REQUIRED TO UNBLOCK I-004** |
| 3 | Payment amount role | **REQUIRED** |
| 4 | Multiple payments handling | **REQUIRED** |
| 5 | Group configuration role | **REQUIRED** |
| 6 | Existing entitlement outcome | **REQUIRED** |

### After Board Approval

Even after approval, I-004 implementation is NOT automatically authorized. The sequence is:

```
Board decides governance path (Decision 0)
    ↓
Board resolves sufficiency condition (Decisions 1-6)
    ↓
Technical Design update (if needed)
    ↓
Architecture Board review
    ↓
I-004 Implementation Authorization
    ↓
Implementation
    ↓
Certification
```

---

**Document version:** 1.2 (Revision 2 — final consistency fix)
**Author:** hawiyat-composer v2.0
**Date:** 2026-09-14
**Status:** GOVERNANCE DECISION PROPOSAL — REVISION 2 — BLOCKED BY SD-026-D DEPENDENCY
**Previous revision:** Revision 1 established the Path A / Path B model eligibility framework but retained a wording ambiguity around Model Delta and the characterization of full-payment cases. Revision 2 corrects these final consistency issues.
**Next action:** Architecture Board decides Path A or Path B (Decision 0), then resolves the sufficiency condition (Decisions 1-6).
