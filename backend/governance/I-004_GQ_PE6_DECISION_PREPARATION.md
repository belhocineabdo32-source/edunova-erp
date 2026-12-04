# I-004 — GQ-PE-6 DECISION PREPARATION

## Subsequent Contribution: UPDATE vs NEW ENTITLEMENT

**Document Type:** Governance Decision Preparation
**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**Date:** 2026-10-03
**Authority:** Prepared for the Project Owner — Operative Architecture Authority
**Subject:** GQ-PE-6 — subsequent contribution: UPDATE existing entitlement vs NEW entitlement

---

## 0. Status Declaration

This document is a **decision preparation artifact**. It prepares the decision space for the Project Owner's GQ-PE-6 decision.

It does **NOT**:

- make the GQ-PE-6 decision
- select, rank, or recommend an option or a model
- ratify UPDATE
- ratify NEW
- modify GQ-PE-1
- modify GQ-PE-2
- modify GQ-PE-8
- modify ADR-046
- modify ADR-047
- modify the Integration Contract source
- authorize Technical Design
- authorize implementation
- modify code, schema, API, UI, tests, or migrations

**No decision has been made. GQ-PE-6 remains OPEN.**

---

## 1. Question

### 1.1 Formal Question Statement

> **When a subsequent financial contribution is allocated to the same Financial Basis after Lesson Entitlement has already been created, should the resulting entitlement state:**
>
> **A.** **UPDATE** the existing entitlement state,
>
> **B.** **CREATE A NEW** entitlement,
>
> **or**
>
> **C.** **require another governed semantic model?**

**No option is selected in this document.**

### 1.2 Source Formulation of the Question

The question originates in `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §10, GQ-PE-6:

> **GQ-PE-6:** When subsequent payments complete the basis, does existing entitlement UPDATE or is a NEW entitlement created?

The source's own worked illustration:

> If a student pays 1000 DA, gets 4 lessons (GQ-PE-1 = YES), then pays 750 DA to complete the 1750 DA basis:
> - Do the original 4 units remain + 4 new units are added (UPDATE)?
> - Or is the original 4 units replaced by 8 units (REPLACE)?
> - Or is a NEW 8-unit entitlement created alongside the 4-unit one?

The source records that this affects: entitlement balance calculation · consumption tracking · carry-over semantics.

Source-declared dependencies: **"GQ-PE-1 = YES, MP-1 (cumulative contribution)."**

### 1.3 What the Question Is Really Asking

Stripped of illustration, the question is about **entitlement identity across multiple qualifying contributions**:

| Sub-question | Nature |
|---|---|
| How many LessonEntitlement instances exist after N qualifying contributions to one Financial Basis? | **Identity / arity** |
| Does entitlement quantity accumulate in one place or across several? | **Identity / arity** |
| Is entitlement traceable to the contribution that produced it? | **Lineage** |
| Does the answer change once some entitlement has been consumed? | **Lifecycle interaction** |

### 1.4 What the Question Is Not Asking

| Not asked by GQ-PE-6 | Where it belongs |
|---|---|
| Whether a partial contribution may create entitlement at all | **DECIDED** — GQ-PE-1 |
| What makes a contribution sufficient | **DECIDED** — GQ-PE-2 |
| Whether the entitlement balance is one number or tracked per payment | GQ-PE-8 — **OPEN** |
| Whether the created entitlement is usable | Usability policy — **OPEN** |
| Where a monetary remainder is stored or who owns it | Remainder ownership — **OPEN** |
| What happens when the contribution exceeds the basis | Cap / overpayment — **OPEN** |
| How any of this is represented technically | Technical Design — **NOT AUTHORIZED** |

### 1.5 Term Mapping — Source Formulations vs Task Options

The source enumerates **three** formulations. The task enumerates **three** options (A / B / C). The two sets are **not** in one-to-one correspondence. The mapping is recorded to prevent misreading:

| Source formulation | Task option | Note |
|---|---|---|
| "the original 4 units remain + 4 new units are added" | **A — UPDATE** (one reading) | Increasing a single entitlement's quantity |
| "the original 4 units are replaced by 8 units" | **no direct option** | **REPLACE is a distinct formulation.** It is a change-of-quantity on the *same* identity, but it is neither pure addition nor pure creation. |
| "a NEW 8-unit entitlement is created alongside the 4-unit one" | **B — CREATE NEW** (one reading) | Multiple identities co-existing |
| — | **C — another governed semantic model** | The task's residual option; the source has no equivalent |

**Two consequences are recorded, not resolved:**

1. **REPLACE has no task option letter.** It is preserved here as a third source formulation. This document does not decide whether REPLACE is a variant of A, a variant of B, or its own model. That determination is part of the GQ-PE-6 decision space.
2. **"UPDATE" is used in the source to mean *increase*.** Section 8 analyses a wider semantic range for "update" — including balance modification and merge — because the source does not fix the term.

### 1.6 Term Mapping — This Document's Models Are Not Other Documents' Models

**Caution.** The labels **Model A / Model B / Model C** appear elsewhere in the corpus with entirely different meanings. They are **not** the same objects:

| Label | Where | Means |
|---|---|---|
| Model A / B / C | `I-004_SP_DECISION_1_PREPARATION.md` | Candidate **Sufficiency Predicate** models (FULL-BASIS-SATISFIED / ENTITLEMENT-CREATING-CONTRIBUTION / HYBRID) |
| Model A / B / C | `I-004_PARTIAL_..._GOVERNANCE.md` §9 and §10 GQ-PE-10 | The same Sufficiency Predicate candidate models |
| **Model A / B / C** | **This document, §13** | Candidate **subsequent-contribution entitlement models** (UPDATE / NEW / accumulated-then-policy) |

None of the Sufficiency Predicate models is reopened or reinterpreted here. In particular, the Sufficiency Predicate "Model B" recorded as **semantically conflicted** in the source is a different object from this document's Model B, which is **not** recorded as conflicted.

---

## 2. Source Review

### 2.1 Artifacts Inspected

All artifacts were inspected **read-only**. None was modified.

| # | Artifact | Role in this preparation |
|---|---|---|
| 1 | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | Dependency baseline for GQ-PE-6 (Q-06) |
| 2 | `I-004_GQ_PE1_DECISION_RECORD.md` | Ratified boundary for Entitlement Creation |
| 3 | `I-004_GQ_PE2_DECISION_RECORD.md` | Ratified Family 1 Sufficiency Predicate |
| 4 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | Origin of GQ-PE-6; C-1…C-12 concept set; §9 scenario matrix |
| 5 | `I-004_SD026-D_DECISION_RECORD.md` | Deferment vehicle for non-standard entitlement paths |
| 6 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | PC-DEC / PP-DEC consistency; interaction model |
| 7 | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | §16 #3 three-dimension model |
| 8 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Entitlement ownership and lifecycle |
| 9 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | A1 / B1 / C1 / D1; deferred governance register |
| 10 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | SD-012, SD-015, SD-016, SD-022, SD-023, SD-026, SD-031, SD-033 |
| 11 | `I-004_DECISION_0_BOARD_DECISION.md` | No-dependency statement on SD-026-D sub-cases |

### 2.2 Relevant Ratified Baseline

**Entitlement-creation family:**

- **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** (RATIFIED 2026-10-03)
- **GQ-PE-1 = PARTIAL CONTRIBUTION CREATES ENTITLEMENT** (RATIFIED 2026-10-03)

**Financial accumulation:**

- **MP-1 = B (CUMULATIVE CONTRIBUTION)** — payments allocated to the same Financial Basis are accumulated as a governed financial contribution
- SD-026-D-1 = C · SD-026-D-2 = D · SD-026-D-3 = D · SD-026-D-4 = B

**Proportional calculation and partial payment:**

- PC-DEC-1 = C · PC-DEC-2 = B · **PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER** · PC-DEC-4 = D
- PP-DEC-1 = MODEL-C · PP-DEC-2 = C · PP-DEC-3 = C

**Configuration:**

- G-DEC-1 = C · G-DEC-2 = B · G-DEC-3 = A · G-DEC-4 = B · G-DEC-5 = A

**Architectural:**

- Decision 0 = PATH B
- ADR-046 — Enrollment owns LessonEntitlement (RATIFIED / APPROVED)
- ADR-047 — A1 / B1 / C1 / D1 (RATIFIED; D1 = deferment vehicle)

### 2.3 The Two Concept Sets Used Throughout

From `I-004_PARTIAL_..._GOVERNANCE.md` §4.1 — reproduced here because GQ-PE-6 sits precisely at the boundary between them:

| Concept | Definition (abbreviated) | Owner |
|---|---|---|
| **C-3** Accumulated Contribution | The sum of all allocated Financial Contributions to a specific Financial Basis. **A financial FACT, not an entitlement determination.** | Finance (MP-1) |
| **C-4** Calculation | The governed computation of entitlement quantity from the Accumulated Contribution and the applicable Group configuration. May include proportional calculation where institutionally enabled. | Enrollment |
| **C-5** Calculated Entitlement Quantity | The result of Calculation: N complete units + monetary remainder. **A computed FACT, not a sufficiency determination.** | Enrollment |
| **C-6** Sufficiency | The governed condition under which the Accumulated Contribution is considered sufficient for entitlement creation. **A separate governance DETERMINATION, not derived from Calculation.** | Enrollment (PP-DEC-2) |
| **C-7** Entitlement Creation | A governed Enrollment transition that establishes **or updates** LessonEntitlement according to the applicable entitlement-creation policy. | Enrollment (ADR-046) |
| **C-8** Entitlement Balance | The current number of unconsumed entitlement units **on a LessonEntitlement record**. **A lifecycle STATE, not a creation condition.** | Enrollment (ADR-046) |
| **C-9** Usability | The downstream determination of whether an entitlement unit may be consumed. | Enrollment + Attendance |
| **C-12** Monetary Remainder | The fractional monetary value preserved when Calculation floors to complete units (PC-DEC-3). | Finance/Enrollment (pending ownership governance) |

### 2.4 Mandatory Separations (Binding Inputs, Not Questions)

| Separation | Established By |
|---|---|
| Accumulated Contribution ≠ Sufficiency | SD-026-D-1, PP-DEC-2 |
| Calculation ≠ Sufficiency | SD-026-D-2 (RATIFIED) |
| Calculated Quantity ≠ Entitlement Creation | SD-026-D-2, PP-DEC-2 |
| Sufficiency ≠ Usability | ADR-046, PP-DEC-2 |
| Monetary Remainder ≠ Calculated Quantity | PC-DEC-3 |

### 2.5 Preserved Provenance Contradictions

Per instruction, historical and contradictory wording is **classified, not silently reconciled**.

| ID | Location | Inconsistency | Disposition |
|---|---|---|---|
| **P-14** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 | The interaction model is **sequential**: `Payment → Finance fact → Enrollment policy → Proportional Calculation → Entitlement Quantity → Sufficiency Predicate → Usability / Access`. This (a) places **Calculation before Sufficiency**, contradicting SD-026-D-2 = D (SUFFICIENCY-INDEPENDENT CALCULATION) and the Rev 1.1+ parallel model; and (b) places **Sufficiency directly before Usability**, with **no Entitlement Creation node**, which the mandatory separation C-6 ≠ C-9 forbids. | **PRESERVED — NOT OVERWRITTEN.** Not reconciled here. |
| **P-15** | Same doc §11.2 | `I-004 sufficiency predicate \| [D] BLOCKED \| Blocked by SD-026-D` | **PRESERVED.** Stale: SD-026-D was decided, and GQ-PE-2 now supplies the predicate. Not corrected here. |
| **P-16** | Same doc §9.2 | Row reads `Financial remainder accumulation \| ✅ YES \| PC-DEC-3 establishes remainder preservation` | **PRESERVED.** Term discrepancy: PC-DEC-3 establishes **preservation** (floor-with-monetary-remainder); the row asserts **accumulation**. Whether a remainder accumulates is not stated by PC-DEC-3, and remainder storage/ownership remains OPEN in the same doc §11.2. Not reconciled here. |
| **P-17** | `I-004_GQ_PE1_DECISION_RECORD.md` §6.1 · `ADR-046` §13 | GQ-PE-1 record §6.1 describes Entitlement Creation as a transition that "**establishes or updates**" LessonEntitlement. ADR-046 §13 says Enrollment "**creates or maintains** entitlement". | **PRESERVED — and flagged as the highest-risk misreading in this preparation.** These are **descriptions of a transition's general nature**, not a ratification of GQ-PE-6 Option A. GQ-PE-1 record §6.4 (row 2) and §18 (item 6) both explicitly keep GQ-PE-6 **OPEN**. The wording is **not** a decision. |
| **P-18** | `STUDY_DUES_BUSINESS_TRUTH.md` §SD-026 · `ADR-047` §4.2 · `I-004_PARTIAL_..._GOVERNANCE.md` §4.1 C-4 · `I-004_GQ_PE1_DECISION_RECORD.md` §7.2–§7.3 | SD-026 records Business Truth **OPEN** and Formal Governance **OPEN**, and states: *"Do NOT introduce a formula such as `payment_amount / 1750 * 8` unless explicitly ratified later."* ADR-047 §4.2 (B1, APPROVED) states there is **NO** universal formula converting payment amount into session count. Concurrently, C-4 defines Calculation as operating "*from the Accumulated Contribution **and the applicable Group configuration***", PC-DEC-3 is RATIFIED, and the GQ-PE-1 record §7.2–§7.3 explicitly contemplate proportional calculation where institutionally enabled. | **PRESERVED — NOT OVERWRITTEN.** The two positions coexist only because Unit Value derives from **Group configuration (Basis Amount ÷ Unit Quantity)** and the contribution is **compared against** it — a reading the sources support (C-4; ADR-047 A1 / R-1 / R-2; GQ-PE-1 §7.3) but which is **not** stated as a reconciliation. SD-026's OPEN status and its prohibition are preserved as-is. **This constrains how §7's scenario matrix may be read.** |
| **P-19** | §9.2 S-10 of the business semantics doc vs §10 GQ-PE-6 | S-10 describes `500 + 500 DA → 4 units, 125 DA remainder` as accumulated; GQ-PE-6's illustration uses `1000 + 750`. Both describe accumulation to the same basis; neither addresses entitlement identity. | **PRESERVED.** Not an inconsistency of result — a gap. Recorded because it is the gap this preparation addresses. |

---

## 3. Why GQ-PE-6 Is Open

### 3.1 What GQ-PE-1 Resolved

**GQ-PE-1 = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT** (RATIFIED 2026-10-03).

The formal rule:

> Where a Financial Contribution satisfies the ratified Family 1 Sufficiency Predicate, a partial contribution — that is, a contribution less than the full Financial Basis Amount — is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

**In one sentence:** GQ-PE-1 removed the categorical exclusion of partial contributions from entitlement creation.

It established the **authorization relationship**:

```
Family 1 Sufficiency
  + GQ-PE-1 partial-entitlement policy
  + applicable Enrollment entitlement-creation policy
  → Entitlement Creation
```

### 3.2 What GQ-PE-1 Did Not Resolve

Per GQ-PE-1 Decision Record §6.4, §18, and §18.1, the following remain OPEN:

| # | Item | Status |
|---|---|---|
| 1 | **UPDATE vs NEW entitlement on a subsequent contribution** | **OPEN — this is GQ-PE-6** |
| 2 | Entitlement Balance representation | OPEN — GQ-PE-8 |
| 3 | Maximum / cap | OPEN |
| 4 | Overpayment | OPEN |
| 5 | Monetary Remainder storage / ownership | OPEN |
| 6 | Refund / reversal entitlement effect | OPEN — SD-026-D deferred |
| 7 | Discount entitlement effect | OPEN — SD-026-D deferred |
| 8 | Multi-period allocation | OPEN |
| 9 | Usability | OPEN |
| 10 | Attendance interaction (authorization, financial consequence) | OPEN — NOT GOVERNED |
| 11 | Technical representation | **DOWNSTREAM — Technical Design** |

**GQ-PE-1 Decision Record §6.4 states the relevant exclusion verbatim:**

> "That entitlements survive a subsequent contribution as an update or a replacement (**GQ-PE-6 — OPEN**)"

### 3.3 Why the Question Survives GQ-PE-1

GQ-PE-1 answered a **permission** question: *may* a qualifying partial contribution create entitlement? It did not answer an **identity** question: once entitlement exists, what does a *further* qualifying contribution do to it?

The distinction is structural, not incidental:

| Layer | Question | Answered by |
|---|---|---|
| Permission | May a qualifying contribution create entitlement? | **GQ-PE-1 — DECIDED** |
| Qualification | What makes a contribution sufficient? | **GQ-PE-2 — DECIDED** |
| **Identity** | **One entitlement or several, across repeated contributions?** | **GQ-PE-6 — OPEN** |
| Representation | How is the balance expressed? | GQ-PE-8 — OPEN |
| Consumption | May it be consumed? | Usability — OPEN |

### 3.4 Why GQ-PE-6 Could Not Be Answered by GQ-PE-1 Even Implicitly

Two ratified texts contain the verb "update", and **neither decides GQ-PE-6** (P-17):

1. **GQ-PE-1 Decision Record §6.1** — Entitlement Creation is *"a governed transition that establishes **or updates** LessonEntitlement according to the applicable entitlement-creation policy."*
2. **ADR-046 §13** — Enrollment receives a financial validity signal and *"**creates or maintains** entitlement."*

Both describe the **general nature** of the transition — that it is capable of producing a maintained state rather than only a first creation. Neither states **when** update applies, **what** update applies to, or **how many** entitlements exist after repeated contributions.

The GQ-PE-1 record closes this reading explicitly: §6.4 excludes "update or replacement" from what the decision establishes, and §18 item 6 lists GQ-PE-6 as OPEN.

> **A reader must not treat the presence of the word "update" in ratified text as a ratified UPDATE model.**

### 3.5 Why the Gap Is Reachable in Practice

The gap is reachable only once three ratified conditions hold — all three do:

| Condition | Status |
|---|---|
| Payment allocation to a Financial Basis is a governed financial fact | Governed — SD-026-D-3 = D (ALLOCATION-DRIVEN) |
| Contributions to the same Financial Basis accumulate | Governed — MP-1 = B (CUMULATIVE CONTRIBUTION) |
| A qualifying contribution may create entitlement | Governed — GQ-PE-1, GQ-PE-2 |

Once all three hold, a second qualifying contribution occurring **after** entitlement creation is a reachable state. The corpus does not govern what that state becomes.

---

## 4. MP-1 Relationship

### 4.1 What MP-1 Establishes

**MP-1 = B — CUMULATIVE CONTRIBUTION.**

Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

The governing concept is **C-3 — Accumulated Contribution**:

> "The sum of all allocated Financial Contributions to a specific Financial Basis. **This is a financial FACT, not an entitlement determination.**"

### 4.2 The Accumulation Chain

```
Payment 1
   → allocated to Financial Basis (SD-026-D-3 = D, ALLOCATION-DRIVEN)
   → Financial Contribution
   → accumulated into Accumulated Contribution

Payment 2
   → allocated to the SAME Financial Basis
   → Financial Contribution
   → Accumulated Contribution INCREASES
```

On the accumulated-contribution reading:

| Event | Accumulated Contribution (illustrative basis 1750) |
|---|---|
| Payment 1 = 1000 | 1000 |
| Payment 2 = 750 | **1750** |

### 4.3 What MP-1 Does Not Say

MP-1 says nothing about entitlement. This is not an omission — it is C-3's explicit scope limit:

> **"This is a financial FACT, not an entitlement determination."**

MP-1 governs the **financial** side of the boundary. It stops at the boundary. Everything on the entitlement side — identity, arity, quantity, lineage — is outside MP-1.

### 4.4 The Semantic Question That Remains After MP-1

MP-1 answers: *how much has been contributed, in total, to this Financial Basis?*

There remain two distinct, unanswered questions:

| # | Question | Answered by MP-1? |
|---|---|---|
| Q-a | **How much** entitlement does an accumulated contribution of 1750 support? | Not by MP-1 — by C-4 Calculation and C-5, under Group configuration (ADR-047 A1) |
| Q-b | **Into how many entitlements** does that quantity resolve, given that entitlement already exists? | **No. This is GQ-PE-6.** |

**Q-b is the semantic remainder after MP-1.**

### 4.5 Two Assumptions Explicitly Not Made

> **Do NOT assume that cumulative contribution automatically means "update existing LessonEntitlement".**
>
> **Do NOT assume that cumulative contribution automatically means "create a new LessonEntitlement".**

Neither is entailed. MP-1 is a statement about **financial accumulation**. Applying the word "cumulative" to the **entitlement** side would be a category transfer the sources do not make.

The sources are careful about this in the other direction as well: C-3 labels itself a financial fact *"not an entitlement determination"*, and C-5 labels the calculated quantity *"a computed FACT, not a sufficiency determination"*. The corpus consistently refuses to let a factual accumulation determine an entitlement structure.

### 4.6 Accumulation Boundary — What Counts as "the Same Financial Basis"

MP-1's accumulation applies to payments allocated to **the same Financial Basis**. Two boundary properties follow, both preserved without resolution:

| Property | Status |
|---|---|
| Allocation determines which Financial Basis a contribution belongs to | Governed — SD-026-D-3 = D |
| Whether a change in the **Applicable Financial Basis Version** splits accumulation into two Financial Bases | **OPEN** — see §7 ES-2 and §15 Q-13 |
| The mechanism by which the Applicable Financial Basis Version is identified | **Technical Design** — GQ-PE-1 Decision Record §7.4 |

**Consequence for this preparation:** GQ-PE-6's question is scoped by the task to contributions allocated **"to the same Financial Basis"**. Where that condition does not hold, GQ-PE-6 is not triggered. That is a **scope boundary**, not a resolution.

---

## 5. Family 1 Relationship

### 5.1 Family 1 — Preserved Unchanged

```
Financial Contribution >= Unit Value
        AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
where Unit Value = Financial Basis Amount / Unit Quantity
```

**Family 1 is not modified by this preparation.** It is a **floor**, not a completeness test — it does not require satisfaction of the full Financial Basis Amount.

### 5.2 Family 1 Evaluates the Accumulated Contribution

Per C-6:

> "The governed condition under which the **Accumulated Contribution** is considered sufficient for entitlement creation."

Family 1 therefore evaluates the **running total**, not the individual payment. This is the mechanism by which a sequence of individually small payments can reach sufficiency.

### 5.3 Interaction with an Already-Sufficient Contribution

The case GQ-PE-6 governs:

| Step | Accumulated Contribution | Family 1 | Note |
|---|---|---|---|
| Payment 1 = 1000 | 1000 | **SUFFICIENT** (1000 >= 218.75) | Entitlement creation authorized |
| Payment 2 = 750 | 1750 | **SUFFICIENT** (1750 >= 218.75) | **Already sufficient before Payment 2.** The second evaluation adds no new qualification. |

**The finding:** Family 1 is **idempotent with respect to a second qualifying contribution**. Once SUFFICIENT, further contributions do not change the sufficiency *verdict* — they change the *aggregate* from which quantity may be calculated.

**Family 1 therefore cannot answer GQ-PE-6.** A predicate that returns the same verdict before and after the event cannot determine the structural consequence of the event.

### 5.4 No Second Sufficiency Predicate

Consistent with the GQ-PE-1 preparation's finding that Family 1 is a floor and not a completeness test, this preparation does **NOT**:

- create a second Sufficiency Predicate
- introduce a "full-basis satisfaction" sufficiency condition
- treat "contribution equals basis" as a distinct sufficiency state

The relationship between partial and full-basis sufficiency is **GQ-PE-3 — OPEN** and is not decided here. The corpus records that a "Threshold 2 — FULL BASIS SATISFACTION" representation exists as *"ONE possible semantic representation of the business intent… It has NOT been selected."* That status is preserved.

### 5.5 The Sufficiency Re-Evaluation Question

Family 1 evaluates the Accumulated Contribution. If a subsequent contribution is allocated, the Accumulated Contribution changes, and therefore the **input to Family 1 changes** — even though the verdict does not.

This exposes a question GQ-PE-6 must confront but does not create:

> Is Family 1 evaluated **once** (at first sufficiency) or **on each accumulation event**?

The sources do not state this. It is exposed as an open question in §15 (Q-03) and is **not** resolved here.

---

## 6. Calculation Relationship

### 6.1 The Two Independent Branches

The ratified model places Calculation and Sufficiency on **parallel, independent** branches from the Financial Contribution:

```
Accumulated Contribution
   ├──→ CALCULATION            (C-4 → C-5: computed quantity + Monetary Remainder)
   └──→ SUFFICIENCY PREDICATE  (C-6: Family 1)
                ↓
        ENTITLEMENT CREATION  (C-7)
                ↓
             USABILITY        (C-9)
```

**Calculation supplies quantity. Calculation does NOT authorize entitlement creation.** This is the ratified relationship and it is preserved without alteration.

### 6.2 What Must Not Be Collapsed

> **Calculation ≠ Entitlement Creation.**

Calculation produces C-5, a **computed FACT**. Entitlement Creation is C-7, a **governed transition**. A computed quantity is not a transition.

### 6.3 The Five Quantities That Must Stay Distinct

Where proportional calculation is institutionally enabled (PC-DEC-1 = C), a **subsequent** contribution places five distinct quantities in play. They must not be conflated:

| # | Quantity | Definition | Governed by |
|---|---|---|---|
| **Q1** | **Newly calculated quantity** | The Calculation result attributable to the *most recent* contribution alone | C-4 / C-5 — the computation itself is downstream of the calculation rule; **how to attribute a calculation to one contribution is NOT stated** |
| **Q2** | **Accumulated calculated quantity** | The Calculation result over the *whole* Accumulated Contribution | C-4 / C-5 |
| **Q3** | **Existing entitlement** | The quantity already created and recorded before the subsequent contribution | C-7 / C-8 |
| **Q4** | **Newly created entitlement** | The quantity the Entitlement Creation transition produces as a result of the subsequent contribution | **GQ-PE-6 — OPEN** |
| **Q5** | **Monetary Remainder** | The fractional monetary value preserved when Calculation floors to complete units | PC-DEC-3 (RATIFIED) |

### 6.4 Why Q1 vs Q2 Matters — An Illustrative Demonstration

Using the source's own values (1750 / 8 / 218.75):

| Payment | Accumulated Contribution | Q2 (accumulated calculation) | Q1 (per-contribution calculation) |
|---|---|---|---|
| Payment 1 = 1000 | 1000 | `floor(1000 / 218.75)` = **4** | **4** |
| Payment 2 = 750 | 1750 | `floor(1750 / 218.75)` = **8** | `floor(750 / 218.75)` = **3** |

**The two readings diverge: 8 versus 3.**

| Reading | Total after the second contribution |
|---|---|
| **Accumulated calculation** | Q2 = **8** |
| **Per-contribution calculation** | Q3 + Q1 = 4 + 3 = **7** |

**Neither total is ratified.** The sources do not select between accumulated and per-contribution calculation where a subsequent contribution occurs.

### 6.5 The Over-Count Risk (Recorded, Not Resolved)

If a **NEW** entitlement model were combined with **accumulated** calculation **and** the existing entitlement were retained, the total would be Q3 + Q2 = 4 + 8 = **12** against a basis supporting **8**. That exceeds the configured unit quantity.

This is recorded as an **interaction risk** that GQ-PE-6 must address by specifying the calculation basis under whichever model is chosen. It is **not** a contradiction of any ratified invariant, and it is **not** resolved here.

### 6.6 Storage Mechanics — Explicitly Out of Scope

Per instruction, this preparation does **NOT** decide storage mechanics. It records only that the remainder's storage is **NOT YET GOVERNED** (`I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §11.2) and that identification of the Applicable Financial Basis Version is **Technical Design** (GQ-PE-1 Decision Record §7.4).

---

## 7. Scenario Matrix

### 7.1 Method and Marking Convention

Each scenario is decomposed across **seven dimensions**:

`FC` Financial Contribution · `AC` Accumulated Contribution · `CALC` Calculation result · `SUF` Sufficiency · `EC` Entitlement Creation · `EB` Entitlement Balance · `USB` Usability

**Marking convention:**

- **GOVERNED** — the dimension's result is determined by ratified governance
- **OPEN — NOT GOVERNED** — the source does **not** determine a result

The illustrative values are **MAS-specific** (`1750 DA / 8 lessons`), not a universal EduNova value (ADR-047 §4.2 B1; business semantics doc INV-19). Unit Value = 1750 / 8 = **218.75 DA**. Proportional calculation is assumed institutionally enabled (PC-DEC-1 = C) for the CALC column; where it is not, CALC is not derived by that computation (GQ-PE-1 §7.3).

### 7.2 S1 — 1000 then 750

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 1000; Payment 2 = 750 | GOVERNED (Finance fact) |
| AC | 1000 → **1750** | GOVERNED — MP-1 / C-3 |
| CALC | `floor(1000/218.75)` = 4 units, 125 remainder → `floor(1750/218.75)` = **8 units, 0 remainder** | GOVERNED — PC-DEC-3 |
| SUF | SUFFICIENT (1000 >= 218.75) → SUFFICIENT (1750 >= 218.75) | GOVERNED — Family 1 |
| EC | **Does the second contribution update the existing entitlement to 8, or create a second entitlement?** | **OPEN — NOT GOVERNED** |
| EB | Depends on EC | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

### 7.3 S2 — 218.75 then 218.75

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 218.75; Payment 2 = 218.75 | GOVERNED |
| AC | 218.75 → **437.50** | GOVERNED — MP-1 / C-3 |
| CALC | 1 unit, 0 remainder → **2 units, 0 remainder** | GOVERNED — PC-DEC-3 |
| SUF | SUFFICIENT (>= Unit Value, exactly) → SUFFICIENT | GOVERNED — Family 1 |
| EC | **One entitlement of 2, or two entitlements of 1?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** S2 is the minimum-granularity case: each payment is exactly one unit. If "one entitlement per contribution" were the model, the entitlement count would equal the payment count — the clearest form of the identity question. If "one entitlement per Financial Basis" were the model, the count would remain 1. The sources do not choose.

### 7.4 S3 — 1000 (E = 4), then 218.75

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 1000; Payment 2 = 218.75 | GOVERNED |
| AC | 1000 → **1218.75** | GOVERNED |
| CALC | 4 units, 125 remainder → `floor(1218.75/218.75)` = **5 units, 125 remainder** | GOVERNED — PC-DEC-3 |
| SUF | SUFFICIENT → SUFFICIENT | GOVERNED |
| EC | **UPDATE to 5? Or NEW of what size — 1 (incremental) or 5 (accumulated)?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** S3 exposes a requirement internal to the NEW model: **the size of the newly created entitlement.** Under an incremental reading it is Q1 = 1 unit; under an accumulated reading it is Q2 = 5 units. The two are not the same, and creating a 5-unit entitlement alongside a 4-unit one would total 9 against a basis supporting 8 at completion. The sources do not specify which reading applies.

### 7.5 S4 — 1000 (E = 4), then 750

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 1000; Payment 2 = 750 | GOVERNED |
| AC | 1000 → **1750** | GOVERNED |
| CALC | 4 units, 125 remainder → **8 units, 0 remainder** | GOVERNED |
| SUF | SUFFICIENT → SUFFICIENT | GOVERNED |
| EC | **UPDATE to 8? REPLACE 4 with 8? Or NEW of 4 (incremental) alongside the existing 4?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** This is the source's own illustration. It is also the scenario in which the three source formulations (add / replace / create) are *numerically indistinguishable on the update and replace readings* (both give 8) but *indistinguishable from each other only under the NEW reading* (4 + 4). The question is therefore partly about **whether an entitlement identity boundary exists at all**.

### 7.6 S5 — 1750 (E = 8), then 218.75

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 1750 (full basis); Payment 2 = 218.75 | GOVERNED |
| AC | 1750 → **1968.75** | GOVERNED |
| CALC | 8 units, 0 remainder → `floor(1968.75/218.75)` = **9 units, 0 remainder** | GOVERNED — PC-DEC-3 |
| SUF | SUFFICIENT → SUFFICIENT | GOVERNED |
| EC | **UPDATE to 9? NEW of 1? Or capped at 8?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note — the over-basis intersection.** The Accumulated Contribution (1968.75) now exceeds the Financial Basis Amount (1750) by 218.75. The Calculation column mechanically yields 9 units against a configured Unit Quantity of 8.

Three consequences are exposed and none is resolved:

1. The UPDATE/NEW question **cannot be answered in the abstract** for S5 without knowing whether a cap binds. Cap/overpayment is **OPEN** (business semantics doc §9.3: "Overpayment | S-7 | PARTIALLY — overpayment behavior not governed").
2. **However — no source establishes a dependency between GQ-PE-6 and cap/overpayment.** See §16.4. The Dependency Map recorded for cap/overpayment: **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**.
3. GQ-PE-6 can therefore be **scoped** to at-or-below-basis subsequent contributions, leaving over-basis to the cap decision. That is a **boundary observation**, not a decision, and this preparation does not make it for the Project Owner.

### 7.7 S6 — 1000 (E exists), then 100

Payment 2 = 100 is below Unit Value (218.75) **as an individual payment**.

**Two readings exist. The sources do not settle which applies.**

**Reading 1 — sub-threshold evaluated per contribution**

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 1 = 1000; Payment 2 = 100 (individually sub-threshold) | GOVERNED |
| AC | 1000 → **1100** | GOVERNED |
| CALC | 4 units, 125 remainder → **5 units, 6.25 remainder** | GOVERNED |
| SUF | SUFFICIENT → **depends on whether the sub-threshold contribution is admitted at all** | **OPEN — NOT GOVERNED** |
| EC | — | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Reading 2 — sub-threshold evaluated on the Accumulated Contribution**

Under C-6, Sufficiency evaluates the **Accumulated Contribution**. On this reading, 1100 >= 218.75 → SUFFICIENT, and Payment 2 is not separately weighed.

| Dimension | Result | Status |
|---|---|---|
| AC | 1000 → **1100** | GOVERNED |
| CALC | **5 units, 6.25 remainder** | GOVERNED — PC-DEC-3 |
| SUF | **SUFFICIENT** (1100 >= 218.75) | GOVERNED — Family 1 |
| EC | **Does a 1100 accumulation update the existing entitlement to 5, or create a new entitlement?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** Sub-threshold treatment remains **OPEN** (business semantics doc §9.2 S-17; Dependency Map Q-10). The Draft Dependency Map recorded for Q-10: sub-threshold treatment depends only on **RATIFIED** items (GQ-PE-1, PC-DEC-3), and **NO dependency on an OPEN remainder question is established**. That finding is preserved, not extended.

**S6 exposes a question GQ-PE-6 does not create:** whether "sub-threshold" is a property of a **contribution** or of an **accumulation**. Under Reading 2 the notion largely dissolves where accumulation has already passed Unit Value.

### 7.8 S7 — Multiple payments before any entitlement consumption

Illustratively: P1 = 500, P2 = 500, P3 = 750 (generalizing the business semantics doc's S-10 and S-11).

| Dimension | Result | Status |
|---|---|---|
| FC | 500 · 500 · 750 | GOVERNED |
| AC | 500 → 1000 → **1750** | GOVERNED — MP-1 / C-3 |
| CALC | 2 units, 62.50 remainder → 4 units, 125 remainder → **8 units, 0 remainder** | GOVERNED — PC-DEC-3 |
| SUF | NOT SUFFICIENT? → SUFFICIENT (1000) → SUFFICIENT (1750) | GOVERNED — Family 1 (on the payment-1 verdict, see note) |
| EC | **How many entitlements exist after three qualifying contributions — 1, 2, or 3?** | **OPEN — NOT GOVERNED** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** S7 multiplies the identity question by the number of contributions. It also exposes a genuinely new sub-question: **what happens to the entitlement created at the middle step?** Under an UPDATE model with a single identity, intermediate states are transient. Under a NEW model, an intermediate 4-unit entitlement (or a 2-unit one) may persist alongside the final one. The sources do not address intermediate states.

### 7.9 ES-1 — Subsequent contribution after partial consumption

**Extended scenario.** P1 = 1000 → entitlement of 4 → 2 units consumed (SD-015, PRESENT/LATE) → P2 = 750.

| Dimension | Result | Status |
|---|---|---|
| FC | 1000, then 750 | GOVERNED |
| AC | 1000 → **1750** | GOVERNED |
| CALC | 4 units, 125 remainder → **8 units, 0 remainder** | GOVERNED |
| SUF | SUFFICIENT → SUFFICIENT | GOVERNED |
| EC | **See divergence table below** | **OPEN — NOT GOVERNED** |
| EB | Depends on EC | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**The divergence — the sharpest form of the question.** With 4 created and 2 consumed, a subsequent contribution completing the basis produces materially different balances depending on the semantic rule:

| Rule | Quantity | Balance | Effect on consumed units |
|---|---|---|---|
| UPDATE **quantity** to Q2 = 8 | 8 | 8 − 2 = **6** | Consumed units remain consumed |
| UPDATE **balance** by delta (Q2 − Q3 = 4) | — | 2 + 4 = **6** | Same outcome, different mechanism |
| UPDATE **balance** to Q2 = 8 | — | **8** | **Reverses** the 2 consumption events |
| NEW incremental Q1 = 4 | 4 + 4 = 8 | **6** | Consumed units remain consumed |
| NEW accumulated Q2 = 8 | 4 + 8 = 12 | **10** | **Over-count** vs a basis supporting 8 |

**Analytic note.** The third and fifth rows produce outcomes that conflict with existing ratified positions: revising a balance to the recalculated figure would nullify consumption that SD-015 establishes as a decrement; a 12-unit total would exceed the configured Unit Quantity of 8. Neither is a ratified model — they are the mechanical consequences of under-specified rules, recorded to show **why GQ-PE-6 must specify the update target and the calculation basis.**

This scenario corresponds to the business semantics doc's **S-14** (*"Entitlement consumed before full payment"*), whose own recorded governance question is: *"Does entitlement increase? Or is this a new entitlement creation?"*

### 7.10 ES-2 — Subsequent contribution allocated to a different Financial Basis Version

**Extended scenario.** A subsequent contribution is allocated after the applicable Financial Basis Version has changed.

| Dimension | Result | Status |
|---|---|---|
| FC | Payment 2 allocated to a **different** Financial Basis Version | GOVERNED |
| AC | **Accumulation is per Financial Basis (MP-1). Whether a version change splits the basis is not stated.** | **OPEN — NOT GOVERNED** |
| CALC | Depends on the above | **OPEN — NOT GOVERNED** |
| SUF | Depends on the above | **OPEN — NOT GOVERNED** |
| EC | **GQ-PE-6 is not triggered** — the task scopes the question to contributions allocated "to the same Financial Basis" | **OUT OF SCOPE — separate question** |
| EB | — | **OPEN — NOT GOVERNED** |
| USB | — | **OPEN — NOT GOVERNED** |

**Analytic note.** ES-2 is a **scope boundary**, not a variant. Where the second contribution is not allocated to the same Financial Basis, MP-1 does not accumulate the two, Family 1's input is unaffected by the second contribution, and the GQ-PE-6 question does not arise. The version-identification mechanism is **Technical Design** (GQ-PE-1 Decision Record §7.4), but whether a version change splits the accumulation *basis* is a **semantic** question not covered by GQ-PE-6. Exposed in §15 (Q-13); **not** resolved.

### 7.11 Scenario Matrix Summary

| Scenario | FC | AC | CALC | SUF | EC | EB | USB |
|---|---|---|---|---|---|---|---|
| **S1** 1000 → 750 | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **S2** 218.75 → 218.75 | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **S3** 1000 (E=4) → 218.75 | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **S4** 1000 (E=4) → 750 | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **S5** 1750 (E=8) → 218.75 | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **S6** 1000 (E) → 100 | GOVERNED | GOVERNED | GOVERNED | **OPEN** (Reading 1) / GOVERNED (Reading 2) | **OPEN** | **OPEN** | **OPEN** |
| **S7** multiple payments | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **ES-1** consumption between | GOVERNED | GOVERNED | GOVERNED | GOVERNED | **OPEN** | **OPEN** | **OPEN** |
| **ES-2** different basis version | GOVERNED | **OPEN** | **OPEN** | **OPEN** | **OUT OF SCOPE** | **OPEN** | **OPEN** |

**The structural finding of the matrix.**

> The left four columns are **fully governed**. The right three columns are **not governed at all** — not partially, not by analogy, but in the sense that the sources state no rule.
>
> **GQ-PE-6 is exactly the boundary between the governed columns and the ungoverned ones.**

**Scenarios analyzed: 9** (S1–S7 as specified, plus ES-1 and ES-2).

---

## 8. UPDATE Model

### 8.1 The Semantic Meaning of "UPDATE existing entitlement"

The phrase asserts **continuity of identity**: the entitlement that existed before the subsequent contribution is the *same* entitlement after it. What changes is its **state**, not its **identity**.

### 8.2 The Semantic Range of "Update" — Not Reduced to One Meaning

The source uses "UPDATE" to mean *increase* ("the original 4 units remain + 4 new units are added"). The term admits a wider range. Candidate semantic meanings, **none selected**:

| # | Candidate meaning | What it asserts | What it leaves open |
|---|---|---|---|
| **U-1** | **Increase entitlement quantity** | The entitlement's total quantity grows | Whether the growth is by Q1 (delta) or to Q2 (accumulated) |
| **U-2** | **Modify entitlement balance** | The unconsumed-count figure is adjusted | Whether the adjustment revives consumed units (ES-1) |
| **U-3** | **Extend an entitlement quantity** | The entitlement's capacity is extended without restating its total | Whether "extension" is distinguishable from U-1 in outcome |
| **U-4** | **Merge the subsequent contribution into an existing entitlement** | The contribution loses independent identity and is absorbed | Whether contribution-level lineage is required to survive the merge |

### 8.3 What All Four Candidate Meanings Share

All four preserve:

- a **single entitlement identity** per (subject enrollment × Financial Basis)
- continuity of the entitlement across the subsequent contribution
- C-8's character as a lifecycle state **on a LessonEntitlement record**

### 8.4 Where They Diverge — Observations

| Divergence | Bearing |
|---|---|
| U-1 vs U-2 | U-1 grows a capacity; U-2 adjusts a remaining figure. They produce identical numbers under ES-1 rows 1 and 2 — and different numbers under row 3. |
| U-3 vs U-1 | U-3 may avoid restating a total, which matters where part has been consumed (ES-1). |
| U-4 vs U-1/U-2 | U-4 is the only meaning that raises a **lineage** question: after merging, can the entitlement still be attributed to a specific contribution? |

### 8.5 Semantic Meaning vs Technical Storage — Separated

Per instruction, the following are **not** decided and are separated from the semantic discussion above:

| Layer | Content | Status |
|---|---|---|
| **Semantic** | Whether the entitlement's identity persists across a subsequent contribution | **GQ-PE-6 — OPEN** |
| **Semantic** | Whether the update targets quantity, balance, extension, or merge | **GQ-PE-6 — OPEN** |
| **Semantic** | Whether contribution-level lineage must survive and for how long | **GQ-PE-6 — OPEN** (see §15 Q-04) |
| **Technical** | Whether the state is held in one row, several rows, an append-only event log, or a projection | **DOWNSTREAM — Technical Design, NOT AUTHORIZED** |
| **Technical** | Whether an update is a mutable write or a compensating append | **DOWNSTREAM — Technical Design, NOT AUTHORIZED** |

**A semantic choice does not imply a storage choice.** Choosing UPDATE would not mandate any particular representation; choosing NEW would not either. The Dependency Map records remainder storage as **DOWNSTREAM** on exactly this basis.

### 8.6 Compatibility with Existing Invariants

| Invariant / Source | Compatibility |
|---|---|
| **C-8** — Entitlement Balance is "the current number of unconsumed entitlement units **on a LessonEntitlement record**" | **Compatible** — singular "a record" accommodates one entitlement per basis |
| **ADR-046 §15 Invariant 1** — "Entitlement has one authoritative owner" (Enrollment) | **Compatible** — ownership is unaffected by arity |
| **ADR-046 §15 Invariant 12** — "No second source of truth is created" | **Compatible**, and reinforced — a single entitlement identity is the strongest form of this |
| **ADR-046 §12** — Enrollment owns "Entitlement truth (the authoritative source for how much entitlement a student has)" | **Compatible** |
| **ADR-046 §13** — Enrollment "creates **or maintains**" entitlement | **Compatible** — "maintains" is the maintenance verb this model uses |
| **GQ-PE-1 §6.1** — "establishes **or updates**" | **Compatible** — but see P-17: this is a description, not a ratification |
| **C-3 / MP-1** — Accumulated Contribution is a financial fact | **Compatible** — accumulation remains Finance-side |
| **Calculation ≠ Sufficiency ≠ Creation ≠ Usability** | **Compatible** |
| **SD-031 / SD-033** — group change / subject change transfer remaining entitlement "as-is" | **Compatible** — a single entitlement transfers cleanly |

### 8.7 Unresolved Questions Under the UPDATE Model

1. Does the update target **quantity** (U-1/U-3) or **balance** (U-2)?
2. Is the new figure computed as **Q2** (accumulated) or by adding **Q1** (delta)?
3. What happens to units already consumed (ES-1)?
4. Does the entitlement retain any **contribution-level lineage**?
5. What binds when the accumulated contribution exceeds the basis (S5)?
6. What if an intermediate accumulation was itself sufficient (S7)?

### 8.8 Potential Contradictions Under the UPDATE Model

| # | Potential contradiction | Condition under which it arises |
|---|---|---|
| 1 | Reviving consumed units would nullify the SD-015 decrement | If update sets the balance to the recalculated Q2 = 8 after 2 units were consumed (ES-1, row 3) |
| 2 | A total exceeding the configured Unit Quantity | If update proceeds to Q2 = 9 with no cap binding (S5) |
| 3 | Loss of contribution-level traceability | If U-4 merge is adopted and lineage is also required (see §15 Q-04) — the two are in tension |

None is a contradiction of *this* model as stated at the high level. Each is a contradiction into which an **under-specified** version of it can fall.

---

## 9. NEW ENTITLEMENT MODEL

### 9.1 The Semantic Meaning of "CREATE NEW entitlement"

The phrase asserts that a subsequent qualifying contribution produces an **entitlement that did not previously exist** — a distinct object with its own identity, co-existing with any earlier entitlement.

### 9.2 The Semantic Range of "New" — Not Reduced to One Meaning

| # | Candidate meaning | What it asserts | What it leaves open |
|---|---|---|---|
| **N-1** | **Each qualifying contribution creates a distinct entitlement event** | The entitlement register is contribution-granular | Whether the quantity per event is Q1 or Q2 |
| **N-2** | **Subsequent contribution creates an additional entitlement allocation** | A new allocation is layered onto the existing holding | Whether allocations are additive in balance |
| **N-3** | **Entitlement history remains contribution-specific** | Lineage is preserved by construction | Whether a *current* balance is nevertheless required, and how it is computed |

**None of these is assumed correct.** They are the candidate meanings the term admits.

### 9.3 The Critical Internal Question of the NEW Model

The NEW model does **not** determine its own quantity. It requires a further specification:

| Sub-specification | Q1 — incremental | Q2 — accumulated |
|---|---|---|
| Basis of the new entitlement's quantity | The most recent contribution alone | The whole Accumulated Contribution |
| S4 (4 existing, +750) | new = 3; total 4 + 3 = **7** | new = 8; total 4 + 8 = **12** |
| S3 (4 existing, +218.75) | new = 1; total **5** | new = 5; total **9** |
| Relation to the configured Unit Quantity (8) | Under-counts against the basis | **Exceeds** the basis |

**Both readings are defective on the illustrative values, in different directions.** Neither is ratified. This is recorded as the central unresolved internal question of the NEW model — it is not a refutation of the model, since a specification could address it (e.g., a cap, or a rule that new entitlements are always incremental with the accumulated total otherwise reconciled).

### 9.4 What Governance Would Still Need to Define

| # | Required governance | Why |
|---|---|---|
| 1 | The **quantity basis** of a newly created entitlement (incremental or accumulated) | §9.3 — the model does not self-determine |
| 2 | The **entitlement identity rule** — one per basis, per subject enrollment, or per contribution | Determines how many may exist |
| 3 | The **aggregation rule** for a "current balance" across multiple entitlements | C-8 speaks of units "on a LessonEntitlement record" — singular. Multiple entitlements require a stated aggregation. |
| 4 | The **consumption selection rule** — which entitlement a consumption decrements | With multiple entitlements, SD-015's decrement has no defined target |
| 5 | The **carry-over rule** across multiple entitlements | SD-022 is CONFIRMED business truth / RATIFICATION NEEDED |
| 6 | The **transfer rule** for group change and subject change across multiple entitlements | SD-031 / SD-033 "transfer the remaining entitlement as-is" — a multi-record holding has no stated transfer semantics |
| 7 | The **cap / over-basis interaction** | S5 |

### 9.5 Compatibility with Existing Invariants

| Invariant / Source | Compatibility |
|---|---|
| **C-3 / MP-1** — Accumulated Contribution is a financial fact, "not an entitlement determination" | **Compatible** — and N-1/N-3 make the separation structurally explicit |
| **C-7** — Entitlement Creation is a governed transition | **Compatible** — "establishes" is the verb this model uses |
| **Calculation ≠ Sufficiency ≠ Creation ≠ Usability** | **Compatible** |
| **ADR-046 §15 Invariant 1** — one authoritative owner | **Compatible** — Enrollment owns all of them |
| **ADR-046 §15 Invariant 12** — "No second source of truth is created" | **Reconcilable, but requires care** — multiple entitlements are multiple *records*, which ADR-046's boundary explicitly contemplates (Enrollment owns "Lesson Entitlement lifecycle" and "Remaining entitlement"). The model does not create a second *source*, but it does require a stated aggregation to preserve a single entitlement **truth**. |
| **C-8** — "unconsumed entitlement units on a LessonEntitlement record" | **Requires extension** — C-8's phrasing presumes a singular record per holding. Multiple entitlements need a stated aggregate. |
| **SD-031 / SD-033** — transfer "the remaining entitlement as-is" | **Requires extension** — "as-is" is defined for one holding |
| **SD-022** — unused entitlement carries over | **Requires extension** — carry-over across multiple entitlements |

### 9.6 Potential Contradictions Under the NEW Model

| # | Potential contradiction | Condition |
|---|---|---|
| 1 | Total entitlement exceeds the configured Unit Quantity | Accumulated-quantity reading with a retained existing entitlement (S4 → 12 against a basis supporting 8) |
| 2 | Consumption targets an undefined entitlement | N-1/N-2/N-3 with no consumption selection rule |
| 3 | Transfer and carry-over lose their object | SD-031 / SD-033 / SD-022 applied to a multi-record holding with no aggregation |
| 4 | Under-counting against the basis | Incremental reading (S4 → 7 against a completed basis supporting 8) |

Again: none is a contradiction of the model at the high level. Each is the mechanical consequence of an unspecified sub-rule.

---

## 10. Balance Relationship

### 10.1 The Direction, Preserved

The `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` established:

| Finding | Record |
|---|---|
| **GQ-PE-6 does NOT depend on GQ-PE-8** | Matrix row **Q-06 GQ-PE-6** — Classification `C INDEPENDENT`; `Blocks: Q-08 (soft — supplies the mechanism Q-08 describes)`; **Confidence: HIGH — absence of the GQ-PE-8 edge is explicit** |
| **GQ-PE-8 has a soft relationship to GQ-PE-6** | **SOFT-1** — from Q-08 to Q-06; evidence: GQ-PE-8's body states *"Subsequent payment = balance may increase (**GQ-PE-6**)"*; direction **Q-06 → Q-08** |

**This direction is preserved without alteration.**

### 10.2 Why the Direction Is Not an Accident of Citation

GQ-PE-8's own framing is:

> - Is Entitlement Balance a single cumulative number?
> - Or is it tracked per-payment (**each payment creates its own entitlement**)?
> - How does this interact with Group change (SD-031) and Subject change (SD-033)?

GQ-PE-8's **second candidate formulation presupposes an answer to the GQ-PE-6 question**. That is consistent with — and reinforces — the established direction **GQ-PE-6 → GQ-PE-8**. The overlap between the two questions is structural, and the corpus already records the ordering.

### 10.3 GQ-PE-8's Dependencies — Verified Unchanged

GQ-PE-8's dependency set, per its source:

> **Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033.

**GQ-PE-6 does not appear in this set.** The Dependency Map recorded GQ-PE-8 as `B DEPENDENT` on SD-022 / SD-031 / SD-033 (all `RATIFICATION NEEDED`). That finding is preserved unaltered.

> **No statement in this document asserts that GQ-PE-8 must be decided first.**

### 10.4 What GQ-PE-6 Can Resolve Independently

| # | Resolvable by GQ-PE-6 alone | Rationale |
|---|---|---|
| 1 | **Whether the entitlement identity persists across a subsequent qualifying contribution** | This *is* the question. Nothing upstream blocks it. |
| 2 | **Whether quantity accumulates on one entitlement or across several** | Entailed by (1) |
| 3 | **The arity of the entitlement holding after N qualifying contributions** | Entailed by (1) |
| 4 | **Whether contribution-level lineage is required to survive subsequent contributions** | A property of the identity choice |
| 5 | **Whether a subsequent contribution's effect is computed from the delta or from the accumulated total** | Internal to the chosen model — see §6.4 and §9.3 |

### 10.5 What GQ-PE-6 Cannot Resolve

| # | Not resolvable by GQ-PE-6 | Where it belongs |
|---|---|---|
| 1 | The **representation** of the balance — single cumulative number vs other representations | **GQ-PE-8** |
| 2 | Carry-over mechanics across periods | SD-022 — `RATIFICATION NEEDED`; GD-1 OPEN |
| 3 | Transfer mechanics on group change | SD-031 — `RATIFICATION NEEDED` |
| 4 | Transfer mechanics on subject change | SD-033 — `RATIFICATION NEEDED` |
| 5 | Cap / over-basis behaviour | **OPEN** |
| 6 | Whether the resulting entitlement is usable | **Usability policy — OPEN** |
| 7 | Remainder storage / ownership | **OPEN** |

### 10.6 The Forward-Facing Observation (Not a Dependency)

GQ-PE-6's answer will **constrain** what GQ-PE-8 can represent. If GQ-PE-6 produces a single entitlement identity, GQ-PE-8's "tracked per-payment" formulation is closed off. If GQ-PE-6 produces multiple identities, that formulation is opened.

This is recorded as a **consequence of sequencing**, not as a dependency edge. It does not reverse the established direction, and it does not make GQ-PE-8 a prerequisite.

> **GQ-PE-6 does not require GQ-PE-8 first. GQ-PE-8 references GQ-PE-6.**

---

## 11. Remainder

### 11.1 PC-DEC-3 — Preserved

**PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER** (RATIFIED).

**C-12 — Monetary Remainder:** *"The fractional monetary value preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit."*

**Mandatory separation preserved:** C-12 (Monetary Remainder) ≠ C-5 (Calculated Quantity).

### 11.2 Explicitly Not Decided Here

Per instruction, this preparation does **NOT** decide:

| Not decided |
|---|
| Remainder **storage** |
| Remainder **ownership** |
| Remainder **expiration** |
| Remainder **conversion timing** |

Each remains OPEN. They are recorded in the Dependency Map as items with the finding: **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** for any ordering against GQ-PE-6.

### 11.3 Does the UPDATE vs NEW Choice Create a Governance Dependency on the Remainder?

**Analysis.**

The remainder arises from **Calculation** (PC-DEC-3), which operates on the **Accumulated Contribution**. Whether the entitlement side adopts UPDATE or NEW does not change how Calculation floors, and therefore does not change the remainder the computation produces.

| Question | Bearing on the remainder |
|---|---|
| Does the choice change the Calculated Quantity? | **No** — Calculation is independent (SD-026-D-2 = D) |
| Does the choice change the Monetary Remainder? | **No** — the remainder is a function of the calculation input and Unit Value |
| Does the choice require the remainder to be stored differently? | **Not semantically.** Any storage difference is a representation consequence, not a governance dependency. |
| Does the choice require the remainder to have an owner? | **No.** Ownership is unaddressed by both models equally. |

**One residual interaction is recorded without creating a dependency.** Where two readings of calculation exist (§6.4: Q1 incremental vs Q2 accumulated), the remainder differs between them:

| Reading | Working | Q5 remainder |
|---|---|---|
| Q2 accumulated, S1 after both payments | 1750 − (8 × 218.75) = 1750 − 1750 | **0 DA** |
| Q1 incremental, S1 second payment alone | 750 − (3 × 218.75) = 750 − 656.25 | **93.75 DA** |

The difference is a consequence of the **calculation-basis** question (§6.4, §9.3), which **GQ-PE-6 must specify** — not a dependency of GQ-PE-6 on a remainder question.

### 11.4 Finding

> ### **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**

between the GQ-PE-6 UPDATE-vs-NEW semantic choice and:

- remainder storage
- remainder ownership
- remainder expiration
- remainder conversion timing

The two are **independent**. GQ-PE-6 can be decided without resolving any of them, and resolving any of them does not answer GQ-PE-6.

**Preserved note (P-16).** `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 asserts "Financial remainder **accumulation** — ✅ YES". PC-DEC-3 establishes **preservation**, not accumulation. The term discrepancy is preserved and not reconciled.

---

## 12. Usability

### 12.1 Usability — Not Decided Here

**Usability (C-9)** is *"the downstream determination of whether an entitlement unit may be consumed (e.g., attendance at a lesson session)."*

It is a **separate lifecycle determination**, and the mandatory separation **Entitlement Creation ≠ Usability** is preserved without alteration.

**Usability policy remains OPEN** (GQ-PE-1 Decision Record §18, item 19; Dependency Map Q-19, with the finding **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**).

### 12.2 Can UPDATE vs NEW Be Decided Without Deciding Usability?

**Yes.**

| Test | Result |
|---|---|
| Does either model require the entitlement to be usable? | No. Both produce a **created** state. Creation is not usability. |
| Does either model's correctness depend on a usability rule? | No. Identity and arity are properties of the holding, not of the consumption permission. |
| Does GQ-PE-6's authorization chain include a usability condition? | No. The ratified chain is `Sufficiency + GQ-PE-1 policy + Enrollment creation policy → Entitlement Creation`. Usability is downstream of that. |
| Does a usability decision require GQ-PE-6 first? | No — see §12.4. |

### 12.3 The One Point of Contact — Recorded, Not a Dependency

Consumption (SD-015) decrements entitlement. Where multiple entitlements exist (a possible consequence of the NEW model), a consumption needs a **target**. That is an **internal specification requirement of the NEW model** (§9.4 item 4), not a dependency on the usability decision.

Distinguish carefully:

| Statement | Status |
|---|---|
| "May the created entitlement be consumed at all?" | **Usability policy — OPEN**, and independent of GQ-PE-6 |
| "Given that it may be consumed, which entitlement record does a consumption decrement?" | **An internal specification requirement of whichever model is chosen** |

The first is usability. The second is GQ-PE-6's own follow-on specification. **Conflating them would create the implicit dependency this preparation must not create.**

### 12.4 The Reverse Direction — Considered and Not Established

Could a usability decision require GQ-PE-6 first? A usability rule that speaks of "the entitlement balance" would need a defined balance semantics — but that is GQ-PE-8, not GQ-PE-6. The Dependency Map recorded no edge from Q-19 to Q-06.

> ### **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**

between GQ-PE-6 and usability policy, **in either direction**.

### 12.5 Finding

**UPDATE vs NEW can be decided without deciding whether the resulting entitlement is usable.**

No implicit dependency has been created by this preparation.

---

## 13. Candidate Governance Models

Three neutral candidate models are prepared. **They are not ranked. No recommendation is made.**

---

### 13.1 Model A — Subsequent qualifying contribution **updates** existing entitlement

#### 13.1.1 Semantic meaning

A subsequent qualifying contribution **maintains the identity** of the existing entitlement and changes its state. One entitlement identity exists per (subject enrollment × Financial Basis). The entitlement is a **persisting object**, and the subsequent contribution is an **event that modifies** it.

#### 13.1.2 Compatibility with existing invariants

| Invariant / Source | Compatibility |
|---|---|
| C-7 — Creation is a governed transition that "establishes **or updates**" | **Compatible** |
| C-8 — Balance is "unconsumed entitlement units **on a LessonEntitlement record**" | **Compatible** — singular record reading |
| ADR-046 §13 — Enrollment "creates **or maintains**" | **Compatible** |
| ADR-046 §12 — Enrollment owns "Entitlement truth" | **Compatible** |
| ADR-046 §15 Inv 1 / Inv 12 — one owner; no second source of truth | **Compatible** — single identity is the strongest form |
| SD-031 / SD-033 — transfer remaining entitlement "as-is" | **Compatible** — one holding transfers cleanly |
| SD-022 — carry-over | **Compatible** |
| SD-015 — consumption decrements | **Compatible**, subject to the update-target rule |
| Calculation ≠ Sufficiency ≠ Creation ≠ Usability | **Compatible** |

**No invariant conflict identified.**

#### 13.1.3 Unresolved questions

| # | Unresolved |
|---|---|
| 1 | Does the update target **quantity** (U-1/U-3) or **balance** (U-2)? |
| 2 | Is the resulting figure computed as **Q2** (accumulated) or by adding **Q1** (delta)? |
| 3 | What happens to units already consumed (ES-1)? |
| 4 | Does contribution-level **lineage** survive the update, and for how long? |
| 5 | Is Family 1 re-evaluated on each accumulation event (§5.5)? |
| 6 | How is an intermediate sufficient state handled (S7)? |

#### 13.1.4 Potential contradictions

| # | Potential contradiction | Condition |
|---|---|---|
| 1 | Reviving consumed units would nullify the SD-015 decrement | Update sets balance to the recalculated Q2 after prior consumption (ES-1 row 3) |
| 2 | Total exceeding the configured Unit Quantity | Update proceeds past the basis with no cap (S5) |
| 3 | Tension between merge (U-4) and required lineage | Both asserted simultaneously |

#### 13.1.5 Required additional governance

Update target (quantity vs balance) · delta-vs-accumulated computation basis · consumption interaction · over-basis behaviour.

---

### 13.2 Model B — Subsequent qualifying contribution **creates additional** entitlement

#### 13.2.1 Semantic meaning

Each qualifying contribution produces its **own** entitlement. Identity is **contribution-granular**. The holding is a **set of entitlements**, and the subsequent contribution **adds a member** rather than modifying an existing one.

#### 13.2.2 Compatibility with existing invariants

| Invariant / Source | Compatibility |
|---|---|
| C-3 / MP-1 — Accumulated Contribution is a financial fact, "not an entitlement determination" | **Compatible** — and structurally reinforced |
| C-7 — Creation is a governed transition that "establishes" | **Compatible** |
| ADR-046 §12 — Enrollment owns "Lesson Entitlement lifecycle" and "Remaining entitlement" | **Compatible** — a set is within the owned lifecycle |
| ADR-046 §15 Inv 1 — one authoritative owner | **Compatible** |
| ADR-046 §15 Inv 12 — no second source of truth | **Reconcilable, requires care** — multiple records are not a second *source*, but a stated aggregation is needed to preserve a single entitlement **truth** |
| **C-8** — "unconsumed entitlement units **on a LessonEntitlement record**" | **Requires extension** — singular phrasing presumes one record per holding |
| **SD-031 / SD-033** — transfer "the remaining entitlement **as-is**" | **Requires extension** — undefined for a multi-record holding |
| **SD-022** — unused entitlement carries over | **Requires extension** |
| **SD-015** — consumption decrements | **Requires extension** — no stated target among several entitlements |
| Calculation ≠ Sufficiency ≠ Creation ≠ Usability | **Compatible** |

#### 13.2.3 Unresolved questions

| # | Unresolved |
|---|---|
| 1 | Is the new entitlement's quantity **incremental** (Q1) or **accumulated** (Q2)? (§9.3) |
| 2 | What is the entitlement identity rule — per basis, per subject enrollment, or per contribution? |
| 3 | How is a **current balance** aggregated across multiple entitlements? |
| 4 | Which entitlement does a **consumption** decrement? |
| 5 | How do **carry-over** and **transfer** operate across a multi-record holding? |
| 6 | How is an **intermediate** entitlement treated once the basis is completed (S7)? |
| 7 | Is contribution-level lineage mandatory, optional, or retained indefinitely? |

#### 13.2.4 Potential contradictions

| # | Potential contradiction | Condition |
|---|---|---|
| 1 | Total exceeds the configured Unit Quantity | Accumulated-quantity reading with retained existing entitlement (S4 → 12 vs 8) |
| 2 | Total under-counts against a completed basis | Incremental reading (S4 → 7 vs 8) |
| 3 | Consumption targets an undefined entitlement | No consumption selection rule |
| 4 | Carry-over / transfer lose their object | No aggregation rule for a multi-record holding |

#### 13.2.5 Required additional governance

Quantity basis (incremental vs accumulated) · identity rule · aggregation rule · consumption selection rule · carry-over rule across records · transfer rule across records · cap / over-basis interaction.

---

### 13.3 Model C — Contribution is accumulated first; entitlement lifecycle is determined by a separate governed entitlement policy

#### 13.3.1 Semantic meaning

MP-1's Accumulated Contribution is the **financial input**. The **entitlement lifecycle** — how many entitlements exist, when they come into being, what identity they carry — is determined by a **separate governed entitlement policy**, not by the contribution event itself. Entitlement Creation is **policy-triggered**, not event-triggered.

#### 13.3.2 Compatibility with existing invariants

| Invariant / Source | Compatibility |
|---|---|
| Calculation ≠ Sufficiency ≠ Creation ≠ Usability | **Compatible**, and structurally reinforced |
| C-3 — Accumulated Contribution is a financial fact | **Compatible** |
| C-6 / PP-DEC-2 — Sufficiency is a **governed** determination | **Compatible** |
| C-7 — Creation is "according to the **applicable entitlement-creation policy**" | **Compatible** — the model takes this phrasing literally |
| ADR-047 A1 / R-2 — "Enrollment owns and applies the entitlement-creation rule" | **Compatible** |
| ADR-046 §13 — Enrollment "creates **or maintains**" | **Compatible** |
| ADR-046 §13 — "The exact mechanism for this integration is NOT decided" | **Compatible** — the model places that mechanism in the policy |
| SD-026-D-2 = D — SUFFICIENCY-INDEPENDENT CALCULATION | **Compatible** |

**No invariant conflict identified.**

#### 13.3.3 Unresolved questions

| # | Unresolved |
|---|---|
| 1 | **What is the policy?** The model names a governing instrument that does not yet exist. |
| 2 | What **triggers** evaluation — each allocation, each accumulation, a period boundary, or an explicit act? |
| 3 | Does the policy produce one entitlement or many? |
| 4 | Does the policy restate or merely extend? |
| 5 | Which of §6.4's quantities (Q1 / Q2) is the policy's input? |
| 6 | Where does the policy sit relative to GQ-PE-8 (balance representation)? |

#### 13.3.4 Potential contradictions

**None identified against existing invariants.** The model's risk is not conflict but **non-answer**: unless the policy is specified, the model relocates the substantive question rather than resolving it. That is recorded as a **completeness limitation**, not a contradiction.

#### 13.3.5 Required additional governance

The policy itself — trigger · identity · arity · quantity basis · consumption selection · cap interaction · remainder interaction.

---

### 13.4 Cross-Model Observations

Recorded neutrally. **No ranking is implied by the order of any column.**

| Observation | Models affected |
|---|---|
| Each model preserves the mandatory separations | A · B · C |
| Each model is compatible with the ratified ownership boundary (ADR-046) | A · B · C |
| Each model requires **at least one** further specification to be operational | A · B · C |
| The model's correctness cannot be evaluated without a **quantity basis** rule (Q1 vs Q2) | A · B |
| The model raises a **consumption target** question | A (mildly) · B (structurally) |
| The model requires **extension** of C-8's singular phrasing | B |
| The model requires extension of SD-022 / SD-031 / SD-033 semantics | B |
| The model defers rather than answers, absent further governance | C |

**No model is ranked. No model is recommended. This preparation does not select.**

---

## 14. Decision Readiness

### 14.1 Readiness Vocabulary

| Label | Meaning |
|---|---|
| **Decision-ready** | Expressible as a coherent rule, no invariant conflict, and no further semantic rule required before the choice is meaningful |
| **Requires additional governance** | Coherent, but one or more further governance decisions must accompany or follow it before the rule is operational |
| **Semantically conflicted** | Conflicts with a ratified invariant |
| **Insufficiently specified** | The model does not state a rule determinate enough to evaluate |

### 14.2 Determination

| Model | Readiness | Basis |
|---|---|---|
| **Model A** — UPDATE | **REQUIRES ADDITIONAL GOVERNANCE** | No invariant conflict identified. But the term "update" is not fixed by the source (§8.2), and the update **target** (quantity vs balance) changes the outcome in ES-1. At least one further semantic rule is required. |
| **Model B** — NEW | **REQUIRES ADDITIONAL GOVERNANCE** | No invariant conflict identified. But the model does not self-determine its **quantity** (§9.3), and requires an aggregation, consumption-target, carry-over and transfer specification against C-8 / SD-022 / SD-031 / SD-033. |
| **Model C** — Accumulated then policy | **INSUFFICIENTLY SPECIFIED** | No invariant conflict identified. The model names a governing policy that **does not exist** in the corpus. It is determinate only once that policy is governed. |
| *(any model)* | **SEMANTICALLY CONFLICTED** | **None.** No candidate model conflicts with a ratified invariant. |

### 14.3 The Source Formulation "REPLACE"

Per §1.5, the source enumerates a **third** formulation — *"the original 4 units are replaced by 8 units"* — which has no task option letter.

| Formulation | Readiness |
|---|---|
| **REPLACE** | **REQUIRES ADDITIONAL GOVERNANCE** — it is a change-of-quantity on a persisting identity, but on the evidence it is not distinguishable from Model A without a rule stating what "replaced" means for units already consumed (ES-1). |

**This preparation does not decide whether REPLACE is a variant of A, a variant of B, or a distinct model.**

### 14.4 Contrast with the Sufficiency Predicate Model Set — Term Caution

The corpus records that the Sufficiency Predicate **Model B** (ENTITLEMENT-CREATING-CONTRIBUTION) is **semantically conflicted** and is *"excluded by Semantic Review"*.

**That is a different Model B.** This section's Model B is **not** semantically conflicted. The two must not be conflated. See §1.6.

### 14.5 Overall Decision Readiness Statement

> **No candidate model is decision-ready as this preparation stands.**
>
> All three are **coherent** — none is semantically conflicted — but each requires additional governance before it becomes an operational rule. Model C is additionally **insufficiently specified** because its governing instrument does not yet exist.
>
> **This preparation does not select a model.**

---

## 15. Governance Questions Exposed

**These are exposed, not resolved.** Each is recorded with its character.

| # | Question | Character |
|---|---|---|
| **Q-01** | **What is the identity of an entitlement across subsequent payments?** Is identity per Financial Basis, per subject enrollment, per period, or per contribution? | **Semantic** |
| **Q-02** | **Does quantity accumulate on one entitlement or across multiple entitlements?** | **Semantic** |
| **Q-03** | **Is Family 1 re-evaluated on each accumulation event, or once at first sufficiency?** | **Semantic** |
| **Q-04** | **Does entitlement history need contribution-level lineage?** If so, for how long, and does it survive a merge (U-4)? | **Semantic** |
| **Q-05** | **Is the resulting figure computed incrementally (Q1) or from the accumulated total (Q2)?** | **Semantic** — and decisive for ES-1 and S3/S4 |
| **Q-06** | **How does consumption interact with a subsequent contribution?** Does an update revive consumed units? | **Semantic** — ES-1 |
| **Q-07** | **What happens if a payment arrives after some lessons were consumed?** | **Semantic** — ES-1, corresponding to business semantics S-14 |
| **Q-08** | **What happens when the accumulated contribution exceeds the Financial Basis?** | **Semantic** — intersects **cap / overpayment (OPEN)** |
| **Q-09** | **How does cap / overpayment interact with the model?** | **Semantic** — the question itself is OPEN |
| **Q-10** | **Does a remainder merge with a future contribution?** | **Semantic / OPEN** — remainder storage and ownership are OPEN; **no dependency established** (§11.4) |
| **Q-11** | **Does a later refund or reversal alter an existing entitlement or a newly created one?** | **Semantic / OPEN** — SD-026-D deferred |
| **Q-12** | **Does group or subject transfer affect accumulated entitlement?** | **Semantic / OPEN** — SD-031 / SD-033 `RATIFICATION NEEDED` |
| **Q-13** | **Does a change in the Applicable Financial Basis Version split the accumulation basis?** | **Semantic** — ES-2; version *identification* is Technical Design, but the *split* is semantic |
| **Q-14** | **Which entitlement does a consumption decrement, when several exist?** | **Semantic** — internal requirement of Model B |
| **Q-15** | **How is a "current balance" aggregated across multiple entitlements?** | **Semantic** — C-8's singular phrasing requires extension for Model B |
| **Q-16** | **Is "sub-threshold" a property of a contribution or of an accumulation?** | **Semantic** — exposed by S6 |
| **Q-17** | **What happens to an intermediate sufficient state when a later contribution arrives?** | **Semantic** — S7 |
| **Q-18** | **Are these semantic questions or Technical Design questions?** | **Classification** — see §15.1 |

### 15.1 Classification — Semantic vs Technical Design

The final exposed question is itself answered, because the corpus supports the answer:

| Question class | Classification | Basis |
|---|---|---|
| Identity of an entitlement across subsequent contributions | **Semantic — GQ-PE-6** | Determines what the governed rule *is* |
| Quantity basis (incremental vs accumulated) | **Semantic** | Changes the governed outcome |
| Consumption target, aggregation, lineage | **Semantic** | Governed consequences; not representation |
| Carry-over / transfer across multiple entitlements | **Semantic** | Extends SD-022 / SD-031 / SD-033 |
| Whether the state is held in one row or several | **Technical Design** | ADR-046 §16 lists "Database schema" as `NOT YET — Implementation design` |
| Whether an update is a mutable write or a compensating append | **Technical Design** | Same |
| Mechanism identifying the Applicable Financial Basis Version | **Technical Design** | GQ-PE-1 Decision Record §7.4 — explicit |
| Integration contract consistency model, sequencing, delivery semantics, retry, idempotency | **Technical Design** | ADR-046 §14 — "not decided by ADR-046"; Integration Contract §16 rows 18–23 |

**Technical Design is NOT AUTHORIZED.**

### 15.2 What Is Not Exposed

Deliberately absent from the list above — because they are **not** GQ-PE-6 questions, and creating them here would invent scope:

- whether a partial contribution may create entitlement (DECIDED — GQ-PE-1)
- what the sufficiency predicate is (DECIDED — GQ-PE-2)
- whether the entitlement balance is a single cumulative number (GQ-PE-8)
- whether the entitlement is usable (Usability policy)

---

## 16. Dependency Analysis

### 16.1 Verification 1 — GQ-PE-6 Does NOT Require GQ-PE-8 First

**VERIFIED.**

| Evidence | Content |
|---|---|
| `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` §5.1, row **Q-06** | Classification `C INDEPENDENT`; **Confidence: HIGH — absence of the GQ-PE-8 edge is explicit** |
| Same, row **Q-06**, `Depends On` column | `GQ-PE-1 (RATIFIED); MP-1 (DECIDED)` |
| Same, row **Q-06**, `Blocks` column | `Q-08 (soft — supplies the mechanism Q-08 describes)` |
| `I-004_PARTIAL_..._GOVERNANCE.md` §10, GQ-PE-6 | **"Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution)." — GQ-PE-8 is not listed |
| `I-004_PARTIAL_..._GOVERNANCE.md` §10, GQ-PE-8 | **"Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033" — GQ-PE-6 is not listed |

**Two independent source statements, in both directions, agree.** GQ-PE-6 does not require GQ-PE-8 first.

### 16.2 Verification 2 — GQ-PE-8 References GQ-PE-6 as a Soft Relationship

**VERIFIED.**

| Evidence | Content |
|---|---|
| Dependency Map, **SOFT-1** | From Q-08 to Q-06; **Type: SOFT**; **Direction: Q-06 → Q-08** |
| Evidence cited | GQ-PE-8 body: *"Subsequent payment = balance may increase (**GQ-PE-6**)"* |
| Why SOFT and not HARD | GQ-PE-6 appears in GQ-PE-8's **body**, not in its `Dependencies:` line |

**Reinforced by §10.2 above:** GQ-PE-8's second candidate formulation ("each payment creates its own entitlement") presupposes the GQ-PE-6 answer.

**The direction is preserved. GQ-PE-8 is not a prerequisite.**

### 16.3 Verification 3 — GQ-PE-6's Declared Dependencies Are Satisfied

| Declared dependency | Status | Satisfied? |
|---|---|---|
| **GQ-PE-1 = YES** | **RATIFIED** — 2026-10-03 | **YES** |
| **MP-1 (cumulative contribution)** | **DECIDED** — MP-1 = B (CUMULATIVE CONTRIBUTION) | **YES** |

**All declared prerequisites are satisfied. GQ-PE-6 has no unmet dependency.**

### 16.4 Verification 4 — No New Dependency Invented

Every candidate dependency considered during this preparation, with its outcome:

| Candidate dependency | Outcome | Basis |
|---|---|---|
| **GQ-PE-6 → GQ-PE-8** | **NOT ESTABLISHED** | Both sources omit it; direction runs Q-06 → Q-08 |
| **GQ-PE-6 → cap / overpayment** | **NOT ESTABLISHED** | No source declares it. S5 exposes an *interaction*; the Dependency Map records cap/overpayment as `C INDEPENDENT` with **NO EXPLICIT DEPENDENCY ESTABLISHED**. |
| **GQ-PE-6 → sub-threshold treatment** | **NOT ESTABLISHED** | Dependency Map: sub-threshold depends only on RATIFIED items (GQ-PE-1, PC-DEC-3). S6 exposes an interaction. |
| **GQ-PE-6 → remainder storage / ownership** | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | §11.4 — established by analysis in this document |
| **GQ-PE-6 → usability policy** | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | §12.4 — considered in both directions, established in neither |
| **GQ-PE-6 → GD-1 (billing cadence)** | **NOT ESTABLISHED as a governance dependency** | See §16.5 |
| **GQ-PE-6 → SD-022 / SD-031 / SD-033** | **NOT ESTABLISHED** | These are **GQ-PE-8's** dependencies, not GQ-PE-6's |
| **GQ-PE-6 → SD-026** | **NOT ESTABLISHED as a governance dependency** | See §16.6 |
| **GQ-PE-6 → SD-015 (consumption)** | **NOT ESTABLISHED** | Consumption is a *specification requirement inside* the chosen model (§12.3), not an upstream prerequisite |

### 16.5 GD-1 — Considered and Not Established

**Evidence considered.** `ADR-046 §17` states:

> "**GD-1 (billing cadence):** Must be resolved before **implementing** carry-over mechanics and **entitlement balance computation**."

**Recorded verbatim and assessed:**

| Test | Result |
|---|---|
| Is the statement about a governance decision or an implementation gate? | **Implementation** — "before *implementing*" |
| What does it gate? | Carry-over mechanics and **entitlement balance computation** — these are **GQ-PE-8** topics, not the GQ-PE-6 identity question |
| Does any source state that GD-1 blocks the GQ-PE-6 decision? | **No** |
| Does the Dependency Map establish it? | **No** — the Map's `Q-06` row does not list GD-1 |

> **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** between GQ-PE-6 and GD-1.

### 16.6 SD-026 — Considered and Not Established as a Governance Dependency

**Evidence considered.** `ADR-046 §17` also states:

> "**SD-026 (fee → entitlement mapping):** Must be resolved before **implementing** entitlement creation logic."

**Assessed:** again an **implementation** gate, on *logic*, not a governance prerequisite for the GQ-PE-6 identity decision. SD-026's own status (`STUDY_DUES_BUSINESS_TRUTH.md`) is Business Truth **OPEN** / Formal Governance **OPEN**, and is preserved (P-18).

> **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** between the GQ-PE-6 decision and SD-026.

**Preserved note.** ADR-047 §4.1 (A1, APPROVED) already fixes the *source* of the entitlement count — the applicable Group session-configuration input, applied by Enrollment — which is why this implementation gate does not become a governance prerequisite here. SD-026's OPEN status is preserved unaltered.

### 16.7 Dependency Analysis — Verdict

> **GQ-PE-6 depends on GQ-PE-1 (RATIFIED) and MP-1 (DECIDED). Both are satisfied.**
>
> **GQ-PE-6 does NOT require GQ-PE-8 first.**
>
> **GQ-PE-8 references GQ-PE-6 as a soft relationship, direction Q-06 → Q-08.**
>
> **No new dependency has been invented.**

---

## 17. Decision Boundary

> ### **GQ-PE-6 = OPEN**
>
> **No UPDATE/NEW decision has been made.**
>
> **No GQ-PE-8 decision has been made.**
>
> **No implementation authorization.**
>
> **No Technical Design authorization.**

### 17.1 What Remains Open Immediately Adjacent to This Preparation

| Item | Status |
|---|---|
| GQ-PE-6 — subsequent contribution: UPDATE vs NEW | **OPEN** |
| GQ-PE-8 — Entitlement Balance semantics | **OPEN** — depends on SD-022 / SD-031 / SD-033 |
| GQ-PE-4 — Monetary Remainder and Usability | **OPEN** |
| GQ-PE-5 — Outstanding / Usability / attendance authorization | **OPEN** |
| Cap / overpayment | **OPEN** |
| Sub-threshold contribution treatment | **OPEN** |
| Monetary Remainder storage / ownership | **OPEN** |
| Usability policy | **OPEN** |
| Refund / reversal / discount / multi-period / prepayment / bonus / trial / manual | **OPEN** — SD-026-D deferred |
| SP-DEC-6 · SP-DEC-7 | **OPEN** |
| Residual SP-DEC-1 scope | **OPEN** |

### 17.2 What This Preparation Does Not Authorize

This document does not authorize: Technical Design · source code · schema · migrations · API · UI · tests · creation of any aggregate, entity, or service · any change to entitlement-creation machinery · the resolution of any provenance item in §2.5 · the representational corrections recorded as AI-1, AI-2, AI-3 in `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §3.5.

Authorizing any of the above requires a separate, explicit Project Owner decision. **Nothing in this document constitutes one.**

### 17.3 Decision Authority

The GQ-PE-6 decision belongs to the **Project Owner — Operative Architecture Authority**, under the EduNova Governance Authority Model. This preparation does not exercise that authority.

---

## 18. Preservation Verification

### 18.1 Ratified Decisions — Verified Unchanged

| # | Item | Verified |
|---|---|---|
| 1 | **GQ-PE-1** = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT | ✅ **UNCHANGED** — cited only; §6.4 / §18 exclusions relied upon as-is |
| 2 | **GQ-PE-2** = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD | ✅ **UNCHANGED** — predicate reproduced verbatim in §5.1; not modified |
| 3 | **Decision 0 = PATH B** | ✅ **UNCHANGED** — not reopened |
| 4 | **G-DEC-1..5** | ✅ **UNCHANGED** — G-DEC-1 = C · G-DEC-2 = B · G-DEC-3 = A · G-DEC-4 = B · G-DEC-5 = A |
| 5 | **PC-DEC-1..4** | ✅ **UNCHANGED** — incl. PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER and PC-DEC-4 = D (NO MINIMUM PAYMENT THRESHOLD) |
| 6 | **PP-DEC-1..3** | ✅ **UNCHANGED** — PP-DEC-1 = MODEL-C · PP-DEC-2 = C · PP-DEC-3 = C |
| 7 | **SD-026-D-1..4** | ✅ **UNCHANGED** — C · D · D · B |
| 8 | **MP-1** | ✅ **UNCHANGED** — B (CUMULATIVE CONTRIBUTION); relied upon as a satisfied prerequisite |
| 9 | **ADR-046** | ✅ **UNCHANGED** — read-only; §12, §13, §14, §15, §16, §17 cited; ownership boundary not modified |
| 10 | **ADR-047** | ✅ **UNCHANGED** — read-only; A1 / B1 / C1 / D1 preserved; ND-1…ND-13 register not modified |
| 11 | **Integration Contract source** | ✅ **UNCHANGED** — read-only; §16 row statuses quoted as-is, incl. row 3 `OPEN / NOT DECIDED` |
| 12 | **§16 #3 Alignment** | ✅ **UNCHANGED** — the three-dimension model preserved; `BOARD-READY / PENDING` **not** upgraded |

### 18.2 Repository — Verified Unmodified

| Check | Result |
|---|---|
| Code modified | ✅ **NONE** |
| Schema modified | ✅ **NONE** |
| Migrations modified | ✅ **NONE** |
| API modified | ✅ **NONE** |
| UI modified | ✅ **NONE** |
| Tests modified | ✅ **NONE** |

### 18.3 Contradictions Reported as Provenance, Not Reconciled

| ID | Item | Disposition |
|---|---|---|
| **P-14** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 sequential model (Calculation before Sufficiency; Sufficiency directly before Usability with no Entitlement Creation node) | **PRESERVED** — not reconciled |
| **P-15** | Same doc §11.2 — `I-004 sufficiency predicate \| [D] BLOCKED \| Blocked by SD-026-D` (stale) | **PRESERVED** — not corrected |
| **P-16** | Same doc §9.2 — "Financial remainder **accumulation**" vs PC-DEC-3 **preservation** | **PRESERVED** — not reconciled |
| **P-17** | "establishes **or updates**" (GQ-PE-1 §6.1) / "creates **or maintains**" (ADR-046 §13) vs GQ-PE-6 OPEN | **PRESERVED — and flagged in §2.5, §3.4 as the highest-risk misreading.** Not a decision. |
| **P-18** | SD-026 OPEN + formula prohibition vs ratified C-4 / PC-DEC-3 / proportional calculation | **PRESERVED** — SD-026's OPEN status and its prohibition not overwritten; the Unit-Value-from-configuration reading noted as supported, not asserted as a reconciliation |
| **P-19** | Accumulation gap — S-10 and GQ-PE-6 illustrate accumulation but neither addresses identity | **PRESERVED** — recorded as the gap this preparation addresses |

### 18.4 Additional Preservation Statements

| # | Check | Result |
|---|---|---|
| 1 | No new governance decision made | ✅ CONFIRMED — Status is PRE-DECISION; §13 prepares, §14 assesses, neither selects |
| 2 | No open question ratified | ✅ CONFIRMED — every item in §17.1 retains OPEN status |
| 3 | No option or model selected, ranked, or recommended | ✅ CONFIRMED — §13.4 records observations only; §14.5 declines selection |
| 4 | No second Sufficiency Predicate created | ✅ CONFIRMED — §5.4 |
| 5 | Family 1 unaltered | ✅ CONFIRMED — §5.1 |
| 6 | Mandatory separations preserved | ✅ CONFIRMED — §2.4; Calculation ≠ Sufficiency ≠ Creation ≠ Usability not collapsed |
| 7 | No ownership rule created | ✅ CONFIRMED — remainder ownership left OPEN; no new owner assigned |
| 8 | MAS example treated as MAS-specific | ✅ CONFIRMED — §7.1; ADR-047 §4.2 B1 applied |
| 9 | No storage mechanics decided | ✅ CONFIRMED — §6.6, §8.5 |
| 10 | No dependency invented | ✅ CONFIRMED — §16.4 lists nine candidates, each with an outcome |
| 11 | Confidence not assigned by inference | ✅ CONFIRMED — source-stated dependencies marked HIGH; unstated ones marked **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| 12 | Term-mapping cautions recorded | ✅ CONFIRMED — §1.5 (source formulations vs task options), §1.6 (this document's Models A/B/C vs the Sufficiency Predicate Models A/B/C) |

---

## 19. Final Report

### 19.1 Report Items

| Item | Result |
|---|---|
| **Artifact created** | `backend/governance/I-004_GQ_PE6_DECISION_PREPARATION.md` |
| **Revision** | **1.0** |
| **Status** | `GOVERNANCE DECISION PREPARATION — PRE-DECISION` |
| **Scenarios analyzed** | **9** — S1, S2, S3, S4, S5, S6, S7, ES-1 (consumption between contributions), ES-2 (different Financial Basis Version) |
| **Dimensions per scenario** | **7** — Financial Contribution · Accumulated Contribution · Calculation result · Sufficiency · Entitlement Creation · Entitlement Balance · Usability |
| **Candidate models** | **3** — Model A (UPDATE) · Model B (NEW) · Model C (accumulated first, policy-determined). Plus the source's **REPLACE** formulation, prepared separately because it has no task option letter. **Not ranked. Not recommended. Not selected.** |

### 19.2 Decision Readiness

| Model | Readiness |
|---|---|
| **Model A** — UPDATE | **REQUIRES ADDITIONAL GOVERNANCE** — no invariant conflict; update target (quantity vs balance) and consumption interaction unspecified |
| **Model B** — NEW | **REQUIRES ADDITIONAL GOVERNANCE** — no invariant conflict; quantity basis, aggregation, consumption target, carry-over and transfer across records unspecified |
| **Model C** — Accumulated then policy | **INSUFFICIENTLY SPECIFIED** — the governing policy does not exist in the corpus |
| **REPLACE** (source formulation) | **REQUIRES ADDITIONAL GOVERNANCE** |
| Any model | **Not semantically conflicted** — no conflict with a ratified invariant identified |

**No model is decision-ready as this preparation stands.** No model was selected.

### 19.3 Dependencies Confirmed

| Dependency | Type | Status |
|---|---|---|
| **GQ-PE-1 = YES** | Declared HARD prerequisite | **RATIFIED — satisfied** |
| **MP-1 (cumulative contribution)** | Declared HARD prerequisite | **DECIDED — satisfied** |
| **GQ-PE-8 references GQ-PE-6** | **SOFT**, direction **Q-06 → Q-08** | Confirmed — preserved |

**GQ-PE-6 has no unmet dependency.**

### 19.4 Dependencies NOT Established

| Candidate dependency | Finding |
|---|---|
| GQ-PE-6 → GQ-PE-8 | **NOT ESTABLISHED** — both sources omit it; direction runs the other way |
| GQ-PE-6 → cap / overpayment | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| GQ-PE-6 → sub-threshold treatment | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| GQ-PE-6 → remainder storage / ownership / expiration / conversion timing | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| GQ-PE-6 → usability policy (either direction) | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| GQ-PE-6 → GD-1 (billing cadence) | **NOT ESTABLISHED** — ADR-046 §17 states an *implementation* gate on balance computation, not a governance prerequisite |
| GQ-PE-6 → SD-022 / SD-031 / SD-033 | **NOT ESTABLISHED** — these are GQ-PE-8's dependencies |
| GQ-PE-6 → SD-026 | **NOT ESTABLISHED** — implementation gate on *logic*, not a governance prerequisite |
| GQ-PE-6 → SD-015 (consumption) | **NOT ESTABLISHED** — a specification requirement *inside* the chosen model |

**No dependency was invented.**

### 19.5 Open Governance Questions Exposed

**18 exposed** (Q-01 … Q-18), of which **17 are semantic** and **1 is a classification question** answered in §15.1 as: entitlement identity, quantity basis, consumption target, aggregation, lineage, carry-over/transfer across records and version-split are **semantic**; storage representation, update mechanics, version identification, and integration consistency/retry/idempotency are **Technical Design**.

None was resolved.

### 19.6 Preservation Checks

| # | Check | Result |
|---|---|---|
| 1 | GQ-PE-1 | ✅ UNCHANGED |
| 2 | GQ-PE-2 | ✅ UNCHANGED |
| 3 | Decision 0 = PATH B | ✅ UNCHANGED |
| 4 | G-DEC-1..5 | ✅ UNCHANGED |
| 5 | PC-DEC-1..4 | ✅ UNCHANGED |
| 6 | PP-DEC-1..3 | ✅ UNCHANGED |
| 7 | SD-026-D-1..4 | ✅ UNCHANGED |
| 8 | MP-1 | ✅ UNCHANGED |
| 9 | ADR-046 | ✅ UNCHANGED |
| 10 | ADR-047 | ✅ UNCHANGED |
| 11 | Integration Contract source | ✅ UNCHANGED |
| 12 | §16 #3 Alignment | ✅ UNCHANGED |
| 13 | Code / schema / API / UI / tests / migrations | ✅ NONE MODIFIED |
| 14 | Contradictions reported as provenance | ✅ 6 recorded (P-14 … P-19) — **none reconciled** |

### 19.7 Implementation Authorization

> ### **NOT AUTHORIZED.**
>
> No Technical Design authorization. No implementation authorization. No source code, schema, migration, API, UI, or test authorization.

### 19.8 Closing Statement

> **GQ-PE-6 remains OPEN.**
>
> The question is about **entitlement identity across repeated qualifying contributions** — a question that survives GQ-PE-1 and GQ-PE-2 because Family 1 is idempotent with respect to a second qualifying contribution and MP-1 governs only the financial side of the boundary.
>
> Three candidate models are prepared. Two are coherent but require additional governance. One is insufficiently specified. **None is selected.**
>
> The dependency position is preserved: **GQ-PE-6 does not require GQ-PE-8 first.**
>
> This document makes **no decision**.

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**GQ-PE-6:** **OPEN**
**Decisions made by this document:** NONE
**Models selected by this document:** NONE
**Implementation authorized by this document:** NONE
