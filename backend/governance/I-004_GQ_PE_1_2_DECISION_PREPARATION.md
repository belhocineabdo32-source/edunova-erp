# I-004 GQ-PE-1 / GQ-PE-2 — Decision Preparation

**Document Type:** Governance Decision Preparation
**Status:** PRE-DECISION — REQUIRES PROJECT OWNER DECISION
**Decisions Prepared:** GQ-PE-1 (Partial Entitlement Creation), GQ-PE-2 (Qualification Condition)
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** NOT AUTHORIZED
**Created:** 2026-09-25
**Prepared by:** Governance Decision Preparation Agent

**This document is a decision preparation artifact.** It prepares the decision space for GQ-PE-1 and GQ-PE-2. It does NOT make either decision. It does NOT select an option. It does NOT ratify any business rule. It does NOT authorize implementation.

---

## 1. Source Files

The following files were identified as relevant source material and were read to verify exact language before this document's preparation. Each reference is cited with its verified classification.

| # | File | Classification |
|---|------|---------------|
| 1 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | RATIFIED — SD-026-A/B/C decisions |
| 2 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | RATIFIED — Enrollment owns entitlement |
| 3 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | PROPOSED / PENDING BOARD RATIFICATION — Business rules SD-001..SD-043 |
| 4 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | BOARD-READY — §5.2.4, §16 #3 |
| 5 | `backend/governance/I-004_SD026-D_DECISION_RECORD.md` | DECIDED — D-1..D-4, MP-1 |
| 6 | `backend/governance/I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | REV 1.1 — Business Semantics Proposal (this preparation's primary source) |
| 7 | `backend/governance/I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md` | REV 1.0 — Semantic Review of Models A/B/C |
| 8 | `backend/governance/I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | REV 1.1 — Governance Proposal (Models A/B/C definitions) |
| 9 | `backend/governance/I-004_SP_DECISION_1_PREPARATION.md` | REV 1.1 — SP-DEC-1 Decision Preparation (Option A/B definitions) |
| 10 | `backend/governance/I-004_DECISION_0.md` | DECIDED — PATH B, governance preconditions |

---

## 2. Primary Purpose

This document prepares the Project Owner to decide **two tightly coupled governance questions**:

| Question | Exact Wording | Source |
|----------|--------------|--------|
| **GQ-PE-1** | "Should a qualifying partial financial contribution create usable Lesson Entitlement?" | I-004 Business Semantics Rev 1.1, §10 |
| **GQ-PE-2** | "If YES, what independently governed qualification condition makes the partial contribution eligible for entitlement creation?" | I-004 Business Semantics Rev 1.1, §10 |

**Why these two questions are prepared together:**

Answering GQ-PE-1 with YES without simultaneously defining the semantic nature of the qualification condition (GQ-PE-2) leaves the governance model incomplete. A YES to GQ-PE-1 without GQ-PE-2 creates a governance vacuum — entitlement creation is authorized but the authorization condition is undefined. This preparation analyzes both questions as a coupled decision package.

---

## 3. Document Boundaries

**This document:**

| Boundary | Status |
|----------|--------|
| Prepares GQ-PE-1 decision space | ✅ THIS DOCUMENT'S PURPOSE |
| Prepares GQ-PE-2 decision space | ✅ THIS DOCUMENT'S PURPOSE |
| Analyzes candidate condition families under D-2 scrutiny | ✅ THIS DOCUMENT'S PURPOSE |
| Evaluates edge cases for semantic coherence | ✅ THIS DOCUMENT'S PURPOSE |
| Documents dependency relationships between questions | ✅ THIS DOCUMENT'S PURPOSE |

**This document does NOT:**

| Boundary | Status |
|----------|--------|
| Make or ratify GQ-PE-1 | ❌ NOT AUTHORIZED |
| Make or ratify GQ-PE-2 | ❌ NOT AUTHORIZED |
| Select a Sufficiency Model (A, B, C, or new) | ❌ NOT AUTHORIZED |
| Modify any existing governance decision | ❌ NOT AUTHORIZED |
| Implement code, tests, or migrations | ❌ NOT AUTHORIZED |
| Invent new business rules | ❌ NOT AUTHORIZED |
| Ratify the Project Owner's business intent as a governed rule | ❌ NOT AUTHORIZED |

---

## 4. Current Governance Baseline

The following decisions are **FIXED and IMMUTABLE** for this preparation. No decision in this document modifies, supersedes, or reinterprets any of them.

### 4.1 Genericity Decisions (G-DEC — RATIFIED)

| Decision | Selected Option | Relevance to GQ-PE-1/2 |
|----------|----------------|------------------------|
| G-DEC-1 | C — Entitlement Unit Type configurable per Group | Unit type is Group-owned configuration |
| G-DEC-2 | B — Entitlement Unit Quantity configurable per Group | Unit quantity (e.g., 8 lessons) is Group-owned |
| G-DEC-3 | A — Financial Basis as governed cross-BC concept | Financial Basis is a cross-BC concept |
| G-DEC-4 | B — Group owns Amount + Unit Type + Unit Quantity | Group owns: amount (e.g., 1750 DA), unit type, unit quantity |
| G-DEC-5 | A — Effective-dated + Versioned | Configuration is effective-dated and versioned |

### 4.2 Proportional Calculation Decisions (PC-DEC — RATIFIED)

| Decision | Selected Option | Relevance to GQ-PE-1/2 |
|----------|----------------|------------------------|
| PC-DEC-1 | C — CONFIGURABLE-PER-INSTITUTION | Proportional calculation is institutionally enabled/disabled |
| PC-DEC-2 | B — COMPATIBLE WITH SD-026-C UNDER GOVERNED INSTITUTIONAL CONFIGURATION | Payment amount does NOT derive session count; compatible under institutional config |
| PC-DEC-3 | FLOOR-WITH-MONETARY-REMAINDER | Calculation produces N complete units + monetary remainder |
| PC-DEC-4 | D — NO MINIMUM PAYMENT THRESHOLD | No minimum payment threshold at the Calculation level |

### 4.3 Partial Payment Decisions (PP-DEC — RATIFIED)

| Decision | Selected Option | Relevance to GQ-PE-1/2 |
|----------|----------------|------------------------|
| PP-DEC-1 | MODEL-C — FINANCIAL FACT | Partial payment is a financial fact |
| PP-DEC-2 | C — GOVERNED SUFFICIENCY PREDICATE | Sufficiency is a governed predicate owned by Enrollment |
| PP-DEC-3 | C — GOVERNED FINANCIAL CONTRIBUTION FACT | Financial contribution is a governed fact |

### 4.4 SD-026-D Decisions (DECIDED)

| Decision | Selected Option | Exact Governance Language |
|----------|----------------|--------------------------|
| D-1 | C — ACCUMULATED CONTRIBUTION | "Partial payments are accumulated as governed financial contributions. Enrollment subsequently evaluates the accumulated financial contribution under its governed entitlement policy; accumulation itself does not automatically establish entitlement sufficiency or usability." |
| D-2 | D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION | "Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, independently of the Sufficiency Predicate. The resulting entitlement quantity does not by itself establish sufficiency or usability." |
| D-3 | D — ALLOCATION-DRIVEN | "For multiple payments, Enrollment evaluates the financial contribution allocated by Finance to the relevant Financial Basis." |
| D-4 | B — DISQUALIFYING CONDITION ONLY | "Invoice state is relevant only as a disqualifying financial fact when the applicable financial basis is CANCELLED." |
| MP-1 | B — CUMULATIVE CONTRIBUTION | "Payments allocated to the same Financial Basis are accumulated as a governed financial contribution." |

### 4.5 Other Fixed Decisions

| Decision | Selected Option | Status |
|----------|----------------|--------|
| Decision 0 | PATH B | SELECTED |
| ADR-046 | Enrollment owns LessonEntitlement lifecycle | RATIFIED |
| ADR-047 / SD-026-A | Financial Basis is a governed concept | RATIFIED |
| ADR-047 / SD-026-B | Payment does not directly derive session count | RATIFIED |
| ADR-047 / SD-026-C | Payment amount does NOT derive session count | RATIFIED |

### 4.6 Integration Contract Positions

| Reference | Exact Language | Status |
|-----------|---------------|--------|
| §5.2.4 | "These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition. The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone." | APPROVED |
| §16 #3 | "Exact sufficiency condition for standard paid entitlement creation — OPEN / NOT DECIDED — DO NOT APPROVE" | APPROVED |

---

## 5. Project Owner's Business Intent

The Project Owner has expressed the following business intent:

**1750 DA ↔ 8 lessons** — This is the MAS Academy business model.

| Business Truth | Source | Classification |
|---------------|--------|---------------|
| SD-001: "The normal study fee is 1750 DA per subject" | STUDY_DUES_BUSINESS_TRUTH.md | [C] MAS-specific business example |
| SD-002: "The normal entitlement is 8 lessons per subject" | STUDY_DUES_BUSINESS_TRUTH.md | [C] MAS-specific business example |
| SD-012: "When a guardian/payer pays (or prepays), the student receives lesson entitlement" | STUDY_DUES_BUSINESS_TRUTH.md | [C] MAS-specific business example |

**The specific business intent requiring governance resolution:**

```
Input:   Contribution = 1000 DA against Financial Basis = 1750 DA
Calculation (proportional, if enabled): 4 complete units + 125 DA remainder
  (Unit Value = 1750 / 8 = 218.75 DA per lesson)
Desired Output: 4 USABLE LESSONS

Current Governance Status:
  - Contribution = 1000 DA  →  Governed Financial Fact (D-1, MP-1)
  - Calculation = 4 units   →  Governed Calculation (PC-DEC-1, D-2)
  - Sufficiency = ???       →  NOT GOVERNED
  - Entitlement = ???       →  NOT GOVERNED
  - Outstanding = 750 DA    →  Governed Financial Fact
```

**This business intent is classified as Project Owner Intent — not as a governed rule.** The governance questions GQ-PE-1 and GQ-PE-2 determine whether and how this intent is realized in the governance model.

---

## 6. The Core Semantic Question

The following question is the central issue this preparation analyzes. **The preparation does NOT answer this question.** It presents the question and its implications for the Project Owner's decision.

**Question:**

Can the system have:

```
Contribution = 1000 DA
Calculation  = 4 units + 125 DA remainder
Sufficiency  = TRUE
Entitlement  = 4 usable lessons
Outstanding  = 750 DA
```

WITHOUT making:

```
Calculation → Sufficiency
```

(i.e., without the Calculation RESULT being what establishes Sufficiency)

**Why this matters:**

D-2 (RATIFIED) states: "The resulting entitlement quantity does not by itself establish sufficiency or usability." If the system reaches Sufficiency = TRUE *because* Calculation produced 4 > 0, then D-2 is violated. The sufficiency condition and the calculation result must be semantically independent.

**Candidate semantic structure under investigation:**

```
Path X (D-2 preserving):
    Financial Contribution (monetary fact)
        → Independent Monetary Qualification (Sufficiency condition)
            → Sufficiency = TRUE
                → Calculation (produces entitlement quantity)
                    → Entitlement Creation (N usable units)

Path Y (D-2 violating — must NOT be adopted):
    Financial Contribution (monetary fact)
        → Calculation (produces N > 0 units)
            → N > 0 IS the sufficiency condition
                → Sufficiency = TRUE
                    → Entitlement Creation
```

**Critical:** Path X is a *candidate semantic structure requiring governance evaluation.* This preparation does NOT establish that Path X is correct, feasible, or necessary. It is one possible way to achieve the business intent while preserving D-2.

---

## 7. GQ-PE-1: Should Partial Financial Contribution Create Usable Lesson Entitlement?

### 7.1 Question Statement

| Field | Value |
|-------|-------|
| **Question** | Should a qualifying partial financial contribution create usable Lesson Entitlement? |
| **Source** | I-004 Business Semantics Rev 1.1, §10 |
| **Current Status** | NOT GOVERNED |
| **Dependencies** | None — this is the foundational question |

### 7.2 Decision Options

#### Option A: YES — Partial Contribution Creates Entitlement

| Field | Value |
|-------|-------|
| **Label** | YES — Partial Entitlement Creation |
| **Selection** | NOT SELECTED |
| **Governance consequence** | SP-DEC-1 must define a sufficiency condition allowing partial payment to be sufficient. GQ-PE-2 must define the independently governed qualification condition. |

**If Option A is selected:**

- A sufficiency condition exists under which partial contribution is sufficient for entitlement creation
- Entitlement is created based on the governed qualification condition (GQ-PE-2)
- The D-2 separation (Calculation ≠ Sufficiency) must be preserved — sufficiency for partial entitlement must be an INDEPENDENT condition, not a function of calculation
- PC-DEC-3 (FLOOR-WITH-MONETARY-REMAINDER) produces N complete units + remainder; entitlement creation uses N as the quantity
- The Project Owner's business intent (1000 DA → 4 usable lessons) is served IF the qualification condition evaluates to TRUE

**Implications for existing governance:**

| Governance Element | Impact |
|-------------------|--------|
| D-2 (RATIFIED) | MUST be preserved — the qualification condition must be independent of Calculation result |
| PP-DEC-2 (RATIFIED) | CONSISTENT — sufficiency remains a governed predicate owned by Enrollment |
| PC-DEC-3 (RATIFIED) | PRESERVED — floor-with-remainder produces the entitlement quantity |
| PC-DEC-4 (RATIFIED) | PRESERVED — no minimum payment threshold at the Calculation level; GQ-PE-2 may introduce a threshold at the Sufficiency level (this is semantically distinct) |
| Integration Contract §5.2.4 | PRESERVED if the qualification condition is Enrollment-governed, not inferred from payment/invoice state alone |
| Integration Contract §16 #3 | RESOLVED — the exact sufficiency condition is defined |

#### Option B: NO — Partial Contribution Does NOT Create Entitlement

| Field | Value |
|-------|-------|
| **Label** | NO — Full Basis Only |
| **Selection** | NOT SELECTED |
| **Governance consequence** | Model A (FULL-BASIS-SATISFIED) is sufficient. Partial payment always evaluates to NOT SUFFICIENT regardless of calculation. |

**If Option B is selected:**

- Sufficiency = Financial Contribution >= Financial Basis amount AND no disqualifying fact
- Partial contribution always evaluates to NOT SUFFICIENT
- Calculated entitlement quantity may exist (N > 0) but is not sufficient for entitlement creation
- The state `Calculation > 0 AND Sufficiency = FALSE` is coherent and expected (SP-DEC-6 governs the behavior)
- The Project Owner's business intent (4 usable lessons from 1000 DA) is NOT served

**Implications for existing governance:**

| Governance Element | Impact |
|-------------------|--------|
| All existing decisions | FULLY COMPATIBLE — no modifications required |
| Model A | DIRECTLY ADOPTED as the Sufficiency Predicate |
| SP-DEC-6 | MUST be resolved — what happens when Calculation > 0 but Sufficiency = FALSE? |

#### Option C: NEW GOVERNANCE SEMANTICS

| Field | Value |
|-------|-------|
| **Label** | C — Open New Governance Track |
| **Selection** | NOT SELECTED |
| **Governance consequence** | A new governance process is required to define a sufficiency model that accommodates the business intent while preserving D-2. This is equivalent to SP-DEC-1 Option B. |

**If Option C is selected:**

- No existing model is adopted
- A new governance proposal must define an independent sufficiency condition
- At minimum, the new governance must define:
  1. The independent sufficiency condition (distinct from entitlement quantity calculation)
  2. The exact relationship between calculation and sufficiency
  3. Whether calculation may be a factor without being the sufficiency predicate
  4. Behavior when Calculation > 0 but Sufficiency = FALSE
  5. Behavior when Sufficiency = TRUE but Calculation = 0
  6. Relationship to PC-DEC-3 monetary remainder
- Additional governance cycle required (proposal → semantic review → decision preparation → decision)

### 7.3 GQ-PE-1 Decision Matrix

| Scenario | Option A (YES) | Option B (NO) | Option C (NEW) |
|----------|---------------|---------------|----------------|
| 1000 DA / 1750 DA / Proportional calc = 4 units | 4 USABLE lessons (IF qualification condition met) | 0 lessons (NOT SUFFICIENT) | UNRESOLVED |
| 1750 DA / 1750 DA / Full payment | 8 USABLE lessons (SUFFICIENT) | 8 USABLE lessons (SUFFICIENT) | UNRESOLVED |
| 0 DA / 1750 DA / No payment | 0 lessons (NOT SUFFICIENT) | 0 lessons (NOT SUFFICIENT) | UNRESOLVED |
| 100 DA / 1750 DA / 0 units from calc | 0 lessons (NOT SUFFICIENT) | 0 lessons (NOT SUFFICIENT) | UNRESOLVED |
| Business intent served? | **YES** (governed) | **NO** | **TBD** |

---

## 8. GQ-PE-2: What Independently Governed Qualification Condition Makes Partial Contribution Eligible?

### 8.1 Question Statement

| Field | Value |
|-------|-------|
| **Question** | If GQ-PE-1 = YES, what independently governed qualification condition makes the partial contribution eligible for entitlement creation? |
| **Source** | I-004 Business Semantics Rev 1.1, §10 |
| **Current Status** | NOT GOVERNED |
| **Dependencies** | GQ-PE-1 = YES |

### 8.2 Fundamental Requirements for Any Qualification Condition

Any qualification condition for partial entitlement creation **MUST** satisfy:

| Requirement | Reason | Source |
|------------|--------|--------|
| Independent of Calculation result | D-2: "The resulting entitlement quantity does not by itself establish sufficiency" | SD-026-D-2 (RATIFIED) |
| A governed predicate owned by Enrollment | Sufficiency is Enrollment's governed rule | PP-DEC-2 (RATIFIED) |
| Compatible with SD-026-D-2 | Calculation ≠ Sufficiency | SD-026-D-2 (RATIFIED) |
| Compatible with Integration Contract §5.2.4 | Must not be inferred from payment existence, invoice state, or payment amount alone | Integration Contract (APPROVED) |
| Operates on monetary or configuration dimension | Must NOT operate on the calculation dimension | D-2 semantic invariant |

### 8.3 The Critical Distinction: Threshold vs. Calculation

This distinction is fundamental to evaluating all candidate conditions:

| Concept | Definition | Semantic Dimension | Example | D-2 Compatible? |
|---------|-----------|-------------------|---------|-----------------|
| **Threshold** | An independent monetary or configuration condition that evaluates to TRUE/FALSE regardless of calculation | Monetary / Configuration | "Contribution >= 218.75 DA" (unit value) | **YES** — does not reference Calculation |
| **Calculation-derived** | A condition whose truth depends on the result of entitlement quantity calculation | Calculation | "Calculation produces >= 1 unit" (N >= 1) | **NO** — references Calculation result, collapsing it into Sufficiency |

**Why this matters:**

A monetary threshold ("Contribution >= X DA") evaluates independently of whether proportional calculation produces N=0 or N=4. The threshold answers: "Has the contribution reached a monetary gate?" The calculation answers: "How many entitlement units does the contribution produce?" These are semantically independent.

A calculation-derived condition ("N >= 1") makes sufficiency depend on calculation. Under D-2, this collapses Calculation into Sufficiency — the very separation D-2 was designed to preserve.

### 8.4 Candidate Condition Families

Each candidate family is analyzed against 8 criteria. **No family is selected or recommended.**

---

#### Family 1: Independent Monetary Threshold

**Definition:** Sufficiency = TRUE when Financial Contribution >= an independently governed monetary value (e.g., unit value derived from Group configuration: 1750 DA / 8 lessons = 218.75 DA).

**Formal predicate (illustrative):**
```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT for partial entitlement creation
```

| # | Criterion | Analysis |
|---|-----------|----------|
| 1 | **D-2 compatibility** | COMPATIBLE — the threshold is on the monetary dimension, not the calculation dimension. "Contribution >= 218.75 DA" does not reference Calculation result. |
| 2 | **Independence from Calculation** | INDEPENDENT — threshold evaluates whether contribution has reached a monetary gate; calculation separately determines how many units the contribution produces |
| 3 | **Integration Contract §5.2.4 compatibility** | COMPATIBLE — the threshold is an Enrollment-governed monetary qualification predicate; raw payment amount alone does not establish sufficiency; Enrollment evaluates the predicate against the Finance-supplied financial fact |
| 4 | **Business intent alignment** | ALIGNED — 1000 DA >= 218.75 DA → TRUE → 4 units from calculation → entitlement created |
| 5 | **Edge case: 0 DA contribution** | HANDLED — 0 < 218.75 → FALSE → no entitlement (correct) |
| 6 | **Edge case: Below threshold** | HANDLED — 100 DA < 218.75 → FALSE → no entitlement despite calculation potentially being available |
| 7 | **Configuration source** | Requires the unit value (218.75 DA) to be derivable from Group configuration (G-DEC-4: Group owns Amount + Unit Type + Unit Quantity) |
| 8 | **Semantic question** | Is the unit value a *sufficient* condition, or should it be a *necessary* condition? What if the institution configures a different threshold than the unit value? |

**Open questions for this family:**

| # | Question | Impact |
|---|----------|--------|
| F1-Q1 | Is the threshold exactly the unit value, or a separately configurable value? | Configuration complexity |
| F1-Q2 | Does the threshold apply universally, or is it institutionally configurable (like PC-DEC-1)? | Scope of governance |
| F1-Q3 | What happens when contribution is exactly at the threshold (e.g., 218.75 DA → 1 unit + 0 remainder)? | Edge case semantics |
| F1-Q4 | Does the threshold change when Group configuration changes (effective-dating per G-DEC-5)? | Temporal semantics |

---

#### Family 2: Any Non-Zero Contribution

**Definition:** Sufficiency = TRUE when Financial Contribution > 0 AND no disqualifying fact exists.

**Formal predicate (illustrative):**
```
Financial Contribution > 0
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT for partial entitlement creation
```

| # | Criterion | Analysis |
|---|-----------|----------|
| 1 | **D-2 compatibility** | COMPATIBLE — "Contribution > 0" is on the monetary dimension, not calculation |
| 2 | **Independence from Calculation** | INDEPENDENT — evaluates whether any contribution exists |
| 3 | **Integration Contract §5.2.4 compatibility** | COMPATIBLE — the condition (> 0) is an Enrollment-governed monetary qualification predicate; raw payment amount alone does not establish sufficiency; Enrollment evaluates the predicate against the Finance-supplied financial fact |
| 4 | **Business intent alignment** | PARTIALLY — 1000 DA > 0 → TRUE → 4 units; BUT also 1 DA > 0 → TRUE → 0 units from calculation |
| 5 | **Edge case: 0 DA contribution** | HANDLED — 0 is not > 0 → FALSE |
| 6 | **Edge case: Below unit value** | PROBLEMATIC — 1 DA > 0 → TRUE → calculation produces 0 units → Sufficiency = TRUE but 0 entitlement created. This is the Sufficiency=TRUE, Calculation=0 case (SP-DEC-7) |
| 7 | **Configuration source** | None required — universal condition |
| 8 | **Semantic question** | Is it semantically coherent for Sufficiency = TRUE when Calculation = 0? What does "sufficient" mean if no entitlement can be created? |

**Critical issue with Family 2:**

```
Contribution = 100 DA, Basis = 1750 DA
Threshold: 100 > 0 → TRUE → SUFFICIENT
Calculation: floor(100 / 218.75) = 0 units
Result: Sufficiency = TRUE, Calculation = 0, Entitlement = 0 usable lessons

Question: Is "SUFFICIENT with 0 lessons" semantically coherent?
```

This case requires explicit governance (SP-DEC-7) to define behavior when Sufficiency = TRUE but Calculation = 0.

---

#### Family 3: Institutionally Configured Threshold

**Definition:** Sufficiency = TRUE when Financial Contribution meets an institutionally governed minimum payment value, configured independently of proportional calculation.

**Formal predicate (illustrative):**
```
Financial Contribution >= Institutionally Configured Minimum
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT for partial entitlement creation
```

| # | Criterion | Analysis |
|---|-----------|----------|
| 1 | **D-2 compatibility** | COMPATIBLE — threshold is a configuration fact, not a calculation result |
| 2 | **Independence from Calculation** | INDEPENDENT — configuration is a governance fact, not a calculation output |
| 3 | **Integration Contract §5.2.4 compatibility** | COMPATIBLE — the configured minimum is an institutionally governed Enrollment configuration fact; raw payment amount alone does not establish sufficiency; Enrollment evaluates the predicate against the Finance-supplied financial fact |
| 4 | **Business intent alignment** | ALIGNED if the configured minimum is set to the unit value or lower |
| 5 | **Edge case: 0 DA contribution** | HANDLED if configured minimum > 0 |
| 6 | **Edge case: Below configured minimum** | HANDLED — FALSE → no entitlement |
| 7 | **Configuration source** | Requires a new governance concept: "Institutionally configured minimum for partial entitlement creation" — analogous to PC-DEC-1's institutional configuration of proportional calculation |
| 8 | **Semantic question** | Is this semantically different from Family 1, or is it Family 1 with an additional configuration dimension? |

**Relationship to PC-DEC-1:**

| Aspect | PC-DEC-1 (RATIFIED) | Family 3 (CANDIDATE) |
|--------|--------------------|--------------------|
| What is configured | Whether proportional calculation is enabled | Whether a minimum payment threshold exists for sufficiency |
| Semantic dimension | Calculation behavior | Sufficiency condition |
| Owner | Institution (policy configuration) | Institution (governance configuration) |

Family 3 is NOT equivalent to PC-DEC-1. PC-DEC-1 governs whether proportional calculation is *enabled*. Family 3 governs a *sufficiency threshold*. These are semantically distinct.

---

#### Family 4: Group-Configured Entitlement Threshold

**Definition:** Sufficiency = TRUE when Financial Contribution meets a Group-level configured threshold for entitlement creation, separate from the Group's Financial Basis amount.

**Formal predicate (illustrative):**
```
Financial Contribution >= Group Entitlement Threshold
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT for partial entitlement creation
```

| # | Criterion | Analysis |
|---|-----------|----------|
| 1 | **D-2 compatibility** | COMPATIBLE — threshold is a Group configuration fact |
| 2 | **Independence from Calculation** | INDEPENDENT — does not reference Calculation result |
| 3 | **Integration Contract §5.2.4 compatibility** | COMPATIBLE — the Group entitlement threshold is a Group-level configuration fact evaluated by Enrollment; raw payment amount alone does not establish sufficiency; Enrollment evaluates the predicate against the Finance-supplied financial fact |
| 4 | **Business intent alignment** | ALIGNED if threshold is configured appropriately |
| 5 | **Edge case: 0 DA contribution** | HANDLED if threshold > 0 |
| 6 | **Edge case: Below threshold** | HANDLED — FALSE → no entitlement |
| 7 | **Configuration source** | Extends G-DEC-4 (Group owns Amount + Unit Type + Unit Quantity) with a new field: Group Entitlement Threshold. Requires new governance for this configuration concept. |
| 8 | **Semantic question** | Does adding a Group-level threshold create semantic overloading of Group (pricing + sufficiency configuration)? |

**Configuration relationship to existing G-DEC decisions:**

| G-DEC | Current Group-owned fields | Family 3 adds |
|-------|--------------------------|---------------|
| G-DEC-1 | Unit Type | — |
| G-DEC-2 | Unit Quantity | — |
| G-DEC-4 | Amount + Unit Type + Unit Quantity | Entitlement Threshold (new) |

This requires a governance extension to G-DEC-4 or a new G-DEC decision.

---

#### Family 5: No Partial Entitlement (Model A — FULL-BASIS-SATISFIED)

**Definition:** Sufficiency = TRUE ONLY when Financial Contribution >= Financial Basis amount AND no disqualifying fact. Partial contribution always evaluates to NOT SUFFICIENT.

**Formal predicate:**
```
Financial Contribution >= Financial Basis amount
    AND no disqualifying fact (CANCELLED)
    → SUFFICIENT
```

**This is Option B from GQ-PE-1.** It is included here as a condition family for completeness.

| # | Criterion | Analysis |
|---|-----------|----------|
| 1 | **D-2 compatibility** | FULLY COMPATIBLE — Model A is classified as SEMANTICALLY COHERENT by the Semantic Review |
| 2 | **Independence from Calculation** | FULLY INDEPENDENT — sufficiency evaluates monetary completeness only |
| 3 | **Integration Contract §5.2.4 compatibility** | FULLY COMPATIBLE — the full-basis comparison (Contribution >= Basis Amount) is an Enrollment-governed monetary qualification predicate; raw payment amount alone does not establish sufficiency; Enrollment evaluates the predicate against the Finance-supplied financial fact |
| 4 | **Business intent alignment** | NOT ALIGNED — 1000 DA < 1750 DA → NOT SUFFICIENT → 0 lessons (business intent not served) |
| 5 | **Edge case: 0 DA contribution** | HANDLED — 0 < 1750 → FALSE |
| 6 | **Edge case: Below threshold** | HANDLED — all partial payments are NOT SUFFICIENT |
| 7 | **Configuration source** | Uses existing Financial Basis amount (G-DEC-4) |
| 8 | **Semantic question** | None — this is the already-validated coherent model |

---

### 8.5 GQ-PE-2 Candidate Summary

| Family | Condition | D-2 Compatible | Business Intent Served | Complexity | Decision Readiness |
|--------|-----------|---------------|----------------------|------------|-------------------|
| 1: Monetary Threshold | Contribution >= Unit Value | ✅ YES | ✅ YES | LOW | DECISION-READY |
| 2: Any Non-Zero | Contribution > 0 | ✅ YES | ⚠️ PARTIAL (0-unit edge) | MEDIUM | REQUIRES SP-DEC-7 |
| 3: Institutional Threshold | Contribution >= Configured Minimum | ✅ YES | ✅ YES | MEDIUM | REQUIRES NEW GOVERNANCE |
| 4: Group Threshold | Contribution >= Group Threshold | ✅ YES | ✅ YES | HIGH | REQUIRES G-DEC EXTENSION |
| 5: Full Basis Only | Contribution >= Basis Amount | ✅ YES | ❌ NO | NONE | DECISION-READY (Model A) |

---

## 9. Model Relationship Analysis

### 9.1 Current Model Status (from Semantic Review)

| Model | Classification | Status in SP-DEC-1 |
|-------|---------------|-------------------|
| A: FULL-BASIS-SATISFIED | SEMANTICALLY COHERENT | VALID CANDIDATE — DECISION-READY |
| B: ENTITLEMENT-CREATING-CONTRIBUTION | SEMANTICALLY CONFLICTED | EXCLUDED AS CURRENTLY DEFINED |
| C: HYBRID / GOVERNED-POLICY | NOT DECISION-READY | REQUIRES ADDITIONAL GOVERNANCE |

### 9.2 Why Model B Is Excluded

From the Semantic Review (Rev 1.0):

> "Model B: 'Contribution qualifies under entitlement policy' is either circular (semantically empty) or calculation-collapsing (violates SD-026-D-2). Cannot preserve the established separation. Formal internal contradiction in Sufficiency-Positive / Calculation-Zero case."

The conflict: If "qualifies under entitlement policy" means "calculation produced N > 0," it collapses Calculation into Sufficiency (violates D-2). If it means something else, the condition is semantically empty without further definition.

### 9.3 Why Model C Is Not Decision-Ready

From the Semantic Review (Rev 1.0):

> "Model C: Full-basis case is coherent (identical to Model A). Configured/proportional case inherits Model B's semantic conflict. Requires additional governance: case selection rule, independent configured-case sufficiency condition, case relationship rules."

### 9.4 Candidate Semantic Structure (HYPOTHESIS ONLY)

**Status: CANDIDATE SEMANTIC HYPOTHESIS — NOT SELECTED, NOT GOVERNED**

The following is ONE possible semantic structure that would achieve the business intent while preserving D-2. It is presented for evaluation, not adoption.

```
Sufficiency Predicate (partial entitlement path):

    Financial Contribution allocated to Financial Basis
        AND Financial Contribution >= [Independently Governed Threshold]
            AND no disqualifying fact (CANCELLED)
                → SUFFICIENT for partial entitlement creation

    Calculation (where institutionally enabled per PC-DEC-1):
        Applied AFTER Sufficiency = TRUE
        Produces N complete units + monetary remainder (PC-DEC-3)
        Entitlement Quantity = N units

Sufficiency Predicate (full basis path):

    Financial Contribution >= Financial Basis amount
        AND no disqualifying fact (CANCELLED)
            → SUFFICIENT for full entitlement creation
```

**Semantic sequence (partial path):**

```
Step 1: Finance records contribution (monetary truth)
Step 2: Finance allocates contribution to Financial Basis (D-3)
Step 3: Enrollment evaluates: Contribution >= Threshold? (Sufficiency)
Step 4a: If FALSE → NOT SUFFICIENT → no entitlement creation
Step 4b: If TRUE → SUFFICIENT → proceed to Calculation
Step 5: Calculation: floor(Contribution / Unit Value) = N units + remainder
Step 6: Entitlement Creation: N units created as usable entitlement
Step 7: Outstanding = Basis Amount - Contribution (financial fact)
```

**Why this preserves D-2:**

- Step 3 (Sufficiency) evaluates a monetary condition: Contribution >= Threshold
- Step 5 (Calculation) produces the entitlement quantity
- Step 3 does NOT reference Step 5's result
- Step 3 evaluates independently of whether Calculation produces N=0 or N=4
- The threshold is a monetary gate, not a calculation output

**Critical disclaimer:**

- This hypothesis is NOT a governed model
- This hypothesis is NOT selected
- The independently governed threshold is NOT defined
- The relationship between this hypothesis and Model A or Model C is NOT established
- Whether this hypothesis is necessary is a governance question

---

## 10. Edge Case Analysis: E1–E10

Each edge case is analyzed across **9 semantic dimensions** to expose governance requirements and invariants.

### Semantic Dimensions

| Dim | Dimension | Description |
|-----|-----------|-------------|
| D1 | **Scenario** | The financial situation |
| D2 | **Contribution** | The financial contribution amount |
| D3 | **Financial Basis** | The expected amount |
| D4 | **Calculation (N units)** | Result of proportional calculation (if enabled) |
| D5 | **Monetary Remainder** | Residual amount after floor (PC-DEC-3) |
| D6 | **Sufficiency** | Result under each candidate family |
| D7 | **Entitlement Creation** | Whether entitlement is created and quantity |
| D8 | **Outstanding/Debt** | Remaining financial obligation |
| D9 | **Governance Gap / Invariant** | What this edge case exposes |

---

### E1: Contribution Exactly at Unit Value

| Dim | Value |
|-----|-------|
| D1 Scenario | Student pays exactly one unit value |
| D2 Contribution | 218.75 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | floor(218.75 / 218.75) = 1 unit |
| D5 Remainder | 0.00 DA |
| D6 Sufficiency | Family 1: TRUE (218.75 >= 218.75); Family 2: TRUE (> 0); Family 3: Depends on config; Family 4: Depends on config; Family 5: FALSE (218.75 < 1750) |
| D7 Entitlement | Family 1-4: 1 usable lesson; Family 5: 0 lessons |
| D8 Outstanding | 1750 - 218.75 = 1531.25 DA |
| D9 Governance Gap | **Exact threshold boundary behavior.** When contribution equals the threshold exactly, is sufficiency TRUE? The predicate is >= (inclusive). PC-DEC-3 produces 1 unit + 0 remainder. No ambiguity at this boundary. **No governance gap — standard behavior.** |

---

### E2: Contribution Below Unit Value

| Dim | Value |
|-----|-------|
| D1 Scenario | Student pays less than one unit value |
| D2 Contribution | 100 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | floor(100 / 218.75) = 0 units |
| D5 Remainder | 100 DA (entire contribution becomes remainder) |
| D6 Sufficiency | Family 1: FALSE (100 < 218.75); Family 2: TRUE (> 0); Family 3: Depends on config; Family 4: Depends on config; Family 5: FALSE |
| D7 Entitlement | Family 1: 0 lessons; Family 2: 0 lessons (SUFFICIENT but Calculation = 0 — requires SP-DEC-7); Family 3-4: Depends; Family 5: 0 lessons |
| D8 Outstanding | 1650 DA |
| D9 Governance Gap | **Family 2 exposes the Sufficiency=TRUE, Calculation=0 problem.** If Family 2 is adopted, SP-DEC-7 MUST define behavior: is the contribution retained as a financial fact with no entitlement? Is the contribution treated as a prepayment? **SP-DEC-7 dependency created by Family 2.** |

---

### E3: Zero Contribution

| Dim | Value |
|-----|-------|
| D1 Scenario | No payment made |
| D2 Contribution | 0 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | 0 units |
| D5 Remainder | 0 DA |
| D6 Sufficiency | All families: FALSE (0 < any threshold) |
| D7 Entitlement | 0 lessons |
| D8 Outstanding | 1750 DA |
| D9 Governance Gap | **Baseline invariant.** All candidate families agree: 0 contribution = NOT SUFFICIENT. No entitlement created. No governance gap. **Validates that all families share this semantic invariant.** |

---

### E4: Accumulated Partial Payments Reach Threshold

| Dim | Value |
|-----|-------|
| D1 Scenario | Two partial payments accumulate to reach threshold |
| D2 Contribution | 500 DA + 500 DA = 1000 DA (accumulated per D-1, MP-1) |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | floor(1000 / 218.75) = 4 units |
| D5 Remainder | 125 DA |
| D6 Sufficiency | Family 1: TRUE (1000 >= 218.75); Family 2: TRUE (> 0); Family 3: Depends; Family 4: Depends; Family 5: FALSE (1000 < 1750) |
| D7 Entitlement | Family 1-4: 4 usable lessons; Family 5: 0 lessons |
| D8 Outstanding | 750 DA |
| D9 Governance Gap | **Accumulation semantics (D-1, MP-1) are already governed.** Enrollment evaluates accumulated contribution, not individual payments. **Governance gap: When does sufficiency re-evaluate? After each payment? Only when accumulation changes? This affects entitlement lifecycle (GQ-PE-6).** |

---

### E5: Contribution Exceeds Financial Basis (Overpayment)

| Dim | Value |
|-----|-------|
| D1 Scenario | Student pays more than the basis |
| D2 Contribution | 2000 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | **Uncapped:** floor(2000 / 218.75) = 9 units + 31.25 DA remainder. **Capped at Unit Quantity 8:** 8 units + 250 DA residual. Cap behavior is **UNGOVERNED** — do not adopt either. |
| D5 Remainder | **Uncapped:** 2000 − (9 × 218.75) = 31.25 DA. **Capped:** 2000 − (8 × 218.75) = 250 DA. |
| D6 Sufficiency | All families: TRUE (2000 >= any threshold) |
| D7 Entitlement | **Uncapped:** 9 lessons. **Capped:** 8 lessons. Cap behavior is **UNGOVERNED** — entitlement quantity is not determinable without governance decision. |
| D8 Outstanding | 0 DA (overpayment exists; overpayment treatment is un governed) |
| D9 Governance Gap | **Two un governed questions exposed:** (1) Is entitlement capped at Group's Unit Quantity (8), or is uncapped calculation permitted? This is a governance question — neither value is correct by default. (2) What happens to the overpayment amount (250 DA if capped, 31.25 DA if uncapped)? Is it a credit? A refund? An additional entitlement? **Neither cap behavior is selected by this preparation. Both remain open.** |

---

### E6: CANCELLED Financial Basis with Existing Contribution

| Dim | Value |
|-----|-------|
| D1 Scenario | Student paid 1000 DA, then basis is CANCELLED |
| D2 Contribution | 1000 DA (accumulated) |
| D3 Financial Basis | 1750 DA (CANCELLED) |
| D4 Calculation (N) | 4 units (calculated before cancellation) |
| D5 Remainder | 125 DA |
| D6 Sufficiency | All families: FALSE (D-4 disqualifying fact — CANCELLED) |
| D7 Entitlement | 0 lessons (D-4 disqualifies) |
| D8 Outstanding | Irrelevant (basis cancelled) |
| D9 Governance Gap | **D-4 (RATIFIED) is the governing invariant.** CANCELLED = disqualifying fact. All families agree. **Governance gap: What happens to previously created entitlement if basis is cancelled AFTER entitlement was created (Scenario S-11)? Is entitlement revoked? This is lifecycle governance, not sufficiency governance.** |

---

### E7: Partial Payment with Proportional Calculation DISABLED

| Dim | Value |
|-----|-------|
| D1 Scenario | Institution has NOT enabled proportional calculation (PC-DEC-1 = disabled) |
| D2 Contribution | 1000 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | 0 units (no calculation — not enabled) |
| D5 Remainder | 1000 DA (entire contribution) |
| D6 Sufficiency | Family 1: Depends on whether threshold applies without calculation; Family 2: TRUE (> 0); Family 3: Depends; Family 4: Depends; Family 5: FALSE |
| D7 Entitlement | 0 lessons (no calculation → no units to create) |
| D8 Outstanding | 750 DA |
| D9 Governance Gap | **Critical edge case.** If proportional calculation is disabled, there is NO calculation to produce N units. Even if Sufficiency = TRUE (Family 2), there are 0 units. **This exposes: Can Sufficiency be TRUE without any path to entitlement creation? If so, what is the semantic meaning of "sufficient" when no entitlement can be produced?** Family 1 may also be affected: the unit value (218.75 DA) is derived from the Group's Amount/Unit Quantity, but if calculation is disabled, is the unit value still a meaningful threshold? |

---

### E8: Multiple Financial Bases, Partial Contribution to One

| Dim | Value |
|-----|-------|
| D1 Scenario | Student enrolled in 2 subjects (3500 DA total); pays 1000 DA allocated to one subject |
| D2 Contribution | 1000 DA (allocated to Basis 1 per D-3) |
| D3 Financial Basis | 1750 DA (Basis 1); 1750 DA (Basis 2) |
| D4 Calculation (N) | Basis 1: floor(1000 / 218.75) = 4 units; Basis 2: 0 units |
| D5 Remainder | Basis 1: 125 DA; Basis 2: 0 DA |
| D6 Sufficiency | Basis 1: Family 1 TRUE / Family 5 FALSE; Basis 2: All families FALSE |
| D7 Entitlement | Basis 1: 4 lessons (if Family 1-4); Basis 2: 0 lessons |
| D8 Outstanding | Basis 1: 750 DA; Basis 2: 1750 DA |
| D9 Governance Gap | **D-3 (Allocation-Driven) governs which basis receives the contribution.** Finance allocation is monetary truth. **Governance gap: The qualification condition (GQ-PE-2) evaluates per-Financial-Basis, not per-student aggregate. This is consistent with D-3 but must be explicitly stated in the sufficiency predicate definition.** |

---

### E9: Contribution Exactly at Full Basis Amount

| Dim | Value |
|-----|-------|
| D1 Scenario | Student pays exactly the full basis amount |
| D2 Contribution | 1750 DA |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | floor(1750 / 218.75) = 8 units |
| D5 Remainder | 0 DA |
| D6 Sufficiency | All families: TRUE (1750 >= any threshold) |
| D7 Entitlement | 8 usable lessons |
| D8 Outstanding | 0 DA |
| D9 Governance Gap | **Boundary case: full basis satisfaction.** All families agree: SUFFICIENT. This is the standard case (S-1/S-2). **No governance gap — but confirms that all candidate families produce the same result for the full-basis case.** The families only diverge for partial contributions. |

---

### E10: Entitlement Consumed Before Subsequent Payment

| Dim | Value |
|-----|-------|
| D1 Scenario | Student pays 1000 DA → 4 lessons created → consumes 2 lessons → pays 750 DA to complete basis |
| D2 Contribution | Phase 1: 1000 DA; Phase 2: +750 DA = 1750 DA accumulated |
| D3 Financial Basis | 1750 DA |
| D4 Calculation (N) | Phase 1: 4 units; Phase 2: recalculated to 8 units |
| D5 Remainder | Phase 1: 125 DA; Phase 2: 0 DA |
| D6 Sufficiency | Phase 1: Family 1 TRUE / Family 5 FALSE; Phase 2: All families TRUE |
| D7 Entitlement | Phase 1: 4 lessons; Phase 2: updated to 8 lessons (GQ-PE-6 governs update vs. new creation) |
| D8 Outstanding | Phase 1: 750 DA; Phase 2: 0 DA |
| D9 Governance Gap | **Entitlement update semantics (GQ-PE-6).** When the basis is completed: (a) Do the original 4 units remain + 4 new added? (b) Are original 4 replaced by 8? (c) Is a new 8-unit entitlement created alongside? **This edge case requires GQ-PE-6 resolution.** Also: does consumed entitlement (2 of 4) affect the recalculation? Is consumption an irreversible fact? |

---

### Edge Case Summary

| Edge Case | Key Governance Exposure | Required Resolution |
|-----------|------------------------|-------------------|
| E1 | Exact threshold boundary — standard behavior | None (standard semantics) |
| E2 | Sufficiency=TRUE + Calculation=0 (Family 2 only) | SP-DEC-7 |
| E3 | Baseline invariant — all families agree | None |
| E4 | Accumulation timing and sufficiency re-evaluation | GQ-PE-6 lifecycle interaction |
| E5 | Overpayment behavior | New governance (credit/refund/excess entitlement) |
| E6 | Post-creation cancellation | Entitlement lifecycle governance (not sufficiency) |
| E7 | Calculation disabled + partial contribution | Sufficiency without calculation path — semantic coherence |
| E8 | Per-basis evaluation (D-3 allocation) | Explicit per-basis predicate scoping |
| E9 | Full basis — all families agree | None (confirms coherence) |
| E10 | Entitlement update on basis completion | GQ-PE-6 |

---

## 11. Dependency Map

```
GQ-PE-1 (Should partial contribution create entitlement?)
    │
    ├── IF YES → GQ-PE-2 (What qualification condition?)
    │               │
    │               ├── Family 1 (Monetary Threshold)
    │               │     └── Requires: Unit value governance (G-DEC-4 derives it)
    │               │
    │               ├── Family 2 (Any Non-Zero)
    │               │     └── Requires: SP-DEC-7 (Sufficiency=TRUE, Calculation=0 behavior)
    │               │
    │               ├── Family 3 (Institutional Threshold)
    │               │     └── Requires: New governance for configured minimum
    │               │
    │               └── Family 4 (Group Threshold)
    │                     └── Requires: G-DEC extension (new Group field)
    │
    ├── GQ-PE-3 (Same or different sufficiency for partial vs full?)
    │     └── Depends on: GQ-PE-1 = YES
    │
    ├── GQ-PE-4 (Does monetary remainder affect usability?)
    │     └── Depends on: GQ-PE-1 = YES, PC-DEC-3 (RATIFIED)
    │
    ├── GQ-PE-5 (Outstanding vs entitlement usability vs attendance authorization)
    │     └── Depends on: GQ-PE-1 = YES, SD-028 (CONFIRMED)
    │
    ├── GQ-PE-6 (Entitlement update vs new creation on subsequent payment)
    │     └── Depends on: GQ-PE-1 = YES, MP-1 (RATIFIED)
    │
    ├── GQ-PE-7 (How does 1750 DA ↔ 8 lessons become a governed rule?)
    │     └── Depends on: G-DEC-1..5 (RATIFIED), ADR-047 (RATIFIED)
    │
    └── GQ-PE-8 (Impact on Entitlement Balance C-8)
          └── Depends on: GQ-PE-1 = YES
```

---

## 12. Attendance-on-Debt Preservation

### 12.1 SD-028 Semantic Dimensions (from Rev 1.1)

| Dim | Dimension | Status |
|-----|-----------|--------|
| AD-1 | Outstanding does NOT block attendance RECORDING | GOVERNED (SD-028) |
| AD-2 | Outstanding does NOT affect attendance CONSUMPTION of entitlement | IMPLICITLY GOVERNED (SD-028) |
| AD-3 | Outstanding effect on attendance AUTHORIZATION | **NOT GOVERNED** |
| AD-4 | Outstanding financial CONSEQUENCE of attendance | **NOT GOVERNED** |

### 12.2 Impact of GQ-PE-1 Decision on Attendance

| GQ-PE-1 Decision | Attendance Impact |
|-----------------|-------------------|
| YES → Path A (entitlement-backed) | Student has entitlement (created from partial contribution) + outstanding debt. Entitlement is consumed per SD-015. Outstanding is unaffected by attendance. AD-1 preserved. AD-3 and AD-4 remain NOT GOVERNED. |
| YES → Path B (entitlement-absent) | NOT APPLICABLE — if GQ-PE-1 = YES, entitlement exists |
| NO → Path B only | Student has NO entitlement + outstanding debt. Attendance authorization (AD-3) is NOT GOVERNED. Financial consequence (AD-4) is NOT GOVERNED. SD-028's scope (AD-1, AD-2) is preserved but does not cover this case. |

**This preparation does NOT resolve AD-3 or AD-4.** Those remain governance gaps regardless of the GQ-PE-1 decision.

---

## 13. Integration Contract Preservation

### 13.1 §5.2.4 Preservation Check

**§5.2.4 exact language (from Integration Contract):**

> "These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition. The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone."

**§5.2.4 Board Decision language:**

> "This financial fact is a necessary input, not an automatic trigger."

**Critical distinction applied to §5.2.4 analysis:**

§5.2.4 prohibits inferring sufficiency from **raw payment amount alone** — i.e., the system must not treat the mere existence or value of a payment as automatically establishing sufficiency. This is distinct from an **Enrollment-governed monetary qualification predicate** — a governed rule where Enrollment evaluates whether the allocated financial contribution meets an independently defined threshold. The former is a Finance-to-entitlement shortcut; the latter is an Enrollment-owned sufficiency evaluation applied to Finance-supplied financial facts.

| Candidate Family | §5.2.4 Compatible? | Analysis |
|-----------------|--------------------|----------|
| Family 1 | ✅ YES | The threshold (e.g., unit value = 218.75 DA) is an Enrollment-governed monetary qualification predicate. The raw payment amount (1000 DA) does NOT automatically establish sufficiency. Sufficiency = TRUE only when Enrollment evaluates Contribution >= Threshold via the governed predicate. Finance supplies the financial fact; Enrollment applies the predicate. |
| Family 2 | ✅ YES | The condition (Contribution > 0) is an Enrollment-governed monetary qualification predicate. It does NOT establish sufficiency from raw payment amount alone — it establishes sufficiency from the governed condition that a non-zero contribution exists, evaluated by Enrollment. Finance supplies the fact; Enrollment applies the predicate. |
| Family 3 | ✅ YES | The configured minimum is an institutionally governed Enrollment configuration fact. The raw payment amount does NOT automatically establish sufficiency. Sufficiency = TRUE only when Enrollment evaluates Contribution >= Configured Minimum via the governed predicate. |
| Family 4 | ✅ YES | The Group entitlement threshold is a Group-level configuration fact evaluated by Enrollment. The raw payment amount does NOT automatically establish sufficiency. Sufficiency = TRUE only when Enrollment evaluates Contribution >= Group Threshold via the governed predicate. |
| Family 5 | ✅ YES | The full-basis comparison (Contribution >= Basis Amount) is an Enrollment-governed monetary qualification predicate. The raw payment amount does NOT automatically establish sufficiency. Sufficiency = TRUE only when Enrollment evaluates Contribution >= Basis Amount via the governed predicate. |

**All five families are compatible with §5.2.4** because each defines an Enrollment-governed monetary qualification predicate — a governed rule applied by Enrollment to Finance-supplied financial facts. None of the families establish sufficiency from raw payment amount, payment existence, or invoice state alone.

### 13.2 §16 #3 Resolution Check

| GQ-PE-1 Decision | §16 #3 Status |
|-----------------|---------------|
| Option A (YES) | RESOLVED when GQ-PE-2 selects a specific condition family |
| Option B (NO) | RESOLVED — Model A (FULL-BASIS-SATISFIED) is the sufficiency condition |
| Option C (NEW) | REMAINS OPEN — new governance track required |

---

## 14. Decision Table Format

The following table format is provided for the Project Owner's decision. **The table is NOT filled. No decision is made.**

### 14.1 GQ-PE-1 Decision

| Field | Value |
|-------|-------|
| **Decision ID** | GQ-PE-1 |
| **Question** | Should a qualifying partial financial contribution create usable Lesson Entitlement? |
| **Options** | A: YES (Partial Entitlement Creation) · B: NO (Full Basis Only — Model A) · C: NEW GOVERNANCE SEMANTICS |
| **Selected Option** | **[ NOT DECIDED ]** |
| **Date** | **[ NOT DECIDED ]** |
| **Authority** | Project Owner — Operative Architecture Authority |
| **Preceded By** | D-1..D-4, MP-1 (DECIDED), SP-DEC-1 (BLOCKED) |
| **Blocks** | GQ-PE-2 (if YES), SP-DEC-1 resolution |

### 14.2 GQ-PE-2 Decision (if GQ-PE-1 = YES)

| Field | Value |
|-------|-------|
| **Decision ID** | GQ-PE-2 |
| **Question** | What independently governed qualification condition makes the partial contribution eligible for entitlement creation? |
| **Options** | 1: Independent Monetary Threshold · 2: Any Non-Zero Contribution · 3: Institutionally Configured Threshold · 4: Group-Configured Entitlement Threshold |
| **Selected Option** | **[ NOT DECIDED — REQUIRES GQ-PE-1 = YES ]** |
| **Date** | **[ NOT DECIDED ]** |
| **Authority** | Project Owner — Operative Architecture Authority |
| **Preceded By** | GQ-PE-1 = YES |
| **Blocks** | SP-DEC-1, SP-DEC-6, SP-DEC-7, Implementation Authorization |

### 14.3 Combined Decision Record

| Decision | Option | Status | Date |
|----------|--------|--------|------|
| GQ-PE-1 | **[ NOT DECIDED ]** | BLOCKED | — |
| GQ-PE-2 | **[ NOT DECIDED ]** | BLOCKED (requires GQ-PE-1 = YES) | — |

---

## 15. Non-Scope

This document does NOT decide or govern:

| Non-Scope Item | Status | Reason |
|----------------|--------|--------|
| GQ-PE-1 selection | NOT DECIDED | Requires Project Owner decision |
| GQ-PE-2 selection | NOT DECIDED | Requires Project Owner decision |
| SP-DEC-1 (Sufficiency Predicate model) | BLOCKED | Awaits GQ-PE-1/2 resolution |
| SP-DEC-6 (Calculation > 0, Sufficiency = FALSE behavior) | NOT DECIDED | Depends on GQ-PE-1 |
| SP-DEC-7 (Sufficiency = TRUE, Calculation = 0 behavior) | NOT DECIDED | Depends on GQ-PE-2 selection |
| GQ-PE-3 through GQ-PE-10 | NOT DECIDED | Follow-on governance questions |
| Sufficiency Model selection (A, B, C, or new) | NOT DECIDED | Depends on GQ-PE-1/2 |
| Implementation | NOT AUTHORIZED | Separate governance gate |
| Storage schema, API, UI | NOT IN SCOPE | Technical design |
| Entitlement lifecycle (expiration, carry-over) | OUT OF SCOPE | Future governance |
| Attendance authorization (AD-3, AD-4) | OUT OF SCOPE | Separate governance gap |
| Overpayment behavior (E5) | NOT DECIDED | Future governance |
| Entitlement update vs. new creation (E10, GQ-PE-6) | NOT DECIDED | Follow-on question |

---

## 16. Document Status

| Field | Value |
|-------|-------|
| **Document Type** | Governance Decision Preparation |
| **Status** | PRE-DECISION — REQUIRES PROJECT OWNER DECISION |
| **Prepared By** | Governance Decision Preparation Agent |
| **Decision Authority** | Project Owner — Operative Architecture Authority |
| **Implementation Authorization** | NOT AUTHORIZED |
| **Replaces** | None — this is a new document |
| **Supersedes** | None |
| **Modified Governance** | NONE — all existing decisions verified unchanged |
| **Created** | 2026-09-25 |

### 16.1 Preservation Verification

| Governance Element | Status | Verification |
|-------------------|--------|--------------|
| G-DEC-1..5 (RATIFIED) | ✅ UNCHANGED | No decision modifies Genericity decisions |
| PC-DEC-1..4 (RATIFIED) | ✅ UNCHANGED | No decision modifies Proportional Calculation decisions |
| PP-DEC-1..3 (RATIFIED) | ✅ UNCHANGED | No decision modifies Partial Payment decisions |
| SD-026-D-1..D-4, MP-1 (DECIDED) | ✅ UNCHANGED | No decision modifies SD-026-D decisions |
| Decision 0 = PATH B (SELECTED) | ✅ UNCHANGED | PATH B governance preconditions preserved |
| ADR-046 (RATIFIED) | ✅ UNCHANGED | Enrollment ownership preserved |
| ADR-047 / SD-026-A/B/C (RATIFIED) | ✅ UNCHANGED | Mapping decisions preserved |
| Integration Contract §5.2.4 (APPROVED) | ✅ PRESERVED | All candidate families define Enrollment-governed monetary qualification predicates; none establish sufficiency from raw payment amount, payment existence, or invoice state alone |
| Integration Contract §16 #3 (APPROVED) | ✅ PRESERVED | Remains OPEN until GQ-PE-1/2 resolved |
| SD-028 (CONFIRMED) | ✅ PRESERVED | Attendance-on-debt semantics unchanged |
| I-004 Business Semantics Rev 1.1 | ✅ PRESERVED | This document references, does not modify |
| I-004 Semantic Review Rev 1.0 | ✅ PRESERVED | Model status findings referenced, not altered |
| I-004 Sufficiency Governance Proposal Rev 1.1 | ✅ PRESERVED | Models A/B/C status referenced, not altered |
| I-004 SP-DEC-1 Preparation Rev 1.1 | ✅ PRESERVED | Option A/B definitions referenced, not altered |

### 16.2 Traceability

| This Document References | Relationship |
|--------------------------|-------------|
| I-004 Business Semantics Rev 1.1 | Primary source — GQ-PE-1/2 definitions, scenario matrix, edge cases |
| I-004 SD-026-D Decision Record Rev 1.1 | D-1..D-4, MP-1 exact governance language |
| I-004 Sufficiency Governance Proposal Rev 1.1 | Models A/B/C definitions, prohibited patterns |
| I-004 Semantic Review Rev 1.0 | Model status classifications, compatibility matrix |
| I-004 SP-DEC-1 Preparation Rev 1.1 | Option A/B definitions, decision consequences |
| Integration Contract Decision Proposal | §5.2.4, §16 #3 exact positions |
| STUDY_DUES_BUSINESS_TRUTH.md | SD-001, SD-002, SD-012, SD-028 business rules |
| ADR-046 | Enrollment ownership boundary |
| ADR-047 | SD-026-A/B/C mapping decisions |

---

## End of Document

**Status: PRE-DECISION — REQUIRES PROJECT OWNER DECISION**

**No governance decision has been made. No implementation has been authorized.**
