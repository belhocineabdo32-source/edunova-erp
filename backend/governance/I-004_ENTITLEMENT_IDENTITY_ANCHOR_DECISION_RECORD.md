# I-004 — Entitlement Identity Anchor — Decision Record

**Document Type:** Governance Decision Record
**Decision ID:** GQ-PE-6 / Identity Anchor Decision
**Decision:** **D — ENROLLMENT / SUBJECT**
**Scope:** The governed identity anchor of a Lesson Entitlement
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Status:** **DECIDED / RATIFIED BY PROJECT OWNER**
**Decision Date:** **2026-10-08**
**Implementation Authorization:** **NOT AUTHORIZED** — This decision does NOT authorize implementation
**Technical Design Authorization:** **NOT AUTHORIZED**
**Source:** `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` (Revision 1.0)
**Created:** 2026-10-08
**Revision:** 1.0

**This document is a governance decision record.** It records a decision explicitly made by the Project Owner. It does not implement anything. It does not modify source code, tests, migrations, or existing governance decisions. It does not authorize implementation.

---

## 1. Decision Metadata

| Field | Value |
|---|---|
| Document type | Governance Decision Record |
| Decision ID | GQ-PE-6 / Identity Anchor Decision |
| Decision | **D — ENROLLMENT / SUBJECT** |
| Scope | The governed identity anchor of a Lesson Entitlement |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Decision date | **2026-10-08** |
| Status | **DECIDED / RATIFIED BY PROJECT OWNER** |
| Implementation authorization | **NOT AUTHORIZED** |
| Technical Design authorization | **NOT AUTHORIZED** |
| Source semantic preparation | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` (Revision 1.0) |
| Supporting preparation | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` (Revision 1.0) |
| Supporting clarification | `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` (Revision 1.0) |
| Decision provenance | Project Owner explicit selection of Identity Anchor = D — Enrollment / Subject |
| Related ratified decisions | GQ-PE-1 = OPTION A (RATIFIED 2026-10-03 — NOT reopened, NOT modified); GQ-PE-2 = FAMILY 1 (RATIFIED 2026-10-03 — NOT reopened, NOT modified) |
| Related decided items | MP-1 = B; Decision 0 = PATH B; SD-026-D-1..D-4; PC-DEC-1..4; PP-DEC-1..3; G-DEC-1..5; ADR-046; ADR-047 A1/B1/C1/D1 |
| Related open questions | GQ-PE-6 (lifecycle consequence); GQ-PE-8; GQ-PE-3..GQ-PE-5; SP-DEC-6; SP-DEC-7; GD-1; SD-017; EL-DEC-1..4; NM-DEC-1..3 |
| Files modified by this document | **None** |

### Revision history

| Rev | Date | Change | Author |
|---|---|---|---|
| 1.0 | 2026-10-08 | Original decision record — records Project Owner selection of the Entitlement Identity Anchor = **D — Enrollment / Subject** | Governance Decision Record Agent |

---

## 2. Decision Statement

**The Project Owner has decided:**

> ### **D — ENROLLMENT / SUBJECT**

**Formal semantic statement:**

> ### **"The governed identity anchor of a Lesson Entitlement is the applicable Enrollment / Subject context."**

**Decision status:** **DECIDED / RATIFIED BY PROJECT OWNER.**

### 2.1 Mandatory Decision Boundary Statement

> ### **"This decision establishes the identity anchor only. It does not establish entitlement cardinality, quantity, balance, consumption, contribution aggregation behavior, carry-over behavior, period identity, Financial Basis version identity, or lifecycle behavior."**

### 2.2 What the Identity Anchor Determines

The identity anchor determines **when two observations refer to the SAME Lesson Entitlement and when they refer to DIFFERENT Lesson Entitlements** — in relation to the applicable Enrollment / Subject context.

### 2.3 Decision Provenance

| Field | Value |
|---|---|
| Decision maker | Project Owner — Operative Architecture Authority |
| Basis | The semantic analysis recorded in `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` (Revision 1.0) and its predecessors |
| Selection | **D — Enrollment / Subject** |
| Status | **DECIDED** |

**This decision has been made. It is not reopened, re-opened for selection, or returned to the candidate set by this document.**

---

## 3. Decision Boundary — What This Decision Does Not Establish

### 3.1 The Explicit Non-Establishment List

> **This decision MUST NOT be read as establishing any of the following. Each remains a separate governance question unless already explicitly governed elsewhere.**

| # | Not established by this decision |
|---|---|
| 1 | one-to-one cardinality between Enrollment / Subject and LessonEntitlement |
| 2 | one entitlement per Enrollment |
| 3 | UPDATE |
| 4 | NEW |
| 5 | REPLACE |
| 6 | quantity semantics |
| 7 | balance semantics |
| 8 | consumption semantics |
| 9 | carry-over mechanics |
| 10 | contribution-lineage semantics |
| 11 | Financial Basis version lifecycle |
| 12 | period identity |
| 13 | Group-change identity behavior |
| 14 | Subject-change transfer mechanics |
| 15 | cap / overpayment |
| 16 | remainder storage |
| 17 | refund / reversal behavior |
| 18 | usability policy |
| 19 | debt attendance policy |

### 3.2 The Cardinality Prohibition — Stated Explicitly

> ### **Do NOT interpret: `Enrollment / Subject = exactly one LessonEntitlement`.**
>
> ### **That is NOT decided.**

**This is the single most consequential misreading of this decision, and it is expressly forbidden.**

| Reading | Status |
|---|---|
| "The identity anchor is the Enrollment / Subject context." | ### **DECIDED** |
| "One Enrollment / Subject context holds exactly one LessonEntitlement." | ### **NOT DECIDED** |

**The two statements are independent.** The first is this decision. The second is a **cardinality** question that **remains open** (§7).

### 3.3 Why the Boundary Is Mandatory

The source corpus establishes the anchor question and the cardinality question as **distinct**. From `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md`:

> *"Scope ≠ identity cardinality. This anchor has the most governing support and the least discriminating power across the scenario set in which GQ-PE-6 becomes live."*

> *"**Two entitlements could both be correctly scoped, and no source forbids it.**"*

**Resolving the anchor does not resolve cardinality.** This decision therefore resolves the former and leaves the latter open.

### 3.4 No Implied Derivations

> **No governance consequence may be inferred from this decision beyond the identity anchor itself.**

**In particular, this decision does not license any inference of the form:**

| Forbidden inference | Why it is forbidden |
|---|---|
| "The anchor is the Enrollment, therefore there is one entitlement per enrollment." | Cardinality is not established (§3.2, §7) |
| "The anchor is the Enrollment, therefore a subsequent contribution is an update." | Lifecycle is not established (§9, §14) |
| "The anchor is the Enrollment, therefore the balance is a single cumulative number." | Balance is not established (§10, §15) |
| "The anchor is the Enrollment, therefore carry-over preserves identity." | Carry-over identity is not established (§12) |
| "The anchor is the Enrollment, therefore the Financial Basis version is irrelevant to identity." | Version identity is not established (§11) |

---

## 4. Authoritative Current Baseline

**Preserved. Not reopened, not modified.**

### 4.1 GQ-PE-2 = RATIFIED

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT

where:

Unit Value = Financial Basis Amount / Unit Quantity
```

### 4.2 GQ-PE-1 = RATIFIED

> A qualifying partial Financial Contribution may create Lesson Entitlement **without requiring the full Financial Basis Amount to be satisfied**, under the applicable Enrollment entitlement-creation policy.

### 4.3 MP-1 = DECIDED

> Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

### 4.4 Decision 0

> **Decision 0 = PATH B.**

### 4.5 Mandatory Semantic Separation

```
Calculation
   ≠
Sufficiency
   ≠
Entitlement Creation
   ≠
Usability
```

### 4.6 Status at the Time of This Decision Record

| Item | Status |
|---|---|
| **GQ-PE-6** | **OPEN** before this Decision Record's formal closure |
| **UPDATE** | **NOT SELECTED** |
| **NEW** | **NOT SELECTED** |
| **REPLACE** | **NOT SELECTED** |
| **GQ-PE-8** | **OPEN** |

### 4.7 Dependency

```
GQ-PE-6  →  GQ-PE-8
        SOFT
```

> **This direction is preserved. It is NOT reversed.**

### 4.8 Ownership Baseline

| Bounded Context | Owns |
|---|---|
| **Finance** | monetary truth · financial contribution · payment allocation · ledger · Financial Basis · accumulated financial contribution |
| **Enrollment** | entitlement policy, truth, and lifecycle |
| **Group** | governed pricing / session configuration |

---

## 5. Source Corpus

### 5.1 Corpus Inspected — Read-Only

| # | Artifact | Status |
|---|---|---|
| 1 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` | Inspected |
| 2 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` | Inspected |
| 3 | `backend/governance/I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` | Inspected |
| 4 | `backend/governance/I-004_GQ_PE6_DECISION_PREPARATION.md` | Inspected |
| 5 | `backend/governance/I-004_GQ_PE1_DECISION_RECORD.md` | Inspected |
| 6 | `backend/governance/I-004_GQ_PE2_DECISION_RECORD.md` | Inspected |
| 7 | `backend/governance/I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | Inspected |
| 8 | `backend/governance/I-004_SD026-D_DECISION_RECORD.md` | Inspected |
| 9 | `backend/governance/I-004_GDEC_RATIFICATION_DECISION.md` | Inspected |
| 10 | `backend/governance/I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | Inspected |
| 11 | `backend/governance/I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | Inspected |
| 12 | `backend/governance/I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | Inspected |
| 13 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Inspected |
| 14 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | Inspected |
| 15 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | Inspected |
| 16 | `governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` | Inspected |
| 17 | `governance/STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md` | Inspected |
| 18 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | Inspected |
| 19 | `governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` | Inspected |
| 20 | GDEC / generic financial entitlement governance artifacts | Inspected |

**Relevant sections read fully.** No source artifact was modified.

---

## 6. Why D Was Selected — Recorded Rationale

**The following rationale is drawn from the existing semantic analysis. No new reasoning is invented.**

### 6.1 Enrollment Ownership of Lesson Entitlement

**ADR-046 establishes Enrollment ownership of Lesson Entitlement.**

> *"Enrollment owns LessonEntitlement."*

Reinforced by ADR-046 §15 **Inv-1** (*"Entitlement has one authoritative owner (Enrollment)"*), **Inv-10** (*"Finance remains the sole owner of monetary truth"*), and **Inv-12** (*"No second source of truth is created"*), and by **INV-2 / INV-3** in the Business Semantics corpus.

**The identity anchor is drawn from the context that owns entitlement truth.**

### 6.2 Entitlement Scope at the Subject-Enrollment Level

**SD-013 and SD-014 establish entitlement scope at the subject-enrollment level.**

> **SD-013:** entitlement scope is per subject enrollment — *"each subject enrollment carries its own 8-lesson entitlement"*.
>
> **SD-014:** entitlement is per-subject — *"not to the student globally"*.

Reinforced by ADR-046 §15 **Inv-2:** *"Entitlement is scoped to the correct subject enrollment (SD-013, SD-014)"* — **RATIFIED**.

**This is the only candidate anchor for which the corpus contains explicit governing statements.**

### 6.3 Finance Ownership Is Monetary, Not Entitlement

**Finance owns monetary truth:** Financial Contribution, Payment Allocation, Ledger, Financial Basis, and the accumulated financial contribution.

| Finance-owned | Source |
|---|---|
| Financial Contribution | **C-1**; ADR-035; **INV-2** |
| Payment Allocation | **C-2**; **SD-026-D-3 = D**; **INV-11** |
| Ledger / monetary truth | **ADR-035** |
| Financial Basis | **G-DEC-3 = A**; **INV-18** |
| Accumulated financial contribution | **C-3**; **MP-1 = B**; **INV-9**; **INV-16** |

**These are financial facts. The identity anchor is drawn from the context that owns entitlement, not from the context that owns money.**

### 6.4 Financial Accumulation Does Not Establish Entitlement Identity

**C-3 states its own scope limit, verbatim:**

> *"The sum of all allocated Financial Contributions to a specific Financial Basis. **This is a financial FACT, not an entitlement determination.**"*

Reinforced by **C-1** (*"a financial FACT, not a governance determination"*) and by the mandatory separation **C-3 ≠ C-6**, which exists so that *"finance would not own entitlement calculation"*.

**Financial accumulation identity ≠ entitlement identity.**

### 6.5 MP-1 Does Not Establish Entitlement Cardinality

**MP-1** is worded entirely on the **financial** side:

> *"Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution."*

MP-1 tells us the **financial magnitude** changes. It does not tell us what happened to the **entitlement object**.

**The fact that payments are accumulated against a Financial Basis does not automatically mean entitlements merge.**

### 6.6 Creation Event Is a Lifecycle / Lineage Concept

**The Creation Event is a lifecycle/lineage concept, not automatically the identity of the resulting entitlement.**

| Ground | Source |
|---|---|
| **C-7** defines Entitlement Creation as *"a governed Enrollment transition"* — a **transition**, not an object | C-7 |
| Its authorization is *"the applicable Enrollment entitlement-creation policy — **not** the Calculation result"* | GQ-PE-1 §6.3 |
| Its **trigger** is undefined in the corpus | Study Dues §15 Q-2 / §17 Q-2 — **OPEN** |
| Its **cardinality** is undefined | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` §6.3 |
| **C-7 admits *"establishes or updates"*** — the transition is described in two modes, and the corpus does not state when each applies | **P-17** |

**A transition describes what happens. It does not, by itself, determine what the resulting object is.**

### 6.7 Period / Offering Is Not Established as the Primary Anchor

**Period / Offering has not been established as the primary entitlement identity anchor.**

| Ground | Source |
|---|---|
| The anchor's defining concept is itself **`OPEN`** | ADR-046 §13: *"Period definition and mechanics are governed by **GD-1 (OPEN)**"* |
| The blocking scope of GD-1 is not decomposed | `STUDY_DUES_BUSINESS_TRUTH.md:854` — *"Blocks outstanding, entitlement, carry-over"* |
| Carry-over register items are all open | **EL-DEC-1 · EL-DEC-2 · EL-DEC-3** — `[D] OPEN` |

**No source establishes the period or offering as the entitlement identity anchor.**

### 6.8 Financial Basis Must Not Be Silently Transferred

**Financial Basis is a governed financial reference and must not be silently transferred into Enrollment as entitlement identity.**

| Ground | Source |
|---|---|
| The concept is governed, but its structure is not | **G-DEC-3 = A**, verbatim: *"Its detailed structure, ownership boundaries within the concept, lifecycle, and delivery semantics require subsequent governance."* |
| Anchoring entitlement identity to it would make the **financial accumulation boundary** determine the **entitlement object boundary** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` §6.1 dim. 11 |
| That is the outcome **C-3's scope limit** exists to prevent | C-3 |

**The transfer is refused. No silent import of a financial reference into entitlement identity occurs.**

### 6.9 Payment / Financial Contribution Are Not Supported as the Identity

**The corpus does not support treating Payment or Financial Contribution as the entitlement identity.**

| Ground | Source |
|---|---|
| **C-1** defines a contribution as *"a financial FACT, not a governance determination"* | C-1 |
| Treating the contribution as the identity would make entitlement cardinality **equal** financial-fact cardinality | `..._SEMANTIC_DECISION.md` §6.2 dim. 11 |
| Its objects would have **no governed discriminator** | §6.2 dim. 10 |
| Its quantity totals are **defective under both readings** in S1 and S4 | §8.2, §8.5 |
| **P-26** records that the analysis-level duplicate-entitlement invariant has **no ratified decision-record basis** | **P-26** |

### 6.10 Bounded Note on the Readiness Classifications

The semantic analysis recorded, for all six candidates, a classification of **`REQUIRES ADDITIONAL GOVERNANCE`** or **`SEMANTICALLY INSUFFICIENTLY DEFINED`**, and recorded **zero** candidates as `DECISION-READY`.

**The Project Owner has nevertheless selected D — Enrollment / Subject.**

This Decision Record therefore does **not** claim that the accompanying dimensions were resolved. They are enumerated as open in §3.1 and remain open after this decision:

| Accompanying dimension | Status after this decision |
|---|---|
| Identity cardinality within an Enrollment / Subject context | `OPEN — NOT GOVERNED` |
| The Calculation basis for a subsequent contribution | `OPEN — NOT GOVERNED` |
| The balance update rule | **GQ-PE-8 — OPEN** |
| The consumption interaction | **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |
| Version-aware identity | `OPEN — NOT GOVERNED` |
| Contribution lineage at the entitlement level | `NOT GOVERNED` |
| Carry-over identity consequence | `OPEN — NOT GOVERNED` |
| Group-change identity consequence | `OPEN — NOT GOVERNED` |
| Subject-change identity consequence | **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** (**P-24**) |
| The Creation trigger | `OPEN — NOT GOVERNED` |

> **This decision resolves the anchor. It does not resolve the accompanying dimensions.**

### 6.11 Recorded Without Comparative Ranking

> **No candidate was ranked or compared in the course of this decision, and none is ranked or compared here.**
>
> **D — Enrollment / Subject is the Project Owner's selected decision.**

---

## 7. Scope vs Identity

### 7.1 The Scope Statement — Preserved

> ### **"Entitlement is scoped to the correct subject enrollment."**

| Field | Value |
|---|---|
| Source | ADR-046 §15 **Inv-2** — **RATIFIED** |
| Supporting | SD-013; SD-014; `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §11.1, §13 inv 6 (*"Enrollment determines scope independently"*) |
| Nature | A **scope** statement — a bounding relation |

### 7.2 What This Decision Establishes

> ### **This decision now establishes the Enrollment / Subject context as the identity anchor.**

**Relationship between the scope statement and the identity decision:**

| Statement | Status |
|---|---|
| "Entitlement is **scoped to** the correct subject enrollment." | **RATIFIED** (ADR-046 Inv-2) — a scope statement |
| "The governed **identity anchor** of a Lesson Entitlement is the applicable Enrollment / Subject context." | ### **DECIDED BY THIS RECORD** |

**The identity decision is drawn from the governed scope.** It selects the Enrollment / Subject context as the anchor. It does not enlarge the scope statement into a cardinality rule.

### 7.3 The Cardinality Inference Is Prohibited

> ### **Do NOT infer: "one Enrollment / Subject = exactly one LessonEntitlement."**
>
> ### **Cardinality remains a separate governance question.**

**Why the inference is prohibited:**

| # | Ground |
|---|---|
| 1 | The governing verb is *"scoped to"* — a bounding relation, not an identification-count relation |
| 2 | `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §13 inv 6 states Enrollment determines **scope** — the word is **scope** |
| 3 | **Two entitlements could both be correctly scoped to one subject enrollment, and no source forbids it** |
| 4 | The corpus states identity cardinality **nowhere** |
| 5 | §3.2 of this record expressly prohibits the reading |

### 7.4 Cardinality — Status

| Question | Status |
|---|---|
| What is the identity anchor? | ### **RESOLVED — D — Enrollment / Subject** |
| What is the identity cardinality within one Enrollment / Subject context? | ### **`OPEN — NOT GOVERNED`** |
| May one Enrollment / Subject context hold more than one LessonEntitlement? | ### **`OPEN — NOT GOVERNED`** |
| Is one-to-one cardinality established? | ### **NO** |

**Cardinality remains a separate governance question. This record does not answer it, and does not imply an answer.**

---

## 8. Identity vs Other Concepts

### 8.1 The Semantic Table

| Concept | Identity Decision |
|---|---|
| **Financial Contribution** | **NOT identity** |
| **Accumulated Contribution** | **NOT identity** |
| **Calculation** | **NOT identity** |
| **Sufficiency** | **NOT identity** |
| **Entitlement Creation** | **NOT identity** |
| **Quantity** | **NOT identity** |
| **Balance** | **NOT identity** |
| **Consumption History** | **NOT identity** |
| **Usability** | **NOT identity** |
| **Financial Basis Version** | **NOT identity anchor by this decision** |
| **Period / Offering** | **NOT identity anchor by this decision** |
| ### **Enrollment / Subject** | ### **GOVERNED IDENTITY ANCHOR** |

### 8.2 Grounds for Each `NOT identity` Row

| Concept | Ground | Source |
|---|---|---|
| Financial Contribution | *"a financial FACT, not a governance determination"* | C-1 |
| Accumulated Contribution | *"a financial FACT, **not an entitlement determination**"* | C-3 |
| Calculation | Produces a computed quantity; is not the authorization condition | C-4; C-5; GQ-PE-1 §6.3 |
| Sufficiency | A **verdict** (SUFFICIENT / NOT SUFFICIENT); **C-3 ≠ C-6** | C-6; PP-DEC-2 |
| Entitlement Creation | A **transition** (**C-5 ≠ C-7**) | C-7 |
| Quantity | **C-5** is *"a computed FACT"* — a magnitude has no objecthood | C-5 |
| Balance | *"a lifecycle STATE, **not a creation condition**"* | **C-8** |
| Consumption History | **C-8** cadence: *"After Creation; updated by consumption"* — consumption presupposes identity | C-8; SD-015 |
| Usability | **C-7 ≠ C-9**; a downstream lifecycle determination | C-9 |
| Financial Basis Version | **P-20** — version-aware **evaluation** is governed; version-aware **identity** is not | F1-Q5; **P-20** |
| Period / Offering | The period concept is `OPEN`; not established as the anchor | GD-1; §6.7 |

### 8.3 The Required Caveat — Preserved

> ### **"NOT identity anchor by this decision" does NOT mean those concepts can never participate in a future composite identity rule.**

**Stated precisely:**

| Statement | Meaning |
|---|---|
| "Financial Basis Version is NOT identity anchor **by this decision**" | This decision does not select the version as an identity anchor. It does **not** foreclose a future governance decision that includes the version in an identity rule. |
| "Period / Offering is NOT identity anchor **by this decision**" | Same — this decision does not select the period. It does **not** foreclose a future rule. |
| "Enrollment / Subject is the GOVERNED IDENTITY ANCHOR" | The anchor is settled by this decision. |

**This record does not create, foreclose, or prejudice any future composite identity governance.**

### 8.4 No Cardinality Inference From the Table

> **The table records which concepts are and are not the identity anchor. It records no cardinality.**
>
> **In particular, the final row does not state that the Enrollment / Subject context holds exactly one LessonEntitlement.**

---

## 9. Multiple Contributions

### 9.1 The Governing Statement

> ### **A subsequent financial contribution does NOT automatically create a new entitlement merely because the contribution is a distinct financial event.**

**Grounds:**

| # | Ground | Source |
|---|---|---|
| 1 | Financial accumulation does not establish entitlement identity | **C-3**; §6.4 |
| 2 | **MP-1** does not establish entitlement cardinality | §6.5 |
| 3 | **C-5 ≠ C-7** exists so that *"computed result would [not] automatically create entitlement without governed authorization"* | Business Semantics §4.2 |
| 4 | **GQ-PE-1 §6.3:** authorization is *"the applicable Enrollment entitlement-creation policy — **not** the Calculation result"* | GQ-PE-1 §6.3 |
| 5 | Neither UPDATE nor NEW is selected | §14 |

### 9.2 The Symmetric Prohibition

> **Likewise, this decision does NOT decide whether a subsequent contribution updates an existing entitlement, creates another entitlement, or follows another lifecycle model.**

**Grounds:**

| # | Ground |
|---|---|
| 1 | The lifecycle question is the broader GQ-PE-6 question, which **remains OPEN** (§13) |
| 2 | The mandatory separation **Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability** does not settle lifecycle |
| 3 | **P-17** — *"establishes or updates"* / *"creates or maintains"* are **transition descriptions** and do not independently ratify UPDATE |
| 4 | GQ-PE-1 §6.4 expressly excludes *"That entitlements survive a subsequent contribution as an update or a replacement (**GQ-PE-6 — OPEN**)"* |

### 9.3 What This Decision Does Contribute

| Contribution | Statement |
|---|---|
| The anchor is settled | A subsequent contribution does not change **which context** two observations are compared against |
| The lifecycle is not settled | Whether the observation at step 2 is an observation of **the same object** as at step 1, or of a **different object** within the same context, remains `OPEN — NOT GOVERNED` |

**This is the precise and only contribution of this decision to the multiple-contribution question.**

### 9.4 Status

> ### **That remains GQ-PE-6 lifecycle governance / downstream policy.**
>
> ### **UPDATE — NOT SELECTED.**
> ### **NEW — NOT SELECTED.**
> ### **REPLACE — NOT SELECTED.**

---

## 10. Consumption

### 10.1 The Separations Preserved

> ### **Identity ≠ Balance.**
>
> ### **Identity ≠ Consumption History.**

| Separation | Source |
|---|---|
| Balance is *"a lifecycle STATE, **not a creation condition**"* | **C-8** |
| Consumption **presupposes** an identified object — **C-8** defines balance *"on a LessonEntitlement record"*, and its cadence is *"After Creation; updated by consumption"* | C-8 |
| PRESENT / LATE decrement entitlement; EXCUSED preserves it | SD-015; SD-016; ADR-046 §15 Inv-3 / Inv-4 |
| Identity is **logically prior** to balance | C-8 |

### 10.2 The Scenario Preserved

```
1000 DA
  → 4 units
  → consume 2
  → balance 2
  → later contribution 500 DA
```

**Illustrative values (MAS-specific, INV-19):** Basis Amount 1750 DA · Unit Quantity 8 · Unit Value 218.75 DA · proportional calculation enabled (PC-DEC-1 = C).

| Dimension | Status |
|---|---|
| Financial Contribution | `GOVERNED` |
| Accumulated Contribution | `GOVERNED` — 1000 → 1500 |
| Calculation | `GOVERNED` — `floor(1500 / 218.75)` = **6 units** + 187.50 remainder |
| Sufficiency | `GOVERNED` — SUFFICIENT → SUFFICIENT |
| Entitlement Creation | `GOVERNED` as to **permission** |
| Quantity | `GOVERNED` — **both readings coincide** (remainders `125 + 62.50 = 187.50 < 218.75`) |
| **Identity** | ### **GOVERNED IDENTITY ANCHOR — the applicable Enrollment / Subject context** |
| **Balance** | ### `OPEN — NOT GOVERNED` |
| **Consumption History** | ### `OPEN — NOT GOVERNED` |
| Usability | `OPEN — NOT GOVERNED` |

### 10.3 What This Decision Determines and What It Does Not

> ### **This decision does NOT determine the resulting quantity or balance.**
>
> ### **It only establishes that the identity anchor remains the applicable Enrollment / Subject context.**

| Determined | Not determined |
|---|---|
| The anchor against which observations are compared | The resulting **quantity** |
| | The resulting **balance** |
| | Whether the 2 consumed units remain consumed |
| | Whether consumption history is preserved, superseded, or unaffected |

### 10.4 The Semantic Risk — Preserved

> ### **The previously identified semantic risk of restoring consumed entitlement through aggregate recalculation remains a lifecycle / quantity governance issue.**

| Field | Value |
|---|---|
| **Risk** | A recalculation from the accumulated aggregate could **restore already-consumed entitlement** |
| **Classification** | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |
| **Source of classification** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` §10.3; predecessor clarification |
| **Governed?** | **NOT GOVERNED** — no source prohibits it; none authorizes it |
| **Status after this decision** | ### **UNCHANGED — still `SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE`** |

> ### **This record does NOT resolve it.**
>
> **Declaring restoration prohibited would create a new governance rule — outside this record's authority.**

**Relationship to the identity decision.** The risk is a consequence of the **lifecycle and balance** decisions, not of the anchor. Under the selected anchor, whether a recomputed aggregate balance is the expression of one object or of several remains precisely the open question. **The anchor decision leaves the risk exactly where it was.**

---

## 11. Financial Basis Versioning

### 11.1 G-DEC-5 — Preserved

> ### **Financial pricing is effective-dated AND versioned.**

**G-DEC-5 = A (RATIFIED):** *"Pricing Configuration IS effective-dated AND versioned"* — *"(1) version history answering 'what changed?' and (2) effective start/end dates answering 'when does this configuration apply?'"*

### 11.2 The Governed Evaluation Principle — Preserved

> ### **The applicable Financial Basis version determines evaluation inputs.**

**From `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9 (F1-Q5), verbatim:**

> *"**Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.** This is a semantic requirement of **G-DEC-5**, not a new governance concept."*

### 11.3 Not Established by This Decision

> **This decision does NOT establish:**
>
> - **version as entitlement identity**
> - **cross-version accumulation**
> - **cross-version entitlement merging**
> - **cross-version carry-over**

| Item | Status |
|---|---|
| Version-aware **evaluation** | ### **GOVERNED** — a requirement of G-DEC-5 (F1-Q5) |
| Version-aware **aggregation** | ### `OPEN — NOT GOVERNED` |
| Version-aware **identity** | ### `OPEN — NOT GOVERNED` |
| Is the version the identity anchor? | ### **NO — not by this decision** (and not foreclosed for the future — §8.3) |

### 11.4 Related Register Items — Preserved

| Item | Status | Source |
|---|---|---|
| **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* | **`[D] OPEN`** — informed by **G-DEC-5 (effective dating)** | G-DEC §9.4 |
| **G-DEC-3:** Financial Basis *"detailed structure… require subsequent governance"* | `OPEN` | G-DEC §4.3 |
| **G-DEC-5:** version retention policy · effective dating granularity | **NOT DECIDED** | G-DEC §4.5 |

**These remain separate governance questions.**

---

## 12. Group / Subject Change

### 12.1 Group Change

> ### **No entitlement identity behavior is inferred beyond the selected Enrollment / Subject anchor.**

| Statement | Status | Source |
|---|---|---|
| *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment."* | APPROVED | ADR-046 §13 |
| *"Group transfer preserves remaining entitlement"* | **RATIFIED** | ADR-046 §15 **Inv-5** (SD-031) |
| **SD-032: Group transfer preserves enrollment** | ### **CONFIRMED (RATIFIED — ADR-029)** | ADR-029 |
| SD-031: Group Change Transfers Entitlement | CONFIRMED / **RATIFICATION NEEDED** | `STUDY_DUES_BUSINESS_TRUTH.md` |

**What this decision contributes, and what it does not:**

| Determined | Not determined |
|---|---|
| The identity anchor is the Enrollment / Subject context — and group change is *"within Enrollment boundary"*, so the anchor is undisturbed | Whether **entitlement identity** itself is preserved |
| The **enrollment** is preserved (SD-032 / ADR-029 — RATIFIED) | Whether a multi-object holding, if one exists, transfers wholesale |
| | Whether the pricing configuration change accompanying a group change interacts with the anchor |

> **The governed statement preserves the ENROLLMENT. It does not state that entitlement identity is preserved.** The two are kept distinct, and no inference is drawn.

**Group-change identity behavior: `OPEN — NOT GOVERNED`.**

### 12.2 Subject Change — The Provenance Tension, Preserved

> ### **The existing provenance tension is preserved.**
>
> ### **It is NOT reconciled.**
>
> ### **Neither source is modified.**

| Statement | Text | Source | Status |
|---|---|---|---|
| **A** | *"Subject change transfers applicable entitlement"* | ADR-046 §15 **Inv-6** | ### **RATIFIED** |
| **B** | *"Subject change is within Enrollment boundary. Entitlement transfer follows enrollment subject lifecycle. Price difference (SD-034) may require Finance integration. **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 §13 | APPROVED |
| **C** | SD-033: Subject Change Transfers Applicable Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| **D** | ### ***"Subject change = new enrollment"*** | `STUDY_DUES_BUSINESS_TRUTH.md` (**SD-035**) | ### **CONFIRMED (IMPLEMENTED)** |
| **E** | SD-034: subject change may require a price difference payment — *"exact mechanism is GOVERNANCE REQUIRED"* | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **GOVERNANCE REQUIRED** |

**The tension, stated exactly.**

> **A** says the entitlement **transfers** — continuity of the object across the change.
> **D** says the change **is a new enrollment** — the anchor's own subject/enrollment context is replaced.
>
> **Both are governed statements, and they point in opposite directions.**

### 12.3 Relationship to the Selected Anchor

| Observation | Note |
|---|---|
| The selected anchor is the **Enrollment / Subject context** | — |
| **SD-035** states a subject change **is a new enrollment** | If so, the anchor's context **changes** at a subject change |
| **ADR-046 Inv-6** (RATIFIED) states the entitlement **transfers** | If so, the entitlement **persists** across the change |

> **This decision does not resolve the tension.** Selecting the anchor does not determine the identity consequence of a subject change, because the tension concerns **whether the anchor's own context is replaced**.

### 12.4 Classification

> ### **State that the identity consequence of subject change requires separate governance where necessary.**
>
> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**Recorded as provenance finding P-24.** **Preserved — not reconciled.**

### 12.5 No Transfer Rule Created

> **This record creates no transfer rule.**
>
> **It creates no group-change identity rule and no subject-change identity rule.**

---

## 13. GQ-PE-6 Status

### 13.1 The Precise Distinction — Mandatory

> ### **This Decision Record resolves ONLY: "Identity Anchor".**
>
> ### **Identity Anchor Decision = RESOLVED**
>
> ### **GQ-PE-6 lifecycle consequence = REMAINS OPEN**

### 13.2 The Corpus Definition of GQ-PE-6

**The existing corpus defines GQ-PE-6 as the broader UPDATE / NEW / REPLACE question.**

From `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md`:

> **### GQ-PE-6: When subsequent payments complete the basis, does existing entitlement UPDATE or is a NEW entitlement created?**
>
> *"**Context:** If a student pays 1000 DA, gets 4 lessons (GQ-PE-1 = YES), then pays 750 DA to complete the 1750 DA basis: Do the original 4 units remain + 4 new units are added (UPDATE)? Or is the original 4 units replaced by 8 units (REPLACE)? Or is a NEW 8-unit entitlement created alongside the 4-unit one?"*
>
> *"**This affects:** Entitlement balance calculation · Consumption tracking · Carry-over semantics"*
>
> *"**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution)."*

> ### **The corpus definition of GQ-PE-6 IS the broader UPDATE / NEW / REPLACE question.**

### 13.3 The Resulting Status — Per the Mandatory Distinction

| Item | Status |
|---|---|
| **GQ-PE-6** | ### **OPEN** |
| **Identity Anchor sub-question** | ### **RESOLVED** |

**Because the corpus defines GQ-PE-6 as the broader UPDATE / NEW / REPLACE question, GQ-PE-6 itself is not closed by this Decision Record.**

> ### **This Decision Record does NOT claim that GQ-PE-6 as a whole is closed.**

### 13.4 GQ-PE-6 Prerequisites — Unchanged

| Declared prerequisite | Status |
|---|---|
| **GQ-PE-1 = YES** | ### **SATISFIED — RATIFIED 2026-10-03** |
| **MP-1 (cumulative contribution)** | ### **SATISFIED — DECIDED (MP-1 = B)** |

> **GQ-PE-6 has no unmet prerequisite. The identity anchor resolution does not change this.**

### 13.5 What the Identity Anchor Resolution Changes in GQ-PE-6

| Aspect | Before | After |
|---|---|---|
| The context against which two observations are compared | Undefined | **The applicable Enrollment / Subject context** |
| The lifecycle model (UPDATE / NEW / REPLACE) | **NOT SELECTED** | ### **NOT SELECTED — UNCHANGED** |
| Whether a subsequent contribution creates a new entitlement | `OPEN` | ### **`OPEN` — UNCHANGED** |
| Cardinality within the anchor | `OPEN` | ### **`OPEN` — UNCHANGED** |

> **The identity anchor resolution narrows GQ-PE-6's scope. It does not close it.**

---

## 14. UPDATE / NEW / REPLACE

### 14.1 Explicit Record

> ### **UPDATE = NOT SELECTED**
>
> ### **NEW = NOT SELECTED**
>
> ### **REPLACE = NOT SELECTED**

### 14.2 The Mandatory Statement

> ### **Identity Anchor resolution does not select a lifecycle model.**
>
> ### **No lifecycle behavior may be inferred from the identity decision.**

### 14.3 Why the Two Are Independent

The three formulations are **verbs**. Each verb takes an **object**. A lifecycle model states **what happens to that object**.

| Formulation | Its claim | What the claim presupposes |
|---|---|---|
| **UPDATE** | *"Existing entitlement is updated"* | That there is a determinable existing entitlement |
| **NEW** | *"A new entitlement is created"* | That "new" is distinguishable from "existing" |
| **REPLACE** | *"The existing entitlement is replaced"* | A determinable existing entitlement, **and** that "replaced" is distinguishable from "updated" |

**This decision establishes the context in which "existing" and "new" are determined. It does not determine when either applies.**

**The logical relation:**

```
     IDENTITY ANCHOR          ←  RESOLVED by this Decision Record
     D — Enrollment / Subject
              │
              │  establishes the context in which
              │  "the same entitlement" vs "a different entitlement" is determined
              ▼
     ┌────────────────────┐
     │  LIFECYCLE MODEL   │   ←  NOT SELECTED
     │  UPDATE / NEW /    │      remains GQ-PE-6
     │  REPLACE           │
     └────────────────────┘
```

**The upper node is resolved. The lower node is untouched.**

### 14.4 Additional REPLACE Status — Preserved

> **REPLACE is not semantically defined in current governance**, independent of the identity anchor.

**REPLACE would require clarification even now that the anchor is settled.** Whether REPLACE is a distinct semantic model, an UPDATE variant, or a representation remains `OPEN — NOT GOVERNED`; representation is separately assigned to **Technical Design** (ADR-046 §16).

### 14.5 No Lifecycle Rule Created

> **This Decision Record creates no entitlement lifecycle rule.**
>
> **No new lifecycle rule is introduced, implied, or authorized.**

---

## 15. GQ-PE-8

### 15.1 Status Preserved

> ### **GQ-PE-8 = OPEN**

| Field | Value |
|---|---|
| Question | *"If partial entitlement is governed, what happens to the Concept of 'Entitlement Balance' (C-8)?"* |
| Source | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` |
| Body evidence | *"Initial balance = calculated units from first payment; Subsequent payment = balance may increase (**GQ-PE-6**); Attendance = balance decreases (SD-015); Carry-over = balance persists across periods (SD-022)."* |
| Governance question | *"Is Entitlement Balance a single cumulative number? Or is it tracked per-payment (each payment creates its own entitlement)?"* |
| **Status** | ### **OPEN** |

### 15.2 Dependency — Preserved, Not Reversed

```
GQ-PE-6  →  GQ-PE-8
        SOFT
```

| Field | Value |
|---|---|
| From | **GQ-PE-6** |
| To | **GQ-PE-8** |
| Type | ### **SOFT** |
| Evidence | GQ-PE-8's body: *"**Subsequent payment = balance may increase (GQ-PE-6)**"* |
| Direction | ### **GQ-PE-6 → GQ-PE-8. The reverse is not evidenced.** |
| Source | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` SOFT-1 |

> ### **The direction is preserved. It is NOT reversed.**

### 15.3 Prohibitions

> ### **This record does NOT claim GQ-PE-8 is resolved.**
>
> ### **This record does NOT reverse the dependency.**
>
> ### **This record does NOT create a new dependency.**

### 15.4 Bounded Observation — Recorded, Not an Edge

| Observation | Note |
|---|---|
| The identity anchor resolution **narrows** GQ-PE-8's option space | GQ-PE-8's second candidate formulation — *"Or is it tracked per-payment (each payment creates its own entitlement)?"* — presupposes the GQ-PE-6 lifecycle answer, which remains open |
| This is a **consequence of sequencing**, not a dependency edge | It does not reverse the direction; it does not make GQ-PE-8 a prerequisite of anything |
| **No new edge is created** | The authoritative dependency map is preserved unaltered |

### 15.5 Balance Semantics — Not Established

> **This decision does not establish balance semantics.**
>
> **No balance rule is created. No balance representation is selected.**

---

## 16. Implementation Boundary

### 16.1 Authorization Status

> ### **Implementation Authorization: `NOT AUTHORIZED`**
>
> ### **Technical Design Authorization: `NOT AUTHORIZED`**

### 16.2 This Decision Does Not Authorize

| # | Not authorized |
|---|---|
| 1 | database schema |
| 2 | ORM models |
| 3 | API changes |
| 4 | event changes |
| 5 | migrations |
| 6 | UI |
| 7 | tests |
| 8 | implementation |

> ### **No implementation.**

### 16.3 Governing Principle — Preserved

> **From `I-004_GDEC_RATIFICATION_DECISION.md` §10, verbatim:**
>
> ### *"Implementation authorization is NOT implied by architecture approval or governance ratification. A decision that is ratified or approved does not authorize implementation. Implementation requires a separate, explicit authorization act."*

**This decision is a governance ratification. It does not authorize implementation.**

### 16.4 Implementation Gates Unchanged

| Gate | Status |
|---|---|
| I-004 implementation authorization | ### **NOT GRANTED** |
| GD-1 (billing cadence) — required before implementing carry-over mechanics and entitlement balance computation | **UNRESOLVED** |
| SD-026 (fee → entitlement mapping) — required before implementing entitlement creation logic | **Business Truth OPEN / Formal Governance OPEN** |
| SD-017 — required before implementing consumption logic for ABSENT | **OPEN** |
| Any code modification | ### **NOT AUTHORIZED** |

**None of these gates is affected, advanced, or satisfied by this Decision Record.**

---

## 17. Provenance

### 17.1 Preservation Discipline

> **All existing provenance findings are preserved.**
>
> **None is rewritten. No unrelated historical contradiction is reconciled.**

### 17.2 P-14 — P-26 Preserved

| # | Item | Classification | Preserved |
|---|---|---|---|
| **P-14** | Sequential interaction model (`I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1) | **PROVENANCE CONTRADICTION** | ✅ |
| **P-15** | `[D] BLOCKED` sufficiency predicate (same doc §11.2) | **HISTORICAL** | ✅ |
| **P-16** | Remainder accumulation vs preservation (same doc §9.2) | **UNRESOLVED** | ✅ |
| **P-17** | Maintenance verbs — *"establishes or updates"* / *"creates or maintains"* | ### **PROVENANCE CONTRADICTION** | ✅ |
| **P-18** | SD-026 OPEN vs ratified calculation | **UNRESOLVED** | ✅ |
| **P-19** | Financial accumulation identity vs entitlement identity | **UNRESOLVED SEMANTIC GAP** | ✅ |
| **P-20** | Governed version evaluation vs ungoverned version identity | ### **UNRESOLVED** | ✅ |
| **P-21** | Session Ledger arithmetic non-conservation | **PROVENANCE CONTRADICTION** | ✅ |
| **P-22** | Unit type configurability vs *"entitlement is a session count"* | **PROVENANCE CONTRADICTION** | ✅ |
| **P-23** | Superseded open-item registers | **HISTORICAL — superseded in substance** | ✅ |
| **P-24** | Subject change: transfer vs new enrollment | ### **PROVENANCE CONTRADICTION** | ✅ |
| **P-25** | Identity-titled corpus section does not define LessonEntitlement identity | ### **UNRESOLVED — ABSENCE** | ✅ |
| **P-26** | Citation scope in a duplicate-entitlement invariant | ### **UNRESOLVED — CITATION SCOPE** | ✅ |

**Thirteen provenance findings preserved. Zero reconciled. Zero source artifacts rewritten.**

### 17.3 P-17 — Preserved in Full

> ### **"establishes or updates" / "creates or maintains" are TRANSITION DESCRIPTIONS and do NOT independently ratify UPDATE.**

| # | Location | Text | Layer |
|---|---|---|---|
| 1 | **C-7** | *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy."* | CONCEPT DEFINITION |
| 2 | **GQ-PE-1 record §6.1** | *"A governed transition that **establishes or updates** LessonEntitlement …"* | DECISION RECORD |
| 3 | **ADR-046 §13** | *"…and **creates or maintains** entitlement."* | APPROVED ADR |

**Supporting evidence that no UPDATE ratification occurred:**

| # | Reason | Source |
|---|---|---|
| 1 | C-7 limits its own scope: *"The exact authorization condition … **is not decided by this proposal**."* | C-7 |
| 2 | GQ-PE-1 §6.4 excludes it: *"…**as an update or a replacement** (**GQ-PE-6 — OPEN**)"* | GQ-PE-1 §6.4 |
| 3 | ADR-046 §16 lists the integration contract as **NOT YET** | ADR-046 §16 |
| 4 | ADR-046 §13: the mechanism *"**is NOT decided by ADR-046**"* | ADR-046 §13 |
| 5 | ADR-046 §13: does *"NOT assume an event named `PaymentValidityConfirmed`"* | ADR-046 §13 |

> ### **A verb is not a model.**

**This Decision Record does not change P-17's status. The maintenance verbs remain transition descriptions.**

### 17.4 P-20 — Preserved

> ### **Version-aware evaluation is governed; version-aware identity is not.**

| Layer | Status |
|---|---|
| Version-aware **evaluation** | ### **GOVERNED** — a semantic requirement of G-DEC-5 (F1-Q5) |
| Version-aware **aggregation** | ### `OPEN — NOT GOVERNED` |
| Version-aware **identity** | ### `OPEN — NOT GOVERNED` |

**This Decision Record does not resolve P-20.** §11.3 records its status as unchanged.

### 17.5 P-24 — Preserved

> ### **The subject-change tension remains unresolved.**

ADR-046 §15 **Inv-6** (RATIFIED) — *"Subject change transfers applicable entitlement"*.
**SD-035** (CONFIRMED / **IMPLEMENTED**) — *"Subject change = new enrollment"*.

> ### **Not reconciled. Neither source modified.**
>
> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.**

**This Decision Record does not resolve P-24.** §12.4 records its status as unchanged.

### 17.6 P-25 — Preserved

> ### **The identity-titled corpus section does not define LessonEntitlement identity.**

`STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11.1 — *"Conceptually Required Identities"* — enumerates **Enrollment · Subject Enrollment · FinancialContract · Invoice · Payment** and **omits LessonEntitlement**.

| Note | Statement |
|---|---|
| Status | **UNRESOLVED — ABSENCE** |
| Relationship to this decision | The Project Owner's decision supplies the anchor that §11.1 does not. **P-25 remains a provenance finding about the corpus, not a statement about the decision.** |
| Resolution by this record? | ### **NO** — the corpus is unchanged |

### 17.7 P-26 — Preserved

> ### **The citation-scope finding remains provenance, not a new decision.**

`STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §13 row 9 — *"Payment must not create duplicate entitlement | **SD-015 (implicit)** | Enrollment must process idempotently"* — cites a source decision about **attendance consumption** for a **payment** invariant.

| Note | Statement |
|---|---|
| Status | **UNRESOLVED — CITATION SCOPE** |
| Resolution by this record? | ### **NO** |
| Effect of this decision | **None.** The anchor decision does not supply the missing decision-record basis. |

---

## 18. Decision Record History

### 18.1 Decision Record

| Field | Value |
|---|---|
| **Decision Authority** | **Project Owner — Operative Architecture Authority** |
| **Authority basis** | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| **Decision** | ### **D — ENROLLMENT / SUBJECT** |
| **Decision Date** | ### **2026-10-08** |
| **Decision Status** | ### **DECIDED / RATIFIED BY PROJECT OWNER** |
| **Implementation** | ### **NOT AUTHORIZED** |
| **Source semantic preparation** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` |

### 18.2 Decision Date Basis

> **The decision date recorded is 2026-10-08 — the date of the Project Owner's explicit selection in the current governance process.**
>
> **No date has been invented.** The date is taken from the decision context in which this record was created.

### 18.3 Prior Related Decisions — Unchanged

| Decision | Status | Date |
|---|---|---|
| **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** | RATIFIED | 2026-10-03 |
| **GQ-PE-1 = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT** | RATIFIED | 2026-10-03 |
| **MP-1 = B (CUMULATIVE CONTRIBUTION)** | DECIDED | — |
| **Decision 0 = PATH B** | DECIDED | — |
| **SD-026-D-1..D-4** | DECIDED | 2026-09-20 / 2026-09-21 |
| **G-DEC-1..G-DEC-5** | RATIFIED | — |
| **ADR-046 · ADR-047 A1/B1/C1/D1** | APPROVED | — |

> **None of the above is reopened, modified, or superseded by this Decision Record.**

### 18.4 Decision Provenance

| Field | Value |
|---|---|
| Decision provenance | Project Owner explicit selection of Identity Anchor = **D — Enrollment / Subject** |
| Presented options | The six candidate anchors analysed in `I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` §5 |
| Selection | **D — Enrollment / Subject** |
| Re-opened by this record? | ### **NO** |

---

## 19. Preservation Verification

### 19.1 Source Artifacts — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No existing governance source modified | ✅ **VERIFIED** |
| 2 | No ADR modified (ADR-046) | ✅ **VERIFIED** |
| 3 | No ADR modified (ADR-047) | ✅ **VERIFIED** |
| 4 | No governance decision record modified (GQ-PE-1 · GQ-PE-2 · SD-026-D) | ✅ **VERIFIED** |
| 5 | No GDEC artifact modified | ✅ **VERIFIED** |
| 6 | No Integration Contract source modified | ✅ **VERIFIED** |
| 7 | No Study Dues governance artifact modified | ✅ **VERIFIED** |
| 8 | No Finance governance artifact modified | ✅ **VERIFIED** |
| 9 | No frozen governance artifact modified | ✅ **VERIFIED** |
| 10 | No source artifact rewritten to reconcile a provenance finding | ✅ **VERIFIED** |

### 19.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No code modified | ✅ **NONE** |
| 2 | No schema modified | ✅ **NONE** |
| 3 | No migration modified | ✅ **NONE** |
| 4 | No API modified | ✅ **NONE** |
| 5 | No UI modified | ✅ **NONE** |
| 6 | No tests modified | ✅ **NONE** |
| 7 | No existing tracked file modified to clean up unrelated issues | ✅ **NONE** |

### 19.3 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` | **CREATED** |
| 2 | — | ### **No other file was created.** |

### 19.4 Additional Preservation Statements

| # | Statement | Result |
|---|---|---|
| 1 | GQ-PE-1 unchanged | ✅ CONFIRMED |
| 2 | GQ-PE-2 unchanged | ✅ CONFIRMED |
| 3 | MP-1 unchanged | ✅ CONFIRMED |
| 4 | Decision 0 = PATH B unchanged | ✅ CONFIRMED |
| 5 | PC-DEC-1..4 unchanged | ✅ CONFIRMED |
| 6 | PP-DEC-1..3 unchanged | ✅ CONFIRMED |
| 7 | SD-026-D-1..4 unchanged | ✅ CONFIRMED |
| 8 | G-DEC-1..5 unchanged | ✅ CONFIRMED |
| 9 | Dependency GQ-PE-6 → GQ-PE-8 preserved as SOFT, not reversed | ✅ CONFIRMED |
| 10 | No new dependency created | ✅ CONFIRMED |
| 11 | No cardinality rule created | ✅ CONFIRMED |
| 12 | No quantity rule created | ✅ CONFIRMED |
| 13 | No balance rule created | ✅ CONFIRMED |
| 14 | No consumption rule created | ✅ CONFIRMED |
| 15 | No period / version identity rule created | ✅ CONFIRMED |
| 16 | No lifecycle rule created | ✅ CONFIRMED |
| 17 | No transfer rule created | ✅ CONFIRMED |
| 18 | No ownership invented | ✅ CONFIRMED |
| 19 | Provenance findings preserved, not reconciled | ✅ CONFIRMED |
| 20 | No implementation or Technical Design authorized | ✅ CONFIRMED |

---

## 20. Prohibited Language Constraint

### 20.1 Constraint

The prohibited vocabulary — the superlative terms, the preference terms, and the ranking terms — is **not used as a recommendation or ranking mechanism** in this record.

### 20.2 Result

| Finding | Result |
|---|---|
| Non-negated occurrences used as a recommendation or ranking mechanism | ### **ZERO** |
| D described as best / preferred / superior / recommended | ### **NO** |
| D described as the Project Owner's **selected** decision | ### **YES — as recorded** |

### 20.3 Statement

> ### **D — Enrollment / Subject is not described as best, preferred, superior, or recommended.**
>
> ### **It is the Project Owner's selected decision.**

---

## 21. Final State

### 21.1 Final Governance State

| Item | State |
|---|---|
| **Identity Anchor** | ### **D — ENROLLMENT / SUBJECT** |
| **Identity Anchor Decision** | ### **RESOLVED** |
| **GQ-PE-6** | ### **OPEN** — its broader lifecycle question remains unresolved |
| **UPDATE** | ### **NOT SELECTED** |
| **NEW** | ### **NOT SELECTED** |
| **REPLACE** | ### **NOT SELECTED** |
| **GQ-PE-8** | ### **OPEN** |
| **GQ-PE-6 → GQ-PE-8** | ### **SOFT** |
| **Technical Design** | ### **NOT AUTHORIZED** |
| **Implementation** | ### **NOT AUTHORIZED** |

### 21.2 Not Created

| # | Not created |
|---|---|
| 1 | **No new lifecycle rule created.** |
| 2 | **No cardinality rule created.** |
| 3 | **No quantity rule created.** |
| 4 | **No balance rule created.** |
| 5 | **No consumption rule created.** |
| 6 | **No period / version identity rule created.** |
| 7 | **No carry-over rule created.** |
| 8 | **No transfer rule created.** |
| 9 | **No contribution-lineage rule created.** |
| 10 | **No usability policy created.** |

### 21.3 Cardinality — Final Restatement

> ### **Do NOT interpret: `Enrollment / Subject = exactly one LessonEntitlement`.**
>
> ### **That is NOT decided.**
>
> ### **Cardinality remains a separate governance question.**

### 21.4 Closing Statement

> ### **Identity Anchor: D — ENROLLMENT / SUBJECT**
> ### **Identity Anchor Decision: RESOLVED**
> ### **GQ-PE-6: OPEN**
> ### **UPDATE / NEW / REPLACE: NOT SELECTED**
> ### **GQ-PE-8: OPEN**
> ### **GQ-PE-6 → GQ-PE-8: SOFT**
> ### **Technical Design: NOT AUTHORIZED**
> ### **Implementation: NOT AUTHORIZED**

> **This decision establishes the identity anchor only. It does not establish entitlement cardinality, quantity, balance, consumption, contribution aggregation behavior, carry-over behavior, period identity, Financial Basis version identity, or lifecycle behavior.**

---

## 22. Output Record

### 22.1 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` | **CREATED** |

| Check | Result |
|---|---|
| Additional files created | ### **NONE** |
| Existing files modified | ### **NONE** |

### 22.2 Status Record

| Field | Value |
|---|---|
| **Revision** | **1.0** |
| **Status** | ### **DECIDED / RATIFIED BY PROJECT OWNER** |
| **Decision** | ### **D — ENROLLMENT / SUBJECT** |
| **Decision Date** | **2026-10-08** |
| **Identity Anchor Decision** | ### **RESOLVED** |
| **GQ-PE-6** | ### **OPEN** |
| **GQ-PE-8** | ### **OPEN** |
| **Technical Design** | ### **NOT AUTHORIZED** |
| **Implementation** | ### **NOT AUTHORIZED** |

---

**END OF DOCUMENT**

**Document Type:** Governance Decision Record
**Revision:** 1.0
**Decision:** **D — ENROLLMENT / SUBJECT**
**Identity Anchor Decision:** **RESOLVED**
**Status:** **DECIDED / RATIFIED BY PROJECT OWNER**
**Decision Date:** **2026-10-08**
**Decision Authority:** Project Owner — Operative Architecture Authority
**GQ-PE-6:** **OPEN**
**GQ-PE-8:** **OPEN**
**Technical Design:** **NOT AUTHORIZED**
**Implementation:** **NOT AUTHORIZED**
