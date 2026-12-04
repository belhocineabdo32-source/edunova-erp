# I-004 — GQ-PE-6 ENTITLEMENT IDENTITY — SEMANTIC CLARIFICATION

**Document Type:** Governance Semantic Clarification
**Revision:** 1.0
**Status:** `GOVERNANCE SEMANTIC CLARIFICATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** `NOT AUTHORIZED`
**Date:** 2026-10-03
**Subject:** The semantic object whose identity is questioned by GQ-PE-6

---

## 0. Status Declaration

This artifact is **semantic clarification only**.

It does **NOT**:

- decide GQ-PE-6
- select UPDATE
- select NEW
- select REPLACE
- create a new entitlement lifecycle decision
- ratify any new governance rule
- modify GQ-PE-1
- modify GQ-PE-2
- modify MP-1
- modify GQ-PE-8
- modify ADR-046
- modify ADR-047
- modify the Integration Contract source
- authorize Technical Design
- authorize implementation
- modify code, schema, migrations, API, UI, or tests

**No decision has been made. GQ-PE-6 remains OPEN.**

**The artifact's purpose is to make the semantic question precise enough for a later Project Owner governance decision.**

---

## 1. Authoritative Source Corpus

### 1.1 Primary Basis

| # | Artifact | Used for |
|---|---|---|
| 1 | `I-004_GQ_PE6_DECISION_PREPARATION.md` | Problem statement; scenario set; candidate models; provenance P-14…P-19 |
| 2 | `I-004_GQ_PE1_DECISION_RECORD.md` | Ratified Entitlement Creation boundary; §6.1, §6.4, §7.3, §7.4, §18 |
| 3 | `I-004_GQ_PE2_DECISION_RECORD.md` | Family 1 Sufficiency Predicate |
| 4 | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | Dependency baseline; Q-06; SOFT-1 |
| 5 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | C-1…C-12 concept set; §4.2 separations; §9 scenarios; §10 GQ-PE-1…GQ-PE-10 |
| 6 | `I-004_SD026-D_DECISION_RECORD.md` | D-1…D-4; deferred sub-case register |
| 7 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | PC-DEC / PP-DEC baseline; §9.1 interaction model; §11 open items |
| 8 | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | §16 #3 three-dimension model |
| 9 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Ownership; §12, §13, §15, §16, §17 |
| 10 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | A1 / B1 / C1 / D1; deferred governance register |
| 11 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | SD-012 · SD-013 · SD-014 · SD-015 · SD-016 · SD-022 · SD-026 · SD-031 · SD-033 · GD-1 |
| 12 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | **INV-1…INV-19**; §4.2 Unit Value derivation; **§9 F1-Q5 (Financial Basis version)**; §10 edge-case matrix |

### 1.2 Read-Only Discipline

All artifacts were inspected **read-only**. None was modified.

Where a source is stale, it is classified as **historical**, **superseded**, **provenance contradiction**, or **unresolved**. **No source was rewritten.**

### 1.3 Staleness Classification

| Source | Classification | Basis |
|---|---|---|
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 interaction model | **PROVENANCE CONTRADICTION** | Sequential model places Calculation before Sufficiency and omits Entitlement Creation — contradicts SD-026-D-2 = D and the mandatory separation C-6 ≠ C-9 (this document's P-14) |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §11.2 `I-004 sufficiency predicate \| [D] BLOCKED` | **HISTORICAL** | Written before SD-026-D was decided; GQ-PE-2 now supplies the predicate (P-15) |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 "Financial remainder **accumulation**" | **UNRESOLVED** | PC-DEC-3 establishes **preservation**; accumulation is asserted, not established (P-16) |
| `I-004_PARTIAL_..._GOVERNANCE.md` §9.3 "Overpayment \| PARTIALLY" | **UNRESOLVED** | Over-basis behaviour explicitly not governed |
| `STUDY_DUES_BUSINESS_TRUTH.md` SD-026 | **UNRESOLVED** | Business Truth OPEN / Formal Governance OPEN, with an explicit formula prohibition (P-18) |
| `I-004_SP_DECISION_1_PREPARATION.md` §8.2 SP-DEC-2/3/4 residual status | **HISTORICAL** | Representability findings made against Model A, pre-Family-1 (P-12) |

---

## 2. Current Governance Baseline

Preserved exactly. **Not modified by this artifact.**

### 2.1 GQ-PE-2 — Family 1 — Independent Monetary Threshold

```
Financial Contribution >= Unit Value
        AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
where Unit Value = Financial Basis Amount / Unit Quantity
```

Family 1 is a **floor**, not a completeness test. It does not require satisfaction of the full Financial Basis Amount.

### 2.2 GQ-PE-1 — Partial Contribution Creates Entitlement

> Where a Financial Contribution satisfies the ratified Family 1 Sufficiency Predicate, a partial contribution — that is, a contribution less than the full Financial Basis Amount — is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

### 2.3 MP-1 — Cumulative Contribution

> Payments allocated to the same Financial Basis are accumulated as a governed financial contribution.

### 2.4 Decision 0 — PATH B

Preserved.

### 2.5 Mandatory Semantic Separation

```
Calculation
   ≠ Sufficiency
   ≠ Entitlement Creation
   ≠ Usability
```

**And the sequence:**

```
Sufficiency
   → Entitlement Creation
   → Usability
```

### 2.6 Bounded Context Ownership

| Bounded Context | Owns |
|---|---|
| **Finance** | Monetary truth |
| **Enrollment** | Entitlement policy / lifecycle |
| **Group** | Pricing / session configuration |

### 2.7 Ratified Invariant Set (INV-1…INV-19)

Reproduced from `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §3, unmodified.

| # | Invariant | Source | Status |
|---|---|---|---|
| INV-1 | Calculation ≠ Sufficiency ≠ Usability | SD-026-D-2, PP-DEC-2, Integration Contract §5.2.4 | RATIFIED |
| INV-2 | Finance owns monetary truth | ADR-035 | FROZEN |
| INV-3 | Enrollment owns LessonEntitlement lifecycle | ADR-046 | RATIFIED |
| INV-4 | Group provides pricing configuration | G-DEC-1..5 | RATIFIED |
| INV-5 | Payment amount does NOT derive session count | SD-026-C / ADR-047 | RATIFIED |
| INV-6 | Proportional calculation configurable per institution | PC-DEC-1 | RATIFIED |
| INV-7 | Floor with monetary remainder (no fractional units) | PC-DEC-3 | RATIFIED |
| INV-8 | No minimum payment threshold | PC-DEC-4 | RATIFIED |
| INV-9 | Accumulated contribution is financial fact | SD-026-D-1 | DECIDED |
| INV-10 | Calculation may occur independently of Sufficiency Predicate | SD-026-D-2 | RATIFIED |
| INV-11 | Finance allocation determines contribution to Financial Basis | SD-026-D-3 | DECIDED |
| INV-12 | Invoice state CANCELLED = disqualifying financial fact | SD-026-D-4 | DECIDED |
| INV-13 | PAID is NOT a ratified sufficiency condition | SD-026-D-4 (Rev 1.1) | DECIDED/APPROVED |
| INV-14 | Partial payment = financial fact | PP-DEC-1 | RATIFIED |
| INV-15 | Sufficiency = governed predicate owned by Enrollment | PP-DEC-2 | RATIFIED |
| INV-16 | Payments to same Financial Basis accumulated | MP-1 | DECIDED |
| INV-17 | Outstanding does not automatically block attendance | SD-028 | CONFIRMED |
| INV-18 | Financial Basis = governed cross-BC concept | G-DEC-3 | RATIFIED |
| INV-19 | 1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula | ADR-047, SD-001, SD-002 | RATIFIED/CONFIRMED |

---

## 3. Purpose

### 3.1 The Clarification Task

This artifact clarifies the semantic meaning of:

> ### **ENTITLEMENT IDENTITY**
>
> when multiple financial contributions are allocated to the **same Financial Basis**.

### 3.2 The Question This Artifact Must Answer

> **What exactly is the semantic object whose identity is being questioned in GQ-PE-6?**

### 3.3 The Question This Artifact Must Not Answer

> Whether that object should be **updated** or **created new**.

**No option is selected in this document.**

### 3.4 Why Clarification Precedes Selection

GQ-PE-6 is phrased as a choice between verbs — UPDATE, REPLACE, NEW. A choice between verbs presupposes a shared understanding of the **noun** the verbs operate on. The noun is *Lesson Entitlement* — but Lesson Entitlement is not a single, fully specified semantic object in the corpus. Its **scope** is governed; its **identity** is not.

**Clarifying the noun is a precondition to choosing among the verbs.** That is the sole purpose of this artifact.

---

## 4. The Core Problem

### 4.1 The Problem Statement

> MP-1 establishes cumulative financial contribution.
>
> GQ-PE-1 establishes that a qualifying partial contribution may create entitlement.
>
> But neither decision establishes whether a later contribution:
>
> - modifies an existing entitlement,
> - creates another entitlement,
> - replaces an entitlement representation,
> - or follows another lifecycle semantic.

### 4.2 The Precise Location of the Gap

The gap is **not** in the financial layer. It is **not** in the sufficiency layer. It is at the point where a **governed financial accumulation** meets an **entitlement object whose identity is undefined**.

| Layer | Governed? | What it fixes |
|---|---|---|
| Payment recording | ✅ Finance (ADR-035 / INV-2) | The monetary fact |
| Payment allocation | ✅ SD-026-D-3 = D (ALLOCATION-DRIVEN) | Which Financial Basis the contribution belongs to |
| Accumulation | ✅ MP-1 = B (CUMULATIVE CONTRIBUTION) | The running financial total |
| Calculation | ✅ C-4 / PC-DEC-3 | The computed quantity and remainder |
| Sufficiency | ✅ Family 1 (GQ-PE-2) | The monetary qualification verdict |
| Permission to create | ✅ GQ-PE-1 | That a partial contribution may create entitlement |
| **Entitlement identity across contributions** | ❌ **NOT GOVERNED** | **GQ-PE-6** |
| Balance representation | ❌ OPEN | GQ-PE-8 |
| Usability | ❌ OPEN | Usability policy |

### 4.3 Why Financial Accumulation Identity ≠ Entitlement Identity

This is the central conceptual claim of this artifact. It is established by the corpus, not asserted by this document.

**The corpus states the separation itself.** C-3 (Accumulated Contribution) is defined with an explicit scope limit:

> "The sum of all allocated Financial Contributions to a specific Financial Basis. **This is a financial FACT, not an entitlement determination.**"

**Five independent grounds establish that the two identities are not the same:**

| # | Ground | Source |
|---|---|---|
| 1 | C-3 defines itself as *"a financial FACT, **not an entitlement determination**"* | Business Semantics §4.1 |
| 2 | C-1 (Financial Contribution) is likewise *"a financial FACT, not a governance determination"* | Business Semantics §4.1 |
| 3 | The mandatory separation **C-3 ≠ C-6** exists specifically so that *"financial fact would [not] determine sufficiency"* | Business Semantics §4.2 |
| 4 | **INV-16** is deliberately worded as an *accumulation* invariant — it says payments accumulate, not that entitlements merge | Family 1 Semantic Check §3 |
| 5 | **INV-9** classifies accumulated contribution as a *financial fact* — a fact has no entitlement identity | Family 1 Semantic Check §3 |

**The consequence:**

> An accumulation is a **magnitude**. An entitlement is a **governed object**.
>
> A magnitude can grow without any object being created. An object can be created without any magnitude having grown.
>
> **MP-1 tells us the magnitude changed. It does not tell us what happened to the object.**

### 4.4 No Rule Is Invented to Connect Them

Per instruction, this artifact does **not** invent a rule connecting financial accumulation identity to entitlement identity.

| Rejected inference | Why rejected |
|---|---|
| "Because contributions accumulate, entitlements must accumulate" | Accumulation is defined as a financial fact, not an entitlement determination (C-3) |
| "Because a contribution is one event, it must produce one entitlement" | Event/object cardinality is not established by any source |
| "Because entitlement already exists, the new money must attach to it" | Attachment is precisely what GQ-PE-6 asks; assuming it would beg the question |
| "Because the basis is now complete, the entitlement must be restated" | Restatement is the REPLACE formulation; not semantically defined (§9) |

**The connection is the open question. It is not a premise.**

### 4.5 The Gap Restated in One Sentence

> **Multiple financial contributions can belong to one Financial Basis without any source stating how many entitlement objects those contributions belong to.**

---

## 5. The Conceptual Objects

Fourteen objects are clarified. For each: **semantic meaning supported by sources** · **what it does NOT mean** · **owner / bounded context (only where explicitly supported)** · **whether identity semantics are currently governed**.

---

### 5.1 Financial Basis

**Semantic meaning (supported).** The governed cross-BC concept carrying the pricing/session configuration that a contribution is paid toward and that an allocation targets. It is the source of **Amount** and **Unit Quantity**, from which **Unit Value** is derived. **INV-18:** *"Financial Basis = governed cross-BC concept | G-DEC-3 | RATIFIED."*

**What it does NOT mean.**
- It is **not** an entitlement. A Financial Basis is a pricing/configuration object; an entitlement is a lifecycle object.
- It is **not** itself a contribution, an allocation, or an accumulation.
- It does **not** carry an entitlement balance.

**Owner / bounded context.** Governed cross-BC (INV-18, G-DEC-3 RATIFIED). C-1 speaks of contributions paid *"toward a specific Financial Basis"*; C-2 speaks of allocation *"to"* one.

**Identity semantics governed?** **PARTIALLY.** Its **temporal identity** is governed by G-DEC-5 (Effective-dated + Versioned), so a Financial Basis may exist in more than one version over time — see §15. Its **cross-version identity** — whether V1 and V2 are the *same* Financial Basis in different temporal states or *different* Financial Bases — is **OPEN — NOT GOVERNED**.

**Definitional note (recorded, not resolved).** A standalone concept-definition artifact for *Financial Basis* was not located within the corpus inspected for this clarification. The meaning above is the meaning **supported by usage** across C-1, C-2, C-3, C-4, INV-18 and F1-Q5. This is recorded as a **definitional scope note**, not as a contradiction.

---

### 5.2 Financial Contribution

**Semantic meaning (supported).** **C-1:** *"The monetary amount that Finance has recorded as paid toward a specific Financial Basis. This is a financial FACT, not a governance determination."* Bounded context / lifecycle: **Payment recording**.

**What it does NOT mean.**
- It does **not** mean entitlement (C-1 ≠ C-4 separation exists so that *"Finance would [not] own entitlement calculation"*).
- It is **not** a sufficiency verdict, a calculation, or a creation event.
- **INV-14** classifies a partial payment as a financial fact.

**Owner / bounded context.** **Finance (monetary truth)** — explicitly stated in C-1 and INV-2.

**Identity semantics governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.** A Financial Contribution is identified as *an amount recorded as paid*. Whether two contributions to the same Financial Basis are **one financial contribution in two parts** or **two financial contributions** is not stated. This matters: §14 (Contribution Lineage) and §6 (Anchor B) both depend on it.

---

### 5.3 Payment Allocation

**Semantic meaning (supported).** **C-2:** *"Finance's determination of which Financial Basis a payment (or portion thereof) is allocated to. Allocation is Finance's monetary truth."* **SD-026-D-3 = D (ALLOCATION-DRIVEN).** **INV-11.**

**What it does NOT mean.**
- It does **not** determine which **Financial Basis version** governs the contribution. F1-Q5 states this explicitly: *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."*
- It does **not** create or modify entitlement.
- It does **not** determine entitlement identity.

**Owner / bounded context.** **Finance (allocation truth)** — explicitly stated in C-2.

**Identity semantics governed?** **PARTIALLY.** Allocation determines **which Financial Basis** a contribution belongs to — that is a governed targeting semantic. It does **not** determine contribution identity within that basis, nor any entitlement identity.

---

### 5.4 Accumulated Contribution

**Semantic meaning (supported).** **C-3:** *"The sum of all allocated Financial Contributions to a specific Financial Basis. **This is a financial FACT, not an entitlement determination.**"* Accumulation rule: **MP-1 = B (CUMULATIVE CONTRIBUTION)**; **INV-16**; **INV-9**.

**What it does NOT mean.** This is the load-bearing negative, stated by the source itself:
- It is **not** an entitlement determination.
- It is **not** a sufficiency verdict (C-3 ≠ C-6 separation).
- It is **not** an entitlement quantity.
- It is **not** an entitlement identity.
- Accumulating is **not** merging.

**Owner / bounded context.** **Finance (monetary truth, MP-1)** — explicitly stated in C-3.

**Identity semantics governed?** **PARTIALLY.** The Accumulated Contribution has a governed **scope**: it is *"per specific Financial Basis"*. Whether that scope is per **version** as well is **OPEN — NOT GOVERNED** (§15). The accumulated contribution has **no entitlement identity** — by its own definition.

---

### 5.5 Calculation

**Semantic meaning (supported).** **C-4:** *"The governed computation of entitlement quantity from the Accumulated Contribution **and the applicable Group configuration** (unit type, unit quantity, amount). May include proportional calculation where institutionally enabled (PC-DEC-1)."* Result rule: **PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER**; **INV-7**.

**What it does NOT mean.**
- It does **not** authorize Entitlement Creation. **C-4 ≠ C-6** and **C-5 ≠ C-7** separations exist so that *"calculated quantity would [not] establish sufficiency"* and *"computed result [would not] automatically create entitlement without governed authorization."*
- It is **not** sufficiency (**SD-026-D-2 = D**, SUFFICIENCY-INDEPENDENT CALCULATION; **INV-10**).
- It does **not** derive session count from payment amount (**INV-5**; ADR-047 §4.2 B1; §4.3 C1).

**Owner / bounded context.** **Enrollment (entitlement policy)** — explicitly stated in C-4.

**Identity semantics governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.** Calculation produces a **quantity**. A quantity has no identity. Critically, the corpus does not state whether Calculation is **recomputed over the whole Accumulated Contribution** or **per contribution** — the Q1/Q2 divergence (see §11.3 and §13).

---

### 5.6 Calculated Entitlement Quantity

**Semantic meaning (supported).** **C-5:** *"The RESULT of Calculation: N complete entitlement units + monetary remainder. This is a computed FACT, not a sufficiency determination."*

**What it does NOT mean.**
- It is **not** an entitlement. It is a computed figure.
- It is **not** an entitlement record, and it does **not** itself carry identity.
- It is **not** the same as Entitlement Balance (C-5 ≠ C-8).
- It is **not** a creation authorization (**C-5 ≠ C-7**).

**Owner / bounded context.** **Enrollment (computation result)** — explicitly stated in C-5.

**Identity semantics governed?** **NOT APPLICABLE — a computed fact has no identity.** Recorded explicitly so that the quantity/identity distinction in §12 is not blurred.

---

### 5.7 Lesson Entitlement

**Semantic meaning (supported).** The governed object whose lifecycle **Enrollment** owns. **ADR-046 §12** assigns Enrollment: *Lesson Entitlement lifecycle (creation, consumption, carry-over, transfer)*; *Entitlement scope (per subject enrollment)*; *Remaining entitlement*; *Carry-over state*; *Transfer semantics*; *Entitlement truth*. **INV-3:** *"Enrollment owns LessonEntitlement lifecycle."*

**Scope is governed.** **SD-013 / SD-014:** entitlement applies **per subject enrollment** — *"each subject enrollment carries its own 8-lesson entitlement, not a student-global pool"*; *"Lesson entitlement is tied to a specific subject enrollment, not to the student globally."* **ADR-046 §15 Inv-2:** *"Entitlement is scoped to the correct subject enrollment."*

**What it does NOT mean.**
- It is **not** a financial object.
- It is **not** a student-global pool (SD-014).
- It is **not** one-per-payment — **that is precisely the open question**.
- It is **not** one-per-version, one-per-period, or one-per-anything else — none of these is established.

**Owner / bounded context.** **Enrollment** — explicitly stated (ADR-046 §12, INV-3).

**Identity semantics governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED for identity *within a governed scope*.**

> **The precise finding:**
>
> Lesson Entitlement has a **governed scope** — per subject enrollment (SD-013 / SD-014 / ADR-046 Inv-2).
>
> Lesson Entitlement does **NOT** have a governed **identity cardinality** — how many entitlement objects exist within one scope when multiple contributions arrive.
>
> **The identity question lives *inside* a governed scope. It is not a scoping question.**

---

### 5.8 Entitlement Identity

**Semantic meaning (supported).** **None.** This concept does **not** appear as a defined concept in C-1…C-12, in ADR-046, or in ADR-047.

**What it does NOT mean.** It is **not**:
- a synonym for *entitlement scope* (§5.7 — scope is governed, identity is not)
- a synonym for *entitlement quantity* (§12)
- a synonym for *entitlement balance* (§13)
- a synonym for *entitlement record* — a record is a representation; identity is a semantic property

**Owner / bounded context.** Not assignable. No source assigns ownership of an *identity rule*, because no source states one. **Ownership is NOT invented here.**

**Identity semantics governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.**

> **This concept is the subject of this clarification, and it is not a defined concept in the corpus.** That is the finding, stated plainly.

---

### 5.9 Entitlement Quantity

**Semantic meaning (supported, by contrast and by usage).** The **total number of units** an entitlement was created to carry — i.e., the created counterpart of C-5's calculated quantity, as against the *unconsumed* figure of C-8.

**What it does NOT mean.**
- It is **not** Entitlement Balance (C-8 is explicitly *"the current number of **unconsumed** entitlement units"*).
- It is **not** the Calculated Entitlement Quantity (C-5 is a computed fact; quantity is a property of a created object — the **C-5 ≠ C-7** separation).
- It is **not** identity. §12 develops this.

**Owner / bounded context.** **Enrollment** — by INV-3 (lifecycle) and ADR-046 §12. The corpus does not use the term "Entitlement Quantity" as a numbered concept; this clarification derives it from the contrast between C-5 and C-8. **This derivation is flagged as a derived concept, not a source-defined one.**

**Identity semantics governed?** **NOT APPLICABLE.** A quantity is a number; it does not carry identity.

---

### 5.10 Entitlement Balance

**Semantic meaning (supported).** **C-8:** *"The current number of unconsumed entitlement units **on a LessonEntitlement record**. This is a lifecycle STATE, not a creation condition."*

**What it does NOT mean.**
- It is **not** a creation condition (stated in C-8 itself).
- It is **not** an entitlement quantity.
- It is **not** a sufficiency input.
- Its **representation** — whether *"a single cumulative number"* or *"tracked per-payment"* — is **OPEN** (GQ-PE-8).

**Owner / bounded context.** **Enrollment (ADR-046)** — explicitly stated in C-8. Cadence: *"After Creation; updated by consumption."*

**Identity semantics governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.** C-8 speaks of units *"on **a** LessonEntitlement record"* — singular. Whether that singularity is a semantic requirement or a description of the then-current model is **not stated**.

---

### 5.11 Consumption History

**Semantic meaning (supported, partially).** The record of entitlement decrements produced by attendance. **SD-015:** *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* **SD-016:** EXCUSED preserves entitlement — *"Only PRESENT and LATE consume entitlement."* **ADR-046 §15 Inv-3, Inv-4, Inv-8.**

**What it does NOT mean.**
- Consumption is **not** a financial event (ADR-046 Inv-9: *"Financial debt does not automatically block attendance"*; **INV-17**).
- Consumption is **not** usability — consumption **is** the use; usability is the **permission** to use (**C-7 ≠ C-9**).
- Consumption history is **not** stated to require preservation as a governed artifact. What is governed is that consumption **decrements** and that EXCUSED does not.

**Owner / bounded context.** **Enrollment** (*"consumes based on Attendance status"* — ADR-046 §15 Inv-3). Attendance owns the **attendance records** (ADR-046 Inv-11).

**Identity semantics governed?** **NOT GOVERNED as an identity-bearing artifact.** But consumption history is the **crucial test surface** for any identity model — see §10.

**Status note (recorded).** SD-015 and SD-016 are **Business Truth CONFIRMED / Formal Governance RATIFICATION NEEDED**.

---

### 5.12 Monetary Remainder

**Semantic meaning (supported).** **C-12:** *"The fractional monetary value preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit."* **INV-7.**

**What it does NOT mean.**
- It is **not** an entitlement unit (stated in C-12).
- It is **not** the same as Calculated Quantity (**C-12 ≠ C-5**).
- It is **not** the same as a sub-threshold contribution — the sources distinguish these (GQ-PE-1 Decision Record §9; Dependency Map Q-10).

**Owner / bounded context.** **Finance/Enrollment (pending ownership governance)** — stated verbatim in C-12. **Ownership is NOT invented here.**

**Identity semantics governed?** **NOT APPLICABLE**, and **ownership is OPEN — NOT GOVERNED.** Storage is DOWNSTREAM.

---

### 5.13 Usability

**Semantic meaning (supported).** **C-9:** *"The downstream determination of whether an entitlement unit may be consumed (e.g., attendance at a lesson session). This is a separate lifecycle determination."*

**What it does NOT mean.**
- It is **not** Entitlement Creation (**C-7 ≠ C-9** is mandatory).
- It is **not** sufficiency (**C-6 ≠ C-9**).
- It is **not** consumption itself.

**Owner / bounded context.** **Enrollment + Attendance** — explicitly stated in C-9.

**Identity semantics governed?** **NOT APPLICABLE**, and the policy itself is **OPEN — NOT GOVERNED**.

---

### 5.14 Contribution Lineage

**Semantic meaning (supported).** **None — for the entitlement layer.**

**What the corpus does establish:** **financial** allocation lineage. C-2 makes allocation Finance's monetary truth, and SD-026-D-3 = D makes allocation the determinant of which Financial Basis a contribution reaches. That is a **financial** traceability semantic.

**What it does NOT mean.**
- It is **not** an entitlement-level requirement.
- The existence of financial allocation lineage does **not** automatically transfer to entitlement. Per instruction: **that transfer is not made here.**
- It does not appear as a concept in C-1…C-12, ADR-046, or ADR-047.

**Owner / bounded context.** **Not assignable.** No source assigns ownership of an entitlement-lineage rule.

**Identity semantics governed?** **NOT GOVERNED.**

> **Verification.** A corpus-wide search for *"contribution lineage"* / *"entitlement lineage"* / *"lineage"* across `governance/` and `backend/governance/` returns **no source definition**. The only occurrences are in `I-004_GQ_PE6_DECISION_PREPARATION.md` — this clarification's own predecessor, which raises lineage as an **open question**, not as a governed concept.
>
> **Contribution Lineage is NOT GOVERNED. No line is drawn from financial allocation lineage to entitlement lineage.**

### 5.15 Concept Table Summary

| § | Concept | Source-defined? | Owner (explicit only) | Identity semantics |
|---|---|---|---|---|
| 5.1 | Financial Basis | Usage-supported | Governed cross-BC (INV-18) | **PARTIAL** — temporal identity via G-DEC-5; cross-version identity OPEN |
| 5.2 | Financial Contribution | ✅ C-1 | Finance | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| 5.3 | Payment Allocation | ✅ C-2 | Finance (allocation truth) | **PARTIAL** — targets a basis; version not determined |
| 5.4 | Accumulated Contribution | ✅ C-3 | Finance (MP-1) | **PARTIAL** — scope per Financial Basis; **no entitlement identity by definition** |
| 5.5 | Calculation | ✅ C-4 | Enrollment | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| 5.6 | Calculated Entitlement Quantity | ✅ C-5 | Enrollment | **NOT APPLICABLE** — a computed fact |
| 5.7 | Lesson Entitlement | ✅ ADR-046 §12 | Enrollment | **SCOPE governed; IDENTITY NOT GOVERNED** |
| 5.8 | **Entitlement Identity** | ❌ **NOT A DEFINED CONCEPT** | **not assignable** | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| 5.9 | Entitlement Quantity | Derived | Enrollment (INV-3) | **NOT APPLICABLE** |
| 5.10 | Entitlement Balance | ✅ C-8 | Enrollment (ADR-046) | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| 5.11 | Consumption History | ✅ SD-015 / SD-016 | Enrollment (+ Attendance records) | **NOT GOVERNED as identity-bearing** |
| 5.12 | Monetary Remainder | ✅ C-12 | **PENDING OWNERSHIP GOVERNANCE** | **NOT APPLICABLE** |
| 5.13 | Usability | ✅ C-9 | Enrollment + Attendance | **NOT APPLICABLE** — policy OPEN |
| 5.14 | Contribution Lineage | ❌ **NOT GOVERNED** | **not assignable** | **NOT GOVERNED** |

---

## 6. Entitlement Identity

### 6.1 The Question

An identity **anchor** is the property or combination of properties that determines **when two observations are observations of the same entitlement, and when they are observations of different entitlements**.

The question is: **which anchor, if any, does the corpus establish?**

### 6.2 Anchor A — Financial Basis Identity

**What it would mean semantically.** One entitlement identity per Financial Basis (within the governed per-subject-enrollment scope). A subsequent contribution to the same Financial Basis names the **same** entitlement object. The anchor is the **pricing configuration object**.

**What scenarios it explains.**
- S1, S2, S4 (same basis, second contribution) — the second contribution addresses the same object.
- S5 (over-basis) — mechanically expressible.
- SD-013 / SD-014 scoping — compatible: scope narrows to the subject enrollment, then the basis anchors within it.
- ADR-046 Inv-12 (*"No second source of truth is created"*) — a single identity per basis is the strongest form of this.

**What scenarios it fails to explain.**
- **S3/S4's incremental-vs-accumulated quantity divergence.** The anchor fixes *which object* but says nothing about *which quantity basis* — the object could be updated to Q2 = 8 or extended by Q1 = 3.
- **ES-2 (basis versioning).** If V1 and V2 are different Financial Bases, the anchor yields **two entitlements** for what a student experiences as one subject's entitlement. If they are the same basis in different temporal states, the anchor yields **one**. **The corpus does not settle which**, and G-DEC-5 makes the question live.
- **S7 (intermediate states).** The anchor does not say what becomes of a transient entitlement when accumulation was sufficient at step 2 but the basis was not yet complete.
- **ES-1/S6 (consumption between contributions).** The anchor says the object is the same; it does not say whether the object's **consumed** units are affected.

**Additional governance required.** Whether a Financial Basis is a stable identity across G-DEC-5 versions; and whether the subsequent contribution targets quantity or balance.

**Corpus support.** **Partial and indirect.** The basis is where accumulation happens (C-3, MP-1) and what a contribution is paid toward (C-1), so it is a natural candidate. **No source establishes it as the entitlement identity anchor.**

---

### 6.3 Anchor B — Contribution Identity

**What it would mean semantically.** One entitlement identity per **contribution** (or per allocation). Each qualifying contribution produces its own entitlement object. The anchor is the **financial event**.

**What scenarios it explains.**
- S2 (218.75 + 218.75 → two 1-unit entitlements) — maximally faithful to the contribution granularity.
- S7 (multiple payments → multiple entitlements) — explains arity directly.
- Distribution across subjects (S-12/S-15 in the business semantics doc) — each contribution's entitlement is traceable to its allocation.
- **C-3's scope limit** — structurally reinforces *"a financial FACT, not an entitlement determination"*, since the entitlement side keeps its own granularity.

**What scenarios it fails to explain.**
- **S1 and S4.** Under an accumulated-quantity reading, entitlements would total 12 against a basis supporting 8. Under an incremental reading, S4 yields 7 against a completed basis of 8. **Both readings are defective in S1/S4 on the illustrative values**, so the anchor alone does not produce a correct result.
- **ES-1 (consumption between contributions).** Consumption would target an undefined member of a multi-entitlement holding.
- **SD-022 / SD-031 / SD-033.** Carry-over and transfer are governed *"as-is"* for a holding; the sources define this for a single entitlement, not a set.
- **ADR-046 Inv-2 / SD-013 / SD-014.** Scoping is per subject enrollment; per-contribution identity within that scope is compatible but multiplies objects inside one scope without bound.
- **C-8's singular phrasing** (*"units **on a LessonEntitlement record**"*) — requires extension to an aggregation across records.

**Additional governance required.** Quantity basis (incremental vs accumulated); aggregation rule; consumption selection; carry-over and transfer across records; whether contribution-level identity is permanent or ephemeral.

**Corpus support.** **None establishes it.** It is the mechanical reading of the NEW formulation, not a governed anchor.

---

### 6.4 Anchor C — Entitlement Creation Event Identity

**What it would mean semantically.** The anchor is **the governed transition itself** (C-7). Each Entitlement Creation event produces a distinct identity; identity is not inherited from the financial side at all but from the **transition**.

**What scenarios it explains.**
- **S7 and S2** — arity follows the number of creation events.
- **C-7's own definition** — Creation is *"a governed transition"*; anchoring identity in the transition is consistent with treating Creation as the identity-producing act.
- **C-3's scope limit** — the cleanest structural separation of financial from entitlement identity.

**What scenarios it fails to explain.**
- **When does a creation event occur?** The corpus does not state the **trigger** — whether it fires on each qualifying contribution, on first sufficiency, or on a policy evaluation. Without a trigger, event cardinality is undefined.
- **S1/S4** — the same over/under-count defects as Anchor B, since event count would track contribution count.
- **Middle contributions.** If a contribution arrives while the accumulated contribution is already sufficient, does it produce a creation event? **Not stated.**
- **The `or updates` problem.** C-7's own wording admits *"establishes **or updates**"* — which means C-7 itself contemplates a transition that is **not** a pure creation. An anchor built on "creation event" cannot accommodate the "updates" branch without further specification (see P-17, §21).

**Additional governance required.** The creation trigger; whether creation events are one-per-contribution or one-per-policy-evaluation; how an "update" branch is identified.

**Corpus support.** **Partial.** C-7 is the governed transition, but C-7 does not define a trigger or an identity cardinality.

---

### 6.5 Anchor D — Enrollment / Subject Identity

**What it would mean semantically.** The anchor is the **subject enrollment**. One entitlement identity per subject enrollment — inherited directly from the governed scope.

**What scenarios it explains.**
- **SD-013 / SD-014 / ADR-046 §15 Inv-2** — this is the **only** anchor with explicit governing support, because the scope of an entitlement is governed as per-subject-enrollment.
- **S-12 / S-15** (multi-subject allocation) — each subject enrollment gets its own entitlement; the anchor distributes correctly.
- **SD-033** (subject change transfers applicable entitlement) — within-boundary transfer follows the enrollment.
- **ADR-046 Inv-1** (*"one authoritative owner"*) and **Inv-12** (*"No second source of truth"*).

**What scenarios it fails to explain.**
- **S1 / S2 / S3 / S4 / S5 / S6 / S7 — the entire GQ-PE-6 scenario set.** All of these involve **one** subject enrollment and **one** Financial Basis. The anchor is constant across every scenario and therefore **discriminates nothing**.
- **Multiple Financial Bases per enrollment.** If one subject enrollment can have more than one Financial Basis (e.g., different periods or versions — §15), the anchor collapses distinct bases into one identity.
- **The Q1/Q2 quantity divergence** — the anchor says nothing about quantity basis.

**Additional governance required.** Whether one subject enrollment can carry more than one entitlement identity; whether the anchor is the enrollment alone or the enrollment **combined** with a basis.

**Corpus support.** **Governs SCOPE, not IDENTITY.** This is the central distinction of this artifact:

> SD-013 / SD-014 / ADR-046 Inv-2 establish that an entitlement is **scoped to** a subject enrollment. Scoping is a **necessary** condition on which objects are eligible. It is **not** a **sufficient** statement of identity cardinality. Two entitlements could both be correctly scoped to one subject enrollment — and no source forbids this.

---

### 6.6 Anchor E — Period / Offering Identity

**What it would mean semantically.** One entitlement identity per period or per offering cycle.

**What scenarios it explains.**
- **SD-022 / SD-023** (carry-over) — implies a period boundary that entitlement crosses, which presupposes periods are semantically distinct.
- **INV-19 / ADR-047** — an offering's configuration is period-scoped.

**What scenarios it fails to explain.**
- **All of S1–S7 and ES-1**, which are **within** a single period.
- **The period definition itself.** `ADR-046 §13`: *"Period definition and mechanics are governed by GD-1 (**OPEN**)."* And `STUDY_DUES_BUSINESS_TRUTH.md:854`: *"Is GD-1 (billing cadence) resolved? | **Blocks outstanding, entitlement, carry-over**"*.
- **ADR-046 §17** — GD-1 *"Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."*

**Additional governance required.** GD-1. But see §20.5: GD-1 is an **implementation** gate stated in ADR-046 §17, and **no source establishes it as a governance prerequisite for GQ-PE-6**.

**Corpus support.** **None for within-period identity.** The period anchor addresses a **different granularity** from the one GQ-PE-6 operates at.

---

### 6.7 Anchor F — Composite Identity

**What it would mean semantically.** Identity is anchored by a **tuple** — for example (subject enrollment × Financial Basis), or (subject enrollment × Financial Basis × period), or (subject enrollment × Financial Basis × version).

**What scenarios it explains.**
- **S1–S7 and ES-1** — the (subject enrollment × Financial Basis) tuple is **constant** across the contribution sequence within one basis, so a second contribution names the same object. This is the tuple that makes the UPDATE formulation expressible.
- **S-12 / S-15** — the subject-enrollment component distributes across subjects.
- **SD-013 / SD-014** — preserves the governed scope as one component.
- **ADR-046 Inv-12** — one identity per tuple, so no second source of truth.

**What scenarios it fails to explain.**
- **ES-2 (basis versioning)** — if the version is a tuple component, V2 yields a **different** tuple and therefore a **different** identity, which is the NEW outcome by construction; if the version is not a component, the tuple is silent on whether V1-derived entitlement carries forward. **The corpus does not state whether version belongs in the tuple** (§15).
- **Whether the basis component is the basis or the basis-version** — unresolved.
- **The Q1/Q2 quantity divergence** — a tuple fixes identity, not quantity basis.
- **Consumption interaction (S6 / ES-1)** — unchanged by the tuple.

**Additional governance required.** Whether the tuple includes the version; whether it includes the period (and therefore GD-1); and the quantity basis.

**Corpus support.** **Partial and constructive.** The subject-enrollment component is governed (SD-013 / SD-014); the Financial Basis component is the locus of accumulation (C-3, MP-1). **No source composes them into a stated identity rule.**

---

### 6.8 Identity Anchor Determination

| Anchor | Corpus support | Discriminates across S1–S7 / ES-1? |
|---|---|---|
| **A** — Financial Basis | Partial, indirect | **Partially** — constant across S1–S7; silent on quantity basis and version |
| **B** — Contribution | None | Yes — but produces defective totals in S1/S4 |
| **C** — Creation event | Partial (C-7) | Yes — but the trigger is undefined and C-7 admits "or updates" |
| **D** — Enrollment / subject | **Governed scope only** | **No** — constant across the entire scenario set |
| **E** — Period / offering | None for within-period | **No** — different granularity |
| **F** — Composite | Partial, constructive | Yes for the (enrollment × basis) tuple; silent on version and quantity basis |

> ### **NO GOVERNED IDENTITY ANCHOR ESTABLISHED**

**The corpus establishes a governed entitlement SCOPE (per subject enrollment) and does not establish an entitlement IDENTITY ANCHOR.**

**No anchor is selected. No anchor is ranked. No anchor is recommended.**

---

## 7. UPDATE Semantics

### 7.1 The Five Candidate Meanings

"UPDATE existing entitlement" is not a single semantic. Five distinct meanings are separated. **None is selected.**

---

**U-A — Update Quantity**

*What it asserts.* The entitlement's **total quantity** is restated. If the object was created to carry N units, it is now stated to carry M.

*Why semantic clarification is required.* The corpus does not state whether a created entitlement **has** a total quantity as a mutable property. C-8 speaks only of *"the current number of unconsumed entitlement units"*. If quantity is not independently represented, U-A and U-B collapse into each other — and they are **not** the same semantic.

*Related open question.* Which total — Q1 (incremental) or Q2 (accumulated)? (See §11.3.)

---

**U-B — Update Balance**

*What it asserts.* The **unconsumed** figure (C-8) is adjusted. The entitlement's remaining-usable units change.

*Why semantic clarification is required.* **This is the highest-risk meaning in the entire GQ-PE-6 space** and is tested specifically below at §7.3.

---

**U-C — Extend Entitlement**

*What it asserts.* The entitlement's **capacity** is extended without restating its total. The object gains room; it does not gain a new stated size.

*Why semantic clarification is required.* Extension is **not defined** in the corpus. Whether "extend" is distinguishable from U-A **in outcome** is unstated. If it is not distinguishable, U-C is a representation variant rather than a distinct semantic — and the corpus does not say which.

---

**U-D — Merge Contribution into Existing Entitlement**

*What it asserts.* The subsequent contribution **loses independent identity** and is absorbed. The entitlement's identity is unchanged; the contribution's is dissolved.

*Why semantic clarification is required.* This is the only meaning that raises a **lineage** question: after merging, can entitlement still be attributed to a specific contribution? **Contribution Lineage is NOT GOVERNED** (§5.14). U-D therefore creates a lineage consequence that no source governs.

---

**U-E — Replace Calculated Representation**

*What it asserts.* The **representation of a calculation** is superseded — the restated figure overwrites the earlier figure as a representation. **This may be a representation statement, not a lifecycle statement.**

*Why semantic clarification is required.* U-E is the point at which UPDATE and REPLACE **overlap** (§9). If U-E is the meaning, the question is representational, and the corpus assigns representation to **Technical Design** — which would move the question out of the semantic layer. **The corpus does not state which it is.**

### 7.2 Comparison of the Five Meanings

| Meaning | Operates on | Preserves identity | Raises lineage question | Raises consumption risk |
|---|---|---|---|---|
| U-A Update quantity | Total quantity | Yes | No | Moderate |
| U-B Update balance | Unconsumed figure | Yes | No | **HIGH** |
| U-C Extend | Capacity | Yes | No | Low |
| U-D Merge | Contribution identity | Yes | **Yes** | No |
| U-E Replace representation | Representation of calculation | Yes | No | Moderate |

**No meaning is selected. No meaning is ranked.**

### 7.3 The Consumption Test for U-B

Tested per §10 of this artifact's instructions. **Semantic test only — not a new business rule.**

**Setup.** Entitlement created with 4 units. **2 units consumed** (SD-015, PRESENT/LATE). A subsequent contribution completes the basis.

| U-B sub-variant | Mechanism | Resulting balance | Does it restore consumed units? |
|---|---|---|---|
| U-B1 — Set balance to recalculated Q2 | Balance := 8 | **8** | **YES — the 2 consumed units reappear** |
| U-B2 — Increase balance by the delta (Q2 − Q3) | Balance := 2 + 4 = 6 | 6 | No |
| U-B3 — Increase balance by Q1 (incremental) | Balance := 2 + floor(750/218.75) = 2 + 3 = 5 | 5 | No |

**Finding.**

> **U-B1 can silently recreate already-consumed entitlement.**
>
> Under U-B1, two attendance events that SD-015 establishes as **decrements** are nullified by a later financial event. The student receives 8 usable units having consumed 2 of an entitlement created at 4.

**Classification:**

> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**This artifact does not prohibit U-B1.** No rule is invented. The finding is recorded so that a later Project Owner decision can address it explicitly. Whether the effect is *permitted*, *prohibited*, or *governed by a compensating rule* is a governance question, not a semantic one — and **GQ-PE-6 does not currently answer it**.

**Note the scope of the risk.** It arises from the **combination** of (i) a balance-targeted update, and (ii) an accumulated recalculation basis. Removing either removes the risk. **The corpus does not currently specify either.**

### 7.4 Why Semantic Clarification Is Required for All Five

| Reason | Applies to |
|---|---|
| The term is not defined by any source | U-A · U-B · U-C · U-D · U-E |
| Two meanings can produce identical arithmetic and different semantics | U-A ↔ U-B (under ES-1 rows 1–2 of the preparation) |
| One meaning (U-E) may be representation rather than lifecycle, which would reclassify it to Technical Design | U-E |
| One meaning (U-D) creates an ungoverned lineage consequence | U-D |
| One meaning (U-B1) can nullify consumption | U-B1 |

**UPDATE is not selected.**

---

## 8. NEW Entitlement Semantics

### 8.1 The Five Candidate Meanings

**None of these is assumed equivalent to any other.** **None is selected.**

---

**N-A — New Entitlement Allocation**

*What it asserts.* A subsequent qualifying contribution creates a new **allocation** of entitlement — a layering of additional entitlement onto an existing holding, where the holding is a container.

*Unresolved.* Is the container a governed semantic object or an aggregation convenience? The corpus does not define an entitlement container. **NOT GOVERNED.**

---

**N-B — New Entitlement Unit(s)**

*What it asserts.* The subsequent contribution produces additional **units**. The focus is on the units, not on a new object.

*Unresolved.* If the result is *units*, the question becomes **which object holds them** — which is Anchor A (§6.2) vs Anchor B (§6.3), i.e. the identity question itself. **N-B may not be a distinct semantic at all**; it may be a quantity statement with the identity question deferred. The corpus does not say.

---

**N-C — New Contribution-Linked Entitlement**

*What it asserts.* The new entitlement is **linked to the contribution** that produced it. Lineage is an inherent property.

*Unresolved.* **Contribution Lineage is NOT GOVERNED** (§5.14). N-C asserts a lineage property that no source establishes. Whether linkage is *required*, *permitted*, or *out of scope* is **NOT GOVERNED**.

---

**N-D — New Lifecycle Instance**

*What it asserts.* A **separate lifecycle instance** — its own creation, consumption, carry-over, and transfer trajectory — co-existing with the earlier one.

*Unresolved.* **ADR-046 §12** assigns Enrollment ownership of *"Lesson Entitlement lifecycle"*, but does not state how many lifecycles may exist within one scope. Carry-over (**SD-022** — `RATIFICATION NEEDED`) and transfer (**SD-031 / SD-033** — `RATIFICATION NEEDED`) are defined for *"the remaining entitlement"* / *"as-is"* — singular phrasing. **NOT GOVERNED for multiple instances.**

---

**N-E — Separate Historical Entitlement Record**

*What it asserts.* A separate **record** is retained for historical purposes — a **representation** statement.

*Unresolved.* If N-E is the meaning, the question is representational and the corpus assigns representation to **Technical Design** (ADR-046 §16: *"Database schema | NOT YET — Implementation design"*). **If N-E is the meaning, GQ-PE-6 is not a semantic question at all** — it is a design question. **The corpus does not state which it is.** This is the mirror image of U-E (§7.1).

### 8.2 Comparison

| Meaning | Layer | Identity implication | Defined in corpus? |
|---|---|---|---|
| N-A New allocation | Semantic (holding) | Multiplies objects in a container | **No** — no container concept |
| N-B New unit(s) | Quantity | Defers the identity question | **No** |
| N-C Contribution-linked | Semantic + lineage | Contribution-granular identity | **No** — lineage NOT GOVERNED |
| N-D New lifecycle instance | Lifecycle | Multiple parallel lifecycles | **No** — carry-over/transfer are singular |
| N-E Separate record | **Representation** | None — it is a storage statement | **No** — representation is Technical Design |

**No meaning is selected. No meaning is ranked.**

### 8.3 Unresolved Questions Under NEW

| # | Question | Status |
|---|---|---|
| 1 | Is the new entitlement's quantity **incremental** (Q1) or **accumulated** (Q2)? | **OPEN — NOT GOVERNED** |
| 2 | Does the new object replace the prior, sit alongside it, or layer onto it? | **OPEN — NOT GOVERNED** |
| 3 | How is a **current balance** obtained across multiple objects? | **OPEN — NOT GOVERNED** |
| 4 | Which object does a **consumption** decrement? | **OPEN — NOT GOVERNED** |
| 5 | How do **carry-over** and **transfer** apply to a multi-object holding? | **OPEN — NOT GOVERNED** |
| 6 | Is **lineage** mandatory, optional, or ephemeral? | **NOT GOVERNED** (§5.14) |
| 7 | Is N-E a semantic or a representational claim? | **OPEN — NOT GOVERNED** |

**NEW is not selected.**

---

## 9. REPLACE Semantics

### 9.1 The REPLACE Formulation

The source corpus contains REPLACE as a **third** formulation. From `I-004_PARTIAL_..._GOVERNANCE.md` §10 GQ-PE-6:

> - Do the original 4 units remain + 4 new units are added (**UPDATE**)?
> - **Or is the original 4 units replaced by 8 units (REPLACE)?**
> - Or is a NEW 8-unit entitlement created alongside the 4-unit one?

**Note the structural fact:** REPLACE is presented in the source as a **question about existing units** (*"the original 4 units"*), not as a question about an object. The source's own grammar targets the **units**, not the **identity**.

### 9.2 Independent Analysis

**Q1 — Is REPLACE actually a third semantic model?**

| Test | Result |
|---|---|
| Does REPLACE assert a distinct **identity** outcome vs UPDATE? | **Not on its face.** REPLACE replaces *units*; the entitlement object may persist unchanged. If the object persists, REPLACE is a **quantity/state** operation on a stable identity — which is within UPDATE's semantic range (U-A or U-E). |
| Does REPLACE assert a distinct identity outcome vs NEW? | **No.** REPLACE has no *"alongside"* semantics; it is a single-object formulation. |
| Could REPLACE be its own model? | **Possibly** — if *"replace"* means the prior **state is discarded** rather than superseded, that is a distinct semantic (a **revision** rather than an **increment**). The corpus does not say which. |

> **Finding:** REPLACE **may** be a variant of UPDATE targeting units or representation, **or** it may be a distinct revision semantic. **The corpus does not distinguish these.**

**Q2 — Is REPLACE merely a technical representation of UPDATE?**

| Test | Result |
|---|---|
| Does the corpus assign representation questions to Technical Design? | **Yes** — ADR-046 §16 lists *"Database schema"* as `NOT YET — Implementation design`; the Dependency Map assigns storage/representation DOWNSTREAM. |
| Does the corpus state that REPLACE is a representation? | **No.** |
| Therefore? | **UNRESOLVED.** If REPLACE is a representation statement, it is Technical Design and not a semantic model. If it is a lifecycle statement, it is a semantic model. **The corpus does not classify it.** |

**Q3 — Can REPLACE alter historical consumption?**

| Test | Result |
|---|---|
| If REPLACE sets the total to 8 after 2 of 4 units were consumed, what is the balance? | Depends entirely on whether the **consumed quantity** is carried forward or discarded. |
| Carry forward → balance 6. Discard → balance 8 → **consumed units restored**. | **The corpus does not state which.** |
| Classification | **SEMANTIC RISK — same class as U-B1 (§7.3)** |

**Q4 — Can REPLACE cause semantic loss of entitlement history?**

| Test | Result |
|---|---|
| Does REPLACE preserve the fact that an earlier 4-unit entitlement existed? | **Not stated.** *"Replaced by"* may or may not preserve the superseded state. |
| Does any source require that state to be preserved? | **No.** Contribution Lineage is **NOT GOVERNED** (§5.14); no source requires entitlement history. |
| Therefore? | **UNRESOLVED.** REPLACE *may* cause semantic loss. **No source prohibits it, and none requires preservation.** |

### 9.3 Determination

> ### **REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE.**

The corpus raises REPLACE as a candidate formulation, does not define what "replace" operates on, does not classify it as semantic or representational, and does not state its effect on consumption or on entitlement history.

**REPLACE is not selected. REPLACE is not classified as either a distinct model or an UPDATE variant.** That classification is itself part of the open GQ-PE-6 decision space.

---

## 10. Consumption Invariant

### 10.1 The Test — Established as a Semantic Test, Not a New Business Decision

Per instruction, this is established as a **semantic test applicable to any candidate model**, **not** as a new ratified rule.

> ### **The Consumption Test**
>
> Any candidate GQ-PE-6 model must not **silently recreate** already-consumed entitlement.
>
> **Procedure:**
> 1. Initial contribution → entitlement created
> 2. Some entitlement consumed
> 3. Later contribution arrives
>
> **Question:** Can the candidate model increase the entitlement in a way that **restores consumed units**?
>
> **If yes:** flag as **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**.
>
> **Do not prohibit it by inventing a new rule.**

### 10.2 Why This Is a Test and Not a Rule

The corpus does **not** state that consumed units may never be restored. What the corpus establishes is:

| Established | Source |
|---|---|
| PRESENT/LATE **decrements** entitlement | SD-015 (Business Truth CONFIRMED / **RATIFICATION NEEDED**) |
| EXCUSED **preserves** entitlement | SD-016 (Business Truth CONFIRMED / **RATIFICATION NEEDED**) |
| Entitlement Balance is *"the current number of **unconsumed** entitlement units"* | C-8 (definition) |
| Balance is *"a lifecycle STATE, not a creation condition"* | C-8 |
| Duplicate attendance must not cause duplicate consumption | ADR-046 §15 Inv-8 |

**None of these prohibits restoration.** They establish that consumption *decrements* — not that a decrement is *irreversible*.

**Therefore the test detects a risk without resolving it.** Declaring restoration prohibited would be **creating a new rule**, which is outside this artifact's authority.

### 10.3 Applying the Test

| Candidate semantic | Can it restore consumed units? | Classification |
|---|---|---|
| **U-A** — Update quantity | Only if combined with an accumulated recalc that is then mapped to balance. By itself: **no**. | Low risk under U-A alone |
| **U-B1** — Set balance to recalculated Q2 | **YES** — directly | **SEMANTIC RISK** |
| **U-B2 / U-B3** — Increase balance by delta / incremental | **NO** | Passes |
| **U-C** — Extend capacity | **NO** — extends room; does not restate remaining | Passes |
| **U-D** — Merge contribution | **NO** | Passes |
| **U-E** — Replace representation | Depends on whether the superseded representation is discarded | **REQUIRES CLARIFICATION** |
| **N-A / N-B / N-C / N-D** | **NO** for the prior object — a new object is additive, and the prior object's consumption is untouched | **Passes for the prior object.** But raises the aggregation question (§8.3 item 3): if balance is aggregated as a sum, the prior object's consumed units are not restored. |
| **N-E** — Separate historical record | **NO** — representational | Passes |
| **REPLACE** | **YES if consumed quantity is discarded** (§9.2 Q3) | **SEMANTIC RISK** |

### 10.4 The Sharpest Form of the Test

The test is sharpest when a model produces **the same balance by two different mechanisms**:

| Mechanism | Balance after 4 created, 2 consumed, basis completed | Restores? |
|---|---|---|
| Set balance to 8 | 8 | **YES** |
| Increase balance by the delta (4) | 6 | No |
| Create a second 4-unit entitlement | 6 | No |

**Two of these three produce 6. One produces 8.** The 8 is reachable only by treating the balance as a **derived figure recomputed from the financial aggregate** — i.e., by letting the financial side determine the entitlement state. That is precisely the collapse that **C-3's scope limit** (*"not an entitlement determination"*) and the **mandatory separations** exist to prevent.

**This is recorded as a semantic observation, not as a ratified prohibition.**

### 10.5 Invariant Status

> **The Consumption Test is a SEMANTIC TEST.**
>
> **It is NOT a new business decision.**
>
> **No model is prohibited by it.**
>
> **No rule is created by it.**

---

## 11. Scenario Analysis

### 11.1 Method

Each scenario is decomposed across **ten dimensions**:

`FC` Financial Contribution · `AC` Accumulated Contribution · `CALC` Calculation · `SUF` Sufficiency · `EC` Entitlement Creation · `EI` Entitlement Identity · `EQ` Entitlement Quantity · `EB` Entitlement Balance · `CH` Consumption History · `USB` Usability

**Marking:** **GOVERNED** = determined by ratified governance · **OPEN — NOT GOVERNED** = the source does not determine a result.

**Illustrative values** (MAS-specific, per **INV-19**): Basis Amount **1750 DA**, Unit Quantity **8**, Unit Value **1750 / 8 = 218.75 DA**. Proportional calculation assumed institutionally enabled (PC-DEC-1 = C).

**Note on the FC/AC/CALC/SUF columns.** These are **financial and computational**, and they are governed. The identity question lives entirely in **EI**, and the columns to its right inherit its open status. **This is the structural finding of the matrix** (restated at §11.12).

---

### 11.2 S1 — 1750 basis / 8 units · P1 = 1000 · P2 = 750

| Dimension | Result | Status |
|---|---|---|
| **FC** | 1000 · 750 | GOVERNED — Finance fact (C-1, INV-2) |
| **AC** | 1000 → **1750** | GOVERNED — MP-1 / C-3 |
| **CALC** | 4 units, 125 remainder → 8 units, 0 remainder | GOVERNED — PC-DEC-3 |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED — Family 1 |
| **EC** | Authorized under GQ-PE-1; the transition exists for both contributions | GOVERNED as to *permission*; **OPEN — NOT GOVERNED** as to *what the second transition produces* |
| **EI** | **Is the object at step 2 the same object as at step 1?** | **OPEN — NOT GOVERNED** |
| **EQ** | 4 → ? (8 accumulated, or 8 by increment of 3, or 4 + 3) | **OPEN — NOT GOVERNED** |
| **EB** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | No consumption | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note.** S1 is the source's own illustration. Both steps are SUFFICIENT, so Family 1 does not discriminate. Calculation is governed at each step. **Everything from EI rightward is undetermined.**

---

### 11.3 S2 — P1 = 218.75 · P2 = 218.75

| Dimension | Result | Status |
|---|---|---|
| **FC** | 218.75 · 218.75 | GOVERNED |
| **AC** | 218.75 → **437.50** | GOVERNED — MP-1 / C-3 |
| **CALC** | 1 unit, 0 remainder → 2 units, 0 remainder | GOVERNED — PC-DEC-3 |
| **SUF** | SUFFICIENT (exactly at Unit Value) → SUFFICIENT | GOVERNED — Family 1 |
| **EC** | Two qualifying contributions | GOVERNED as to permission |
| **EI** | **One object of 2, or two objects of 1?** | **OPEN — NOT GOVERNED** |
| **EQ** | 1 → ? (2, or 1 + 1) | **OPEN — NOT GOVERNED** |
| **EB** | 1 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — the granularity probe.** In S2, **every** quantity is an exact multiple of Unit Value: each payment is exactly one unit, and both readings (accumulated and incremental) give an identical total of 2. **S2 therefore isolates identity from quantity.** Whatever the total, the question is purely whether the count of **objects** is 1 or 2. *This is the cleanest single test of the identity question in the entire scenario set.*

---

### 11.4 S3 — P1 = 1000 · 4 units created · P2 = 218.75

| Dimension | Result | Status |
|---|---|---|
| **FC** | 1000 · 218.75 | GOVERNED |
| **AC** | 1000 → **1218.75** | GOVERNED |
| **CALC** | 4 units, 125 remainder → `floor(1218.75/218.75)` = **5 units, 125 remainder** | GOVERNED — PC-DEC-3 |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 4 units; second contribution qualifies | GOVERNED as to permission |
| **EI** | **Same object or second object?** | **OPEN — NOT GOVERNED** |
| **EQ** | 4 → ? | **OPEN — NOT GOVERNED** |
| **EB** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — the Q1/Q2 divergence appears here.** Accumulated calculation gives **5**; incremental calculation gives `4 + floor(218.75/218.75)` = **4 + 1 = 5**. **They agree in S3.** Remainder after P1 was 125; P2 contributes a full unit at 218.75; no remainder crossing occurs. **S3 discriminates identity only.**

---

### 11.5 S4 — P1 = 1000 · 4 units created · P2 = 750

| Dimension | Result | Status |
|---|---|---|
| **FC** | 1000 · 750 | GOVERNED |
| **AC** | 1000 → **1750** | GOVERNED |
| **CALC** | 4 units, 125 remainder → **8 units, 0 remainder** | GOVERNED |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 4 units; second contribution qualifies | GOVERNED as to permission |
| **EI** | **Same object, or a second object alongside?** | **OPEN — NOT GOVERNED** |
| **EQ** | 4 → ? | **OPEN — NOT GOVERNED** |
| **EB** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — the divergence, quantified.** Accumulated calculation gives **8**. Incremental calculation gives `4 + floor(750/218.75)` = 4 + 3 = **7**. The difference is the remainder crossing: P1's remainder (125) plus P2's remainder (750 − 656.25 = 93.75) sums to **218.75** — exactly one Unit Value. **S4 is the canonical case where the accumulated and incremental readings diverge by exactly one unit.**

**Consequence:** choosing an identity anchor (Anchor A vs Anchor B) does **not** resolve quantity. Choosing a quantity basis does **not** resolve identity. **They are orthogonal.** This is developed at §12.

---

### 11.6 S5 — P1 = 1750 · 8 units created · P2 = 218.75

| Dimension | Result | Status |
|---|---|---|
| **FC** | 1750 (full basis) · 218.75 | GOVERNED |
| **AC** | 1750 → **1968.75** | GOVERNED |
| **CALC** | 8 units, 0 remainder → **9 units, 0 remainder** | GOVERNED — PC-DEC-3 |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 8 units; second contribution qualifies | GOVERNED as to permission |
| **EI** | **Same object, second object, or capped?** | **OPEN — NOT GOVERNED** |
| **EQ** | 8 → ? (9, or 8 + 1, or 8) | **OPEN — NOT GOVERNED** |
| **EB** | 8 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — the over-basis intersection.** AC (1968.75) exceeds Basis Amount (1750). Calculation mechanically yields **9 units against a configured Unit Quantity of 8**. Three observations, none resolved:

1. The **cap / overpayment** question is `OPEN — NOT GOVERNED` (Business Semantics §9.3: *"Overpayment | S-7 | PARTIALLY — Model A produces SUFFICIENT; overpayment behavior not governed"*).
2. **No source establishes a dependency** between GQ-PE-6 and cap/overpayment (§20.4).
3. `I-004_GQ_PE1_DECISION_RECORD.md` §7.4 lists *"Cap or overpayment behaviour"* among what GQ-PE-1 does not decide.

**S5 is therefore an intersection point, not a dependency.** A later GQ-PE-6 decision may be **scoped** to at-or-below-basis contributions — a boundary statement, **not made here**.

---

### 11.7 S6 — P1 = 1000 · 4 units created · some units consumed · P2 = 500

**This is the consumption-interaction scenario with an *incomplete* basis.** Basis 1750; AC = 1000 + 500 = **1500 < 1750**. The basis is **not** completed.

| Dimension | Result | Status |
|---|---|---|
| **FC** | 1000 · 500 | GOVERNED |
| **AC** | 1000 → **1500** | GOVERNED — MP-1 / C-3 |
| **CALC** | 4 units, 125 remainder → `floor(1500/218.75)` = **6 units, 187.50 remainder** | GOVERNED — PC-DEC-3 |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED — Family 1 |
| **EC** | Existing 4 units (partly consumed); second contribution qualifies | GOVERNED as to permission |
| **EI** | **Same object or second object? AND does the answer differ because consumption has occurred?** | **OPEN — NOT GOVERNED** |
| **EQ** | 4 → ? (6, or 4 + 2) | **OPEN — NOT GOVERNED** |
| **EB** | 4 − consumed → ? | **OPEN — NOT GOVERNED** |
| **CH** | **Some units consumed — this is the first scenario with a non-vacuous consumption history.** Whether that history is preserved, superseded, or unaffected is **not stated**. | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — a significant structural finding.**

> **In S6 the accumulated and incremental readings COINCIDE.**
>
> - Accumulated: `floor(1500 / 218.75)` = **6**
> - Incremental: `4 + floor(500 / 218.75)` = 4 + 2 = **6**
>
> **They agree because the remainders do not cross a unit boundary.** P1's remainder (125) plus P2's remainder (500 − 437.50 = 62.50) = **187.50**, which is **less than** Unit Value (218.75).

**General principle (recorded as an observation, not a rule):**

> The accumated-vs-incremental distinction manifests **only when accumulated remainders cross a unit boundary.**
>
> `floor(a/b) + floor(c/b) = floor((a+c)/b)` **iff** the remainders `(a mod b) + (c mod b) < b`.
>
> When remainders do **not** cross, the two readings are **numerically identical** and the choice between them is **semantically inert**. When they **do** cross, the readings diverge by one unit per crossing.

**This is the precise answer to the exposed question *"What happens when accumulated contribution crosses another unit boundary?"*** — the crossing **is** the event that creates the divergence. **The corpus does not govern the crossing.**

**S6's second distinctive feature:** it separates **identity** from **consumption interaction**. The identity question (same object or second object?) and the consumption question (is the history preserved?) are **independent** — a model could answer either way on each.

---

### 11.8 S7 — Multiple payments before consumption

Illustratively: P1 = 500 · P2 = 500 · P3 = 750. (Generalizes the business semantics doc's S-10 and S-11.)

| Dimension | Result | Status |
|---|---|---|
| **FC** | 500 · 500 · 750 | GOVERNED |
| **AC** | 500 → 1000 → **1750** | GOVERNED — MP-1 / C-3 |
| **CALC** | 2 units, 62.50 rem. → 4 units, 125 rem. → **8 units, 0 rem.** | GOVERNED — PC-DEC-3 |
| **SUF** | NOT SUFFICIENT (500 < 218.75 is false — 500 >= 218.75 is TRUE, so SUFFICIENT) → SUFFICIENT → SUFFICIENT | GOVERNED — Family 1. *Note: at P1, AC = 500 >= 218.75 → SUFFICIENT.* |
| **EC** | Multiple qualifying contributions | GOVERNED as to permission |
| **EI** | **How many objects exist after three qualifying contributions — one, two, or three?** | **OPEN — NOT GOVERNED** |
| **EQ** | 2 → 4 → ? | **OPEN — NOT GOVERNED** |
| **EB** | 2 → 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Semantic note — the intermediate-state problem.** S7 exposes a question that no other scenario does:

> **What becomes of an entitlement created at an intermediate step?**

At step 2, AC = 1000 → 4 units → **SUFFICIENT** → an entitlement of 4 was (under GQ-PE-1) authorized. At step 3, AC = 1750 → 8 units. Under a single-identity model (Anchor A / F), the step-2 state is **transient** and is superseded. Under a per-contribution model (Anchor B), a **4-unit entitlement persists** alongside whatever step 3 produces, yielding a holding of at least 4 + 3 = 7 (incremental) or 4 + 8 = 12 (accumulated).

**The corpus does not address intermediate states.** The question is exposed at §19 (Q-17) and **not resolved**.

---

### 11.9 ES-1 — Consumption occurs between contributions

**Definition (task-specified).** Consumption occurs **between** contributions — the general pattern of which S6 is one concrete instance.

| Dimension | Result | Status |
|---|---|---|
| **FC** | Two contributions, separated by attendance events | GOVERNED |
| **AC** | Grows across the sequence | GOVERNED — MP-1 / C-3 |
| **CALC** | Governed per the applicable calculation basis | GOVERNED as to the computation; the **basis** choice (Q1/Q2) is **not** governed |
| **SUF** | SUFFICIENT at each evaluation | GOVERNED — Family 1 |
| **EC** | — | GOVERNED as to permission |
| **EI** | **Does the arrival of a later contribution change the identity of an object that is already partly consumed?** | **OPEN — NOT GOVERNED** |
| **EQ** | — | **OPEN — NOT GOVERNED** |
| **EB** | — | **OPEN — NOT GOVERNED** |
| **CH** | **Is the consumption history preserved across the later contribution? Is it affected by it?** | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Relation to S6.** S6 is ES-1 with a **specific** configuration (P1 = 1000, 4 created, some consumed, P2 = 500, incomplete basis). ES-1 is the **general** pattern. They are recorded separately because S6's arithmetic yields the coincidence finding (§11.7) while ES-1 states the general question.

**Semantic note — the consumption-history dimension becomes load-bearing here.** This is where the **Consumption Test** (§10) applies with full force. The substantive question is **not** whether identity persists — it is whether the later contribution's effect **reaches back** into state that consumption has already changed.

---

### 11.10 ES-2 — Subsequent contribution applies to a different Financial Basis version

| Dimension | Result | Status |
|---|---|---|
| **FC** | Payment 2 recorded and allocated | GOVERNED |
| **AC** | **Whether accumulation spans a version boundary is not stated.** MP-1 accumulates payments allocated *"to the same Financial Basis"*; whether V1 and V2 are "the same Financial Basis" is unaddressed. | **OPEN — NOT GOVERNED** |
| **CALC** | Governed **per version**: F1-Q5 establishes *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution."* | **GOVERNED** for evaluation; **OPEN — NOT GOVERNED** for aggregation across versions |
| **SUF** | Each contribution SUFFICIENT against **its own** version's Unit Value (F1-Q5) | **GOVERNED** |
| **EC** | — | GOVERNED as to permission |
| **EI** | **Does the V1-derived entitlement have the same identity as anything the V2 contribution produces?** | **OPEN — NOT GOVERNED** |
| **EQ** | — | **OPEN — NOT GOVERNED** |
| **EB** | — | **OPEN — NOT GOVERNED** |
| **CH** | — | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

**This scenario is developed fully at §15.**

---

### 11.11 Scenario Summary

| Scenario | FC | AC | CALC | SUF | EC | **EI** | EQ | EB | CH | USB |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S2** 218.75 → 218.75 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S3** 1000 → 218.75 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S4** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S5** 1750 → 218.75 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S6** 1000 → consume → 500 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |
| **S7** multiple payments | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **ES-1** consumption between | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |
| **ES-2** different basis version | GOV | **OPEN** | GOV (per version) / **OPEN** (aggregation) | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |

**Scenarios analyzed: 9.**

### 11.12 The Structural Finding

> ### The **entitlement identity** column is `OPEN — NOT GOVERNED` in **every** scenario — all nine, without exception.
>
> The columns to its left are governed. The columns to its right inherit its open status.
>
> **GQ-PE-6 is exactly the boundary between the governed financial/computational columns and the ungoverned entitlement-identity columns.**
>
> The scenarios do not merely *contain* the question. **They cannot be completed without it.**

---

## 12. Identity vs Quantity

### 12.1 Are They Logically Distinct?

> ### **YES.**

They are distinct on **three independent grounds**.

**Ground 1 — Cardinality.** Identity answers *"how many objects?"*; quantity answers *"how many units?"* The two questions have independent answers. §11.3 (S2) demonstrates this directly: in S2 the quantity is unambiguously **2** under both readings, while the object count is undetermined — 1 or 2. **A scenario can fix quantity and leave identity open.**

**Ground 2 — Independence of the anchoring choices.** §11.5 (S4) demonstrates the reverse: the quantity is undetermined (7 or 8), while identity under Anchor B is trivially determined (two objects). **A scenario can fix identity and leave quantity open.**

**Ground 3 — The corpus treats them in separate concepts.** C-5 (Calculated Entitlement Quantity) and C-8 (Entitlement Balance) are distinct concepts with a **mandatory separation** (C-5 ≠ C-7; C-8 ≠ creation condition). No corpus concept is *"entitlement identity"*, so identity was never collapsed into quantity in the first place.

### 12.2 The Two Assumptions Explicitly Not Made

> ### **Assumption 1 — NOT made.**
>
> **"Same entitlement" does NOT necessarily mean "same quantity record."**
>
> An entitlement may retain identity while its quantity is expressed through multiple contributions, or while its quantity is restated. Identity is about **objecthood**; quantity is about **magnitude**. Conflating them would beg the GQ-PE-6 question by assuming that a persisting object must have a single restated quantity.

> ### **Assumption 2 — NOT made.**
>
> **"New entitlement" does NOT necessarily mean "new lesson only."**
>
> A new entitlement may be a new **object** carrying an incremental quantity, or an object carrying a restated quantity, or a representational record carrying no new lessons at all (N-E, §8.1). **None of these is equivalent to "new lessons."**

### 12.3 The Orthogonality

```
                    ENTITLEMENT IDENTITY
                    (how many objects?)
                            │
        ┌───────────────────┴───────────────────┐
        │                                       │
   Anchor A / D / F                        Anchor B / C
   (basis / enrollment)                   (contribution / event)
        │                                       │
   one object                              N objects
        │                                       │
        └───────────────────┬───────────────────┘
                            │
                    ENTITLEMENT QUANTITY
                    (which basis: Q1 or Q2?)
                            │
        ┌───────────────────┴───────────────────┐
        │                                       │
      Q1 incremental                          Q2 accumulated
      (delta only)                            (whole AC)
        │                                       │
      S4 → 4 + 3 = 7                          S4 → 8
```

**Two independent axes. Four combinations. The corpus fixes neither axis.**

| | Q1 incremental | Q2 accumulated |
|---|---|---|
| **One object** (A/D/F) | object of 7 in S4 | object of 8 in S4 |
| **N objects** (B/C) | 4 + 3 = 7 in S4 | 4 + 8 = 12 in S4 |

**No combination is selected. No combination is ranked.**

### 12.4 Why This Section Is Conceptual Clarification Only

§12 establishes **only** that identity and quantity are logically distinct and that the corpus fixes neither. It does **not** state that a persisting object must carry a restated quantity, nor that a new object must carry an incremental one. **Those would be selections, and none is made.**

---

## 13. Identity vs Balance

### 13.1 The Distinction

| | Entitlement **Quantity** | Entitlement **Balance** |
|---|---|---|
| Definition | Units the entitlement was created to carry (derived; §5.9) | **C-8:** *"the current number of unconsumed entitlement units on a LessonEntitlement record"* |
| Nature | Magnitude of the created object | **Lifecycle STATE** (stated in C-8) |
| Changed by | Entitlement Creation (C-7) | **Consumption** (SD-015) — C-8's cadence is *"After Creation; updated by consumption"* |
| Affected by financial events? | Yes, indirectly (via Calculation and Creation) | **Not stated to be.** Consumption is the only stated mutator in C-8. |
| Governed? | Partially — creation is governed, quantity basis is not | Definition governed; **representation OPEN (GQ-PE-8)** |

### 13.2 Can an Entitlement Retain Stable Identity While Its Balance Changes Through Consumption?

> ### **YES — on the plain reading of the corpus.**

**Three grounds:**

1. **C-8 explicitly separates the balance from the creation condition.** *"This is a lifecycle STATE, **not a creation condition**."* A state that is not a creation condition can vary without touching creation — and therefore without touching the identity that creation establishes.

2. **C-8's stated cadence is *"updated by consumption."*** The concept is **designed** to change after creation. A concept designed to change post-creation is, by construction, one whose identity is not the quantity that changes.

3. **The mandatory separation Entitlement Creation ≠ Usability** presumes the object survives from creation to usability across an interval during which consumption may occur. If balance change destroyed identity, the separation would be inoperative.

**Therefore:**

> **Entitlement identity and entitlement balance are distinct, and a stable identity can carry a changing balance.**

### 13.3 What This Establishes — and What It Does Not

**Establishes:**

| # | Finding |
|---|---|
| 1 | Identity ≠ Balance |
| 2 | Balance is a lifecycle state, explicitly not a creation condition (C-8) |
| 3 | Balance changes through consumption under governed semantics (SD-015, SD-016, ADR-046 Inv-3/4/8) |
| 4 | A stable identity can therefore persist across balance changes |

**Does NOT establish:**

| # | Not established |
|---|---|
| 1 | Whether a **subsequent contribution** changes the **quantity** | 
| 2 | Whether a subsequent contribution changes the **balance** |
| 3 | Whether a subsequent contribution **creates another entitlement** |
| 4 | Whether the balance is a single number or per-payment tracked (GQ-PE-8) |

> **This section does not decide whether subsequent contribution changes quantity, balance, or creates another entitlement.** Those remain `OPEN — NOT GOVERNED`.

### 13.4 The Consequence for the Consumption Test

§13 supplies the conceptual basis **for** the Consumption Test (§10) without deciding its outcome:

- Because balance is a **state** and identity is **not** the state, a model may legitimately change one while preserving the other.
- But because balance is **"unconsumed units"**, changing it in a way that **increases** the unconsumed count can only happen by either (a) creating units, or (b) **un-consuming** units.
- **Option (b) is the risk the Consumption Test detects.** It is not prohibited — but it is a semantic consequence a decision must confront **explicitly**, not silently.

**No decision on this is made here.**

---

## 14. Contribution Lineage

### 14.1 Is Contribution Lineage Governed?

| Layer | Status | Evidence |
|---|---|---|
| **Financial allocation lineage** | **GOVERNED** | **C-2** — *"Finance's determination of which Financial Basis a payment (or portion thereof) is allocated to. Allocation is Finance's monetary truth."* **SD-026-D-3 = D** (ALLOCATION-DRIVEN). **INV-11.** |
| **Contribution-level traceability within a basis** | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | §5.2 — C-1 identifies a contribution as *an amount recorded as paid*; no cardinality or lineage rule |
| **Entitlement-level contribution lineage** | **NOT GOVERNED** | No source definition exists |

### 14.2 The Corpus Verification

A corpus-wide search across `governance/` and `backend/governance/` for *"contribution lineage"*, *"entitlement lineage"*, and *"lineage"* returns **no source definition**.

The **only** occurrences are in `I-004_GQ_PE6_DECISION_PREPARATION.md` — this clarification's own predecessor — where lineage appears exclusively as an **open question** (its §8.7 item 4, §9.4 item 7, §13.1.3 item 4, §13.2.3 item 7, §19.4). **An open question is not a governed concept.**

> ### **Contribution Lineage is NOT GOVERNED at the entitlement level.**

### 14.3 The Transfer That Is Explicitly Not Made

Per instruction:

> **If the sources only establish financial allocation lineage, do not transfer that requirement automatically to entitlement.**

**This artifact does not make that transfer.** The reasoning for the refusal:

| # | Reason |
|---|---|
| 1 | **C-3's scope limit forbids the transfer mechanism.** Accumulated Contribution is *"a financial FACT, **not an entitlement determination**"*. If financial facts cannot determine entitlement, financial lineage cannot determine entitlement lineage. |
| 2 | **The mandatory separations forbid it.** C-1 ≠ C-4 exists so that *"Finance would [not] own entitlement calculation"*. Deriving an entitlement property from a financial property crosses the same boundary. |
| 3 | **Cardinality does not transfer.** Financial allocation lineage is **many payments → one Financial Basis**. Entitlement lineage would be **which entitlement came from which payment** — a different relation, requiring an object cardinality that is itself unestablished (§6.8). |
| 4 | **No source asserts it.** Absence of evidence is recorded as absence, not filled by inference. |

**No new lineage requirement is created by this artifact.**

### 14.4 Why Lineage Matters to GQ-PE-6 Without Being Its Prerequisite

Lineage is not a **prerequisite** for GQ-PE-6 — no source establishes that ordering. It is a **consequence axis**: the identity anchor a decision adopts will **determine whether lineage is even expressible**.

| Identity anchor | Is contribution lineage expressible? |
|---|---|
| **A** — Financial Basis | **Only if** the model adds an explicit lineage rule. The anchor itself does not produce one. |
| **B** — Contribution | **By construction** — each entitlement is its own contribution's, so lineage is inherent. |
| **C** — Creation event | **If** the event is one-per-contribution. Not otherwise. |
| **D** — Enrollment / subject | **No.** The anchor is coarser than the contribution. |
| **E** — Period / offering | **No.** Same reason. |
| **F** — Composite | **No**, unless the tuple includes the contribution — which no source proposes. |

**Recorded as a consequence axis, not as a dependency. No ordering is established.**

### 14.5 Finding

> ### **Contribution Lineage (entitlement level): NOT GOVERNED.**
>
> **Partially governed?** **No** — the only governed lineage is **financial**, and it is governed as **allocation**, not as **entitlement lineage**.
>
> **Already governed?** **No.**
>
> **A new lineage requirement is NOT created by this artifact.**

---

## 15. Financial Basis Versioning

### 15.1 The ES-2 Configuration

```
Financial Basis version V1
    → existing entitlement created

Financial Basis version V2
    → subsequent contribution arrives
```

**Illustrative values** (from `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9):

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---|---|---|---|---|
| V1 | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | **218.75 DA** |
| V2 | 2027-01-01 → | 2000 DA | 8 | **250 DA** |

### 15.2 What the Sources DO Establish

**This is the significant finding of this section.** F1-Q5 establishes a **governed semantic requirement**:

> **F1-Q5 Result (verbatim):**
>
> *"**Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.** This is a semantic requirement of **G-DEC-5**, not a new governance concept."*

And, verbatim from the same analysis:

> *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. **Contributions must remain interpreted against their applicable Financial Basis version.** Using V2's Unit Value (250 DA) to evaluate a contribution governed by V1 (1000 DA) would silently change the qualification result."*

And on allocation's limits:

> *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."*

**Classification of the established requirement:**

| Established | Source | Status |
|---|---|---|
| Configuration is effective-dated and versioned | **G-DEC-5** | **RATIFIED** |
| Each contribution is evaluated against **its own** applicable version | F1-Q5 (derived from G-DEC-5) | **GOVERNED** — *"a semantic requirement of G-DEC-5, not a new governance concept"* |
| The applicable version determines the **Unit Value** used for evaluation | F1-Q5 | **GOVERNED** |
| Allocation does **not** determine which version governs | F1-Q5 | **GOVERNED (negative)** |
| The **mechanism** identifying the applicable version | F1-Q5 implementation note | **TECHNICAL DESIGN** — *"remains a Technical Design concern, not a semantic governance question"* |

### 15.3 What the Sources Do NOT Establish

The governed requirement is about **EVALUATION**. It is **silent** on **AGGREGATION** and on **IDENTITY**.

| Question | Status |
|---|---|
| Which Unit Value evaluates a **given** contribution? | **GOVERNED** — its own version's (F1-Q5) |
| Does accumulation **span** a version boundary? MP-1 accumulates payments allocated *"to the same Financial Basis"* — is V2's basis "the same Financial Basis" as V1's? | **OPEN — NOT GOVERNED** |
| Does a V2 contribution's calculation **aggregate** with the V1-derived accumulation? | **OPEN — NOT GOVERNED** |
| Does a V1-derived entitlement have the **same identity** as anything the V2 contribution produces? | **OPEN — NOT GOVERNED** |
| Is V1 and V2 **one Financial Basis in two temporal states** or **two Financial Bases**? | **OPEN — NOT GOVERNED** |

**Why F1-Q5 does not settle aggregation.** F1-Q5's concern is that *"using V2's Unit Value to evaluate a contribution governed by V1 would silently change the qualification result."* It protects the **evaluation semantics** of each contribution. It does **not** address whether two contributions under two versions share an accumulation scope. **Evaluation and aggregation are distinct** — the same distinction the corpus makes repeatedly (Calculation ≠ Sufficiency, etc.).

### 15.4 The Three Alternatives — None Decided

Per instruction, this artifact does **not** decide whether V2:

**Alternative 1 — Updates the V1 entitlement.**
*What it would require:* V1 and V2 to be **one** Financial Basis across time, with the later contribution reaching the existing object. **Not stated.** MP-1's *"same Financial Basis"* is silent on temporal identity.

**Alternative 2 — Creates a new entitlement.**
*What it would require:* V2 to be a **different** Financial Basis, so its contribution starts a fresh accumulation and a fresh object. **Not stated.** Nothing classifies V2 as a different basis.

**Alternative 3 — Is incompatible.**
*What it would require:* a governed rule that entitlement may not span versions. **Not stated**, and none is implied — G-DEC-5 provides no such rule.

**Alternative 4 — Transfers.**
*What it would require:* the transfer semantics of ADR-046 §13 (*"Group Change → Entitlement Transfer"*, *"Subject Change → Entitlement Transfer / Adjustment"*). **But a version change is neither a group change nor a subject change.** ADR-046 §13 addresses group and subject changes; **it does not address a Financial Basis version change.** Transfer is therefore **not established** for ES-2.

> ### **OPEN — NOT GOVERNED**

### 15.5 The Structural Observation

> **Version-aware evaluation is governed. Version-aware identity is not.**
>
> **This is a precise, narrow gap.** It is not a gap in the corpus's versioning treatment generally — G-DEC-5 governs versioning, and F1-Q5 derives a rigorous evaluation rule from it. The gap is exactly at the point where a **governed evaluation rule** meets an **ungoverned identity rule**.
>
> **ES-2 is therefore not a versioning problem. It is the same identity problem as S1–S7, expressed through a version boundary.**

### 15.6 Recorded as Provenance

The distinction between **governed evaluation** and **ungoverned aggregation/identity** under G-DEC-5 is recorded as **P-20** (§21.3). It is **not reconciled** with any other source, because no other source addresses it.

**ES-2 status: OPEN — NOT GOVERNED.**

---

## 16. Semantic Invariants

### 16.1 Source Discipline

**Only invariants already supported by the governance corpus are listed.** **No additional ratified invariant is created by this artifact.** The ten required preservations appear first, followed by the remaining corpus-supported invariants.

### 16.2 Required Preservations

| # | Invariant | Source | Status |
|---|---|---|---|
| **1** | **Calculation ≠ Sufficiency** | SD-026-D-2 (RATIFIED); INV-1; INV-10; Business Semantics §4.2 (C-4 ≠ C-6) | **RATIFIED** |
| **2** | **Sufficiency ≠ Entitlement Creation** | PP-DEC-2; Business Semantics §4.2 (C-5 ≠ C-7); GQ-PE-1 §6.3 | **RATIFIED** |
| **3** | **Entitlement Creation ≠ Usability** | ADR-046; PP-DEC-2; INV-1; GQ-PE-1 §6.2; Mandatory Separations §2.5 | **RATIFIED** |
| **4** | **MP-1 is financial accumulation, not entitlement determination** | MP-1 = B; **C-3** — *"a financial FACT, not an entitlement determination"*; INV-9; INV-16 | **DECIDED** |
| **5** | **Family 1 determines Sufficiency** | GQ-PE-2 (RATIFIED 2026-10-03); PP-DEC-2 = C; INV-15 | **RATIFIED** |
| **6** | **GQ-PE-1 permits partial contribution to create entitlement** | GQ-PE-1 = OPTION A (RATIFIED 2026-10-03) | **RATIFIED** |
| **7** | **Finance remains monetary truth** | ADR-035; INV-2; C-1, C-2, C-3; ADR-046 §15 Inv-10 | **FROZEN / RATIFIED** |
| **8** | **Enrollment owns entitlement policy / lifecycle** | ADR-046 §12; INV-3; ADR-046 §15 Inv-1 | **RATIFIED** |
| **9** | **Monetary Remainder is governed as preservation under PC-DEC-3** | PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER; C-12; INV-7 | **RATIFIED** |
| **10** | **CANCELLED is a disqualifying financial fact** | SD-026-D-4 = B (DISQUALIFYING CONDITION ONLY); INV-12 | **DECIDED** |

### 16.3 Additional Corpus-Supported Invariants

| # | Invariant | Source | Status |
|---|---|---|---|
| 11 | Calculation ≠ Entitlement Creation | C-5 ≠ C-7; SD-026-D-2; PP-DEC-2 | RATIFIED |
| 12 | Sufficiency ≠ Usability | C-6 ≠ C-9; ADR-046; PP-DEC-2 | RATIFIED |
| 13 | Accumulated Contribution ≠ Sufficiency | C-3 ≠ C-6; SD-026-D-1; PP-DEC-2 | DECIDED |
| 14 | Monetary Remainder ≠ Calculated Quantity | C-12 ≠ C-5; PC-DEC-3 | RATIFIED |
| 15 | Payment amount does NOT derive session count | INV-5; ADR-047 §4.2 B1, §4.3 C1 | RATIFIED |
| 16 | Entitlement is scoped to the correct subject enrollment | ADR-046 §15 Inv-2; SD-013; SD-014 | RATIFIED |
| 17 | Entitlement has one authoritative owner | ADR-046 §15 Inv-1 | RATIFIED |
| 18 | No second source of truth is created | ADR-046 §15 Inv-12 | RATIFIED |
| 19 | Group provides pricing / session configuration | INV-4; G-DEC-1..5 | RATIFIED |
| 20 | Financial Basis is a governed cross-BC concept | INV-18; G-DEC-3 | RATIFIED |
| 21 | Each contribution is evaluated against its applicable Financial Basis version | **F1-Q5** (requirement of G-DEC-5) | **GOVERNED** |
| 22 | 1750 DA = 8 lessons is MAS-specific, not a universal formula | INV-19; ADR-047; SD-001, SD-002 | RATIFIED/CONFIRMED |
| 23 | PRESENT/LATE consumes; EXCUSED preserves | SD-015, SD-016; ADR-046 §15 Inv-3/4 | **Business Truth CONFIRMED / RATIFICATION NEEDED** |
| 24 | Duplicate attendance must not cause duplicate consumption | ADR-046 §15 Inv-8 | RATIFIED |

### 16.4 What This Section Does Not Do

> **No additional ratified invariant is created.**
>
> The Consumption Test (§10) is a **semantic test**, not an invariant on this list.
>
> No conclusion of this artifact is promoted to invariant status. The identity anchor (§6.8) is `NO GOVERNED IDENTITY ANCHOR ESTABLISHED` — **the absence of an invariant, not a new one.**

---

## 17. Candidate Semantic Models

Four **analytical** models. **These are analytical models only.**

> ### **DO NOT SELECT. DO NOT RANK. DO NOT RECOMMEND.**

---

## Model A — Stable Entitlement Identity + Quantity Update

**Semantic definition.** An entitlement is a **persisting governed object**. A subsequent qualifying contribution to the same scope names the **same object** and operates on it. The object's identity is fixed at first creation and is unaffected by later contributions.

**Identity anchor.** **Anchor A** (§6.2, Financial Basis) or **Anchor F** (§6.7, composite — e.g. subject enrollment × Financial Basis). Within the governed per-subject-enrollment scope.

**Quantity behavior.** The object's quantity is **updated**. *Which* update semantics — U-A (update quantity), U-C (extend), U-E (replace representation) — is **not specified by the model** and is an open sub-question (§7).

**Balance behavior.** Balance is **not changed by the financial event under the model's own semantics** — C-8 makes it a lifecycle state mutated by consumption. If the model computes balance **from** the updated quantity, the Consumption Test (§10) applies and may flag **U-B1** risk (§7.3).

**Consumption interaction.** Consumption applies to the single object. **The model's interaction with prior consumption is unspecified** — this is where the U-B1 risk lives (S6, ES-1).

**Contribution lineage.** **Not inherent.** Under a merge (U-D) the contribution's own identity dissolves. Whether lineage is retained is an **additional** specification the model does not supply.

**Version interaction.** If the anchor is the **Financial Basis** and V1/V2 are the same basis, the model spans the version boundary. If they are different bases, the model produces two objects. **The model does not determine which** — §15.

**Unresolved questions.** Update target (quantity vs balance vs extend); quantity basis (Q1 vs Q2); consumption interaction; lineage; version treatment; intermediate states (S7).

**Risks.** (i) **U-B1 restoration of consumed units** (§7.3) — if balance is recomputed from the aggregate. (ii) **Over-basis growth** (S5) without a cap rule. (iii) **Silent lineage loss** under U-D.

---

## Model B — Contribution-Linked New Entitlements

**Semantic definition.** Each qualifying contribution produces its **own** entitlement object, **linked to that contribution**. The holding is a **set** of contribution-granular entitlements. Links are an inherent, not optional, property.

**Identity anchor.** **Anchor B** (§6.3, contribution) or **Anchor C** (§6.4, creation event).

**Quantity behavior.** Each object carries a quantity computed **on its own contribution's basis** — i.e. **Q1 incremental**. Under Q2 accumulated, the model over-counts (S4 → 4 + 8 = 12) unless a cap binds.

**Balance behavior.** No single object's balance is restated. A **current balance** requires an **aggregation rule** across objects — which C-8's singular phrasing (*"on **a** LessonEntitlement record"*) does not supply.

**Consumption interaction.** Consumption requires a **selection rule** — which object is decremented. **Not specified**, and none is implied. Prior objects' consumption is untouched, so the **Consumption Test passes for prior objects** (§10.3).

**Contribution lineage.** **Inherent by construction.** This is the model's distinctive structural property.

**Version interaction.** A V2 contribution would create its own object, linked to itself — the model **absorbs** the version boundary by construction, but the resulting holding contains objects governed by different Unit Values, raising the aggregation question.

**Unresolved questions.** Incremental vs accumulated quantity; aggregation rule; consumption selection; carry-over and transfer across records (SD-022 / SD-031 / SD-033 are singular in phrasing); whether links are permanent; intermediate objects (S7).

**Risks.** (i) **Over-count** under an accumulated reading (S4 → 12 vs a basis of 8). (ii) **Under-count** under an incremental reading (S4 → 7 vs a completed basis of 8). (iii) **Unbounded object growth** within one governed scope. (iv) **C-8 / SD-022 / SD-031 / SD-033 require extension** to a multi-record holding.

---

## Model C — Accumulated Contribution + Governed Entitlement Lifecycle Policy

**Semantic definition.** The Accumulated Contribution is the **financial input**. The entitlement lifecycle — how many objects, when they come into being, what identity they carry — is determined by a **separate governed entitlement policy**. Creation is **policy-triggered**, not event-triggered. The model takes C-7's phrasing literally: Creation occurs *"according to the **applicable entitlement-creation policy**."*

**Identity anchor.** **Determined by the policy** — which does not currently exist in the corpus. The model **names** the anchor's source without supplying the anchor.

**Quantity behavior.** Determined by the policy. The model does not self-determine Q1 vs Q2.

**Balance behavior.** Determined by the policy.

**Consumption interaction.** Determined by the policy.

**Contribution lineage.** Determined by the policy.

**Version interaction.** The policy would be the natural locus for a version-spanning rule — but the policy does not exist, so the model is **silent**.

**Unresolved questions.** **The policy itself.** Its trigger; its identity rule; its arity; its quantity basis; its consumption selection; its cap interaction; its remainder interaction. Plus: does the policy sit relative to GQ-PE-8?

**Risks.** **The risk is not conflict but non-answer.** The model is **structurally compatible** with every ratified invariant — it is arguably the most literal reading of C-7 and ADR-047 R-2 (*"Enrollment owns and applies the entitlement-creation rule"*). But absent the policy, it **relocates** the substantive question rather than resolving it. **This is a completeness limitation, not a contradiction.**

---

## Model D — REPLACE / Recalculated Representation

**Semantic definition.** The entitlement's **representation is recalculated** from the accumulated financial aggregate, and the prior representation is **replaced**. In the source's own wording: *"the original 4 units are replaced by 8 units."*

**Identity anchor.** **Implicitly Anchor A / F** — replacement presupposes an object that persists to be replaced. The anchor is **presupposed, not stated**.

**Quantity behavior.** The quantity is **restated to Q2 accumulated**. Under this model the accumulated reading is intrinsic — replacement *is* recalculation.

**Balance behavior.** **Unspecified, and this is the model's central risk.** If the balance is derived from the restated quantity, prior consumption is either carried forward or **discarded**. **The corpus does not state which** (§9.2 Q3).

**Consumption interaction.** **Directly at risk.** Discarding the consumed quantity yields balance 8 where 2 of 4 were consumed — **the Consumption Test flags this** (§10.3).

**Contribution lineage.** The prior representation is **superseded**. Whether the superseded state is retained is **not stated** — **potential semantic loss of entitlement history** (§9.2 Q4).

**Version interaction.** Recaling from the aggregate **could** naturally span versions, but only if the aggregate spans them — which is itself `OPEN — NOT GOVERNED` (§15.3).

**Unresolved questions.** Is REPLACE a **distinct model** or an UPDATE variant (§9.2 Q1)? Is it **semantic** or **representational** (§9.2 Q2)? Does it alter consumption (§9.2 Q3)? Does it lose history (§9.2 Q4)?

**Risks.** (i) **Restoration of consumed units** if consumed quantity is discarded. (ii) **Semantic loss of entitlement history** if the superseded state is not retained. (iii) **Possible misclassification** — if REPLACE is representational, it is **Technical Design** and not a semantic model at all.

**Status.** **REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE** (§9.3).

---

### 17.5 Cross-Model Observations

Recorded neutrally. **The order of any column implies no ranking.**

| Observation | Models affected |
|---|---|
| Each model preserves the mandatory separations | A · B · C · D |
| Each model is compatible with the ratified ownership boundary (ADR-046) | A · B · C · D |
| Each model requires **at least one** further specification to be operational | A · B · C · D |
| The model's quantity behavior is **not self-determined** | A · B · C · D |
| The model carries an explicit **identity anchor** | A (A/F) · B (B/C) |
| The model **names** the anchor's source without supplying the anchor | C |
| The model **presupposes** the anchor without stating it | D |
| The model passes the Consumption Test for prior objects | B |
| The model **fails or requires clarification** on the Consumption Test | A (if U-B1) · D |
| The model requires **extension** of C-8's singular phrasing | B |
| The model requires extension of SD-022 / SD-031 / SD-033 | B |
| The model's lineage property is **inherent** | B |
| The model defers rather than answers, absent further governance | C |
| The model's semantic classification is itself unresolved | D |

> ### **No model is ranked. No model is recommended. This artifact does not select.**

---

## 18. Decision Readiness

### 18.1 The Four Options

Per instruction, the determination is among:

**A.** Decision-ready
**B.** Requires additional semantic governance
**C.** Requires separate business decision
**D.** Requires technical design before semantic decision

### 18.2 Determination

> ### **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE**

### 18.3 Reasoning — Why Not A

| Test | Result |
|---|---|
| Is an identity anchor established? | **No** — §6.8: **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| Is the quantity basis (Q1 vs Q2) established? | **No** — §11.5, §12.3 |
| Is the consumption interaction established? | **No** — §10, §11.7, §11.9 |
| Is REPLACE's semantic status established? | **No** — §9.3 |
| Could a Project Owner choose UPDATE/NEW/REPLACE **today** with a determinate result? | **No** — the selected verb would not determine its own semantics (§7.1, §8.1) |

**A is excluded.** GQ-PE-6 cannot be answered determinately until the noun (identity) and the quantity basis are specified.

### 18.4 Reasoning — Why Not C

**C would apply if the open question turned on a business-value judgment** — e.g. *"should partial payment create entitlement?"* (which **was** a business decision: GQ-PE-1), or *"what is the minimum payment?"* (PC-DEC-4).

**The identity question does not turn on a business value.** The tests:

| Test | Result |
|---|---|
| Does the question ask what the institution **wants**? | **No.** It asks how the **governed objects are structured** — a semantic/structural question. |
| Do the sources frame it as a business intent? | **No.** The Business Semantics doc classifies the 1750/8 example as **PROJECT OWNER INTENT** — but that concerns *whether partial payment creates entitlement* (§5.3 of that doc), which GQ-PE-1 has **already decided**. The identity question is downstream of intent. |
| Would a business preference determine the anchor? | **No.** An institution preferring "students think of one lesson balance" does not make the entitlement object *be* one object — that requires a **governed structural rule**. |

**C is excluded** — with a boundary note: the Project Owner **may** bring business preference to bear. But the question as it stands is **structural**, and C is not its classification.

### 18.5 Reasoning — Why Not D

**D would apply if the semantic answer were unavailable until a representation was chosen.** The corpus excludes this:

| Test | Result |
|---|---|
| Does identity depend on representation? | **No** — §12.4, §13.3: identity is a semantic property; a record is a representation. |
| Does the corpus assign representation to Technical Design? | **Yes** — ADR-046 §16 (*"Database schema | NOT YET — Implementation design"*); Dependency Map Q-11 storage = **DOWNSTREAM**. |
| Does the corpus state any semantic question is blocked on Technical Design? | **No.** ADR-046 §17's gates and F1-Q5's implementation note concern **mechanics**, not semantics. |
| Can the semantic question be stated without a representation? | **Yes** — §12 and §13 do exactly that. |

**One caveat, recorded.** If a later determination finds that **REPLACE** (Model D) is **representational** rather than semantic (§9.2 Q2), then **that formulation** falls under D. But that is a classification of one **formulation**, not of the GQ-PE-6 question — and the classification itself is a semantic question.

**D is excluded for GQ-PE-6 as a whole.**

### 18.6 The Governance Question That Must Be Answered Next

> ### **What is the Entitlement Identity Anchor?**

**Why this is next.** Every other open question **depends on its answer**:

| If the anchor is… | Then… |
|---|---|
| One object per scope (A / D / F) | The UPDATE family is **structurally** available; the remaining questions are quantity basis and consumption interaction |
| One object per contribution (B / C) | The NEW family is **structurally** available; the remaining questions are aggregation, consumption selection, and lineage |
| Undetermined | **Every other question remains unanswerable**, because the verbs cannot be evaluated |

**Why this is the *next* question rather than a later one.** It is the **noun** in the sentence the verbs appear in. Choosing UPDATE, NEW, or REPLACE without it selects a verb whose object is undefined — producing a decision that cannot be implemented, tested, or falsified.

### 18.7 What This Section Does Not Do

> **This section does not choose UPDATE, NEW, or REPLACE.**
>
> **This section does not select an identity anchor.**
>
> Its finding is a **classification of GQ-PE-6's readiness (B)** and an **identification of the next governance question** — nothing more.

---

## 19. Governance Questions Exposed

**Exposed, not resolved.** Each is classified as **semantic** · **business governance** · **lifecycle governance** · **technical design**.

### 19.1 The Thirteen Required Questions

| # | Question | Classification | Status | Basis |
|---|---|---|---|---|
| **Q-01** | **What anchors Entitlement Identity?** | **semantic** | **OPEN — NOT GOVERNED** | §6.8 — NO GOVERNED IDENTITY ANCHOR ESTABLISHED |
| **Q-02** | **Can multiple contribution events belong to one entitlement?** | **semantic** | **OPEN — NOT GOVERNED** | §6.2 (Anchor A) vs §6.3 (Anchor B); S1–S4 |
| **Q-03** | **Can one contribution create multiple entitlement units?** | **semantic** | **GOVERNED — YES.** Calculation may produce N units (C-5; PC-DEC-3; S2 → 1 unit per contribution, S1 → 4 units from one contribution) | C-4 / C-5 / PC-DEC-3 |
| **Q-04** | **Does subsequent contribution increase quantity?** | **semantic** | **OPEN — NOT GOVERNED** | §7 U-A; §12.3 — Q1 vs Q2 unestablished |
| **Q-05** | **Does subsequent contribution create additional entitlement?** | **semantic** | **OPEN — NOT GOVERNED** — this is the GQ-PE-6 question | §8; §11.12 |
| **Q-06** | **How is consumption history preserved?** | **lifecycle governance** | **OPEN — NOT GOVERNED** | §5.11 — decrement is governed; preservation as an artifact is not |
| **Q-07** | **Can consumed units ever be reintroduced?** | **lifecycle governance** | **OPEN — NOT GOVERNED.** The corpus establishes decrement (SD-015), not irreversibility. Flagged **SEMANTIC RISK** under U-B1 and REPLACE. | §10; §7.3; §9.2 Q3 |
| **Q-08** | **What is the semantic meaning of Entitlement Balance?** | **semantic** | **PARTIALLY GOVERNED** — C-8 defines it as *"unconsumed units on a LessonEntitlement record"*, a lifecycle STATE. Its **representation** is OPEN (GQ-PE-8). | C-8; Dependency Map Q-08 |
| **Q-09** | **How does Financial Basis versioning affect entitlement identity?** | **semantic** | **OPEN — NOT GOVERNED.** Version-aware **evaluation** is GOVERNED (F1-Q5); version-aware **identity/aggregation** is not. | §15.3; P-20 |
| **Q-10** | **Is contribution lineage required at entitlement level?** | **semantic** | **NOT GOVERNED** — no source definition exists | §14.2 |
| **Q-11** | **What happens when contribution exceeds the basis?** | **business governance** | **OPEN — NOT GOVERNED** | Business Semantics §9.3 (*"overpayment behavior not governed"*); GQ-PE-1 §7.4; S5 |
| **Q-12** | **What happens when accumulated contribution crosses another unit boundary?** | **semantic** | **OPEN — NOT GOVERNED** — the crossing **is** the event that makes Q1/Q2 diverge | §11.7; §11.5; S4, S6 |
| **Q-13** | **What happens after entitlement is partially consumed?** | **lifecycle governance** | **OPEN — NOT GOVERNED** | §11.7 (S6); §11.9 (ES-1); §10 |

### 19.2 The Fourteenth Required Question — Transfer / Group / Subject

| # | Question | Classification | Status | Basis |
|---|---|---|---|---|
| **Q-14** | **How do transfer / group change / subject change affect identity?** | **lifecycle governance** | **PARTIALLY GOVERNED — and the governed part is singular.** ADR-046 §13 establishes *"Group Change → Entitlement Transfer"* and *"Subject Change → Entitlement Transfer / Adjustment"* as **within-Enrollment-boundary** operations; ADR-046 §15 Inv-5/Inv-6 preserve *"remaining entitlement"* / *"applicable entitlement"*; SD-031 / SD-033 say *"as-is"*. **All of these are singular.** Their application to a **multi-object holding** is **OPEN — NOT GOVERNED**. | ADR-046 §13, §15 Inv-5/6; SD-031, SD-033 — **RATIFICATION NEEDED** |

### 19.3 Additional Questions Exposed by This Clarification

| # | Question | Classification | Status |
|---|---|---|---|
| **Q-15** | Is V1 and V2 **one** Financial Basis in two states, or **two** Financial Bases? | **semantic** | **OPEN — NOT GOVERNED** (§15.3) |
| **Q-16** | Is **REPLACE** a distinct semantic model, an UPDATE variant, or a representation? | **semantic** *(or technical design, if representational)* | **OPEN — NOT GOVERNED** (§9.3) |
| **Q-17** | What becomes of an entitlement created at an **intermediate** step (S7)? | **semantic** | **OPEN — NOT GOVERNED** (§11.8) |
| **Q-18** | Is **N-E** (separate historical record) semantic or representational? | **semantic** *(classification)* | **OPEN — NOT GOVERNED** (§8.1) |
| **Q-19** | Is **U-E** (replace calculated representation) semantic or representational? | **semantic** *(classification)* | **OPEN — NOT GOVERNED** (§7.1) |
| **Q-20** | Is entitlement identity a property of the object, or of the **scope** it inhabits? | **semantic** | **OPEN — NOT GOVERNED** (§5.7, §6.5) |
| **Q-21** | What **triggers** an Entitlement Creation transition when entitlement already exists? | **lifecycle governance** | **OPEN — NOT GOVERNED** (§6.4) |
| **Q-22** | Is the Calculation result (Q2) **recomputed** over the whole Accumulated Contribution, or computed **per contribution** (Q1)? | **semantic** | **OPEN — NOT GOVERNED** (§11.5, §11.7) |

### 19.4 Classification Summary

| Classification | Questions | Count |
|---|---|---|
| **semantic** | Q-01, Q-02, Q-04, Q-05, Q-08, Q-09, Q-10, Q-12, Q-15, Q-16, Q-17, Q-18, Q-19, Q-20, Q-22 | **15** |
| **lifecycle governance** | Q-06, Q-07, Q-13, Q-14, Q-21 | **5** |
| **business governance** | Q-11 | **1** |
| **technical design** | *(none at question level — see §19.5)* | **0** |
| **Already governed** | Q-03 | **1** |

**Total exposed: 22** (Q-01…Q-22), of which **21 are unresolved** and **1 is governed (Q-03)**.

### 19.5 What Is Classified as Technical Design

The corpus **does** assign several related items to Technical Design. **None of them is a GQ-PE-6 question.**

| Item | Classification | Source |
|---|---|---|
| The mechanism identifying the applicable Financial Basis version | **technical design** | F1-Q5 implementation note |
| Database schema for entitlement state | **technical design** | ADR-046 §16 |
| Integration consistency model, sequencing, delivery, retry, idempotency | **technical design** | ADR-046 §14; Integration Contract §16 rows 18–23 |
| Where a Monetary Remainder is stored | **technical design** | Dependency Map Q-11 (DOWNSTREAM) |
| Whether an update is a mutable write or a compensating append | **technical design** | §7; ADR-046 §16 |

**Technical Design is NOT AUTHORIZED.**

### 19.6 What Is Not Exposed

Deliberately absent — because they are **not** GQ-PE-6 questions and creating them would invent scope:

- whether a partial contribution may create entitlement (**DECIDED — GQ-PE-1**)
- what the sufficiency predicate is (**DECIDED — GQ-PE-2**)
- whether the balance is a single cumulative number (**GQ-PE-8**)
- whether the entitlement is usable (**Usability policy — OPEN**)

**None of them is resolved here.**

---

## 20. Dependency Check

### 20.1 The Preserved Dependency Map Result

From `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` §5.1, row **Q-06** — reproduced verbatim:

> **Q-06 GQ-PE-6** | **C INDEPENDENT** | `GQ-PE-1 (RATIFIED); MP-1 (DECIDED)` | `Q-08 (soft — supplies the mechanism Q-08 describes)` | **NO DEPENDENCY — all declared prerequisites satisfied** | *"Same doc, §10 GQ-PE-6: '**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution).' GQ-PE-8 is **not** listed."* | **HIGH — absence of the GQ-PE-8 edge is explicit**

### 20.2 GQ-PE-6 Has No Unmet Dependency

| Declared dependency | Status | Satisfied? |
|---|---|---|
| **GQ-PE-1 = YES** | **RATIFIED** — 2026-10-03 | **YES** |
| **MP-1 (cumulative contribution)** | **DECIDED** — MP-1 = B | **YES** |

> **GQ-PE-6 has no unmet dependency.** Preserved unaltered.

### 20.3 GQ-PE-8 Does NOT Block GQ-PE-6

**Verified in both directions:**

| Direction | Evidence |
|---|---|
| GQ-PE-6's `Dependencies:` line does not list GQ-PE-8 | Business Semantics §10 GQ-PE-6: *"**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution)."* |
| GQ-PE-8's `Dependencies:` line does not list GQ-PE-6 | Business Semantics §10 GQ-PE-8: *"**Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033."* |
| Dependency Map classification | Q-06 = **C INDEPENDENT**; **Confidence HIGH — absence of the GQ-PE-8 edge is explicit** |

### 20.4 The Soft Relationship — Direction Preserved

From the Dependency Map §7.1, **SOFT-1**:

| Field | Value |
|---|---|
| From | Q-08 — GQ-PE-8, Entitlement Balance (C-8) |
| **To** | **Q-06 — GQ-PE-6, UPDATE vs NEW on subsequent contribution** |
| Type | **SOFT** |
| Evidence | GQ-PE-8 body: *"**Subsequent payment = balance may increase (GQ-PE-6)**"* |
| **Direction** | **Q-06 → Q-08. The reverse is not evidenced.** |

> ### **The relationship is GQ-PE-6 → GQ-PE-8, SOFT.**
>
> ### **This direction is preserved. It is not reversed.**

**Reinforcement.** GQ-PE-8's second candidate formulation — *"Or is it tracked per-payment (each payment creates its own entitlement)?"* — **presupposes the GQ-PE-6 answer**. This is consistent with, and reinforces, the established direction. It does **not** reverse it.

### 20.5 Candidates Considered and NOT Introduced

| Candidate dependency | Outcome | Evidence |
|---|---|---|
| **GQ-PE-8 blocks GQ-PE-6** | **NOT ESTABLISHED** | Both sources omit it; direction runs Q-06 → Q-08 |
| **GD-1 blocks GQ-PE-6** | **NOT ESTABLISHED** | ADR-046 §17 states an **implementation** gate: *"Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."* Implementation gate, not a governance prerequisite. **No source establishes it for GQ-PE-6.** |
| **SD-026 blocks GQ-PE-6** | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before **implementing** entitlement creation logic."* Again an **implementation** gate. |
| **cap / overpayment blocks GQ-PE-6** | **NOT ESTABLISHED** | Dependency Map Q-09: **NO EXPLICIT DEPENDENCY ESTABLISHED**. S5 is an **intersection**, not a dependency. |
| **sub-threshold blocks GQ-PE-6** | **NOT ESTABLISHED** | Dependency Map Q-10: depends only on RATIFIED items (GQ-PE-1, PC-DEC-3). |
| **GQ-PE-6 blocks usability policy** | **NOT ESTABLISHED** | Dependency Map Q-19: **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** |
| **GQ-PE-6 depends on remainder storage / ownership** | **NOT ESTABLISHED** | Dependency Map Q-11: **NO EXPLICIT DEPENDENCY ESTABLISHED** |
| **GQ-PE-6 depends on SD-022 / SD-031 / SD-033** | **NOT ESTABLISHED** | Those are **GQ-PE-8's** dependencies, not GQ-PE-6's |
| **GQ-PE-6 depends on consumption (SD-015)** | **NOT ESTABLISHED** | Dependency Map records no such edge. Consumption is a **specification requirement inside** the chosen model and the locus of the **Consumption Test** — not an upstream prerequisite |
| **GQ-PE-6 depends on contribution lineage** | **NOT ESTABLISHED** | Lineage is NOT GOVERNED (§14); no source declares it a prerequisite |
| **Q-15 (version identity) blocks GQ-PE-6** | **NOT ESTABLISHED** | ES-2 is a **manifestation** of the identity question, not a prerequisite. **No source declares an ordering.** |

### 20.6 No New Dependency Introduced

> ### **No new dependency is introduced by this clarification.**
>
> Every candidate above was tested against a source statement and **classified**. Where a source does not establish a dependency, the classification is **NOT ESTABLISHED** or **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**.
>
> **The Dependency Map result is preserved unaltered.**

### 20.7 One Refinement

This artifact introduces **no dependency** but does record a **sequencing observation** already implicit in the Dependency Map's *"supplies the mechanism Q-08 describes"*:

> **GQ-PE-6's answer will constrain GQ-PE-8's representation options.** An identity anchor of one-object-per-scope **closes** GQ-PE-8's *"tracked per-payment"* formulation; an anchor of one-object-per-contribution **opens** it.

**This is a consequence of sequencing, not a dependency edge.** It does not reverse the direction. It does not make GQ-PE-8 a prerequisite.

---

## 21. Provenance

**Contradictions are recorded, not reconciled. No source is rewritten.**

### 21.1 P-17 — The Verb Problem

**Required preservation:**

> **"establishes or updates"** in GQ-PE-1
> and
> **"creates or maintains"** in ADR-046
>
> **must NOT be interpreted as ratification of UPDATE.**
>
> **Treat these as transition descriptions unless a source explicitly defines their lifecycle semantics.**

**Evidence — and this round's extension.**

| # | Location | Text | Character |
|---|---|---|---|
| 1 | **C-7** — Business Semantics §4.1 | *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy."* | **CONCEPT DEFINITION** |
| 2 | **GQ-PE-1 record §6.1** | *"Nature \| A governed transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy"* | **DECISION RECORD** |
| 3 | **ADR-046 §13** | *"The entitlement owner (Enrollment) receives a financial validity signal and **creates or maintains** entitlement."* | **APPROVED ADR** |

> **Extension found in this clarification.** The *"establishes or updates"* phrasing appears **first and independently in C-7 — the twelve-concept definition itself**, not merely as a decision-record description. **This widens the misreading risk**: the phrase is now present at the **definitional layer**, where a reader is most likely to treat it as settled vocabulary.

**Why it is not a ratification:**

| # | Reason | Source |
|---|---|---|
| 1 | C-7 **itself** limits its scope: *"The exact authorization condition for entitlement creation remains subject to Sufficiency / Entitlement Governance and **is not decided by this proposal**."* | C-7 |
| 2 | GQ-PE-1 §6.4 explicitly excludes it: *"That entitlements survive a subsequent contribution **as an update or a replacement** (**GQ-PE-6 — OPEN**)"* | GQ-PE-1 §6.4 |
| 3 | GQ-PE-1 §18 item 6 lists GQ-PE-6 as **OPEN** | GQ-PE-1 §18 |
| 4 | ADR-046 §16 lists the *"Detailed Payment → Entitlement integration contract"* as **NOT YET** | ADR-046 §16 |
| 5 | ADR-046 §13 says the mechanism *"**is NOT decided by ADR-046**"* | ADR-046 §13 |
| 6 | ADR-046 §13 further states agreement *"does NOT assume an event named `PaymentValidityConfirmed`. The exact authoritative financial fact that permits entitlement creation is a downstream decision."* | ADR-046 §13 |

**Disposition:** **PROVENANCE CONTRADICTION — PRESERVED, NOT RECONCILED.**

**Operative rule for readers of this corpus:**

> **The presence of a maintenance verb ("updates", "maintains") in ratified or approved text establishes that the transition is *capable* of producing a maintained state. It does NOT establish *when* maintenance applies, *what* it applies to, or *how many* entitlements exist.**
>
> **A verb is not a model.**

### 21.2 P-19 — Financial Accumulation Identity vs Entitlement Identity

**Required preservation:**

> **Preserve P-19: financial accumulation identity vs entitlement identity as an unresolved semantic gap.**

**The gap, restated precisely.**

```
FINANCIAL SIDE                          ENTITLEMENT SIDE
──────────────                          ────────────────
Financial Contribution (C-1)            Lesson Entitlement (ADR-046 §12)
   ↓ allocated (C-2, D-3)                  ↓ scoped (SD-013/SD-014)
Financial Basis                          per Subject Enrollment
   ↓ accumulated (MP-1, C-3)               ↓ ???
Accumulated Contribution                 ??? 
   "a financial FACT,                      identity cardinality
    not an entitlement                      NOT GOVERNED
    determination"
   ↓ calculated (C-4, PC-DEC-3)
Calculated Quantity (C-5)

                    ╳  THE GAP  ╳
        no governed rule connects the two columns
```

| Aspect | Financial side | Entitlement side |
|---|---|---|
| **Identity established?** | Yes — a contribution is an amount paid toward a basis (C-1); accumulation is per basis (C-3, MP-1) | **No** — §6.8: NO GOVERNED IDENTITY ANCHOR ESTABLISHED |
| **Cardinality established?** | Yes — the accumulated contribution is a **magnitude**; multiple payments are **one sum** | **No** — object count within a scope is unstated |
| **Scope established?** | Yes — *"a specific Financial Basis"* (C-3) | **Yes** — per subject enrollment (SD-013/SD-014) |
| **Connection between them?** | **NONE GOVERNED** | |

**The corpus's own words place the gap.** C-3's scope limit — *"**This is a financial FACT, not an entitlement determination**"* — is a **deliberate refusal** to bridge it. The refusal is the gap.

**Disposition:** **UNRESOLVED SEMANTIC GAP — PRESERVED.**

**No rule is invented to close it.**

### 21.3 P-20 — Governed Evaluation vs Ungoverned Aggregation under G-DEC-5

**New this revision.**

| Field | Content |
|---|---|
| **Location** | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9 (F1-Q5) |
| **Governed** | *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation."* — a semantic requirement of **G-DEC-5** |
| **Not governed** | Whether accumulation **spans** a version boundary; whether a V2 contribution **aggregates** with a V1-derived accumulation; whether a V1-derived entitlement shares **identity** with a V2 product |
| **Character** | **Boundary gap** — the source's rigor stops exactly at the evaluation layer |
| **Disposition** | **UNRESOLVED — PRESERVED.** Not reconciled with any other source, because no other source addresses aggregation across versions. |

### 21.4 Preserved Items P-14 through P-19

| ID | Item | Disposition |
|---|---|---|
| **P-14** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 — sequential interaction model (Calculation before Sufficiency; Sufficiency directly before Usability, no Entitlement Creation node) | **PRESERVED** — contradicts SD-026-D-2 = D and C-6 ≠ C-9 |
| **P-15** | Same doc §11.2 — `I-004 sufficiency predicate \| [D] BLOCKED` | **PRESERVED — HISTORICAL** |
| **P-16** | Same doc §9.2 — *"Financial remainder **accumulation**"* vs PC-DEC-3 **preservation** | **PRESERVED — not reconciled** |
| **P-17** | Maintenance verbs vs GQ-PE-6 OPEN | **PRESERVED** — §21.1, with definitional-layer extension |
| **P-18** | SD-026 OPEN + formula prohibition vs ratified C-4 / PC-DEC-3 / proportional calculation | **PRESERVED** — SD-026's OPEN status and its prohibition not overwritten |
| **P-19** | Financial accumulation identity vs entitlement identity | **PRESERVED** — §21.2 |

### 21.5 Provenance Summary

| # | Item | Classification | Preserved |
|---|---|---|---|
| P-14 | Sequential interaction model | **PROVENANCE CONTRADICTION** | ✅ |
| P-15 | `[D] BLOCKED` sufficiency predicate | **HISTORICAL** | ✅ |
| P-16 | Remainder accumulation vs preservation | **UNRESOLVED** | ✅ |
| P-17 | Maintenance verbs (definitional + decision + ADR layers) | **PROVENANCE CONTRADICTION** | ✅ |
| P-18 | SD-026 OPEN vs ratified calculation | **UNRESOLVED** | ✅ |
| P-19 | Financial accumulation identity vs entitlement identity | **UNRESOLVED SEMANTIC GAP** | ✅ |
| **P-20** | **Governed version evaluation vs ungoverned version aggregation/identity** | **UNRESOLVED** | ✅ |

> **Seven provenance items. Zero reconciled. Zero sources rewritten.**

---

## 22. Decision Boundary

> ### **GQ-PE-6 = OPEN**
>
> **No UPDATE decision.**
>
> **No NEW decision.**
>
> **No REPLACE decision.**
>
> **No GQ-PE-8 decision.**
>
> **No new governance decision created.**
>
> **No Technical Design authorization.**
>
> **No implementation authorization.**

### 22.1 What This Artifact Established — and Did Not

| Established (clarification) | Not established (decision) |
|---|---|
| Entitlement identity is not a defined concept in the corpus (§5.8) | Which identity anchor applies (§6.8) |
| Financial accumulation identity ≠ entitlement identity (§4.3) | How the two relate (§4.4) |
| Entitlement **scope** is governed; **identity** is not (§5.7, §6.5) | Whether one scope holds one or many entitlements (§6.8) |
| Identity and quantity are logically distinct and orthogonal (§12) | Which quantity basis applies (§12.3) |
| Identity and balance are distinct; identity can persist across balance change (§13) | Whether a subsequent contribution changes quantity, balance, or creates (§13.3) |
| REPLACE is not semantically defined (§9.3) | Whether REPLACE is a third model (§9.2 Q1) |
| UPDATE admits five distinct meanings (§7.1) | Which meaning applies (§7.1) |
| NEW admits five distinct meanings, none equivalent (§8.1) | Which meaning applies (§8.1) |
| Contribution lineage is NOT GOVERNED (§14.2) | Whether lineage is required (§14.5) |
| Version-aware **evaluation** is governed; identity is not (§15.3) | How a version change affects identity (§15.4) |
| The Consumption Test is a semantic test (§10.1) | Whether restoration is permitted or prohibited (§10.2) |
| The next governance question is the identity anchor (§18.6) | What that anchor is |

### 22.2 What Remains Open Adjacent to This Clarification

| Item | Status |
|---|---|
| **GQ-PE-6** — entitlement identity across contributions | **OPEN** |
| Entitlement identity anchor | **OPEN — NOT GOVERNED** |
| Quantity basis (Q1 vs Q2) | **OPEN — NOT GOVERNED** |
| Consumption interaction / restoration | **OPEN — NOT GOVERNED** |
| REPLACE semantic status | **OPEN — NOT GOVERNED** |
| GQ-PE-8 — Entitlement Balance semantics | **OPEN** |
| Cap / overpayment | **OPEN** |
| Sub-threshold treatment | **OPEN** |
| Monetary Remainder storage / ownership | **OPEN** |
| Usability policy | **OPEN** |
| Refund / reversal / discount / multi-period / prepayment / bonus / trial / manual | **OPEN** — SD-026-D deferred |
| Contribution Lineage | **NOT GOVERNED** |
| Financial Basis version aggregation / identity | **OPEN — NOT GOVERNED** |
| GD-1 · SD-017 · SP-DEC-6 · SP-DEC-7 · residual SP-DEC-1 | **OPEN** |

### 22.3 What This Artifact Does Not Authorize

This artifact does **not** authorize: Technical Design · source code · schema · migrations · API · UI · tests · creation of any aggregate, entity, service, or value object · any change to entitlement machinery · resolution of any provenance item in §21 · the representational corrections recorded as AI-1, AI-2, AI-3 in `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §3.5.

Authorizing any of the above requires a separate, explicit Project Owner decision. **Nothing in this document constitutes one.**

### 22.4 Decision Authority

The GQ-PE-6 decision belongs to the **Project Owner — Operative Architecture Authority**, under the EduNova Governance Authority Model. This clarification supports that decision. **It does not exercise that authority.**

---

## 23. Preservation Verification

### 23.1 Governance Baseline — Verified Unchanged

| # | Item | Result |
|---|---|---|
| 1 | **GQ-PE-1** | ✅ **UNCHANGED** — cited only; §6.1, §6.4, §7.3, §7.4, §18 relied upon as-is |
| 2 | **GQ-PE-2** | ✅ **UNCHANGED** — Family 1 reproduced verbatim in §2.1; not modified |
| 3 | **Decision 0 = PATH B** | ✅ **UNCHANGED** — not reopened |
| 4 | **G-DEC-1..5** | ✅ **UNCHANGED** — G-DEC-1 = C · G-DEC-2 = B · G-DEC-3 = A · G-DEC-4 = B · G-DEC-5 = A |
| 5 | **PC-DEC-1..4** | ✅ **UNCHANGED** — incl. PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER; PC-DEC-4 = D |
| 6 | **PP-DEC-1..3** | ✅ **UNCHANGED** — MODEL-C · C · C |
| 7 | **SD-026-D-1..4** | ✅ **UNCHANGED** — C · D · D · B |
| 8 | **MP-1** | ✅ **UNCHANGED** — B (CUMULATIVE CONTRIBUTION) |
| 9 | **ADR-046** | ✅ **UNCHANGED** — read-only; §12, §13, §15, §16, §17 cited; ownership boundary not modified |
| 10 | **ADR-047** | ✅ **UNCHANGED** — read-only; A1 / B1 / C1 / D1 preserved; ND register not modified |
| 11 | **Integration Contract source** | ✅ **UNCHANGED** — read-only; §16 statuses quoted as-is |
| 12 | **§16 #3 Alignment** | ✅ **UNCHANGED** — three-dimension model preserved; `BOARD-READY / PENDING` **not** upgraded |
| 13 | **`I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md`** | ✅ **UNCHANGED** — Q-06 = `C INDEPENDENT`; SOFT-1 direction Q-06 → Q-08 preserved; the Map itself not modified |

### 23.2 Repository — Verified Unmodified

| Check | Result |
|---|---|
| Code modified | ✅ **NONE** |
| Schema modified | ✅ **NONE** |
| Migrations modified | ✅ **NONE** |
| API modified | ✅ **NONE** |
| UI modified | ✅ **NONE** |
| Tests modified | ✅ **NONE** |

### 23.3 Contradictions Reported as Provenance

| ID | Item | Disposition |
|---|---|---|
| P-14 | Sequential interaction model | **PRESERVED** |
| P-15 | `[D] BLOCKED` sufficiency predicate | **PRESERVED — HISTORICAL** |
| P-16 | Remainder accumulation vs preservation | **PRESERVED** |
| P-17 | Maintenance verbs at three layers | **PRESERVED** |
| P-18 | SD-026 OPEN vs ratified calculation | **PRESERVED** |
| P-19 | Financial accumulation identity vs entitlement identity | **PRESERVED** |
| **P-20** | Governed version evaluation vs ungoverned aggregation/identity | **PRESERVED (new)** |

**Seven recorded. Zero reconciled.**

### 23.4 Additional Preservation Statements

| # | Check | Result |
|---|---|---|
| 1 | No decision made | ✅ CONFIRMED — Status `PRE-DECISION`; §17 prepares, §18 classifies; neither selects |
| 2 | No option selected (UPDATE / NEW / REPLACE) | ✅ CONFIRMED |
| 3 | No identity anchor selected or ranked | ✅ CONFIRMED — §6.8 |
| 4 | No new governance rule created | ✅ CONFIRMED — §10.5, §16.4 |
| 5 | No new dependency introduced | ✅ CONFIRMED — §20.6 |
| 6 | No ownership invented | ✅ CONFIRMED — C-12 ownership left `PENDING`; §5.8, §5.14 owners not assigned |
| 7 | No lineage requirement transferred from financial to entitlement | ✅ CONFIRMED — §14.3 |
| 8 | No source rewritten | ✅ CONFIRMED — §1.2 |
| 9 | Technical Design not authorized | ✅ CONFIRMED — §19.5, §22.3 |
| 10 | Implementation not authorized | ✅ CONFIRMED — §22.3 |
| 11 | Definitional gaps disclosed rather than filled | ✅ CONFIRMED — §5.1 (Financial Basis definitional note), §5.8 (Entitlement Identity not a defined concept), §5.9 (derived concept flagged), §5.14 (no source definition) |

---

## 24. Final Report

### 24.1 Report Items

| Item | Result |
|---|---|
| **Artifact created** | `backend/governance/I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` |
| **Revision** | **1.0** |
| **Status** | `GOVERNANCE SEMANTIC CLARIFICATION — PRE-DECISION` |
| **Sections completed** | **24** numbered sections + §0 Status Declaration = **25 top-level sections** |
| **Scenarios analyzed** | **9** — S1, S2, S3, S4, S5, S6, S7, ES-1, ES-2 · across **10 dimensions** each |
| **Identity anchors analyzed** | **6** — A (Financial Basis) · B (Contribution) · C (Creation event) · D (Enrollment/subject) · E (Period/offering) · F (Composite) · **none selected, none ranked** |
| **Semantic models analyzed** | **4** — A (Stable Identity + Quantity Update) · B (Contribution-Linked New Entitlements) · C (Accumulated + Governed Lifecycle Policy) · D (REPLACE / Recalculated Representation) · **none selected, none ranked, none recommended** |
| **Invariants preserved** | **24** — the 10 required preservations + 14 additional corpus-supported invariants · **no new invariant created** |
| **Unresolved governance questions** | **22 exposed** (Q-01…Q-22) — **21 unresolved**, 1 already governed (Q-03) |
| **Dependencies confirmed** | GQ-PE-1 = **RATIFIED** ✅ · MP-1 = **DECIDED** ✅ · **GQ-PE-6 has no unmet dependency** |
| **Dependency direction** | **GQ-PE-6 → GQ-PE-8, SOFT** — preserved, not reversed |
| **Provenance contradictions** | **7** — P-14 … P-20 · **none reconciled**, **no source rewritten** |
| **Decision readiness** | **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE** |
| **Implementation authorization** | **NOT AUTHORIZED** |

### 24.2 Decision Readiness Detail

| Option | Determined |
|---|---|
| **A** — Decision-ready | **NOT APPLICABLE** — no identity anchor; no quantity basis; REPLACE undefined (§18.3) |
| **B** — Requires additional semantic governance | ✅ **DETERMINED** (§18.2) |
| **C** — Requires separate business decision | **NOT APPLICABLE** — a structural question, not a business-value judgment (§18.4) |
| **D** — Requires technical design before semantic decision | **NOT APPLICABLE** for GQ-PE-6 as a whole; applies **only** to the REPLACE formulation **if** it is classified as representational (§18.5) |

**Governance question that must be answered next: — *What is the Entitlement Identity Anchor?* (§18.6)**

### 24.3 The Core Findings

> **1. GQ-PE-6's semantic object is NOT a defined concept in the corpus.**
> *Entitlement Identity* does not appear in C-1…C-12, ADR-046, or ADR-047. **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.**

> **2. Entitlement SCOPE is governed; entitlement IDENTITY is not.**
> SD-013 / SD-014 / ADR-046 Inv-2 establish that entitlement is scoped to a subject enrollment. Scoping is **necessary**; it is **not** a statement of identity cardinality. **The identity question lives *inside* a governed scope** — it is not a scoping question.

> **3. Financial accumulation identity ≠ entitlement identity — and the corpus says so itself.**
> C-3 defines the Accumulated Contribution as *"a financial FACT, **not an entitlement determination**."* That scope limit **is** the gap. **No rule is invented to bridge it.**

> **4. Identity and quantity are orthogonal; identity and balance are distinct.**
> S2 fixes quantity (2) while leaving identity open. S4 fixes identity (two objects) while leaving quantity open (7 or 8). Four combinations, **neither axis fixed by the corpus.**

> **5. A semantic risk is detected and deliberately not resolved.**
> A balance-targeted update computed from the accumulated aggregate can **restore already-consumed entitlement** (§7.3, §9.2 Q3). Flagged as **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**. **Not prohibited** — no rule invented.

> **6. REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE.**
> The source raises it as a third formulation and does not define its object, its classification, its consumption effect, or its history effect.

> **7. Contribution Lineage is NOT GOVERNED — and the financial-to-entitlement transfer is refused.**
> Only financial **allocation** lineage is governed. **The transfer is explicitly not made** (§14.3), on four grounds including C-3's scope limit and the mandatory separations.

> **8. Version-aware evaluation is governed; version-aware identity is not.**
> F1-Q5 establishes a rigorous evaluation rule from G-DEC-5. It is silent on aggregation and identity. **ES-2 is not a versioning problem — it is the same identity problem through a version boundary.**

> **9. The scenario matrix cannot be completed without the answer.**
> The **entitlement identity** column is `OPEN — NOT GOVERNED` in **all nine** scenarios, without exception.

### 24.4 Closing Statement

> **GQ-PE-6 = OPEN**
>
> The question is not *"UPDATE, NEW, or REPLACE?"* — it is **"what is the object these verbs operate on?"** The corpus answers the second question only partially (scope, not identity), and the first question cannot be answered until the second is.
>
> **This artifact has made the semantic question precise. It has not answered it.**
>
> **No UPDATE decision. No NEW decision. No REPLACE decision. No GQ-PE-8 decision. No new governance decision created. No Technical Design authorization. No implementation authorization.**

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `GOVERNANCE SEMANTIC CLARIFICATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**GQ-PE-6:** **OPEN**
**Decisions made by this document:** NONE
**Options selected:** NONE · **Anchors selected:** NONE · **Models selected:** NONE
**Implementation authorized by this document:** NONE
