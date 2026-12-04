# I-004 Sufficiency Predicate — Governance Proposal

**Document Type:** Governance Decision Proposal
**Scope:** Sufficiency Predicate for Standard Paid Lesson Entitlement Creation
**Status:** GOVERNANCE PROPOSAL — REQUIRES PROJECT OWNER DECISION
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** NOT AUTHORIZED — This document does NOT authorize implementation
**Created:** 2026-09-21
**Revision:** 1.1
**Revision History:** 1.0 (2026-09-21): Original proposal. 1.1 (2026-09-21): Added Semantic Review findings note reflecting model status updates; no model selected, no governance decisions changed.
**Blocks:** I-004 Decision 1 (Sufficiency Predicate) → Implementation Authorization

**This document is a governance proposal.** It establishes the governance problem and candidate decision space for the Sufficiency Predicate. It does not select a model. It does not implement anything. It does not modify source code, tests, migrations, or existing governance documents.

---

## 1. Purpose

This proposal governs the condition under which a Financial Basis is considered financially sufficient for standard paid Lesson Entitlement creation.

The Sufficiency Predicate is the governed rule that determines when Finance's financial facts are sufficient for Enrollment to create a LessonEntitlement. It is the missing governance decision that bridges financial facts (Finance's monetary truth) to entitlement creation (Enrollment's entitlement truth).

**Why this proposal exists:**

I-004 Decision 0 selected Path B, establishing that SD-026-D must be resolved before the Sufficiency Predicate can be defined. SD-026-D is now resolved for the Path B dependency (D-1 through D-4, MP-1 recorded). The Sufficiency Predicate governance may now proceed.

**What this proposal does:**

- Defines the governance problem
- Identifies the candidate decision space
- Presents candidate models neutrally
- Preserves all existing governance decisions
- Does NOT select a model

---

## 2. Scope

This proposal covers the Sufficiency Predicate for the **standard paid entitlement path**, including:

| Dimension | In Scope |
|-----------|----------|
| Standard paid entitlement | Full payment, partial payment, accumulated contribution |
| Allocated contribution | Finance allocation to the relevant Financial Basis (SD-026-D D-3) |
| Proportional calculation | Where institutionally enabled (PC-DEC-1) |
| Non-proportional configuration | Where institutionally configured |
| Financial remainder | Floor complete units; preserve monetary value (PC-DEC-3) |
| Entitlement creation boundary | When sufficiency is established, Enrollment may create entitlement |
| Sufficiency vs calculation vs usability | Three distinct governance dimensions |

### 2.1 Sufficiency vs Calculation vs Usability

These three concepts must remain distinct:

| Concept | Definition | Owner |
|---------|-----------|-------|
| **Sufficiency** | The governed condition under which financial facts are sufficient for entitlement creation | Enrollment (PP-DEC-2) |
| **Calculation** | The governed computation of entitlement quantity from the financial contribution and applicable configuration | Enrollment (entitlement policy) |
| **Usability** | The downstream determination of whether an entitlement may be consumed (e.g., attendance, session access) | Enrollment (entitlement lifecycle) |

**Critical distinction:** A calculated entitlement quantity does not automatically establish sufficiency. Sufficiency is a separate governance determination. Calculation ≠ Sufficiency ≠ Usability.

---

## 3. Explicit Non-Scope

This proposal does NOT decide:

| Non-Scope Item | Status | Reason |
|----------------|--------|--------|
| Implementation | NOT AUTHORIZED | Separate governance gate |
| Storage schema | NOT IN SCOPE | Technical design |
| API behavior | NOT IN SCOPE | Technical design |
| UI behavior | NOT IN SCOPE | Technical design |
| Payment Allocation complete policy | UNDECIDED | Separate governance track |
| MP-2 — Multiple Payment Sufficiency | UNDECIDED / NON-BLOCKING | Not a prerequisite |
| MP-3 — Multiple Payment Entitlement Quantity | UNDECIDED / NON-BLOCKING | Not a prerequisite |
| MP-4 — Multiple Payment Usability Timing | UNDECIDED / NON-BLOCKING | Not a prerequisite |
| Refunds → entitlement effect | DEFERRED | Separate governance |
| Reversals → entitlement effect | DEFERRED | Separate governance |
| Discounts → entitlement effect | DEFERRED | Separate governance |
| Cancellation workflow beyond D-4 disqualifying fact | DEFERRED | Separate governance |
| Trial entitlement paths | DEFERRED | Separate governance |
| Manual entitlement paths | DEFERRED | Separate governance |
| Bonus entitlement paths | DEFERRED | Separate governance |
| Attendance behavior | OUT OF SCOPE | I-003 governance |
| Lesson Entitlement storage ownership | OUT OF SCOPE | ADR-046 (RATIFIED) |
| Monetary remainder storage/ownership mechanism | UNDECIDED | PC-DEC-3 preserves remainder; storage pending |
| Entitlement expiration / validity | NOT DECIDED | Future governance |
| Invoice state transition timing effects | NOT DECIDED | Future governance |

---

## 4. Governance Principle

The following separation must be preserved by any candidate Sufficiency Predicate model:

```
Finance
    = monetary truth / financial contribution fact

Enrollment
    = entitlement policy / calculation / sufficiency / entitlement creation

Usability
    = separate downstream determination (attendance, session access)
```

**The Sufficiency Predicate must NOT allow:**

| Prohibited Pattern | Reason |
|--------------------|--------|
| Payment Amount → automatic entitlement | Violates SD-026-C; payment amount does not derive session count |
| Payment State → automatic entitlement | Invoice state is a financial fact; sufficiency is Enrollment's governed rule |
| Invoice State → automatic entitlement | PAID is not a ratified sufficiency condition; exact sufficiency remains subject to governance (Integration Contract §5.2.4, §16 #3) |
| Finance → entitlement calculation | Finance owns monetary truth; Enrollment owns entitlement calculation |
| Finance → sufficiency determination | Finance owns monetary truth; Enrollment owns sufficiency (PP-DEC-2) |

---

## 5. Current Inputs to Sufficiency

Enrollment may receive governed financial facts including:

| Input | Source | Governance |
|-------|--------|------------|
| Financial Basis reference | Finance (monetary truth) | ADR-035 |
| Allocated financial contribution | Finance (allocation as monetary truth) | SD-026-D D-3 |
| Accumulated contribution | Finance (accumulation as monetary fact) | SD-026-D D-1, MP-1 |
| Applicable pricing / Financial Basis configuration | Group (pricing configuration) | G-DEC-1..5 |
| Institution-level proportional calculation configuration | Institution (policy configuration) | PC-DEC-1 |
| Group-configured entitlement unit type | Group (pricing configuration) | G-DEC-1 |
| Group-configured entitlement unit quantity | Group (pricing configuration) | G-DEC-2 |
| Group-configured amount | Group (pricing configuration) | G-DEC-4 |
| Financial disqualifying fact (CANCELLED) | Finance (monetary truth) | SD-026-D D-4 |

**Do not invent additional inputs.** The Sufficiency Predicate operates on the governed financial facts listed above.

---

## 6. Required Decision Questions

The Project Owner must decide the following questions. Each question is independent but related.

### Q1 — What is the Sufficiency Predicate?

Define the governed condition under which financial facts are sufficient for standard paid entitlement creation.

**Candidate semantics (non-exhaustive):**

**Model A: FULL-BASIS-SATISFIED**

Sufficient only when the financial contribution satisfies the complete governed Financial Basis.

```
Financial contribution >= Financial Basis amount
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT
```

**Model B: ENTITLEMENT-CREATING-CONTRIBUTION**

Sufficient when the contribution qualifies under the configured entitlement policy, including institutionally enabled proportional calculation.

```
Financial contribution allocated to Financial Basis
    AND contribution qualifies under entitlement policy
        (may include proportional calculation where enabled)
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT (entitlement quantity determined by policy)
```

**Model C: HYBRID / GOVERNED-POLICY**

Sufficiency is determined by an explicit Enrollment policy that may distinguish full-basis and configured-contribution cases.

```
Financial contribution allocated to Financial Basis
    AND Enrollment governed policy determines:
        - full-basis case: sufficient when contribution >= basis
        - configured case: sufficient when contribution qualifies under
          institutionally enabled proportional policy
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT (case-dependent)
```

**Do NOT declare a winner.** Present these as candidate decision options.

### Q2 — How does sufficiency interact with proportional calculation?

**Preserve: Calculation ≠ Sufficiency.**

A calculated entitlement quantity does not automatically establish sufficiency unless the governance decision explicitly says so.

| Scenario | Question |
|----------|----------|
| Proportional calculation produces N entitlement units | Is N automatically sufficient? Or is a separate sufficiency determination required? |
| Proportional calculation produces 0 entitlement units | Is the contribution automatically NOT SUFFICIENT? Or is there a separate governance rule? |
| Proportional calculation is not institutionally enabled | Does the non-proportional path have its own sufficiency rule? |

**Do not answer these automatically.** Present as governance questions for the Project Owner.

### Q3 — How does sufficiency interact with accumulated contribution?

**Preserve SD-026-D:**

- Accumulated contribution is the financial contribution fact (D-1)
- Sufficiency must evaluate the accumulated contribution according to the selected governance predicate
- Accumulation itself does not automatically establish sufficiency (D-1)

| Scenario | Question |
|----------|----------|
| Accumulated contribution < Financial Basis | Is this NOT SUFFICIENT? Or does proportional calculation apply? |
| Accumulated contribution >= Financial Basis | Is this SUFFICIENT? Or is a separate determination required? |
| Accumulated contribution changes over time | Does sufficiency re-evaluate on each accumulation event? |

### Q4 — How does sufficiency interact with multiple payments?

**Preserve SD-026-D D-3 and MP-1:**

- Finance allocation determines the contribution relevant to the Financial Basis (D-3)
- Payments to the same Financial Basis are accumulated (MP-1)
- Enrollment evaluates the allocated, accumulated contribution

**Do not define a complete allocation algorithm.** The Sufficiency Predicate evaluates the allocated financial contribution; allocation mechanics remain separate governance.

### Q5 — What is the role of CANCELLED?

**Preserve D-4:**

- CANCELLED acts as a disqualifying financial fact
- When the applicable financial basis is CANCELLED, entitlement is disqualified
- PENDING, PARTIALLY_PAID, and PAID are not by themselves sufficiency conditions

**Do NOT infer that PAID automatically establishes sufficiency.** The exact sufficiency condition remains subject to this governance decision.

### Q6 — What happens when calculated entitlement exists but sufficiency is false?

| Scenario | Governance Question |
|----------|-------------------|
| Proportional calculation produces entitlement quantity, but the Sufficiency Predicate evaluates to NOT SUFFICIENT | Is the entitlement created? Is it suspended? Is it not created at all? |
| Accumulated contribution produces a calculated quantity, but sufficiency is not met | Same question |

**Do not answer automatically.** Present as a governance question.

### Q7 — What happens when sufficiency is true but entitlement quantity calculation is zero?

| Scenario | Governance Question |
|----------|-------------------|
| Sufficiency Predicate evaluates to SUFFICIENT, but proportional calculation produces 0 complete units (remainder only) | Is entitlement created with 0 units? Is it not created? Is the remainder preserved separately? |

**Do not invent a rule.** Present as a governance question if relevant to the Project Owner.

---

## 7. Candidate Sufficiency Models

The following table presents candidate models neutrally. No model is ranked, scored, or recommended.

| Dimension | Model A: FULL-BASIS-SATISFIED | Model B: ENTITLEMENT-CREATING-CONTRIBUTION | Model C: HYBRID / GOVERNED-POLICY |
|-----------|-------------------------------|---------------------------------------------|-------------------------------------|
| **Definition** | Sufficient only when financial contribution satisfies the complete Financial Basis amount | Sufficient when contribution qualifies under the configured entitlement policy | Sufficiency determined by explicit Enrollment policy distinguishing cases |
| **Full Payment** | SUFFICIENT (contribution >= basis) | SUFFICIENT (contribution qualifies) | SUFFICIENT (full-basis case) |
| **Partial Payment** | NOT SUFFICIENT (contribution < basis) | Depends on entitlement policy configuration | Depends on policy case classification |
| **Proportional Calculation** | Not directly relevant (full-basis required) | May be incorporated where institutionally enabled | May be incorporated per policy configuration |
| **Accumulated Contribution** | Evaluated against full basis amount | Evaluated under entitlement policy | Evaluated per policy case |
| **Financial Remainder** | Remainder preserved (PC-DEC-3); does not affect sufficiency | Remainder preserved; does not affect sufficiency | Remainder preserved; does not affect sufficiency |
| **Advantages** | Simple, clear sufficiency rule; no policy complexity | Accommodates institutional proportional configuration; policy-flexible | Accommodates both full-basis and proportional cases |
| **Risks / Ambiguities** | May be too narrow for institutionally enabled proportional configurations; partial payment always NOT SUFFICIENT regardless of proportional policy | Requires clear entitlement policy definition; policy complexity may introduce ambiguity | Two-case policy requires explicit case classification rules |
| **Governance Consequences** | Simple predicate; fewer downstream decisions | Requires entitlement policy governance; more governance work | Requires case classification governance; most governance work |

**Note:** All three models preserve:
- CANCELLED as disqualifying (D-4)
- Finance = monetary truth
- Enrollment = entitlement truth / sufficiency
- SD-026-C (payment amount does not derive session count)
- PC-DEC-3 (floor with monetary remainder)

**⚠ Semantic Review Findings (Revision 1.1):**

The Semantic Review (`I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md`, Revision 1.0) has determined that these three models are NOT equally valid candidates:

| Model | Status | Reason |
|-------|--------|--------|
| **A: FULL-BASIS-SATISFIED** | **SEMANTICALLY COHERENT** | Preserves Calculation ≠ Sufficiency; compatible with all governance decisions |
| **B: ENTITLEMENT-CREATING-CONTRIBUTION** | **EXCLUDED AS CURRENTLY DEFINED** | "Contribution qualifies under entitlement policy" is either circular or calculation-collapsing; violates SD-026-D-2 (RATIFIED) |
| **C: HYBRID / GOVERNED-POLICY** | **NOT DECISION-READY** | Full-basis case coherent; configured case inherits Model B's conflict; requires additional governance (case selection rule, independent sufficiency condition) |

**The decision-ready options for SP-DEC-1 are defined in the Decision Preparation document (`I-004_SP_DECISION_1_PREPARATION.md`).** This proposal preserves the original model descriptions as historical source material.

---

## 8. Invariant Preservation

The following existing governance decisions must be verified as compatible with any selected Sufficiency Predicate model.

### 8.1 SD-026-C Compatibility

| Model | SD-026-C Compatible? | Verification |
|-------|---------------------|--------------|
| A: FULL-BASIS-SATISFIED | ✅ YES | Compares contribution to basis amount; does not derive session count from payment |
| B: ENTITLEMENT-CREATING-CONTRIBUTION | ✅ YES | Evaluates contribution under entitlement policy; does not derive count from payment |
| C: HYBRID / GOVERNED-POLICY | ✅ YES | Policy-driven; does not derive count from payment |

**SD-026-C remains unchanged:** Payment amount does NOT universally and automatically derive entitlement/session count.

### 8.2 PC-DEC Compatibility

| Model | PC-DEC-1 Compatible? | PC-DEC-2 Compatible? | PC-DEC-3 Compatible? | PC-DEC-4 Compatible? |
|-------|---------------------|---------------------|---------------------|---------------------|
| A | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| B | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| C | ✅ YES | ✅ YES | ✅ YES | ✅ YES |

- PC-DEC-1 (configurable per institution): All models allow institutional configuration.
- PC-DEC-2 (compatible with SD-026-C): All models preserve SD-026-C.
- PC-DEC-3 (floor-with-monetary-remainder): All models preserve remainder; remainder does not affect sufficiency.
- PC-DEC-4 (no minimum payment threshold): All models are compatible with no minimum threshold. "No minimum threshold" does NOT mean "every payment is sufficient."

### 8.3 PP-DEC Compatibility

| Model | PP-DEC-1 Compatible? | PP-DEC-2 Compatible? | PP-DEC-3 Compatible? |
|-------|---------------------|---------------------|---------------------|
| A | ✅ YES | ✅ YES | ✅ YES |
| B | ✅ YES | ✅ YES | ✅ YES |
| C | ✅ YES | ✅ YES | ✅ YES |

- PP-DEC-1 (Model-C — financial fact): All models treat partial payment as financial fact.
- PP-DEC-2 (governed sufficiency predicate): All models are governed sufficiency predicates owned by Enrollment.
- PP-DEC-3 (governed financial contribution fact): All models evaluate the governed financial contribution fact.

### 8.4 G-DEC Compatibility

| Model | G-DEC-1 Compatible? | G-DEC-2 Compatible? | G-DEC-3 Compatible? | G-DEC-4 Compatible? | G-DEC-5 Compatible? |
|-------|---------------------|---------------------|---------------------|---------------------|---------------------|
| A | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| B | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| C | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |

All models accommodate Group-configured unit type, unit quantity, amount, and Financial Basis.

### 8.5 Decision 0 Compatibility

| Model | Decision 0 Compatible? | Verification |
|-------|----------------------|--------------|
| A | ✅ YES | Consistent with Path B; SD-026-D resolved before sufficiency |
| B | ✅ YES | Consistent with Path B; SD-026-D resolved before sufficiency |
| C | ✅ YES | Consistent with Path B; SD-026-D resolved before sufficiency |

### 8.6 SD-026-D Compatibility

| Model | D-1 Compatible? | D-2 Compatible? | D-3 Compatible? | D-4 Compatible? | MP-1 Compatible? |
|-------|-----------------|-----------------|-----------------|-----------------|-------------------|
| A | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| B | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |
| C | ✅ YES | ✅ YES | ✅ YES | ✅ YES | ✅ YES |

All models evaluate the accumulated, allocated financial contribution and preserve CANCELLED as disqualifying.

**No candidate model conflicts with any existing ratified or approved governance decision. All three models remain in the decision set.**

---

## 9. Financial Basis

Financial Basis is used as the governed cross-BC concept established by G-DEC-3.

| Boundary | Preservation |
|----------|-------------|
| Group provides/configures governed pricing inputs that inform the Financial Basis | ✅ PRESERVED — Group remains pricing configuration owner (G-DEC-4) |
| Finance records monetary truth for the Financial Basis | ✅ PRESERVED — Finance remains monetary truth owner (ADR-035) |
| Enrollment owns entitlement semantics applied to the Financial Basis | ✅ PRESERVED — Enrollment remains entitlement owner (ADR-046) |
| Financial Basis does NOT become Finance-owned entitlement logic | ✅ PRESERVED — No model transfers Financial Basis ownership to Finance |

---

## 10. Fractional Entitlement

**Preserve PC-DEC-3:** No fractional entitlement units.

- Floor complete units
- Preserve monetary value of fractional remainder
- Remainder storage/ownership mechanism remains UNDECIDED

**Do not solve the storage mechanism here.** The Sufficiency Predicate determines when sufficiency is established; the remainder storage mechanism is a separate technical concern.

---

## 11. Governance Authority Chain

```
EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md (RATIFIED)
    ↓
Project Owner = Operative Architecture Authority
    ↓
G-DEC-1..5 (RATIFIED)
    ↓
PC-DEC-1..4 (RATIFIED)
    ↓
PP-DEC-1..3 (RATIFIED)
    ↓
Decision 0 = PATH B (SELECTED)
    ↓
SD-026-D (RESOLVED FOR PATH B DEPENDENCY)
    ↓
THIS PROPOSAL — Sufficiency Predicate (OPEN)
    ↓
Decision 1 — Sufficiency Predicate (BLOCKED — awaiting this governance)
    ↓
Implementation Authorization (NOT GRANTED)
```

---

## 12. Decision Matrix

The following table contains only unresolved questions requiring Project Owner decision.

| Decision ID | Question | Candidate Options | Dependencies | Current Status |
|-------------|----------|-------------------|--------------|----------------|
| SP-DEC-1 | What is the Sufficiency Predicate? | A: FULL-BASIS-SATISFIED; B: ENTITLEMENT-CREATING-CONTRIBUTION; C: HYBRID / GOVERNED-POLICY; [Authority may also select a materially different model] | SD-026-D resolved; PP-DEC-2 established | OPEN — REQUIRES PROJECT OWNER DECISION |
| SP-DEC-2 | How does sufficiency interact with proportional calculation? | Calculation ≠ Sufficiency (preserved); sufficiency may or may not incorporate calculated quantity | SP-DEC-1 | OPEN — depends on SP-DEC-1 |
| SP-DEC-3 | How does sufficiency interact with accumulated contribution? | Accumulated contribution is the financial fact (D-1); sufficiency evaluates it per SP-DEC-1 | SP-DEC-1, SD-026-D D-1 | OPEN — depends on SP-DEC-1 |
| SP-DEC-4 | How does sufficiency interact with multiple payments? | Finance allocation determines contribution (D-3); MP-1 accumulation preserved; sufficiency evaluates allocated contribution | SP-DEC-1, SD-026-D D-3, MP-1 | OPEN — depends on SP-DEC-1 |
| SP-DEC-5 | What is the role of CANCELLED? | D-4 preserved: CANCELLED = disqualifying financial fact | SD-026-D D-4 (RATIFIED) | RESOLVED — D-4 preserved |
| SP-DEC-6 | What happens when calculated entitlement exists but sufficiency is false? | Entitlement created? Suspended? Not created? | SP-DEC-1, SP-DEC-2 | OPEN — REQUIRES PROJECT OWNER DECISION |
| SP-DEC-7 | What happens when sufficiency is true but entitlement quantity is zero? | Entitlement created with 0 units? Not created? Remainder preserved? | SP-DEC-1, PC-DEC-3 | OPEN — REQUIRES PROJECT OWNER DECISION (if relevant) |

---

## 13. Governance Status

| Element | Status |
|---------|--------|
| Sufficiency Predicate Governance | **OPEN — REQUIRES PROJECT OWNER DECISION** |
| Implementation Authorization | **NOT AUTHORIZED** |
| SD-026-D | **RESOLVED FOR PATH B DEPENDENCY** |
| MP-2 | UNDECIDED / NON-BLOCKING |
| MP-3 | UNDECIDED / NON-BLOCKING |
| MP-4 | UNDECIDED / NON-BLOCKING |
| Decision 0 | PATH B — SELECTED (2026-09-20) — UNCHANGED |
| SD-026-C | RATIFIED — UNCHANGED |
| PC-DEC-1..4 | RATIFIED — UNCHANGED |
| PP-DEC-1..3 | RATIFIED — UNCHANGED |
| G-DEC-1..5 | RATIFIED — UNCHANGED |
| Source code | UNCHANGED |
| Tests | UNCHANGED |
| Migrations | UNCHANGED |

---

## 14. Traceability

### 14.1 Cross-References

| Document | Path | Relationship |
|----------|------|--------------|
| Governance Authority Decision | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | Authority basis |
| I-004 Decision 0 | `I-004_DECISION_0.md` | Prerequisite (PATH B) |
| SD-026-D Decision Record | `I-004_SD026-D_DECISION_RECORD.md` | SD-026-D decisions (D-1..D-4, MP-1) |
| SD-026-D Proposal | `I-004_SD026-D_PARTIAL_PAYMENT_GOVERNANCE_PROPOSAL.md` | Source proposal |
| GDEC Ratification Decision | `I-004_GDEC_RATIFICATION_DECISION.md` | G-DEC-1..5 |
| PC + PP Consistency Review | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | Cross-decision consistency |
| Integration Contract Decision Proposal | `STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | §5.2.4, §16 #3 (sufficiency remains subject to governance) |
| ADR-047 | `ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | SD-026-A/B/C (RATIFIED) |
| ADR-046 | `ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Enrollment owns LessonEntitlement (RATIFIED) |
| ADR-035 | ADR-035 | Finance owns monetary truth (FROZEN) |

### 14.2 Decision Provenance

This proposal is issued under the EduNova Governance Authority Model. It does not itself ratify or decide the Sufficiency Predicate. It establishes the governance problem and candidate decision space for the Project Owner's decision.

---

**Document version:** 1.1
**Author:** Governance Documentation Agent
**Date:** 2026-09-21
**Status:** GOVERNANCE PROPOSAL — REQUIRES PROJECT OWNER DECISION
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Implementation Authorization:** NOT AUTHORIZED
**Next action:** Project Owner reviews the Sufficiency Predicate candidate models (SP-DEC-1 through SP-DEC-7) and makes explicit governance decisions.
