# I-004 — GQ-PE-6 Lifecycle Decision Preparation

**Document Type:** Governance Decision Preparation
**Revision:** 1.0
**Status:** **`GOVERNANCE DECISION PREPARATION — PRE-DECISION`**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** **NOT AUTHORIZED**
**Technical Design Authorization:** **NOT AUTHORIZED**
**Created:** 2026-10-08
**Subject:** Preparation of the Project Owner decision on the lifecycle consequence of a subsequent financial contribution (GQ-PE-6)

---

## 1. Status Declaration

### 1.1 Status

> ### **`GOVERNANCE DECISION PREPARATION — PRE-DECISION`**

This artifact **prepares** a Project Owner decision. **It does not make one.**

### 1.2 What This Artifact May Decide

> ### **NOTHING.**

It prepares the Project Owner for the GQ-PE-6 lifecycle decision. It selects no model, ranks no model, and recommends no model.

### 1.3 Prohibited in This Artifact

This artifact does **NOT**:

| # | Not done |
|---|---|
| 1 | reopen the Identity Anchor decision |
| 2 | reconsider identity anchors A–F |
| 3 | create another Identity Anchor analysis |
| 4 | select UPDATE |
| 5 | select NEW |
| 6 | select REPLACE |
| 7 | select any additional lifecycle model |
| 8 | rank, score, or order the lifecycle models |
| 9 | decide GQ-PE-8 |
| 10 | decide cardinality |
| 11 | decide the quantity basis |
| 12 | decide balance representation |
| 13 | decide consumption semantics |
| 14 | decide carry-over mechanics |
| 15 | decide version lifecycle |
| 16 | decide group-change or subject-change mechanics |
| 17 | create a new lifecycle rule |
| 18 | create a new business rule |
| 19 | modify any source artifact |
| 20 | authorize Technical Design |
| 21 | authorize implementation |

### 1.4 Gap Discipline

> **Where the corpus does not establish a semantic fact, this artifact writes:**
>
> ### `OPEN — NOT GOVERNED`
>
> **No gap is filled by inference, general architectural knowledge, or assumption.**

### 1.5 Non-Inference Discipline

> **No missing semantics are inferred from general software architecture knowledge.**
>
> **The governance corpus is the sole source of truth.**
>
> **In particular, the word *"UPDATE"* is NOT read as a technical database operation (§14), and *"NEW"* is NOT read as a storage instruction (§15).**

---

## 2. Decision Question

### 2.1 The Canonical Question

> ### **"When subsequent payments complete the basis, does existing entitlement UPDATE or is a NEW entitlement created?"**

**Source:** `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` — the GQ-PE-6 definition, verbatim.

### 2.2 The Context as the Source States It

> *"**Context:** If a student pays 1000 DA, gets 4 lessons (GQ-PE-1 = YES), then pays 750 DA to complete the 1750 DA basis: Do the original 4 units remain + 4 new units are added (UPDATE)? Or is the original 4 units replaced by 8 units (REPLACE)? Or is a NEW 8-unit entitlement created alongside the 4-unit one?"*

### 2.3 What the Source States GQ-PE-6 Affects

> *"**This affects:** Entitlement balance calculation · Consumption tracking · Carry-over semantics"*

### 2.4 Declared Dependencies — Satisfied

> *"**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution)."*

| Declared dependency | Status |
|---|---|
| **GQ-PE-1 = YES** | ### **SATISFIED** — RATIFIED 2026-10-03 |
| **MP-1** | ### **SATISFIED** — DECIDED (MP-1 = B) |

> **GQ-PE-6 has no unmet prerequisite.**

### 2.5 The Three Declared Alternatives

The source names three alternatives:

| Label | Alternative |
|---|---|
| **A** | **UPDATE** — *"the original 4 units remain + 4 new units are added"* |
| **B** | **NEW** — *"a NEW 8-unit entitlement is created alongside the 4-unit one"* |
| **C** | **REPLACE** — *"the original 4 units replaced by 8 units"* |

### 2.6 Additional Candidate Models

> **The three declared alternatives are not assumed to be exhaustive.**

**Where the corpus reveals another coherent model, it is documented neutrally in §8 as an additional candidate requiring governance.** Two such candidates are documented (§8.5, §8.6). **Neither is recommended, ranked, or selected.**

### 2.7 The Question This Preparation Addresses

> ### **What happens to the entitlement state after a subsequent qualifying contribution?**

**This is a semantic question, not an arithmetic one (§6).**

---

## 3. Decision Authority

### 3.1 Authority

| Field | Value |
|---|---|
| **Decision Authority** | **Project Owner — Operative Architecture Authority** |
| **Authority basis** | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| **Decision to be made** | The GQ-PE-6 lifecycle consequence of a subsequent qualifying financial contribution |
| **Status of that decision** | ### **NOT MADE** |

### 3.2 Authority Boundary

This preparation **supports** the Project Owner's decision. **It does not exercise that authority.**

The Project Owner must make the GQ-PE-6 language-model decision separately.

### 3.3 Related Ratified Decisions — Not Reopened

| Decision | Status |
|---|---|
| **Identity Anchor = D — ENROLLMENT / SUBJECT** | ### **DECIDED / RATIFIED BY PROJECT OWNER — 2026-10-08** |
| **GQ-PE-2 = FAMILY 1** | RATIFIED |
| **GQ-PE-1 = OPTION A** | RATIFIED |
| **MP-1 = B** | DECIDED |
| **Decision 0 = PATH B** | DECIDED |

> **None is reopened by this artifact.**

---

## 4. Scope

### 4.1 In Scope

| # | In scope |
|---|---|
| 1 | The lifecycle consequence of a subsequent qualifying contribution |
| 2 | Semantic analysis of the candidate lifecycle models |
| 3 | Consuming-entitlement interaction per model |
| 4 | Cardinality implications within one Enrollment / Subject anchor |
| 5 | Consumption-history preservation per model |
| 6 | Financial Basis and version interaction |
| 7 | Group-change and subject-change interaction |
| 8 | The GQ-PE-8 questions that depend on the GQ-PE-6 result |
| 9 | Decision readiness of each candidate model |
| 10 | The governance questions required for readiness |

### 4.2 Out of Scope

| # | Out of scope |
|---|---|
| 1 | Any decision |
| 2 | Technical Design |
| 3 | Storage, schema, ORM, events, API, UI, tests |
| 4 | Implementation of any kind |
| 5 | Technical Design of any kind |
| 6 | Resolution of GQ-PE-8 |
| 7 | Resolution of cardinality |
| 8 | Resolution of the quantity basis |
| 9 | Resolution of any provenance finding |

### 4.3 Scope Boundary

> **This is semantic governance preparation only.**
>
> **No technical storage solution is proposed, described, or implied.**

---

## 5. Fixed Baseline

**Preserved. Not reopened, not modified.**

### 5.1 GQ-PE-2 = FAMILY 1 — RATIFIED

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT

where:

Unit Value = Financial Basis Amount / Unit Quantity
```

### 5.2 GQ-PE-1 = OPTION A — RATIFIED

> A qualifying partial Financial Contribution may create Lesson Entitlement **without requiring the full Financial Basis Amount to be satisfied**, under the applicable Enrollment entitlement-creation policy.

### 5.3 MP-1 = B — DECIDED

> Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

### 5.4 SD-026-D — DECIDED

| Decision | Content |
|---|---|
| **D-1** | Accumulated contribution |
| **D-2** | Contribution-first, sufficiency-independent calculation |
| **D-3** | Allocation-driven |
| **D-4** | CANCELLED as a disqualifying condition only |

### 5.5 PC-DEC-1..4 — UNCHANGED

| Decision | Content |
|---|---|
| **PC-DEC-1 = C** | Proportional calculation configurable per institution |
| **PC-DEC-2 = B** | — |
| **PC-DEC-3** | FLOOR-WITH-MONETARY-REMAINDER |
| **PC-DEC-4 = D** | NO MINIMUM PAYMENT THRESHOLD |

### 5.6 G-DEC-1..5 — UNCHANGED

| Decision | Content |
|---|---|
| **G-DEC-1 = C** | Unit type is CONFIGURABLE per Group |
| **G-DEC-2 = B** | Unit quantity is CONFIGURABLE per Group |
| **G-DEC-3 = A** | Financial Basis IS adopted as a governed concept |
| **G-DEC-4 = B** | Group owns the business pricing inputs: Amount, Unit Type, Unit Quantity |
| **G-DEC-5 = A** | Pricing Configuration IS effective-dated AND versioned |

### 5.7 PP-DEC-1..3 — UNCHANGED

| Decision | Content |
|---|---|
| **PP-DEC-1 = MODEL-C** | — |
| **PP-DEC-2 = C** | — |
| **PP-DEC-3 = C** | — |

### 5.8 Other Fixed Items

| Item | Status |
|---|---|
| **Decision 0 = PATH B** | DECIDED |
| **ADR-046** — Enrollment owns LessonEntitlement | APPROVED |
| **ADR-047** | UNCHANGED |

### 5.9 Mandatory Semantic Separation

```
Calculation
   ≠
Sufficiency
   ≠
Entitlement Creation
   ≠
Usability
```

```
Identity
   ≠
Quantity
   ≠
Balance
   ≠
Consumption History
```

### 5.10 Ownership Baseline

| Bounded Context | Owns |
|---|---|
| **Finance** | Financial Contribution · Payment Allocation · Ledger · Financial Basis · Accumulated Financial Contribution |
| **Enrollment** | entitlement policy · entitlement identity · entitlement creation · entitlement lifecycle |
| **Group** | governed pricing / session configuration |

> **Entitlement lifecycle is owned by Enrollment.** The GQ-PE-6 decision therefore sits inside the Enrollment boundary.

---

## 6. Identity Anchor Decision

### 6.1 The Decision — Recorded, Not Reopened

> ### **D — ENROLLMENT / SUBJECT**

**Formal statement, verbatim from the authoritative record:**

> ### **"The governed identity anchor of a Lesson Entitlement is the applicable Enrollment / Subject context."**

| Field | Value |
|---|---|
| **Authoritative record** | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md` |
| **Revision** | **1.0** |
| **Status** | ### **DECIDED / RATIFIED BY PROJECT OWNER** |
| **Decision date** | **2026-10-08** |
| **Decision authority** | Project Owner — Operative Architecture Authority |

### 6.2 What the Anchor Decision Resolved

| Resolved | Status |
|---|---|
| **Identity Anchor** | ### **RESOLVED — D — Enrollment / Subject** |
| **Identity Anchor sub-question of GQ-PE-6** | ### **RESOLVED** |

### 6.3 What the Anchor Decision Did Not Resolve

| Not resolved | Status |
|---|---|
| **GQ-PE-6** | ### **OPEN** |
| **Entitlement cardinality** | ### **NOT DECIDED** |
| **UPDATE / NEW / REPLACE** | ### **NOT SELECTED** |
| **Balance semantics** | **GQ-PE-8 — OPEN** |
| **Quantity basis** | `OPEN — NOT GOVERNED` |

### 6.4 The Cardinality Prohibition — Preserved

> ### **The Identity Anchor decision explicitly did NOT decide cardinality.**
>
> ### **Do NOT assume: one Enrollment / Subject = one LessonEntitlement.**

**Restated from the authoritative record, §3.2 and §21.3:**

> *"Do NOT interpret: `Enrollment / Subject = exactly one LessonEntitlement`. That is NOT decided."*

**This preparation therefore analyses both single-object and multi-object lifecycle structures as candidate semantic structures (§15, §11 of this artifact).**

### 6.5 The Anchor's Contribution to the Lifecycle Question

The anchor establishes **the context** in which "the same entitlement" versus "a different entitlement" is determined.

> **It does not establish whether a subsequent contribution addresses the same object or produces a different object within that context.**

**That is exactly the question this preparation addresses.**

### 6.6 No Reopening

> **The Identity Anchor decision is not reopened. Candidate anchors A–F are not reconsidered. No further Identity Anchor analysis is created.**

---

## 7. Business Scenario

### 7.1 The Illustrative Configuration

> **The MAS-specific example is used only as an illustrative scenario. It is not a universal formula.**
>
> **INV-19 (RATIFIED):** *"1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula."*

| Field | Value |
|---|---|
| Financial Basis Amount | **1750 DA** |
| Unit Quantity | **8 units** |
| **Unit Value** | `1750 / 8` = **218.75 DA** |
| Proportional calculation | Enabled (**PC-DEC-1 = C**) |

### 7.2 The Base Scenario

```
Payment 1:              1000 DA

Calculation:            floor(1000 / 218.75) = 4 complete units
                        monetary remainder = 125 DA

Family 1:              1000 >= 218.75  →  SUFFICIENT
                        no disqualifying fact (CANCELLED)

GQ-PE-1:                a qualified partial contribution
                        MAY create Lesson Entitlement
                        under applicable Enrollment entitlement-creation policy

Therefore:              4 Lesson Entitlement units may be created
                        under applicable Enrollment policy
```

```
Payment 2:              750 DA

Accumulated contribution:  1000 + 750 = 1750 DA

Calculation:            floor(1750 / 218.75) = 8 complete units
                        monetary remainder = 0 DA
```

### 7.3 The Unresolved Question

> ### **What happens to the entitlement state after Payment 2?**

### 7.4 The Candidate Lifecycle Interpretations

| Label | Model | The source's own statement of it |
|---|---|---|
| **A** | **UPDATE** | *"the original 4 units remain + 4 new units are added"* — the existing entitlement is updated / additively extended |
| **B** | **NEW** | *"a NEW 8-unit entitlement is created alongside the 4-unit one"* — a new entitlement is created within the same Enrollment / Subject context |
| **C** | **REPLACE** | *"the original 4 units replaced by 8 units"* — the previous entitlement representation is replaced by a new representation |

### 7.5 The Naming Discipline

> **The labels A, B, and C are LIFECYCLE model labels. They are distinct from the resolved Identity Anchor labels A–F.**
>
> **No correspondence between the two label sets exists or is implied.**

### 7.6 What Is Not Assumed

> **These are not assumed to be the only possible semantic models.**
>
> **Two additional candidates are documented in §8.5 and §8.6, derived from corpus evidence, neutrally documented, requiring governance, and not recommended.**

### 7.7 What the Scenario Does Not Settle

| Not settled by the scenario | Why |
|---|---|
| Whether 4 units remain | The lifecycle model is not selected |
| Whether the quantity becomes 8 | Lifecycle ≠ quantity (§6 of the mandate; §8.2 below) |
| Whether a second object exists | Cardinality is not decided (§11) |
| Whether history is preserved | Consumption-history semantics are not governed (§13) |
| Whether the remainder is preserved or accumulated | Preserved provenance finding **P-16** |

---

## 8. Semantic Model

### 8.1 What a Lifecycle Model Must Specify

A lifecycle model, to be evaluable, must state **what happens to the entitlement object(s)** when a subsequent qualifying contribution is processed.

| # | Required specification |
|---|---|
| 1 | Whether an object is created, altered, or superseded |
| 2 | Whether the previously existing object retains its identity |
| 3 | What happens to the object's **quantity** |
| 4 | What happens to the object's **balance** |
| 5 | What happens to **already-consumed** units |
| 6 | What happens to **consumption history** |
| 7 | Whether **multiple objects** may coexist within one Enrollment / Subject context |
| 8 | What the object's relationship to the **Financial Basis** is |
| 9 | What the object's relationship to a **Financial Basis version** is |
| 10 | What the object's **lineage** is |

### 8.2 The Mandatory Separation — Quantity ≠ Lifecycle

> ### **This separation is mandatory.**

**The arithmetic does not answer the lifecycle question.**

| The calculation `1750 / 218.75 = 8` establishes | The calculation does NOT establish |
|---|---|
| A governed **quantity result** under PC-DEC-3 | Whether the lifecycle is `4 + 4` |
| | Whether the lifecycle is `8` **replacing** `4` |
| | Whether the lifecycle is `4 + a separate 4` |
| | Whether one object or several objects carry the units |
| | Whether already-consumed units are affected |

> ### **Do NOT collapse: `Calculation → Lifecycle`.**

**Formal statement:**

> **Calculation provides a governed quantity result. GQ-PE-6 governs what happens to the entitlement object(s). These are different questions, answered by different governance.**

### 8.3 A Second, Independent Open Input — Preserved

> **The quantity basis for a subsequent contribution is itself `OPEN — NOT GOVERNED`.**

| Reading | Computation at Payment 2 | Result |
|---|---|---|
| **Accumulated** | `floor(1750 / 218.75)` | **8 units** |
| **Incremental** | `floor(1000 / 218.75) + floor(750 / 218.75)` = `4 + 3` | **7 units** |

**Preserved from prior artifacts.** The floor computation is governed (PC-DEC-3); the determination of **which contribution total is the input** to a subsequent calculation is not.

> **Two independent open questions therefore compound in every scenario below:**
>
> 1. **Which quantity reading applies?** (`OPEN — NOT GOVERNED`)
> 2. **Which lifecycle model applies?** (**GQ-PE-6 — OPEN**)
>
> **Neither is resolved here. Both are held open through every analysis.**

### 8.4 Model A — UPDATE

**Candidate semantic statement.** The existing entitlement remains the same governed object and its governed quantity / balance changes.

**Anchoring in the corpus.**

| Evidence | Source | Status |
|---|---|---|
| **C-7**: *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy"* | Business Semantics §4.1 | Concept definition — **transition description, not a ratification (P-17)** |
| **GQ-PE-1 §6.1**: *"A governed transition that **establishes or updates** LessonEntitlement…"* | GQ-PE-1 record | Decision record — **transition description (P-17)** |
| **ADR-046 §13**: *"…and **creates or maintains** entitlement"* | ADR-046 | Approved ADR — **transition description (P-17)** |
| **GQ-PE-1 §6.4** excludes: *"That entitlements survive a subsequent contribution **as an update or a replacement** (**GQ-PE-6 — OPEN**)"* | GQ-PE-1 record | Explicit exclusion |

> ### **P-17 is preserved in full: the maintenance verbs are TRANSITION DESCRIPTIONS and do NOT independently ratify UPDATE.**

**What would require additional governance to make UPDATE precise** — enumerated in §14.

### 8.5 Model B — NEW

**Candidate semantic statement.** A subsequent contribution creates a distinct LessonEntitlement object within the same Enrollment / Subject anchor.

**Anchoring in the corpus.** **No source supports this model.** It is a structural reading.

| Consideration | Source |
|---|---|
| **C-5 ≠ C-7** exists so that *"computed result would [not] automatically create entitlement without governed authorization"* | Business Semantics §4.2 |
| **GQ-PE-1 §6.3**: authorization is *"the applicable Enrollment entitlement-creation policy — **not** the Calculation result"* | GQ-PE-1 §6.3 |
| **ADR-046 §15 Inv-12**: *"No second source of truth is created"* | ADR-046 | 
| **P-26**: the analysis-level invariant *"Payment must not create duplicate entitlement \| **SD-015 (implicit)** \| Enrollment must process idempotently"* has **no ratified decision-record basis** | P-26 |

**What would require additional governance to make NEW precise** — enumerated in §15.

### 8.6 Model C — REPLACE

**Candidate semantic statement.** The previous entitlement representation is replaced by a new representation.

**Corpus status:**

> ### **"REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE."**
>
> **Source:** `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` — preserved verbatim.

**What would require additional governance to make REPLACE precise** — enumerated in §13.

### 8.7 Model D — COMPOSED SINGLE OBJECT (TRANCHE-PRESERVING) — **ADDITIONAL CANDIDATE**

> **Documented neutrally. Requires governance. Not recommended.**

**Candidate semantic statement.** The entitlement remains **one governed object** whose balance is **composed of units attributable to distinct contributions**, with each contribution's units preserved as separately attributable within the object.

**Why the corpus reveals it.** Two analysis-level sources describe a **compositional** structure:

| Evidence | Source | Status |
|---|---|---|
| *"The entitlement balance in February = **new period entitlement + carry-over** — this means the entitlement-creation rule for NEW entitlement must be **SEPARATE** from carry-over logic"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §12.2 | **Analysis-level** — a governance analysis, not a decision record |
| The Session Ledger records **one entry per event**, including separate entries for a new-period subscription and for carry-over | `STUDY_DUES_SD026_..._ANALYSIS.md` §12.3 | **Analysis-level**; the ledger is the subject of **P-21** (arithmetic non-conservation) |

> **Status of this evidence:** **analysis-level only.** It evidences a composability reading. **It is not governance, and no conclusion is drawn from it.**
>
> **Model D is documented because the mandate requires that a corpus-revealed additional model be recorded neutrally as a candidate requiring governance.**

**Variance from Model A.** Model D differs from UPDATE in that it **preserves the attributability of units to their originating contribution within a single object**, whereas UPDATE need not.

**Variance from Model B.** Model D differs from NEW in that it produces **one** object, not several.

**What would require additional governance to make Model D precise:**

| # | Required |
|---|---|
| 1 | Whether the object's units are governed as a single aggregate or as attributable tranches |
| 2 | Whether tranches are a **governed semantic concept** or a representation detail (the latter falling to Technical Design) |
| 3 | Whether consumption is drawn from a specific tranche or from the aggregate |
| 4 | Whether a tranche may be consumed to zero independently |
| 5 | Whether tranche preservation is required by any ratified invariant |
| 6 | Whether the analysis-level evidence rises to governance |

> **Model D's classification: `INSUFFICIENTLY DEFINED` (§20).**

### 8.8 Model E — ACCUMULATION-DEFERRED — **ADDITIONAL CANDIDATE**

> **Documented neutrally. Requires governance. Not recommended.**

**Candidate semantic statement.** A subsequent contribution does **not** alter entitlement state at the moment of payment; the lifecycle acts at a governed **evaluation point**, using the accumulated contribution as its input.

**Why the corpus reveals it.** **Family 1 §10 E6** is a **governed** statement about the accumulation's role:

> *"**D-1 and MP-1 preserved:** accumulation creates a governed financial contribution; Enrollment evaluates the accumulated amount. **Individual payments are NOT independently evaluated — the accumulated total is the input to the qualification predicate.**"*

**Governed scope — recorded precisely:**

| Layer | Status |
|---|---|
| Does E6 bind the **qualification (sufficiency) predicate's input**? | ### **YES — GOVERNED** |
| Does E6 bind **Calculation** for a subsequent contribution? | `OPEN — NOT GOVERNED` — the sentence's stated scope is the predicate |
| Does E6 bind the **entitlement lifecycle**? | ### `OPEN — NOT GOVERNED` — the sentence does not address lifecycle |

**E6's own Governance Gap column records: *"Accumulation timing (GQ-PE-6)"*.**

> **This is the corpus's single most directly relevant pointer to the lifecycle question.** It is recorded here as **evidence for the existence of a candidate model**, not as a resolution.

**Variance from Model A and Model B.** Models A and B are **event-driven** — they act at the moment of Payment 2. Model E is **evaluation-driven** — it acts at a governed evaluation point, which need not coincide with the payment.

**What would require additional governance to make Model E precise:**

| # | Required |
|---|---|
| 1 | What the **evaluation point** is (payment time, period boundary, or another governed trigger) |
| 2 | Whether an evaluation point is itself a governed concept |
| 3 | Whether the accumulation-input principle transfers from the **predicate** to the **lifecycle** |
| 4 | The relationship between the evaluation point and the period concept (**GD-1 — OPEN**) |
| 5 | Whether deferral creates a representable **unapplied contribution** state |
| 6 | Whether deferral conflicts with GQ-PE-1's permission to create entitlement from a qualifying partial contribution |

> **Model E's classification: `INSUFFICIENTLY DEFINED` (§20).**

### 8.9 Model Set Summary

| Label | Model | Source status |
|---|---|---|
| **A** | **UPDATE** | Named in the corpus; supported only by **transition descriptions** (**P-17**); not ratified |
| **B** | **NEW** | Named in the corpus; **no source support**; structural reading |
| **C** | **REPLACE** | Named in the corpus; **NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE** |
| **D** | **COMPOSED SINGLE OBJECT (TRANCHE-PRESERVING)** | **Additional candidate** — revealed by analysis-level composability evidence; requires governance |
| **E** | **ACCUMULATION-DEFERRED** | **Additional candidate** — revealed by the governed **E6** accumulation-input principle (scope-limited); requires governance |

**Models analyzed: 5.**

> **No model is selected. No model is ranked. No model is recommended.**

---

## 9. UPDATE Analysis

### 9.1 The Mandatory Interpretation Constraint

> ### **Do NOT interpret the word UPDATE as a technical database operation.**
>
> **UPDATE is a semantic model. A database write is a Technical Design concern (not authorized).**

### 9.2 The Candidate Semantic Meaning

> ### **"Existing entitlement remains the same governed object and its governed quantity / balance changes."**

**This is only a candidate interpretation.** It is the plainest reading of the word, and it is **not** established by the corpus.

### 9.3 The Three Sub-Readings of UPDATE

The plainest reading is itself **under-determined**. Three distinct sub-readings are available:

| Sub-reading | Semantic claim |
|---|---|
| **U-1 — Quantity-Update** | The object's governed **quantity** changes (4 → 8). Balance changes correspondingly. |
| **U-2 — Balance-Update** | The object's **balance** increases by the additional entitlement; the original quantity is not restated. |
| **U-3 — Additive-Extension** | The object is extended additively: the original units remain as created, and further units are added to the same object. |

> **The corpus does not select among U-1, U-2, and U-3.**

### 9.4 Sub-Reading Outcomes on the Base Scenario (No Consumption)

**Base scenario:** Payment 1 = 1000 → 4 units; Payment 2 = 750 → accumulated 1750.

| Sub-reading | Accumulated quantity basis | Incremental quantity basis |
|---|---|---|
| **U-1 Quantity-Update** | Object quantity 4 → **8**; balance 8 | Object quantity 4 → **7**; balance 7 |
| **U-2 Balance-Update** | Balance 4 → **8** | Balance 4 → **7** |
| **U-3 Additive-Extension** | Units 4 + 4 = **8** on one object | Units 4 + 3 = **7** on one object |

**Observation.** All three sub-readings produce the **same total** under a given quantity basis. **The sub-readings diverge only in what they claim changed** — the quantity, the balance, or the unit composition.

> **This is the point at which UPDATE must be made precise before it can be evaluated.**

### 9.5 The Semantic Consequence of U-1

**If U-1 holds** — the object's *quantity* changes — then a **created quantity is mutable**. The object's created magnitude is not final.

| Consequence | Status |
|---|---|
| A created entitlement's quantity is mutable | `OPEN — NOT GOVERNED` |
| C-8 speaks only of *"unconsumed entitlement units"* — it does not establish a mutable total | C-8 |
| C-5 is *"the RESULT of Calculation: N complete entitlement units"* — a computed fact | C-5 |
| Whether a computed fact becomes a mutable object property | ### `OPEN — NOT GOVERNED` |

> **U-1 presupposes a semantic property — a mutable total quantity — that the corpus does not establish.**

### 9.6 The Semantic Consequence of U-2

**If U-2 holds** — the *balance* is updated — then the balance and the created quantity are **distinct** properties, and **only** the balance changes.

| Consequence | Status |
|---|---|
| Balance ≠ Quantity | **GOVERNED — C-8** (*"a lifecycle STATE, **not a creation condition**"*) |
| The quantity remains as created | `OPEN — NOT GOVERNED` |
| Balance may be increased by a subsequent contribution | ### **GQ-PE-8 — OPEN** |

> **U-2 is consistent with C-8's separation of balance from the creation condition, but it requires the balance update rule to be governed — which is exactly GQ-PE-8.**

### 9.7 The Semantic Consequence of U-3

**If U-3 holds** — the object is extended additively with the original units remaining as created — the object acquires **internal composition**: units created at different times, on one object.

| Consequence | Status |
|---|---|
| The object holds units of different origins | `OPEN — NOT GOVERNED` |
| Whether those origins are semantically significant | `OPEN — NOT GOVERNED` |
| Relationship to **Model D** (§8.7) | **U-3 approaches Model D.** The distinction is whether the origins are **attributable** (D) or merely **additive** (U-3). **The corpus does not draw this line.** |

### 9.8 What Additional Governance Is Required to Make UPDATE Precise

| # | Required governance |
|---|---|
| 1 | **Quantity vs balance** — which property changes, and whether the created quantity is mutable |
| 2 | **Consumed quantity** — what happens to already-consumed units under each sub-reading (§13) |
| 3 | **Accumulated contribution** — whether the accumulated total or the incremental delta is the update input |
| 4 | **Subsequent calculation** — whether the calculation re-runs over the aggregate |
| 5 | **Version changes** — whether an update may cross a Financial Basis version (§16) |
| 6 | **History** — whether the pre-update state is preserved, and in what form |
| 7 | **Sub-reading selection** — U-1, U-2, or U-3 |
| 8 | **Restatement semantics** — whether an updated quantity is a *restatement* or an *addition* |
| 9 | **The remainder** — how the monetary remainder interacts with an update (**P-16**) |

### 9.9 Update Analysis — Status

> ### **UPDATE is NOT SELECTED.**
>
> ### **UPDATE requires additional governance to be evaluable: its plainest reading is itself under-determined across three sub-readings, and two of the three presuppose semantic properties the corpus does not establish.**

---

## 10. NEW Analysis

### 10.1 The Candidate Semantic Meaning

> ### **"A subsequent contribution creates a distinct LessonEntitlement object within the same Enrollment / Subject anchor."**

### 10.2 What the Model Requires

| # | Requirement |
|---|---|
| 1 | **Multiple objects permitted** within one Enrollment / Subject context |
| 2 | A **discriminator** distinguishing one object from another |
| 3 | A **coexistence rule** — may the objects coexist, and for how long |
| 4 | A **balance rule per object** and a **holding-level balance rule** |
| 5 | A **consumption rule** — which object is decremented |
| 6 | A **Financial Basis relationship** — whether objects may share a basis |
| 7 | A **duplicate-economic-entitlement rule** |

### 10.3 What Distinguishes the New Object

> **The corpus supplies no discriminator.**

| Candidate discriminator | Status |
|---|---|
| The **contribution** that produced it | `OPEN — NOT GOVERNED` — and `STUDY_DUES_FINANCE_TO_ENROLLMENT_..._ANALYSIS.md` §11.1 does not list a contribution identity at the entitlement layer |
| The **creation event** | `OPEN — NOT GOVERNED` — event identity is not established |
| The **Financial Basis version** | **NOT identity anchor by the Identity Anchor decision** |
| The **period** | **NOT identity anchor by the Identity Anchor decision** |
| **Nothing but the object itself** | Requires an object-generating identity rule the corpus does not supply |

> **Under the ratified Identity Anchor, every object produced under this model shares the same anchor context. The model therefore requires a discriminator that the anchor does not supply.**

### 10.4 Whether Multiple Entitlements Are Allowed

> ### **Cardinality is NOT decided. The Identity Anchor decision expressly declined it.**

| Question | Status |
|---|---|
| May one Enrollment / Subject context hold multiple LessonEntitlements? | ### `OPEN — NOT GOVERNED` |
| If yes, what distinguishes them? | ### `OPEN — NOT GOVERNED` |
| If no, is NEW coherent at all? | ### `OPEN — NOT GOVERNED` |

> **Model B presupposes an affirmative answer to a question that is expressly open.**

### 10.5 How Balance Would Be Tracked

| Layer | Status |
|---|---|
| Per-object balance | **C-8** defines balance *"on a LessonEntitlement record"* — per-object phrasing exists |
| Holding-level balance (across objects) | ### `OPEN — NOT GOVERNED` — **GQ-PE-8's second formulation is precisely this question** |

> **C-8's singular phrasing — *"on a LessonEntitlement record"* — is consistent with per-object balance, but the corpus does not state whether the singularity is a semantic requirement or a description of the then-current model.**

### 10.6 How Consumption Would Work

**Under Model B, consumption requires a selection rule.** No source supplies one.

| Question | Status |
|---|---|
| Which object is decremented? | ### `OPEN — NOT GOVERNED` |
| Is there an ordering (oldest first)? | `OPEN — NOT GOVERNED` |
| Is consumption drawn from any object? | `OPEN — NOT GOVERNED` |
| What does **SD-015** require? | *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented"* — it decrements **entitlement**, singular in phrasing; it supplies no cross-object rule |
| What does **ADR-046 §15 Inv-8** require? | *"Duplicate attendance must not cause duplicate consumption"* — **RATIFIED**, but it governs duplicate **attendance**, not selection across objects |

### 10.7 Whether This Creates Duplicate Economic Entitlement

> ### **YES — under one quantity reading. This is the model's most consequential risk.**

**Base scenario:** Payment 1 = 1000 → object 1 with 4 units. Payment 2 = 750 → object 2.

| Quantity basis for the new object | Object 1 | Object 2 | Holding total | Against the basis total (8) |
|---|---|---|---|---|
| **Incremental** (`floor(750/218.75)` = 3) | 4 | 3 | **7** | **Under-count by 1** |
| **Accumulated** (`floor(1750/218.75)` = 8) | 4 | 8 | **12** | ### **Over-count by 4** |

**Both readings are defective**, in opposite directions, **and neither is governed**.

| Defect | Classification |
|---|---|
| **Under-count** (holding 7 against a basis yielding 8) | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |
| **Over-count** (holding 12 against a basis yielding 8) — duplicate economic entitlement | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |

> **The over-count is the duplicate-economic-entitlement risk named in the mandate.** It arises because the second object is populated from the **accumulated** figure while the first object already carries units from part of that same accumulation. **The accumulation is counted twice.**

### 10.8 Whether Objects Share or Separate the Financial Basis

| Question | Status |
|---|---|
| May two objects share one Financial Basis? | `OPEN — NOT GOVERNED` |
| Must each object have its own basis? | `OPEN — NOT GOVERNED` |
| Does the identity anchor permit either? | The anchor is the **Enrollment / Subject context** — it is **silent** on the basis relationship |

### 10.9 What Additional Governance Is Required

| # | Required governance |
|---|---|
| 1 | **Cardinality** — whether multiple objects are permitted |
| 2 | **A discriminator** |
| 3 | A **holding-level balance** rule |
| 4 | A **consumption selection** rule |
| 5 | A **duplicate-economic-entitlement** rule |
| 6 | The **Financial Basis** relationship per object |
| 7 | **Lineage** at the entitlement layer (`NOT GOVERNED`) |
| 8 | Resolution of **P-26** — the analysis-level duplicate-entitlement invariant has no ratified basis |
| 9 | Whether **ADR-046 §15 Inv-12** (*"No second source of truth is created"*) bears on multiple objects under one owner |

### 10.10 NEW Analysis — Status

> ### **NEW is NOT SELECTED.**
>
> ### **NEW is INSUFFICIENTLY DEFINED: it presupposes an undecided cardinality rule, supplies no discriminator, requires a consumption selection rule that does not exist, and produces either an under-count or a duplicate economic entitlement under the two available quantity readings.**

---

## 11. REPLACE Analysis

### 11.1 The Corpus Status — Preserved

> ### **"REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE."**
>
> **Source:** `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` — preserved verbatim.

> ### **This artifact does NOT silently define REPLACE.**

### 11.2 What REPLACE Must Be Distinguished From

| Distinction | Why it matters |
|---|---|
| **REPLACE vs UPDATE** | UPDATE alters an object; REPLACE supersedes it. If the outcome is semantically identical, REPLACE is a **representational** variant, not a semantic model. |
| **REPLACE vs NEW** | NEW adds an object alongside; REPLACE removes one. |
| **REPLACE vs Model D** | Model D preserves attribution inside one object; REPLACE may discard the prior structure entirely. |

> **The corpus does not draw any of these distinctions.**

### 11.3 The Semantic Questions Required to Make REPLACE Decision-Ready

> **These are questions. None is answered here.**

| # | Required question | Status |
|---|---|---|
| **R-1** | **What object is replaced?** — the entitlement object, its representation, or its quantity state? | ### `OPEN — NOT GOVERNED` |
| **R-2** | **What happens to consumed units?** — are they carried, discarded, or re-expressed? | ### `OPEN — NOT GOVERNED` |
| **R-3** | **What happens to remaining units?** — is the remaining balance preserved, recomputed, or reset? | ### `OPEN — NOT GOVERNED` |
| **R-4** | **What happens to history?** — is the pre-replacement state preserved? | ### `OPEN — NOT GOVERNED` |
| **R-5** | **Is old identity retained?** — does the new object inherit the old object's identity? | ### `OPEN — NOT GOVERNED` |
| **R-6** | **Is the old object closed?** — does a governed terminal state exist for an entitlement? | ### `OPEN — NOT GOVERNED` |
| **R-7** | **Is a new object created?** — or is the replacement purely representational? | ### `OPEN — NOT GOVERNED` |
| **R-8** | **Does replacement preserve audit lineage?** — is the supersession traceable? | ### `OPEN — NOT GOVERNED` |
| **R-9** | **What is the business meaning of replacement?** — what real-world event does it express? | ### `OPEN — NOT GOVERNED` |

### 11.4 The Two Available Readings

| Reading | Semantic claim | Consequence |
|---|---|---|
| **C-1 — REPLACE as a SEMANTIC MODEL** | A distinct lifecycle operation that supersedes one entitlement object with another, with governed preservation semantics | Requires R-1 … R-9 to be governed |
| **C-2 — REPLACE as a REPRESENTATION** | Not a semantic model at all — a Technical Design choice about how the same governed state is expressed | Falls under **Technical Design**, which is **NOT AUTHORIZED** |

> **The corpus does not state which reading applies. Both are recorded. Neither is selected.**

### 11.5 The Classification Question

**If REPLACE is a semantic model**, it requires governance on R-1 … R-9 and is `INSUFFICIENTLY DEFINED`.

**If REPLACE is a representation**, then:
- the **representation** question belongs to Technical Design (**NOT AUTHORIZED**); and
- the **underlying semantic state** it would express must already be governed by one of the other models.

> ### **REPLACE cannot be made decision-ready without new governance.**

### 11.6 REPLACE Analysis — Status

> ### **REPLACE is NOT SELECTED.**
>
> ### **REPLACE is INSUFFICIENTLY DEFINED. Its central question is not merely unanswered but unclassified: the corpus does not establish whether REPLACE is a semantic model or a representation.**

---

## 12. Scenario Matrix

### 12.1 Scenarios

| ID | Scenario |
|---|---|
| **LC-S1** | Payment 1 = 1000 → 4 units. **No consumption.** Payment 2 = 750. Basis completed (1750). |
| **LC-S2** | Payment 1 = 1000 → 4 units. **Consume 2** → balance 2. Payment 2 = **500**. Basis not completed (1500). |
| **LC-S3** | Payment 1 = 1000 → 4 units. **Consume 2** → balance 2. Payment 2 = **750**. Basis completed (1750). |
| **LC-S4** | Payments 1000 → 500 → 250 → further contribution. Multiple contributions before consumption. |
| **LC-S5** | Contribution under Financial Basis **V1**, then contribution under **V2**. |
| **LC-S6** | **Group change** between contributions. |
| **LC-S7** | **Subject change** between contributions. |
| **LC-S8** | **Period boundary / carry-over** between contributions. |

### 12.2 Classification Vocabulary for the Matrix

The four risk classes mandated by the analysis:

`GOVERNED` · `OPEN` · `SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE` · `CONFLICT WITH RATIFIED INVARIANT`

### 12.3 The Matrix

| Model | LC-S1 | LC-S2 | LC-S3 | LC-S4 | LC-S5 | LC-S6 | LC-S7 | LC-S8 |
|---|---|---|---|---|---|---|---|---|
| **A** — UPDATE | `OPEN` | `OPEN` | `SEMANTIC RISK` | `SEMANTIC RISK` | `OPEN` | `OPEN` | `SEMANTIC RISK` | `OPEN` |
| **B** — NEW | `SEMANTIC RISK` | `SEMANTIC RISK` | `SEMANTIC RISK` | `SEMANTIC RISK` | `OPEN` | `OPEN` | `SEMANTIC RISK` | `OPEN` |
| **C** — REPLACE | `OPEN` | `OPEN` | `SEMANTIC RISK` | `SEMANTIC RISK` | `OPEN` | `OPEN` | `SEMANTIC RISK` | `OPEN` |
| **D** — COMPOSED SINGLE OBJECT | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` |
| **E** — ACCUMULATION-DEFERRED | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` | `OPEN` |

> **No cell is marked with a merit, preference, or ranking classification. The matrix records the semantic condition of each model in each scenario. It does not compare models.**

### 12.4 Cell Justifications

| Cell | Justification |
|---|---|
| **A × LC-S1** `OPEN` | The accumulated and incremental readings diverge (8 vs 7); the sub-reading (U-1/U-2/U-3) is unselected; no determinate outcome |
| **A × LC-S2** `OPEN` | Reads coincide (6); the balance update rule is **GQ-PE-8 — OPEN**; no determinate outcome |
| **A × LC-S3** `SEMANTIC RISK` | Consumption precedes completion; a balance-targeted update computed from the aggregate can restore the 2 consumed units (balance 2 → 8) — §13 |
| **A × LC-S4** `SEMANTIC RISK` | Repeated crossings compound the divergence (incremental 7 vs accumulated 8); a balance-targeted reading restores any consumed units |
| **A × LC-S5** `OPEN` | Whether an update may cross a version boundary is unstated (**P-20**; **EL-DEC-4** `[D] OPEN`) |
| **A × LC-S6** `OPEN` | Group-change identity behavior is `OPEN — NOT GOVERNED` |
| **A × LC-S7** `SEMANTIC RISK` | **P-24** — ADR-046 Inv-6 (RATIFIED, *"transfers"*) vs SD-035 (IMPLEMENTED, *"new enrollment"*) |
| **A × LC-S8** `OPEN` | Carry-over identity consequence is `OPEN — NOT GOVERNED`; **GD-1 — OPEN** |
| **B × LC-S1** `SEMANTIC RISK` | Over-count (12 vs 8) or under-count (7 vs 8) depending on the quantity reading; no discriminator; no coexistence rule |
| **B × LC-S2** `SEMANTIC RISK` | Same defects; plus no consumption selection rule across objects |
| **B × LC-S3** `SEMANTIC RISK` | Same; plus the second object's populated quantity would overlap the first object's already-consumed portion |
| **B × LC-S4** `SEMANTIC RISK` | N objects with N-1 contributions; unbounded object growth within one context; compounded over-count |
| **B × LC-S5** `OPEN` | No source addresses multi-object holdings across a version boundary |
| **B × LC-S6** `OPEN` | **ADR-046 Inv-5** is phrased in the singular (*"preserves remaining entitlement"*); multi-object behavior unstated |
| **B × LC-S7** `SEMANTIC RISK` | **P-24**, sharpened: a multi-object holding transferred under Inv-6 while SD-035 says the enrollment is new |
| **B × LC-S8** `OPEN` | Whether a multi-object holding carries over is unstated |
| **C × LC-S1** `OPEN` | REPLACE is not semantically defined; outcome indeterminate |
| **C × LC-S2** `OPEN` | Same |
| **C × LC-S3** `SEMANTIC RISK` | Whether consumed units survive a replacement is **R-2**, unanswered; a replacement that discards history could conflict with **ADR-046 §15 Inv-7** in carry-over contexts |
| **C × LC-S4** `SEMANTIC RISK` | Repeated replacement compounds the R-4/R-8 history questions |
| **C × LC-S5** `OPEN` | Whether replacement may occur across a version boundary is unstated |
| **C × LC-S6** `OPEN` | ADR-046 §13 places group change within the Enrollment boundary; replacement semantics unstated |
| **C × LC-S7** `SEMANTIC RISK` | **P-24**; replacement compounds the transfer/new-enrollment tension |
| **C × LC-S8** `OPEN` | Whether carry-over is a replacement is unstated |
| **D × all** `OPEN` | Model D is constructive; its governing premises are **analysis-level** only; tranche attribution is not a governed concept |
| **E × all** `OPEN` | Model E's governing premise (**E6**) is **scope-limited to the qualification predicate**; its extension to lifecycle is `OPEN — NOT GOVERNED`; the evaluation point is undefined |

### 12.5 Matrix Observations

| # | Observation |
|---|---|
| 1 | **Only Models D and E are uniformly `OPEN`** — they carry no `SEMANTIC RISK` cells because their governing premises are too thin to reach a risk determination |
| 2 | **Model B carries `SEMANTIC RISK` in six of eight scenarios** |
| 3 | **Every model is `OPEN` in LC-S5 (version) and LC-S6 (group change)** — version identity (**P-20**) and group-change identity are `OPEN — NOT GOVERNED` independently of the lifecycle choice |
| 4 | **LC-S7 (subject change) is `SEMANTIC RISK` for A, B, and C** — the tension (**P-24**) is upstream of the lifecycle choice |
| 5 | **No cell is `GOVERNED`** — no lifecycle model produces a governed outcome in any scenario |
| 6 | **No cell is `CONFLICT WITH RATIFIED INVARIANT`** on the present evidence — see §12.6 |

### 12.6 On `CONFLICT WITH RATIFIED INVARIANT`

> **No lifecycle model is classified as conflicting with a ratified invariant on the evidence available.**

**Candidate conflicts tested and their status:**

| Candidate conflict | Why it is not classified as a conflict |
|---|---|
| **Model B** vs **ADR-046 §15 Inv-12** (*"No second source of truth is created"*) | Inv-12 constrains the number of **authoritative owners**, not the number of objects under one owner. Enrollment remains the single owner. **Not established as a conflict.** |
| **Model A / C** vs **ADR-046 §15 Inv-7** (*"Carry-over does not lose valid remaining entitlement"*) | Inv-7 governs **carry-over**. A replacement that discards remaining units would conflict **only** if carry-over were implicated, which no source requires. **Not established as a conflict.** |
| **Any model** vs **MP-1** | MP-1 governs **financial** accumulation. It is not an entitlement-side invariant. **Not applicable.** |
| **Any model** vs **the Identity Anchor decision** | A lifecycle model that anchored identity to a financial fact **would** conflict with the ratified anchor. **No candidate model does so** — the conflict is recorded as a **prohibition** on future models (§12.7), not as a present finding. |

### 12.7 The Standing Prohibition — From the Ratified Anchor

> ### **Because the Identity Anchor is now ratified as D — Enrollment / Subject, any lifecycle model that treats the accumulated financial contribution as the entitlement identity would CONFLICT WITH A RATIFIED DECISION.**

| Statement | Status |
|---|---|
| The entitlement identity anchor is the Enrollment / Subject context | ### **RATIFIED** |
| No lifecycle model may import financial identity into entitlement identity | ### **PROHIBITED by the ratified anchor** |
| The financial accumulation boundary determines the entitlement object boundary | ### **FORBIDDEN** |

**This prohibition is a consequence of the ratified anchor decision. It is recorded, not created, by this preparation.**

---

## 13. Consumption Analysis

### 13.1 The Mandated Scenario

```
Payment 1:            1000 DA
Initial entitlement:  4 units
Student consumes:     2 units
Remaining:            2 units

Payment 2:            500 DA
Accumulated:          1500 DA
Calculation:          floor(1500 / 218.75) = 6 units + 187.50 DA remainder
```

**Both quantity readings coincide here** (incremental: `4 + floor(500/218.75)` = `4 + 2` = 6; accumulated: 6). **The quantity question is inert in this scenario.** The lifecycle question is not.

### 13.2 The Six Mandated Risk Detectors

For each model, the analysis tests whether it could:

| # | Risk |
|---|---|
| 1 | **restore consumed units** |
| 2 | **erase consumption history** |
| 3 | **double-count entitlement** |
| 4 | **create duplicate entitlement** |
| 5 | **lose entitlement history** |
| 6 | **treat accumulated financial contribution as entitlement identity** |

### 13.3 Model A — UPDATE: Risk Detection

| Risk | Detected? | Under which sub-reading |
|---|---|---|
| **1. Restore consumed units** | ### **YES** | **U-2 (Balance-Update) where the balance is targeted at the recalculated aggregate.** Balance 2 → 6, restoring the 2 consumed units. |
| **2. Erase consumption history** | ### **YES — potential** | If U-1 restates the quantity and the consumed quantity is not separately carried. |
| **3. Double-count entitlement** | **NO** | A single object cannot double-count itself. |
| **4. Create duplicate entitlement** | **NO** | No additional object is created. |
| **5. Lose entitlement history** | ### **YES — potential** | Under U-1, the pre-update quantity (4) is restated to 6; whether the prior state remains representable is unstated. |
| **6. Treat accumulated contribution as identity** | ### **YES — potential** | The risk arises precisely when the balance is **targeted at the recalculated aggregate**, because the entitlement state is then derived from the financial aggregate. |

**The critical sub-reading, stated exactly:**

| Mechanism | Resulting balance | Restores consumed units? |
|---|---|---|
| Balance set to the recalculated aggregate (6) | **6** | ### **YES** |
| Balance increased by the incremental delta (`6 − 4` = 2) | `2 + 2` = **4** | No |
| Quantity updated to 6; consumed quantity retained | `6 − 2` = **4** | No |

> **Two of the three produce 4. One produces 6.** The 6 is reachable only by treating the balance as a **figure recomputed from the financial aggregate**.
>
> **This is the `SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE` identified in prior artifacts, now located precisely at the U-2 sub-reading.**

**Classification:** ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

### 13.4 Model B — NEW: Risk Detection

| Risk | Detected? | Mechanism |
|---|---|---|
| **1. Restore consumed units** | **NO** | Object 1's consumed units are untouched; no restoration occurs. |
| **2. Erase consumption history** | **NO** | Object 1 retains its history. |
| **3. Double-count entitlement** | ### **YES** | Object 2 populated from the **accumulated** figure (6) while Object 1 already carries units from part of that same accumulation. |
| **4. Create duplicate entitlement** | ### **YES** | Holding total = `2 + 6` = **8** (or `4 + 6` = **10** pre-consumption) against a governed aggregate of **6**. |
| **5. Lose entitlement history** | **NO** | Per-object history is preserved by construction. |
| **6. Treat accumulated contribution as identity** | ### **YES — potential** | If Object 2's quantity is derived from the accumulated total, the object's magnitude is financial-aggregate-derived. |

**The duplicate-economic-entitlement arithmetic:**

| Object 2 quantity basis | Object 1 remaining | Holding balance | Governed aggregate | Defect |
|---|---|---|---|---|
| **Incremental** (`floor(500/218.75)` = 2) | 2 | **4** | 6 units created, 2 consumed → 4 remaining | **Consistent** |
| **Accumulated** (`floor(1500/218.75)` = 6) | 2 | **8** | 4 remaining | ### **Over-count by 4 — duplicate economic entitlement** |

**Classification:** ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

### 13.5 Model C — REPLACE: Risk Detection

| Risk | Detected? | Status |
|---|---|---|
| **1. Restore consumed units** | ### **INDETERMINATE** | **R-2** — *"What happens to consumed units?"* — is unanswered. If the replacement object is populated from the aggregate (6) with no consumed-quantity carry, the 2 consumed units are silently restored. |
| **2. Erase consumption history** | ### **YES — potential** | **R-4** — *"What happens to history?"* — is unanswered. A replacement that discards the prior object could discard its consumption record. |
| **3. Double-count entitlement** | **INDETERMINATE** | Depends on whether the replacement object supersedes or coexists. **R-7** is unanswered. |
| **4. Create duplicate entitlement** | ### **YES — potential** | If the replacement object coexists with the superseded one rather than superseding it. **R-6** (*"Is the old object closed?"*) is unanswered. |
| **5. Lose entitlement history** | ### **YES — potential** | **R-4** and **R-8** (*"Does replacement preserve audit lineage?"*) are both unanswered. |
| **6. Treat accumulated contribution as identity** | ### **YES — potential** | If the replacement object's identity or magnitude derives from the financial aggregate. |

**Classification:** ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**Aggravating factor.** Model C's risks are **not merely unanswered but unclassified** — the corpus does not establish whether REPLACE is a semantic model or a representation (§11.4). **A representation cannot carry semantic risk, and a semantic model must. The ambiguity prevents the risk from being bounded.**

### 13.6 Model D — COMPOSED SINGLE OBJECT: Risk Detection

| Risk | Detected? | Mechanism |
|---|---|---|
| **1. Restore consumed units** | **NO** — if tranche attribution is governed | Consumption is attributed to the tranche it drew from; the aggregate cannot restore it. |
| **2. Erase consumption history** | **NO** — if tranche attribution is governed | Tranches preserve their own consumption state. |
| **3. Double-count entitlement** | **NO** — if the aggregate is the tranche sum | The object holds `4 − 2` remaining in tranche 1 plus 2 in tranche 2 = 4. |
| **4. Create duplicate entitlement** | **NO** | One object. |
| **5. Lose entitlement history** | **NO** — if tranche attribution is governed | Tranches are the history. |
| **6. Treat accumulated contribution as identity** | ### **YES — potential** | If the tranche structure is populated from the **accumulated** total rather than the incremental delta, the same over-count as Model B arises. |

**The conditionality.** **Every "NO" in the table is conditional on tranche attribution being a governed semantic concept.** That condition is **not met** — the evidence for composability is **analysis-level only** (§8.7).

> **Model D's risk profile is favourable *conditionally*, and the condition is ungoverned. A conditional risk profile is not a governed risk profile.**

**Classification:** ### **OPEN — NOT GOVERNED.** The model's premises are not governed; its risks cannot be bounded.

### 13.7 Model E — ACCUMULATION-DEFERRED: Risk Detection

| Risk | Detected? | Mechanism |
|---|---|---|
| **1. Restore consumed units** | **NO — on its own terms** | If the lifecycle acts only at the evaluation point and the consumed quantity is retained, no restoration occurs. |
| **2. Erase consumption history** | **NO** | Nothing is restated at payment time. |
| **3. Double-count entitlement** | **NO** | No additional object; the accumulated input is applied once. |
| **4. Create duplicate entitlement** | **NO** | No additional object. |
| **5. Lose entitlement history** | **NO** | Nothing is restated at payment time. |
| **6. Treat accumulated contribution as identity** | ### **YES — potential** | The model's input **is** the accumulated contribution. Whether the input determines the object's **state** (permitted) or its **identity** (prohibited, §12.7) depends on the unspecified evaluation semantics. |

**The conditionality.** Model E's risk profile depends on the **evaluation point** being governed, which it is not. **Its deferral also creates a representable state the corpus does not describe** — a contribution recorded but not yet applied.

**Classification:** ### **OPEN — NOT GOVERNED.** The model's premises are not governed; its risks cannot be bounded.

### 13.8 Risk Summary

| Model | Restore consumed | Erase history | Double-count | Duplicate entitlement | Lose history | Financial-as-identity |
|---|---|---|---|---|---|---|
| **A** — UPDATE | ### **YES** | YES — potential | NO | NO | YES — potential | YES — potential |
| **B** — NEW | NO | NO | ### **YES** | ### **YES** | NO | YES — potential |
| **C** — REPLACE | INDETERMINATE | ### **YES — potential** | INDETERMINATE | YES — potential | ### **YES — potential** | YES — potential |
| **D** — COMPOSED | NO *(conditional)* | NO *(conditional)* | NO *(conditional)* | NO | NO *(conditional)* | YES — potential |
| **E** — DEFERRED | NO *(conditional)* | NO | NO | NO | NO | YES — potential |

### 13.9 Classification Discipline — The Mandate

> ### **No model is prohibited merely because it has a risk.**
>
> **Risks are classified; models are not eliminated by the presence of a risk.**

**The classifications assigned:**

| Classification | Applied to |
|---|---|
| **GOVERNED** | The consumption **decrement** itself (SD-015), and EXCUSED preservation (SD-016), and duplicate-attendance prevention (**ADR-046 Inv-8**) |
| **OPEN** | Models **D** and **E** overall — their premises are ungoverned, so their risks cannot be bounded |
| **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** | **A × LC-S3/LC-S4/LC-S7**, **B × six scenarios**, **C × LC-S3/LC-S4/LC-S7**, and the **consumed-unit restoration** mechanism wherever the balance is targeted at the recalculated aggregate |
| **CONFLICT WITH RATIFIED INVARIANT** | **None established on present evidence** (§12.6) |

### 13.10 What This Section Does Not Do

> **This section does not decide how balance must behave.**
>
> **It does not prohibit any model.**
>
> **It does not create a new invariant.**

**The consumed-unit restoration risk remains a lifecycle/quantity governance issue. It is NOT resolved here.**

---

## 14. Consumption History

### 14.1 What Each Model Preserves

| Model | Consumed units | Remaining balance | Attendance linkage | Historical creation facts | Contribution lineage |
|---|---|---|---|---|---|
| **A** — UPDATE (U-1) | `OPEN` — depends on whether consumed quantity is carried | `OPEN` | `GOVERNED` — SD-015 decrements entitlement; ADR-046 §15 Inv-3 | `OPEN` — a restated quantity may not preserve the original created figure | `NOT GOVERNED` at the entitlement layer |
| **A** — UPDATE (U-2) | Preserved if only the balance is updated | `OPEN` — **GQ-PE-8** | `GOVERNED` | Preserved | `NOT GOVERNED` |
| **A** — UPDATE (U-3) | `OPEN` | `OPEN` | `GOVERNED` | Additive units may preserve their origin | `NOT GOVERNED` |
| **B** — NEW | **Preserved** on object 1 | `OPEN` — holding-level balance is **GQ-PE-8** | `GOVERNED` per object; **no cross-object rule** | **Preserved** per object | `NOT GOVERNED` |
| **C** — REPLACE | ### `OPEN` — **R-2** unanswered | ### `OPEN` — **R-3** unanswered | `GOVERNED` for the attendance record; the linkage to a superseded object is `OPEN` | ### `OPEN` — **R-8** unanswered | `NOT GOVERNED` |
| **D** — COMPOSED | Preserved *(conditional)* | `OPEN` | `GOVERNED` | Preserved *(conditional)* | `NOT GOVERNED` |
| **E** — DEFERRED | Preserved | `OPEN` | `GOVERNED` | Preserved | `NOT GOVERNED` |

### 14.2 The Governed Consumption Baseline — Preserved

| Statement | Source | Status |
|---|---|---|
| *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* | **SD-015** | CONFIRMED / **RATIFICATION NEEDED** |
| *"Only PRESENT and LATE consume entitlement."* EXCUSED preserves. | **SD-016** | CONFIRMED / **RATIFICATION NEEDED** |
| *"PRESENT/LATE consumption is represented correctly (SD-015)"* | ADR-046 §15 **Inv-3** | ### **RATIFIED** |
| *"EXCUSED preserves entitlement (SD-016)"* | ADR-046 §15 **Inv-4** | ### **RATIFIED** |
| *"Duplicate attendance must not cause duplicate consumption (SD-015 implicit)"* | ADR-046 §15 **Inv-8** | ### **RATIFIED** |
| *"**SD-017:** Must be resolved before implementing consumption logic for ABSENT."* | ADR-046 §17 | **OPEN** |

### 14.3 What Is Notably Absent

> **No source establishes that a consumed quantity is irreversible.**

| Candidate source that might establish it | What it actually establishes |
|---|---|
| **SD-015** | That a decrement **occurs** |
| **SD-016** | That EXCUSED **preserves** |
| **C-8** | That balance is *"the current number of unconsumed entitlement units"* — a **definition**, not an update rule |
| **ADR-046 §15 Inv-3** | A **representability** requirement |
| **ADR-046 §15 Inv-8** | Duplicate-**attendance** prevention |

> **No source states that consumption is irreversible. This absence is precisely why the consumed-unit restoration risk (§13.3) is classified `SEMANTIC RISK` rather than resolved.**

### 14.4 No Technical Storage Solution

> ### **This is semantic governance only. No technical storage solution is proposed, described, or implied.**
>
> **How any of the above would be represented is a Technical Design concern — NOT AUTHORIZED.**

---

## 15. Cardinality Analysis

### 15.1 The Governing Constraint

> ### **The Identity Anchor decision explicitly did NOT decide cardinality.**
>
> ### **Do NOT assume: one Enrollment / Subject = one LessonEntitlement.**

**Restated from the authoritative record:**

> *"Do NOT interpret: `Enrollment / Subject = exactly one LessonEntitlement`. That is NOT decided."*

### 15.2 The Questions the Anchor Leaves Open

Within **ONE** Enrollment / Subject context:

| # | Question | Status |
|---|---|---|
| 1 | **Can there be multiple LessonEntitlement objects?** | ### `OPEN — NOT GOVERNED` |
| 2 | **If yes, what distinguishes them?** | ### `OPEN — NOT GOVERNED` |
| 3 | **If no, what semantic rule makes UPDATE meaningful?** | ### `OPEN — NOT GOVERNED` |
| 4 | **Does lifecycle depend on Financial Basis?** | ### `OPEN — NOT GOVERNED` |
| 5 | **Does lifecycle depend on period?** | ### `OPEN — NOT GOVERNED` — **GD-1 is OPEN** |
| 6 | **Does lifecycle depend on contribution?** | ### `OPEN — NOT GOVERNED` |
| 7 | **Does lifecycle depend on creation event?** | ### `OPEN — NOT GOVERNED` |
| 8 | **Does lifecycle depend on consumption state?** | ### `OPEN — NOT GOVERNED` |

> **These are QUESTIONS, not decisions.**

### 15.3 The Two Candidate Cardinality Structures

Both are analysed as candidate semantic structures. **Neither is selected.**

#### 15.3.1 — SINGLE-OBJECT LIFECYCLE

**Definition.** One Enrollment / Subject context holds one LessonEntitlement object across its life.

| Model | Coherence under single-object cardinality |
|---|---|
| **A** — UPDATE | ### **Coherent in form** — but requires U-1, U-2, or U-3 to be selected (§9.3), and U-1 presupposes a mutable total quantity that C-8 does not establish |
| **B** — NEW | ### **Incoherent** — NEW requires a second object, which single-object cardinality forbids |
| **C** — REPLACE | **Coherent in form** — replacement keeps one object — but the semantic questions R-1…R-9 remain unanswered |
| **D** — COMPOSED | ### **Coherent in form** — one object — but requires tranche attribution to be governed, which it is not |
| **E** — DEFERRED | **Coherent in form** — one object — but the evaluation point is undefined |

**Open item under this structure.** If exactly one object exists, the object must accommodate every contribution's units. **Whether one object may hold units from multiple contributions is `OPEN — NOT GOVERNED`** — and this is the question that makes UPDATE meaningful for question 3 above.

#### 15.3.2 — MULTI-OBJECT LIFECYCLE

**Definition.** One Enrollment / Subject context may hold more than one LessonEntitlement object.

| Model | Coherence under multi-object cardinality |
|---|---|
| **A** — UPDATE | **Coherent in form** — but if multiple objects coexist, UPDATE must state **which** object is updated → requires a selection rule that does not exist |
| **B** — NEW | ### **Coherent in form** — but requires a discriminator, a coexistence rule, a holding-level balance, and a consumption selection rule (§10) |
| **C** — REPLACE | ### **Coherent in form** — and REPLACE becomes more intelligible here, since a supersession relation presupposes distinguishable objects — but R-1…R-9 remain unanswered |
| **D** — COMPOSED | **Coherent in form** — one object per contribution, tranches within |
| **E** — DEFERRED | **Coherent in form** — objects produced at evaluation points |

**Open item under this structure.** Every model requires a **discriminator** and a **holding-level aggregation rule**. **Neither exists.**

### 15.4 The Structural Observation

> **Each cardinality structure removes some of the other's difficulties.**

| Structure | Difficulty it removes | Difficulty it introduces |
|---|---|---|
| **Single-object** | No discriminator needed; no holding-level aggregation needed | Requires the single object to hold and attribute multiple contributions; makes **B** incoherent |
| **Multi-object** | Each contribution is naturally separate | Requires a discriminator, a coexistence rule, a holding-level balance, and a consumption selection rule — **none of which exist** |

> **The corpus does not select a structure. Both are recorded. No structure is ranked.**

### 15.5 Status

> ### **Cardinality: `OPEN — NOT GOVERNED`.**
>
> ### **This preparation does not decide it, and does not assume either structure.**

---

## 16. Financial Basis / Version Analysis

### 16.1 The Governed Versioning Baseline — Preserved

| Statement | Source | Status |
|---|---|---|
| *"Pricing Configuration IS effective-dated AND versioned."* | **G-DEC-5 = A** | ### **RATIFIED** |
| *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation."* | **F1-Q5** | ### **GOVERNED** — a semantic requirement of G-DEC-5 |
| *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."* | **F1-Q5** | ### **GOVERNED** |
| The mechanism identifying the applicable version | F1-Q5 implementation note | ### **TECHNICAL DESIGN** — NOT AUTHORIZED |

### 16.2 The Governed / Ungoverned Line — Preserved (P-20)

| Layer | Status |
|---|---|
| Version-aware **evaluation** | ### **GOVERNED** |
| Version-aware **aggregation** | ### `OPEN — NOT GOVERNED` |
| Version-aware **identity** | ### `OPEN — NOT GOVERNED` |

### 16.3 What This Preparation Does Not Decide

> **Do NOT decide:**
>
> - version as identity
> - cross-version merging
> - cross-version lifecycle
> - cross-version carry-over

### 16.4 Version Interaction With Each Model — Analysis

| Model | Version question raised |
|---|---|
| **A** — UPDATE | May an update cross a version boundary? If Payment 2 is evaluated under V2 while the object was created under V1, is the update computed with V2's Unit Value applied to units created under V1? **F1-Q5 governs the *evaluation*; it does not govern the *update*.** `OPEN — NOT GOVERNED` |
| **B** — NEW | Does the second object's version differ from the first's? If so, does the holding contain objects governed by different Unit Values? `OPEN — NOT GOVERNED` |
| **C** — REPLACE | Does a replacement across a version boundary create a V2-governed object from a V1-governed one? What becomes of units created under V1? `OPEN — NOT GOVERNED` |
| **D** — COMPOSED | Are tranches version-scoped? May one object hold V1-derived and V2-derived tranches? `OPEN — NOT GOVERNED` |
| **E** — DEFERRED | At which version's rates does a deferred evaluation run? `OPEN — NOT GOVERNED` |

### 16.5 The Illustrative Version Configuration

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---|---|---|---|---|
| **V1** | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | **218.75 DA** |
| **V2** | 2027-01-01 → | 2000 DA | 8 | **250 DA** |

### 16.6 Related Open Register Items — Preserved

| Item | Status | Source |
|---|---|---|
| **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* | ### **`[D] OPEN`** — informed by **G-DEC-5 (effective dating)** | G-DEC §9.4 |
| **G-DEC-3:** Financial Basis *"detailed structure… require subsequent governance"* | `OPEN` | G-DEC §4.3 |
| **G-DEC-5 Explicit Non-Decisions:** version retention policy · effective dating granularity | **NOT DECIDED** | G-DEC §4.5 |

> **EL-DEC-4 is the register item most directly on point for the lifecycle question. It is recorded, not resolved.**

### 16.7 Status

> ### **Version-aware identity: `OPEN — NOT GOVERNED` — for every candidate model.**
>
> ### **No version-identity rule is created.**

---

## 17. Group / Subject Change

### 17.1 Group Change — Governed Statements Preserved

| Statement | Source | Status |
|---|---|---|
| *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment. No cross-context integration required if Enrollment owns entitlement."* | ADR-046 §13 | APPROVED |
| *"Group transfer preserves remaining entitlement"* | ADR-046 §15 **Inv-5** (SD-031) | ### **RATIFIED** |
| **SD-032: Group transfer preserves enrollment** | **ADR-029** | ### **CONFIRMED (RATIFIED)** |
| SD-031: Group Change Transfers Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |

**Effect on the lifecycle analysis:**

| Determined | Not determined |
|---|---|
| The anchor is the Enrollment / Subject context, and group change is *"within Enrollment boundary"* | Whether a lifecycle model's objects survive a group change individually |
| The **enrollment** is preserved (SD-032 / ADR-029 — RATIFIED) | Whether a multi-object holding (Models B, D) transfers wholesale |

> **The governed statement preserves the ENROLLMENT. It does not state that entitlement identity is preserved, and it does not address multi-object holdings.** ADR-046 **Inv-5** is phrased in the **singular**.

**Classification for the lifecycle analysis:** ### `OPEN — NOT GOVERNED`

### 17.2 Subject Change — The Provenance Tension, Preserved

> ### **This preparation does NOT reconcile the tension.**
>
> ### **It does NOT modify either source.**

| Statement | Text | Source | Status |
|---|---|---|---|
| **A** | *"Subject change transfers applicable entitlement"* | ADR-046 §15 **Inv-6** | ### **RATIFIED** |
| **B** | *"Subject change is within Enrollment boundary… **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 §13 | APPROVED |
| **C** | SD-033: Subject Change Transfers Applicable Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| **D** | ### ***"Subject change = new enrollment"*** | `STUDY_DUES_BUSINESS_TRUTH.md` (**SD-035**) | ### **CONFIRMED (IMPLEMENTED)** |

**Why the tension bears directly on the lifecycle question:**

> **The lifecycle decision determines *what it is that would transfer*.**
>
> **A** says the entitlement **transfers** — implying a determinate object surviving the change.
> **D** says the change **is a new enrollment** — implying the anchor's own context is replaced.
>
> **Under Models B or D, "transfer" would have to specify whether a whole holding transfers or only one of several objects. Under Model C, "transfer" would have to be distinguished from "replacement".**

### 17.3 Classification

> ### **The effect on the lifecycle analysis is an EXISTING SEMANTIC RISK / PROVENANCE CONTRADICTION.**

| Field | Value |
|---|---|
| **Finding** | **P-24** — Subject change: transfer vs new enrollment |
| **Classification** | ### **PROVENANCE CONTRADICTION** |
| **Effect on lifecycle analysis** | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |
| **Reconciled by this preparation?** | ### **NO** |
| **Sources modified?** | ### **NO** |

> **The tension is upstream of the lifecycle choice and is not resolved by it.**

### 17.4 No Transfer Rule Created

> **This preparation creates no group-change rule and no subject-change rule.**

---

## 18. GQ-PE-8 Interaction

### 18.1 Status Preserved

> ### **GQ-PE-8 = OPEN**

**Source of the question:** `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md`.

> **### GQ-PE-8: If partial entitlement is governed, what happens to the Concept of "Entitlement Balance" (C-8)?**
>
> *"**The governance question is:** Is Entitlement Balance a single cumulative number? Or is it tracked per-payment (each payment creates its own entitlement)? How does this interact with Group change (SD-031) and Subject change (SD-033)?"*
>
> *"**Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033."*

### 18.2 The Dependency — Preserved, Not Reversed

```
GQ-PE-6  →  GQ-PE-8
        SOFT
```

| Field | Value |
|---|---|
| Direction | ### **GQ-PE-6 → GQ-PE-8. The reverse is not evidenced.** |
| Type | ### **SOFT** |
| Evidence | GQ-PE-8's body: *"**Subsequent payment = balance may increase (GQ-PE-6)**"* |
| Source | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` SOFT-1 |

> ### **The direction is NOT reversed.**
>
> ### **GQ-PE-8 is NOT decided here.**

### 18.3 The GQ-PE-8 Questions That Depend on the GQ-PE-6 Result

> **This is the specific analysis the mandate requires: identify exactly which GQ-PE-8 questions depend on the GQ-PE-6 result.**

| # | GQ-PE-8 sub-question | Depends on GQ-PE-6? | How |
|---|---|---|---|
| **8-1** | **Is the balance a single cumulative number?** | ### **YES — directly** | Under Model A (U-2), the balance is cumulative on one object. Under Model B, cumulative balance must be defined **across** objects. Under Model D, it is cumulative within one object but tranche-attributed. **The answer varies by GQ-PE-6 model.** |
| **8-2** | **Is the balance tracked per-payment?** | ### **YES — directly** | GQ-PE-8's own phrasing — *"each payment creates its own entitlement"* — **is itself a lifecycle model**. **GQ-PE-8's second formulation presupposes a GQ-PE-6 answer.** |
| **8-3** | **How does the balance interact with Group change (SD-031)?** | ### **YES — partially** | Whether a balance is a single figure or a per-object set determines what "preserves remaining entitlement" (Inv-5, singular) means across a group change. |
| **8-4** | **How does the balance interact with Subject change (SD-033)?** | ### **YES — partially** | Same, compounded by **P-24**. |
| **8-5** | **How does the balance interact with carry-over (SD-022)?** | ### **YES — partially** | Carry-over crosses a boundary; whether the balance is one figure or a composed set determines whether carry-over is a single operation or several. |
| **8-6** | **Is the balance the same as the created quantity?** | ### **YES — directly** | Under **A × U-1**, no (the quantity is mutable); under **A × U-2**, yes at creation and divergent after. |
| **8-7** | **May the balance be computed from the accumulated contribution?** | ### **YES — directly** | This is the question that determines whether the **consumed-unit restoration risk** (§13.3) is live. |
| **8-8** | **What is consumed, semantically — a quantity or a balance?** | ### **YES — directly** | SD-015 says *"their lesson entitlement is decremented"*. Whether the decrement targets quantity or balance depends on whether those are distinct properties — which GQ-PE-6's sub-reading determines. |
| **8-9** | **Is there a holding-level balance distinct from per-object balances?** | ### **YES — conditioned on cardinality** | Only arises under a multi-object GQ-PE-6 model. |
| **8-10** | **May a balance be negative, zero, or terminal?** | ### **NO** | Depends on the terminal-state question (**R-6**), which is a REPLACE/precision question rather than a GQ-PE-6-model question. |

### 18.4 Summary of the Interaction

| Finding |
|---|
| **9 of the 10 enumerated GQ-PE-8 sub-questions depend on the GQ-PE-6 result** — 5 **directly**, 3 **partially**, 1 **conditioned on cardinality** |
| **1 does not** (8-10) |
| **GQ-PE-8's second formulation is itself a lifecycle model**, which is why the SOFT edge runs from GQ-PE-6 to GQ-PE-8 and not the reverse |

> ### **The dependency direction is confirmed by the content. It is not reversed, and no new dependency is created.**

---

## 20. Decision Readiness

### 20.1 Classification Vocabulary

Per the mandate, each model is classified as one of:

`SEMANTICALLY COHERENT / DECISION-READY` · `SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE` · `INSUFFICIENTLY DEFINED` · `CONFLICTED WITH RATIFIED INVARIANT`

> **No model is selected. No model is ranked. No model is ordered. No model is recommended. The purpose is to prepare the Project Owner for the decision.**

### 20.2 Model A — UPDATE

**Classification:** ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE**

| Ground |
|---|
| **Semantically coherent in form** — one object, one anchor context, a governed change to its state |
| **Not decision-ready** — its plainest reading is under-determined across three sub-readings (U-1, U-2, U-3), and **the corpus does not select among them** |
| U-1 presupposes a **mutable total quantity** that C-8 does not establish |
| U-2 requires the **balance update rule** — which is **GQ-PE-8**, still OPEN |
| U-3 approaches Model D, and the corpus does not draw the line between additive extension and tranche attribution |
| Carries a **SEMANTIC RISK** in LC-S3, LC-S4, and LC-S7 |
| Requires 9 additional governance items (§9.8) |

### 20.3 Model B — NEW

**Classification:** ### **INSUFFICIENTLY DEFINED**

| Ground |
|---|
| Presupposes an **undecided cardinality rule** — the Identity Anchor decision expressly declined cardinality |
| Supplies **no discriminator** for the new object |
| Requires a **consumption selection rule that does not exist** |
| Requires a **holding-level balance rule that does not exist** |
| Produces an **under-count (7 vs 8)** or a **duplicate economic entitlement (12 vs 8)** under the two available quantity readings — **neither governed** |
| Carries **SEMANTIC RISK** in six of eight scenarios |
| **No source supports the model** — it is a structural reading |

### 20.4 Model C — REPLACE

**Classification:** ### **INSUFFICIENTLY DEFINED**

| Ground |
|---|
| The corpus states: **"REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE."** |
| Its central question is **not merely unanswered but unclassified** — whether REPLACE is a **semantic model** or a **representation** (§11.4) |
| If a representation, it belongs to **Technical Design — NOT AUTHORIZED** |
| If a semantic model, it requires governance on **R-1 … R-9**, all `OPEN — NOT GOVERNED` |
| Carries **SEMANTIC RISK** in LC-S3, LC-S4, and LC-S7 |
| **REPLACE cannot be made decision-ready without new governance** |

### 20.5 Model D — COMPOSED SINGLE OBJECT (TRANCHE-PRESERVING)

**Classification:** ### **INSUFFICIENTLY DEFINED**

| Ground |
|---|
| **Constructive** — no decision record proposes it |
| Its governing premises are **analysis-level only** (`STUDY_DUES_SD026_..._ANALYSIS.md` §12.2 and §12.3, a governance **analysis**, not a decision record) |
| The composability evidence's Session Ledger is the subject of **P-21** (arithmetic non-conservation) |
| Tranche attribution is **not a governed semantic concept** |
| Whether tranche structures are semantic or representational is undetermined — the latter falling to **Technical Design — NOT AUTHORIZED** |
| Its favourable risk profile (§13.6) is **conditional on an ungoverned premise**; a conditional profile is not a governed profile |
| Requires 6 additional governance items (§8.7) |

### 20.6 Model E — ACCUMULATION-DEFERRED

**Classification:** ### **INSUFFICIENTLY DEFINED**

| Ground |
|---|
| **Constructive** — no decision record proposes it |
| Its governing premise (**Family 1 §10 E6**) is **scope-limited to the qualification predicate**; its extension to the lifecycle is `OPEN — NOT GOVERNED` |
| The **evaluation point** is undefined |
| The relationship to the period concept is undefined (**GD-1 — OPEN**) |
| Deferral creates a representable state — a contribution recorded but not applied — that the corpus does not describe |
| Its interaction with **GQ-PE-1's permission** to create entitlement from a qualifying partial contribution is `OPEN — NOT GOVERNED` |
| Requires 6 additional governance items (§8.8) |

### 20.7 Readiness Summary

| Model | Classification |
|---|---|
| **A** — UPDATE | ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE** |
| **B** — NEW | ### **INSUFFICIENTLY DEFINED** |
| **C** — REPLACE | ### **INSUFFICIENTLY DEFINED** |
| **D** — COMPOSED SINGLE OBJECT | ### **INSUFFICIENTLY DEFINED** |
| **E** — ACCUMULATION-DEFERRED | ### **INSUFFICIENTLY DEFINED** |

| Classification | Count |
|---|---|
| `SEMANTICALLY COHERENT / DECISION-READY` | ### **0** |
| `SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE` | **1** |
| `INSUFFICIENTLY DEFINED` | **4** |
| `CONFLICTED WITH RATIFIED INVARIANT` | ### **0** |

### 20.8 The Explicit Statement

> ### **No lifecycle model is decision-ready.**
>
> ### **No model is selected. No model is ranked. No model is recommended.**
>
> ### **The Project Owner must make the GQ-PE-6 decision separately, once — or in conjunction with — the governance questions in §19 are addressed.**

---

## 19. Governance Questions

### 19.1 The Unresolved Questions Required for GQ-PE-6 Decision Readiness

> **These are questions. None is resolved here.**

#### A. Cardinality and Object Structure

| ID | Question | Status |
|---|---|---|
| **Q-LC-01** | May one Enrollment / Subject context hold more than one LessonEntitlement object? | `OPEN — NOT GOVERNED` |
| **Q-LC-02** | What is the identity cardinality within one Enrollment / Subject context? | `OPEN — NOT GOVERNED` |
| **Q-LC-03** | If multiple objects are permitted, what discriminates them? | `OPEN — NOT GOVERNED` |
| **Q-LC-04** | Is there a governed terminal state for an entitlement object? | `OPEN — NOT GOVERNED` |
| **Q-LC-05** | Is entitlement objecthood singular or plural per context? | `OPEN — NOT GOVERNED` |

#### B. The Lifecycle Object and Its Properties

| ID | Question | Status |
|---|---|---|
| **Q-LC-06** | What is the lifecycle object — the entitlement, its representation, or its state? | `OPEN — NOT GOVERNED` |
| **Q-LC-07** | Is a created entitlement's **total quantity** a mutable property? | `OPEN — NOT GOVERNED` |
| **Q-LC-08** | Is the **created quantity** distinct from the **balance**? | `OPEN — NOT GOVERNED` — C-8 separates the balance from the *creation condition*; it does not address the quantity-balance distinction |

#### C. Quantity Update Semantics

| ID | Question | Status |
|---|---|---|
| **Q-LC-09** | Which quantity basis applies to a subsequent contribution — accumulated or incremental? | `OPEN — NOT GOVERNED` |
| **Q-LC-10** | Is an updated quantity a **restatement** or an **addition**? | `OPEN — NOT GOVERNED` |
| **Q-LC-11** | Which UPDATE sub-reading applies — U-1 (quantity), U-2 (balance), or U-3 (additive extension)? | `OPEN — NOT GOVERNED` |
| **Q-LC-12** | How does the **monetary remainder** interact with a subsequent contribution? (**P-16**) | `OPEN — NOT GOVERNED` |
| **Q-LC-13** | Does cap / over-basis behaviour apply? | `OPEN — NOT GOVERNED` — E8: *"Cap behavior is UNGOVERNED"* |

#### D. Balance Semantics

| ID | Question | Status |
|---|---|---|
| **Q-LC-14** | What happens to the balance after a subsequent contribution? | **GQ-PE-8 — OPEN** |
| **Q-LC-15** | Is the balance a single cumulative number? | **GQ-PE-8 — OPEN** |
| **Q-LC-16** | Is there a holding-level balance distinct from per-object balances? | `OPEN — NOT GOVERNED` |

#### E. Consumption Preservation

| ID | Question | Status |
|---|---|---|
| **Q-LC-17** | What happens to already-consumed units on a subsequent contribution? | `OPEN — NOT GOVERNED` |
| **Q-LC-18** | Is a consumed quantity **irreversible**? | `OPEN — NOT GOVERNED` — no source states it |
| **Q-LC-19** | May a subsequent contribution affect an object's consumption history? | `OPEN — NOT GOVERNED` |
| **Q-LC-20** | Which object is decremented when multiple objects exist? | `OPEN — NOT GOVERNED` |

#### F. Contribution Lineage and History

| ID | Question | Status |
|---|---|---|
| **Q-LC-21** | Is contribution lineage required at the entitlement layer? | ### **NOT GOVERNED** |
| **Q-LC-22** | Must historical creation facts be preserved as governed artifacts? | `OPEN — NOT GOVERNED` |
| **Q-LC-23** | Is audit lineage of a supersession required? (**R-8**) | `OPEN — NOT GOVERNED` |

#### G. Boundary Interactions

| ID | Question | Status |
|---|---|---|
| **Q-LC-24** | Is the lifecycle consequence governed by the **Financial Basis version**? | `OPEN — NOT GOVERNED` — **P-20**; **EL-DEC-4** |
| **Q-LC-25** | Is the lifecycle consequence governed by the **period**? | `OPEN — NOT GOVERNED` — **GD-1 OPEN** |
| **Q-LC-26** | How does the lifecycle interact with **carry-over**? | `OPEN — NOT GOVERNED` |
| **Q-LC-27** | How does the lifecycle interact with **group change**? | `OPEN — NOT GOVERNED` |
| **Q-LC-28** | How does the lifecycle interact with **subject change**? | **SEMANTIC RISK** — **P-24** |

#### H. Duplication and Truth

| ID | Question | Status |
|---|---|---|
| **Q-LC-29** | May a lifecycle model create **duplicate economic entitlement**? | `OPEN — NOT GOVERNED` — the over-count finding (§10.7, §13.4) |
| **Q-LC-30** | What does **ADR-046 §15 Inv-12** (*"No second source of truth is created"*) require of a multi-object holding? | `OPEN — NOT GOVERNED` |
| **Q-LC-31** | Does the analysis-level duplicate-entitlement invariant (**P-26**) have a ratified basis? | ### **NO** |

#### I. REPLACE Semantics

| ID | Question | Status |
|---|---|---|
| **Q-LC-32** | Is REPLACE a semantic model or a representation? | `OPEN — NOT GOVERNED` |
| **Q-LC-33** | R-1 … R-9 (§11.3) | `OPEN — NOT GOVERNED` |
| **Q-LC-34** | Is REPLACE distinguishable from UPDATE? | `OPEN — NOT GOVERNED` |

#### J. Interaction With GQ-PE-8

| ID | Question | Status |
|---|---|---|
| **Q-LC-35** | Does the GQ-PE-6 answer determine items 8-1 … 8-9 of §18.3? | ### **YES — as analysed** |
| **Q-LC-36** | Is the consumed-unit restoration risk live under the selected model? | ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |

### 19.2 Question Count and Classification

| Classification | Count |
|---|---|
| **Cardinality / object structure** | **5** |
| **Lifecycle object and properties** | **3** |
| **Quantity update semantics** | **5** |
| **Balance semantics** | **3** |
| **Consumption preservation** | **4** |
| **Contribution lineage and history** | **3** |
| **Boundary interactions** | **5** |
| **Duplication and truth** | **3** |
| **REPLACE semantics** | **3** |
| **Interaction with GQ-PE-8** | **2** |
| ### **Total governance questions** | ### **36** |

**All 36 remain unresolved.** **None is answered by this preparation.**

---

## 21. Preservation Verification

### 21.1 Ratified and Decided Baseline — Verified Unchanged

| # | Item | Result |
|---|---|---|
| 1 | **Identity Anchor D — ENROLLMENT / SUBJECT** | ✅ **UNCHANGED** — cited, not reopened |
| 2 | **GQ-PE-1 = OPTION A** | ✅ **UNCHANGED** |
| 3 | **GQ-PE-2 = FAMILY 1** | ✅ **UNCHANGED** |
| 4 | **MP-1 = B** | ✅ **UNCHANGED** |
| 5 | **Decision 0 = PATH B** | ✅ **UNCHANGED** |
| 6 | **G-DEC-1..5** | ✅ **UNCHANGED** |
| 7 | **PC-DEC-1..4** | ✅ **UNCHANGED** |
| 8 | **PP-DEC-1..3** | ✅ **UNCHANGED** |
| 9 | **SD-026-D-1..4** | ✅ **UNCHANGED** |
| 10 | **ADR-046** | ✅ **UNCHANGED** — read-only |
| 11 | **ADR-047** | ✅ **UNCHANGED** — read-only |
| 12 | **GQ-PE-8** | ✅ **REMAINS OPEN** |
| 13 | **GQ-PE-6 → GQ-PE-8** | ✅ **REMAINS SOFT — direction not reversed** |

### 21.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No source artifacts modified | ✅ **NONE** |
| 2 | No code modified | ✅ **NONE** |
| 3 | No schema modified | ✅ **NONE** |
| 4 | No migration modified | ✅ **NONE** |
| 5 | No API modified | ✅ **NONE** |
| 6 | No UI modified | ✅ **NONE** |
| 7 | No tests modified | ✅ **NONE** |
| 8 | No ORM model created | ✅ **NONE** |
| 9 | No event modified | ✅ **NONE** |

### 21.3 Provenance — Preserved

| # | Finding | Classification | Preserved |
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
| **P-25** | Identity-titled corpus section does not define LessonEntitlement identity | **UNRESOLVED — ABSENCE** | ✅ |
| **P-26** | Citation scope in a duplicate-entitlement invariant | **UNRESOLVED — CITATION SCOPE** | ✅ |

**Thirteen provenance findings preserved. Zero reconciled. Zero source artifacts rewritten.**

### 21.4 Additional Preservation Statements

| # | Statement | Result |
|---|---|---|
| 1 | No lifecycle model selected | ✅ CONFIRMED |
| 2 | No model ranked or scored | ✅ CONFIRMED |
| 3 | No model recommended | ✅ CONFIRMED |
| 4 | No cardinality rule created | ✅ CONFIRMED |
| 5 | No quantity rule created | ✅ CONFIRMED |
| 6 | No balance rule created | ✅ CONFIRMED |
| 7 | No consumption rule created | ✅ CONFIRMED |
| 8 | No period / version identity rule created | ✅ CONFIRMED |
| 9 | No transfer rule created | ✅ CONFIRMED |
| 10 | No lineage rule created | ✅ CONFIRMED |
| 11 | REPLACE not silently defined | ✅ CONFIRMED |
| 12 | UPDATE not interpreted as a technical operation | ✅ CONFIRMED |
| 13 | Calculation not collapsed into lifecycle | ✅ CONFIRMED |
| 14 | Finance aggregation semantics not transferred into entitlement identity | ✅ CONFIRMED |
| 15 | The consumed-unit restoration risk detected, not prohibited | ✅ CONFIRMED |
| 16 | No dependency created or reversed | ✅ CONFIRMED |
| 17 | No provenance finding reconciled | ✅ CONFIRMED |
| 18 | No implementation or Technical Design authorized | ✅ CONFIRMED |

---

## 22. Implementation Boundary

### 22.1 Authorization Status

> ### **Implementation Authorization: `NOT AUTHORIZED`**
>
> ### **Technical Design Authorization: `NOT AUTHORIZED`**

### 22.2 Prohibited Actions

This preparation does **NOT**:

| # | Not done |
|---|---|
| 1 | write code |
| 2 | change schema |
| 3 | create migrations |
| 4 | change API |
| 5 | create ORM models |
| 6 | create tests |
| 7 | modify events |
| 8 | implement lifecycle |

### 22.3 Governing Principle — Preserved

> **From `I-004_GDEC_RATIFICATION_DECISION.md` §10, verbatim:**
>
> ### *"Implementation authorization is NOT implied by architecture approval or governance ratification. A decision that is ratified or approved does not authorize implementation. Implementation requires a separate, explicit authorization act."*

**This preparation is not even a ratification. It is a preparation. Neither implementation nor Technical Design is authorized.**

### 22.4 Implementation Gates — Unchanged

| Gate | Status |
|---|---|
| I-004 implementation authorization | ### **NOT GRANTED** |
| GD-1 — *"Must be resolved before implementing carry-over mechanics and entitlement balance computation"* | **UNRESOLVED** |
| SD-026 — *"Must be resolved before implementing entitlement creation logic"* | **OPEN** |
| SD-017 — *"Must be resolved before implementing consumption logic for ABSENT"* | **OPEN** |

**None is affected, advanced, or satisfied by this preparation.**

---

## 23. Conclusion

### 23.1 What This Preparation Establishes

| Established (analysis only) |
|---|
| **Five lifecycle models** are analyzed: A — UPDATE · B — NEW · C — REPLACE · D — COMPOSED SINGLE OBJECT · E — ACCUMULATION-DEFERRED |
| **Calculation ≠ Lifecycle** — the arithmetic does not answer the lifecycle question (§8.2) |
| **A second open input compounds every scenario** — the quantity basis (accumulated vs incremental) is itself `OPEN — NOT GOVERNED` (§8.3) |
| **UPDATE's plainest reading is under-determined** across three sub-readings (U-1, U-2, U-3) that the corpus does not distinguish (§9.3) |
| **NEW presupposes an undecided cardinality rule**, supplies no discriminator, and produces either an under-count or a **duplicate economic entitlement** (§10) |
| **REPLACE is not merely unanswered but unclassified** — the corpus does not establish whether it is a semantic model or a representation (§11) |
| **Two additional candidate models are revealed by the corpus** and documented neutrally: Model D and Model E (§8.7, §8.8) |
| **The consumed-unit restoration risk is located precisely** at the U-2 sub-reading — where the balance is targeted at the recalculated aggregate (§13.3) |
| **No model is decision-ready.** 0 `DECISION-READY`; 1 `REQUIRES ADDITIONAL GOVERNANCE`; 4 `INSUFFICIENTLY DEFINED`; 0 `CONFLICTED WITH RATIFIED INVARIANT` (§20.7) |
| **36 governance questions** are required for GQ-PE-6 decision readiness; all 36 remain unresolved (§19) |
| **9 of 10 enumerated GQ-PE-8 sub-questions depend on the GQ-PE-6 result** (§18.3) |
| **No lifecycle model produces a governed outcome in any scenario** (§12.5) |

### 23.2 What This Preparation Does Not Establish

| Not established |
|---|
| Which lifecycle model applies |
| Any ranking, ordering, or preference among models |
| Any cardinality rule |
| The quantity basis |
| Any balance rule |
| Any consumption rule |
| Any period or version identity rule |
| Any transfer rule |
| Any lineage rule |
| Any implementation or Technical Design obligation |

### 23.3 Final State

> ### **GQ-PE-6 = OPEN**
>
> ### **Identity Anchor = RESOLVED**
>
> ### **UPDATE = NOT SELECTED**
>
> ### **NEW = NOT SELECTED**
>
> ### **REPLACE = NOT SELECTED**
>
> ### **GQ-PE-8 = OPEN**
>
> ### **No lifecycle decision has been made.**
>
> ### **No implementation authorized.**

### 23.4 Closing Statement

> **This is a decision preparation artifact.**
>
> **It prepares the Project Owner for the GQ-PE-6 lifecycle decision.**
>
> **It does not make that decision, and it does not indicate which model the decision should select.**

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**GQ-PE-6:** **OPEN**
**Identity Anchor:** **RESOLVED — D — ENROLLMENT / SUBJECT**
**UPDATE:** **NOT SELECTED**
**NEW:** **NOT SELECTED**
**REPLACE:** **NOT SELECTED**
**GQ-PE-8:** **OPEN**
**Technical Design:** **NOT AUTHORIZED**
**Implementation:** **NOT AUTHORIZED**
**Models selected:** NONE · **Models ranked:** NONE
**Lifecycle decisions made by this document:** NONE
