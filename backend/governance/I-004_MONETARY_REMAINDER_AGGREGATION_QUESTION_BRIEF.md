# I-004 — Monetary Remainder Aggregation — Governance Question Brief

**Document Type:** Governance Question Brief
**Task Mode:** `READ-ONLY GOVERNANCE ANALYSIS — PRE-DECISION`
**Revision:** 1.1
**Revised:** 2026-10-09
**Status:** **`PRE-DECISION — QUESTION PREPARED, NOT DECIDED`**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** **NOT AUTHORIZED**
**Technical Design Authorization:** **NOT AUTHORIZED**
**Created:** 2026-10-08
**Subject:** The unresolved governance status of a sum of Monetary Remainders arising from multiple financial contributions under PC-DEC-3

---

## 1. Task Mode

### 1.1 Mode

> ### **`READ-ONLY GOVERNANCE ANALYSIS — PRE-DECISION`**

### 1.2 Scope of This Brief

This task is limited to **source inspection, semantic separation, and preparation of the unresolved governance question.**

### 1.3 What This Brief Does NOT Do

| # | Does NOT |
|---|---|
| 1 | authorize a decision |
| 2 | authorize technical design |
| 3 | authorize implementation |
| 4 | select Option A, B, or C of the Quantity Basis |
| 5 | rank or recommend a Quantity Basis option |
| 6 | decide UPDATE / NEW / REPLACE |
| 7 | decide GQ-PE-8 |
| 8 | decide ownership, storage, transfer, expiry, caps, thresholds, conversion timing, or minimum amounts |
| 9 | amend, reinterpret, or extend PC-DEC-3 |
| 10 | modify any source artifact |
| 11 | resolve any provenance finding |

### 1.4 Gap Discipline

> **Where the sources do not answer a question, this brief records:**
>
> ### `OPEN — NOT GOVERNED`
>
> **No answer is inferred from arithmetic alone.**

### 1.5 Reconciliation Discipline

> **Where sources conflict, the conflict is recorded and NOT reconciled. No rule is invented.**

---

## 2. Preexisting Coverage — Mandatory Disclosure

> ### **This brief was commissioned with the instruction to search for existing questions or decisions that already cover remainder aggregation, and not to assume the latest verification has complete knowledge of every authoritative source.**

> ### **The search returned a positive finding. The question is NOT new.**

### 2.1 The Question Already Exists as **GQ-IA-25**

| Field | Value |
|---|---|
| **Identifier** | ### **GQ-IA-25** |
| **Source** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` §20.2 |
| **Verbatim** | *"\| **GQ-IA-25** \| Is a **monetary remainder** accumulated across contributions, or only preserved? \| **SEMANTIC / BUSINESS GOVERNANCE** \| **OPEN — NOT GOVERNED** — C-12 governs **preservation**; accumulation is asserted only at analysis level (P-16) \|"* |
| **Classification** | **SEMANTIC / BUSINESS GOVERNANCE** |
| **Status** | ### **OPEN — NOT GOVERNED** |
| **Authority class** | **DECISION PREPARATION** — pre-decision, not a decision |

### 2.2 A Provenance Contradiction Already Exists as **P-16**

| Field | Value |
|---|---|
| **Identifier** | ### **P-16** |
| **Primary source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` **§9.2** (line 357) |
| **Verbatim primary text** | *"\| Financial remainder accumulation \| ✅ YES \| PC-DEC-3 establishes remainder preservation \|"* |
| **Recorded as** | `I-004_GQ_PE6_DECISION_PREPARATION.md` (line 204) |
| **Verbatim recording** | *"\| **P-16** \| Same doc §9.2 \| Row reads `Financial remainder accumulation \| ✅ YES \| PC-DEC-3 establishes remainder preservation` \| **PRESERVED.** Term discrepancy: PC-DEC-3 establishes **preservation** (floor-with-monetary-remainder); the row asserts **accumulation**. Whether a remainder accumulates is not stated by PC-DEC-3, and remainder storage/ownership remains OPEN in the same doc §11.2. Not reconciled here. \|"* |
| **Classification** | ### **PROVENANCE CONTRADICTION** |
| **Status** | **UNRESOLVED — PRESERVED** across every subsequent artifact |

### 2.3 The Gap in the Preceding Verification

| Field | Value |
|---|---|
| **Artifact** | `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` (Rev 1.0) |
| **Findings it recorded** | Q4-b — *"May remainders from multiple calculations aggregate, and is such an aggregate governed?"* → `NOT GOVERNED — SEPARATE DECISION REQUIRED` |
| **Findings it did NOT cite** | ### **GQ-IA-25 and P-16 — both absent from that artifact** |
| **Consequence** | That verification presented the aggregation question as a **newly identified** issue when it had **already been exposed** and **already carries a provenance contradiction** |
| **Action taken here** | ### **Recorded as a gap in that verification. That artifact is NOT modified** (read-only mandate, §1.3) |

> ### **This brief supersedes that verification's framing of the aggregation question as novel. Its substantive conclusion is unaffected and is reaffirmed in §4.B.**

### 2.4 Adjacent Open Items Found

| Identifier | Question | Source | Status |
|---|---|---|---|
| **SP-DEC-7** | *"What happens when sufficiency is true but entitlement quantity is zero?"* — entitlement created with 0 units? not created? remainder preserved? | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | ### **OPEN — REQUIRES PROJECT OWNER DECISION** |
| **SP-DEC-1 §6.7** | *"Calculation produces N complete units + monetary remainder \| Remainder preserved per PC-DEC-3; does not affect sufficiency"* | `I-004_SP_DECISION_1_PREPARATION.md` | **UNRESOLVED** |
| **Remainder storage / ownership** | *"Monetary remainder storage/ownership mechanism \| UNDECIDED \| PC-DEC-3 preserves remainder; storage pending"* | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md`; `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §11.2 | ### **NOT YET GOVERNED** |
| **GQ-PE-4** | Does the monetary remainder affect usability? | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §10 | **OPEN** |

### 2.5 The Term Itself Is Undefined

| Field | Value |
|---|---|
| **Term** | *"Financial remainder accumulation"* |
| **Occurrences in the entire corpus** | ### **TWO** — the original PC_PP §9.2 row, and P-16's quotation of it |
| **Any definition of the term** | ### **NONE FOUND** |
| **Consequence** | ### **The only source that addresses remainder accumulation does so using an undefined term, in a row whose justification contradicts the term.** |

---

## 3. Required Source Inspection

### 3.1 Sources Read

| # | Artifact | Class |
|---|---|---|
| 1 | `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` | Verification |
| 2 | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` (Rev 1.1) | Decision preparation |
| 3 | `I-004_GQ_PE1_DECISION_RECORD.md` — §16.1–§16.4 | ### **RATIFIED DECISION RECORD** |
| 4 | `I-004_GQ_PE2_DECISION_RECORD.md` | ### **RATIFIED DECISION RECORD** |
| 5 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | Consistency review |
| 6 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | Proposal |
| 7 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | Semantic check |
| 8 | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` | Decision preparation |
| 9 | `I-004_GQ_PE6_DECISION_PREPARATION.md` | Decision preparation |
| 10 | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | Proposal |
| 11 | `I-004_SP_DECISION_1_PREPARATION.md` | Decision preparation |
| 12 | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | Dependency map |
| 13 | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` | Decision preparation |
| 14 | `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | Governance review |

### 3.2 Searches Performed

| Search | Result |
|---|---|
| `aggregat` near `remainder` / `residue` / `monetary` | Only PC_PP §9.2 (original), P-16, the PC-DEC-3 verification, and two **unrelated** uses of *"aggregate"* (ADR-035 aggregate structure; *"undifferentiated aggregate"* in SD-026-D-3) |
| `sum of` remainder / `remainders` | Arithmetic divergence analysis across the I-004 corpus; **no governance statement** |
| `remainder accumulation` / `remainder … accumulat` | ### **PC_PP §9.2 only**, plus P-16 and GQ-IA-25 |
| `Financial remainder accumulation` (exact) | ### **2 occurrences total** |
| `multiple remainders` | **0** |
| `GQ-IA-25` | Only within its own originating artifact |
| `P-16` | Cited in 6 artifacts; **never resolved** |

### 3.3 The Two Unrelated Uses of "Aggregate" — Distinguished

| Source | Text | Why it is not remainder aggregation |
|---|---|---|
| `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` (line 229) | *"…FIN-002 frozen blueprint explicitly superseded ADR-035's **aggregate structure**."* | Concerns **ADR-035's entity structure**, not remainders |
| `I-004_SD026-D_DECISION_RECORD.md` §6.3 / `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` §16.1 | *"Enrollment does not use an **undifferentiated aggregate** of student or family payments."* | Concerns the **scope of the financial figure** (basis-scoped, not student-level), **not** the aggregation of remainders |

> **Neither is remainder aggregation. Recorded to prevent conflation.**

---

## 4. The Exact Governance Question

### 4.1 The Question

> ### **When multiple financial contributions produce individual Monetary Remainders under PC-DEC-3, is the sum of those remainders itself governed, and may it contribute to additional complete entitlement units?**

### 4.2 The Five Concepts — Kept Separate

> ### **These must not be collapsed.**

| # | Concept | Definition | Governance status |
|---|---|---|---|
| **1** | **Per-calculation Monetary Remainder** | The residue produced by **one** calculation under the governing formula: `R = Financial Contribution − (Complete Units × Unit Value)`, with `R ∈ [0, UV)` | ### **GOVERNED** — `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 |
| **2** | **Sum of Monetary Remainders** | An aggregate across **multiple** calculations, `Σ rᵢ`, whose governance status must be verified | ### **OPEN — NOT GOVERNED** |
| **3** | **Accumulated Financial Contribution** | The financial figure evaluated as the input to a calculation under the applicable Quantity Basis | ### **GOVERNED as a financial fact** — MP-1; SD-026-D-1 |
| **4** | **Quantity Basis** | The still-unresolved choice concerning incremental versus accumulated calculation | ### **NOT DECIDED** |
| **5** | **Entitlement lifecycle** | UPDATE / NEW / REPLACE | ### **NOT SELECTED — outside this task** |

### 4.3 Why the Separation Is Mandatory

| Collapse | Why it must not occur |
|---|---|
| (2) into (1) | A sum of remainders is not itself a remainder — it may lie outside the `[0, UV)` range the governing formula produces |
| (2) into (3) | Concept (3) is a **financial** figure; concept (2) is a **computation output**. C-12: *"a financial residue, not an entitlement unit"* |
| (2) into (4) | The Quantity Basis question is **about which input a calculation uses**, not about what happens to residues afterwards |
| (2) into (5) | A lifecycle model consuming an aggregate is a separate question; no model is selected |

---

## 5. Required Analysis

### A. Existing Governed Rules

#### A.1 The Governing Formula

| Field | Value |
|---|---|
| **Source** | `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 — *"What PC-DEC-3 Governs"* |
| **Quotation** | *"Where proportional calculation is enabled, complete units are extracted and the residue is preserved as a Monetary Remainder — no fractional entitlement."* |
| **Formula (verbatim)** | ```Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)```<br>```Monetary Remainder              = Financial Contribution − (Complete Units × Unit Value)``` |
| **Authority class** | ### **RATIFIED DECISION RECORD** |
| **What it governs** | The remainder of **one** calculation. Its input is **"Financial Contribution"** — singular |

#### A.2 PC-DEC-3's Restated Meaning

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §4.2 |
| **Quotation** | *"\| PC-DEC-3 \| FLOOR-WITH-MONETARY-REMAINDER \| **Fractional entitlement → complete units + monetary remainder** \| [A] RATIFIED \|"* |
| **Authority class** | ### **CONSISTENCY REVIEW** — same artifact states: *"This document is a consistency review and **does not constitute the ratification authority** for PC-DEC-1..4 or PP-DEC-1..3."* |

#### A.3 The Concept Definition

| Field | Value |
|---|---|
| **Source** | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §4.1, **C-12** |
| **Quotation** | *"The **fractional monetary value** preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit."* |
| **Authority class** | ### **PROPOSAL** — header: `Decision Authority: N/A — This is a proposal, not a decision` |

#### A.4 The Invariant

| Field | Value |
|---|---|
| **Source** | Same document §5, **INV-7** |
| **Quotation** | *"Floor with monetary remainder (**no fractional units**) \| PC-DEC-3 \| **RATIFIED**"* |
| **Authority class** | **PROPOSAL** document recording the invariant as RATIFIED |

#### A.5 The Two Remainder-Governed Boundaries

| Field | Value |
|---|---|
| **Source** | `I-004_GQ_PE1_DECISION_RECORD.md` §16.3, §16.4 |
| **Quotation (§16.3)** | *"Monetary Remainder **≠** Outstanding"* — *"This decision does not define, restate, or imply Finance's outstanding-balance semantics."* |
| **Quotation (§16.4)** | *"Preserved: PC-DEC-3 produces complete units only. **No fractional entitlement is introduced by this decision.**"* |
| **Authority class** | ### **RATIFIED DECISION RECORD** |

#### A.6 What PC-DEC-3 Does Not Govern

| Field | Value |
|---|---|
| **Source** | `I-004_GQ_PE1_DECISION_RECORD.md` **§16.2** |
| **Quotation (list)** | *"Whether Entitlement Creation occurs… · Whether created entitlements are usable · The relationship of the Monetary Remainder to Usability (**GQ-PE-4 — OPEN**) · **Storage or ownership of the Monetary Remainder (OPEN)** · Whether the Monetary Remainder forms part of an Outstanding balance"* |
| **Authority class** | ### **RATIFIED DECISION RECORD** |

> ### **Note: §16.2's non-governance list does NOT mention aggregation.** The list is silent on it — neither governing nor excluding.

#### A.7 The Only Source That Addresses Accumulation

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` **§9.2** (line 357) |
| **Quotation (verbatim row)** | *"\| Financial remainder accumulation \| ✅ YES \| PC-DEC-3 establishes remainder preservation \|"* |
| **Authority class** | ### **CONSISTENCY REVIEW** — **not** the ratification authority |
| **Internal defect** | The row is named **"accumulation"**, marked **✅ YES — consistent**, and justified by **"PC-DEC-3 establishes remainder *preservation*"**. **Accumulation and preservation are different operations.** The row asserts a consistency it does not establish, using a term it does not define |
| **Recorded as** | ### **P-16 — PROVENANCE CONTRADICTION, UNRESOLVED** |

#### A.8 Authority Classification Summary

| Class | Statements |
|---|---|
| ### **RATIFIED DECISION RECORD** | A.1 (formula), A.5 (boundaries), A.6 (non-governance list) |
| **CONSISTENCY REVIEW** | A.2 (PC-DEC-3 restatement), **A.7 (accumulation row)** |
| **PROPOSAL** | A.3 (C-12), A.4 (INV-7) |
| **SEMANTIC CHECK** | Family 1 §10/§11.1 (not quoted here; consistent) |
| **DECISION PREPARATION** | GQ-IA-25; P-16 recording |

> ### **No RATIFIED source addresses remainder aggregation. The only source that does is a CONSISTENCY REVIEW, and it does so defectively.**

---

### B. Unresolved Semantic Boundary

> **Three sub-questions. Each is determined separately.**

#### B.1 Does any authoritative decision explicitly govern the **aggregation** of individual Monetary Remainders?

| Source | Addresses aggregation? | Class |
|---|---|---|
| `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 | **NO** — formula's input is singular | RATIFIED |
| `I-004_GQ_PE1_DECISION_RECORD.md` §16.2 | **NO** — non-governance list omits it | RATIFIED |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 | **Asserts it is ✅ consistent** — but via an undefined term, justified by *preservation* | CONSISTENCY REVIEW |
| Any PC ratification text | ### **DOES NOT EXIST IN THE REPOSITORY** | — |

> ### **`OPEN — NOT GOVERNED`**

#### B.2 Does any authoritative decision explicitly govern the **conversion** of an aggregate remainder into additional complete units?

| Source | Addresses conversion? | Class |
|---|---|---|
| `I-004_GQ_PE1_DECISION_RECORD.md` §16.1 | **NO.** It converts a **fraction** into complete units — **once**, from one Financial Contribution | RATIFIED |
| `I-004_GQ_PE1_DECISION_RECORD.md` §16.4 | *"No fractional entitlement is introduced"* — governs the **form** of the output, not the disposition of an aggregate | RATIFIED |
| `EDUNOVA_…_GOVERNANCE_REVIEW.md`; `I-004_FAMILY_1…` §10 | **Silent** | — |

> ### **`OPEN — NOT GOVERNED`**
>
> **Note the boundary precisely:** PC-DEC-3 *does* convert a fraction to units — but its input is a single Financial Contribution. Whether a **remainder aggregate** is a permissible input to a further conversion is not addressed at all.

#### B.3 Is an aggregate equal to or greater than Unit Value permitted as a **recognized monetary concept**?

| Test | Result |
|---|---|
| Any source defining a monetary concept `≥ UV` | ### **NONE FOUND** |
| Any source stating a remainder may equal or exceed `UV` | ### **NONE FOUND** |
| C-12's characterization | *"the **fractional** monetary value"* — fractional implies `< 1` unit |
| PC_PP §4.2 | *"**Fractional entitlement** → complete units + monetary remainder"* |
| Every corpus example | ### **Every remainder is `< UV`** (largest: 125 DA against `UV = 218.75 DA`) |

> ### **`OPEN — NOT GOVERNED`** — no source recognizes such a concept; no source forbids one either.

#### B.4 Boundary Determination

> ### **All three sub-questions: `OPEN — NOT GOVERNED`.**

| # | Sub-question | Status |
|---|---|---|
| B.1 | Aggregation of individual Monetary Remainders | ### `OPEN — NOT GOVERNED` |
| B.2 | Conversion of an aggregate into additional complete units | ### `OPEN — NOT GOVERNED` |
| B.3 | An aggregate `≥ UV` as a recognized monetary concept | ### `OPEN — NOT GOVERNED` |

> **No answer is inferred from arithmetic alone.**

#### B.5 The Single Live Source Assertion — Recorded, Not Reconciled

> **PC_PP §9.2 marks *"Financial remainder accumulation"* as `✅ YES — consistent`.**

| Question | Determination |
|---|---|
| Does this constitute governance of aggregation? | ### **NO** — it is a consistency review, expressly not the ratification authority |
| Does it define the term it validates? | ### **NO** |
| Does its justification support its claim? | ### **NO** — it cites *preservation* to validate *accumulation* |
| Recorded as | ### **P-16 — PROVENANCE CONTRADICTION** |
| Reconciled here? | ### **NO** |

---

### C. Illustrative Arithmetic Only

> ### **Unit Value = 218.75 DA is the existing MAS illustrative example. It is NOT a universal rule.**
>
> **INV-19 (RATIFIED):** *"1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula."*

> ### **All results below are MATHEMATICAL ILLUSTRATIONS.**
>
> **They must NOT be presented as authorization to aggregate remainders, to convert them, or to select a Quantity Basis.**

#### C.1 Contributions `1000 + 750 DA`

| Quantity | Value | Kind |
|---|---|---|
| Individual calculation remainders | `floor(1000/218.75)=4 → r₁ = 1000 − 875 =` **125 DA** · `floor(750/218.75)=3 → r₂ = 750 − 656.25 =` **93.75 DA** | ### **MATHEMATICAL ILLUSTRATION** |
| **Their sum** | `125 + 93.75 =` ### **218.75 DA** | ### **MATHEMATICAL ILLUSTRATION** |
| **Calculation over the accumulated contribution** | `1750 DA → floor(1750/218.75) =` **8 units** `+` **0 DA** remainder | ### **MATHEMATICAL ILLUSTRATION** |
| Reconciliation of the sum | `7 units × 218.75 + 218.75 =` **1750 DA** ✅ | Arithmetic identity |
| Reconciliation of the accumulated calculation | `8 units × 218.75 + 0 =` **1750 DA** ✅ | Arithmetic identity |

**Observation (arithmetic, not governance).** The sum of the individual remainders is **exactly one Unit Value**. The individual-unit count is **7**; the accumulated-unit count is **8**. The difference is exactly one unit.

#### C.2 Contributions `1000 + 1000 DA`

| Quantity | Value | Kind |
|---|---|---|
| Individual calculation remainders | `4 → r₁ =` **125 DA** · `4 → r₂ =` **125 DA** | ### **MATHEMATICAL ILLUSTRATION** |
| **Their sum** | `125 + 125 =` ### **250 DA** | ### **MATHEMATICAL ILLUSTRATION** |
| **Calculation over the accumulated contribution** | `2000 DA → floor(2000/218.75) =` **9 units** `+` **31.25 DA** remainder | ### **MATHEMATICAL ILLUSTRATION** |
| Reconciliation of the sum | `8 units × 218.75 + 250 =` **2000 DA** ✅ | Arithmetic identity |
| Reconciliation of the accumulated calculation | `9 units × 218.75 + 31.25 =` **2000 DA** ✅ | Arithmetic identity |

**Observation (arithmetic, not governance).** The sum of the individual remainders is **250 DA**, which **exceeds** one Unit Value (`218.75 DA`) by 31.25 DA.

#### C.3 What the Arithmetic Does and Does Not Show

| The arithmetic SHOWS | The arithmetic does NOT show |
|---|---|
| The sum of individual remainders can equal `UV` (C.1) | That such a sum is a governed concept |
| The sum can exceed `UV` (C.2) | That such a sum may be converted into units |
| Both options reconcile to `Σcᵢ` | Which option is correct |
| The unit counts differ by the number of crossings | That aggregation is authorized |

> ### **The arithmetic is real. It is not authorization.**

#### C.4 Explicit Non-Uses

> **The illustrations in C.1 and C.2 must not be used to:**
>
> - authorize aggregation of remainders
> - authorize conversion of an aggregate into units
> - select, support, or exclude Option A, Option B, or Option C
> - establish that a remainder `≥ UV` is a recognized monetary concept

---

### D. Decision Impact

#### D.1 Which Aspects of the Quantity Basis Decision Depend on This Question

| # | Aspect of the Quantity Basis decision | Depends on the aggregation question? | How |
|---|---|---|---|
| **1** | **Option A's output shape** | ### **YES — directly** | Option A produces **n** Monetary Remainders, each `< UV`. Their sum is not itself a remainder under the governing formula. Whether Option A's remainder output is a **governed concept** is exactly this question |
| **2** | **Option B's output shape** | **NO** | Option B performs **one** calculation over the accumulated figure; its output is a single remainder within `[0, UV)`. Aggregation does not arise |
| **3** | **Whether the two options produce the same monetary position** | ### **YES — directly** | Both conserve `Σcᵢ` arithmetically. Whether the **split** between units and held remainder is governed depends on whether an unconverted aggregate is a recognized concept |
| **4** | **The number of calculations that occur** | ### **YES — directly** | Aggregation only arises if Calculation is applied more than once |
| **5** | **The relationship between the remainder and later units** | ### **YES — directly** | Whether an aggregate may later yield units is the conversion sub-question (B.2) |
| **6** | **Cap / over-basis behaviour** | **NO** | Independent — E8: *"Cap behavior is UNGOVERNED"* |
| **7** | **Entitlement lifecycle (UPDATE / NEW / REPLACE)** | **NO** | Outside this task; no model selected |
| **8** | **GQ-PE-8 (balance)** | ### **NO dependency** | No edge is established. GQ-PE-6 → GQ-PE-8 remains **SOFT** |
| **9** | **Remainder storage / ownership** | **NO** | Separate; `OPEN — NOT GOVERNED` |

#### D.2 The Dependency in One Line

> ### **The aggregation question bears on the Quantity Basis decision through the SHAPE of each option's output — not through which option is correct.**

#### D.3 What This Brief Does Not Do

> ### **It does not rank or recommend Option A, B, or C.**
>
> **It does not state that the aggregation question must be resolved before the Quantity Basis decision.**
>
> **No dependency is created. No ordering is asserted.**

#### D.4 The Recorded Relationship

| Field | Value |
|---|---|
| Does the aggregation question **block** the Quantity Basis decision? | ### **NOT ESTABLISHED** — no source declares an ordering |
| Does it **inform** it? | ### **YES** — it bears on the output shape of Option A |
| Existing dependency map | **The authoritative map is unchanged. No edge is added.** |

---

### E. Questions for the Project Owner

> ### **The smallest clear set required to resolve the semantic boundary.**
>
> **No preferred answer is embedded in any wording.**

#### E.1 The Core Question

| ID | Question |
|---|---|
| **MR-AGG-Q1** | Does the concept *"Monetary Remainder"* admit a value equal to or greater than one Unit Value? |

#### E.2 The Aggregation Question

| ID | Question |
|---|---|
| **MR-AGG-Q2** | Is the sum of Monetary Remainders produced by multiple calculations itself a governed concept, or is it an ungoverned aggregation of separately governed figures? |

#### E.3 The Conversion Question

| ID | Question |
|---|---|
| **MR-AGG-Q3** | If the sum of Monetary Remainders reaches one or more whole Unit Values, may that sum be converted into complete entitlement units? |
| **MR-AGG-Q4** | If conversion is permitted, is it governed by the same rule as a single calculation, or by a separate rule? |

#### E.4 The Relationship to the Quantity Basis

| ID | Question |
|---|---|
| **MR-AGG-Q5** | Does the answer to MR-AGG-Q1…Q4 depend on which Quantity Basis is selected, or is it independent of that selection? |

#### E.5 The Status of the Existing Record

| ID | Question |
|---|---|
| **MR-AGG-Q6** | How should the `✅ YES` consistency marking on *"Financial remainder accumulation"* in `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 be treated — as a governance statement, as an unresolved provenance contradiction (**P-16**), or otherwise? |
| **MR-AGG-Q7** | Should the term *"Financial remainder accumulation"* — undefined in the corpus — be retired, replaced, or defined? |

#### E.6 Scope Discipline

> **The questions above are worded without policy content.**
>
> **The following are deliberately NOT asked here, and no policy concerning them is introduced:** ownership · storage · transfer · expiry · caps · thresholds · conversion timing · minimum amounts · usability · lifecycle.

#### E.7 Question Count

| Group | Count |
|---|---|
| Core question (Q1) | **1** |
| Aggregation (Q2) | **1** |
| Conversion (Q3, Q4) | **2** |
| Quantity Basis relationship (Q5) | **1** |
| Existing record status (Q6, Q7) | **2** |
| ### **Total** | ### **7** |

---

## 6. Separation of Findings by Kind

### 6.1 Source-Established Rules

| # | Rule | Authority |
|---|---|---|
| 1 | Complete units are extracted by floor; the residue is preserved as a Monetary Remainder | ### **RATIFIED DECISION RECORD** — GQ-PE1 §16.1 |
| 2 | `Monetary Remainder = Financial Contribution − (Complete Units × Unit Value)` | ### **RATIFIED DECISION RECORD** — GQ-PE1 §16.1 |
| 3 | No fractional entitlement is introduced | ### **RATIFIED DECISION RECORD** — GQ-PE1 §16.4 |
| 4 | Monetary Remainder ≠ Outstanding | ### **RATIFIED DECISION RECORD** — GQ-PE1 §16.3 |
| 5 | Storage / ownership of the Monetary Remainder are not governed by PC-DEC-3 | ### **RATIFIED DECISION RECORD** — GQ-PE1 §16.2 |
| 6 | The remainder is a financial residue, not an entitlement unit | PROPOSAL — C-12 |
| 7 | Payments allocated to the same Financial Basis are accumulated as a governed financial contribution | **MP-1 — DECIDED** |

### 6.2 Mathematical Facts (not governance)

| # | Fact |
|---|---|
| 1 | `R = c − floor(c/UV)×UV ∈ [0, UV)` for a single figure `c` |
| 2 | `Σrᵢ` may equal `UV` (`125 + 93.75`) |
| 3 | `Σrᵢ` may exceed `UV` (`125 + 125 = 250`) |
| 4 | `N_A ≤ N_B`, with `N_B − N_A` equal to the number of remainder crossings |
| 5 | `N_A·UV + R_A = N_B·UV + R_B = Σcᵢ` |

### 6.3 Unresolved Semantics

| # | Unresolved | Status |
|---|---|---|
| 1 | Does *"Monetary Remainder"* admit a value `≥ UV`? | ### `OPEN — NOT GOVERNED` |
| 2 | Is a sum of Monetary Remainders a governed concept? | ### `OPEN — NOT GOVERNED` — **GQ-IA-25** |
| 3 | May an aggregate be converted into complete units? | ### `OPEN — NOT GOVERNED` |
| 4 | The meaning of *"Financial remainder accumulation"* | ### **UNDEFINED IN THE CORPUS** |
| 5 | The `✅ YES` marking in PC_PP §9.2 | ### **P-16 — UNRESOLVED** |
| 6 | Remainder storage / ownership | ### `OPEN — NOT GOVERNED` |
| 7 | Remainder and usability | **GQ-PE-4 — OPEN** |
| 8 | Sufficiency true with zero units | **SP-DEC-7 — OPEN** |

### 6.4 The Separation in One Line

> ### **PC-DEC-3 governs one remainder. The corpus does not govern what several of them become.**

---

## 7. Preservation Verification

### 7.1 Sources — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No source artifact modified | ✅ **VERIFIED** — read-only inspection throughout |
| 2 | PC-DEC-3 amended, reinterpreted, or extended | ✅ **NO** |
| 3 | Decision created or ratified | ✅ **NO** |
| 4 | `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` modified | ✅ **NO** — its gap is recorded in §2.3 instead |
| 5 | `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` (Rev 1.1) modified | ✅ **NO** |
| 6 | P-16 resolved or reconciled | ✅ **NO** — preserved |
| 7 | GQ-IA-25 resolved | ✅ **NO** — preserved |
| 8 | Any provenance finding P-14…P-26 reconciled | ✅ **NONE** |
| 9 | Any source conflict reconciled | ✅ **NONE** |
| 10 | Any rule invented | ✅ **NONE** |

### 7.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | Code · schema · migration · API · UI · tests | ✅ **NONE** |
| 2 | ORM model · events | ✅ **NONE** |
| 3 | Technical Design authorized | ✅ **NO** |
| 4 | Implementation authorized | ✅ **NO** |

### 7.3 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_MONETARY_REMAINDER_AGGREGATION_QUESTION_BRIEF.md` | **CREATED** |
| 2 | — | ### **No other file was created.** |

---

## 8. Final Status

| Item | State |
|---|---|
| **Monetary Remainder aggregation** | ### **`OPEN — NOT GOVERNED`** |
| **Preexisting identifier** | ### **GQ-IA-25** (SEMANTIC / BUSINESS GOVERNANCE — OPEN) |
| **Preexisting provenance finding** | ### **P-16** (PROVENANCE CONTRADICTION — UNRESOLVED) |
| **Quantity Basis** | ### **NOT DECIDED** |
| **Option A / Option B / Option C** | ### **NOT SELECTED** |
| **GQ-PE-6** | ### **OPEN** |
| **UPDATE / NEW / REPLACE** | ### **NOT SELECTED** |
| **GQ-PE-8** | ### **OPEN** |
| **GQ-PE-6 → GQ-PE-8** | ### **SOFT — unchanged** |
| **Identity Anchor** | **RESOLVED — D — ENROLLMENT / SUBJECT** |
| **Technical Design Authorization** | ### **NOT AUTHORIZED** |
| **Implementation Authorization** | ### **NOT AUTHORIZED** |
| **Decisions created by this brief** | ### **NONE** |

### 8.1 Closing Statement

> ### **The governance question is prepared, not answered.**
>
> ### **The question is not new: it was already exposed as GQ-IA-25, and its only source assertion is already recorded as the provenance contradiction P-16.**
>
> ### **No Quantity Basis option was selected, ranked, or recommended. No implementation or Technical Design was authorized.**

---

## 9. Project Owner-Approved Governance Handling

### 9.1 Approval Record

| Field | Value |
|---|---|
| **Approving authority** | **Project Owner — Operative Architecture Authority** |
| **Approval date** | **2026-10-09** |
| **Approval instrument** | Project Owner authorization of the governance-handling recommendation |
| **Approval scope** | ### **Governance-question organization and provenance handling ONLY** |
| **Underlying aggregation or conversion semantics approved?** | ### **NO** |

### 9.2 What Was Approved

| # | Approved handling |
|---|---|
| 1 | **`GQ-IA-25` is retained** as the existing question covering Monetary Remainder aggregation |
| 2 | The **conversion** of aggregated remainders into entitlement units remains a **distinct semantic concern**, but **no separate governance identifier is assigned at this stage** |
| 3 | **`P-16` is preserved** as **`UNRESOLVED — PRESERVED`** |
| 4 | **The dependency map is not changed**, and no existing decision is changed — including **`PC-DEC-3`** and the **Quantity Basis** |
| 5 | **All technical design and implementation work remains unauthorized** |

### 9.3 Effect on `GQ-IA-25`

| Field | Value |
|---|---|
| **Identifier** | **`GQ-IA-25`** — unchanged |
| **Wording** | **Unchanged** |
| **Defined in** | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` §20.2 (line 1878) |
| **Status** | ### **`OPEN — NOT GOVERNED`** — unchanged |
| **Classification** | **SEMANTIC / BUSINESS GOVERNANCE** — unchanged |
| **Effect of this approval** | Retains `GQ-IA-25` as the aggregation question. ### **It does not answer it.** |

### 9.4 Effect on the Conversion Concern

| Field | Value |
|---|---|
| **Status** | **Semantically distinct** — recorded in §4.2 concept 2 and §5 B.2 of this brief |
| **Separate identifier assigned** | ### **NO — not authorized at this stage** |
| **Effect of this approval** | Records that the concern is **distinct** and **remains without an identifier**. ### **It does not decide whether conversion is permitted.** |

### 9.5 Effect on `P-16`

| Field | Value |
|---|---|
| **Status** | ### **`UNRESOLVED — PRESERVED`** — unchanged |
| **Is the `YES` entry thereby ratified?** | ### **NO** |
| **Was `P-16` edited, resolved, upgraded, or reinterpreted?** | ### **NO** |
| **Was the source consistency review or its `YES` entry modified?** | ### **NO** |
| **Effect of this approval** | Confirms the **handling** of `P-16`. ### **It does not adjudicate the contradiction it records.** |

### 9.6 Effect on the Dependency Map

| Field | Value |
|---|---|
| **Changes authorized** | ### **NONE** |
| **Changes made** | ### **NONE** |
| **Edges added, removed, or reversed** | ### **NONE** |

### 9.7 Effect on Existing Decisions

> **Unchanged by this approval:** `PC-DEC-3` · `GQ-PE-1` · `GQ-PE-2` · `MP-1` · `SD-026-D-1..4` · `PC-DEC-1..4` · `PP-DEC-1..3` · `G-DEC-1..5` · Decision 0 = PATH B · Identity Anchor (**RESOLVED — D — ENROLLMENT / SUBJECT**) · `GQ-PE-6` (**OPEN**) · `UPDATE` / `NEW` / `REPLACE` (**NOT SELECTED**) · `GQ-PE-8` (**OPEN**) · `GQ-PE-6 → GQ-PE-8` (**SOFT**).

### 9.8 Authorization Status

| Field | Value |
|---|---|
| **Technical Design Authorization** | ### **NOT AUTHORIZED** |
| **Implementation Authorization** | ### **NOT AUTHORIZED** |

### 9.9 What This Approval Does NOT Decide — Mandatory Statement

> ### **This approval does NOT decide:**
>
> - ### **whether aggregation is permitted**
> - ### **whether conversion is permitted**
> - ### **which Quantity Basis option should be selected**

> **It covers governance-question organization and provenance handling only. It approves no underlying monetary aggregation or conversion rule.**

> **No Quantity Basis option was selected, ranked, or recommended by this approval.**

### 9.10 Preservation of the Brief's Original Content

| Field | Value |
|---|---|
| **The brief's original analysis (§1–§8)** | ### **PRESERVED — unchanged** |
| **`MR-AGG-Q1` … `MR-AGG-Q7`** | ### **PRESERVED as originally proposed. NOT ratified, and NOT registered as governance identifiers.** |
| **Original proposed questions deleted, renamed, or rewritten** | ### **NO** |
| **New governance decision identifier introduced** | ### **NO** |
| **Source consistency review modified** | ### **NO** |

### 9.11 Reconciliation Check

> **No wording in §1–§8 required correction to accommodate this approval.**

| Candidate | Disposition |
|---|---|
| §4E `MR-AGG-Q6` and `Q7` ask how the `YES` entry and the undefined term should be treated | **Addressed by this approval's handling** (§9.5); the questions themselves are **preserved unaltered** |
| §4E `MR-AGG-Q1` … `Q5` | ### **`OPEN` — unaffected.** No identifier created or removed |
| §2.3 records a gap in a prior verification | **Preserved as a finding about that artifact**; that artifact is **not modified** |
| §5 A.7 characterizes the `YES` row | **Preserved as this brief's analysis**; the source is **not modified** |

> **No existing decision was altered, and no correction outside the approved scope was made.**

### 9.12 Document Revision Note

> **This section is appended. Sections §1–§8 are unchanged from the brief's Revision 1.0.**

---

**END OF DOCUMENT**

**Document Type:** Governance Question Brief
**Task Mode:** `READ-ONLY GOVERNANCE ANALYSIS — PRE-DECISION`
**Revision:** 1.1
**Governance question status:** `OPEN — NOT GOVERNED`
**Preexisting identifier:** **GQ-IA-25** · **P-16**
**Quantity Basis:** **NOT DECIDED** · **Options A/B/C: NOT SELECTED**
**GQ-PE-6:** **OPEN** · **GQ-PE-8:** **OPEN**
**Technical Design:** **NOT AUTHORIZED** · **Implementation:** **NOT AUTHORIZED**
**Sources modified:** **NONE**
