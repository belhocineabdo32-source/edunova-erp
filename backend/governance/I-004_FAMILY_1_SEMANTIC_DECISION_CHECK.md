# I-004 Family 1 — Semantic Decision Check

**Document Type:** Governance Semantic Check — Pre-Decision
**Scope:** GQ-PE-2 Family 1: Independent Monetary Threshold
**Status:** GOVERNANCE SEMANTIC CHECK — PRE-DECISION
**Revision:** 1.3
**Created:** 2026-09-29
**Revised:** 2026-10-03
**Decision Authority:** N/A — This is a semantic check, not a decision
**Implementation Authorization:** NOT AUTHORIZED
**Decision Ratification:** NOT AUTHORIZED BY THIS TASK

**This document is a governance semantic check.** It determines whether Family 1 (Independent Monetary Threshold) is semantically coherent enough to proceed to a formal Project Owner decision. It does NOT ratify GQ-PE-2. It does NOT select Family 1. It does NOT modify any existing governance decision. It does NOT authorize implementation.

---

## 1. Executive Summary

Family 1 proposes that partial financial contribution qualifies for entitlement creation when:

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
```

Where Unit Value = Financial Basis Amount / Unit Quantity (derived from existing Group configuration per G-DEC-4).

**Classification: A — SEMANTICALLY COHERENT AND DECISION-READY**

Family 1 preserves all existing governance decisions. It maintains the invariant **Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability** because Calculation and the Sufficiency Predicate are **independent evaluations of the same governed financial contribution**: Calculation may be evaluated independently of Sufficiency, Sufficiency may evaluate the contribution independently of Calculation output, Calculation result must not establish Sufficiency, and Sufficiency must not alter the mathematical calculation result. Entitlement Creation is distinct from Usability, which remains a separate downstream concept not governed by Family 1. It is compatible with Integration Contract §5.2.4 because the threshold is an Enrollment-governed monetary qualification predicate — not an inference from raw payment amount, payment existence, or invoice state.

Family 1 does NOT require new configuration concepts, G-DEC extensions, or additional governance cycles before it can be presented to the Project Owner.

---

## 2. Scope and Non-Scope

### 2.1 In Scope

| Item | Status |
|------|--------|
| Semantic coherence of Family 1 under D-2 | ✅ ANALYZED |
| Edge case analysis (E1–E8) | ✅ ANALYZED |
| Integration Contract §5.2.4 compatibility | ✅ VERIFIED |
| Configuration derivation from G-DEC-4 | ✅ VERIFIED |
| Effective-dating / versioning semantics | ✅ ANALYZED |
| Concept separation preservation | ✅ VERIFIED |
| Contradiction check against existing decisions | ✅ VERIFIED |

### 2.2 Non-Scope

This task does NOT decide or govern:

| Non-Scope Item | Status |
|----------------|--------|
| GQ-PE-1 selection | NOT DECIDED — requires Project Owner |
| GQ-PE-2 selection | NOT DECIDED — requires Project Owner |
| Cap / overpayment behavior | OUT OF SCOPE |
| Maximum entitlement quantity | OUT OF SCOPE |
| Remainder storage ownership | OUT OF SCOPE |
| Remainder persistence mechanism | OUT OF SCOPE |
| Update vs add on subsequent payments | OUT OF SCOPE |
| Refund / reversal behavior | OUT OF SCOPE |
| Discount behavior | OUT OF SCOPE |
| Multi-period allocation | OUT OF SCOPE |
| Complete Payment Allocation policy | OUT OF SCOPE |
| Debt-based attendance authorization | OUT OF SCOPE |
| Attendance policy | OUT OF SCOPE |
| Entitlement expiration | OUT OF SCOPE |
| LessonEntitlement storage schema | OUT OF SCOPE |
| API / UI / migrations / code / tests | NOT AUTHORIZED |

---

## 3. Authoritative Governance Baseline

All decisions below are FIXED and IMMUTABLE for this semantic check. Verified against authoritative source files.

### 3.1 Genericity (G-DEC — RATIFIED)

| Decision | Option | Verified Source |
|----------|--------|----------------|
| G-DEC-1 | C — Entitlement Unit Type configurable per Group | I-004_GDEC_RATIFICATION_DECISION.md |
| G-DEC-2 | B — Entitlement Unit Quantity configurable per Group | I-004_GDEC_RATIFICATION_DECISION.md |
| G-DEC-3 | A — Financial Basis as governed cross-BC concept | I-004_GDEC_RATIFICATION_DECISION.md |
| G-DEC-4 | B — Group owns Amount + Unit Type + Unit Quantity | I-004_GDEC_RATIFICATION_DECISION.md |
| G-DEC-5 | A — Effective-dated + Versioned | I-004_GDEC_RATIFICATION_DECISION.md |

### 3.2 Proportional Calculation (PC-DEC — RATIFIED)

| Decision | Option | Verified Source |
|----------|--------|----------------|
| PC-DEC-1 | C — CONFIGURABLE-PER-INSTITUTION | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| PC-DEC-2 | B — COMPATIBLE WITH SD-026-C UNDER GOVERNED INSTITUTIONAL CONFIGURATION | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| PC-DEC-3 | FLOOR-WITH-MONETARY-REMAINDER | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| PC-DEC-4 | D — NO MINIMUM PAYMENT THRESHOLD | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |

### 3.3 Partial Payment (PP-DEC — RATIFIED)

| Decision | Option | Verified Source |
|----------|--------|----------------|
| PP-DEC-1 | MODEL-C — FINANCIAL FACT | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| PP-DEC-2 | C — GOVERNED SUFFICIENCY PREDICATE | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| PP-DEC-3 | C — GOVERNED FINANCIAL CONTRIBUTION FACT | I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |

### 3.4 SD-026-D (DECIDED — verified against I-004_SD026-D_DECISION_RECORD.md Rev 1.1)

| Decision | Option | Exact Governance Language |
|----------|--------|--------------------------|
| D-1 | C — ACCUMULATED CONTRIBUTION | "Partial payments are accumulated as governed financial contributions. Enrollment subsequently evaluates the accumulated financial contribution under its governed entitlement policy; accumulation itself does not automatically establish entitlement sufficiency or usability." |
| D-2 | D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION | "Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, independently of the Sufficiency Predicate. The resulting entitlement quantity does not by itself establish sufficiency or usability." |
| D-3 | D — ALLOCATION-DRIVEN | "For multiple payments, Enrollment evaluates the financial contribution allocated by Finance to the relevant Financial Basis." |
| D-4 | B — DISQUALIFYING CONDITION ONLY | "Invoice state is relevant only as a disqualifying financial fact when the applicable financial basis is CANCELLED." |
| MP-1 | B — CUMULATIVE CONTRIBUTION | "Payments allocated to the same Financial Basis are accumulated as a governed financial contribution." |

### 3.5 Other Fixed Decisions

| Decision | Status | Verified Source |
|----------|--------|----------------|
| Decision 0 = PATH B | SELECTED | I-004_DECISION_0.md |
| ADR-046 | RATIFIED — Enrollment owns LessonEntitlement | ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md |
| ADR-047 / SD-026-A | RATIFIED — Financial Basis is governed concept | ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md |
| ADR-047 / SD-026-B | RATIFIED — Payment does not directly derive session count | ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md |
| ADR-047 / SD-026-C | RATIFIED — Payment amount does NOT derive session count | ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md |
| Integration Contract §5.2.4 | APPROVED | STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md |
| Integration Contract §16 #3 | APPROVED — OPEN / NOT DECIDED | STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md |

### 3.6 Critical Semantic Invariant

```
Calculation ≠ Sufficiency ≠ Usability
```

Expanded for this semantic check to make the intermediate step explicit:

```
Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability
```

Conceptual sequence where the distinctions hold:

```
Sufficiency → Entitlement Creation → Usability
```

Established by: SD-026-D-2 (RATIFIED), PP-DEC-2 (RATIFIED), Integration Contract §5.2.4 (APPROVED), Sufficiency Proposal §2.1 (Rev 1.1).

**Test for semantic coherence:** Can Calculation return a result (quantity N > 0) while Sufficiency is independently FALSE? If a model cannot represent this state without contradiction, the model collapses Calculation into Sufficiency.

**Entitlement Creation ≠ Usability:** Entitlement Creation establishes LessonEntitlement units subject to applicable Enrollment policy. Whether those units may be consumed (Usability) is a separate downstream determination. Family 1 does not govern Usability and does not establish a direct Sufficiency → Usability rule.

---

## 4. Family 1 Definition

### 4.1 Candidate Predicate

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT for partial entitlement creation
```

### 4.2 Unit Value Derivation

```
Unit Value = Financial Basis Amount / Unit Quantity
```

| Component | Source | Governance |
|-----------|--------|------------|
| Financial Basis Amount | Group configuration | G-DEC-4 (Group owns Amount) |
| Unit Quantity | Group configuration | G-DEC-2, G-DEC-4 (Group owns Unit Quantity) |
| Unit Value | Derived: Amount / Quantity | Derivable from existing G-DEC fields; no new configuration concept required |

Example: 1750 DA / 8 lessons = 218.75 DA per lesson.

### 4.3 Semantic Relationship (Candidate — NOT an execution-order specification)

This is a semantic relationship model, not an implementation execution-order specification. The diagram shows how concepts relate to each other, not the order in which an implementation must execute steps.

```
FINANCIAL CONTRIBUTION (governed financial fact)
           │
           ├──────────────────────► CALCULATION
           │                            │
           │                            ├── N complete units
           │                            └── calculated monetary remainder
           │
           └──────────────────────► SUFFICIENCY PREDICATE
                                        │
                                        ▼
                                 Entitlement Creation
                                 subject to governed policy
                                        │
                                        ▼
                                     Usability
```

**Independence statements (preserving D-2):**

- Calculation **may be evaluated independently** of Sufficiency.
- Sufficiency **may evaluate the same governed financial contribution independently** of Calculation output.
- Calculation result **MUST NOT** establish Sufficiency.
- Sufficiency **MUST NOT** alter the mathematical calculation result.
- Entitlement Creation remains **governed by the applicable Enrollment policy**.
- Entitlement Creation is **NOT** Usability. The conceptual sequence is **Sufficiency → Entitlement Creation → Usability**, where Usability remains a separate downstream concept. Family 1 does not establish usability and does not govern lesson consumption.

### 4.4 Critical Semantic Distinction

```
SUFFICIENCY PREDICATE:
    Evaluates: Accumulated Contribution >= Unit Value?
    Dimension: Monetary comparison
    References Calculation result: NO
    Result: SUFFICIENT / NOT SUFFICIENT
    Owner: Enrollment (PP-DEC-2)

    ≠

CALCULATION:
    Evaluates: floor(Contribution / Unit Value) = N
    Dimension: Computation
    References Sufficiency result: NO — operates independently per D-2
    Result: N complete units + calculated monetary remainder
    Owner: Enrollment (PC-DEC-1 institutional configuration)
```

**Both operate on the same governed financial contribution.** They are independent evaluations. Neither establishes the other's result.

---

## 5. F1-Q1 Analysis: Is Unit Value the Qualification Threshold?

### Question

Can the derived Unit Value (= Financial Basis Amount / Unit Quantity) legitimately serve as the monetary qualification threshold without introducing a separate "Entitlement Qualification Threshold" configuration concept?

### Analysis

**Distinguish:**

| Concept | Meaning | Family 1 Status |
|---------|---------|-----------------|
| Semantic independence FROM CALCULATION | The threshold evaluates independently of the calculation result | ✅ ACHIEVED — "Contribution >= 218.75" does not reference Calculation |
| Independent CONFIGURATION | The threshold has its own configuration field separate from Amount/Quantity | NOT REQUIRED — Unit Value is derived from existing G-DEC-4 fields |

Family 1 only requires **semantic independence from Calculation**. It does NOT require a new configuration field. The Unit Value is derived from two existing Group-owned values:

- Financial Basis Amount (G-DEC-4: Group owns Amount)
- Unit Quantity (G-DEC-2, G-DEC-4: Group owns Unit Quantity)

The derivation `Amount / Quantity` produces the Unit Value. This derivation is:

1. **Deterministic** — given Amount and Quantity, Unit Value is uniquely determined
2. **Governed by existing configuration** — no new governance concept required
3. **Semantically independent from Calculation** — the threshold is a monetary comparison, not a calculation output

### Result

**Unit Value IS the qualification threshold.** No separate configuration concept is required. The threshold is derived from existing G-DEC-4 fields and is semantically independent from the calculation result.

**However:** If the Project Owner later desires a threshold that DIFFERS from the unit value (e.g., a lower "entry gate" below the unit value), a separate configuration concept would be required. That is a future governance question — not a prerequisite for Family 1 coherence.

---

## 6. F1-Q2 Analysis: Does Family 1 Require a Separately Configured Threshold?

### Question

Compare:

- **OPTION A:** Qualification Threshold = derived Unit Value
- **OPTION B:** Qualification Threshold = independently configured value

Does current governance require Option B?

### Analysis

| Governance Decision | Does It Require Option B? | Evidence |
|--------------------|--------------------------|----------|
| G-DEC-4 | NO — Group owns Amount + Unit Type + Unit Quantity; no "threshold" field | Verified against I-004_GDEC_RATIFICATION_DECISION.md |
| PC-DEC-4 | NO — PC-DEC-4 means that EduNova does not impose a universal minimum-payment acceptance rule that rejects or invalidates a financial contribution merely because the amount is below a threshold. Family 1 does not impose a minimum-payment acceptance rule; it defines an entitlement-qualification condition. A contribution below Unit Value may remain a valid financial contribution while failing the Sufficiency Predicate. | Verified against I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| SD-026-C | NO — "Payment amount does NOT derive session count"; Family 1 does not derive session count from payment amount — it uses the threshold as a qualification gate | Verified against ADR-047 |
| PP-DEC-2 | NO — "Governed Sufficiency Predicate"; requires a governed predicate, not a separately configured one | Verified against I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md |
| Integration Contract §5.2.4 | NO — requires the predicate to be Enrollment-governed, not separately configured | Verified against STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md |

### Result

**OPTION A is sufficient under current governance.** The derived Unit Value legitimately serves as the qualification threshold. No existing decision requires a separately configured threshold.

OPTION B (independently configured threshold) remains available as a future governance extension. It would be semantically equivalent to Family 1 with an additional configuration dimension. But it is NOT required for Family 1 coherence.

---

## 7. F1-Q3 Analysis: What Happens Below Unit Value?

### Question

Example: Unit Value = 218.75 DA, Contribution = 100 DA

### Evaluation — Two Distinct Concepts

**Important:** Below Unit Value, two concepts must be distinguished carefully:

#### A. Calculated Monetary Remainder (PC-DEC-3)

PC-DEC-3 governs the output of **Calculation**: the monetary amount remaining after complete units are extracted.

**Only exists when Calculation has been evaluated.**

Example: Contribution = 1000 DA, Unit Value = 218.75 DA
- Calculation: floor(1000 / 218.75) = 4 complete units
- Calculated Monetary Remainder: 1000 − (4 × 218.75) = 1000 − 875 = **125 DA**
- This remainder is a **Calculation output**, governed by PC-DEC-3.

#### B. Sub-threshold Financial Contribution (this edge case)

Example: Contribution = 100 DA, Unit Value = 218.75 DA
- Contribution < Unit Value → **not qualified**
- Calculation may be evaluated independently (per D-2 parallel model), producing 0 complete units
- There is **no Calculated Monetary Remainder** in the PC-DEC-3 sense, because 0 complete units were extracted
- The 100 DA exists as a **sub-threshold financial contribution** — a governed financial fact
- Its treatment (whether tracked separately, folded into outstanding, or otherwise classified) is an **OPEN GOVERNANCE QUESTION**

| Dimension | Value | Analysis |
|-----------|-------|----------|
| Qualification | 100 >= 218.75 → **FALSE** | NOT QUALIFIED |
| Sufficiency | **FALSE** | Contribution below Unit Value does not satisfy the Sufficiency Predicate |
| Calculation | floor(100 / 218.75) = **0 units** | May be evaluated independently; produces 0 complete units |
| Calculated Monetary Remainder | **None (PC-DEC-3 does not apply)** | No complete units were extracted |
| Sub-threshold Financial Contribution | **100 DA** | Governed financial fact; persists regardless of entitlement outcome |
| Entitlement | **0 lesson entitlements created** | No entitlement creation |
| Outstanding | Finance-governed financial state | Finance-governed financial fact; exact outstanding-balance semantics remain governed by Finance and are not redefined by Family 1. "Basis Amount − Contribution" appears here only as a simplified illustrative example. |

### Governance Classification

| Aspect | Classification | Source |
|--------|---------------|--------|
| Qualification = FALSE for Contribution < Unit Value | **Semantics of Family 1** — if Family 1 is adopted, this is the governed behavior | Family 1 predicate definition |
| Calculation evaluates independently; produces 0 units below threshold | **Consistent with D-2** — Calculation operates independently of Sufficiency; below-threshold simply means Sufficiency = FALSE, so the entitlement creation path is not entered | SD-026-D-2 (RATIFIED) |
| Contribution preserved as financial fact | **Consistent with D-1, PP-DEC-1** — the contribution is a financial fact; it persists regardless of entitlement outcome | SD-026-D-1, PP-DEC-1 (RATIFIED) |
| Outstanding behavior | **Finance-governed** — exact outstanding-balance semantics remain governed by Finance and are not redefined by Family 1. D-3 establishes allocation-driven evaluation; it does not establish "Basis Amount − Contribution" as a formula. The illustrative arithmetic used in this section is a simplified example only. | SD-026-D-3 (RATIFIED), ADR-035 (Finance owns monetary truth) |
| Calculated Monetary Remainder does NOT apply below threshold | **PC-DEC-3 applies to Calculation output** — no complete units extracted, so no Calculated Monetary Remainder is produced | PC-DEC-3 (RATIFIED) |
| Treatment of sub-threshold financial contribution | **OPEN GOVERNANCE QUESTION** — the sub-threshold contribution is a financial fact; how it is classified or tracked (separately, within outstanding, or otherwise) remains subject to governance and is not defined by Family 1 or PC-DEC-3 | Not covered by existing governance |

### Result

**Below-threshold behavior is semantically coherent under Family 1.** Qualification = FALSE, Sufficiency = FALSE, no entitlement created, contribution persists as financial fact. This is consistent with all existing governance.

**Open governance question:** The treatment of the sub-threshold financial contribution (100 DA in this example) remains an OPEN GOVERNANCE QUESTION. PC-DEC-3 governs Calculated Monetary Remainder — the output of Calculation after complete units are extracted. Below Unit Value, no complete units are extracted, so PC-DEC-3 does not apply. Whether the sub-threshold contribution is tracked as a separate concept, folded into outstanding, or otherwise classified remains subject to governance.

---

## 8. F1-Q4 Analysis: What Happens Exactly at Unit Value?

### Question

Example: Contribution = 218.75 DA, Unit Value = 218.75 DA

### Evaluation

| Dimension | Value | Analysis |
|-----------|-------|----------|
| Qualification | 218.75 >= 218.75 → **TRUE** | QUALIFIED (inclusive ≥) |
| Sufficiency | **TRUE** | Qualified → sufficient |
| Calculation | floor(218.75 / 218.75) = **1 unit** | 1 complete unit |
| Calculated Monetary Remainder | 218.75 − (1 × 218.75) = **0 DA** | No remainder (PC-DEC-3) |
| Entitlement | **1 lesson entitlement created** | Entitlement Creation — subject to applicable Enrollment policy. Usability remains a separate downstream concept. |
| Outstanding | Illustrative only: 1750 − 218.75 = **1531.25 DA** | Finance-governed financial state; this arithmetic is a simplified illustrative example and does not redefine Finance's outstanding-balance semantics |

### Coherence Check

| Test | Result |
|------|--------|
| D-2 preserved? | YES — Qualification evaluated on monetary dimension; Calculation produced quantity independently |
| PP-DEC-2 preserved? | YES — Sufficiency is Enrollment's governed predicate |
| PC-DEC-3 preserved? | YES — floor produces 1 unit + 0 remainder |
| Integration Contract §5.2.4 preserved? | YES — Enrollment-governed predicate applied to Finance-supplied fact |
| Contradiction with any existing decision? | NONE |

### Result

**Exactly-at-threshold behavior is semantically coherent.** 218.75 DA → qualified → sufficient → 1 lesson → 0 remainder. No contradictions with existing governance.

---

## 9. F1-Q5 Analysis: Does Unit Value Follow Applicable Financial Basis Version?

### Question

Given G-DEC-5 (Effective-dated + Versioned), must the qualification threshold be evaluated against the same applicable Financial Basis version that governs the contribution?

### Analysis

**Example:**

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---------|-----------------|-------------|--------------|-----------|
| V1 | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | 218.75 DA |
| V2 | 2027-01-01 → | 2000 DA | 8 | 250 DA |

**Scenario:** A contribution of 1000 DA is governed by V1. Applicable Unit Value = 218.75 DA.

**Question:** Is the threshold 218.75 DA (V1) or 250 DA (V2)?

### Semantic Analysis

| Principle | Implication |
|-----------|------------|
| G-DEC-5: Effective-dated + Versioned | Configuration has temporal validity; the applicable version determines the governing values |
| Financial Basis is the source of Amount and Unit Quantity | Unit Value is derived from the applicable Financial Basis version |
| D-3: Finance allocates contribution to the relevant Financial Basis | Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; it does not by itself define which Financial Basis version governs |
| Finance owns monetary truth (ADR-035) | The contribution amount is a monetary fact; the basis version determines the comparison threshold |

**Semantic conclusion:** Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. Contributions must remain interpreted against their applicable Financial Basis version. Using V2's Unit Value (250 DA) to evaluate a contribution governed by V1 (1000 DA) would silently change the qualification result — 1000 / 218.75 = 4 units (V1) vs. 1000 / 250 = 4 units (V2) in this case, but the qualification threshold itself would change (1000 >= 218.75 = TRUE vs. 1000 >= 250 = TRUE — both TRUE here, but a contribution of 230 DA would be: TRUE under V1 (230 >= 218.75) vs. FALSE under V2 (230 < 250)).

**This is semantically required:** The applicable Financial Basis version determines the Unit Value used for evaluation. Version-aware evaluation is a semantic requirement of G-DEC-5, not a new governance concept.

### Result

**Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.** This is a semantic requirement of G-DEC-5, not a new governance concept.

**Implementation note (OUT OF SCOPE):** The mechanism by which the applicable Financial Basis version is identified remains a Technical Design concern, not a semantic governance question. The semantic requirement is clear: version-aware evaluation.

---

## 10. Edge Case Matrix

All edge cases use: Basis = 1750 DA, Unit Quantity = 8, Unit Value = 218.75 DA. Financial Basis status = active (not CANCELLED). Proportional calculation = enabled (PC-DEC-1).

### E1: Contribution = 0

| Dimension | Value |
|-----------|-------|
| Contribution | 0 DA |
| Qualification | 0 >= 218.75 → **FALSE** |
| Sufficiency | **FALSE** |
| Calculation | May be evaluated independently; produces 0 complete units |
| Entitlement | 0 lesson entitlements created |
| Outstanding | Basis Amount (illustrative: 1750 DA) |
| Calculated Monetary Remainder | None (0 complete units extracted) |
| Sub-threshold Contribution | None (contribution = 0) |
| Governance Invariant | **Baseline: all families agree.** 0 contribution = not qualified = not sufficient. No entitlement. |

### E2: Contribution = 100 (below threshold)

| Dimension | Value |
|-----------|-------|
| Contribution | 100 DA |
| Qualification | 100 >= 218.75 → **FALSE** |
| Sufficiency | **FALSE** |
| Calculation | May be evaluated independently; produces 0 complete units |
| Entitlement | 0 lesson entitlements created |
| Outstanding | For this simplified example, outstanding is illustrated as Basis Amount minus the applicable contribution (1750 − 100 = 1650 DA). This is illustrative only and does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | None (0 complete units extracted; PC-DEC-3 does not apply) |
| Sub-threshold Contribution | 100 DA persists as financial fact |
| Governance Invariant | Consistent with D-1 (contribution is financial fact); outstanding semantics remain Finance-governed and are not redefined by Family 1. Sub-threshold contribution persists as unallocated financial fact. Treatment is an OPEN GOVERNANCE QUESTION. |

### E3: Contribution = 218.75 (exactly at threshold)

| Dimension | Value |
|-----------|-------|
| Contribution | 218.75 DA |
| Qualification | 218.75 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation | floor(218.75 / 218.75) = 1 unit |
| Entitlement | 1 lesson entitlement created |
| Outstanding | Illustrative only: Basis Amount − Contribution (1750 − 218.75 = 1531.25 DA). Does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | 0 DA (PC-DEC-3) |
| Governance Invariant | Boundary case — semantically coherent. 1 unit + 0 remainder. Consistent with PC-DEC-3. |

### E4: Contribution = 500

| Dimension | Value |
|-----------|-------|
| Contribution | 500 DA |
| Qualification | 500 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation | floor(500 / 218.75) = 2 units |
| Entitlement | 2 lesson entitlements created |
| Outstanding | Illustrative only: Basis Amount − Contribution (1750 − 500 = 1250 DA). Does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | 500 − (2 × 218.75) = 62.5 DA (PC-DEC-3) |
| Governance Invariant | Consistent with PC-DEC-3 (floor + remainder). Business intent representable in part — Family 1 can represent this scenario, subject to Project Owner adoption and applicable Enrollment entitlement policy. |

### E5: Contribution = 1000 (Project Owner business-intent scenario)

| Dimension | Value |
|-----------|-------|
| Contribution | 1000 DA |
| Qualification | 1000 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation | floor(1000 / 218.75) = 4 units |
| Entitlement | 4 lesson entitlements created |
| Outstanding | Illustrative only: Basis Amount − Contribution (1750 − 1000 = 750 DA). Does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | 1000 − (4 × 218.75) = 125 DA (PC-DEC-3) |
| Governance Invariant | **Business intent representable:** Family 1 can represent the 1000 DA → 4 lesson entitlements created + 125 DA calculated monetary remainder scenario, **if** GQ-PE-1 = YES **and** GQ-PE-2 = Family 1 **and** the applicable entitlement-creation policy permits it. This is a Project Owner business-intent scenario, NOT a ratified outcome. Usability of those entitlements remains a separate downstream concept. Consistent with all governance decisions. D-2 preserved: Sufficiency (1000 >= 218.75) and Calculation (floor → 4) are independent evaluations of the same contribution. |

### E6: Multiple contributions accumulating to 250

| Dimension | Value |
|-----------|-------|
| Contribution | 100 + 100 + 50 = 250 DA (accumulated per D-1, MP-1) |
| Qualification | 250 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation | floor(250 / 218.75) = 1 unit |
| Entitlement | 1 lesson entitlement created |
| Outstanding | Illustrative only: Basis Amount − applicable contribution (1750 − 250 = 1500 DA). Does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | 250 − 218.75 = 31.25 DA (PC-DEC-3) |
| Governance Invariant | **D-1 and MP-1 preserved:** accumulation creates a governed financial contribution; Enrollment evaluates the accumulated amount. Individual payments are NOT independently evaluated — the accumulated total (250) is the input to the qualification predicate. |

### E7: Contribution = 1750 (full basis)

| Dimension | Value |
|-----------|-------|
| Contribution | 1750 DA |
| Qualification | 1750 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation | floor(1750 / 218.75) = 8 units |
| Entitlement | 8 lesson entitlements created |
| Outstanding | Illustrative only: Basis Amount − Contribution (1750 − 1750 = 0 DA). Does not redefine Finance's governed outstanding-balance semantics. |
| Calculated Monetary Remainder | 0 DA (PC-DEC-3) |
| Governance Invariant | **Standard full-basis case.** All families agree. Sufficient + 8 units. Consistent with Model A behavior for full-basis satisfaction. |

### E8: Contribution = 2000 (overpayment)

| Dimension | Value |
|-----------|-------|
| Contribution | 2000 DA |
| Qualification | 2000 >= 218.75 → **TRUE** |
| Sufficiency | **TRUE** |
| Calculation (UNCAPPED) | floor(2000 / 218.75) = 9 units + 31.25 DA remainder |
| Calculation (CAPPED at Unit Quantity 8) | 8 units + 250 DA residual |
| Entitlement | **UNCAPPED:** 9 lesson entitlements created. **CAPPED:** 8 lesson entitlements created. |
| Outstanding | Illustrative only: Basis Amount − Contribution (1750 − 2000 = 0 DA, no positive outstanding). Does not redefine Finance's governed outstanding-balance semantics. |
| Governance Invariant | **Cap behavior is UNGOVERNED.** Neither capped nor uncapped is selected by this semantic check. Both are semantically coherent under Family 1. The overpayment amount (31.25 DA uncapped / 250 DA capped) and its treatment (credit, refund, excess entitlement) are OUT OF SCOPE. |

### Edge Case Summary

| Edge Case | Contribution | Qualified? | Sufficient? | Units | Calculated Monetary Remainder | Sub-threshold Contribution | Governance Gap |
|-----------|-------------|-----------|-------------|-------|------------------------------|---------------------------|----------------|
| E1 | 0 | NO | NO | 0 | None | None | None |
| E2 | 100 | NO | NO | 0 | None (0 units extracted) | 100 DA | Sub-threshold treatment (OPEN) |
| E3 | 218.75 | YES | YES | 1 | 0 DA | None | None |
| E4 | 500 | YES | YES | 2 | 62.5 DA | None | None |
| E5 | 1000 | YES | YES | 4 | 125 DA | None | None |
| E6 | 250 (accumulated) | YES | YES | 1 | 31.25 DA | None | Accumulation timing (GQ-PE-6) |
| E7 | 1750 | YES | YES | 8 | 0 DA | None | None |
| E8 | 2000 | YES | YES | 9 or 8 | 31.25 or 250 DA | None | Cap behavior (UNGOVERNED) |

---

## 11. Calculation vs Sufficiency Separation

### 11.1 Verification That Concepts Remain Distinct

| Concept | Semantic Dimension | Family 1 Treatment | Collapses Into Another? |
|---------|-------------------|-------------------|------------------------|
| Financial Contribution | Monetary fact (Finance-owned) | Input to qualification predicate | NO |
| Accumulated Contribution | Monetary fact (accumulated per D-1, MP-1) | Evaluated by qualification predicate | NO |
| Qualification | Monetary comparison (Enrollment-owned) | `Contribution >= Unit Value` | NO — does not reference Calculation |
| Sufficiency | Governed predicate result (Enrollment-owned) | TRUE/FALSE based on Qualification + no disqualifying fact | NO — evaluated independently of Calculation |
| Calculation | Computation (Enrollment-owned, PC-DEC-1) | `floor(Contribution / Unit Value)` → N units + remainder | NO — operates on monetary input, produces quantity output; independent of Sufficiency |
| Calculated Entitlement Quantity | Computation output (N) | N complete units | NO — distinct from Sufficiency (D-2); does not establish sufficiency |
| Entitlement Creation | Enrollment lifecycle event | **Establishes/creates N units of LessonEntitlement, subject to the applicable Enrollment policy** | NO — governed by the Sufficiency result AND applicable Enrollment policy; not established by Calculation output |
| Usability | Downstream determination (ADR-046) | Whether entitlement may be consumed | NO — **separate downstream concept; Family 1 does not establish usability and does not govern lesson consumption** |
| Outstanding | Finance-governed financial state | Finance-governed financial fact; exact outstanding-balance semantics remain governed by Finance and are **not redefined by Family 1**. "Basis Amount − Contribution" may be used only as a simplified illustrative example where applicable. | NO — Finance's monetary truth (D-3 establishes allocation-driven evaluation; it does not establish the formula) |
| Calculated Monetary Remainder | Computation output (PC-DEC-3) | Contribution - (N × Unit Value) | NO — distinct from Outstanding; does not exist below Unit Value |
| Sub-threshold Financial Contribution | Governed financial fact (Finance-owned) | Contribution < Unit Value | NO — distinct from Calculated Monetary Remainder; treatment is an OPEN GOVERNANCE QUESTION |

### 11.2 Critical Test: Can Calculation > 0 While Sufficiency = FALSE?

**Under Family 1:** YES — this state is representable and is semantically expected.

| Scenario | Qualification | Sufficiency | Calculation | State |
|----------|--------------|-------------|-------------|-------|
| Contribution = 1000, Unit Value = 218.75 | TRUE (1000 >= 218.75) | TRUE | floor(1000 / 218.75) = 4 units + 125 DA remainder | Both branches produce results |
| Contribution = 100, Unit Value = 218.75 | FALSE (100 < 218.75) | FALSE | floor(100 / 218.75) = 0 units | Both branches evaluated; Sufficiency = FALSE prevents entitlement creation |
| Contribution = 1000, PC-DEC-1 = disabled | TRUE (1000 >= 218.75) | TRUE | NOT APPLICABLE (institutional policy) | Sufficiency = TRUE, Calculation not applicable |

**Critical analysis (parallel model):** Calculation and Sufficiency evaluate independently from the same Finance Contribution. Both may produce results simultaneously. The state "Calculation > 0 AND Sufficiency = FALSE" is producible when:
- The contribution produces units via Calculation, **but**
- The Sufficiency Predicate fails for other reasons (e.g., disqualifying fact such as CANCELLED)

**Is this a problem?** No. D-2 requires that "The resulting entitlement quantity does not by itself establish sufficiency." Family 1 satisfies this explicitly: Calculation may produce N units while Sufficiency evaluates independently. Entitlement Creation remains governed by the Sufficiency result — if Sufficiency = FALSE, entitlement creation does not occur regardless of Calculation output.

**Compare with Model A (FULL-BASIS-SATISFIED):** Model A also permits "Calculation > 0 AND Sufficiency = FALSE" (e.g., 1000 DA produces 4 units via Calculation, but Sufficiency = FALSE because 1000 < 1750 full basis). Under Family 1, the parallel model produces the same independent evaluation: Calculation produces units while Sufficiency evaluates independently against the Family 1 threshold. The independence of the two evaluations is preserved in both models.

### 11.3 Critical Test: Can Sufficiency = TRUE While Calculation = 0?

**Under Family 1:** YES — two cases:

| Case | Qualification | Sufficiency | Calculation | Entitlement Creation |
|------|--------------|-------------|-------------|---------------------|
| Contribution = 218.75, threshold = 218.75 | TRUE | TRUE | 1 unit (not 0) | 1 lesson entitlement created |
| Contribution = 250, PC-DEC-1 = disabled | TRUE (250 >= 218.75) | TRUE | 0 (no calculation enabled) | 0 lesson entitlements created |

The second case produces: Sufficiency = TRUE, Calculation = 0 (disabled), Entitlement Creation = 0.

**Is this coherent?** Yes. Sufficiency = TRUE means "the contribution qualifies for entitlement creation." If proportional calculation is disabled (PC-DEC-1), the system cannot determine how many units to create. The semantic state is: "sufficient but quantity undetermined." This is a governance gap (SP-DEC-7 territory) — but it is NOT a contradiction in Family 1. It is an interaction between Family 1 and PC-DEC-1 configuration that requires separate governance resolution.

**Compare with Model A:** Model A does not produce this case for partial contributions (partial is always NOT SUFFICIENT under Model A). Model A only produces "Sufficiency = TRUE with Calculation = 0" when Contribution >= Basis AND calculation produces 0 — which would require a configuration anomaly (Unit Quantity = 0 or similar).

---

## 12. Integration Contract Compatibility

### 12.1 §5.2.4 Test

**§5.2.4 exact language:**

> "These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition. The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone."

**§5.2.4 Board Decision language:**

> "This financial fact is a necessary input, not an automatic trigger."

**INVALID pattern (prohibited by §5.2.4):**

```
Payment = 1000 DA
→ automatic entitlement (sufficiency inferred from raw payment amount)
```

**VALID candidate pattern (Family 1 — parallel model):**

```
Finance supplies Contribution = 1000 DA (financial fact)
    │
    ├──► CALCULATION (independent branch)
    │       floor(1000 / 218.75) = 4 units + 125 DA remainder
    │
    └──► SUFFICIENCY PREDICATE (independent branch)
            Contribution >= Unit Value
            (1000 >= 218.75 → TRUE)
            AND no disqualifying fact
            →
            Sufficiency = TRUE
            →
            Entitlement Creation: 4 lesson entitlements created (governed by applicable policy)
            →
            Usability: separate downstream concept (NOT governed by Family 1)
```

**Key independence properties:**
- Calculation evaluates independently of Sufficiency
- Sufficiency evaluates independently of Calculation output
- Calculation result does NOT establish Sufficiency
- Sufficiency does NOT alter the mathematical calculation result
- Entitlement Creation is governed by the Sufficiency result and applicable Enrollment policy
- Entitlement Creation is **NOT** Usability — Usability remains a separate downstream concept

### 12.2 Compatibility Analysis

| §5.2.4 Requirement | Family 1 Compliance |
|--------------------|--------------------|
| Financial facts are supplied by Finance | ✅ Finance supplies the contribution amount (monetary truth) |
| Facts do not themselves define sufficiency | ✅ The contribution amount (1000 DA) does not define sufficiency — the Enrollment-governed predicate does |
| Sufficiency must not be inferred from payment existence alone | ✅ Payment existence is not the predicate — `Contribution >= Unit Value` is the predicate |
| Sufficiency must not be inferred from invoice state alone | ✅ Invoice state is not referenced by Family 1 |
| Sufficiency must not be inferred from payment amount alone | ✅ The **raw payment amount alone is not the Enrollment-governed qualification predicate**. The raw amount (1000 DA) does not establish sufficiency; only the Enrollment-governed predicate evaluation (`Contribution >= Unit Value AND no disqualifying fact`) does |
| Financial fact is a necessary input, not an automatic trigger | ✅ The contribution (1000 DA) is a necessary input to the predicate, not an automatic trigger for entitlement |
| Exact sufficiency condition remains subject to separate governance | ✅ Family 1 **would constitute** that governance **if adopted** — it defines the candidate Enrollment-governed condition. GQ-PE-2 remains NOT DECIDED. |
| Sufficiency must not be equated with usability | ✅ Family 1 governs only the candidate **Sufficiency condition**. Sufficiency may permit the **Entitlement Creation** path according to applicable Enrollment policy. **Usability remains a separate downstream concept** and is not governed, established, or implied by Family 1. |

### 12.3 §16 #3 Resolution

| Item | Status |
|------|--------|
| §16 #3: "Exact sufficiency condition for standard paid entitlement creation — OPEN / NOT DECIDED — DO NOT APPROVE" | **OPEN / NOT DECIDED.** Would be resolvable only if the Project Owner decides GQ-PE-1 = YES and GQ-PE-2 = Family 1. This semantic check does not resolve it. |

### Result

**Family 1 is fully compatible with Integration Contract §5.2.4.** The predicate is an Enrollment-governed monetary qualification applied to Finance-supplied financial facts. It does not infer sufficiency from raw payment amount, payment existence, or invoice state alone.

**Semantic boundary preserved:** Family 1 governs the **candidate Sufficiency condition** only. Sufficiency may permit the **Entitlement Creation** path according to applicable Enrollment policy. **Usability** remains a separate downstream concept. This document does not create a usability governance decision and does not equate Sufficiency with Usability.

---

## 13. Configuration / Ownership Analysis

### 13.1 Configuration Derivation

| Configuration Concept | Source | Owner | Governance |
|----------------------|--------|-------|------------|
| Financial Basis Amount | Group configuration | Group | G-DEC-4 |
| Unit Type | Group configuration | Group | G-DEC-1, G-DEC-4 |
| Unit Quantity | Group configuration | Group | G-DEC-2, G-DEC-4 |
| Unit Value (threshold) | Derived: Amount / Quantity | Enrollment (evaluated) | Derived from G-DEC-4 fields |
| Qualification Predicate | `Contribution >= Unit Value` | Enrollment | PP-DEC-2 (Sufficiency is Enrollment's governed predicate) |
| Disqualifying Fact (CANCELLED) | Finance monetary truth | Finance | D-4 |

### 13.2 Ownership Boundaries Preserved

| Boundary | Status | Evidence |
|----------|--------|----------|
| Finance owns monetary truth | ✅ PRESERVED | Finance supplies contribution and disqualifying fact; Finance does NOT evaluate the predicate |
| Enrollment owns entitlement truth | ✅ PRESERVED | Enrollment evaluates the qualification predicate and creates entitlement (ADR-046) |
| Enrollment owns sufficiency | ✅ PRESERVED | PP-DEC-2: sufficiency is Enrollment's governed predicate |
| Group owns pricing configuration | ✅ PRESERVED | G-DEC-4: Group owns Amount + Unit Type + Unit Quantity; no new fields added |
| Finance does NOT own sufficiency semantics | ✅ PRESERVED | Finance supplies facts; Enrollment applies the predicate |

### 13.3 New Configuration Concepts Required

**NONE.** Family 1 derives its threshold from existing G-DEC-4 fields. No new configuration concepts, no G-DEC extensions, no new governance decisions required for the qualification predicate itself.

---

## 14. Effective-Dating / Versioning Semantics

### 14.1 G-DEC-5 Application

G-DEC-5 establishes that pricing configuration is effective-dated and versioned. The Unit Value is derived from the Financial Basis Amount and Unit Quantity, which are Group configuration fields subject to G-DEC-5.

### 14.2 Semantic Requirement

Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.

Semantic requirement only:

```
Applicable Financial Basis Version
              ↓
        Governing values
              ↓
          Unit Value
              ↓
         Evaluation
```

Illustrative comparison of two configuration versions:

| Applicable Financial Basis Version | Illustrative Validity Period | Unit Value | Illustrative Qualification |
|-----------------------------------|-----------------------------|------------|---------------------------|
| V1: 1750 / 8 | 2026-09-01 → 2026-12-31 | 218.75 | 1000 >= 218.75 → TRUE |
| V2: 2000 / 8 | 2027-01-01 → | 250 | 1000 >= 250 → TRUE |
| V2: 2000 / 8 | 2027-01-01 → | 250 | 230 >= 250 → FALSE (different result than under V1) |

**The mechanism by which the applicable Financial Basis version is identified remains a Technical Design concern.** It is outside the scope of this semantic check and is not defined here.

### 14.3 Consistency with Existing Governance

This is consistent with:

- **G-DEC-5** (RATIFIED): Effective-dated + Versioned — the applicable version governs
- **D-3** (RATIFIED): Allocation-Driven — Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; this does not by itself define which Financial Basis version governs
- **ADR-035** (FROZEN): Finance owns monetary truth — the applicable Financial Basis version determines the governing values

### 14.4 Implementation Note

The mechanism by which the applicable Financial Basis version is identified remains a Technical Design concern (OUT OF SCOPE for this semantic check). The semantic requirement is clear: **version-aware evaluation is required by G-DEC-5.**

---

## 15. Contradiction Check

### 15.1 Against Each Existing Decision

| Decision | Contradiction? | Analysis |
|----------|---------------|----------|
| G-DEC-1 (C) | NO | Family 1 does not alter Unit Type configuration |
| G-DEC-2 (B) | NO | Family 1 uses Unit Quantity as input; does not alter it |
| G-DEC-3 (A) | NO | Family 1 operates within the Financial Basis governed concept |
| G-DEC-4 (B) | NO | Family 1 derives Unit Value from Group-owned fields; no new Group fields required |
| G-DEC-5 (A) | NO | Family 1 is version-aware (§14); consistent with effective-dating |
| PC-DEC-1 (C) | NO | Family 1 is independent of whether proportional calculation is enabled |
| PC-DEC-2 (B) | NO | Family 1 does not derive session count from payment amount |
| PC-DEC-3 | NO | Family 1 produces N units + remainder via PC-DEC-3; the qualification threshold is semantically distinct from the calculation threshold |
| PC-DEC-4 (D) | NO | PC-DEC-4 means that EduNova does not impose a universal minimum-payment acceptance rule that rejects or invalidates a financial contribution merely because the amount is below a threshold. Family 1 does not impose a minimum-payment acceptance rule; it defines an entitlement-qualification condition. A contribution below Unit Value may remain a valid financial contribution while failing the Sufficiency Predicate. |
| PP-DEC-1 (C) | NO | Contribution remains a financial fact |
| PP-DEC-2 (C) | NO | Sufficiency remains Enrollment's governed predicate |
| PP-DEC-3 (C) | NO | Finance supplies governed financial contribution facts |
| D-1 (C) | NO | Accumulated contribution evaluated; Family 1 threshold applies to accumulated amount |
| D-2 (D) | NO | **CRITICAL:** Qualification (monetary comparison) is independent from Calculation (quantity computation). D-2 invariant preserved. |
| D-3 (D) | NO | Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; Family 1 evaluates the contribution against the applicable basis version. D-3 is not read as establishing Finance's outstanding formula. |
| D-4 (B) | NO | CANCELLED = disqualifying fact; Family 1 includes `AND no disqualifying fact` |
| MP-1 (B) | NO | Cumulative contribution is the input to Family 1's predicate |
| Decision 0 (PATH B) | NO | SD-026-D governance is resolved; Family 1 is the sufficiency predicate governance |
| ADR-046 | NO | Enrollment owns entitlement; Family 1 is an Enrollment-owned predicate |
| ADR-047 / SD-026-A | NO | Financial Basis remains the governed concept |
| ADR-047 / SD-026-B | NO | Payment does not directly derive session count; Family 1 uses threshold as qualification gate |
| ADR-047 / SD-026-C | NO | Payment amount does NOT derive session count; Family 1 does not derive session count from payment amount |
| Integration Contract §5.2.4 | NO | Enrollment-governed predicate; not inferred from raw payment amount (§12) |
| Integration Contract §16 #3 | NO | Resolved if adopted (§12.3) |

### 15.2 Contradiction Count

**ZERO contradictions identified.** Family 1 is consistent with all 22+ existing governance decisions and positions inspected.

---

## 16. Remaining Governance Questions

Family 1's adoption would NOT resolve the following governance questions. These remain open regardless of whether Family 1 is selected:

| # | Question | Dependency | Status |
|---|----------|-----------|--------|
| 1 | GQ-PE-1: Should partial contribution create entitlement? | None — foundational | NOT DECIDED |
| 2 | SP-DEC-6: What happens when Calculation > 0 but Sufficiency = FALSE? | GQ-PE-1 = YES | NOT DECIDED |
| 3 | SP-DEC-7: What happens when Sufficiency = TRUE but Calculation = 0 (e.g., PC-DEC-1 disabled)? | GQ-PE-2 selection | NOT DECIDED |
| 4 | GQ-PE-3: Is the sufficiency condition for partial the SAME as or DIFFERENT from full-basis? | GQ-PE-1 = YES | NOT DECIDED |
| 5 | GQ-PE-4: Does the Calculated Monetary Remainder affect usability? | GQ-PE-1 = YES | NOT DECIDED |
| 6 | GQ-PE-5: Outstanding vs entitlement usability vs attendance authorization? | GQ-PE-1 = YES | NOT DECIDED |
| 7 | GQ-PE-6: Entitlement update vs new creation on subsequent payment? | GQ-PE-1 = YES | NOT DECIDED |
| 8 | GQ-PE-7: How does 1750 DA ↔ 8 lessons become a governed rule? | G-DEC-1..5 | NOT DECIDED |
| 9 | GQ-PE-8: Impact on Entitlement Balance? | GQ-PE-1 = YES | NOT DECIDED |
| 10 | Cap / overpayment behavior (E8) | OUT OF SCOPE | NOT DECIDED |
| 11 | Sub-threshold financial contribution treatment (E2) | OPEN GOVERNANCE QUESTION — not covered by PC-DEC-3 | NOT DECIDED |

---

## 17. Decision Readiness Assessment

### Classification

**A — SEMANTICALLY COHERENT AND DECISION-READY**

### Justification

| Criterion | Assessment |
|-----------|-----------|
| D-2 invariant preserved? | ✅ YES — Sufficiency (monetary comparison) and Calculation (quantity computation) evaluate the same governed financial contribution independently; Calculation does not establish Sufficiency and Sufficiency does not alter Calculation output |
| PP-DEC-2 preserved? | ✅ YES — sufficiency is Enrollment's governed predicate |
| Integration Contract §5.2.4 preserved? | ✅ YES — Enrollment-governed predicate; not inferred from raw payment amount |
| No new configuration concepts required? | ✅ YES — Unit Value derived from existing G-DEC-4 fields |
| No contradictions with existing decisions? | ✅ YES — zero contradictions across 22+ decisions |
| Business intent representable? | ✅ YES — Family 1 can represent the stated 1000 DA scenario, subject to Project Owner adoption and applicable Enrollment entitlement policy |
| Edge cases semantically coherent? | ✅ YES — all 8 edge cases analyzed; no contradictions (some require follow-on governance for non-semantic questions) |
| Effective-dating / versioning consistent? | ✅ YES — version-aware evaluation required by G-DEC-5 |

### What This Means

Family 1 is ready to be presented to the Project Owner as a candidate answer to GQ-PE-2:

> **GQ-PE-2 candidate: Family 1 — Independent Monetary Threshold**
>
> Qualification Threshold = Unit Value (= Financial Basis Amount / Unit Quantity)
>
> `Financial Contribution >= Unit Value AND no disqualifying fact → SUFFICIENT`

**DO NOT record this as a decision.** The Project Owner must explicitly make this decision in a subsequent governance step.

---

## 18. Preservation Verification

### 18.1 Governance Decisions — No Changes

| Decision | Status | Verification |
|----------|--------|-------------|
| G-DEC-1..5 | ✅ UNCHANGED | This semantic check does not modify Genericity decisions |
| PC-DEC-1..4 | ✅ UNCHANGED | This semantic check does not modify Proportional Calculation decisions |
| PP-DEC-1..3 | ✅ UNCHANGED | This semantic check does not modify Partial Payment decisions |
| SD-026-D-1..D-4, MP-1 | ✅ UNCHANGED | This semantic check does not modify SD-026-D decisions |
| Decision 0 = PATH B | ✅ UNCHANGED | PATH B governance preconditions preserved |
| ADR-046 | ✅ UNCHANGED | Enrollment ownership preserved |
| ADR-047 / SD-026-A/B/C | ✅ UNCHANGED | Mapping decisions preserved |
| Integration Contract §5.2.4 | ✅ PRESERVED | Family 1 is §5.2.4 compatible (§12) |
| Integration Contract §16 #3 | ✅ PRESERVED | Remains OPEN until Project Owner decides GQ-PE-2 |
| I-004 GQ-PE-1/2 Decision Preparation | ✅ UNCHANGED | This semantic check references, does not modify |

### 18.2 No Implementation Added

| Item | Status |
|------|--------|
| Code | NOT AUTHORIZED |
| Schema | NOT AUTHORIZED |
| API | NOT AUTHORIZED |
| UI | NOT AUTHORIZED |
| Migrations | NOT AUTHORIZED |
| Tests | NOT AUTHORIZED |

### 18.3 No Ratification Added

| Item | Status |
|------|--------|
| GQ-PE-1 | NOT DECIDED |
| GQ-PE-2 | NOT DECIDED — this semantic check classifies Family 1 as decision-ready; it does NOT record the decision |
| Family 1 adoption | NOT RECORDED — awaiting Project Owner decision |

---

## 19. Conclusion

**Family 1 (Independent Monetary Threshold) is classified as:**

## **A — SEMANTICALLY COHERENT AND DECISION-READY**

Family 1 preserves the invariant **Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability** because Calculation and the Sufficiency Predicate are independent evaluations of the same governed financial contribution — Calculation may be evaluated independently of Sufficiency, Sufficiency may be evaluated independently of Calculation output, Calculation result MUST NOT establish Sufficiency, and Sufficiency MUST NOT alter the mathematical calculation result. Entitlement Creation is distinct from Usability; Usability remains a separate downstream concept and is not governed by Family 1. The threshold (Unit Value) is derived from existing Group configuration fields (G-DEC-4) and requires no new governance concepts. The predicate is Enrollment-governed (PP-DEC-2) and compatible with Integration Contract §5.2.4. Zero contradictions were found across 22+ existing governance decisions.

Family 1 is ready for the Project Owner to decide:

> Should GQ-PE-2 be answered with Family 1: Independent Monetary Threshold?

**This task does NOT make that decision.** It establishes that the semantic path is clear for the Project Owner to make it.

---

## 20. Revision History

| Rev | Date | Change | Author |
|-----|------|--------|--------|
| 1.0 | 2026-09-29 | Original semantic decision check | Governance Semantic Check Agent |
| 1.1 | 2026-10-03 | Semantic cleanup: separated Calculation from Sufficiency semantically (parallel branching model); clarified PC-DEC-4 vs qualification threshold interpretation; separated sub-threshold financial contribution from Calculated Monetary Remainder (PC-DEC-3); clarified Financial Basis version semantics; clarified Outstanding examples as illustrative | Governance Semantic Check Agent |
| 1.2 | 2026-10-03 | Semantic precision cleanup: removed allocation-time wording from Financial Basis version semantics; clarified that the applicable Financial Basis version determines the Unit Value; clarified that Outstanding is Finance-governed and that Basis Amount − Contribution is illustrative only; changed "business intent served" wording to "business intent representable" to preserve pre-decision status | Governance Semantic Check Agent |
| 1.3 | 2026-10-03 | Semantic precision cleanup: preserved the distinction between Entitlement Creation and Usability; removed wording that described created entitlement as inherently "usable" within the Family 1 semantic check; clarified edge-case terminology as entitlement creation rather than usability; preserved Usability as a separate downstream concept; clarified conditional wording regarding Family 1 and Integration Contract §16 #3 | Governance Semantic Check Agent |

---

**END OF DOCUMENT**

**Status: GOVERNANCE SEMANTIC CHECK — PRE-DECISION**
**Classification: A — SEMANTICALLY COHERENT AND DECISION-READY**
**No governance decision was made. No implementation was authorized.**
