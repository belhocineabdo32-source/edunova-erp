# I-004 — ENTITLEMENT IDENTITY ANCHOR — SEMANTIC DECISION

| Field | Value |
|---|---|
| **Document Type** | `GOVERNANCE SEMANTIC DECISION — PRE-DECISION` |
| **Revision** | **1.0** |
| **Status** | **`PRE-DECISION — REQUIRES PROJECT OWNER DECISION`** |
| **Decision Authority** | **Project Owner — Operative Architecture Authority** |
| **Implementation Authorization** | **`NOT AUTHORIZED`** |
| **Date** | 2026-10-08 |
| **Subject** | The governed identity anchor of a Lesson Entitlement |

---

## 1. Governance Boundary — Absolute

### 1.1 The Only Permitted Decision Question

> ### **"What is the governed identity anchor of a Lesson Entitlement?"**

**This is the only decision question this artifact may address.** It prepares that question for the Project Owner. **It does not answer it.**

### 1.2 Not Decided by This Artifact

| # | Not decided |
|---|---|
| 1 | GQ-PE-6 lifecycle model |
| 2 | UPDATE |
| 3 | NEW |
| 4 | REPLACE |
| 5 | GQ-PE-8 |
| 6 | balance representation |
| 7 | quantity basis |
| 8 | carry-over mechanics |
| 9 | subject-change mechanics |
| 10 | group-change mechanics |
| 11 | Financial Basis version transition behavior |
| 12 | cap / overpayment |
| 13 | remainder storage |
| 14 | refund / reversal behavior |
| 15 | prepayment |
| 16 | debt attendance |
| 17 | usability policy |
| 18 | implementation |
| 19 | Technical Design |

### 1.3 Not Modified by This Artifact

| # | Not modified |
|---|---|
| 1 | GQ-PE-1 |
| 2 | GQ-PE-2 |
| 3 | MP-1 |
| 4 | GDEC |
| 5 | PC-DEC |
| 6 | PP-DEC |
| 7 | SD-026-D |
| 8 | Decision 0 |
| 9 | ADR-046 |
| 10 | ADR-047 |
| 11 | Integration Contract |
| 12 | Study Dues governance artifacts |
| 13 | Finance governance artifacts |

### 1.4 No Implementation

**No code, schema, migration, API, UI, test, or implementation change is made, proposed, or authorized.**

### 1.5 Gap Discipline

> **Where the corpus does not establish a semantic fact, this artifact writes:**
>
> ### `OPEN — NOT GOVERNED`
>
> **No gap is filled by inference, general architectural knowledge, or assumption.**

### 1.6 Status Discipline

> **This artifact remains PRE-DECISION until the Project Owner explicitly chooses an identity anchor.**

---

## 2. Authoritative Current Baseline

**Preserved exactly. Not reopened.**

### 2.1 GQ-PE-2 — RATIFIED

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT

where:

Unit Value = Financial Basis Amount / Unit Quantity
```

### 2.2 GQ-PE-1 — RATIFIED

> A qualifying partial Financial Contribution is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

### 2.3 MP-1 — DECIDED

> Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

### 2.4 Decision 0

> **Decision 0 = PATH B.**

### 2.5 Mandatory Semantic Separation

```
Calculation
   ≠
Sufficiency
   ≠
Entitlement Creation
   ≠
Usability
```

### 2.6 Current GQ-PE-6

> ### **GQ-PE-6 = OPEN**
>
> **UPDATE = NOT SELECTED**
> **NEW = NOT SELECTED**
> **REPLACE = NOT SELECTED**

### 2.7 GQ-PE-8

> ### **GQ-PE-8 = OPEN**

### 2.8 Dependency

```
GQ-PE-6  →  GQ-PE-8
        SOFT relationship
```

> **This direction is preserved. It is NOT reversed.**

---

## 3. Source Corpus

### 3.1 Corpus Inspected — Read-Only, Complete Current Versions

| # | Artifact | Lines |
|---|---|---|
| 1 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` | 2,550 |
| 2 | `backend/governance/I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` | 2,280 |
| 3 | `backend/governance/I-004_GQ_PE6_DECISION_PREPARATION.md` | 1,589 |
| 4 | `backend/governance/I-004_GQ_PE1_DECISION_RECORD.md` | 1,067 |
| 5 | `backend/governance/I-004_GQ_PE2_DECISION_RECORD.md` | 474 |
| 6 | `backend/governance/I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | 950 |
| 7 | `backend/governance/I-004_SD026-D_DECISION_RECORD.md` | 545 |
| 8 | `backend/governance/I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | 529 |
| 9 | `backend/governance/I-004_GDEC_RATIFICATION_DECISION.md` | 337 |
| 10 | `backend/governance/I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | 915 |
| 11 | `backend/governance/I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | 643 |
| 12 | `backend/governance/I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | 806 |
| 13 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | 580 |
| 14 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | 401 |
| 15 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | 858 |
| 16 | `governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` | 612 |
| 17 | `governance/STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md` | 1,166 |
| 18 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | 837 |
| 19 | `governance/STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md` | 696 |
| 20 | `governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` | 576 |
| 21 | `backend/governance/EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | 1,360 |
| 22 | `backend/governance/I-004_GDEC_GENERICITY_CONFIGURATION_GOVERNANCE_PROPOSAL.md` | 953 |
| 23 | `backend/governance/I-004_GDEC_AFFECTED_ARTIFACT_ALIGNMENT_REVIEW.md` | 296 |

**Corpus artifacts inspected: 23.** Read fully where possible; read in full for all artifacts bearing on identity, ownership, and lifecycle.

**Additionally consulted:** `I-004_DECISION_0.md` · `I-004_DECISION_0_BOARD_DECISION.md` · `I-004_DECISION_0_PATH_ANALYSIS.md` · `governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`.

### 3.2 Read-Only Discipline

> **No source artifact was modified. Source terminology, provenance, and classifications are preserved.**

---

## 4. Decision Question

### 4.1 The Question, Stated Strictly

> ### **"What is the governed identity anchor of a Lesson Entitlement?"**

**Definition of "identity anchor," adopted strictly for this artifact:**

> ### **The semantic property, or governed combination of properties, that determines when two observations refer to the SAME Lesson Entitlement and when they refer to DIFFERENT Lesson Entitlements.**

### 4.2 What the Definition Requires

An identity anchor must be able to answer, for any two observations `O₁` and `O₂` of entitlement state:

| # | Required determination |
|---|---|
| 1 | `O₁` and `O₂` are observations of **the same** entitlement — or |
| 2 | `O₁` and `O₂` are observations of **different** entitlements |
| 3 | What must remain **invariant** for sameness to hold |

**It is a relation.** It is not a magnitude, not a verdict, not a state, not a history.

### 4.3 What Identity Must NOT Be Confused With

| Concept | Why it is not identity | Corpus basis |
|---|---|---|
| **quantity** | A magnitude. C-5 is *"a computed FACT"* — a number carries no objecthood. | C-5 |
| **balance** | **C-8:** *"a lifecycle STATE, **not a creation condition**"* | C-8 |
| **calculation** | **C-4** — a governed computation; produces a number | C-4 |
| **sufficiency** | A verdict (SUFFICIENT / NOT SUFFICIENT) — **C-3 ≠ C-6** | C-3, C-6, PP-DEC-2 |
| **creation event** | A **transition** (C-7) — its occurrence presupposes an object; it does not define one | C-7 |
| **usability** | A downstream lifecycle determination — **C-7 ≠ C-9** | C-9 |
| **financial accumulation** | **C-3:** *"a financial FACT, **not an entitlement determination**"* | C-3, MP-1 |
| **lineage** | A traceability relation; presupposes identity | §18 of this artifact |
| **correlation identity** | An **integration-boundary** identification concern | Study Dues §11.3; §12 of this artifact |

### 4.4 Why the Question Survives Every Existing Decision

The corpus separates Calculation, Sufficiency, Creation, and Usability from one another. From `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §4.2:

| Separation | Violation it prevents |
|---|---|
| C-1 ≠ C-4 | *"Finance would own entitlement calculation"* |
| C-3 ≠ C-6 | *"Financial fact would determine sufficiency"* |
| C-4 ≠ C-6 | *"Calculated quantity would establish sufficiency"* |
| C-5 ≠ C-7 | *"Computed result would automatically create entitlement without governed authorization"* |

> **No separation row names an identity concept.** Every existing separation is between the concepts above the identity line. **The identity question sits outside all of them.**

### 4.5 Status of the Question

> **OPEN — NOT GOVERNED.**

**No identity anchor is established in the corpus.** See §12 for the corpus-wide verification.

---

## 5. Candidate Anchors

Six candidates. **No seventh is introduced.**

| Anchor | Candidate |
|---|---|
| **A** | **Financial Basis** |
| **B** | **Financial Contribution** |
| **C** | **Creation Event** |
| **D** | **Enrollment / Subject** |
| **E** | **Period / Offering** |
| **F** | **Composite Identity** |

### 5.1 Discipline Applied to All Six

> **The candidates are not ranked.**
>
> **No candidate is described as preferable.**
>
> **No candidate is described as superior.**
>
> **No candidate is recommended.**
>
> **No candidate is scored.**

**The analysis determines, for each candidate, what the corpus supports, what it does not establish, what it would require, and whether it is decision-ready. Nothing more.**

---

## 6. Required Analysis for Each Anchor

Thirteen determinations are made separately for each anchor, per the analysis mandate.

---

### 6.1 Anchor A — Financial Basis

**Possible semantic interpretation.** A Lesson Entitlement is identified by the Financial Basis to which its qualifying contribution relates.

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | Financial Basis is a governed cross-BC concept — **INV-18**; **G-DEC-3 = A**. Group provides the governed pricing inputs — Amount, Unit Type, Unit Quantity — **G-DEC-4 = B**. The basis is the source of **Unit Value** (Family 1 §4.2). **G-DEC-5 = A**: pricing configuration is effective-dated **and** versioned. **C-3** scopes accumulation to *"a specific Financial Basis"*. **MP-1** accumulates *"payments allocated to the same Financial Basis"*. |
| 2 | **What the corpus does not establish** | G-DEC-3, verbatim: *"**Its detailed structure, ownership boundaries within the concept, lifecycle, and delivery semantics require subsequent governance.**"* Whether V1 and V2 are **one** basis in two states or **two** bases is unstated (P-20). Whether a basis can exist without a Group pricing configuration is unstated. Whether the concept has a lifecycle identity distinct from its version state is unstated. |
| 3 | **Identity cardinality implications** | The anchor fixes **one** entitlement per Financial Basis. If one subject enrollment can hold more than one Financial Basis, the anchor yields multiple identities **without any governed rule selecting among them**; if one basis can be reached by multiple enrollments, cardinality is unaddressed. The corpus does not state whether a subject enrollment may hold multiple Financial Bases. **`OPEN — NOT GOVERNED`.** |
| 4 | **Survives a subsequent qualifying contribution?** | **Yes** — the basis is unchanged, so the anchor names the same object. **But** whether a subsequent contribution *should* address the same object is exactly the undecided question. The anchor's *survival* is structural; its *correctness* is `OPEN — NOT GOVERNED`. |
| 5 | **Survives consumption?** | **Yes** — C-8 defines balance as *"a lifecycle STATE, **not a creation condition**"*, and its cadence is *"After Creation; updated by consumption"*. A state designed to change after creation cannot destroy the identity established at creation. |
| 6 | **Survives carry-over?** | **`OPEN — NOT GOVERNED`.** Carry-over moves entitlement state across a period boundary **without a new financial contribution**. The anchor's defining entity (the Financial Basis) is a **pricing configuration**, not a period construct; whether the anchor is period-tolerant is not stated. ADR-046 §13 places carry-over *"within Enrollment boundary"* and defers period mechanics to **GD-1 (OPEN)**. **EL-DEC-1/2/3 are `[D] OPEN`.** |
| 7 | **Survives Group change?** | **Partially.** ADR-046 §13: *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment."* **Inv-5**: *"Group transfer preserves remaining entitlement."* SD-032 / **ADR-029 RATIFIED**: group transfer preserves enrollment. The **count** is preserved; **identity** is not addressed. Note the anchor's exposure: if the group change alters the **pricing configuration**, the Financial Basis the anchor names may itself change. `STUDY_DUES_SD026_..._ANALYSIS.md` §13.3 states the created entitlement is *"independent of the Group's pricing"* — **analysis-level**, not a decision record. **`PARTIALLY SUPPORTED`.** |
| 8 | **Survives Subject change?** | **`OPEN — NOT GOVERNED`**, and subject to **P-24** (§14.3). If a subject change entails a **different Financial Basis** (different subject pricing), the anchor changes. Whether it does is unstated. |
| 9 | **Survives Financial Basis version change?** | **`OPEN — NOT GOVERNED`.** This is the anchor's **most direct exposure**: if V1 and V2 are different bases, the anchor changes; if one basis in two states, it does not. **No source states which.** §11 analyses this. |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | **Partially — and only across bases.** Within one `(enrollment, basis)` pairing, the anchor **collapses** any two entitlements into one. It distinguishes two entitlements only if they relate to **different Financial Bases**. Whether one enrollment may hold multiple bases is `OPEN — NOT GOVERNED`. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **Potential transfer — `OPEN — NOT GOVERNED`.** The Financial Basis is the entity against which Finance accumulates (**MP-1**, **C-3**). Anchoring entitlement identity to it means the **financial accumulation boundary determines the entitlement object boundary**. Whether that is a legitimate shared reference or the collapse **C-3's scope limit** exists to prevent is **not established**. C-3 states accumulation is *"a financial FACT, **not an entitlement determination**"*; the barrier is a **scope limit**, not necessarily a coupling prohibition. **Recorded as a potential transfer; not resolved.** |
| 12 | **Does it require additional governance concepts?** | **Yes.** At minimum: a rule for the basis's **cross-version identity** (P-20); governance of the basis's **detailed structure** (G-DEC-3, verbatim *"require subsequent governance"*); a rule for **multiple bases per enrollment**; resolution of **EL-DEC-4** (*"Are existing entitlements affected by price changes?"*). |
| 13 | **Classification** | ### **REQUIRES ADDITIONAL GOVERNANCE** |

---

### 6.2 Anchor B — Financial Contribution

**Possible semantic interpretation.** Each qualifying contribution establishes its own entitlement identity.

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | **C-1:** a Financial Contribution is *"the monetary amount that Finance has recorded as paid toward a specific Financial Basis"* — *"a financial FACT, not a governance determination."* **INV-14:** a partial payment is a financial fact. **MP-1:** payments are accumulated. Family 1 §10 **E6**: *"Individual payments are **NOT** independently evaluated — the accumulated total is the input to the qualification predicate."* |
| 2 | **What the corpus does not establish** | That a contribution is an **entitlement-identity unit**. **C-3** explicitly forecloses the transfer: accumulation is *"a financial FACT, **not an entitlement determination**."* No source states whether a later contribution preserves or breaks identity. No governed contribution identifier exists at the entitlement layer. **E6's scope** is the **qualification predicate** — whether its non-independent-evaluation rule reaches Calculation or identity is unstated (§9.5). |
| 3 | **Identity cardinality implications** | The anchor generates **one entitlement identity per qualifying contribution** — unbounded within one basis. It requires an **aggregation rule** to produce a balance and a **selection rule** for consumption, **neither of which exists**. C-8's phrasing — *"the current number of unconsumed entitlement units **on a LessonEntitlement record**"* — is **singular**. **`OPEN — NOT GOVERNED`.** |
| 4 | **Survives a subsequent qualifying contribution?** | **No, by construction** — a later contribution produces a **different** identity. **But** the corpus supplies a **counter-signal at the sufficiency layer**: E6 states individual payments are **not independently evaluated**. That sentence's **stated scope is the qualification predicate**, not identity. **Recorded as `OPEN — NOT GOVERNED` with the counter-signal noted.** |
| 5 | **Survives consumption?** | **`OPEN — NOT GOVERNED`.** With multiple objects, consumption requires a **selection rule** (which object is decremented) that no source supplies. ADR-046 §15 **Inv-8** governs duplicate *attendance* causing duplicate *consumption* — it does not supply a selection rule across objects. |
| 6 | **Survives carry-over?** | **`OPEN — NOT GOVERNED`.** Carry-over involves **no contribution**; carried units cannot acquire a contribution-linked identity without one. **INV-07** (`STUDY_DUES_SD026_..._ANALYSIS.md` §16.1) states *"Carry-over is SEPARATE from entitlement creation"* — analysis-level. |
| 7 | **Survives Group change?** | **`OPEN — NOT GOVERNED`.** No source addresses the fate of multiple contribution-linked objects on a group transfer. ADR-046 **Inv-5** is phrased in the singular: *"Group transfer preserves remaining entitlement."* |
| 8 | **Survives Subject change?** | **`OPEN — NOT GOVERNED`.** ADR-046 **Inv-6** is singular: *"Subject change transfers applicable entitlement."* Whether a multi-object holding transfers wholesale is unstated. Subject to **P-24**. |
| 9 | **Survives Financial Basis version change?** | **`OPEN — NOT GOVERNED`.** Version-aware **evaluation** is governed **per contribution** (F1-Q5) — which the anchor accommodates naturally. Whether the resulting objects **aggregate** across versions is unstated; `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 **INV-06** requires application *"according to the applicable financial basis and period/configuration rules, without creating duplicate entitlement truth"* — analysis-level, and predicated on the identity question itself. |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | **Yes structurally — but without a governed discriminator.** The anchor separates objects by contribution. However, **no governed contribution identifier exists at the entitlement layer**, and the anchor cannot distinguish **which** object a consumption or transfer addresses. Distinguishing **cardinality** is achieved; distinguishing **individuals** is `OPEN — NOT GOVERNED`. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **YES — the most direct transfer among the six.** Under this anchor, entitlement cardinality **is** financial-fact cardinality. That is precisely the relation **C-3's scope limit** exists to prevent: *"a financial FACT, not an entitlement determination."* The mandatory separation **C-3 ≠ C-6** exists so that *"financial fact would [not] determine sufficiency"*; the accumulation-to-identity relation is an analogous determination. **Recorded; not resolved.** |
| 12 | **Does it require additional governance concepts?** | **Yes — the largest set.** An **aggregation rule**; a **consumption selection rule**; a **contribution identifier at the entitlement layer**; a **bounded-object rule**; extension of C-8, SD-022, SD-031, SD-033 to multi-object holdings; resolution of E6's scope. |
| 13 | **Classification** | ### **SEMANTICALLY INSUFFICIENTLY DEFINED** |

**Note on the quantity defect.** Under the accumulated reading of a subsequent contribution, the anchor's per-object quantities over-count: S4 (1000 → 750) yields `4 + 8 = 12` against a basis of 8. Under the incremental reading it yields `4 + 3 = 7` against a completed basis of 8. **Neither total is governed** (§9).

---

### 6.3 Anchor C — Creation Event

**Possible semantic interpretation.** Identity is established when Enrollment performs the Entitlement Creation transition.

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | **C-7:** *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy. The exact authorization condition for entitlement creation remains subject to Sufficiency / Entitlement Governance and **is not decided by this proposal**."* **Owner: Enrollment** (ADR-046 §19). **GQ-PE-1 §6.1:** precondition = *"A **SUFFICIENT** result under the ratified Family 1 predicate"*; authorization = *"The applicable Enrollment entitlement-creation policy — **not** the Calculation result."* **C-5 ≠ C-7** is a mandatory separation. |
| 2 | **What the corpus does not establish** | The **cardinality** of the transition — how many creation events occur across a contribution sequence. The **trigger**: `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §15 **Q-2** / §17 **Q-2** — *"Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact? | **OPEN**"*. Event **identity** — no source gives a creation event an identifier. Resolution of the **`or updates` branch**: C-7 admits both *establishes* and *updates*, and the corpus does not state when each applies (P-17). ADR-046 §16 lists the *"Detailed Payment → Entitlement integration contract"* as **NOT YET**. |
| 3 | **Identity cardinality implications** | One identity per creation event. **Event cardinality is undefined** because the trigger is undefined. If the transition fires once per policy evaluation, cardinality follows the evaluation cadence — itself unstated. **`OPEN — NOT GOVERNED`.** |
| 4 | **Survives a subsequent qualifying contribution?** | **`OPEN — NOT GOVERNED`.** Depends entirely on whether the later contribution triggers another event. The corpus does not state it. |
| 5 | **Survives consumption?** | **Partially — structurally yes.** A creation event produces an object **after** which C-8's cadence applies (*"After Creation; updated by consumption"*). Consumption **mutates state** on an object the event established; it does not un-establish it. **This is the anchor's strongest determinate property.** |
| 6 | **Survives carry-over?** | **`OPEN — NOT GOVERNED` — and the anchor faces a structural question.** Carry-over adds units **without** a contribution. Whether carry-over constitutes a creation event is unstated. `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 **INV-07** states *"Carry-over is SEPARATE from entitlement creation"* — **analysis-level**, in a governance analysis, not a decision record. **Recorded; not relied upon.** |
| 7 | **Survives Group change?** | **`OPEN — NOT GOVERNED`.** ADR-046 §13: *"Group transfer is within Enrollment boundary… No cross-context integration required if Enrollment owns entitlement."* No source addresses whether a group transfer triggers a creation event. §13.3 of the SD-026 analysis states the creation rule *"does NOT re-apply"* — analysis-level. |
| 8 | **Survives Subject change?** | **`OPEN — NOT GOVERNED`.** Subject to **P-24**: ADR-046 **Inv-6** says entitlement **transfers**; SD-035 (**CONFIRMED / IMPLEMENTED**) says a subject change **is a new enrollment**. If the latter governs, a creation event is implicated. **Two governed statements point in opposite directions.** |
| 9 | **Survives Financial Basis version change?** | **`OPEN — NOT GOVERNED`.** Whether a version transition triggers a creation event is unstated. **EL-DEC-4** (*"Are existing entitlements affected by price changes?"*) is `[D] OPEN`. |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | **`OPEN — NOT GOVERNED`.** Events could in principle be distinguished by their occurrence, but **no source supplies event identity**, and the anchor does not discriminate two events that fire under the same policy evaluation. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **NO — directly.** The transition is an **Enrollment** transition with an **Enrollment** owner (C-7; ADR-046 §19); its authorization is *"the applicable Enrollment entitlement-creation policy — **not** the Calculation result"* (GQ-PE-1 §6.3). **However**, the trigger may be a financial fact (§15 Q-2), and if event cardinality were to follow **financial** event cardinality, the transfer would occur **through the trigger**. That consequential risk is `OPEN — NOT GOVERNED`. |
| 12 | **Does it require additional governance concepts?** | **Yes.** A **trigger** concept; **event cardinality/identity**; resolution of the **`or updates`** branch (P-17); resolution of whether carry-over constitutes an event. |
| 13 | **Classification** | ### **REQUIRES ADDITIONAL GOVERNANCE** |

**Analytical obstacle — P-17.** C-7 describes the transition as *"establishes **or updates**"*. An anchor built on *the Creation event* must accommodate a transition that C-7 itself describes in two modes. **The `or updates` branch is not resolved by the corpus.**

---

### 6.4 Anchor D — Enrollment / Subject

**Possible semantic interpretation.** Identity is anchored to the relevant Enrollment / subject scope.

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | SD-013: *"each subject enrollment carries its own 8-lesson entitlement"*. SD-014: entitlement attaches *"not to the student globally"*. ADR-046 §15 **Inv-2**: *"Entitlement is scoped to the correct subject enrollment."* ADR-046 §13: *"Entitlement transfer follows enrollment group assignment."* `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §13 **inv 6**: *"Entitlement is scoped to subject enrollment | SD-013, SD-014 | **Enrollment determines scope independently**"*. §11.1 lists *Subject Enrollment* as a conceptually required identity, *"Why Required: Entitlement is **scoped to** subject enrollment."* |
| 2 | **What the corpus does not establish** | **Identity cardinality within the scope.** Every governing statement is a **scope** statement — the language is *"scoped to"*, not *"identified by"*. Whether **one or many** entitlements may exist within one subject enrollment is **stated nowhere**. Whether one subject enrollment may hold multiple Financial Bases is unstated. Whether the anchor survives a version change is unstated. **The anchor is not stated to be an identity rule by any source.** |
| 3 | **Identity cardinality implications** | **The anchor is cardinality-indeterminate.** It fixes a **boundary**, not a **count**. Two entitlements could both be correctly scoped to one subject enrollment, and **no source forbids it**. Conversely, the anchor does not require two. **`OPEN — NOT GOVERNED`.** |
| 4 | **Survives a subsequent qualifying contribution?** | **Yes** — the subject enrollment is unchanged, so the anchor does not vary. **This is the anchor's distinctive property: it is constant across the entire contribution sequence.** It is therefore **silent** on the GQ-PE-6 question. |
| 5 | **Survives consumption?** | **Yes** — consumption does not alter the enrollment. |
| 6 | **Survives carry-over?** | **Partially.** ADR-046 §13: *"Carry-over is within Enrollment boundary."* **Inv-7**: *"Carry-over does not lose valid remaining entitlement."* The anchor is undisturbed. But **the anchor does not discriminate** across the carry either — it neither preserves nor breaks identity in a way the corpus records. **`PARTIALLY SUPPORTED`** as to boundary; **`OPEN — NOT GOVERNED`** as to identity. |
| 7 | **Survives Group change?** | **Yes — the strongest governing support among all anchors for this dimension.** ADR-046 §13: *"Group transfer is within Enrollment boundary."* **Inv-5**: *"Group transfer preserves remaining entitlement"* (SD-031). **SD-032 / ADR-029 RATIFIED**: *"Group transfer preserves enrollment."* The enrollment is **preserved** as a matter of ratified governance, so the anchor is undisturbed. **Note:** this establishes the anchor survives; it does **not** establish that entitlement identity survives. |
| 8 | **Survives Subject change?** | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.** ADR-046 **Inv-6**: *"Subject change transfers applicable entitlement"* (**RATIFIED**); ADR-046 §13: *"Subject change is within Enrollment boundary."* **SD-035: *"Subject change = new enrollment"* — CONFIRMED / IMPLEMENTED.** If the anchor is the enrollment, and a subject change produces a **new enrollment**, the anchor **changes** — while the RATIFIED invariant says entitlement **transfers**. **Two governed statements point in opposite directions.** See §14.3 and **P-24**. **Not reconciled.** |
| 9 | **Survives Financial Basis version change?** | **`OPEN — NOT GOVERNED`.** The anchor is version-blind: it addresses subject scope, not pricing configuration. Whether identity must **also** track the version is unstated — that is precisely **Q-IA-11**. |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | ### **NO.** The anchor is **constant within one enrollment**. It therefore **collapses** any two entitlements inside one subject enrollment into a single identity **by construction**. It cannot distinguish them. It distinguishes only **across** enrollments. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **NO.** Enrollment and subject enrollment are **Enrollment-owned** (ADR-046; `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §11.1, §13 inv 2/6; §13 inv 6: *"Enrollment determines scope independently"*). **No Finance cardinality is imported.** |
| 12 | **Does it require additional governance concepts?** | **Yes.** An **identity-cardinality rule within the scope** (the missing element); resolution of the **subject-change tension** (P-24); a rule for **multiple Financial Bases per enrollment**; a rule for whether identity tracks the version. |
| 13 | **Classification** | ### **REQUIRES ADDITIONAL GOVERNANCE** |

**Critical distinction — scope ≠ identity cardinality.** This anchor has the **most** governing support and the **least** discriminating power across the scenario set in which GQ-PE-6 becomes live. Both facts are recorded. **Neither is a merit judgment.**

---

### 6.5 Anchor E — Period / Offering

**Possible semantic interpretation.** Identity is anchored to a period or offering.

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | SD-022 / SD-023: unused entitlement carries over (CONFIRMED / **RATIFICATION NEEDED**). ADR-046 §13: *"Carry-over is within Enrollment boundary. Period definition and mechanics are governed by **GD-1 (OPEN)**."* **Inv-7**: *"Carry-over does not lose valid remaining entitlement"* (SD-022, SD-023). `STUDY_DUES_SD026_..._ANALYSIS.md` §11: *"Entitlement count may vary by Group configuration inputs and period"* (INV-11). |
| 2 | **What the corpus does not establish** | **The period concept itself.** ADR-046 §13 defers *"Period definition and mechanics"* to **GD-1 (OPEN)**. `STUDY_DUES_BUSINESS_TRUTH.md:854` records GD-1 as *"Blocks outstanding, entitlement, carry-over"* — **blocking scope not decomposed.** Whether a period boundary coincides with a **Financial Basis version** boundary is unstated. **G-DEC-5** establishes **pricing** effective dating; it does not establish that pricing effective dates are period boundaries. |
| 3 | **Identity cardinality implications** | One identity per period. Since the period is undefined, cardinality is undefined. If a period is a **billing cycle**, cardinality differs from a period-as-**academic-term**. **`OPEN — NOT GOVERNED`.** |
| 4 | **Survives a subsequent qualifying contribution?** | **`OPEN — NOT GOVERNED`.** Where two contributions fall in the same period, the anchor does not vary — and is therefore **silent**, exactly as Anchor D is. Where they fall in different periods, the anchor **changes**, but the corpus does not state that they do different things. |
| 5 | **Survives consumption?** | **`OPEN — NOT GOVERNED`.** Whether consumption state resets or persists at a period boundary is unstated. |
| 6 | **Survives carry-over?** | ### **The anchor is directly implicated — and the corpus is least determinate here.** Carry-over is by definition the movement of entitlement state **across** a period boundary. Under this anchor, that movement **crosses the anchor itself**. Whether the object is the same across the boundary, or a new object at the new period's boundary, **is not stated**. `STUDY_DUES_SD026_..._ANALYSIS.md` §12.2 offers a composability reading — *"the entitlement balance in February = new period entitlement + carry-over"* — **analysis-level**, and its Session Ledger is the subject of **P-21** (§18). **`OPEN — NOT GOVERNED`.** |
| 7 | **Survives Group change?** | **`OPEN — NOT GOVERNED`.** Whether a group change mid-period affects the period anchor is unstated. |
| 8 | **Survives Subject change?** | **`OPEN — NOT GOVERNED`.** Subject to **P-24**. |
| 9 | **Survives Financial Basis version change?** | **`OPEN — NOT GOVERNED`.** Whether the pricing version boundary and the period boundary coincide is unstated. |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | **Partially — across periods only.** Within one period, the anchor collapses any two entitlements into one. Whether two entitlements in one period are possible is unstated. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **NO — directly.** The period is an academic/administration concept, not a financial one. **Indirectly:** GD-1's framing as *"billing cadence"* couples the period to a **financial** cadence, and if the period were defined by billing, the anchor would acquire a financial determination. **Recorded; not resolved.** |
| 12 | **Does it require additional governance concepts?** | **Yes — the most fundamental.** The **period concept itself** (GD-1 OPEN); a **within-period identity rule**; a rule for whether the period boundary is the version boundary; resolution of **EL-DEC-1 / EL-DEC-2 / EL-DEC-3** (all `[D] OPEN`). |
| 13 | **Classification** | ### **SEMANTICALLY INSUFFICIENTLY DEFINED** |

**Note.** This anchor's defining concept is itself **`OPEN` in the corpus**. The anchor cannot be evaluated until the period is defined.

---

### 6.6 Anchor F — Composite Identity

**Possible semantic interpretation.** Identity is defined by a governed combination of properties.

**Analysed as semantic hypotheses only. No composite is selected.**

| # | Determination | Result |
|---|---|---|
| 1 | **What the corpus explicitly supports** | **None of the composites is proposed by any source.** The only governed components available are: the **subject-enrollment scope** (SD-013 / SD-014 / ADR-046 Inv-2); the **Financial Basis** (G-DEC-3); the **enrollment** (SD-005 / ADR-029 / SD-032). ADR-046 §15 **Inv-12** — *"No second source of truth is created"* — constrains any composite to one authoritative owner. |
| 2 | **What the corpus does not establish** | **The composition rule.** No source states which properties belong in an identity tuple, how many, or in what combination. Whether the tuple includes the **Financial Basis version** is unstated. Whether it includes the **period** is unstated (and the period is `OPEN`). `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §11.3: *"The exact technical representation … is a downstream integration contract decision"* — **but that defers representation, not composition.** The composition question is semantic, not representational. |
| 3 | **Identity cardinality implications** | **Uniqueness per tuple** — cardinality is determined by the tuple's domain. Since the tuple's components are unestablished, cardinality is `OPEN — NOT GOVERNED`. |
| 4 | **Survives a subsequent qualifying contribution?** | **For `(enrollment × basis)`: yes** — the tuple is constant across the contribution sequence within one basis. The anchor therefore **collapses** multiple contributions into one identity, as Anchor A does. **`PARTIALLY SUPPORTED`.** |
| 5 | **Survives consumption?** | **Yes** — consumption alters state (C-8), not the tuple. |
| 6 | **Survives carry-over?** | **`OPEN — NOT GOVERNED`.** Depends on whether the tuple includes the **period**. If it does, carry-over crosses the tuple and the anchor changes. If it does not, the anchor survives — but then it does not discriminate at the period boundary either. |
| 7 | **Survives Group change?** | **Partially.** The enrollment component is preserved (**SD-032 / ADR-029 RATIFIED**; ADR-046 **Inv-5**). Whether the **basis** component changes with the pricing configuration is unstated. **`PARTIALLY SUPPORTED`.** |
| 8 | **Survives Subject change?** | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.** Same tension as Anchor D, sharpened: the tuple's subject/enrollment components **change** on subject change, while ADR-046 **Inv-6** says entitlement **transfers**. If the tuple is the identity, a new tuple means a **new identity**, contradicting *"transfers"*. **P-24. Not reconciled.** |
| 9 | **Survives Financial Basis version change?** | **Dependent on a single unstated parameter.** If the version **is** a tuple component → V2 is a **different** tuple → different identity **by construction**. If the version is **not** a component → the tuple is **silent** on whether V1-derived entitlement carries forward. **`OPEN — NOT GOVERNED`.** |
| 10 | **Can it distinguish two entitlements correctly within one Enrollment?** | **Partially.** For `(enrollment × basis)`: distinguishes across bases within one enrollment; **collapses** within one basis. For `(enrollment × subject × basis)`: adds subject granularity; **collapses** within a subject+basis. It cannot distinguish two entitlements related to the **same** basis within the same subject. |
| 11 | **Does it accidentally transfer Finance identity/cardinality into Enrollment?** | **Depends on composition.** If the tuple includes the **Financial Basis**, the transfer question attaches to that component exactly as in §6.1 dimension 11 — **potential transfer, `OPEN — NOT GOVERNED`**. If the tuple is `(enrollment × subject)` only, **no transfer**. **The composition rule determines the answer, and the composition rule is unestablished.** |
| 12 | **Does it require additional governance concepts?** | **Yes.** A **composition rule** (which components); resolution of **whether the version is a component** (Q-IA-11); resolution of **whether the period is a component** (Q-IA-12); plus every underlying question that the chosen components inherit (basis cross-version identity; subject-change tension). |
| 13 | **Classification** | ### **REQUIRES ADDITIONAL GOVERNANCE** |

---

### 6.7 Per-Anchor Determination Summary

| Anchor | Classification |
|---|---|
| **A** — Financial Basis | **REQUIRES ADDITIONAL GOVERNANCE** |
| **B** — Financial Contribution | **SEMANTICALLY INSUFFICIENTLY DEFINED** |
| **C** — Creation Event | **REQUIRES ADDITIONAL GOVERNANCE** |
| **D** — Enrollment / Subject | **REQUIRES ADDITIONAL GOVERNANCE** |
| **E** — Period / Offering | **SEMANTICALLY INSUFFICIENTLY DEFINED** |
| **F** — Composite Identity | **REQUIRES ADDITIONAL GOVERNANCE** |

### 6.8 Cross-Anchor Findings

| # | Finding |
|---|---|
| 1 | **No anchor has a determinate answer for the subsequent-contribution dimension.** A: `OPEN`; B: counter-signaled at the sufficiency layer (E6); C: trigger undefined; D/E: constant and therefore silent; F: depends on composition. |
| 2 | **Anchor D is the only one with explicit governing support for surviving Group change** — and the same anchor is the only one that **cannot** distinguish two entitlements within one Enrollment. |
| 3 | **Anchor B is the only one that directly transfers financial cardinality into entitlement cardinality** — and it is the one anchor whose quantity totals are defective under both quantity readings. |
| 4 | **Anchors A and F share the same version exposure** — both depend on whether V1/V2 are one entity. |
| 5 | **Anchors D and E share the same structural weakness** — both are constant across the contribution sequence and therefore silent on the GQ-PE-6 question. |
| 6 | **Every anchor requires additional governance concepts.** |

> **No anchor is selected. No anchor is ranked. No anchor is recommended.**

---

## 7. Critical Semantic Distinctions

**Preserved. Each is a mandatory separation.**

| # | Separation | Status | Basis |
|---|---|---|---|
| 1 | **Financial Contribution ≠ Entitlement Identity** | PRESERVED | C-1 defines a contribution as *"a financial FACT, not a governance determination"* |
| 2 | **Accumulated Contribution ≠ Entitlement Identity** | PRESERVED | C-3: *"a financial FACT, **not an entitlement determination**"* |
| 3 | **Calculation ≠ Entitlement Identity** | PRESERVED | C-4 produces a quantity; C-5 is *"a computed FACT"* |
| 4 | **Sufficiency ≠ Entitlement Identity** | PRESERVED | C-6 is a verdict; **C-3 ≠ C-6** is mandatory |
| 5 | **Entitlement Creation ≠ Entitlement Identity** | PRESERVED | C-7 is a **transition**; it presupposes and does not define the object |
| 6 | **Usability ≠ Entitlement Identity** | PRESERVED | C-9; **C-7 ≠ C-9** is mandatory |
| 7 | **Balance ≠ Entitlement Identity** | PRESERVED | **C-8:** *"a lifecycle STATE, **not a creation condition**"* |
| 8 | **Consumption History ≠ Entitlement Identity** | PRESERVED | C-8 cadence: *"After Creation; updated by consumption"* — consumption presupposes identity |
| 9 | **Financial accumulation identity ≠ Entitlement identity** | PRESERVED | C-3's scope limit; INV-9; INV-16 |
| 10 | **MP-1 does NOT establish entitlement cardinality** | PRESERVED | MP-1 is a **financial** accumulation invariant; it is worded entirely on the financial side |

### 7.1 The Two-Way Prohibition

> ### **The fact that payments are accumulated against a Financial Basis does NOT automatically mean entitlements merge.**
>
> ### **Likewise, a later contribution does NOT automatically mean a new entitlement.**
>
> ### **Both remain dependent on the identity decision.**

**Grounds for the first direction:**

| # | Ground | Source |
|---|---|---|
| 1 | C-3 defines accumulation as *"not an entitlement determination"* | C-3 |
| 2 | MP-1's relation is *many payments → one Financial Basis* — a **financial** relation | MP-1 |
| 3 | **INV-16** (Family 1 §3) is worded as an accumulation invariant; it makes no statement about entitlement objects | INV-16 |
| 4 | **C-3 ≠ C-6** exists so that *"financial fact would [not] determine sufficiency"* — the same protective structure applies to identity | Business Semantics §4.2 |

**Grounds for the second direction:**

| # | Ground | Source |
|---|---|---|
| 1 | **Family 1 §10 E6:** *"Individual payments are **NOT** independently evaluated — the accumulated total is the input to the qualification predicate."* The sentence's **stated scope is the predicate**; a reader might extend it to identity, **but its text does not** | E6 |
| 2 | **C-5 ≠ C-7** exists so that *"computed result would automatically create entitlement without governed authorization"* | Business Semantics §4.2 |
| 3 | **GQ-PE-1 §6.3:** *"The applicable Enrollment entitlement-creation policy — **not** the Calculation result"* | GQ-PE-1 §6.3 |
| 4 | Neither UPDATE nor NEW is selected (§2.6) | GQ-PE-6 status |

### 7.2 E6's Scope — Recorded Precisely

> **E6 governs: the qualification predicate's input is the accumulated total; individual payments are not independently evaluated *for that predicate*.**

| Question about E6's scope | Status |
|---|---|
| Does it bind the **sufficiency** predicate? | **YES** — governed |
| Does it bind **Calculation** for a subsequent contribution? | **`OPEN — NOT GOVERNED`** — the sentence's stated scope is the predicate |
| Does it bind **entitlement identity**? | **`OPEN — NOT GOVERNED`** — the sentence does not address identity |

**E6's own Governance Gap column records: *"Accumulation timing (GQ-PE-6)"*.**

---

## 8. Required Scenarios

### 8.1 Method

Ten dimensions are distinguished for every scenario:

`FC` Financial Contribution · `AC` Accumulated Contribution · `CALC` Calculation · `SUF` Sufficiency · `EC` Entitlement Creation · `ID` **Identity** · `QTY` Quantity · `BAL` Balance · `CH` Consumption History · `USB` Usability

**Marking:** `GOVERNED` = determined by ratified governance · `OPEN — NOT GOVERNED` = identity unresolved.

> **Where identity is unresolved, this artifact writes `OPEN — NOT GOVERNED`. No answer is inferred.**

**Illustrative values** (MAS-specific, per **INV-19**): Basis Amount **1750 DA**, Unit Quantity **8**, Unit Value **218.75 DA**. Proportional calculation enabled (**PC-DEC-1 = C**).

---

### 8.2 S1 — 1000 → 750

| Dim | Determination | Status |
|---|---|---|
| **FC** | 1000 · 750 | `GOVERNED` — C-1, INV-2, ADR-035 |
| **AC** | 1000 → **1750** | `GOVERNED` — MP-1, C-3, INV-16 |
| **CALC** | 4 units + 125 rem. → 8 units + 0 rem. | `GOVERNED` — C-4, C-5, PC-DEC-3, INV-7 |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` — Family 1 (`1000 >= 218.75` TRUE; `1750 >= 218.75` TRUE) |
| **EC** | Authorized for both contributions under GQ-PE-1 | `GOVERNED` as to **permission**; `OPEN — NOT GOVERNED` as to **what the second transition produces** |
| **ID** | Is the object observed at step 2 the same object as at step 1? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 4 → ? | `OPEN — NOT GOVERNED` — Q1 = 4 + 3 = **7**; Q2 = **8** |
| **BAL** | 4 → ? | `OPEN — NOT GOVERNED` — GQ-PE-8 |
| **CH** | No consumption | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` — usability policy |

**Note.** The basis is **completed** by the second contribution (1750). Remainders: `125 + 93.75` = **218.75** — **exactly one Unit Value**. The quantity readings **diverge by one unit**.

---

### 8.3 S2 — 218.75 → 218.75

| Dim | Determination | Status |
|---|---|---|
| **FC** | 218.75 · 218.75 | `GOVERNED` |
| **AC** | 218.75 → **437.50** | `GOVERNED` |
| **CALC** | 1 unit + 0 rem. → 2 units + 0 rem. | `GOVERNED` |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` — exactly at Unit Value (boundary case, Family 1 §10 **E3**) |
| **EC** | Two qualifying contributions | `GOVERNED` as to permission |
| **ID** | One object of 2, or two objects of 1? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 1 → 2 | `GOVERNED` — **both readings coincide** (remainders `0 + 0 = 0 < 218.75`) |
| **BAL** | 1 → ? | `OPEN — NOT GOVERNED` |
| **CH** | None | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Note — the granularity probe.** S2 is the **only scenario in which Quantity is fully governed while Identity is not**. Every quantity is an exact multiple of Unit Value; both readings give **2**. S2 therefore **isolates identity entirely**: the only open question is whether the count of **objects** is one or two. **S2 is the cleanest expression of the identity question in the scenario set.**

---

### 8.4 S3 — 1000 → 218.75

| Dim | Determination | Status |
|---|---|---|
| **FC** | 1000 · 218.75 | `GOVERNED` |
| **AC** | 1000 → **1218.75** | `GOVERNED` |
| **CALC** | 4 units + 125 rem. → `floor(1218.75 / 218.75)` = **5 units** + 125 rem. | `GOVERNED` |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` |
| **EC** | Existing 4 units; second contribution qualifies | `GOVERNED` as to permission |
| **ID** | Same object or a second object? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 4 → 5 | `GOVERNED` — **both readings coincide** (Q1 = `4 + floor(218.75 / 218.75)` = `4 + 1` = **5**; Q2 = `floor(1218.75 / 218.75)` = **5**; remainders `125 + 0` = **125 < 218.75**) |
| **BAL** | 4 → ? | `OPEN — NOT GOVERNED` |
| **CH** | None | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Note.** The second contribution is **exactly one Unit Value**, so the incremental reading adds exactly one unit and the readings coincide. **S3 is a controlled single-unit increment.**

---

### 8.5 S4 — 1000 → 750 (remainder crossing)

| Dim | Determination | Status |
|---|---|---|
| **FC** | 1000 · 750 | `GOVERNED` |
| **AC** | 1000 → **1750** | `GOVERNED` |
| **CALC** | 4 units + 125 rem. → **8 units + 0 rem.** | `GOVERNED` |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` |
| **EC** | Existing 4 units; second contribution qualifies | `GOVERNED` as to permission |
| **ID** | Same object, a second object, or another structure? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 4 → ? | `OPEN — NOT GOVERNED` — **Q1 = `4 + floor(750 / 218.75)` = `4 + 3` = 7; Q2 = `floor(1750 / 218.75)` = 8** |
| **BAL** | 4 → ? | `OPEN — NOT GOVERNED` |
| **CH** | None | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` |

**The remainder crossing, stated exactly.**

> Remainders: `1000 mod 218.75` = **125**; `750 mod 218.75` = **93.75**. Sum = **218.75** = **exactly one Unit Value**.
>
> Because the remainders sum to **exactly `b`**, the identity `floor(a/b) + floor(c/b) = floor((a+c)/b)` **fails by exactly one unit**. The accumulated reading yields **8**; the incremental reading yields **7**. **The basis is completed (1750) in both readings.**

**This is the canonical divergence case.** See §9.

---

### 8.6 S5 — 1750 → 218.75

| Dim | Determination | Status |
|---|---|---|
| **FC** | 1750 (full basis) · 218.75 | `GOVERNED` |
| **AC** | 1750 → **1968.75** | `GOVERNED` |
| **CALC** | 8 units + 0 rem. → **UNCAPPED: `floor(1968.75 / 218.75)` = 9 units + 0 rem.** · **CAPPED at Unit Quantity 8: 8 units + 250 DA residual** | `GOVERNED` as to arithmetic; **cap behaviour `OPEN`** |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` |
| **EC** | Existing 8 units; second contribution qualifies | `GOVERNED` as to permission |
| **ID** | Same object, a second object, or a capped structure? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 8 → 9, or 8 + 1, or 8? | `OPEN — NOT GOVERNED` |
| **BAL** | 8 → ? | `OPEN — NOT GOVERNED` |
| **CH** | None | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Corpus citation.** Family 1 §10 **E8**, verbatim: *"**Cap behavior is UNGOVERNED.** Neither capped nor uncapped is selected by this semantic check. Both are semantically coherent under Family 1. The overpayment amount (31.25 DA uncapped / 250 DA capped) and its treatment (credit, refund, excess entitlement) are **OUT OF SCOPE**."*

**Also recorded.** `I-004_GQ_PE1_DECISION_RECORD.md` §7.4 lists *"Cap or overpayment behaviour"* among what GQ-PE-1 does not decide.

> **S5 is an intersection of two open questions (identity and cap), not a dependency between them.**

---

### 8.7 S6 — 1000 → consume 2 → 500

| Dim | Determination | Status |
|---|---|---|
| **FC** | 1000 · 500 | `GOVERNED` |
| **AC** | 1000 → **1500** | `GOVERNED` |
| **CALC** | 4 units + 125 rem. → `floor(1500 / 218.75)` = **6 units** + 187.50 rem. | `GOVERNED` |
| **SUF** | SUFFICIENT → SUFFICIENT | `GOVERNED` |
| **EC** | Existing 4 units, **2 consumed**; second contribution qualifies | `GOVERNED` as to permission |
| **ID** | Does consumption change whether the second contribution addresses the same object? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 4 → 6 | `GOVERNED` — **both readings coincide** (`remainders 125 + 62.50 = 187.50 < 218.75`) |
| **BAL** | `4 − 2` = **2** → ? | `OPEN — NOT GOVERNED` |
| **CH** | **2 units consumed.** Whether that history is preserved, superseded, or unaffected by the later contribution | ### `OPEN — NOT GOVERNED` |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Notes.**

| # | Note |
|---|---|
| 1 | **The basis is NOT completed.** `1500 < 1750`. The student has consumed 2 of 4 created units while the basis remains open. |
| 2 | **The quantity question is inert in S6.** Both readings yield **6**. **S6 therefore isolates the identity question AND the consumption question from the quantity question.** |
| 3 | **This is the scenario that carries the semantic risk of §10.** |

---

### 8.8 S7 — Multiple contributions before consumption

**Illustrative configuration:** P1 = 500 · P2 = 500 · P3 = 750. (Generalizes the Business Semantics document's multi-payment scenarios.)

| Dim | Determination | Status |
|---|---|---|
| **FC** | 500 · 500 · 750 | `GOVERNED` |
| **AC** | 500 → 1000 → **1750** | `GOVERNED` |
| **CALC** | 2 units + 62.50 rem. → 4 units + 125 rem. → **8 units + 0 rem.** | `GOVERNED` per evaluation |
| **SUF** | SUFFICIENT → SUFFICIENT → SUFFICIENT | `GOVERNED` — `500 >= 218.75` is TRUE at each step |
| **EC** | Three qualifying contributions | `GOVERNED` as to permission |
| **ID** | How many objects exist after three qualifying contributions — one, two, or three? | ### `OPEN — NOT GOVERNED` |
| **QTY** | 2 → 4 → ? | `OPEN — NOT GOVERNED` |
| **BAL** | 2 → 4 → ? | `OPEN — NOT GOVERNED` |
| **CH** | None | `GOVERNED` (vacuous) |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Note — the intermediate-state problem.** At step 2, `AC = 1000` → 4 units → **SUFFICIENT** → an entitlement of 4 was authorized under **GQ-PE-1**. At step 3, `AC = 1750` → 8 units. Under a single-identity reading, the step-2 state is **transient**. Under a per-contribution reading, a **4-unit entitlement persists** and the holding is at least `4 + 3 = 7` (incremental) or `4 + 8 = 12` (accumulated).

> **The corpus does not address intermediate states.** Exposed as **Q-IA-19**. **`OPEN — NOT GOVERNED`.**

---

### 8.9 ES-1 — Consumption between contributions

| Dim | Determination | Status |
|---|---|---|
| **FC** | Two or more contributions separated by attendance events | `GOVERNED` |
| **AC** | Grows across the sequence | `GOVERNED` |
| **CALC** | Governed as to the computation; the **basis** (accumulated vs incremental) is not governed | `PARTIAL` |
| **SUF** | SUFFICIENT at each evaluation | `GOVERNED` |
| **EC** | — | `GOVERNED` as to permission |
| **ID** | Does a later contribution change the identity of an object that is already partly consumed? | ### `OPEN — NOT GOVERNED` |
| **QTY** | — | `OPEN — NOT GOVERNED` |
| **BAL** | — | `OPEN — NOT GOVERNED` |
| **CH** | Is consumption history preserved across the later contribution? Is it affected by it? | ### `OPEN — NOT GOVERNED` |
| **USB** | — | `OPEN — NOT GOVERNED` |

**Relation to S6.** ES-1 is the general pattern; **S6 is ES-1 with a specific configuration** (1000 → consume 2 → 500). Recorded separately because S6's arithmetic yields the coincidence finding while ES-1 states the general question.

**Governed consumption facts that apply here.** SD-015: *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* SD-016: EXCUSED preserves entitlement. ADR-046 §15 **Inv-3** / **Inv-4** (RATIFIED). Both SD-015 and SD-016 are **Business Truth CONFIRMED / RATIFICATION NEEDED**. **ADR-046 §17:** *"**SD-017:** Must be resolved before implementing consumption logic for ABSENT."*

---

### 8.10 ES-2 — Financial Basis V1 → Financial Basis V2

**Configuration (from Family 1 §9 F1-Q5):**

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---|---|---|---|---|
| **V1** | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | **218.75 DA** |
| **V2** | 2027-01-01 → | 2000 DA | 8 | **250 DA** |

| Dim | Determination | Status |
|---|---|---|
| **FC** | Payment 2 recorded and allocated | `GOVERNED` |
| **AC** | **Whether accumulation spans a version boundary is not stated.** MP-1 accumulates payments allocated *"to the same Financial Basis"*; whether V1 and V2 are *"the same Financial Basis"* is unaddressed. | ### `OPEN — NOT GOVERNED` |
| **CALC** | Governed **per version** — **F1-Q5:** *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution."* | `GOVERNED` for evaluation; `OPEN` for aggregation across versions |
| **SUF** | Each contribution SUFFICIENT against **its own** version's Unit Value | `GOVERNED` — F1-Q5 |
| **EC** | — | `GOVERNED` as to permission |
| **ID** | Does the V1-derived entitlement share identity with anything the V2 contribution produces? | ### `OPEN — NOT GOVERNED` |
| **QTY** | — | `OPEN — NOT GOVERNED` |
| **BAL** | — | `OPEN — NOT GOVERNED` |
| **CH** | — | `OPEN — NOT GOVERNED` |
| **USB** | — | `OPEN — NOT GOVERNED` |

---

### 8.11 Scenario Summary

| Scenario | FC | AC | CALC | SUF | EC | **ID** | QTY | BAL | CH | USB |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S2** 218.75 → 218.75 | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **GOV** | **OPEN** | GOV | **OPEN** |
| **S3** 1000 → 218.75 | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **GOV** | **OPEN** | GOV | **OPEN** |
| **S4** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S5** 1750 → 218.75 | GOV | GOV | GOV (cap OPEN) | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S6** 1000 → consume 2 → 500 | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **GOV** | **OPEN** | **OPEN** | **OPEN** |
| **S7** multiple contributions | GOV | GOV | GOV | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **ES-1** consumption between | GOV | GOV | PARTIAL | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |
| **ES-2** V1 → V2 | GOV | **OPEN** | GOV (per version) / **OPEN** (agg.) | GOV | GOV (perm.) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |

**Scenarios analyzed: 9.**

### 8.12 The Structural Finding

> ### The **Identity** column is `OPEN — NOT GOVERNED` in **all nine** scenarios — without exception.
>
> ### Every dimension to its **left** is governed. Every dimension to its **right** inherits its open status.
>
> ### The scenario set cannot be completed without the identity answer.

---

## 9. Identity vs Quantity

### 9.1 The Distinction, Preserved Explicitly

> ### **Same Identity ≠ Same Quantity.**
>
> ### **New Quantity ≠ New Identity.**

### 9.2 The S4 Distinction

```
Basis:             1750 / 8
Unit Value:        218.75

First contribution:   1000  →  4 units + 125 remainder
Second contribution:   750
```

| Reading | Computation | Result |
|---|---|---|
| **Accumulated reading** | `floor(1750 / 218.75)` | **8** |
| **Incremental reading** | `4 + floor(750 / 218.75)` = `4 + 3` | **7** |

### 9.3 The Crossing Condition

> `floor(a/b) + floor(c/b) = floor((a+c)/b)` **iff** the remainders sum to **less than** `b`.
>
> In S4 the remainders are `125` and `93.75`; their sum is **218.75** — **exactly `b`**. The identity **fails by exactly one unit**.
>
> **The two readings coincide in S2, S3, and S6** (remainders sum below `b`) and **diverge in S1 and S4**.

**Consequence:** **Where the readings coincide, the quantity question is semantically inert and the identity question stands alone.** S2 is the purest instance (§8.3). **Where they diverge (S1, S4), two open questions compound.**

### 9.4 Not Decided Here

> **This artifact does NOT decide whether the S4 result means:**
>
> - **one entitlement changing from 4 to 8**
> - **one existing entitlement plus 3 new units**
> - **multiple entitlements**
> - **another representation**

**Those are downstream governance questions. They belong to GQ-PE-6 and are `OPEN — NOT GOVERNED`.**

### 9.5 The Purpose of the S4 Analysis

> **The sole purpose of this section is to show that identity and quantity are orthogonal.**

### 9.6 The Orthogonality

```
                     IDENTITY                         QUANTITY
             (how many objects?)             (which basis: accumulated or incremental?)
                     │                                       │
           ┌─────────┴─────────┐                 ┌───────────┴───────────┐
        one object          N objects         incremental            accumulated
        (A / D / F)         (B / C)            (delta only)           (whole AC)
                     │                                       │
                     └───────────┬───────────────────────────┘
                                 │
                          FOUR COMBINATIONS
                          neither axis fixed
```

| | **Incremental** | **Accumulated** |
|---|---|---|
| **One object** | object of **7** in S4 | object of **8** in S4 |
| **N objects** | `4 + 3` = **7** in S4 | `4 + 8` = **12** in S4 |

**Determining identity does not determine quantity. Determining quantity does not determine identity.**

> **No combination is selected. No combination is ranked.**

---

## 10. Identity vs Consumption

### 10.1 The Sequence Analyzed

```
1000
  → 4 units
  → consume 2
  → balance 2
  → later contribution 500
```

**This is S6 (§8.7).**

### 10.2 The Preserved Distinction

| Concept | Definition | Source |
|---|---|---|
| **Identity** | Which object this is | `OPEN — NOT GOVERNED` |
| **Quantity** | Magnitude of the created object | Creation governed; **basis** `OPEN` |
| **Balance** | *"the current number of **unconsumed** entitlement units on a LessonEntitlement record"* | **C-8** — *"a lifecycle STATE, **not a creation condition**"* |
| **Consumption History** | The record of decrements | SD-015, SD-016, ADR-046 Inv-3/4/8 |

**C-8's structural consequence:** balance is defined **on** an entitlement record. It **presupposes** an object. **Identity is therefore logically prior to balance** — balance cannot define identity, because balance is defined in terms of an object that must already be identified.

### 10.3 The Semantic Risk — Preserved Explicitly

> ### **A recalculation from the accumulated aggregate could restore already-consumed entitlement.**

**Classification:**

> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**This observation is NOT turned into a prohibition.**

**Demonstration.** After `4 created → 2 consumed → basis completed`:

| Mechanism | Resulting balance | Restores already-consumed units? |
|---|---|---|
| Balance set to the recalculated aggregate (8) | **8** | **Yes** |
| Balance increased by the delta (4) | 6 | No |
| A second 4-unit object created | 6 | No |

**Two of three produce 6. One produces 8.** The 8 is reachable only by treating the balance as a **figure recomputed from the financial aggregate** — i.e. by letting the financial side determine the entitlement state. That is the outcome **C-3's scope limit** and the **mandatory separations** exist to prevent.

### 10.4 Verification That No Existing Source Governs Otherwise

| Candidate source | What it actually establishes | Governs the restoration question? |
|---|---|---|
| **SD-015** | PRESENT/LATE **decrements** entitlement | **No** — establishes that a decrement occurs, not that it is irreversible |
| **SD-016** | EXCUSED **preserves** entitlement | **No** |
| **C-8** | Balance is *"the current number of unconsumed entitlement units"* | **No** — a definition, not an update rule |
| **ADR-046 §15 Inv-3** | *"PRESENT/LATE consumption is represented correctly"* | **No** — a representability requirement |
| **ADR-046 §15 Inv-8** | Duplicate attendance must not cause duplicate consumption | **No** |
| **ADR-046 §15 Inv-12** | No second source of truth | **No** |
| **PC-DEC-3 / INV-7** | Floor with monetary remainder; no fractional units | **No** — does not address entitlement balance |
| **GQ-PE-1 §6.4** | Excludes *"That entitlements are usable"* and *"That entitlements survive a subsequent contribution as an update or a replacement"* | **No** — excludes them from GQ-PE-1's scope |

> **No source explicitly governs the restoration question.** The classification stands: **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.**

### 10.5 What This Section Does Not Do

> **It does NOT decide how balance must behave.**
>
> **It does NOT prohibit restoration.**
>
> **It does NOT create a new invariant.**

Declaring restoration prohibited would be creating a new governance rule — outside this artifact's authority (§1).

### 10.6 The Identity Link

> **The risk is a consequence of the identity decision.** Under a one-object identity, a recomputed aggregate balance is the natural expression and the risk is live. Under a per-contribution identity, consumption history is preserved per object and aggregate recomputation does not arise in the same form. **Which anchor applies determines which risk profile applies** — and **the anchor is `OPEN — NOT GOVERNED`.**

**Recorded. Not decided.**

---

## 11. Financial Basis Versioning

### 11.1 G-DEC-5 — Preserved

**G-DEC-5 = A (RATIFIED):** *"Pricing Configuration IS effective-dated AND versioned."*

Verbatim: *"(1) version history answering 'what changed?' and (2) effective start/end dates answering 'when does this configuration apply?'"*

**Explicit Non-Decisions (G-DEC-5):** *"does NOT decide PriceSnapshot implementation details; does NOT decide version retention policy; does NOT decide effective dating granularity."*

### 11.2 F1-Q5 — Preserved

**From `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9, verbatim:**

> *"**Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.** This is a semantic requirement of **G-DEC-5**, not a new governance concept."*
>
> *"Using V2's Unit Value (250 DA) to evaluate a contribution governed by V1 (1000 DA) would silently change the qualification result."*
>
> *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."*
>
> *"**Implementation note (OUT OF SCOPE):** The mechanism by which the applicable Financial Basis version is identified remains a **Technical Design** concern, not a semantic governance question."*

### 11.3 What Is Governed and What Is Not

| Layer | Status |
|---|---|
| Version-aware **evaluation** (which Unit Value evaluates a contribution) | ### `GOVERNED` — a semantic requirement of G-DEC-5 |
| Version-aware **aggregation** (does accumulation span a version boundary) | ### `OPEN — NOT GOVERNED` |
| Version-aware **identity** (does a V1-derived entitlement share identity with a V2 product) | ### `OPEN — NOT GOVERNED` |
| The **mechanism** identifying the applicable version | `TECHNICAL DESIGN` (F1-Q5 implementation note) |

> **This is provenance finding P-20, preserved.**

### 11.4 Not Inferred

> **This artifact does NOT infer:**
>
> - whether V1 and V2 are one identity
> - whether V1/V2 create different entitlement identities
> - whether accumulation crosses versions
> - whether carry-over crosses versions

**These remain identity governance questions: `OPEN — NOT GOVERNED`.**

### 11.5 Related Governed Register Items

| Item | Status | Source |
|---|---|---|
| **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* | **`[D] OPEN`** — informed by **G-DEC-5 (effective dating)** | G-DEC §9.4 |
| **G-DEC-3:** Financial Basis *"detailed structure… require subsequent governance"* | `OPEN` | G-DEC §4.3 |
| **G-DEC-5:** version retention policy · effective dating granularity | NOT DECIDED | G-DEC §4.5 |
| PriceSnapshot (BD-009, ADR-020 D6) | *"becomes relevant for implementation"* | G-DEC §4.5 |

> **EL-DEC-4 is directly on point and remains `[D] OPEN`. It is recorded, not resolved.**

### 11.6 ES-2 — The Anchor Exposure

**ES-2 (§8.10) is the version scenario.** Its Identity dimension is `OPEN — NOT GOVERNED` for **every** anchor (§15, *Financial Basis Version* column). **No anchor is version-determined by the corpus.**

---

## 12. Study Dues §11 Identity Finding

### 12.1 The Section Inspected

`governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11 — *"Identity and Correlation Concepts"*. **The corpus's only section explicitly titled on identity.** Its text, verbatim:

> *"The following entities must be conceptually identifiable across the Finance → Enrollment boundary:"*
>
> ### 11.1 Conceptually Required Identities
>
> | Identity | Owner | Why Required |
> |---|---|---|
> | Enrollment | Enrollment | The financial obligation is anchored to enrollment (SD-005) |
> | Subject Enrollment | Enrollment | Entitlement is scoped to subject enrollment (SD-013, SD-014) |
> | FinancialContract | Finance | The top-level financial entity |
> | Invoice | Finance | Payment is recorded against invoice (SD-008) |
> | Payment | Finance | The authoritative financial fact |
>
> ### 11.2 Important Identity Distinctions
>
> | Distinction | Source |
> |---|---|
> | Student ≠ Payer | SD-036, ADR-037 |
> | Guardian ≠ Billing Account | SD-037, ADR-037 |
>
> *"**Do NOT collapse these identities.** The financial fact is identified by enrollment, not by student. The payer is not the student. The billing account is not the guardian."*
>
> ### 11.3 Technical Payload Distinction
>
> *"This analysis identifies **conceptually required identities** — the entities that must be recognizable across the boundary. The exact technical representation (field names, types, serialization) is a downstream integration contract decision."*

### 12.2 The Five Categories Distinguished

| # | Category | Where it is defined | What it governs | Owner |
|---|---|---|---|---|
| 1 | **Correlation identity** | §11.1; §15 Q-6; §17 Q-6; §16 | What must be **recognizable across the Finance → Enrollment boundary** | Cross-boundary (Enrollment + Finance) |
| 2 | **Financial fact identity** | §11.2; §13 inv 3, inv 11; §16 | *"The financial fact is identified by **enrollment**, not by student"* | Finance records; identification by enrollment |
| 3 | **Enrollment identity** | §11.1 row 1; §13 inv 3 | *"The financial obligation is anchored to enrollment (SD-005)"* | Enrollment (SD-005) |
| 4 | **Subject enrollment scope** | §11.1 row 2; §13 inv 6 | *"Entitlement is **scoped to** subject enrollment"* | Enrollment — *"Enrollment determines scope independently"* |
| 5 | **LessonEntitlement identity** | **NOT ADDRESSED** | — | — |

### 12.3 The Finding

> ### **§11.1 enumerates five "conceptually required identities" across the Finance → Enrollment boundary.**
>
> ### **LessonEntitlement is not among them.**
>
> The list contains **Enrollment · Subject Enrollment · FinancialContract · Invoice · Payment**. The entitlement object — the object whose identity GQ-PE-6 questions — **does not appear**.

**Recorded as provenance finding P-25** (§18.7). **Not reconciled.**

### 12.4 The Two Statements That Must Not Be Transferred

#### 12.4.1 `enrollment_id`

| Field | Value |
|---|---|
| **Statement** | *"The financial fact is identified by enrollment (FinancialContract.enrollment_id)"* · *"enrollment_id is required"* |
| **Source** | §11.2 · §15 Q-6 · §16 · §17 Q-6 |
| **Grammatical subject** | **The financial fact** — not the entitlement |
| **Status of the additional identity** | §15 Q-6 / §17 Q-6: *"**PARTIALLY ANSWERED — enrollment_id is required; additional identity is DOWNSTREAM**"* |
| **Transfer into an entitlement identity rule?** | ### **NO — the corpus does not support the transfer.** |

**Grounds for refusing the transfer:**

| # | Ground |
|---|---|
| 1 | The statement's **subject is the financial fact**. Entitlement is not its subject. |
| 2 | §11.1 places *Payment* and *FinancialContract* under **Finance** ownership; the statement is about the **finance-side** entity's identification. |
| 3 | §11.3 explicitly limits the section's scope to *"the entities that must be recognizable **across the boundary**"* — an integration concern, and *"the exact technical representation … is a downstream integration contract decision."* |
| 4 | **C-3's scope limit** — accumulation is *"a financial FACT, **not an entitlement determination**"* — bars importing financial identification into entitlement semantics. |
| 5 | §17 Q-6 itself leaves *"additional identity"* **DOWNSTREAM** — i.e. expressly not established. |

#### 12.4.2 *"Entitlement is scoped to the correct subject enrollment"*

| Field | Value |
|---|---|
| **Statement** | ADR-046 §15 **Inv-2**: *"Entitlement is scoped to the correct subject enrollment"* (SD-013, SD-014) |
| **Source** | ADR-046 §15; SD-013; SD-014; §11.1 row 2; §13 inv 6 |
| **Status** | **RATIFIED** (ADR-046 Inv-2) |
| **What it establishes** | **Scope** — the boundary within which entitlement is valid |
| **What it does NOT establish** | **Identity cardinality** |
| **Automatic identity-cardinality rule?** | ### **NO — it is a scope statement.** |

**Grounds:**

| # | Ground |
|---|---|
| 1 | The governing verb is *"**scoped to**"* — a bounding relation, not an identification relation. |
| 2 | §11.1's *"Why Required"* column reads *"Entitlement is **scoped to** subject enrollment"* — the source states its own scope character. |
| 3 | §13 inv 6 adds *"Enrollment determines **scope** independently"* — the word is **scope**. |
| 4 | **Two entitlements could both be correctly scoped to one subject enrollment, and no source forbids it.** |
| 5 | ADR-046's own register does not list an identity rule; ADR-046 §16 lists the *"Detailed Payment → Entitlement integration contract"* as **NOT YET**. |

### 12.5 The Precise Formulation

> ### **`enrollment_id` identifies the financial fact. Subject-enrollment scope bounds the entitlement.**
>
> ### **Neither is an entitlement identity rule, and neither is transferred by this artifact.**

**Anchor D (§6.4) rests on the governed **scope** statement and not on an identity statement. §6.4 dimension 10 records the consequence: the anchor cannot distinguish two entitlements within one enrollment.**

---

## 13. Carry-Over

### 13.1 Preserved Governed Statements

| # | Statement | Source | Status |
|---|---|---|---|
| 1 | *"Carry-over does not lose valid remaining entitlement"* | ADR-046 §15 **Inv-7** | **RATIFIED** |
| 2 | *"Carry-over is within Enrollment boundary. **Period definition and mechanics are governed by GD-1 (OPEN).** The exact mechanism is NOT decided by ADR-046."* | ADR-046 §13 | APPROVED |
| 3 | *"Carry-over | — | **Authoritative**"* (Enrollment is authoritative for carry-over) | `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §12 | Analysis, consistent with ADR-046 |
| 4 | SD-022: Unused entitlement carries over | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 5 | SD-023: Carry-over across periods *(explicit example: 2 unused sessions carry from January to February)* | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 6 | *"That entitlements carry over, transfer, or expire (existing Enrollment lifecycle; **not altered here**)"* | `I-004_GQ_PE1_DECISION_RECORD.md` §6.4 | RATIFIED scope limit |
| 7 | *"Carry-over is SEPARATE from entitlement creation"* (INV-07) | `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 | **Analysis-level** |
| 8 | *"Carry-over | — | *"Carry-over is governed by Enrollment (ADR-046)"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §12.2 | **Analysis-level** |

### 13.2 GD-1

> ### **GD-1 remains OPEN for period mechanics.**

`STUDY_DUES_BUSINESS_TRUTH.md:854`: *"Is GD-1 (billing cadence) resolved? | **Blocks outstanding, entitlement, carry-over**"* — **blocking scope not decomposed.**

**ADR-046 §17:** *"**GD-1 (billing cadence):** Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."*

> **Note the register's own framing: an **implementation** gate. No source establishes GD-1 as a **governance** prerequisite for the identity anchor (§19.4).**

### 13.3 Not Inferred

> **This artifact does NOT infer whether carry-over:**
>
> - **preserves identity**
> - **creates new identity**
> - **transfers identity**
> - **creates a composed identity**

### 13.4 Unresolved Aspects — Classified

| # | Aspect | Classification |
|---|---|---|
| 1 | Whether carried-over units retain the identity of the entitlement they came from | ### `OPEN — NOT GOVERNED` |
| 2 | Whether carried-over units acquire a new identity | ### `OPEN — NOT GOVERNED` |
| 3 | Whether carry-over is an identity event at all | ### `OPEN — NOT GOVERNED` |
| 4 | Whether a carried-over balance is **composed** of distinct prior entitlements | ### `OPEN — NOT GOVERNED` |
| 5 | Whether identity survives the carry boundary | ### `OPEN — NOT GOVERNED` |
| 6 | Whether identity survives a period **transition** | ### `OPEN — NOT GOVERNED` |

### 13.5 The Open Registers Directly Bearing on Carry-Over

| Register item | Question | Status |
|---|---|---|
| **EL-DEC-1** | *"Is carry-over governed per institution or universally?"* | **`[D] OPEN`** |
| **EL-DEC-2** | *"Is carry-over governed per unit type?"* | **`[D] OPEN`** |
| **EL-DEC-3** | *"Is there a maximum carry-over limit?"* | **`[D] OPEN`** |
| **GD-1** | Billing cadence / period definition | **UNRESOLVED** |
| **SD-017** | ABSENT consumption | **OPEN** |

**All five are recorded. None is resolved.**

### 13.6 The Structural Observation

Carry-over is the case in which entitlement state **moves across a boundary without a new financial contribution**. That makes it the sharpest test of whether identity is anchored to **anything financial**:

| If the anchor is… | Then carry-over… |
|---|---|
| **Financial Basis** (A) | Has no new basis to anchor to; the anchor must be **re-established** at the new period's configuration, or the concept must be period-tolerant |
| **Financial Contribution** (B) | Has no new contribution; carried units cannot acquire a contribution-linked identity without one |
| **Creation Event** (C) | Raises the trigger question again — does carry-over produce a creation event? |
| **Enrollment / Subject** (D) | Is **within** the anchor, so the anchor is undisturbed — but the anchor also did not discriminate within the period |
| **Period / Offering** (E) | **Directly implicates the anchor** — carry-over crosses the period, so the anchor changes, and GD-1 leaves the period undefined |
| **Composite** (F) | Depends entirely on whether the tuple includes the period — unstated |

> **No conclusion is drawn. The table records what each anchor would have to clarify.**

### 13.7 Determination

> ### **Carry-over's effect on entitlement identity is `OPEN — NOT GOVERNED`.**
>
> ### **Neither "preserves identity" nor "creates new identity" is assumed or established.**

---

## 14. Group Change / Subject Change

### 14.1 Group Change — Governed Statements Preserved

| # | Statement | Source | Status |
|---|---|---|---|
| 1 | *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment. No cross-context integration required if Enrollment owns entitlement."* | ADR-046 §13 | APPROVED |
| 2 | *"Group transfer preserves remaining entitlement"* | ADR-046 §15 **Inv-5** (SD-031) | **RATIFIED** |
| 3 | SD-031: Group Change Transfers Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 4 | **SD-032: Group transfer preserves enrollment** | **ADR-029** | ### **CONFIRMED (RATIFIED — ADR-029)** |

> ### **The corpus contains a governed statement that group transfer preserves ENROLLMENT (SD-032 / ADR-029 — RATIFIED).**
>
> ### **The corpus contains NO governed statement that group transfer preserves ENTITLEMENT IDENTITY.**

**Corpus verification.** The governed statement is about the **enrollment** (a Finance-correlation identity per Study Dues §11.1 and §13 inv 3). The entitlement-side statements — ADR-046 **Inv-5** (*"preserves remaining entitlement"*) and SD-031 (*"transfers entitlement"*) — are phrased in the **singular** and are statements about **remaining entitlement** / **transfer**, i.e. about the **holding**, not about objecthood. **Identity preservation is not stated.**

### 14.2 Group Change — Not Inferred

> **This artifact does NOT automatically infer entitlement identity preservation from enrollment preservation.**

**Reasons:**

| # | Reason |
|---|---|
| 1 | The preserved entity is the **enrollment**, not the entitlement. |
| 2 | *"Preserves remaining entitlement"* is a statement about a **count/state**, not objecthood. |
| 3 | The corpus's entitlement-side statements are **singular in phrasing** and do not address multi-object holdings (relevant to Anchor B, §6.2 dimension 7). |
| 4 | `STUDY_DUES_SD026_..._ANALYSIS.md` §13.2–13.3 (*"transfers as-is"*, *"PRESERVED, not re-computed"*, *"independent of the Group's pricing"*) is **analysis-level**, not a decision record — **recorded with its status, not relied upon**. |

### 14.3 Subject Change — The Provenance Tension, Recorded

> ### **This artifact does NOT reconcile these sources.**
>
> ### **It does NOT modify either source.**

| Statement | Text | Source | Status |
|---|---|---|---|
| **A** | *"Subject change transfers applicable entitlement"* | ADR-046 §15 **Inv-6** (SD-033) | ### **RATIFIED** |
| **B** | *"Subject change is within Enrollment boundary. Entitlement transfer follows enrollment subject lifecycle. Price difference (SD-034) may require Finance integration. **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 §13 | APPROVED |
| **C** | SD-033: Subject Change Transfers Applicable Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| **D** | ### ***"Subject change = new enrollment"*** | `STUDY_DUES_BUSINESS_TRUTH.md` (**SD-035**) | ### **CONFIRMED (IMPLEMENTED)** |
| **E** | SD-034: subject change may require a price difference payment — *"exact mechanism is GOVERNANCE REQUIRED"* | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **GOVERNANCE REQUIRED** |

**The tension, stated exactly.**

> **A** says the entitlement **transfers** — continuity of the object across the change.
> **D** says the change **is a new enrollment** — the anchor itself is replaced.
>
> **If the entitlement's identity anchor is the enrollment, then A and D cannot both hold as stated:** a new enrollment under Anchor D yields a **new identity**, while A says the entitlement **transfers**.

| Possible reading | Consequence |
|---|---|
| *"Transfers"* means identity **follows** the change | The anchor is **not** the enrollment — transfer would otherwise be impossible |
| *"Transfers"* is a **lifecycle operation across identities** | The anchor changes; *"transfer"* is a copy/relocation |
| The two statements address **different layers** (SD-035 = the enrollment record; ADR-046 Inv-6 = entitlement state) | Neither reading is established by the corpus |

### 14.4 Subject Change — Classification

> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**Verified against the corpus:** no source establishes otherwise.

| Candidate source that might establish otherwise | What it actually establishes |
|---|---|
| ADR-046 **Inv-6** | That entitlement **transfers** — which is the statement **in tension**, not a resolution |
| ADR-046 §13 | That the change is *"within Enrollment boundary"* — a boundary statement |
| SD-033 | *"Transfers Applicable Entitlement"* — carries the same tension |
| SD-035 | *"Subject change = new enrollment"* — carries the opposite implication |
| ADR-046 §15 **Inv-12** | *"No second source of truth is created"* — constrains resolution, does not supply it |

> **The corpus does not establish otherwise. The classification stands: SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.**
>
> **Recorded as provenance finding P-24 (§18.6).**

### 14.5 Group Change — Classification

| Dimension | Classification |
|---|---|
| Entitlement **enrollment** preservation on group change | ### **GOVERNED** — SD-032 / ADR-029 RATIFIED |
| Entitlement **count** preservation on group change | **GOVERNED** — ADR-046 §15 Inv-5 (singular phrasing) |
| Entitlement **identity** preservation on group change | ### `OPEN — NOT GOVERNED` |
| Entitlement **enrollment** preservation on subject change | **`SEMANTIC RISK`** — P-24 |
| Entitlement **count** preservation on subject change | Governed for the **count** (ADR-046 Inv-6); the identity consequence is `SEMANTIC RISK` |
| Entitlement **identity** preservation on subject change | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |

---

## 15. Required Identity Anchor Matrix

### 15.1 Method

| Rows | Columns |
|---|---|
| **A** Financial Basis · **B** Financial Contribution · **C** Creation Event · **D** Enrollment / Subject · **E** Period / Offering · **F** Composite Identity | Multiple Contributions · Partial Entitlement · Subsequent Contribution · Consumption Before Contribution · Financial Basis Version · Group Change · Subject Change · Carry-over |

**Allowed classifications — these four only:**

`SUPPORTED` · `PARTIALLY SUPPORTED` · `OPEN — NOT GOVERNED` · `SEMANTIC RISK`

> **No scores are assigned. No ranking is applied. No recommendation is made. No preference language is used.**

### 15.2 The Matrix

| Anchor | Multiple Contributions | Partial Entitlement | Subsequent Contribution | Consumption Before Contribution | Financial Basis Version | Group Change | Subject Change | Carry-over |
|---|---|---|---|---|---|---|---|---|
| **A** — Financial Basis | `PARTIALLY SUPPORTED` | `SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **B** — Financial Contribution | `PARTIALLY SUPPORTED` | `SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **C** — Creation Event | `PARTIALLY SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **D** — Enrollment / Subject | `SUPPORTED` | `SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `SUPPORTED` | `SEMANTIC RISK` | `PARTIALLY SUPPORTED` |
| **E** — Period / Offering | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **F** — Composite Identity | `PARTIALLY SUPPORTED` | `SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `SEMANTIC RISK` | `OPEN — NOT GOVERNED` |

### 15.3 Cell Justifications

#### `SUPPORTED` cells

| Cell | Justification |
|---|---|
| **A** × Partial Entitlement | **GQ-PE-1 RATIFIED** removes the categorical exclusion of partial contributions; Family 1 is a floor, not a completeness test |
| **B** × Partial Entitlement | Same governing basis |
| **D** × Multiple Contributions | SD-013 / SD-014 / ADR-046 §15 Inv-2 govern the **scope**; multiple contributions fall within one subject enrollment |
| **D** × Partial Entitlement | Same |
| **D** × Group Change | **SD-032 / ADR-029 RATIFIED:** group transfer preserves enrollment. ADR-046 §13: *"Group transfer is within Enrollment boundary."* |
| **F** × Partial Entitlement | The tuple includes the governed scope component |

#### `PARTIALLY SUPPORTED` cells

| Cell | Justification | What is missing |
|---|---|---|
| **A** × Multiple Contributions | MP-1 / C-3 govern accumulation **per basis** — the anchor aligns with C-3's own scope | Whether they address **one** entitlement |
| **A** × Subsequent Contribution | The basis is unchanged, so a later contribution targets a basis the anchor already covers | Whether the object is the same; and E6's scope-limited counter-signal |
| **A** × Group Change | ADR-046 Inv-5 preserves the **count**; SD-026 analysis §13.3 (analysis-level) adds *"independent of the Group's pricing"* | Whether **identity** is preserved; whether the basis itself changes with the pricing configuration |
| **B** × Multiple Contributions | Structurally compatible with C-3's scope limit | No governing support; the anchor is a structural reading |
| **C** × Multiple Contributions | C-7 is the governed transition | C-7's cardinality and trigger are unstated |
| **C** × Partial Entitlement | C-7's precondition is the Family 1 SUFFICIENT verdict (GQ-PE-1 §6.1) | Whether the transition fires per contribution |
| **C** × Consumption Before Contribution | A creation event producing a second object leaves the first object's history intact | Whether a later event occurs at all |
| **D** × Carry-over | ADR-046 §13: carry-over is *"within Enrollment boundary"*; **Inv-7** preserves remaining entitlement | Whether identity survives the carry |
| **F** × Multiple Contributions | The (enrollment × basis) tuple is constant across the sequence | Authority: the tuple is constructive, not proposed by any source |
| **F** × Subsequent Contribution | Same | Same |
| **F** × Group Change | The enrollment component is preserved (SD-032 RATIFIED) | Whether the basis component changes with the pricing configuration |

#### `OPEN — NOT GOVERNED` cells

The remainder of the matrix. In each case the corpus does not determine the identity consequence for that anchor × dimension pairing. **The corpus is silent; no result is inferred.**

#### `SEMANTIC RISK` cells

| Cell | Justification |
|---|---|
| **D** × Subject Change | **P-24.** ADR-046 §15 **Inv-6** (RATIFIED) and SD-033 say entitlement **transfers**; **SD-035** (*"Subject change = new enrollment"* — CONFIRMED / **IMPLEMENTED**) says the enrollment itself is new. Under Anchor D the anchor changes, contradicting *"transfers"*. **Two governed statements point in opposite directions.** |
| **F** × Subject Change | Same tension, sharpened: the tuple's subject/enrollment components change while ADR-046 Inv-6 says entitlement **transfers**. |

### 15.4 Matrix Observations

| # | Observation |
|---|---|
| 1 | **No anchor is `SUPPORTED` across all eight columns.** |
| 2 | **Row D** and **Row F** contain the most `SUPPORTED` / `PARTIALLY SUPPORTED` cells | This is a **coverage** property of the corpus, not a merit determination |
| 3 | **D and F are the only rows containing `SEMANTIC RISK` cells** | The risk arises from a governed tension (**P-24**), not from the anchors' construction |
| 4 | **Row E is `OPEN — NOT GOVERNED` in all eight columns** | Its defining concept (the period) is itself `OPEN` (GD-1) |
| 5 | **The `Subsequent Contribution` column is `OPEN — NOT GOVERNED` or `PARTIALLY SUPPORTED` for every anchor** | This is the **GQ-PE-6 column** |
| 6 | **The `Financial Basis Version` column is `OPEN — NOT GOVERNED` for every anchor** | P-20 — version-aware identity is not governed |
| 7 | **The `Consumption Before Contribution` column is `OPEN — NOT GOVERNED` for four anchors and `PARTIALLY SUPPORTED` for one** | The semantic risk of §10 attaches to the **models built on** the anchors, not to the anchors themselves |

> **No cell carries a score. No anchor is ranked. No anchor is recommended. No preference is expressed.**

---

## 16. Decision Readiness

### 16.1 Method

Every anchor is classified as **DECISION-READY**, **REQUIRES ADDITIONAL GOVERNANCE**, or **SEMANTICALLY INSUFFICIENTLY DEFINED**, with the reasons stated.

> **No decision-ready option is manufactured.**

### 16.2 Anchor A — Financial Basis

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

| # | Reason |
|---|---|
| 1 | G-DEC-3 states the concept's *"detailed structure … require subsequent governance"* |
| 2 | Whether V1 and V2 are one basis or two is unstated — the anchor's most direct exposure |
| 3 | Whether one enrollment may hold multiple Financial Bases is unstated |
| 4 | **EL-DEC-4** (*"Are existing entitlements affected by price changes?"*) is `[D] OPEN` |
| 5 | A cross-version identity rule would have to be created |

### 16.3 Anchor B — Financial Contribution

**Classification: `SEMANTICALLY INSUFFICIENTLY DEFINED`**

| # | Reason |
|---|---|
| 1 | No source supports the anchor; it is a **structural reading** only |
| 2 | **C-3** expressly excludes the transfer: accumulation is *"not an entitlement determination"* |
| 3 | It would constitute the **direct transfer** of financial cardinality into entitlement cardinality (§6.2 dim. 11) |
| 4 | It requires an aggregation rule and a consumption selection rule — **neither exists** |
| 5 | Its quantity totals are defective under **both** readings in S1 and S4 |
| 6 | **E6** supplies a scope-limited counter-signal at the sufficiency layer |
| 7 | Its objects have **no governed discriminator**, so it cannot distinguish individuals |

### 16.4 Anchor C — Creation Event

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

| # | Reason |
|---|---|
| 1 | The **trigger** is undefined — `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §15 Q-2 / §17 Q-2: **OPEN** |
| 2 | Event **cardinality** is unstated |
| 3 | Event **identity** is unstated |
| 4 | **C-7 admits *"establishes **or updates**"*** — the anchor's central term is unqualified (**P-17**) |
| 5 | Whether carry-over constitutes a creation event is unstated (INV-07 is analysis-level) |
| 6 | ADR-046 §16 lists the Payment → Entitlement integration contract as **NOT YET** |

### 16.5 Anchor D — Enrollment / Subject

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

| # | Reason |
|---|---|
| 1 | **The governing statements are scope statements, not identity statements** — *"scoped to"*, *"Enrollment determines scope independently"* (§12.4.2) |
| 2 | **Identity cardinality within the scope is stated nowhere** |
| 3 | **The anchor is constant across S1–S7 and ES-1** — it does not discriminate within the scenario set in which GQ-PE-6 becomes live |
| 4 | It **cannot distinguish two entitlements within one Enrollment** by construction (§6.4 dim. 10) |
| 5 | **Subject change is `SEMANTIC RISK`** (**P-24**) |
| 6 | Whether identity tracks the Financial Basis version is unstated |

### 16.6 Anchor E — Period / Offering

**Classification: `SEMANTICALLY INSUFFICIENTLY DEFINED`**

| # | Reason |
|---|---|
| 1 | **The anchor's defining concept is itself `OPEN`** — ADR-046 §13: *"Period definition and mechanics are governed by GD-1 (**OPEN**)"* |
| 2 | `STUDY_DUES_BUSINESS_TRUTH.md:854` records GD-1 as *"Blocks outstanding, entitlement, carry-over"* — **blocking scope not decomposed** |
| 3 | **EL-DEC-1 / EL-DEC-2 / EL-DEC-3** are all `[D] OPEN` |
| 4 | Whether the period boundary coincides with the Financial Basis version boundary is unstated |
| 5 | The anchor **crosses itself** at carry-over, its sharpest case |

### 16.7 Anchor F — Composite Identity

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

| # | Reason |
|---|---|
| 1 | **No source proposes any composite** |
| 2 | The **composition rule** — which components, how many — is unstated |
| 3 | Whether the **version** is a component is unstated (**Q-IA-11**) |
| 4 | Whether the **period** is a component is unstated (**Q-IA-12**) |
| 5 | **Subject change is `SEMANTIC RISK`** (**P-24**) |
| 6 | It inherits every underlying open question of whichever components it adopts |

### 16.8 Readiness Summary

| Anchor | Classification |
|---|---|
| **A** — Financial Basis | `REQUIRES ADDITIONAL GOVERNANCE` |
| **B** — Financial Contribution | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **C** — Creation Event | `REQUIRES ADDITIONAL GOVERNANCE` |
| **D** — Enrollment / Subject | `REQUIRES ADDITIONAL GOVERNANCE` |
| **E** — Period / Offering | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **F** — Composite Identity | `REQUIRES ADDITIONAL GOVERNANCE` |

| Classification | Count |
|---|---|
| `DECISION-READY` | **0** |
| `REQUIRES ADDITIONAL GOVERNANCE` | **4** |
| `SEMANTICALLY INSUFFICIENTLY DEFINED` | **2** |

### 16.9 The Explicit Statement

> ### **ALL SIX ANCHORS REQUIRE ADDITIONAL GOVERNANCE.**
>
> ### **`DECISION-READY` : ZERO.**
>
> ### **No anchor is manufactured as decision-ready.**
>
> ### **No anchor is selected. No anchor is ranked. No anchor is recommended.**

---

## 17. Required Governance Questions

### 17.1 The Fifteen Required Questions

| ID | Question | Classification | Status | Corpus basis |
|---|---|---|---|---|
| **Q-IA-01** | **What is the identity anchor?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §4.5; §12.3 — no anchor established |
| **Q-IA-02** | **What is the identity cardinality within one subject enrollment?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §6.4 dim. 3; §12.4.2 — scope is governed, cardinality is not |
| **Q-IA-03** | **Does a subsequent qualifying contribution preserve identity?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §6 anchor dim. 4; §8 S1–S7 |
| **Q-IA-04** | **Can one entitlement receive multiple contributions?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §7.1; §8 S1/S4/S7 |
| **Q-IA-05** | **Can multiple entitlements exist for one Financial Basis?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §6.1 dim. 3; §8 S7 |
| **Q-IA-06** | **Does consumption preserve identity?** | **SEMANTIC / LIFECYCLE GOVERNANCE** | **PARTIAL** — **C-8** establishes balance as a lifecycle state *"not a creation condition"*, and its cadence is *"updated by consumption"*; SD-015 / SD-016 govern the decrement. Whether identity is **otherwise** affected is `OPEN — NOT GOVERNED`. | C-8; SD-015; SD-016; ADR-046 Inv-3/4 |
| **Q-IA-07** | **Does carry-over preserve identity?** | **LIFECYCLE GOVERNANCE** | ### `OPEN — NOT GOVERNED` | §13.4; EL-DEC-1/2/3; GD-1 |
| **Q-IA-08** | **Does Group change preserve identity?** | **LIFECYCLE GOVERNANCE** | **PARTIAL** — SD-032 / **ADR-029 RATIFIED** preserve the **enrollment**; ADR-046 **Inv-5** preserves the **count**. **Identity is not addressed.** | SD-031; SD-032; ADR-046 §13, Inv-5 |
| **Q-IA-09** | **Does Subject change preserve identity?** | **LIFECYCLE GOVERNANCE** | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** | §14.3; **P-24** |
| **Q-IA-10** | **Does Financial Basis version change preserve identity?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §11.3; **P-20**; **EL-DEC-4** `[D] OPEN` |
| **Q-IA-11** | **Does identity include Financial Basis version?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §6.6 dim. 9; §11.4 |
| **Q-IA-12** | **Does identity include period?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | §6.5; GD-1 `OPEN` |
| **Q-IA-13** | **What is the relationship between identity and quantity?** | **SEMANTIC** | **PARTIAL** — **ORTHOGONAL.** §9.6 demonstrates four independent combinations across two axes. The **quantity basis** (accumulated vs incremental) is `OPEN — NOT GOVERNED`; the relation between the axes is not. | §9; C-4; C-5; PC-DEC-3 |
| **Q-IA-14** | **What is the relationship between identity and balance?** | **SEMANTIC** | **PARTIAL** — **DISTINCT, AND IDENTITY IS LOGICALLY PRIOR.** C-8 defines balance as *"a lifecycle STATE, **not a creation condition**"*, and defines it *"on a LessonEntitlement record"* — balance presupposes an identified object. The **balance update rule** is `OPEN — NOT GOVERNED` (GQ-PE-8). | §10.2; C-8; GQ-PE-8 |
| **Q-IA-15** | **What is the relationship between identity and contribution lineage?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` — **entitlement-level lineage is NOT GOVERNED**; only **financial allocation lineage** is (C-2, SD-026-D-3, INV-11) | §18.9; C-2 |

### 17.2 Additional Questions — Directly Supported by Corpus Analysis

| ID | Question | Classification | Status | Support |
|---|---|---|---|---|
| **Q-IA-16** | **What triggers an Entitlement Creation transition when an entitlement already exists?** | **LIFECYCLE GOVERNANCE** | ### `OPEN — NOT GOVERNED` | `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §15 Q-2 / §17 Q-2, verbatim: *"Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact? \| **OPEN**"*; C-7's *"or updates"* branch |
| **Q-IA-17** | **Is the Calculation for a subsequent contribution computed over the Accumulated Contribution, or per contribution?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | **C-4** states calculation is *"from the Accumulated Contribution"*; whether that governs the **subsequent** evaluation or describes the **then-current** input is unstated. S4 diverges (7 vs 8) |
| **Q-IA-18** | **Does the accumulation rule's *"individual payments are NOT independently evaluated"* extend beyond the qualification predicate?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | **Family 1 §10 E6**, whose own Governance Gap column records *"Accumulation timing (GQ-PE-6)"*. The sentence's **stated scope is the qualification predicate** |
| **Q-IA-19** | **What becomes of an entitlement whose creation was authorized at an intermediate step?** | **SEMANTIC / LIFECYCLE GOVERNANCE** | ### `OPEN — NOT GOVERNED` | **S7** (§8.8); the Business Semantics document's multi-payment scenarios; §13.2's group-change example |
| **Q-IA-20** | **Does identity include the pricing configuration in force at creation?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | **G-DEC-4 = B** (Group owns Amount, Unit Type, Unit Quantity); **G-DEC-5 = A** (effective-dated and versioned); `STUDY_DUES_SD026_..._ANALYSIS.md` §13.3 (analysis-level): *"independent of the Group's pricing"* |
| **Q-IA-21** | **Is a mutable total-quantity property established for a created entitlement?** | **SEMANTIC** | ### `OPEN — NOT GOVERNED` | **C-8** speaks only of *"unconsumed entitlement units"*; **C-5** is the *"RESULT of Calculation"*; no source states that a created entitlement holds a mutable total |

### 17.3 Classification Summary

| Classification | Questions |
|---|---|
| **SEMANTIC** | Q-IA-01, 02, 03, 04, 05, 06\*, 10, 11, 12, 13, 14, 15, 17, 18, 19\*, 20, 21 |
| **LIFECYCLE GOVERNANCE** | Q-IA-06\*, 07, 08, 09, 16, 19\* |
| **BUSINESS GOVERNANCE** | *(none exposed at question level)* |
| **TECHNICAL DESIGN** | *(none — see §17.4)* |

\* Classified under more than one heading where the question spans layers.

**Total questions: 21.** **Unresolved: 20.** **Partially determined: 3** (Q-IA-06, Q-IA-08, Q-IA-13, Q-IA-14 — partial determinations only; each retains an unresolved core).

### 17.4 What Is Not a Technical Design Question

**None of the 21 questions is a Technical Design question.** Technical Design items in this area are separately assigned:

| Item | Assignment | Source |
|---|---|---|
| The mechanism identifying the applicable Financial Basis version | **TECHNICAL DESIGN** | F1-Q5 implementation note |
| Database schema for entitlement state | **TECHNICAL DESIGN** | ADR-046 §16 |
| Integration consistency model, sequencing, delivery, retry, idempotency | **TECHNICAL DESIGN** | ADR-046 §14; Integration Contract §16 |
| Where a Monetary Remainder is stored | **TECHNICAL DESIGN** | Dependency Map Q-11 |
| Whether an update is a mutable write or a compensating append | **TECHNICAL DESIGN** | ADR-046 §16 |

> **Technical Design is NOT AUTHORIZED (§1.4).**

### 17.5 What Is Not Exposed

Deliberately absent — exposing them would re-open settled matters:

- whether a partial contribution may create entitlement — **DECIDED (GQ-PE-1)**
- what the sufficiency predicate is — **DECIDED (GQ-PE-2 = Family 1)**
- the Unit Value derivation — **GOVERNED (Family 1 §4.2; G-DEC-2, G-DEC-4)**
- whether entitlement is scoped per subject enrollment — **GOVERNED (SD-013, SD-014, ADR-046 Inv-2)**
- whether Finance owns monetary truth — **GOVERNED (ADR-035)**
- whether Enrollment owns entitlement lifecycle — **GOVERNED (ADR-046)**

---

## 18. Provenance

### 18.1 Preservation Discipline

> **All existing provenance findings are preserved.**
>
> **None is reconciled. No source artifact is rewritten.**

### 18.2 P-14 — Sequential Interaction Model

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 |
| **Finding** | A sequential interaction model (Calculation before Sufficiency; Sufficiency directly before Usability, with no Entitlement Creation node) |
| **Why it is a contradiction** | Contradicts **SD-026-D-2 = D** and the mandatory separation **C-6 ≠ C-9** |
| **Classification** | ### **PROVENANCE CONTRADICTION** |
| **Status** | **PRESERVED — NOT RECONCILED** |

### 18.3 P-15 — `[D] BLOCKED` Sufficiency Predicate

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §11.2 — `I-004 sufficiency predicate | [D] BLOCKED` |
| **Classification** | ### **HISTORICAL** |
| **Basis** | Pre-dates the SD-026-D decision and the GQ-PE-2 ratification |
| **Status** | **PRESERVED — NOT RECONCILED** |

### 18.4 P-16 — Remainder: Accumulation vs Preservation

| Field | Value |
|---|---|
| **Source** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 — *"Financial remainder **accumulation**"* |
| **Contradiction** | **PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER** establishes **preservation**; the review text describes **accumulation** |
| **Classification** | ### **UNRESOLVED** |
| **Bears on** | Q-IA-13; C-12 |
| **Status** | **PRESERVED — NOT RECONCILED** |

### 18.5 P-17 — Maintenance Verbs

> ### **Preserved in full. This is the highest-risk misreading in the corpus.**

| # | Location | Text | Layer |
|---|---|---|---|
| 1 | **C-7** — Business Semantics §4.1 | *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy."* | **CONCEPT DEFINITION** |
| 2 | **GQ-PE-1 record §6.1** | *"Nature \| A governed transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy"* | **DECISION RECORD** |
| 3 | **ADR-046 §13** | *"The entitlement owner (Enrollment) receives a financial validity signal and **creates or maintains** entitlement."* | **APPROVED ADR** |

**Why these are transition descriptions and do NOT ratify UPDATE:**

| # | Reason | Source |
|---|---|---|
| 1 | C-7 limits its own scope: *"The exact authorization condition for entitlement creation remains subject to Sufficiency / Entitlement Governance and **is not decided by this proposal**."* | C-7 |
| 2 | GQ-PE-1 §6.4 excludes it: *"That entitlements survive a subsequent contribution **as an update or a replacement** (**GQ-PE-6 — OPEN**)"* | GQ-PE-1 §6.4 |
| 3 | GQ-PE-1 §18 item 6 records GQ-PE-6 as **OPEN** | GQ-PE-1 §18 |
| 4 | ADR-046 §16 lists *"Detailed Payment → Entitlement integration contract"* as **NOT YET** | ADR-046 §16 |
| 5 | ADR-046 §13 states the mechanism *"**is NOT decided by ADR-046**"* | ADR-046 §13 |
| 6 | ADR-046 §13 states agreement *"does NOT assume an event named `PaymentValidityConfirmed`"*; *"The exact authoritative financial fact that permits entitlement creation is a downstream decision."* | ADR-046 §13 |

> ### **Operative rule preserved:**
>
> ### **"establishes or updates" and "creates or maintains" are TRANSITION DESCRIPTIONS and do NOT ratify UPDATE.**
>
> ### **A verb is not a model.**

**Classification:** ### **PROVENANCE CONTRADICTION** · **PRESERVED — NOT RECONCILED**

### 18.6 P-18 — SD-026 OPEN vs Ratified Calculation

| Field | Value |
|---|---|
| **Source** | `STUDY_DUES_BUSINESS_TRUTH.md` (SD-026 opened) vs **C-4**, **PC-DEC-3 = C**, **PC-DEC-1 = C** |
| **Contradiction** | SD-026 records fee→entitlement mapping as **OPEN**, with an explicit prohibition: *"Do NOT introduce a formula such as `payment_amount / 1750 * 8` unless explicitly ratified later"*; RATIFIED C-4 establishes a governed calculation from the Accumulated Contribution and the applicable Group configuration |
| **Classification** | ### **UNRESOLVED** |
| **Status** | **PRESERVED — NOT RECONCILED** |

### 18.7 P-19 — Financial Accumulation Identity vs Entitlement Identity

| Field | Value |
|---|---|
| **Finding** | The relation between financial accumulation identity and entitlement identity is not established by any source |
| **Classification** | ### **UNRESOLVED SEMANTIC GAP** |
| **Status** | **PRESERVED — NOT RECONCILED.** §7 of this artifact tests and confirms the gap without closing it |

### 18.8 P-20 — Governed Version Evaluation vs Ungoverned Version Identity

| Field | Value |
|---|---|
| **Source** | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9 (F1-Q5) |
| **Finding** | Version-aware **evaluation** is governed — *"a semantic requirement of G-DEC-5, not a new governance concept"*. Version-aware **aggregation** and **identity** are not. |
| **Classification** | ### **UNRESOLVED** |
| **Status** | **PRESERVED — NOT RECONCILED.** §11 of this artifact extends it to anchor-level analysis; the `Financial Basis Version` column is `OPEN — NOT GOVERNED` for all six anchors |

### 18.9 P-21 — Session Ledger Arithmetic

| Field | Value |
|---|---|
| **Source** | `STUDY_DUES_SD026_..._ANALYSIS.md` §12.1–§12.3 |
| **Finding** | The recorded Session Ledger closes January at **3**; §12.1 states the example as **2** unused sessions; §12.4's condition (*"Remaining sessions at period end \| YES"*) points to **3**. The ledger then applies *"+2 carry-over"* on top of a balance (**11**) that already includes January's un-consumed units via the `3 + 8 = 11` roll-forward, producing **13** where either reading yields **11** (3 carried) or **10** (2 carried). |
| **Two defects** | (1) Ledger implied remainder (**3**) ≠ stated example (**2**). (2) The carry-over entry **double-counts** under the ledger's own running-wallet presentation. |
| **Classification** | ### **PROVENANCE CONTRADICTION** |
| **Scope note** | Whether the ledger is illustrative, normative, or revised in a later artifact is not stated. **This artifact does not resolve it and does not use the ledger as a source of governed semantics.** |
| **Relevance** | Its **structure** (one entry per event, with separate entries for a new-period subscription and for carry-over) is evidence bearing on composition and granularity. **Recorded as evidence, not as governance.** |
| **Status** | **PRESERVED — NOT RECONCILED** |

### 18.10 P-22 — Unit Type Configurability vs "Entitlement Is a Session Count"

| Statement | Text | Source | Status |
|---|---|---|---|
| **G-DEC-1 = C** | *"Unit type is **CONFIGURABLE** per Group … (e.g., **lesson, session, module, period, class**). **The entitlement unit type is not fixed universally.**"* | `I-004_GDEC_RATIFICATION_DECISION.md` §4.1 | ### **RATIFIED** |
| **INV-02** | *"**Entitlement is a session count, not a monetary amount**"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 | Analysis-level; source column reads *"**MAS evidence (Session Wallet)**"*; marked **MUST be preserved** |
| **INV-11** | *"Entitlement count may vary by Group configuration inputs and period (SD-024)"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 | Analysis-level |
| **§13.3** | *"the entitlement is a **SESSION COUNT** that is independent of the Group's pricing"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §13.3 | Analysis-level |

**The contradiction.** G-DEC-1 = C (**RATIFIED**) establishes that the entitlement unit type is **configurable** and explicitly enumerates **"session"** as one of several unit types. INV-02 states entitlement *"is a session count"* and marks it **MUST be preserved**. **If the unit type is configurable, "entitlement is a session count" cannot be a universal statement.**

**Corroborating entries within the same corpus:**

| Evidence | Text |
|---|---|
| G-DEC-1 Explicit Non-Decisions | *"does NOT decide unit type taxonomy"* |
| G-DEC §8 (ADR-046 impact row) | *"Unit type configurability decided; entity naming remains separate"* |
| G-DEC §8 (Business Truth row) | *"MAS-specific values remain illustrative; may require classification update"* |
| **NM-DEC-1** | *"Should 'LessonEntitlement' be renamed?"* — **`[D] OPEN`** |

**Classification:** ### **PROVENANCE CONTRADICTION** · **PRESERVED — NOT RECONCILED**

**Relevance.** The decision question is phrased in terms of *"a **Lesson** Entitlement"*. Whether "lesson"/"session" is a **stable semantic unit** or a **configured label** bears directly on how the identity anchor's unit is read. **Recorded; not resolved.**

### 18.11 P-23 — Superseded Open-Item Registers

**Several artifacts record items as unresolved that have since been decided. Historic accuracy is preserved; the records are not rewritten.**

| Artifact | Recorded as unresolved | Subsequently | Classification |
|---|---|---|---|
| `I-004_GDEC_RATIFICATION_DECISION.md` §5 rows 7–9 | *"Proportional calculation remains unresolved"* · *"SD-026-D remains unresolved"* · *"I-004 sufficiency predicate remains unresolved/blocked"* | PC-DEC-1..4 RATIFIED; SD-026-D-1..4 DECIDED; GQ-PE-2 RATIFIED | **HISTORICAL — superseded in substance** |
| Same, §9.1 | PC-DEC-1 *"[C] UNRATIFIED"*; PC-DEC-2/3/4 *"[D] OPEN"* | All four ratified | **HISTORICAL — superseded in substance** |
| Same, §9.2 | PP-DEC-1 *"[D] DEFERRED"*; PP-DEC-2/3 *"[D] OPEN"* | All three ratified | **HISTORICAL — superseded in substance** |
| Same, §9.3 | I-004-D1 *"[D] BLOCKED — SD-026-D"* | SD-026-D decided; GQ-PE-2 RATIFIED | **HISTORICAL — superseded in substance** |
| Same, §9.4 | **EL-DEC-1..4** *"[D] OPEN"* | **STILL OPEN** | ### **CURRENT — not superseded** |
| Same, §9.5 | **NM-DEC-1..3** *"[D] OPEN"* | **STILL OPEN** | ### **CURRENT — not superseded** |
| `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §14 / §15 Q-3 / §17 | *"Does partial payment create entitlement? \| **OPEN**"* | **GQ-PE-1 RATIFIED** | **HISTORICAL — superseded in substance** |
| Same, §15 Q-2 / §17 Q-2 | *"Is entitlement creation triggered by … \| **OPEN**"* | **Partially answered** (Family 1 supplies the sufficiency condition); the **trigger** remains `OPEN` | ### **PARTIALLY SUPERSEDED / PARTIALLY CURRENT** |
| Same, §15 Q-1 | *"What specific Finance fact … \| **PARTIALLY ANSWERED**"* | Family 1 supplies the predicate | **PARTIALLY SUPERSEDED** |
| Same, §15 Q-6 / §17 Q-6 | *"What correlation identity … \| **PARTIALLY ANSWERED — enrollment_id … additional identity is DOWNSTREAM**"* | **STILL CURRENT** — and does not address the entitlement identity (§12.4.1) | ### **CURRENT** |
| `STUDY_DUES_SD026_..._ANALYSIS.md` §16.2 | INV-P1…INV-P4 *"OPEN — SD-026 must decide"* | Permission and predicate decided; proportionality governed (PC-DEC-1 = C) | **HISTORICAL — superseded in substance** |
| Same, §17 / §18 | Candidate mapping models A–F with the analysis's own verdict labels | A **different model set** — fee→entitlement **mapping** models, **not** identity anchors | **HISTORICAL / CURRENT** — the verdict vocabulary applies to **its own** candidate set and does **not transfer** |

> **Note on distinct model sets in this corpus:** (1) the SD-026 analysis §17 **mapping** models; (2) the Sufficiency Predicate candidates; (3) the GQ-PE-6 preparation's **lifecycle** models; (4) the **identity anchors** of §5 here. **These are four different candidate sets. No verdict, vocabulary, or ranking transfers between them.**

**Classification:** ### **HISTORICAL — SUPERSEDED IN SUBSTANCE** · **PRESERVED — NOT RECONCILED**

### 18.12 P-24 — Subject Change: Transfer vs New Enrollment

| Statement | Text | Source | Status |
|---|---|---|---|
| **A** | *"Subject change transfers applicable entitlement"* | ADR-046 §15 **Inv-6** | ### **RATIFIED** |
| **B** | *"Subject change is within Enrollment boundary… **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 §13 | APPROVED |
| **C** | Subject Change Transfers Applicable Entitlement | SD-033 | CONFIRMED / **RATIFICATION NEEDED** |
| **D** | ### ***"Subject change = new enrollment"*** | **SD-035** | ### **CONFIRMED (IMPLEMENTED)** |

**The contradiction.** **A** says entitlement **transfers**; **D** says the change **is a new enrollment**. If the identity anchor is the enrollment, a new enrollment means a **new identity** while A says the entitlement **transfers**.

**Classification:** ### **PROVENANCE CONTRADICTION** · **PRESERVED — NOT RECONCILED**

**Relevance.** This produces the **only `SEMANTIC RISK` cells** among the anchor × dimension pairings for single-component anchors (§15.2 — D × Subject Change, F × Subject Change), and it is the basis of `SEMANTIC RISK` for **Q-IA-09**.

### 18.13 P-25 — The Identity-Titled Section Omits Entitlement Identity **(NEW)**

| Field | Value |
|---|---|
| **Source** | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11 — *"Identity and Correlation Concepts"* |
| **Finding** | §11 is the corpus's **only section explicitly titled on identity**. Its §11.1 *"Conceptually Required Identities"* table enumerates exactly **five** identities — **Enrollment · Subject Enrollment · FinancialContract · Invoice · Payment** — described as *"the entities that must be conceptually identifiable across the Finance → Enrollment boundary"*. **LessonEntitlement — the object whose identity GQ-PE-6 questions — is not among them.** |
| **Why it is a provenance finding** | The corpus's most directly relevant identity enumeration **omits the entitlement object**, while its §11.1 *"Why Required"* column cites entitlement **scope** (SD-013, SD-014) as the reason **Subject Enrollment** is required. The entitlement appears only as the **beneficiary of a scope statement**, never as an identity in its own right. |
| **Classification** | ### **UNRESOLVED — ABSENCE** |
| **Status** | **PRESERVED — NOT RECONCILED** |
| **Bearing** | Corroborates §12.3 and §4.5. **A positive identity anchor cannot be sourced from the identity-titled section.** |

### 18.14 P-26 — Citation Scope in a Duplicate-Entitlement Invariant **(NEW)**

| Field | Value |
|---|---|
| **Source** | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §13, row **9** |
| **Verbatim row** | *"\| 9 \| Payment must not create duplicate entitlement \| **SD-015 (implicit)** \| Enrollment must process idempotently \|"* |
| **Finding** | The invariant is **identity-adjacent** — it constrains how many entitlements may result from payment — but its cited Source Decision is **SD-015**, which governs **attendance consumption** (*"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented"*), **not payment**. The source column itself flags the citation as *"(implicit)"*. |
| **Also recorded** | The related invariants that **are** governed are ADR-046 §15 **Inv-8** (duplicate **attendance** must not cause duplicate consumption) and **Inv-12** (*"No second source of truth is created"*) — both RATIFIED, but neither states a payment-idempotency rule. `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 **INV-06** (*"…without creating duplicate entitlement truth"*) cites **ADR-046**, whose §16 lists the integration contract as **NOT YET**. |
| **Classification** | ### **UNRESOLVED — CITATION SCOPE** |
| **Status** | **PRESERVED — NOT RECONCILED** |
| **Bearing** | An **analysis-level** invariant bearing on entitlement multiplicity has **no ratified decision-record basis** in the corpus. Recorded so that no reader treats it as a governed constraint. **Not relied upon by this artifact.** |

### 18.15 Provenance Summary

| # | Item | Classification | Preserved |
|---|---|---|---|
| **P-14** | Sequential interaction model | **PROVENANCE CONTRADICTION** | ✅ |
| **P-15** | `[D] BLOCKED` sufficiency predicate | **HISTORICAL** | ✅ |
| **P-16** | Remainder accumulation vs preservation | **UNRESOLVED** | ✅ |
| **P-17** | Maintenance verbs — *"establishes or updates"* / *"creates or maintains"* | **PROVENANCE CONTRADICTION** | ✅ |
| **P-18** | SD-026 OPEN vs ratified calculation | **UNRESOLVED** | ✅ |
| **P-19** | Financial accumulation identity vs entitlement identity | **UNRESOLVED SEMANTIC GAP** | ✅ |
| **P-20** | Governed version evaluation vs ungoverned version identity | **UNRESOLVED** | ✅ |
| **P-21** | Session Ledger arithmetic non-conservation | **PROVENANCE CONTRADICTION** | ✅ |
| **P-22** | Unit type configurability vs *"entitlement is a session count"* | **PROVENANCE CONTRADICTION** | ✅ |
| **P-23** | Superseded open-item registers | **HISTORICAL — superseded in substance** | ✅ |
| **P-24** | Subject change: transfer vs new enrollment | **PROVENANCE CONTRADICTION** | ✅ |
| **P-25** | **Identity-titled section omits entitlement identity** | ### **UNRESOLVED — ABSENCE (NEW)** | ✅ |
| **P-26** | **Citation scope in a duplicate-entitlement invariant** | ### **UNRESOLVED — CITATION SCOPE (NEW)** | ✅ |

> ### **Thirteen provenance findings recorded. Zero reconciled. Zero source artifacts rewritten.**

---

## 19. Dependency Discipline

### 19.1 GQ-PE-6 Prerequisites

| Declared prerequisite | Required by | Status |
|---|---|---|
| **GQ-PE-1 = YES** | GQ-PE-6 §10 *"Dependencies: GQ-PE-1 = YES, MP-1 (cumulative contribution)"* | ### **SATISFIED — RATIFIED** |
| **MP-1 (cumulative contribution)** | Same | ### **SATISFIED — DECIDED (MP-1 = B)** |

> ### **GQ-PE-6 has NO unmet prerequisite.**

### 19.2 GQ-PE-6 → GQ-PE-8

| Field | Value |
|---|---|
| **From** | **GQ-PE-6** |
| **To** | **GQ-PE-8** |
| **Type** | ### **SOFT** |
| **Evidence** | GQ-PE-8's body: *"**Subsequent payment = balance may increase (GQ-PE-6)**"* |
| **Direction** | ### **GQ-PE-6 → GQ-PE-8. The reverse is not evidenced.** |
| **Source** | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` SOFT-1 |

> ### **This direction is preserved. It is NOT reversed.**

### 19.3 GQ-PE-8 Does Not Block the Identity-Anchor Decision

> ### **GQ-PE-8 does not block the identity-anchor decision.**
>
> **Nor does it block the identity-anchor preparation.**

| Ground | Evidence |
|---|---|
| 1 | The Dependency Map classifies **Q-06 (GQ-PE-6)** as **`C INDEPENDENT`** |
| 2 | Neither source lists the edge in either direction as a prerequisite |
| 3 | GQ-PE-8's own second formulation — *"Or is it tracked per-payment (each payment creates its own entitlement)?"* — **presupposes** the GQ-PE-6 answer, consistent with the established direction |

### 19.4 No New Dependency Created

> ### **No new dependency is created by this artifact.**

**Candidate dependencies tested and NOT introduced:**

| Candidate dependency | Outcome | Evidence |
|---|---|---|
| GQ-PE-8 blocks the identity anchor | **NOT ESTABLISHED** | Map classifies Q-06 as `C INDEPENDENT`; edge runs GQ-PE-6 → GQ-PE-8 |
| GD-1 blocks the identity anchor | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."* An **implementation** gate. `STUDY_DUES_BUSINESS_TRUTH.md:854` records GD-1 as *"Blocks outstanding, entitlement, carry-over"* — **blocking scope not decomposed**; no source states a **governance** prerequisite for the anchor |
| SD-026 blocks the identity anchor | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before **implementing** entitlement creation logic."* An **implementation** gate |
| Cap / over-basis blocks the identity anchor | **NOT ESTABLISHED** | E8: cap behaviour UNGOVERNED; Dependency Map Q-09: **NO EXPLICIT DEPENDENCY ESTABLISHED**. S5 is an **intersection**, not a dependency |
| Sub-threshold treatment blocks the identity anchor | **NOT ESTABLISHED** | Dependency Map Q-10: depends only on RATIFIED items |
| **EL-DEC-4** blocks the identity anchor | **NOT ESTABLISHED** | `[D] OPEN` and directly relevant (§11.5), but **no source declares an ordering** |
| **NM-DEC-1** blocks the identity anchor | **NOT ESTABLISHED** | A **naming** question (G-DEC §9.5); the identity question does not depend on the entity's name |
| SD-017 blocks the identity anchor | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before implementing consumption logic for ABSENT."* An **implementation** gate |
| Consumption (SD-015) blocks the identity anchor | **NOT ESTABLISHED** | No edge recorded. Consumption is a **specification requirement inside** the chosen anchor and the locus of the **SEMANTIC RISK** — not upstream |
| Contribution lineage blocks the identity anchor | **NOT ESTABLISHED** | Entitlement lineage is NOT GOVERNED (§12.5); no source declares it a prerequisite. It is a **consequence axis** |
| Version identity (Q-IA-11) blocks the identity anchor | **NOT ESTABLISHED** | ES-2 is a **manifestation** of the identity question, not a prerequisite |
| The identity anchor blocks GQ-PE-8 | **RECORDED AS CONSEQUENCE, NOT AS A NEW EDGE** | Consistent with the Map's existing *"supplies the mechanism Q-08 describes"* characterization |

### 19.5 Summary

> ### **GQ-PE-6 prerequisites satisfied. GQ-PE-6 → GQ-PE-8 preserved as SOFT and not reversed. GQ-PE-8 does not block the identity-anchor decision. No new dependency created.**

---

## 20. Decision Boundary

> ### **Entitlement Identity Anchor = NOT DECIDED**
>
> ### **GQ-PE-6 = OPEN**
>
> ### **UPDATE = NOT SELECTED**
>
> ### **NEW = NOT SELECTED**
>
> ### **REPLACE = NOT SELECTED**
>
> ### **GQ-PE-8 = OPEN**
>
> **No new governance decision was created.**
>
> **No lifecycle model was selected.**
>
> **No Technical Design authorization.**
>
> **No implementation authorization.**

### 20.1 What This Artifact Established

| Established (analysis) |
|---|
| The identity anchor is **not** a formally defined concept in the corpus (§4.5, §12.3, P-25) |
| Six candidate anchors analysed across thirteen determinations each (§6) |
| Ten mandatory semantic separations preserved; two-way prohibition preserved (§7) |
| Nine scenarios analysed across ten dimensions; the Identity column is `OPEN — NOT GOVERNED` in **all nine** (§8) |
| Identity and quantity are **orthogonal**; the divergence condition is stated exactly (§9) |
| The consumption-restoration risk is **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**; not prohibited (§10) |
| Version-aware evaluation is governed; version-aware identity is not (§11) |
| The corpus's identity-titled section **omits entitlement identity** (§12, P-25) |
| Carry-over's identity consequence is `OPEN — NOT GOVERNED` (§13) |
| Group change: **enrollment** preservation is RATIFIED; **identity** preservation is `OPEN — NOT GOVERNED` (§14.1) |
| Subject change: **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** (§14.4, P-24) |
| **All six anchors require additional governance; `DECISION-READY`: zero** (§16.9) |
| 21 governance questions exposed; 20 unresolved (§17) |
| 13 provenance findings recorded; zero reconciled (§18.15) |
| GQ-PE-6 prerequisites satisfied; no dependency created (§19) |

### 20.2 What This Artifact Did Not Establish

| Not established |
|---|
| Which anchor governs |
| No ranking among anchors was produced |
| UPDATE, NEW, or REPLACE |
| The identity cardinality within a scope |
| The quantity basis |
| The balance update rule |
| Version-identity behaviour |
| Carry-over identity behaviour |
| Subject-change identity behaviour |
| Group-change identity behaviour |
| Contribution lineage at the entitlement level |
| Any implementation, Technical Design, or code obligation |

### 20.3 Status

> ### **This artifact remains `PRE-DECISION — REQUIRES PROJECT OWNER DECISION` until the Project Owner explicitly chooses an identity anchor.**

---

## 21. Preservation Verification

### 21.1 Source Artifacts — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No source artifact modified | ✅ **VERIFIED** — read-only inspection throughout |
| 2 | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` unmodified | ✅ **VERIFIED** |
| 3 | `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` unmodified | ✅ **VERIFIED** |
| 4 | `I-004_GQ_PE6_DECISION_PREPARATION.md` unmodified | ✅ **VERIFIED** |
| 5 | `I-004_GQ_PE1_DECISION_RECORD.md` unmodified | ✅ **VERIFIED** |
| 6 | `I-004_GQ_PE2_DECISION_RECORD.md` unmodified | ✅ **VERIFIED** |
| 7 | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` unmodified | ✅ **VERIFIED** |
| 8 | `I-004_SD026-D_DECISION_RECORD.md` unmodified | ✅ **VERIFIED** |
| 9 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` unmodified | ✅ **VERIFIED** |
| 10 | `I-004_GDEC_RATIFICATION_DECISION.md` unmodified | ✅ **VERIFIED** |
| 11 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` unmodified | ✅ **VERIFIED** |
| 12 | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` unmodified | ✅ **VERIFIED** |
| 13 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` unmodified | ✅ **VERIFIED** |
| 14 | ADR-046 unmodified | ✅ **VERIFIED** |
| 15 | ADR-047 unmodified | ✅ **VERIFIED** |
| 16 | Study Dues governance artifacts unmodified | ✅ **VERIFIED** |
| 17 | Finance governance artifacts unmodified | ✅ **VERIFIED** |
| 18 | Integration Contract source unmodified | ✅ **VERIFIED** |
| 19 | No governance decision record changed | ✅ **VERIFIED** |
| 20 | No frozen governance artifact modified | ✅ **VERIFIED** |

### 21.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No code changed | ✅ **NONE** |
| 2 | No schema changed | ✅ **NONE** |
| 3 | No migration changed | ✅ **NONE** |
| 4 | No API changed | ✅ **NONE** |
| 5 | No UI changed | ✅ **NONE** |
| 6 | No tests changed | ✅ **NONE** |
| 7 | No ADR changed | ✅ **NONE** |
| 8 | No governance decision record changed | ✅ **NONE** |
| 9 | No existing tracked file modified to clean up unrelated issues | ✅ **NONE** |

### 21.3 Additional Preservation Statements

| # | Statement | Result |
|---|---|---|
| 1 | No anchor selected | ✅ CONFIRMED |
| 2 | No anchor ranked | ✅ CONFIRMED |
| 3 | No anchor recommended | ✅ CONFIRMED |
| 4 | No seventh anchor introduced | ✅ CONFIRMED |
| 5 | No lifecycle model selected | ✅ CONFIRMED |
| 6 | No new business rule created | ✅ CONFIRMED |
| 7 | No new entitlement lifecycle rule created | ✅ CONFIRMED |
| 8 | No dependency created | ✅ CONFIRMED |
| 9 | No ownership invented | ✅ CONFIRMED |
| 10 | No lineage requirement transferred from financial to entitlement | ✅ CONFIRMED |
| 11 | No transfer rule created | ✅ CONFIRMED |
| 12 | No period rule introduced | ✅ CONFIRMED |
| 13 | No cap rule introduced | ✅ CONFIRMED |
| 14 | The consumption risk was detected, not prohibited | ✅ CONFIRMED |
| 15 | Provenance findings recorded, not reconciled | ✅ CONFIRMED |
| 16 | Definitional gaps disclosed, not filled | ✅ CONFIRMED |
| 17 | No general software-architecture inference used to fill gaps | ✅ CONFIRMED |
| 18 | GQ-PE-8 direction preserved, not reversed | ✅ CONFIRMED |
| 19 | Only one file created (§24) | ✅ CONFIRMED |

---

## 22. Prohibited Language Sweep

### 22.1 Discipline

The generated artifact was searched for the prohibited vocabulary enumerated in §5 and §15: the superlative terms, the preference terms, and the ranking terms.

> **These terms may appear ONLY inside explicit negations describing what the artifact does NOT do.**

**Permitted negation forms used in this artifact — e.g.:**

> *"No anchor is ranked."*
>
> *"No anchor is recommended."*
>
> *"No preference is expressed."*
>
> *"No candidate is described as preferable."*

### 22.2 Result

| Finding | Result |
|---|---|
| Non-negated occurrences of the prohibited vocabulary | ### **ZERO** |
| Occurrences inside explicit negations | Reported in the creation record (§24.2) |
| Preference language used to steer the Project Owner | ### **NONE** |

### 22.3 Verification Method

Every occurrence of the prohibited vocabulary in this artifact was inspected individually and confirmed to sit inside an explicit negation of the form *"No X is Y"*, *"No X is described as Y"*, or *"not Y"*.

> **No prohibited term is used affirmatively. No term implies a preference, a ranking, a score, or a recommendation.**

---

## 23. Final Report

### 23.1 Report

| Item | Value |
|---|---|
| **Artifact path** | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` |
| **Revision** | **1.0** |
| **Status** | **`PRE-DECISION — REQUIRES PROJECT OWNER DECISION`** |
| **Decision Authority** | **Project Owner — Operative Architecture Authority** |
| **Implementation Authorization** | **`NOT AUTHORIZED`** |
| **Source corpus count** | **23 artifacts** inspected read-only, plus 4 additional consulted |
| **Anchors analyzed** | **6** — A Financial Basis · B Financial Contribution · C Creation Event · D Enrollment / Subject · E Period / Offering · F Composite Identity |
| **Scenarios analyzed** | **9** — S1, S2, S3, S4, S5, S6, S7, ES-1, ES-2 — each across **10 dimensions** (90 cells) |
| **Anchor × dimension matrix** | **48 cells** — four permitted classifications only |
| **Decision readiness** | ### **ALL SIX ANCHORS REQUIRE ADDITIONAL GOVERNANCE — `DECISION-READY`: ZERO** |
| **Governance questions count** | **21** — Q-IA-01 … Q-IA-15 (required), plus Q-IA-16 … Q-IA-21 (additional, corpus-supported). **20 unresolved.** |
| **Provenance findings count** | **13** — P-14 … P-24 preserved, plus **P-25** and **P-26** new. **Zero reconciled.** |
| **Preservation verification** | ✅ 20 source-artifact checks passed · 9 repository checks passed · 19 additional preservation statements confirmed |
| **No anchor selected** | ### ✅ **NO ANCHOR WAS SELECTED** |
| **GQ-PE-6 remains OPEN** | ### ✅ **GQ-PE-6 REMAINS OPEN** |

### 23.2 Readiness Classification

| Anchor | Classification |
|---|---|
| **A** — Financial Basis | `REQUIRES ADDITIONAL GOVERNANCE` |
| **B** — Financial Contribution | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **C** — Creation Event | `REQUIRES ADDITIONAL GOVERNANCE` |
| **D** — Enrollment / Subject | `REQUIRES ADDITIONAL GOVERNANCE` |
| **E** — Period / Offering | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **F** — Composite Identity | `REQUIRES ADDITIONAL GOVERNANCE` |

**`DECISION-READY`: 0 of 6.**

### 23.3 Core Findings

| # | Finding |
|---|---|
| 1 | **No governed identity anchor is established.** The corpus's only identity-titled section (`STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §11) enumerates five required identities and **omits the entitlement object** (**P-25**). |
| 2 | **Scope ≠ identity.** *"Entitlement is scoped to the correct subject enrollment"* (ADR-046 §15 Inv-2, **RATIFIED**) governs a **boundary**, not **cardinality**. **Two entitlements could both be correctly scoped, and no source forbids it.** |
| 3 | **`enrollment_id` identifies the financial fact — not the entitlement.** §15 Q-6 / §17 Q-6 leave *"additional identity"* expressly **DOWNSTREAM**. The transfer is refused. |
| 4 | **Financial accumulation does not establish entitlement cardinality — and a later contribution does not automatically mean a new entitlement.** Both directions are blocked (§7.1). |
| 5 | **Identity and quantity are orthogonal.** S4 diverges by one unit because remainders sum to **exactly** `b`; S2, S3, and S6 coincide. **Quantity is not the identity question.** |
| 6 | **S2 is the purest expression of the question**: quantity fully governed, identity alone open. |
| 7 | **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE:** a recalculation from the accumulated aggregate could **restore already-consumed entitlement**. Detected; **not prohibited**. |
| 8 | **Version-aware evaluation is governed; version-aware identity is not** (**P-20**). **EL-DEC-4** remains `[D] OPEN`. |
| 9 | **Group change: enrollment preservation is RATIFIED (SD-032 / ADR-029); entitlement identity preservation is `OPEN — NOT GOVERNED`.** |
| 10 | **Subject change: SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.** ADR-046 **Inv-6** (RATIFIED) says *"transfers"*; **SD-035** (CONFIRMED / **IMPLEMENTED**) says *"new enrollment"*. **P-24. Not reconciled.** |
| 11 | **Carry-over's identity consequence is `OPEN — NOT GOVERNED`** — neither preservation nor creation is assumed. |
| 12 | **Entitlement-level contribution lineage is NOT GOVERNED.** Only **financial allocation lineage** is. |
| 13 | **The Identity column is `OPEN — NOT GOVERNED` in all nine scenarios**, and is the pivot of the matrix: every dimension to its left is governed; every dimension to its right inherits its open status. |
| 14 | **All six anchors require additional governance.** No anchor is decision-ready. |

### 23.4 Closing

> ### **Entitlement Identity Anchor = NOT DECIDED**
> ### **GQ-PE-6 = OPEN**
> ### **UPDATE = NOT SELECTED**
> ### **NEW = NOT SELECTED**
> ### **REPLACE = NOT SELECTED**
> ### **GQ-PE-8 = OPEN**
>
> **No new governance decision was created.**
> **No lifecycle model was selected.**
> **No Technical Design authorization.**
> **No implementation authorization.**

> ### **The Project Owner must make the identity-anchor decision separately.**

---

## 24. Output Discipline and Creation Record

### 24.1 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_SEMANTIC_DECISION.md` | **CREATED** |
| 2 | — | **No additional file was created.** |

| Check | Result |
|---|---|
| Additional files created | ✅ **NONE** |
| Existing files modified | ✅ **NONE** |

### 24.2 Sweep Record

| # | Item | Result |
|---|---|---|
| 1 | Non-negated prohibited vocabulary | **0** |
| 2 | Negated occurrences (permitted form) | Inspected individually; all confirmed as explicit negations |
| 3 | Sections completed | **24** — §1 … §24 |

### 24.3 Status Record

| Field | Value |
|---|---|
| **Status** | **`PRE-DECISION — REQUIRES PROJECT OWNER DECISION`** |
| **Entitlement Identity Anchor** | **NOT DECIDED** |
| **GQ-PE-6** | **OPEN** |
| **Anchors selected** | **NONE** |
| **Anchors ranked** | **NONE** |
| **Anchors recommended** | **NONE** |
| **Lifecycle models selected** | **NONE** |
| **Decisions made by this document** | **NONE** |
| **Implementation authorized by this document** | **NONE** |

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `PRE-DECISION — REQUIRES PROJECT OWNER DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** `NOT AUTHORIZED`
**Entitlement Identity Anchor:** **NOT DECIDED**
**GQ-PE-6:** **OPEN**

**This artifact must not be read as selecting, ranking, or recommending any identity anchor. The Project Owner must make the identity-anchor decision separately.**
