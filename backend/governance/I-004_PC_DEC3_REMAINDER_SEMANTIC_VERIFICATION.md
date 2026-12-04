# I-004 — PC-DEC-3 Remainder Semantic Verification

**Document Type:** Governance Verification
**Status:** **`GOVERNANCE VERIFICATION — NO NEW DECISION`**
**Revision:** 1.0
**Decision Authority:** N/A — This is a verification, not a decision
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** **NOT AUTHORIZED**
**Technical Design Authorization:** **NOT AUTHORIZED**
**Created:** 2026-10-08
**Subject:** Verification of whether PC-DEC-3 — FLOOR-WITH-MONETARY-REMAINDER defines a monetary remainder as necessarily smaller than one Unit Value, or whether that condition remains `OPEN — NOT GOVERNED`

---

## 1. Status Declaration

### 1.1 Status

> ### **`GOVERNANCE VERIFICATION — NO NEW DECISION`**

### 1.2 What This Artifact Does

| # | Does |
|---|---|
| 1 | Reads the authoritative sources **read-only** |
| 2 | Verifies whether a condition is **already governed** |
| 3 | Reports **exact quotations** with section references |
| 4 | Separates **mathematical facts** from **source-established rules** from **unresolved semantics** |

### 1.3 What This Artifact Does NOT Do

| # | Does NOT |
|---|---|
| 1 | modify any file |
| 2 | amend or reinterpret PC-DEC-3 |
| 3 | create or ratify a new decision |
| 4 | select, rank, or recommend a Quantity Basis option |
| 5 | decide UPDATE, NEW, or REPLACE |
| 6 | decide GQ-PE-8 |
| 7 | decide remainder ownership, storage, transfer, expiration, or conversion timing |
| 8 | authorize Technical Design |
| 9 | authorize implementation |

### 1.4 Gap Discipline

> **Where the corpus does not establish a semantic fact, this verification writes:**
>
> ### `OPEN — NOT GOVERNED`
>
> **No gap is filled by inference.**

### 1.5 Reconciliation Discipline

> **Where sources conflict, this report records the conflict and does NOT reconcile it. No rule is invented.**

---

## 2. Scope of This Verification

### 2.1 The Question Verified

> ### **Does the ratified decision PC-DEC-3 define a monetary remainder as necessarily smaller than one Unit Value — or does that condition remain `OPEN — NOT GOVERNED`?**

### 2.2 What Is Out of Scope

Quantity Basis selection · Option A · Option B · Option C · lifecycle · balance · remainder ownership · remainder storage · remainder transfer · remainder expiration · remainder conversion timing · any implementation or Technical Design question.

### 2.3 Method

| Step | Action |
|---|---|
| 1 | Repository-wide exact search for the six mandated terms |
| 2 | Read every occurrence of `monetary remainder` in source artifacts |
| 3 | Determine the **authority class** of each statement |
| 4 | Verify the arithmetic with **exact rational arithmetic** |
| 5 | Classify the condition as governed or not governed |

---

## 3. Source Inspection — Exact Searches

### 3.1 Search Results by Term

| Term searched | Files containing it |
|---|---|
| `PC-DEC-3` | **21** files, all in `backend/governance/` |
| `FLOOR-WITH-MONETARY-REMAINDER` | **15** files, all in `backend/governance/` |
| `monetary remainder` | **17** files, all in `backend/governance/` |
| `proper remainder` | ### **1 file** — `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` (this session's own artifact) |
| `remainder <` | ### **0 files** |
| `remainder modulo` | ### **1 file** — the same artifact |
| `modulo` | **2** files — the same artifact, and `verification/BCMP-011_DISCOVERY_REPORT.md` (unrelated domain) |

> ### **Critical observation.** The terms **`proper remainder`**, **`remainder modulo`**, and the mathematical operator **`modulo`** appear in **no authoritative governance source**. They appear **only** in the Quantity Basis decision preparation artifact authored in this session.
>
> **No ratified source uses the vocabulary this question is framed in.**

### 3.2 Search for Any Source Contemplating `R ≥ UV`

| Term searched | Result |
|---|---|
| `remainder … exceed` | **No authoritative source** |
| `exceed … unit value` | **No authoritative source** |
| `multiple unit values` | **No authoritative source** |
| `more than one unit value` | **No authoritative source** |
| `remainder … greater than` | **No authoritative source** |

> ### **Every hit returned is from this session's own Quantity Basis artifact.**
>
> ### **No authoritative source contemplates a monetary remainder that equals or exceeds one Unit Value.**

### 3.3 The Primary Ratification Artifact — Absence Finding

> ### **No PC Governance Decision Record exists in the repository.**

| Search | Result |
|---|---|
| Any file named `*PC*DEC*` | ### **NONE** |
| Any file named `*PROPORTIONAL*` | ### **NONE** |
| Any file named `*PC_GOV*` | ### **NONE** |
| The only PC-specific artifact | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` |

**And that artifact expressly disclaims ratification authority.** Quoted verbatim from `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` (after §4.4):

> *"**This document is a consistency review and does not constitute the ratification authority for PC-DEC-1..4 or PP-DEC-1..3.** This document only verifies consistency of already-adopted decisions."*

Its header records:

| Field | Value |
|---|---|
| Document Type | **Governance Consistency Review** |
| Status | **GOVERNANCE CONSISTENCY REVIEW — PASS** |
| Decision Authority | **Governance Documentation** |

> ### **The primary PC ratification text is NOT present in this repository.**
>
> **PC-DEC-3's content is therefore reachable only through (a) the consistency review's restatement, and (b) restatements inside ratified I-004 decision records.**
>
> **Recorded as a provenance observation. NOT reconciled. No missing text is reconstructed.**

---

## 4. Source Quotations and Authority Classification

> **Every relevant statement is quoted exactly, with its location and its authority class.**

### 4.1 Authority Class Vocabulary

| Class | Meaning |
|---|---|
| **RATIFIED DECISION RECORD** | A decision record stating the Project Owner's decision |
| **CONSISTENCY REVIEW** | Verifies consistency; **expressly not** the ratification authority |
| **SEMANTIC CHECK** | Pre-decision analysis; does not ratify |
| **PROPOSAL** | Pre-decision proposal; "Decision Authority: N/A" |
| **HISTORICAL** | Superseded register entry |

### 4.2 Statement A — PC-DEC-3's Canonical Restatement

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §4.2 |
| **Quotation** | *"\| PC-DEC-3 \| FLOOR-WITH-MONETARY-REMAINDER \| **Fractional entitlement → complete units + monetary remainder** \| [A] RATIFIED \|"* |
| **Authority class** | ### **CONSISTENCY REVIEW** — *"does not constitute the ratification authority"* |
| **Bearing** | Describes the decision's meaning: a **fractional entitlement** is converted to complete units + remainder |

### 4.3 Statement B — The Governing Formula

| Field | Value |
|---|---|
| **Source** | `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 — *"What PC-DEC-3 Governs"* |
| **Quotation** | *"Where proportional calculation is enabled, complete units are extracted and the residue is preserved as a Monetary Remainder — no fractional entitlement."* |
| **Quotation (formula block)** | ```Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)```<br>```Monetary Remainder              = Financial Contribution − (Complete Units × Unit Value)``` |
| **Authority class** | ### **RATIFIED DECISION RECORD** — header: `Status: RATIFIED / DECIDED BY PROJECT OWNER` |
| **Bearing** | ### **The highest-authority available statement.** The formula's input is **"Financial Contribution"** — **singular** |

### 4.4 Statement C — The Concept Definition

| Field | Value |
|---|---|
| **Source** | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §4.1, concept **C-12** |
| **Quotation** | *"The **fractional monetary value** preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit."* |
| **Authority class** | ### **PROPOSAL** — header: `Status: GOVERNANCE BUSINESS SEMANTICS PROPOSAL — PRE-DECISION`; `Decision Authority: N/A — This is a proposal, not a decision` |
| **Bearing** | Characterizes the remainder as the **fractional** monetary value |

### 4.5 Statement D — The Invariant

| Field | Value |
|---|---|
| **Source** | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §5, **INV-7**; identically `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` §2 line 144 |
| **Quotation** | *"Floor with monetary remainder (**no fractional units**) \| PC-DEC-3 \| **RATIFIED**"* |
| **Authority class** | **PROPOSAL** document recording the invariant as **RATIFIED** |
| **Bearing** | The invariant concerns **entitlement units**, not the remainder's monetary range |

### 4.6 Statement E — The Remainder's Definitional Row

| Field | Value |
|---|---|
| **Source** | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §11.1 (concept-separation table) |
| **Quotation** | *"\| Calculated Monetary Remainder \| Computation output (PC-DEC-3) \| **Contribution - (N × Unit Value)** \| NO — distinct from Outstanding; **does not exist below Unit Value** \|"* |
| **Authority class** | ### **SEMANTIC CHECK** — header: `Status: GOVERNANCE SEMANTIC CHECK — PRE-DECISION`; `Decision Ratification: NOT AUTHORIZED BY THIS TASK` |
| **Bearing** | Repeats the formula; adds a **below-UV** boundary statement |

### 4.7 Statement F — The Only Explicit Definitional Paragraph

| Field | Value |
|---|---|
| **Source** | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §10, subsection *"A. Calculated Monetary Remainder (PC-DEC-3)"* |
| **Quotation** | *"PC-DEC-3 governs the output of **Calculation**: the monetary amount remaining after complete units are extracted."* |
| **Quotation (worked example)** | *"Example: Contribution = 1000 DA, Unit Value = 218.75 DA · Calculation: floor(1000 / 218.75) = 4 complete units · Calculated Monetary Remainder: 1000 − (4 × 218.75) = 1000 − 875 = **125 DA**"* |
| **Authority class** | ### **SEMANTIC CHECK** |
| **Bearing** | ### **The clearest definitional sentence in the corpus.** The remainder is *"the monetary amount remaining after complete units are extracted"* — from **one** Contribution |

### 4.8 Statement G — The Revised Statement

| Field | Value |
|---|---|
| **Source** | `I-004_GQ_PE2_DECISION_RECORD.md` (line 215) |
| **Quotation** | *"When proportional calculation is institutionally enabled (PC-DEC-1), Calculation operates as `floor(Financial Contribution / Unit Value)` → N complete units + Calculated Monetary Remainder (PC-DEC-3)."* |
| **Authority class** | ### **RATIFIED DECISION RECORD** |
| **Bearing** | Again **singular** *"Financial Contribution"* |

### 4.9 Statement H — Historical Register Entry

| Field | Value |
|---|---|
| **Source** | `I-004_GDEC_RATIFICATION_DECISION.md` §9.1 |
| **Quotation** | *"\| PC-DEC-3 \| How are fractional units handled? \| **[D] OPEN** \| G-DEC-1/2 (unit type/quantity) \|"* |
| **Authority class** | ### **HISTORICAL** — superseded in substance by the PC-DEC ratification (provenance finding **P-23**) |
| **Bearing** | Records PC-DEC-3 as **OPEN** at the time GDEC was ratified |

### 4.10 Statement I — The Remainder's Preservation

| Field | Value |
|---|---|
| **Source** | `I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md` (line 380) |
| **Quotation** | *"\| PC-DEC-3 \| Floor-with-monetary-remainder \| **Complete units only; remainder preserved** \|"* |
| **Authority class** | **SEMANTIC REVIEW** |
| **Bearing** | Confirms the operation extracts complete units only |

### 4.11 Statement J — Authority Disclaimer

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` (after §4.4) |
| **Quotation** | *"**This document is a consistency review and does not constitute the ratification authority for PC-DEC-1..4 or PP-DEC-1..3.** This document only verifies consistency of already-adopted decisions."* |
| **Authority class** | **CONSISTENCY REVIEW** |
| **Bearing** | ### **The consistency review is not the ratifying act** |

### 4.12 Statement K — Every Worked Example in the Corpus

| Field | Value |
|---|---|
| **Sources** | Family 1 §10 (E3, E4, E5, E7, E8); Business Semantics §4.1; GQ-PE1 Decision Record §9; GQ-PE2 Decision Record |
| **Examples found** | `1000 − (4 × 218.75) = 125` · `500 − (2 × 218.75) = 62.50` · `218.75 − (1 × 218.75) = 0` · `250 − 218.75 = 31.25` · `1000 − 875 = 125` |
| **Authority class** | **ILLUSTRATIVE** |
| **Bearing** | ### **Every remainder in every example is `< UV`.** The largest is **125 DA** against `UV = 218.75 DA` |

### 4.13 Authority Summary

| Class | Statements | Count |
|---|---|---|
| **RATIFIED DECISION RECORD** | B, G | **2** |
| **CONSISTENCY REVIEW** | A, J | **2** |
| **SEMANTIC CHECK** | E, F | **2** |
| **SEMANTIC REVIEW** | I | **1** |
| **PROPOSAL** | C, D | **2** |
| **HISTORICAL** | H | **1** |
| **ILLUSTRATIVE** | K | **1** |
| ### **Primary PC ratification text** | ### **ABSENT FROM REPOSITORY** | ### **0** |

---

## 5. Q1 — Explicit Rule

> ### **Does any authoritative, ratified source explicitly require `0 ≤ R < UV`?**

### 5.1 Answer

| Sub-question | Answer |
|---|---|
| Is the literal expression `0 ≤ R < UV` stated in any source? | ### **NO** |
| Is the condition stated in words anywhere? | ### **NO** — not as a constraint on `R` |
| Does any source state or imply that `R` may be `≥ UV`? | ### **NO — no source does** |
| Does the highest-authority formula **entail** `0 ≤ R < UV` for its input? | ### **YES — mathematically, and unconditionally** |

### 5.2 The Entailment — Stated Exactly

**Statement B** (RATIFIED DECISION RECORD, `I-004_GQ_PE1_DECISION_RECORD.md` §16.1) states:

```
Complete Units   =  floor(Financial Contribution / Unit Value)
Monetary Remainder  =  Financial Contribution − (Complete Units × Unit Value)
```

**For any single financial figure `c` and Unit Value `UV > 0`:**

```
R  =  c  −  floor(c / UV) × UV  =  c  mod  UV   ∈  [0, UV)
```

> ### **The formula's result is in `[0, UV)` by the definition of `floor` — necessarily, for every input, with no exception.**

### 5.3 The Two Descriptions That Corroborate

| Source | Text | What it conveys |
|---|---|---|
| **A** (consistency review) | *"**Fractional entitlement** → complete units + monetary remainder"* | The **input** is a fraction of a unit; the remainder is what remains of that fraction |
| **C** (proposal, C-12) | *"The **fractional monetary value** preserved…"* | The remainder is **fractional** — a fraction of one unit |

### 5.4 Q1 Determination

> ### **No source states the constraint literally. But the ratified formula entails it, and every independent description characterizes the remainder as fractional.**
>
> ### **Nothing in the corpus asserts or contemplates `R ≥ UV`.**

---

## 6. Q2 — Semantic Meaning

> ### **Does PC-DEC-3 define "monetary remainder" as A, B, or C?**

| Option | Meaning |
|---|---|
| **A** | Strictly the fractional residual after modulo conversion, so `R < UV` |
| **B** | Any monetary value not converted into complete units, potentially including one or more complete Unit Values |
| **C** | Not sufficiently defined to determine either interpretation |

### 6.1 Evidence for Option A

| # | Evidence | Source | Class |
|---|---|---|---|
| 1 | `Monetary Remainder = Financial Contribution − (Complete Units × Unit Value)` — entails `R ∈ [0, UV)` | GQ-PE1 §16.1 | **RATIFIED DECISION RECORD** |
| 2 | *"the monetary amount remaining after complete units are extracted"* | Family 1 §10 | SEMANTIC CHECK |
| 3 | *"The **fractional monetary value** preserved…"* | C-12 | PROPOSAL |
| 4 | *"**Fractional entitlement** → complete units + monetary remainder"* | PC_PP §4.2 | CONSISTENCY REVIEW |
| 5 | *"Complete units only; remainder preserved"* | Sufficiency Review | SEMANTIC REVIEW |
| 6 | **Every corpus example** yields `R < UV` (largest: 125 DA vs UV 218.75 DA) | Family 1; Business Semantics; GQ-PE1 | ILLUSTRATIVE |
| 7 | *"does not exist below Unit Value"* — a boundary treatment that treats the remainder as unit-scaled | Family 1 §11.1 | SEMANTIC CHECK |

### 6.2 Evidence for Option B

| # | Evidence | Source |
|---|---|---|
| — | ### **NONE FOUND** | — |

> ### **Option B has ZERO source support.**
>
> No source states that a monetary remainder may contain one or more complete Unit Values. No source defines the remainder as "any monetary value not converted into complete units". No source contemplates the case.

### 6.3 Evidence for Option C

**Option C would require the corpus to be silent on the remainder's nature.** It is not silent — it defines the remainder by a formula and repeatedly describes it as fractional.

### 6.4 Q2 Determination

> ### **Option A is the reading the sources support. Option B has no support. Option C is not the case for the single-calculation remainder.**
>
> ### **The sources do not select A or B as competing readings — B is simply unsupported.**

### 6.5 The Critical Scope Limitation

> ### **The definition is a definition of the remainder of A CALCULATION.**

| Observation | Evidence |
|---|---|
| The formula's input is **"Financial Contribution"** — singular | Statements B, G |
| The definitional sentence speaks of *"the monetary amount remaining after complete units are extracted"* — **one** extraction | Statement F |
| **No source addresses a sum of remainders from multiple extractions** | §3.1, §3.2 searches |
| The sources' multi-contribution treatment uses the **accumulated** figure as a single input (E6: `250 → 1 unit + 31.25`), so the remainder remains `< UV` | Family 1 §10 E6 |

> ### **PC-DEC-3 defines the remainder of one application of Calculation. It does not define how many applications occur, nor whether their remainders aggregate.**

---

## 7. Q3 — Mathematical Consistency

### 7.1 The Definitions Verified

| | Definition |
|---|---|
| **Option A** | `N_A = Σ floor(cᵢ / UV)` · `R_A = Σ [cᵢ − floor(cᵢ / UV) × UV]` |
| **Option B** | `N_B = floor(Σcᵢ / UV)` · `R_B = Σcᵢ − N_B × UV` |

**Unit Value:** `UV = 1750 / 8 = 218.75 DA`

### 7.2 Exact Rational Verification — `(1000, 750)`

| Quantity | Exact value | Decimal |
|---|---|---|
| `UV` | `875/4` | 218.75 |
| `N_A` | `4 + 3` = **7** | 7 |
| `R_A` | `125 + 93.75` = `875/4` | ### **218.75** |
| `N_B` | `floor(1750 / 218.75)` = **8** | 8 |
| `R_B` | `1750 − 8 × 218.75` = **0** | 0 |
| Reconciliation A | `7 × 875/4 + 875/4` = **1750** | ✅ equals `Σcᵢ` |
| Reconciliation B | `8 × 875/4 + 0` = **1750** | ✅ equals `Σcᵢ` |
| `R_A ≥ UV`? | ### **YES — exactly equal** | `R_A / UV = 1.0000` |
| `R_A − R_B` | `875/4` | **= `k · UV`** with `k = 1` |

### 7.3 Exact Rational Verification — `(1000, 1000)`

| Quantity | Exact value | Decimal |
|---|---|---|
| `UV` | `875/4` | 218.75 |
| `N_A` | `4 + 4` = **8** | 8 |
| `R_A` | `125 + 125` = **250** | ### **250.00** |
| `N_B` | `floor(2000 / 218.75)` = **9** | 9 |
| `R_B` | `2000 − 9 × 218.75` = `125/4` | **31.25** |
| Reconciliation A | `8 × 875/4 + 250` = **2000** | ✅ equals `Σcᵢ` |
| Reconciliation B | `9 × 875/4 + 125/4` = **2000** | ✅ equals `Σcᵢ` |
| `R_A ≥ UV`? | ### **YES — exceeds it** | `R_A / UV = 1.1429` |
| `R_A − R_B` | `875/4` | **= `k · UV`** with `k = 1` |

### 7.4 Q3 Determination — Mathematical Observation

> ### **Option A CAN produce `R_A ≥ UV`.**
>
> ### **Confirmed by exact rational arithmetic, in both mandated examples, and by reconciliation against `Σcᵢ` in both.**

### 7.5 Mathematical Observation Distinguished From Governed Rule

> ### **The following distinction is mandatory.**

| Statement | Kind | Status |
|---|---|---|
| `Σ[cᵢ mod UV]` may equal or exceed `UV` | ### **MATHEMATICAL FACT** | True by arithmetic — no governance required |
| `N_A ≤ N_B`, and `N_B − N_A = floor(Σrᵢ / UV)` | ### **MATHEMATICAL FACT** | True by arithmetic |
| `N · UV + R = Σcᵢ` for both options | ### **MATHEMATICAL FACT** | True by arithmetic |
| "Option A's `R_A` is a permitted monetary remainder" | ### **GOVERNANCE QUESTION** | ### **NOT ESTABLISHED** |
| "A remainder `≥ UV` is permissible" | ### **GOVERNANCE QUESTION** | ### **NOT ESTABLISHED** |
| "PC-DEC-3 governs the sum of remainders" | ### **GOVERNANCE QUESTION** | ### **NOT ESTABLISHED** |

> ### **The arithmetic shows what Option A computes. It does not show that what it computes is governed.**

### 7.6 The Structural Consequence — Recorded, Not Resolved

Because PC-DEC-3's remainder is `< UV` **per calculation**, a figure equal to `Σ rᵢ` is:

| Description | Status |
|---|---|
| A **sum of `n` Monetary Remainders** | **Correct description** |
| Itself **a Monetary Remainder** | ### **NOT ESTABLISHED** — it lies outside the `[0, UV)` range the formula produces |

> ### **Whether a sum of Monetary Remainders is itself a governed concept is `OPEN — NOT GOVERNED`.**

---

## 8. Q4 — Existing Governance

> ### **Is the question already answered by a ratified decision, remains open, or requires a separate governance decision?**

### 8.1 Two Distinct Questions Must Be Separated

| # | Question | Determination |
|---|---|---|
| **Q4-a** | **Is the remainder of a calculation necessarily `< UV`?** | ### **GOVERNED — YES** |
| **Q4-b** | **May remainders from multiple calculations aggregate, and is such an aggregate governed?** | ### **NOT GOVERNED — SEPARATE DECISION REQUIRED** |

### 8.2 Q4-a — Governing Basis

| Supporting source | Class | Text |
|---|---|---|
| `I-004_GQ_PE1_DECISION_RECORD.md` **§16.1** | ### **RATIFIED DECISION RECORD** | `Monetary Remainder = Financial Contribution − (Complete Units × Unit Value)` |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` **§4.2** | CONSISTENCY REVIEW | *"Fractional entitlement → complete units + monetary remainder"* |
| `I-004_PARTIAL_ENTITLEMENT…_GOVERNANCE.md` **§4.1 C-12** | PROPOSAL | *"the **fractional monetary value** preserved…"* |

> **The formula entails `R ∈ [0, UV)` for every input. No source contradicts it. No source contemplates `R ≥ UV`.**

### 8.3 Q4-b — Basis for Non-Governance

| # | Ground |
|---|---|
| 1 | **No source addresses a sum of remainders** (§3.1, §3.2) |
| 2 | The formula's input is **singular** (Statements B, G) |
| 3 | Every corpus example uses **one** calculation input — a single contribution or a single accumulated figure |
| 4 | The only artifact that raises the question is **this session's own** Quantity Basis preparation |
| 5 | **No PC ratification text exists in the repository** (§3.3) that could settle it |
| 6 | The vocabulary of the question (*"proper remainder"*, *"modulo"*) appears in **no** source |

### 8.4 Q4 Determination

> ### **Q4-a is answered by a ratified decision record's formula, read with the corroborating descriptions.**
>
> ### **Q4-b is `NOT GOVERNED` and requires a separate governance decision.**

### 8.5 Authority Anomalies — Recorded, Not Reconciled

| # | Anomaly | Classification |
|---|---|---|
| 1 | **No PC Governance Decision Record exists in the repository** | **PROVENANCE OBSERVATION** |
| 2 | The consistency review presents PC-DEC-3 as `[A] RATIFIED` while expressly disclaiming ratification authority | **AUTHORITY ANOMALY** — it verifies; it does not ratify |
| 3 | `I-004_GDEC_RATIFICATION_DECISION.md` §9.1 records PC-DEC-3 as `[D] OPEN` | ### **HISTORICAL** — superseded in substance (**P-23**) |
| 4 | The definitional statements using *"fractional"* sit in **proposal** and **semantic check** documents, not in a ratification text | **AUTHORITY OBSERVATION** |

> **Per §1.5, these are recorded and NOT reconciled. No missing ratification text is reconstructed. No rule is invented.**

### 8.6 No Source Conflict on the Substance

> **No conflict was found on the substantive meaning of a monetary remainder.**
>
> **The anomalies recorded in §8.5 concern the *provenance and authority* of the statements, not their *content*.**
>
> **No reconciliation is performed.**

---

## 9. Q5 — Decision Impact

> ### **What does this finding mean for the pending Quantity Basis decision?**

### 9.1 What the Finding Does NOT Do

> ### **It does NOT select Option A, Option B, or Option C.**

| Not done |
|---|
| No option is selected |
| No option is ranked |
| No option is recommended |
| No option is described as preferable |

### 9.2 What the Finding Establishes

| # | Finding |
|---|---|
| 1 | **PC-DEC-3 governs the remainder of a calculation as `< UV`** — by the ratified formula, which entails it |
| 2 | **PC-DEC-3 does not govern how many calculations occur** |
| 3 | **PC-DEC-3 does not govern whether remainders from multiple calculations aggregate** |
| 4 | **Under Option A, `R_A` is a sum of Monetary Remainders** — a figure the corpus does not name or govern |
| 5 | **Under Option B, `R_B` is the remainder of a single calculation over the accumulated figure** — squarely within the formula's range |
| 6 | **Both options conserve `Σcᵢ`** — this is arithmetic, not governance |

### 9.3 The Governance Question the Finding Exposes

> ### **Is a sum of Monetary Remainders a governed concept — and if so, under what rule?**

| Field | Value |
|---|---|
| **Status** | ### `OPEN — NOT GOVERNED` |
| **Why it matters to the Quantity Basis decision** | Option A would produce such a figure whenever `k ≥ 1` |
| **Does it select an option?** | ### **NO** |
| **Does it constrain an option?** | It records that Option A's remainder falls **outside** the range the ratified formula produces, and that no source names the aggregate |

> ### **This is recorded as a governance question for the Project Owner. It is not resolved here, and it does not indicate which option should be chosen.**

### 9.4 Correction to a Prior Characterization — Disclosed

> ### **This verification supersedes a characterization in `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` Revision 1.1.**

| Field | Value |
|---|---|
| **Rev 1.1 §14.4a states** | *"Whether PC-DEC-3's 'monetary remainder' is required to be a proper remainder (`R < UV`) is `OPEN — NOT GOVERNED`."* |
| **This verification finds** | ### **That condition IS governed — per calculation — by the ratified formula in `I-004_GQ_PE1_DECISION_RECORD.md` §16.1** |
| **The correct open question** | ### **Whether a SUM of Monetary Remainders is governed — not whether the remainder's range is governed** |
| **Action taken** | ### **NONE — the Rev 1.1 artifact is NOT modified** (read-only mandate, §1.3) |
| **Disclosure** | ### **Recorded here so the divergence is not silent** |

> **This is a correction to a characterization in this session's own prior artifact, not to any source. No source artifact was modified.**

### 9.5 Q5 Determination

> ### **The finding constrains what each calculation produces. It does not select a Quantity Basis.**
>
> ### **The Quantity Basis decision is unaffected in its status: `NOT DECIDED`.**

---

## 10. Separation of Findings by Kind

> ### **Required separation: mathematical facts · source-established rules · unresolved semantics.**

### 10.1 Mathematical Facts (true by arithmetic; no governance needed)

| # | Fact | Verified |
|---|---|---|
| 1 | `R = c − floor(c/UV)×UV ∈ [0, UV)` for a single figure `c` | ✅ by definition of `floor` |
| 2 | `Σ[cᵢ mod UV]` may equal or exceed `UV` | ✅ `(1000,750) → 218.75`; `(1000,1000) → 250` |
| 3 | `N_A ≤ N_B` and `N_B − N_A = floor(Σrᵢ / UV)` | ✅ exact-fraction verification |
| 4 | `R_A − R_B = k · UV` where `k = floor(Σrᵢ/UV)` | ✅ exact-fraction verification |
| 5 | `N_A·UV + R_A = N_B·UV + R_B = Σcᵢ` | ✅ both examples reconcile |

### 10.2 Source-Established Rules (governed)

| # | Rule | Source | Class |
|---|---|---|---|
| 1 | Calculation raises to complete units by floor and preserves the residue as a **Monetary Remainder** | `I-004_GQ_PE1_DECISION_RECORD.md` **§16.1** | ### **RATIFIED DECISION RECORD** |
| 2 | The Monetary Remainder is `Financial Contribution − (Complete Units × Unit Value)` | same | ### **RATIFIED DECISION RECORD** |
| 3 | **No fractional entitlement** is introduced | same, §16.4; INV-7 | RATIFIED / PROPOSAL-recorded |
| 4 | The remainder is a **financial residue, not an entitlement unit** | C-12 | PROPOSAL |
| 5 | Monetary Remainder **≠** Outstanding | GQ-PE1 §16.3; Family 1 §11.1 | RATIFIED RECORD / SEMANTIC CHECK |

### 10.3 Unresolved Semantics

| # | Unresolved | Status |
|---|---|---|
| 1 | Whether a **sum** of Monetary Remainders is a governed concept | ### `OPEN — NOT GOVERNED` |
| 2 | Whether a remainder `≥ UV` is permissible | ### `OPEN — NOT GOVERNED` |
| 3 | Whether PC-DEC-3 is applied once or `n` times under a Quantity Basis | ### **Quantity Basis — NOT DECIDED** |
| 4 | Remainder **storage** | ### `OPEN — NOT GOVERNED` |
| 5 | Remainder **ownership** | ### `OPEN — NOT GOVERNED` — C-12: *"pending ownership governance"* |
| 6 | Remainder **transfer** | ### `OPEN — NOT GOVERNED` |
| 7 | Remainder **expiration** | ### `OPEN — NOT GOVERNED` |
| 8 | Remainder **conversion timing** | ### `OPEN — NOT GOVERNED` |
| 9 | Whether the remainder affects **usability** | **GQ-PE-4 — OPEN** |
| 10 | Whether the remainder forms part of an **Outstanding** balance | **Finance-governed; not defined at this layer** |

### 10.4 The Separation in One Line

> ### **Arithmetic says what Option A computes. PC-DEC-3 says what a remainder is. Neither says whether the computed aggregate is a remainder.**

---

## 11. Conclusion

### 11.1 The Classification

> ### `EXPLICITLY GOVERNED: PROPER REMAINDER`

### 11.2 Basis for the Classification

| # | Ground |
|---|---|
| 1 | A **ratified decision record** states the governing formula: `Monetary Remainder = Financial Contribution − (Complete Units × Unit Value)` — `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 |
| 2 | The formula **entails** `R ∈ [0, UV)` for every input — `[0, UV)` is the definition of a proper remainder |
| 3 | Every independent description characterizes the remainder as **fractional** — C-12 *"fractional monetary value"*; PC_PP §4.2 *"Fractional entitlement → complete units + monetary remainder"* |
| 4 | **No source** asserts or contemplates `R ≥ UV` (§3.2) |
| 5 | Option **B** (unconverted monetary value) has **zero** source support |

### 11.3 Scope of the Conclusion — Mandatory

> ### **The conclusion is scoped PER CALCULATION.**

| Governed | Not governed |
|---|---|
| The remainder of **one** application of Calculation is `< UV` | Whether Calculation is applied once or `n` times |
| The remainder is a **fractional monetary value** | Whether remainders from multiple applications **aggregate** |
| The remainder is **not** an entitlement unit | Whether a **sum** of remainders is itself a governed concept |
| The remainder is **not** Outstanding | Remainder storage / ownership / transfer / expiration / conversion timing |

> ### **The secondary finding is `NOT GOVERNED — SEPARATE DECISION REQUIRED` for the aggregation case.**

### 11.4 What the Conclusion Does Not Do

| Not done |
|---|
| It does not select a Quantity Basis option |
| It does not decide whether Option A is permissible |
| It does not create a rule about aggregated remainders |
| It does not ratify, amend, or reinterpret PC-DEC-3 |
| It does not resolve any provenance anomaly in §8.5 |

### 11.5 Sources Cited

| # | Source | Section |
|---|---|---|
| 1 | `I-004_GQ_PE1_DECISION_RECORD.md` | **§16.1**, §16.2, §16.3, §16.4 |
| 2 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | **§4.2**, §4.4 disclaimer |
| 3 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | **§4.1 (C-12)**, §5 (INV-7) |
| 4 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | **§10 (A)**, §11.1, §10 E3–E8 |
| 5 | `I-004_GQ_PE2_DECISION_RECORD.md` | line 215 |
| 6 | `I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md` | line 380 |
| 7 | `I-004_GDEC_RATIFICATION_DECISION.md` | §9.1 |
| 8 | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` | Rev 1.1 — §8.2, §8.6, §14.4a |

---

## 12. Preservation Verification

### 12.1 Source Artifacts — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No source artifact modified | ✅ **VERIFIED** — read-only inspection throughout |
| 2 | PC-DEC-3 amended or reinterpreted | ✅ **NO** |
| 3 | New decision created or ratified | ✅ **NO** |
| 4 | `I-004_GQ_PE1_DECISION_RECORD.md` modified | ✅ **NO** |
| 5 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` modified | ✅ **NO** |
| 6 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` modified | ✅ **NO** |
| 7 | `I-004_PARTIAL_ENTITLEMENT…_GOVERNANCE.md` modified | ✅ **NO** |
| 8 | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` (Rev 1.1) modified | ✅ **NO** — §9.4 discloses the divergence instead |
| 9 | Any provenance finding P-14 … P-26 reconciled | ✅ **NONE** |
| 10 | Any conflict reconciled or rule invented | ✅ **NONE** |

### 12.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | Code modified | ✅ **NONE** |
| 2 | Schema modified | ✅ **NONE** |
| 3 | Migration modified | ✅ **NONE** |
| 4 | API modified | ✅ **NONE** |
| 5 | UI modified | ✅ **NONE** |
| 6 | Tests modified | ✅ **NONE** |
| 7 | ORM model created | ✅ **NONE** |
| 8 | Events modified | ✅ **NONE** |

### 12.3 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` | **CREATED** |
| 2 | — | ### **No other file was created.** |

---

## 13. Final Status

| Item | State |
|---|---|
| **Quantity Basis** | ### **NOT DECIDED** |
| **Option A** | ### **NOT SELECTED** |
| **Option B** | ### **NOT SELECTED** |
| **Option C** | ### **NOT SELECTED** |
| **GQ-PE-6** | ### **OPEN** |
| **UPDATE / NEW / REPLACE** | ### **NOT SELECTED** |
| **GQ-PE-8** | ### **OPEN** |
| **GQ-PE-6 → GQ-PE-8** | ### **SOFT** |
| **Identity Anchor** | **RESOLVED — D — ENROLLMENT / SUBJECT** |
| **Technical Design Authorization** | ### **NOT AUTHORIZED** |
| **Implementation Authorization** | ### **NOT AUTHORIZED** |
| **New decisions created by this artifact** | ### **NONE** |

### 13.1 Closing Statement

> ### **PC-DEC-3 governs the remainder of a calculation as a proper remainder — `0 ≤ R < UV` — by the formula ratified in `I-004_GQ_PE1_DECISION_RECORD.md` §16.1.**
>
> ### **PC-DEC-3 does not govern the aggregation of remainders across multiple calculations. That question is `OPEN — NOT GOVERNED` and requires a separate decision.**
>
> ### **No Quantity Basis option was selected, ranked, or recommended. No implementation or Technical Design was authorized.**

---

**END OF DOCUMENT**

**Document Type:** Governance Verification
**Status:** `GOVERNANCE VERIFICATION — NO NEW DECISION`
**Revision:** 1.0
**Conclusion:** `EXPLICITLY GOVERNED: PROPER REMAINDER` — **per calculation**
**Secondary finding:** Remainder **aggregation** = `NOT GOVERNED — SEPARATE DECISION REQUIRED`
**Quantity Basis:** **NOT DECIDED**
**GQ-PE-6:** **OPEN** · **GQ-PE-8:** **OPEN**
**Technical Design:** **NOT AUTHORIZED** · **Implementation:** **NOT AUTHORIZED**
**Sources modified:** **NONE**
