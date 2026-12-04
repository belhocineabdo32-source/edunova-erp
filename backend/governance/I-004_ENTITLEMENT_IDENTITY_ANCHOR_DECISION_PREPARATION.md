# I-004 — ENTITLEMENT IDENTITY ANCHOR — DECISION PREPARATION

**Document Type:** Governance Decision Preparation
**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**Implementation Authorization:** `NOT AUTHORIZED`
**Date:** 2026-10-03
**Subject:** Preparation of the Project Owner decision on the governed identity anchor of a Lesson Entitlement

---

## 0. Critical Governance Boundary

This artifact is **DECISION PREPARATION ONLY**.

It does **NOT** make, imply, or ratify any governance decision.

### 0.1 Prohibited Actions

This artifact does **NOT**:

- decide the Entitlement Identity Anchor
- select any identity anchor
- decide GQ-PE-6
- select UPDATE
- select NEW
- select REPLACE
- recommend UPDATE
- recommend NEW
- recommend REPLACE
- create a new entitlement lifecycle rule
- create a new business rule
- modify GQ-PE-1
- modify GQ-PE-2
- modify MP-1
- modify GQ-PE-8
- modify ADR-046
- modify ADR-047
- modify the Integration Contract source
- modify any frozen governance artifact
- authorize Technical Design
- authorize implementation
- modify code
- modify schema
- modify migrations
- modify API
- modify UI
- modify tests

### 0.2 Gap Discipline

> **If the source corpus does not establish a semantic fact, this artifact writes:**
>
> ### `OPEN — NOT GOVERNED`
>
> **The gap is not filled using general knowledge or assumptions.**

### 0.3 Method Boundary

No missing semantics are inferred from general software architecture knowledge. The governance corpus is the sole source of truth.

**No decision has been made. GQ-PE-6 remains OPEN. The Entitlement Identity Anchor remains NOT DECIDED.**

---

## 1. Authoritative Source Corpus

### 1.1 Corpus Inspected

All artifacts were inspected **read-only**. The **complete current version** of each was read; summaries were not relied upon.

| # | Artifact | Location | Use |
|---|---|---|---|
| 1 | `I-004_GQ_PE6_DECISION_PREPARATION.md` | `backend/governance/` | Prior preparation; scenario set; provenance P-14…P-19 |
| 2 | `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` | `backend/governance/` | Direct predecessor; six anchors; ten-dimension matrix; P-20 |
| 3 | `I-004_GQ_PE1_DECISION_RECORD.md` | `backend/governance/` | Ratified Entitlement Creation boundary |
| 4 | `I-004_GQ_PE2_DECISION_RECORD.md` | `backend/governance/` | Ratified Family 1 Sufficiency Predicate |
| 5 | `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` | `backend/governance/` | Dependency baseline; Q-06; SOFT-1 |
| 6 | `I-004_SD026-D_DECISION_RECORD.md` | `backend/governance/` | D-1…D-4; deferred sub-case register |
| 7 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | `backend/governance/` | PC-DEC / PP-DEC baseline; §9.1; §11 |
| 8 | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | `backend/governance/` | §16 #3 three-dimension model |
| 9 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | `backend/governance/` | INV-1…INV-19; §4.2; **§9 F1-Q5**; **§10 E1–E8** |
| 10 | **`I-004_GDEC_RATIFICATION_DECISION.md`** | `backend/governance/` | **G-DEC-1…G-DEC-5 decision text; §5 boundaries; §6 dependency semantics; §7 preserved; §9 EL-DEC / NM-DEC registers** |
| 11 | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | `governance/` | Ownership; §12, §13, §14, §15, §16, §17 |
| 12 | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | `governance/` | A1 / B1 / C1 / D1; ND register |
| 13a | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | `governance/` | SD-012…SD-037; GD-1 |
| 13b | **`governance/STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md`** | `governance/` | **§11 Identity and Correlation Concepts; §12 Source-of-Truth Rules; §13 Business Invariants; §15 Open Questions; §17 Board Decision Required** |
| 13c | **`governance/STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md`** | `governance/` | **§12 Carry-Over; §13 Group Change; §14 Subject Change; §15 Scenario Matrix; §16 SD-026 Invariant Matrix; §17 Candidate Governance Models** |
| 13d | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | `governance/` | §16 Board Decision Matrix |
| 13e | `governance/STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md` | `governance/` | Ownership boundaries |
| 14a | **`governance/FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md`** | `governance/` | **§13 Payment / Allocation Model; §14 Prepaid Lesson Cycle; §16 B1–B6 Reconciliation; §17 Contradictions Found** |
| 14b | `backend/governance/EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | `backend/governance/` | Generic financial/entitlement configuration review |
| 14c | `backend/governance/I-004_GDEC_GENERICITY_CONFIGURATION_GOVERNANCE_PROPOSAL.md` | `backend/governance/` | G-DEC source proposal |
| 14d | `backend/governance/I-004_GDEC_AFFECTED_ARTIFACT_ALIGNMENT_REVIEW.md` | `backend/governance/` | G-DEC downstream alignment |
| 15 | `backend/governance/I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | `backend/governance/` | C-1…C-12; §4.2 separations; §9 scenarios; §10 GQ-PE-6 / GQ-PE-8 |
| 16 | `backend/governance/I-004_DECISION_0.md` · `I-004_DECISION_0_BOARD_DECISION.md` · `I-004_DECISION_0_PATH_ANALYSIS.md` | `backend/governance/` | Decision 0 = PATH B baseline |

### 1.2 Read-Only Discipline

> **No source artifact was rewritten. No source artifact was modified. Source terminology, provenance, and classifications are preserved.**

### 1.3 Staleness Classifications Preserved

| Source | Classification | Basis |
|---|---|---|
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 interaction model | **PROVENANCE CONTRADICTION** | Sequential model contradicts SD-026-D-2 = D and C-6 ≠ C-9 (P-14) |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §11.2 `[D] BLOCKED` | **HISTORICAL** | Pre-dates SD-026-D decision (P-15) |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.2 remainder "accumulation" | **UNRESOLVED** | PC-DEC-3 establishes preservation (P-16) |
| `I-004_GDEC_RATIFICATION_DECISION.md` §5 rows 7–9; §9 registers | **HISTORICAL — superseded in substance** | Records PC-DEC / SD-026-D / sufficiency predicate as unresolved; each has since been ratified or decided (P-23, §22.4) |
| `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §14 / §15 / §17 open items | **HISTORICAL — superseded in substance** | Predicates "partial payment creates entitlement" and the sufficiency rule as NOT DECIDED; GQ-PE-1 and GQ-PE-2 have since decided them (P-23, §22.4) |
| `STUDY_DUES_SD026_..._ANALYSIS.md` §16.2 INV-P1…INV-P4 | **HISTORICAL — superseded in substance** | Records partial-payment entitlement as OPEN for SD-026; GQ-PE-1/GQ-PE-2 have since decided the permission and the predicate (P-23, §22.4) |
| `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 INV-02 | **PROVENANCE CONTRADICTION** | "Entitlement is a session count" conflicts with ratified G-DEC-1 = C unit-type configurability (P-22, §22.3) |
| `STUDY_DUES_SD026_..._ANALYSIS.md` §12.3 Session Ledger | **PROVENANCE CONTRADICTION** | Ledger arithmetic is non-conserving and disagrees with the stated carry-over example (P-21, §22.2) |

**None of the above is reconciled. Each is preserved and recorded.**

---

## 2. Current Governance Baseline — Must Preserve

The following are already governed. **They are NOT reopened by this artifact.**

### 2.1 GQ-PE-2 — Family 1 — Independent Monetary Threshold

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT

where Unit Value = Financial Basis Amount / Unit Quantity
```

**Status: RATIFIED.**

### 2.2 GQ-PE-1 — Partial Contribution Creates Entitlement

> Where a Financial Contribution satisfies the ratified Family 1 Sufficiency Predicate, a partial contribution — that is, a contribution less than the full Financial Basis Amount — is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

**Status: RATIFIED (OPTION A).**

### 2.3 MP-1 — Cumulative Contribution

> Payments allocated to the same Financial Basis are accumulated as a governed financial contribution.

**Status: DECIDED — MP-1 = B (CUMULATIVE CONTRIBUTION).**

### 2.4 Decision 0 = PATH B

**Status: PRESERVED.** Not reopened.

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

**And the sequence:**

```
Sufficiency
   →
Entitlement Creation
   →
Usability
```

### 2.6 Ownership Baseline

| Bounded Context | Owns |
|---|---|
| **Finance** | monetary truth / financial contribution / allocation |
| **Enrollment** | entitlement policy and lifecycle |
| **Group** | governed pricing / session configuration |

### 2.7 Unit Value Derivation (Family 1 §4.2)

| Component | Source | Governance |
|---|---|---|
| Financial Basis Amount | Group configuration | G-DEC-4 (Group owns Amount) |
| Unit Quantity | Group configuration | G-DEC-2, G-DEC-4 (Group owns Unit Quantity) |
| **Unit Value** | Derived: Amount / Quantity | Derivable from existing G-DEC fields; no new configuration concept required |

**No baseline component is reinterpreted.**

---

## 3. Current GQ-PE-6 State

### 3.1 Status

> ### **GQ-PE-6 = OPEN**

**No lifecycle model has been selected.**

| Lifecycle model | Status |
|---|---|
| **UPDATE** | **NOT SELECTED** |
| **NEW** | **NOT SELECTED** |
| **REPLACE** | **NOT SELECTED** |

### 3.2 What the Predecessor Artifact Established

`I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` (Rev 1.0) established, without deciding:

| # | Finding |
|---|---|
| 1 | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| 2 | Entitlement **scope** is governed (per subject enrollment — SD-013 / SD-014 / ADR-046 §15 Inv-2); entitlement **identity** is not |
| 3 | Financial accumulation identity ≠ entitlement identity — C-3 defines the Accumulated Contribution as *"a financial FACT, not an entitlement determination"* |
| 4 | Identity and quantity are orthogonal; identity and balance are distinct |
| 5 | **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**: a balance-targeted recalculation based on accumulated contribution may restore already-consumed entitlement |
| 6 | **REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE** |
| 7 | Contribution Lineage (entitlement level) is **NOT GOVERNED** |
| 8 | Version-aware **evaluation** is governed; version-aware **aggregation/identity** is not (P-20) |
| 9 | GQ-PE-6 → GQ-PE-8, **SOFT** — direction preserved |

### 3.3 Purpose of This Artifact

> **To prepare the Project Owner decision concerning the identity anchor.**
>
> **It must not make that decision.**

---

## 4. Decision Question

### 4.1 The Formal Decision Question

> ### **"What is the governed identity anchor of a Lesson Entitlement?"**

### 4.2 Why the Question Must Be Separated from Adjacent Questions

The corpus itself establishes that these are distinct. **Defining one does not define another.**

| Adjacent question | Separation basis | Why the identity question is not answered by it |
|---|---|---|
| **Entitlement quantity** | **C-5 ≠ C-7** (computed result ≠ creation) | Quantity is a magnitude. C-5 is *"a computed FACT"*. A computed figure carries no identity. A quantity can be stated without saying **how many objects** carry it. |
| **Entitlement balance** | **C-8** — *"the current number of unconsumed entitlement units on a LessonEntitlement record. This is a lifecycle STATE, not a creation condition."* | Balance is a **state**; identity is **objecthood**. C-8 explicitly detaches the state from the creation condition. |
| **Financial accumulation** | **C-3** — *"a financial FACT, **not an entitlement determination**"*; INV-9 | Accumulation defines a **magnitude boundary** on the financial side. It says nothing about entitlement objecthood. |
| **Calculation** | **C-4**; **SD-026-D-2 = D**; INV-10 | Calculation produces a number. It is not the authorization condition (GQ-PE-1 §6.3) and is not the identity rule. |
| **Sufficiency** | **C-3 ≠ C-6**; **PP-DEC-2**; INV-15 | Sufficiency is a **verdict** (SUFFICIENT / NOT SUFFICIENT). A verdict has no identity cardinality. |
| **Usability** | **C-7 ≠ C-9**; **ADR-046** | Usability is a downstream lifecycle determination. It presupposes the object exists; it does not define it. |
| **Consumption history** | **C-8** — cadence *"After Creation; updated by consumption"*; **SD-015** | Consumption **mutates state on an existing object**. It presupposes identity; it does not establish it. |

### 4.3 The Consequence of Conflation

| Conflation | What it would wrongly produce |
|---|---|
| Identity = Quantity | *"One entitlement of 4 units, then one of 8"* would be read as an identity answer. It is a quantity answer. (§9 tests this.) |
| Identity = Balance | *"The balance changed"* would be read as *"the object changed"*. C-8 forbids this reading. |
| Identity = Financial accumulation | *"The contributions summed"* would be read as *"the entitlements merged"*. C-3 forbids this reading. |
| Identity = Calculation | *"It recalculated to 8"* would be read as *"it is the same entitlement of 8"*. C-4 ≠ C-6 / C-5 ≠ C-7 forbid this. |
| Identity = Sufficiency | *"It is SUFFICIENT"* would be read as *"an entitlement exists"*. PP-DEC-2 and the mandatory separation forbid this. |
| Identity = Usability | *"It is usable"* would be read as *"it is the same entitlement"*. C-7 ≠ C-9 forbids this. |
| Identity = Consumption history | *"It was consumed from"* would be read as *"it is the same entitlement"*. Consumption presupposes identity. |

### 4.4 Source Verification of the Separation

**The corpus states the separations itself.** From `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §4.2 — the mandatory separations table:

| Separation | Authority | Violation |
|---|---|---|
| C-1 ≠ C-4 | ADR-035, ADR-046 | *"Finance would own entitlement calculation"* |
| C-3 ≠ C-6 | SD-026-D-1, PP-DEC-2 | *"Financial fact would determine sufficiency"* |
| C-4 ≠ C-6 | SD-026-D-2 (RATIFIED) | *"Calculated quantity would establish sufficiency"* |
| C-5 ≠ C-7 | SD-026-D-2, PP-DEC-2 | *"Computed result would automatically create entitlement without governed authorization"* |

> **No separation row in the corpus names an identity concept.** The corpus separates Calculation, Sufficiency, Creation, and Usability from one another — and does not separate any of them from an entitlement **identity** rule, because no identity rule exists.

**This is why the identity question survives every existing decision.**

### 4.5 What This Section Does Not Do

**It does not answer the decision question.** It establishes the question's **independence** from seven adjacent questions, and nothing more.

---

## 5. What Is "Identity Anchor"?

### 5.1 Semantic Definition of the Question

An **identity anchor** answers:

> ### **"What makes a Lesson Entitlement the SAME semantic entitlement across time and across subsequent financial contributions?"**

Equivalently, an identity anchor determines:

| # | Determined by an identity anchor |
|---|---|
| 1 | When two observations are observations of **the same** entitlement |
| 2 | When two observations are observations of **different** entitlements |
| 3 | Whether a subsequent qualifying contribution names a **pre-existing** object |
| 4 | Whether a subsequent qualifying contribution brings a **new** object into being |
| 5 | What properties **must remain invariant** for identity to be preserved |

**The question is not:**

- what an entitlement **contains** (quantity — §9)
- what an entitlement **currently has left** (balance — §10)
- what an entitlement **has been through** (consumption history — §11)
- **when** an entitlement comes into being (Creation trigger — §7.3, Q-IA-16)
- what an entitlement **derives from** (lineage — §13)

### 5.2 The Five Distinctions

| Term | Question it answers | Governed? |
|---|---|---|
| **Identity** | Which object is this? | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| **Quantity** | How many units was it created to carry? | **PARTIALLY** — creation is governed; the quantity **basis** (accumulated vs incremental) is `OPEN — NOT GOVERNED` |
| **Balance** | How many units remain unconsumed? | Definition governed (C-8); **representation** OPEN (GQ-PE-8) |
| **Lifecycle** | What transitions may it undergo? | **PARTIALLY** — Enrollment owns it (ADR-046 §12; INV-3); the specific transitions are `OPEN — NOT GOVERNED` |
| **Lineage** | What is it traceable to? | **NOT GOVERNED** at the entitlement level (§13) |

### 5.3 Is "Identity Anchor" Formally Defined in the Corpus?

A corpus-wide inspection — including the section explicitly titled *"Identity and Correlation Concepts"* (`STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11) — returns:

| Candidate definitional source | What it defines | Does it define an entitlement identity anchor? |
|---|---|---|
| `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11.1 *"Conceptually Required Identities"* | Enrollment · Subject Enrollment · FinancialContract · Invoice · Payment | **NO.** The list enumerates the **cross-boundary correlation identities**. **LessonEntitlement is not among them.** |
| Same doc §11.2 *"Important Identity Distinctions"* | *"Student ≠ Payer"* (SD-036, ADR-037) · *"Guardian ≠ Billing Account"* (SD-037, ADR-037) | **NO.** These are financial-party distinctions. |
| Same doc §11.3 *Technical Payload Distinction* | *"The exact technical representation (field names, types, serialization) is a downstream integration contract decision."* | **NO.** Explicitly defers representation. |
| Same doc §15 Q-6 / §17 Q-6 | *"What correlation identity is required between Finance and Enrollment? | **PARTIALLY ANSWERED — enrollment_id is required; additional identity is DOWNSTREAM**"* | **NO.** This answers a **correlation** identity question for the financial fact, not the entitlement identity question. |
| Same doc §16 | *"The financial fact is identified by enrollment (FinancialContract.enrollment_id)"* | **NO.** The **financial fact** is identified by enrollment. The entitlement's identity is not addressed. |
| ADR-046 | Ownership, scope, integration principles, invariants | **NO.** ADR-046 §16 lists the detailed Payment → Entitlement integration contract as `NOT YET`. |
| ADR-046 §15 Inv-2 | *"Entitlement is scoped to the correct subject enrollment"* | **NO.** **Scope**, not identity cardinality (§7.4, §6.1). |
| G-DEC-1…5 | Unit type, unit quantity, Financial Basis, pricing ownership, effective dating | **NO.** Configuration governance. |

> ### **NO GOVERNED IDENTITY ANCHOR ESTABLISHED**

### 5.4 Two Adjacent Governed Identity Statements — Recorded, Not Transferred

Two **governed** identity statements exist in the corpus. **Neither is about the entitlement object**, and neither is transferred by this artifact.

| # | Governed statement | Source | What it governs | What it does **NOT** govern |
|---|---|---|---|---|
| 1 | *"The financial fact is identified by enrollment, not by student."* · *"enrollment_id is required"* | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11.2, §15 Q-6, §16, §17 Q-6 | The **financial fact's** identification/correlation across the Finance → Enrollment boundary | **The entitlement object's identity.** The statement's grammatical subject is the *financial fact*. |
| 2 | *"Entitlement is scoped to the correct subject enrollment"* | ADR-046 §15 Inv-2; SD-013; SD-014 | The **scope** within which entitlement is valid | **Identity cardinality within that scope.** Two entitlements could both be correctly scoped (§6.1). |

> **Neither statement is an identity anchor. Neither is treated as one.** Their existence is recorded because a reader might mistake statement 2 for Anchor D; §7.4 and §6.1 address that distinction directly.

---

## 6. Fixed Semantic Distinctions

For each concept: **what is explicitly supported by the corpus** · **what is NOT established** · **is identity governed** · **owner, only where explicitly supported**.

**Ownership is not inferred.**

---

### 6.1 Financial Basis Identity

**Explicitly supported.** Financial Basis is a governed cross-BC concept — **INV-18**; **G-DEC-3 = A**. Its **total governance meaning**: *"Financial Basis is adopted as a governed cross-BC concept. **Its detailed structure, ownership boundaries within the concept, lifecycle, and delivery semantics require subsequent governance.**"* Group provides the governed pricing inputs (Amount, Unit Type, Unit Quantity) — **G-DEC-4 = B**. It is the source of **Unit Value** (Family 1 §4.2). **G-DEC-5 = A**: pricing configuration is **effective-dated AND versioned** — *"(1) version history answering 'what changed?' and (2) effective start/end dates answering 'when does this configuration apply?'"*

**Not established.**

| # | Not established |
|---|---|
| 1 | The Financial Basis's **detailed structure** — G-DEC-3: *"require[s] subsequent governance"* |
| 2 | Whether V1 and V2 are **one** Financial Basis in two temporal states or **two** Financial Bases (§12) |
| 3 | Whether the concept has a **lifecycle identity** distinct from its version state |
| 4 | **Version retention policy** — G-DEC-5 Explicit Non-Decisions: *"does NOT decide version retention policy"* |
| 5 | **Effective dating granularity** — G-DEC-5 Explicit Non-Decisions: *"does NOT decide effective dating granularity"* |
| 6 | Whether a Financial Basis can exist **without** a Group pricing configuration |

**Identity governed?** **PARTIAL.** The concept is governed; its **temporal identity** is governed in the sense that G-DEC-5 establishes version + effective dating. Its **cross-version identity** — whether a version transition is identity-preserving or identity-breaking — is `OPEN — NOT GOVERNED` (P-20; §12).

**Owner.** Group provides the pricing inputs (G-DEC-4 = B). Cross-BC concept (G-DEC-3 = A). **Detailed ownership boundaries within the concept remain subject to subsequent governance** — G-DEC-3, verbatim. **No owner is assigned to the concept's identity rule.**

---

### 6.2 Financial Contribution Identity

**Explicitly supported.** **C-1:** *"The monetary amount that Finance has recorded as paid toward a specific Financial Basis. This is a financial FACT, not a governance determination."* Lifecycle position: **Payment recording**. **INV-14:** a partial payment is a financial fact. **INV-2 / ADR-035:** Finance owns monetary truth.

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether two partial payments toward the same basis are **one** financial contribution in two parts or **two** financial contributions |
| 2 | Whether a contribution has a **governed identifier** at the financial layer relevant to entitlement |
| 3 | Whether a contribution's identity is **permanent** or **dissolved on accumulation** |

**Identity governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.**

**Owner.** **Finance** — C-1 and INV-2.

---

### 6.3 Payment Allocation Identity

**Explicitly supported.** **C-2:** *"Finance's determination of which Financial Basis a payment (or portion thereof) is allocated to. Allocation is Finance's monetary truth."* **SD-026-D-3 = D (ALLOCATION-DRIVEN)**; **INV-11**.

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether allocation is a **financial identity** or only a targeting reference |
| 2 | Whether allocation **persists** (is queryable) after accumulation |
| 3 | **Which Financial Basis version** is the applicable one — F1-Q5, verbatim: *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."* |

**Identity governed?** **PARTIAL.** Allocation determines **which Financial Basis** a contribution reaches — a governed **targeting** semantic. It does **not** determine contribution identity within that basis, nor any entitlement identity.

**Owner.** **Finance (allocation truth)** — C-2.

---

### 6.4 Accumulated Contribution

**Explicitly supported.** **C-3:** *"The sum of all allocated Financial Contributions to a specific Financial Basis. **This is a financial FACT, not an entitlement determination.**"* **MP-1 = B**; **INV-9**; **INV-16**.

**Family 1 §10 E6 adds a governed statement about the accumulation's role:** *"**D-1 and MP-1 preserved:** accumulation creates a governed financial contribution; Enrollment evaluates the accumulated amount. **Individual payments are NOT independently evaluated — the accumulated total (250) is the input to the qualification predicate.**"* E6's own Governance Gap column records: *"**Accumulation timing (GQ-PE-6)**"*.

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether accumulation **spans a Financial Basis version boundary** (§12) |
| 2 | Whether E6's *"Individual payments are NOT independently evaluated"* extends beyond **the qualification predicate** to **Calculation** — the sentence's stated scope is the predicate (§9.5) |
| 3 | Whether accumulation has a **governed scope of identity** or is a derived figure |

**Identity governed?** **PARTIAL.** Accumulation has a governed **scope** — *"per specific Financial Basis"* — and a governed **role** — the input to the qualification predicate (E6). It has **no entitlement identity** — by its own definition (C-3).

**Owner.** **Finance (monetary truth, MP-1)** — C-3.

---

### 6.5 Calculation

**Explicitly supported.** **C-4:** *"The governed computation of entitlement quantity from the Accumulated Contribution **and the applicable Group configuration** (unit type, unit quantity, amount). May include proportional calculation where institutionally enabled (PC-DEC-1)."* **PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER**; **INV-7**. **SD-026-D-2 = D**; **INV-10**. Family 1 §4.2 Fig. 4.3: *"Calculation **may be evaluated independently** of Sufficiency"*; *"Calculation result **MUST NOT** establish Sufficiency."*

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether Calculation for a **subsequent** contribution is computed over the **accumulated total** (Q2) or **per contribution** (Q1) — the divergence at S4 (7 vs 8) and the coincidence at S6 (§9.4) |
| 2 | Whether Calculation **re-runs** on each contribution or is computed once |
| 3 | Cap behaviour when the accumulated total exceeds the configured basis (E8: *"Cap behavior is UNGOVERNED"*) |

**Identity governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.** Calculation produces a quantity.

**Owner.** **Enrollment (entitlement policy)** — C-4.

---

### 6.6 Calculated Entitlement Quantity

**Explicitly supported.** **C-5:** *"The RESULT of Calculation: N complete entitlement units + monetary remainder. This is a computed FACT, not a sufficiency determination."*

**Not established.** Whether a calculated quantity is **stored**, **restated**, or **discarded** on a subsequent contribution.

**Identity governed?** **NOT APPLICABLE** — a computed fact has no identity.

**Owner.** **Enrollment (computation result)** — C-5.

---

### 6.7 Lesson Entitlement Identity

**Explicitly supported.** The **object** is governed:

| Aspect | Governed statement | Source |
|---|---|---|
| Owner | Enrollment owns entitlement truth / lifecycle | ADR-046 §12; INV-3; ADR-046 §15 Inv-1 |
| Scope | *"Entitlement is scoped to the correct subject enrollment"* | ADR-046 §15 Inv-2; SD-013; SD-014 |
| No duplication | *"No second source of truth is created"* | ADR-046 §15 Inv-12 |
| Authoritative table | Enrollment authoritative for: Entitlement · Entitlement balance · Entitlement consumption · Carry-over | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §12 |
| Naming | *"LessonEntitlement"* is the **current** name; renaming is `OPEN` | NM-DEC-1 (G-DEC §9.5) |

**Not established.**

| # | Not established |
|---|---|
| 1 | **The identity anchor** — the formal question (§5.1) |
| 2 | **Identity cardinality within a governed scope** — one object or many |
| 3 | Whether identity survives a subsequent contribution |
| 4 | Whether identity survives a Financial Basis version change |
| 5 | Whether identity survives group / subject change (§14) |
| 6 | Whether identity survives carry-over (§15) |
| 7 | Whether "LessonEntitlement" is a stable name — **NM-DEC-1 = [D] OPEN** |

**Identity governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.**

**Owner.** **Enrollment** — ADR-046 §12; INV-3. This is an ownership of the **object**, not of an identity rule (no identity rule exists to own).

---

### 6.8 Entitlement Quantity

**Explicitly supported.** Derived by contrast: C-5 is the **computed** quantity; C-8 is the **unconsumed** count. *"Entitlement Quantity"* is not a numbered source concept; it is the created counterpart of C-5, held on the entitlement object.

**Not established.** Whether an entitlement **has** a mutable total-quantity property at all — C-8 speaks only of unconsumed units.

**Identity governed?** **NOT APPLICABLE** — a quantity is a number.

**Owner.** **Enrollment** — by INV-3 (lifecycle) and ADR-046 §12. **This is a derived concept, not a source-defined one.**

---

### 6.9 Entitlement Balance

**Explicitly supported.** **C-8:** *"The current number of unconsumed entitlement units on a LessonEntitlement record. This is a lifecycle STATE, not a creation condition."* Cadence: *"After Creation; updated by consumption."* `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §12: **Enrollment is Authoritative** for *"Entitlement balance"*.

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether the balance is *"a single cumulative number"* or *"tracked per-payment"* — **GQ-PE-8, OPEN** |
| 2 | Whether a balance may be composed of units from **multiple** contributions (evidence exists at §12.2 of the SD-026 analysis, but as analysis, not governance — §10.4) |
| 3 | Any update rule for a subsequent contribution |

**Identity governed?** **NO GOVERNED IDENTITY ANCHOR ESTABLISHED.** C-8's phrasing *"on a LessonEntitlement record"* is singular; whether the singularity is a semantic requirement or a description of the then-current model is **not stated**.

**Owner.** **Enrollment** — C-8; ADR-046.

---

### 6.10 Consumption History

**Explicitly supported.** **SD-015:** *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* **SD-016:** EXCUSED preserves entitlement — *"Only PRESENT and LATE consume entitlement."* **ADR-046 §15 Inv-3, Inv-4, Inv-8.** `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §12: **Enrollment is Authoritative** for *"Entitlement consumption"*.

**Status note.** SD-015 / SD-016 are **Business Truth CONFIRMED / RATIFICATION NEEDED**. ADR-046 §17: *"**SD-017:** Must be resolved before implementing consumption logic for ABSENT."*

**Not established.**

| # | Not established |
|---|---|
| 1 | Whether a consumption **history** must be **preserved** as a governed artifact — what is governed is that consumption **decrements**, and that EXCUSED does not |
| 2 | Whether a consumed quantity is **irreversible** (§11) |
| 3 | Whether consumption is attributable to a specific contribution (§13) |
| 4 | ABSENT consumption — SD-017 **OPEN** |

**Identity governed?** **NOT GOVERNED as an identity-bearing artifact.** Consumption history is the **critical test surface** (§11).

**Owner.** **Enrollment** (consumes based on Attendance status — ADR-046 §15 Inv-3). Attendance owns attendance records (ADR-046 §15 Inv-11).

---

### 6.11 Contribution Lineage

**Explicitly supported.** **Financial allocation lineage only.** **C-2** makes allocation Finance's monetary truth; **SD-026-D-3 = D** makes allocation the determinant of which Financial Basis a contribution reaches; **INV-11**.

**Not established.** **Entitlement-level lineage.** No source defines it (§13).

**Identity governed?** **NOT GOVERNED.** No source definition exists.

**Owner.** **Not assignable.** No source assigns ownership of an entitlement-lineage rule.

---

### 6.12 Usability

**Explicitly supported.** **C-9:** *"The downstream determination of whether an entitlement unit may be consumed (e.g., attendance at a lesson session). This is a separate lifecycle determination."* **C-7 ≠ C-9** is mandatory. **SD-028** confirms financial debt does not automatically block attendance; **SD-029** confirms administrative blocking is separate.

**Not established.** The usability policy itself.

**Identity governed?** **NOT APPLICABLE.** Policy `OPEN — NOT GOVERNED`.

**Owner.** **Enrollment + Attendance** — C-9.

---

### 6.13 Concept Table

| § | Concept | Identity governed? | Owner (explicit only) |
|---|---|---|---|
| 6.1 | Financial Basis Identity | **PARTIAL** — temporal yes; cross-version `OPEN` | Group provides inputs; cross-BC concept; **identity-rule owner not assigned** |
| 6.2 | Financial Contribution Identity | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | Finance |
| 6.3 | Payment Allocation Identity | **PARTIAL** — targeting yes; version no | Finance (allocation truth) |
| 6.4 | Accumulated Contribution | **PARTIAL** — scope/role yes; **no entitlement identity** | Finance (MP-1) |
| 6.5 | Calculation | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | Enrollment |
| 6.6 | Calculated Entitlement Quantity | **NOT APPLICABLE** | Enrollment |
| 6.7 | Lesson Entitlement Identity | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | Enrollment (object, not identity rule) |
| 6.8 | Entitlement Quantity | **NOT APPLICABLE** | Enrollment (derived) |
| 6.9 | Entitlement Balance | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | Enrollment |
| 6.10 | Consumption History | **NOT GOVERNED as identity-bearing** | Enrollment (+ Attendance records) |
| 6.11 | Contribution Lineage | **NOT GOVERNED** | **not assignable** |
| 6.12 | Usability | **NOT APPLICABLE** | Enrollment + Attendance |

---

## 7. Candidate Identity Anchors

Six candidates. **None is ranked. None is recommended. None is selected.**

Classification vocabulary used throughout: `SUPPORTED` · `PARTIALLY SUPPORTED` · `OPEN — NOT GOVERNED` · `SEMANTIC RISK`.

---

### 7.1 Anchor A — Financial Basis

**Possible semantic interpretation.** A Lesson Entitlement is identified by the Financial Basis to which its qualifying contribution relates.

| Dimension | Determination | Status |
|---|---|---|
| **Multiple contributions** | One basis can receive multiple contributions — **MP-1**, **C-3** | **SUPPORTED** (at the financial layer). Whether they address **one** entitlement is `OPEN — NOT GOVERNED`. |
| **Partial contributions** | A partial contribution may qualify — **GQ-PE-1**; Family 1 is a floor, not a completeness test | **SUPPORTED** |
| **Consumption** | C-8: balance is a lifecycle state on *"a LessonEntitlement record"* | **PARTIALLY SUPPORTED** — singular record phrasing; the anchor supplies one object, consistent with C-8's phrasing, but the phrasing is not an identity rule |
| **Accumulated contribution** | Accumulation is *"per specific Financial Basis"* — **C-3**; **MP-1** | **SUPPORTED** — the anchor aligns with C-3's own scope |
| **Financial Basis versioning** | **G-DEC-5 = A** establishes versioning; **F1-Q5** governs version-aware **evaluation** | **OPEN — NOT GOVERNED** — whether V1 and V2 are the same basis is unstated (§12) |
| **Group change** | SD-031: transfer preserves entitlement as-is; SD-026 analysis §13.3: *"the entitlement count is PRESERVED, not re-computed"*; *"independent of the Group's pricing"* | **PARTIALLY SUPPORTED** — the count is preserved; **identity** is not addressed. SD-031 = CONFIRMED / **RATIFICATION NEEDED** |
| **Subject change** | SD-033; SD-035 (*"Subject change = new enrollment"* — CONFIRMED / IMPLEMENTED) | **OPEN — NOT GOVERNED** — if a subject change is **a new enrollment**, and if the anchor includes enrollment, the anchor changes. §14. |
| **Carry-over** | SD-022 / SD-023 CONFIRMED / **RATIFICATION NEEDED**; SD-026 analysis §12.2 point 2: *"the entitlement-creation rule for NEW entitlement must be SEPARATE from carry-over logic"* | **OPEN — NOT GOVERNED** (§15) |

**Unresolved consequences of Anchor A.**

| # | Consequence |
|---|---|
| 1 | The anchor fixes **which object** and says nothing about **which quantity basis** — the Q1/Q2 divergence is untouched (§9) |
| 2 | **Version boundary** — if V1/V2 are different bases, the anchor yields two entitlements for one subject; if the same, one. **Unstated** (§12) |
| 3 | **Intermediate states (S7)** — the anchor does not say what becomes of an entitlement authorized at an earlier step |
| 4 | **Consumption interaction (S6)** — the anchor says the object is the same; it does not say whether already-consumed units are affected (§11) |
| 5 | **Multiple bases per enrollment** — if one subject enrollment can have more than one Financial Basis, the anchor produces multiple identities without any governed basis for choosing between them |
| 6 | **EL-DEC-4 is OPEN** — *"Are existing entitlements affected by price changes?"* directly bears on whether the anchor survives a pricing change |

---

### 7.2 Anchor B — Financial Contribution

**Possible semantic interpretation.** Each qualifying contribution establishes its own entitlement identity.

| Dimension | Determination | Status |
|---|---|---|
| **Multiple payments** | Explains arity directly — each payment its own object | **SUPPORTED** as a structural reading; **not a governed anchor** |
| **Accumulated contribution** | **MP-1** accumulates payments; **C-3** is *"a financial FACT, not an entitlement determination"* | **SUPPORTED** as compatible — the financial side accumulates while entitlement keeps its own granularity |
| **Consumption** | Consumption would need a **selection rule** across objects — no source supplies one | **OPEN — NOT GOVERNED** |
| **Partial entitlement** | Each qualifying partial contribution → its own object | **SUPPORTED** structurally |
| **Subsequent contribution → another identity** | Yes, by construction | **OPEN — NOT GOVERNED** — but note the **counter-signal**: Family 1 §10 **E6** states *"**Individual payments are NOT independently evaluated** — the accumulated total is the input to the qualification predicate."* The sentence's **stated scope is the qualification predicate**; whether it extends to entitlement identity is `OPEN — NOT GOVERNED`. |
| **Relationship to MP-1** | Structurally separative: accumulation is financial; entitlement granularity is separate | **PARTIALLY SUPPORTED** — consistent with C-3's scope limit |
| **Quantity** | Per-contribution quantity = **Q1 incremental**. Under an accumulated reading, S4 → 4 + 8 = **12** against a basis of 8 | **SEMANTIC RISK** — over-count under one reading; under-count under the other (S4 incremental → 7 against a completed basis of 8) |
| **Idempotency** | Analysis-level invariant: *"Payment must not create duplicate entitlement | SD-015 (implicit) | Enrollment must process idempotently"* (`STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §13 inv. 9). ADR-046 §15 **Inv-8** (duplicate attendance) and **Inv-12** (no second source of truth) are RATIFIED and adjacent, but do not state this formulation. | **OPEN — NOT GOVERNED** (the specific formulation is in a governance **analysis**, not a decision record) |
| **Aggregation** | A current balance requires an aggregation rule across objects; C-8's phrasing is singular | **OPEN — NOT GOVERNED** |
| **Carry-over / transfer** | SD-022 / SD-031 / SD-033 are singular in phrasing (*"the remaining entitlement"*, *"as-is"*) | **OPEN — NOT GOVERNED** for a multi-object holding |

**Unresolved consequences.** Over/under-count; consumption selection; aggregation; unbounded object growth within one governed scope; C-8 / SD-022 / SD-031 / SD-033 require extension.

---

### 7.3 Anchor C — Entitlement Creation Event

**Possible semantic interpretation.** Identity is established when Enrollment performs the Entitlement Creation transition.

| Dimension | Determination | Status |
|---|---|---|
| **Multiple creation events** | **C-7:** *"A governed Enrollment transition that establishes or updates LessonEntitlement according to the applicable entitlement-creation policy"* | **PARTIALLY SUPPORTED** — C-7 is the governed transition; **its cardinality and trigger are not stated** |
| **Later contributions** | Whether a later contribution produces another creation event | **OPEN — NOT GOVERNED** |
| **Quantity changes** | C-5 → C-7 is the governed pipeline; whether the event carries a quantity or restates one | **OPEN — NOT GOVERNED** |
| **Consumption history** | A creation event producing a second object leaves the first object's history intact | **PARTIALLY SUPPORTED** |
| **Whether identity survives updates** | **C-7's own wording admits *"establishes **or updates**"*** — an anchor built on "creation event" cannot accommodate the "updates" branch without further specification | **SEMANTIC RISK** (P-17, §22.5) |
| **Trigger** | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §15 Q-2 / §17 Q-2: *"Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact? | **OPEN**"* | **OPEN — NOT GOVERNED** — event cardinality follows trigger, which is undefined |

**Unresolved consequences.** Undefined trigger; the `or updates` branch; event cardinality; whether creation events are one-per-contribution or one-per-policy-evaluation.

---

### 7.4 Anchor D — Enrollment / Subject

**Possible semantic interpretation.** Identity is anchored to the relevant Enrollment / subject scope.

| Dimension | Determination | Status |
|---|---|---|
| **Subject-specific entitlement** | *"each subject enrollment carries its own 8-lesson entitlement"* — **SD-013**; *"not to the student globally"* — **SD-014**; ADR-046 §15 **Inv-2** | **SUPPORTED** — this is the **only** anchor with explicit governing support |
| **Group change** | ADR-046 §13: *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment. No cross-context integration required if Enrollment owns entitlement."*; **Inv-5**: *"Group transfer preserves remaining entitlement"* | **SUPPORTED** — the **enrollment** is preserved across a group change (SD-032 / ADR-029 RATIFIED) |
| **Subject change** | ADR-046 §13: *"Subject change is within Enrollment boundary."*; **Inv-6**: *"Subject change transfers applicable entitlement"*; **SD-035**: *"Subject change = new enrollment"* — CONFIRMED / **IMPLEMENTED** | **PARTIALLY SUPPORTED — and internally in tension.** If a subject change is a **new enrollment** (SD-035), the anchor changes on subject change, while ADR-046 Inv-6 says entitlement **transfers**. Recorded as tension; **not reconciled** (§14.3) |
| **Multiple contributions** | The anchor is **constant** across S1–S7 and ES-1 (one subject enrollment) | **NOT DISCRIMINATING** — the anchor does not vary across the GQ-PE-6 scenario set |
| **Financial Basis changes** | Whether one subject enrollment can have more than one Financial Basis — **not stated** | **OPEN — NOT GOVERNED** |
| **Carry-over** | Carry-over is *"within Enrollment boundary"* — ADR-046 §13; **Inv-7**: *"Carry-over does not lose valid remaining entitlement"*; SD-023 | **PARTIALLY SUPPORTED** — carried within the boundary; **identity across the carry is not addressed** |

**Unresolved consequences.**

| # | Consequence |
|---|---|
| 1 | **The anchor does not discriminate across the scenario set.** It is constant in S1–S7 and ES-1 — every scenario in which GQ-PE-6 becomes live — and therefore cannot answer the question those scenarios pose |
| 2 | **Multiple Financial Bases per subject enrollment** — the anchor collapses distinct bases into one identity |
| 3 | **The subject-change tension** — SD-035 (new enrollment) vs ADR-046 Inv-6 (transfer) |
| 4 | **Scope vs identity.** SD-013 / SD-014 / ADR-046 Inv-2 establish that entitlement is **scoped to** a subject enrollment. Scoping is a **necessary** condition on which objects are eligible. It is **not** a statement of identity cardinality: **two entitlements could both be correctly scoped to one subject enrollment, and no source forbids this.** |

> **Do not assume Enrollment identity automatically means one entitlement record.**
>
> The corpus does not establish that it does. `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11.1 establishes `enrollment_id` as the **correlation identity for the financial fact** (§5.4) — a statement whose grammatical subject is the financial fact, not the entitlement. §12 establishes Enrollment as **authoritative for** *"Entitlement"* — an **ownership** statement, not an identity-cardinality statement. **Neither converts a governed scope into a governed identity.**

---

### 7.5 Anchor E — Period / Offering

**Possible semantic interpretation.** Identity is anchored to a period or offering.

| Dimension | Determination | Status |
|---|---|---|
| **Period transitions** | `ADR-046 §13`: *"Carry-over is within Enrollment boundary. **Period definition and mechanics are governed by GD-1 (OPEN)**."*; `STUDY_DUES_BUSINESS_TRUTH.md:854`: *"Is GD-1 (billing cadence) resolved? | **Blocks outstanding, entitlement, carry-over**"* | **OPEN — NOT GOVERNED** — the period concept itself is `OPEN` |
| **Unused balance** | SD-022 / SD-023 CONFIRMED / **RATIFICATION NEEDED** | **PARTIALLY SUPPORTED** |
| **Carry-over** | *"the entitlement balance in February = new period entitlement + carry-over"* — SD-026 analysis §12.2. **Analysis-level, not a decision record** | **PARTIALLY SUPPORTED** (analysis) — the composability reading is evidenced but not governed |
| **Subsequent contributions** | Within a single period, contributions are separate from period definition | **OPEN — NOT GOVERNED** |
| **Financial Basis versioning** | **G-DEC-5** effective dating is **pricing** effective dating; whether it coincides with a period boundary is unstated | **OPEN — NOT GOVERNED** |
| **EL-DEC-1 / EL-DEC-2 / EL-DEC-3** | *"Is carry-over governed per institution or universally?"* · *"Is carry-over governed per unit type?"* · *"Is there a maximum carry-over limit?"* — all `[D] OPEN`, informed by G-DEC-1/2 | **OPEN — NOT GOVERNED** |

**Unresolved consequences.** The period concept is `OPEN` (GD-1); the anchor addresses a **different granularity** from the one GQ-PE-6 operates at (all of S1–S7 and ES-1 are within a single period).

> **No period rule is introduced by this artifact, because none exists in the corpus.**

---

### 7.6 Anchor F — Composite Identity

**Possible semantic interpretation.** Identity is defined by multiple governed dimensions.

**Analysed as semantic hypotheses only. No composite is selected.**

| Composite | What it would explain | What it does not explain |
|---|---|---|
| **Enrollment + Financial Basis** | S1–S7 and ES-1 — the tuple is **constant** across the contribution sequence within one basis, so a later contribution names the same object; SD-013/SD-014 preserve the governed scope as a component; ADR-046 Inv-12 one identity per tuple | **ES-2** — if the version is a tuple component, V2 yields a **different** tuple and therefore a different identity by construction; if the version is not a component, the tuple is **silent** on whether V1-derived entitlement carries forward (§12) |
| **Enrollment + Subject + Financial Basis** | Adds subject granularity; distributes across subjects | **Subject change** — if a subject change is a new enrollment (SD-035), the tuple changes, while ADR-046 Inv-6 says entitlement **transfers** (§14.3). **Tension not resolved.** |
| **Enrollment + Period + Financial Basis** | Adds period granularity; supports carry-over as a cross-period operation | **Period is `OPEN` (GD-1).** The composite inherits the period's open status. |

**Unresolved consequences (all composites).** Whether the tuple includes the version; whether it includes the period (and therefore GD-1); the quantity basis; the consumption interaction. **No composite is supported by a source statement** — the composites are constructive.

---

### 7.7 Anchor Determination

| Anchor | Corpus support for the anchor itself | Discriminates across S1–S7 / ES-1? |
|---|---|---|
| **A** Financial Basis | Partial, indirect | **Partially** — constant across S1–S7; silent on quantity basis and version |
| **B** Financial Contribution | None (structural reading only) | Yes — but the two quantity readings produce defective totals in S1/S4, and E6 supplies a **scope-limited counter-signal** |
| **C** Creation Event | Partial — C-7 is the governed transition | Yes — but the trigger is undefined and C-7 admits *"or updates"* |
| **D** Enrollment / Subject | **Governed scope only** | **No** — constant across the entire scenario set |
| **E** Period / Offering | None for within-period | **No** — different granularity; period `OPEN` |
| **F** Composite | Constructive; the enrollment component is governed as **scope** | Yes for (enrollment × basis); silent on version and quantity basis |

> ### **NO GOVERNED IDENTITY ANCHOR ESTABLISHED**

> **No anchor is selected. No anchor is ranked. No anchor is recommended.**

---

## 8. Identity vs Financial Accumulation

### 8.1 The Proposition Tested

> ### **Financial accumulation identity ≠ Entitlement identity**

### 8.2 MP-1 as the Boundary

**MP-1 (DECIDED — MP-1 = B):**

> Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

**MP-1 establishes:** cumulative financial contribution.

**MP-1 does NOT automatically establish:**

| # | Not established by MP-1 | Source establishing the limit |
|---|---|---|
| 1 | **entitlement identity** | C-3 — *"a financial FACT, **not an entitlement determination**"* |
| 2 | **entitlement quantity** | C-5 is the computed result; MP-1 is financial |
| 3 | **entitlement balance** | C-8 is a lifecycle state on an entitlement record; MP-1 operates on the financial side |
| 4 | **entitlement lifecycle** | ADR-046 §12 assigns lifecycle to Enrollment; INV-3 |

### 8.3 The Five Grounds (restated, corpus-sourced)

| # | Ground | Source |
|---|---|---|
| 1 | C-3 defines itself as *"a financial FACT, **not an entitlement determination**"* | Business Semantics §4.1 |
| 2 | C-1 is *"a financial FACT, not a governance determination"* | Business Semantics §4.1 |
| 3 | The separation **C-3 ≠ C-6** exists so that *"financial fact would [not] determine sufficiency"* | Business Semantics §4.2 |
| 4 | **INV-16** is worded as an **accumulation** invariant — payments accumulate; nothing about entitlements merging | Family 1 §3 |
| 5 | **INV-9** classifies accumulated contribution as a **financial fact** — a fact has no entitlement identity | Family 1 §3 |

### 8.4 The Transfer Refused

> **Financial accumulation semantics are NOT transferred into Enrollment without an explicit governance basis.**

The transfer is refused on four grounds:

| # | Ground |
|---|---|
| 1 | **C-3's scope limit forbids the transfer mechanism** — if financial facts cannot determine entitlement, accumulation cannot determine entitlement identity |
| 2 | **The mandatory separations forbid it** — C-1 ≠ C-4 exists so that *"Finance would [not] own entitlement calculation"* |
| 3 | **Cardinality does not transfer** — MP-1's relation is *many payments → one Financial Basis*; an entitlement-identity relation would be a different relation |
| 4 | **No source asserts it** — absence of evidence is recorded as absence |

### 8.5 The Inverse Direction Also Refused

The reverse transfer — entitlement identity determining financial accumulation — is **equally not established**. **No source makes either direction.**

### 8.6 The Boundary in One Sentence

> **MP-1 tells us the financial magnitude changed. It does not tell us what happened to the entitlement object.**

### 8.7 The One Governed Bridge — and Its Exact Scope

Family 1 §10 **E6** *is* a governed statement connecting the accumulation to the entitlement pipeline:

> *"**D-1 and MP-1 preserved:** accumulation creates a governed financial contribution; Enrollment evaluates the accumulated amount. **Individual payments are NOT independently evaluated — the accumulated total (250) is the input to the qualification predicate.**"*

| Aspect | Determination |
|---|---|
| **Governed** | The **qualification predicate's input** is the **accumulated total**. Individual payments are not independently evaluated **for that predicate**. |
| **Authority** | Family 1 §10 E6, whose own Governance Gap column records *"Accumulation timing (GQ-PE-6)"* |
| **NOT governed** | Whether *"Individual payments are NOT independently evaluated"* extends beyond the **qualification predicate** to (a) **Calculation** — the Q1/Q2 basis, or (b) **entitlement identity**. The sentence's **stated scope is the predicate**. |

> **E6 governs the sufficiency input. It does not govern Calculation, and it does not govern identity.** This is recorded as a scope boundary (§9.5), not as a resolution.

---

## 9. Identity vs Quantity

### 9.1 The Two Propositions Tested

> ### **Same Identity ≠ Same Quantity**

> ### **New Quantity ≠ New Identity**

### 9.2 The Specified Example

```
1000 DA
  → 4 units

later +500 DA
  → additional calculated quantity
```

**Worked values** (Basis 1750 / 8; Unit Value 218.75):

| Quantity basis | Computation | Result |
|---|---|---|
| **Q2 — Accumulated** | `floor((1000 + 500) / 218.75)` = `floor(1500 / 218.75)` | **6 units**, remainder 187.50 DA |
| **Q1 — Incremental** | `4 + floor(500 / 218.75)` = `4 + 2` | **6 units**, remainder 62.50 DA |

> **In this example the two readings coincide (both 6).** They coincide because the remainders do not cross a unit boundary: `(1000 mod 218.75) + (500 mod 218.75)` = `125 + 62.50` = **187.50 < 218.75**.

### 9.3 The Divergence Condition

> **The accumulated and incremental readings diverge only when accumulated remainders cross a unit boundary.**
>
> `floor(a/b) + floor(c/b) = floor((a+c)/b)` **iff** the remainders sum to less than `b`.
>
> When remainders do **not** cross, the two readings are **numerically identical** and the choice between them is **semantically inert**. When they **do** cross, the readings diverge by one unit per crossing.

**Demonstration — S4 (1000 then 750):**

| Basis | Computation | Result |
|---|---|---|
| Q2 — Accumulated | `floor(1750 / 218.75)` | **8 units**, remainder 0 |
| Q1 — Incremental | `4 + floor(750 / 218.75)` = `4 + 3` | **7 units**, remainder 93.75 DA |

Remainders: `125 + 93.75` = **218.75** — **exactly one Unit Value**. The crossing produces the divergence.

### 9.4 What the Analysis Must NOT Decide

> **The analysis must not decide whether this means:**
>
> - **4 → 6 under same identity**
> - **4 + 2 as separate entitlement**
> - **another representation**

**It must identify what governance is missing.**

### 9.5 What Governance Is Missing

| # | Missing governance | Status |
|---|---|---|
| 1 | **The Calculation basis** — whether a subsequent contribution's calculation is computed over the accumulated total (Q2) or per contribution (Q1) | **OPEN — NOT GOVERNED.** No source states it. C-4 says *"from the Accumulated Contribution"*; whether that phrase governs the **subsequent** calculation or describes the **then-current** input is not stated. |
| 2 | **Whether the E6 accumulation rule extends to Calculation** | **OPEN — NOT GOVERNED.** E6's stated scope is *"the qualification predicate"*. |
| 3 | **Whether a quantity change is an identity event** | **OPEN — NOT GOVERNED** — this is the GQ-PE-6 question itself |
| 4 | **Whether "one identity" permits a mutable total quantity** | **OPEN — NOT GOVERNED.** C-8 speaks only of unconsumed units; no source states that a created entitlement has a mutable total. |
| 5 | **Cap behaviour on over-basis accumulation** | **OPEN — NOT GOVERNED.** E8: *"Cap behavior is UNGOVERNED. Neither capped nor uncapped is selected."* |
| 6 | **Monetary remainder accumulation across contributions** | **OPEN — NOT GOVERNED.** C-12 establishes **preservation**; accumulation is asserted only at analysis level (P-16). |

### 9.6 The Orthogonality

```
                 IDENTITY                        QUANTITY
        (how many objects?)              (which basis: Q1 or Q2?)
                │                                    │
      ┌─────────┴─────────┐              ┌───────────┴───────────┐
   one object          N objects        Q1 incremental      Q2 accumulated
   (A / D / F)         (B / C)          (delta only)        (whole AC)
                │                                    │
                └─────────┬──────────────────────────┘
                          │
                   FOUR COMBINATIONS
                   neither axis fixed
```

| | **Q1 incremental** | **Q2 accumulated** |
|---|---|---|
| **One object** (A/D/F) | object of **7** in S4 | object of **8** in S4 |
| **N objects** (B/C) | 4 + 3 = **7** in S4 | 4 + 8 = **12** in S4 |

**Determining identity does not determine quantity. Determining quantity does not determine identity.**

> **No combination is selected. No combination is ranked.**

---

## 10. Identity vs Balance

### 10.1 The Specified Sequence

```
Initial entitlement:      4 units
Consumption:              2 units
Remaining balance:        2 units

          then

Subsequent contribution:  ?
```

### 10.2 The Distinction

| | Entitlement **Quantity** | Entitlement **Balance** |
|---|---|---|
| Source definition | Derived by contrast (§6.8) | **C-8:** *"the current number of unconsumed entitlement units on a LessonEntitlement record"* |
| Nature | Magnitude of the created object | **Lifecycle STATE** — stated in C-8 |
| Changed by | Entitlement Creation (C-7) | **Consumption** — C-8 cadence: *"After Creation; updated by consumption"* |
| Explicit limit | — | **C-8:** *"This is a lifecycle STATE, **not a creation condition**."* |
| Governed? | Creation governed; quantity **basis** `OPEN` | Definition governed; **representation `OPEN` (GQ-PE-8)** |

### 10.3 Can the Identity Question Be Answered Independently of Balance Semantics?

> ### **YES — on the plain reading of the corpus. And the reverse also holds.**

**Three grounds for the first direction:**

| # | Ground | Source |
|---|---|---|
| 1 | C-8 explicitly separates balance from the creation condition — a state that is not a creation condition can vary without touching creation, and therefore without touching the identity that creation establishes | C-8 |
| 2 | C-8's stated cadence is *"updated by consumption"* — the concept is **designed** to change after creation | C-8 |
| 3 | The mandatory separation **Entitlement Creation ≠ Usability** presumes the object survives from creation to usability across an interval in which consumption may occur; if balance change destroyed identity, the separation would be inoperative | ADR-046; PP-DEC-2 |

**Ground for the second direction:** the balance is defined **on** an entitlement record (C-8). It presupposes an object. Identity is therefore logically prior to balance — balance cannot define identity, because balance is defined in terms of an object that must already be identified.

### 10.4 What This Establishes — and What It Does Not

**Establishes:**

| # | Finding |
|---|---|
| 1 | Identity ≠ Balance; they are distinct |
| 2 | Balance is a lifecycle state, explicitly **not** a creation condition (C-8) |
| 3 | Balance changes through consumption under governed semantics (SD-015, SD-016, ADR-046 §15 Inv-3/4/8) |
| 4 | A stable identity can persist across balance changes |
| 5 | Identity is logically prior to balance (C-8 defines balance *on* a record) |

**Does NOT establish — and this artifact does not decide:**

| # | Not established |
|---|---|
| 1 | Whether a subsequent contribution changes the **balance** |
| 2 | **The balance update rule** |
| 3 | Whether a subsequent contribution changes the **quantity** |
| 4 | Whether a subsequent contribution **creates another entitlement** |
| 5 | Whether the balance is a single number or per-payment tracked (GQ-PE-8) |

> **The balance update rule is NOT decided by this artifact.**

### 10.5 One Analysis-Level Observation — Recorded, Not Adopted

`STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md` §12.2 point 2 states:

> *"The entitlement balance in February = **new period entitlement + carry-over** — this means the entitlement-creation rule for NEW entitlement must be **SEPARATE** from carry-over logic"*

| Aspect | Determination |
|---|---|
| **What it evidences** | That a balance may be **composed** of distinct contributions (a new-period entitlement **plus** carry-over) — a composability reading |
| **Status** | **Analysis-level.** The document is a governance **analysis**, not a decision record. Its §12.3 Session Ledger is itself the subject of provenance finding **P-21** (§22.2). |
| **Scope limit** | It addresses **carry-over** composition, not multiple-financial-contribution composition. **The two are not the same**, and this artifact does **not** transfer the observation. |

> **Recorded as analysis-level evidence bearing on composition. No governance conclusion is drawn from it.**

---

## 11. Identity vs Consumption History

### 11.1 The Sequence Analysed

```
Contribution 1
   → entitlement
   → consumption
   → Contribution 2
```

### 11.2 What Each Anchor Would Need to Clarify About Historical Consumption

| Anchor | What it must clarify about historical consumption | Status |
|---|---|---|
| **A** Financial Basis | Whether the consumption already applied to the object is **unaffected**, **carried forward**, or **superseded** by the later contribution. The anchor fixes **which** object; it says nothing about what the later contribution does to that object's already-mutated state. | **OPEN — NOT GOVERNED** |
| **B** Financial Contribution | Which object a consumption **decrements** — the holding has multiple objects and no source supplies a selection rule. And: is the post-consumption state of Contribution 1's object **final**? | **OPEN — NOT GOVERNED** |
| **C** Creation Event | Whether a later creation event's object begins at **full quantity** while the earlier object remains partially consumed — i.e. whether consumption history is **per-object** and therefore preserved by construction | **OPEN — NOT GOVERNED** |
| **D** Enrollment / Subject | Whether the enrollment anchor is **coarse enough** that all consumption history within the scope attaches to one object — which would require a balance rule the anchor does not supply | **OPEN — NOT GOVERNED** |
| **E** Period / Offering | Whether consumption history **resets** at a period boundary, and whether a later contribution in the next period addresses prior-period consumption. The period concept is `OPEN` (GD-1). | **OPEN — NOT GOVERNED** |
| **F** Composite | Whether the tuple's components are all necessary for consumption attribution, and whether a consumption is attributable to the tuple or to a component | **OPEN — NOT GOVERNED** |

> **Every anchor requires clarification about historical consumption. This clarification is not supplied by any source.**

### 11.3 The Existing Semantic Risk — Applied

> **A balance-targeted recalculation based on the accumulated contribution could potentially restore already-consumed entitlement.**

**Classification:**

> ### **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE**

**Per instruction, this classification stands unless an existing source explicitly governs otherwise.**

**Verification that no existing source governs otherwise:**

| Candidate source that might govern it | What it actually establishes |
|---|---|
| **SD-015** | PRESENT/LATE **decrements** entitlement. Establishes that consumption *decrements* — **not** that a decrement is *irreversible*. **Does not govern otherwise.** |
| **SD-016** | EXCUSED **preserves** entitlement. **Does not govern otherwise.** |
| **C-8** | Balance is *"the current number of **unconsumed** entitlement units"* — a definition. **Does not state an update rule.** |
| **ADR-046 §15 Inv-3** | *"PRESENT/LATE consumption is represented correctly"* — a representability requirement. **Does not state an update rule.** |
| **ADR-046 §15 Inv-8** | Duplicate attendance must not cause duplicate consumption. **Does not govern otherwise.** |
| **ADR-046 §15 Inv-12** | No second source of truth. **Does not govern otherwise.** |
| **PC-DEC-3 / INV-7** | Floor with monetary remainder; no fractional units. **Does not address entitlement balance.** |

> **No source explicitly governs the restoration question. The classification therefore stands: SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.**

### 11.4 No New Invariant Created

> **This artifact creates no invariant.**
>
> The risk is **detected and classified**, not prohibited. Declaring restoration prohibited would be **creating a new governance rule**, which is outside this artifact's authority.

### 11.5 The Sharpest Form

| Mechanism after 4 created, 2 consumed, basis completed | Resulting balance | Restores? |
|---|---|---|
| Set balance to the recalculated aggregate (8) | **8** | **YES** |
| Increase balance by the delta (4) | 6 | No |
| Create a second 4-unit object | 6 | No |

**Two of these three produce 6. One produces 8.** The 8 is reachable only by treating the balance as a **figure recomputed from the financial aggregate** — i.e. by letting the financial side determine the entitlement state. That is the collapse **C-3's scope limit** and the **mandatory separations** exist to prevent.

**Recorded as a semantic observation. Not as a ratified prohibition.**

### 11.6 The S6 Arithmetic

**S6:** P1 = 1000 → 4 units created; **2 units consumed**; P2 = 500.

| Quantity basis | Computation | Result |
|---|---|---|
| Q2 — Accumulated | `floor(1500 / 218.75)` | **6 units**, remainder 187.50 |
| Q1 — Incremental | `4 + floor(500 / 218.75)` = `4 + 2` | **6 units**, remainder 62.50 |

**The readings coincide again** (§9.3): remainders `125 + 62.50` = **187.50 < 218.75**.

| State | Value |
|---|---|
| Balance before P2 | 4 − 2 = **2** |
| Balance after P2 | `OPEN — NOT GOVERNED` — depends on the update rule (§10.4) |
| Consumption history | `OPEN — NOT GOVERNED` — whether the 2 consumed units remain consumed, or are affected by the later contribution |

> **S6 separates the identity question from the consumption question.** A model could answer either way on each. **The two are independent.**

---

## 12. Identity vs Financial Basis Versioning

### 12.1 The Governed Finding — Preserved

**From `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` §9 (F1-Q5), verbatim:**

> *"**Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation.** This is a semantic requirement of **G-DEC-5**, not a new governance concept."*
>
> *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. **Contributions must remain interpreted against their applicable Financial Basis version.**"*
>
> *"Finance allocation determines the relevant contribution allocated to the relevant Financial Basis; **it does not by itself define which Financial Basis version governs**."*
>
> *"**Implementation note (OUT OF SCOPE):** The mechanism by which the applicable Financial Basis version is identified remains a **Technical Design** concern, not a semantic governance question. The semantic requirement is clear: version-aware evaluation."*

### 12.2 The Critical Distinction

> ### **Version-aware evaluation IS governed. Version-aware entitlement aggregation / identity IS NOT automatically governed.**

| Layer | Status |
|---|---|
| Version-aware **evaluation** (which Unit Value evaluates a contribution) | **GOVERNED** — a semantic requirement of G-DEC-5 (F1-Q5) |
| Version-aware **aggregation** (does accumulation span a version boundary) | **OPEN — NOT GOVERNED** |
| Version-aware **identity** (does a V1-derived entitlement share identity with a V2 product) | **OPEN — NOT GOVERNED** |
| The **mechanism** identifying the applicable version | **TECHNICAL DESIGN** (F1-Q5 implementation note) |

### 12.3 The ES-2 Configuration

```
Financial Basis V1  →  existing entitlement
Financial Basis V2  →  later contribution
```

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---|---|---|---|---|
| **V1** | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | **218.75 DA** |
| **V2** | 2027-01-01 → | 2000 DA | 8 | **250 DA** |

### 12.4 Anchor × Version Interaction

| Anchor | What is established | What is NOT established | Governance question remaining |
|---|---|---|---|
| **A** Financial Basis | The basis is versioned and effective-dated (**G-DEC-5 = A**); each contribution evaluates against its own version (F1-Q5) | Whether V1 and V2 are **one** Financial Basis in two states or **two** Financial Bases | Is a version change identity-preserving? (**GQ-IA-07**, **GQ-IA-12**) |
| **B** Financial Contribution | Version-aware evaluation per contribution (F1-Q5) — the anchor's unit is the **contribution**, which sits under exactly one version | Whether the resulting objects **aggregate** across versions; whether they share identity | Does a multi-version holding have one balance? |
| **C** Creation Event | A V2 contribution could produce its own creation event | Whether the V1 object's identity is **unaffected**, **superseded**, or **merged**; whether the trigger fires across a version boundary | Trigger semantics at a version boundary |
| **D** Enrollment / Subject | The **scope** is unchanged — the subject enrollment is constant across V1 → V2 | Whether one scope may hold objects governed by **different** Unit Values; whether the anchor is version-blind | Can multiple identities exist in one scope under different versions? |
| **E** Period / Offering | **G-DEC-5** effective dating is **pricing** effective dating; whether it coincides with a **period** boundary is unstated; the **period** concept is `OPEN` (GD-1) | Whether the version boundary is the period boundary | Which boundary governs? |
| **F** Composite | If the version is a tuple component → V2 is a **different** tuple → **different** identity by construction. If not a component → the tuple is **silent** on carry-forward. | Which reading applies | Does the tuple include the version? (**GQ-IA-12**) |

### 12.5 Related Governed Register

| Item | Status | Source |
|---|---|---|
| **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* | **`[D] OPEN`** — informed by **G-DEC-5 (effective dating)** | G-DEC §9.4 |
| **G-DEC-5 Explicit Non-Decisions:** version retention policy · effective dating granularity | **NOT DECIDED** | G-DEC §4.5 |
| **G-DEC-3 Explicit Non-Decisions:** *"does NOT decide Financial Basis detailed structure"* | **NOT DECIDED** | G-DEC §4.3 |
| PriceSnapshot (BD-009, ADR-020 D6) | *"becomes relevant for implementation"* | G-DEC §4.5 |

> **EL-DEC-4 is a directly relevant open register item.** It is recorded; **it is not resolved.**

### 12.6 Determination

> ### **The artifact does NOT decide whether V2 updates, creates, replaces, or remains separate.**
>
> **ES-2 status: OPEN — NOT GOVERNED.**

**Four alternatives, none decided:**

| Alternative | What it would require | Status |
|---|---|---|
| V2 **updates** the V1 entitlement | V1 and V2 to be one Financial Basis across time | **Not stated** |
| V2 **creates** a new entitlement | V2 to be a different Financial Basis | **Not stated** |
| V2 is **incompatible** | A governed rule that entitlement may not span versions | **Not stated**; none implied |
| V2 **transfers** | The transfer semantics of ADR-046 §13 — but those address **group** and **subject** changes, **not** a Financial Basis version change | **Not established for ES-2** |

---

## 13. Identity vs Contribution Lineage

### 13.1 Classification

| Layer | Classification | Evidence |
|---|---|---|
| **Financial allocation lineage** | **GOVERNED** | **C-2** — allocation is *"Finance's monetary truth"*; **SD-026-D-3 = D (ALLOCATION-DRIVEN)**; **INV-11** |
| **Contribution-level identity** | **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** | §6.2 — C-1 identifies a contribution as an amount recorded as paid; no cardinality or lineage rule |
| **Entitlement lineage** | **NOT GOVERNED** | No source definition exists |

### 13.2 The Corpus Verification

A corpus-wide inspection for *"contribution lineage"*, *"entitlement lineage"*, and *"lineage"* across `governance/` and `backend/governance/` returns **no source definition**.

| Where lineage appears | Character |
|---|---|
| `I-004_GQ_PE6_DECISION_PREPARATION.md` | Only as an **open question** |
| `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` | Only as an **open question** and as a **consequence axis** |
| `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11 | Governs **correlation identities** across the boundary (enrollment_id), **not** entitlement lineage |
| Any decision record | **No occurrence** |

> ### **The source corpus only governs financial allocation lineage.**
>
> ### **Entitlement lineage is NOT GOVERNED.**

### 13.3 The Distinction, Stated Precisely

| | **Financial allocation lineage** | **Entitlement lineage** |
|---|---|---|
| Relation | many payments → **one Financial Basis** | *which entitlement came from which contribution* |
| Owner | **Finance** (C-2) | **not assignable** |
| Status | **GOVERNED** | **NOT GOVERNED** |
| Cardinality required | Established by Finance | Requires an object cardinality that is **itself unestablished** (§7) |

### 13.4 The Transfer Refused — Again

> **The financial allocation lineage requirement is NOT transferred automatically to entitlement.**

**Four grounds (unchanged from the predecessor analysis, re-verified):**

| # | Ground |
|---|---|
| 1 | **C-3's scope limit** — accumulation is *"not an entitlement determination"* |
| 2 | **The mandatory separations** — C-1 ≠ C-4 exists so that *"Finance would [not] own entitlement calculation"* |
| 3 | **Cardinality does not transfer** — the relations differ in arity and in object |
| 4 | **No source asserts it** |

**No entitlement-level lineage is invented.**

### 13.5 Lineage as a Consequence Axis, Not a Prerequisite

| Anchor | Is contribution lineage **expressible**? |
|---|---|
| **A** Financial Basis | **Only if** the model adds an explicit lineage rule — the anchor does not produce one |
| **B** Financial Contribution | **By construction** — each entitlement is its own contribution's |
| **C** Creation Event | **If** the event is one-per-contribution. Not otherwise. |
| **D** Enrollment / Subject | **No** — the anchor is coarser than the contribution |
| **E** Period / Offering | **No** — same reason |
| **F** Composite | **No**, unless the tuple includes the contribution — which no source proposes |

> **Recorded as a consequence axis, not a dependency. No ordering is established.**
>
> **The corpus does not establish that lineage must be decided before the anchor, or after it.**

**GQ-IA-11 status: OPEN — NOT GOVERNED.**

---

## 14. Identity vs Group / Subject Changes

### 14.1 Governed Statements Available

**Only existing governed statements are used. No transfer rule is created.**

| # | Governed statement | Source | Status |
|---|---|---|---|
| 1 | *"Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment. No cross-context integration required if Enrollment owns entitlement."* | ADR-046 §13 | APPROVED |
| 2 | *"Subject change is within Enrollment boundary. Entitlement transfer follows enrollment subject lifecycle. Price difference (SD-034) may require Finance integration. **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 §13 | APPROVED |
| 3 | *"Group transfer preserves remaining entitlement"* | ADR-046 §15 Inv-5 (SD-031) | RATIFIED |
| 4 | *"Subject change transfers applicable entitlement"* | ADR-046 §15 Inv-6 (SD-033) | RATIFIED |
| 5 | SD-031: Group Change Transfers Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 6 | SD-032: Group transfer preserves enrollment | ADR-029 | **CONFIRMED (RATIFIED — ADR-029)** |
| 7 | SD-033: Subject Change Transfers Applicable Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 8 | SD-034: Subject change may require price difference payment — *"exact mechanism is GOVERNANCE REQUIRED"* | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **GOVERNANCE REQUIRED** |
| 9 | SD-035: *"Subject change = new enrollment"* | `STUDY_DUES_BUSINESS_TRUTH.md` | **CONFIRMED (IMPLEMENTED)** |

### 14.2 Analysis-Level Statements — Recorded With Status

`STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md` §13.2–13.3 (Group change) and §14.2–14.3 (Subject change) state:

> *"Remaining entitlement transfers **as-is** — the student does NOT lose sessions or gain sessions"*
> *"The entitlement count is **PRESERVED, not re-computed**"*
> *"Once created, the entitlement is a SESSION COUNT that is **independent of the Group's pricing**. Group change does **NOT** re-apply the entitlement-creation rule."*

| Aspect | Determination |
|---|---|
| **Status** | **Analysis-level**, in a governance analysis document. Its §15 Scenario Matrix classifies S7 (Group change) and S8 (Subject change) as *"NO — transfer, not re-creation"*. |
| **What it evidences** | That the **count** is preserved and the creation rule is **not re-applied** |
| **What it does NOT establish** | That **identity** is preserved. *"Transfers as-is"* / *"count preserved"* are statements about the count, not about objecthood. |
| **Related status** | Its §16.1 INV-08 / INV-09 record these as invariants whose source is *"CONFIRMED"* business truth — and SD-031 / SD-033 are **RATIFICATION NEEDED**. |

> **The preservation of the count is not the preservation of identity.** This artifact does not transfer the count-preservation statement into an identity statement.

### 14.3 The Subject-Change Tension — Recorded, Not Reconciled

| Statement | Says | Source | Status |
|---|---|---|---|
| *"Subject change transfers applicable entitlement"* | Entitlement **transfers** — continuity of the object | ADR-046 §15 **Inv-6** RATIFIED; SD-033 | RATIFIED / RATIFICATION NEEDED |
| *"Subject change is within Enrollment boundary"* | The change is **internal** to Enrollment | ADR-046 §13 | APPROVED |
| **SD-035:** *"Subject change = new enrollment"* | The **enrollment itself is new** | `STUDY_DUES_BUSINESS_TRUTH.md` | **CONFIRMED / IMPLEMENTED** |

**The tension.** If Anchor D (Enrollment / Subject) is the identity anchor, and a subject change produces **a new enrollment** (SD-035, IMPLEMENTED), then the anchor **changes** on subject change — while ADR-046 Inv-6 and SD-033 say entitlement **transfers** across that same change.

| Possible reading | Consequence for Anchor D |
|---|---|
| Transfer means identity **follows** the change | The anchor is **not** the enrollment — transfer would otherwise be impossible |
| Transfer is a **copy** to a new identity | The anchor changes; "transfer" is a lifecycle operation across identities |
| The two statements address **different layers** (SD-035 = system enrollment; ADR-046 Inv-6 = entitlement state) | Neither reading is established |

> **The corpus does not resolve this. It is recorded as a provenance/tension finding (§22.6) and NOT reconciled.**

### 14.4 The Question — Not Answered

> ### **Does a change in operational or academic context necessarily change entitlement identity?**

| Change | Corpus support for an answer |
|---|---|
| **Group change** | **PARTIAL.** The count is preserved (ADR-046 Inv-5); the **enrollment** is preserved (SD-032 / ADR-029 RATIFIED); identity is `OPEN — NOT GOVERNED` |
| **Subject change** | **CONTRADICTORY.** ADR-046 Inv-6 says transfer; SD-035 says new enrollment. `OPEN — NOT GOVERNED` |
| **Enrollment preservation** | Governed for group change (SD-032 RATIFIED); the entitlement-identity consequence is `OPEN — NOT GOVERNED` |
| **Transferred remaining entitlement** | Governed as to the **count** (ADR-046 Inv-5/6); `OPEN — NOT GOVERNED` as to identity |
| **New pricing configuration** | **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* = `[D] OPEN` |

> **The corpus does not answer the question. `OPEN — NOT GOVERNED`.**
>
> **No transfer rule is created by this artifact.**

---

## 15. Identity vs Carry-Over

### 15.1 Analyse Separately — Provisional Posture

Per instruction, this artifact assumes **neither**:

- **carry-over = same identity**
- **carry-over = new identity**

Both are treated as `OPEN — NOT GOVERNED`.

### 15.2 What Is Governed

| # | Governed statement | Source | Status |
|---|---|---|---|
| 1 | *"Carry-over does not lose valid remaining entitlement"* | ADR-046 §15 **Inv-7** | RATIFIED |
| 2 | *"Carry-over is within Enrollment boundary. Period definition and mechanics are governed by **GD-1 (OPEN)**. The exact mechanism is NOT decided by ADR-046."* | ADR-046 §13 | APPROVED |
| 3 | *"Carry-over | — | **Authoritative**"* (Enrollment) | `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §12 | Analysis, consistent with ADR-046 |
| 4 | SD-022: Unused entitlement carries over | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 5 | SD-023: Carry-over across periods (explicit example: 2 unused sessions carry from January to February) | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| 6 | `I-004_GQ_PE1_DECISION_RECORD.md` §6.4: *"That entitlements carry over, transfer, or expire (existing Enrollment lifecycle; **not altered here**)"* | GQ-PE-1 record | RATIFIED scope limit |
| 7 | *"Carry-over is SEPARATE from entitlement creation"* | SD-026 analysis §16.1 **INV-07** | Analysis-level |

### 15.3 What Is Not Governed

| # | Not governed | Status |
|---|---|---|
| 1 | Whether carried-over units **retain the identity** of the entitlement they came from | **OPEN — NOT GOVERNED** |
| 2 | Whether carried-over units **acquire a new identity** | **OPEN — NOT GOVERNED** |
| 3 | Whether carry-over is an **identity event** at all | **OPEN — NOT GOVERNED** |
| 4 | Whether a carried-over balance is **composed** of distinct prior entitlements | **OPEN — NOT GOVERNED** as governance (analysis-level evidence exists — §10.5) |
| 5 | Whether identity survives the **carry** boundary | **OPEN — NOT GOVERNED** |

### 15.4 The Open Registers Directly Bearing on Carry-Over

| Register item | Question | Status |
|---|---|---|
| **EL-DEC-1** | Is carry-over governed per institution or universally? | `[D] OPEN` |
| **EL-DEC-2** | Is carry-over governed per unit type? | `[D] OPEN` |
| **EL-DEC-3** | Is there a maximum carry-over limit? | `[D] OPEN` |
| **GD-1** | Billing cadence / period definition | **UNRESOLVED** |
| **ADR-046 §17** | *"GD-1 (billing cadence): Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."* | Implementation gate |
| **SD-017** | ABSENT consumption | **OPEN** |

> **Note the register's own framing.** ADR-046 §17 states GD-1 *"Must be resolved before **implementing** carry-over mechanics"* — an **implementation** gate. **No source establishes GD-1 as a governance prerequisite for the identity anchor** (§21.5).

### 15.5 The Structural Observation

Carry-over is the case in which entitlement state **moves across a boundary without a new financial contribution**. That makes it the sharpest test of whether identity is anchored to **anything financial**:

| If the anchor is… | Then carry-over… |
|---|---|
| **Financial Basis** (A) | Has no new basis to anchor to — the anchor must be **re-established** at the new period's basis, or the concept must be version/period-tolerant |
| **Financial Contribution** (B) | Has no new contribution — carried units cannot acquire a new contribution-linked identity without a contribution |
| **Creation Event** (C) | Raises the trigger question again — does carry-over produce a creation event? (INV-07 says carry-over is **separate from entitlement creation** — analysis-level) |
| **Enrollment / Subject** (D) | Is **within** the anchor, so the anchor is undisturbed — but the anchor also did not discriminate within the period (§7.4) |
| **Period / Offering** (E) | **Directly implicates the anchor** — carry-over crosses the period, so the anchor changes, and GD-1 leaves the period undefined |
| **Composite** (F) | Depends entirely on whether the tuple includes the period — unstated |

> **No conclusion is drawn. The table records what each anchor would have to clarify.**

### 15.6 Determination

> ### **Carry-over's effect on entitlement identity: OPEN — NOT GOVERNED.**
>
> **Neither "same identity" nor "new identity" is assumed or established.**

---

## 16. Scenario Matrix

### 16.1 Method

Each scenario is evaluated across **ten dimensions**:

`FC` Financial Contribution · `AC` Accumulated Contribution · `CALC` Calculation · `SUF` Sufficiency · `EC` Entitlement Creation · `ID` **Identity** · `QTY` Quantity · `BAL` Balance · `CH` Consumption History · `USB` Usability

**Marking:** **GOVERNED** = determined by ratified governance · **OPEN — NOT GOVERNED** = the source does not determine a result.

**Missing dimensions are not completed by inference.**

**Illustrative values** (MAS-specific, per **INV-19**): Basis Amount **1750 DA**, Unit Quantity **8**, Unit Value **218.75 DA**. Proportional calculation enabled (PC-DEC-1).

---

### 16.2 S1 — Basis 1750 / 8 · P1 = 1000 · P2 = 750

| Dim | Result | Status |
|---|---|---|
| **FC** | 1000 · 750 | GOVERNED (C-1, INV-2) |
| **AC** | 1000 → **1750** | GOVERNED (MP-1, C-3) |
| **CALC** | 4 units, 125 rem. → 8 units, 0 rem. | GOVERNED (PC-DEC-3) |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED (Family 1) |
| **EC** | Authorized under GQ-PE-1 for both contributions | GOVERNED as to **permission**; `OPEN — NOT GOVERNED` as to **what the second transition produces** |
| **ID** | Is the object at step 2 the same object as at step 1? | **OPEN — NOT GOVERNED** |
| **QTY** | 4 → ? | **OPEN — NOT GOVERNED** |
| **BAL** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | No consumption | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

### 16.3 S2 — P1 = 218.75 · P2 = 218.75

| Dim | Result | Status |
|---|---|---|
| **FC** | 218.75 · 218.75 | GOVERNED |
| **AC** | 218.75 → **437.50** | GOVERNED |
| **CALC** | 1 unit, 0 rem. → 2 units, 0 rem. | GOVERNED |
| **SUF** | SUFFICIENT (exactly at Unit Value) → SUFFICIENT | GOVERNED (Family 1 — E3 boundary case) |
| **EC** | Two qualifying contributions | GOVERNED as to permission |
| **ID** | One object of 2, or two objects of 1? | **OPEN — NOT GOVERNED** |
| **QTY** | 1 → ? (2, or 1 + 1) | **OPEN — NOT GOVERNED** |
| **BAL** | 1 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Note — the granularity probe.** In S2 every quantity is an exact multiple of Unit Value, and both quantity readings give the same total (**2**). **S2 therefore isolates identity from quantity.** Whatever the total, the only question is whether the count of **objects** is 1 or 2.

### 16.4 S3 — P1 = 1000 · 4 units created · P2 = 218.75

| Dim | Result | Status |
|---|---|---|
| **FC** | 1000 · 218.75 | GOVERNED |
| **AC** | 1000 → **1218.75** | GOVERNED |
| **CALC** | 4 units, 125 rem. → `floor(1218.75/218.75)` = **5 units**, 125 rem. | GOVERNED |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 4 units; second contribution qualifies | GOVERNED as to permission |
| **ID** | Same object or second object? | **OPEN — NOT GOVERNED** |
| **QTY** | 4 → ? (Q2 = 5; Q1 = 4 + 1 = 5 — **coincide**) | **OPEN — NOT GOVERNED** |
| **BAL** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

### 16.5 S4 — P1 = 1000 · 4 units created · P2 = 750

| Dim | Result | Status |
|---|---|---|
| **FC** | 1000 · 750 | GOVERNED |
| **AC** | 1000 → **1750** | GOVERNED |
| **CALC** | 4 units, 125 rem. → **8 units, 0 rem.** | GOVERNED |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 4 units; second contribution qualifies | GOVERNED as to permission |
| **ID** | Same object, or a second object alongside? | **OPEN — NOT GOVERNED** |
| **QTY** | 4 → ? (**Q2 = 8; Q1 = 4 + 3 = 7 — diverge by one**) | **OPEN — NOT GOVERNED** |
| **BAL** | 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Note — the divergence, quantified.** Remainders `125 + 93.75` = **218.75** — exactly one Unit Value. **S4 is the canonical case where the two quantity readings diverge by exactly one unit.**

### 16.6 S5 — P1 = 1750 · 8 units created · P2 = 218.75

| Dim | Result | Status |
|---|---|---|
| **FC** | 1750 (full basis) · 218.75 | GOVERNED |
| **AC** | 1750 → **1968.75** | GOVERNED |
| **CALC** | 8 units, 0 rem. → **9 units, 0 rem.** · **CAPPED alternative: 8 units, 250 DA residual** | **GOVERNED as to the arithmetic; cap behaviour OPEN** |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 8 units; second contribution qualifies | GOVERNED as to permission |
| **ID** | Same object, second object, or capped? | **OPEN — NOT GOVERNED** |
| **QTY** | 8 → ? (9, 8 + 1, or 8) | **OPEN — NOT GOVERNED** |
| **BAL** | 8 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Note — the over-basis intersection.** Family 1 §10 **E8** governs the *classification*: *"**Cap behavior is UNGOVERNED.** Neither capped nor uncapped is selected by this semantic check. Both are semantically coherent under Family 1. The overpayment amount and its treatment (credit, refund, excess entitlement) are OUT OF SCOPE."*

**Also recorded:** `I-004_GQ_PE1_DECISION_RECORD.md` §7.4 lists *"Cap or overpayment behaviour"* among what GQ-PE-1 does not decide; the Business Semantics §9.3 classifies overpayment as *"PARTIALLY — overpayment behavior not governed."*

> **S5 is an intersection point, not a dependency** (§21.5).

### 16.7 S6 — P1 = 1000 · 4 units created · **2 units consumed** · P2 = 500

| Dim | Result | Status |
|---|---|---|
| **FC** | 1000 · 500 | GOVERNED |
| **AC** | 1000 → **1500** | GOVERNED |
| **CALC** | 4 units, 125 rem. → `floor(1500/218.75)` = **6 units**, 187.50 rem. | GOVERNED |
| **SUF** | SUFFICIENT → SUFFICIENT | GOVERNED |
| **EC** | Existing 4 units (2 consumed); second contribution qualifies | GOVERNED as to permission |
| **ID** | Same object or second object? And does consumption change the answer? | **OPEN — NOT GOVERNED** |
| **QTY** | 4 → ? (**Q2 = 6; Q1 = 4 + 2 = 6 — coincide**) | **OPEN — NOT GOVERNED** |
| **BAL** | 4 − 2 = **2** → ? | **OPEN — NOT GOVERNED** |
| **CH** | **2 units consumed. Whether that history is preserved, superseded, or unaffected by P2 is not stated.** | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Note — the basis is NOT completed.** 1500 < 1750. The student has consumed 2 of 4 created units while the basis remains open.

**Note — the coincidence.** Both quantity readings give **6** (remainders `125 + 62.50 = 187.50 < 218.75`). **The quantity question is inert in S6; the identity and consumption questions are not.**

**Note — the consumption interaction is the substantive question here**, and the **SEMANTIC RISK** (§11.3) applies: if the balance is recomputed from the accumulated aggregate, the 2 consumed units are restored (balance 6→8 under the completed-basis analogue), which SD-015 does not authorize and does not prohibit.

### 16.8 S7 — Multiple contributions before consumption

Illustratively: P1 = 500 · P2 = 500 · P3 = 750. (Generalizes the Business Semantics doc's S-10 / S-11.)

| Dim | Result | Status |
|---|---|---|
| **FC** | 500 · 500 · 750 | GOVERNED |
| **AC** | 500 → 1000 → **1750** | GOVERNED |
| **CALC** | 2 units, 62.50 rem. → 4 units, 125 rem. → **8 units, 0 rem.** | GOVERNED |
| **SUF** | SUFFICIENT → SUFFICIENT → SUFFICIENT (500 >= 218.75 is TRUE) | GOVERNED (Family 1) |
| **EC** | Three qualifying contributions | GOVERNED as to permission |
| **ID** | How many objects exist after three qualifying contributions — one, two, or three? | **OPEN — NOT GOVERNED** |
| **QTY** | 2 → 4 → ? | **OPEN — NOT GOVERNED** |
| **BAL** | 2 → 4 → ? | **OPEN — NOT GOVERNED** |
| **CH** | None | GOVERNED (vacuous) |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Note — the intermediate-state problem.** At step 2, AC = 1000 → 4 units → **SUFFICIENT** → an entitlement of 4 was (under GQ-PE-1) authorized. At step 3, AC = 1750 → 8 units. Under a single-identity reading, the step-2 state is **transient**. Under a per-contribution reading, a **4-unit entitlement persists** and the holding is at least `4 + 3 = 7` (incremental) or `4 + 8 = 12` (accumulated).

> **The corpus does not address intermediate states.** Exposed as **GQ-IA-04** and **GQ-IA-13**; **not resolved**.

### 16.9 ES-1 — Consumption occurs between contributions

| Dim | Result | Status |
|---|---|---|
| **FC** | Two contributions separated by attendance events | GOVERNED |
| **AC** | Grows across the sequence | GOVERNED |
| **CALC** | Governed as to the computation; the **basis** (Q1/Q2) is not governed | **PARTIAL** |
| **SUF** | SUFFICIENT at each evaluation | GOVERNED |
| **EC** | — | GOVERNED as to permission |
| **ID** | Does a later contribution change the identity of an object that is already partly consumed? | **OPEN — NOT GOVERNED** |
| **QTY** | — | **OPEN — NOT GOVERNED** |
| **BAL** | — | **OPEN — NOT GOVERNED** |
| **CH** | Is consumption history preserved across the later contribution? Is it affected by it? | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

**Relation to S6.** S6 is ES-1 with a specific configuration. ES-1 is the general pattern. Recorded separately because S6's arithmetic yields the coincidence finding while ES-1 states the general question.

### 16.10 ES-2 — Financial Basis V1 followed by Financial Basis V2

| Dim | Result | Status |
|---|---|---|
| **FC** | Payment 2 recorded and allocated | GOVERNED |
| **AC** | **Whether accumulation spans a version boundary is not stated.** MP-1 accumulates payments allocated *"to the same Financial Basis"*; whether V1 and V2 are "the same Financial Basis" is unaddressed. | **OPEN — NOT GOVERNED** |
| **CALC** | Governed **per version** — F1-Q5: *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution."* | **GOVERNED** for evaluation; **OPEN** for aggregation across versions |
| **SUF** | Each contribution SUFFICIENT against **its own** version's Unit Value (V1: 218.75; V2: 250) | **GOVERNED** (F1-Q5) |
| **EC** | — | GOVERNED as to permission |
| **ID** | Does the V1-derived entitlement share identity with anything the V2 contribution produces? | **OPEN — NOT GOVERNED** |
| **QTY** | — | **OPEN — NOT GOVERNED** |
| **BAL** | — | **OPEN — NOT GOVERNED** |
| **CH** | — | **OPEN — NOT GOVERNED** |
| **USB** | — | **OPEN — NOT GOVERNED** |

### 16.11 Scenario Summary

| Scenario | FC | AC | CALC | SUF | EC | **ID** | QTY | BAL | CH | USB |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S2** 218.75 → 218.75 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S3** 1000 → 218.75 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S4** 1000 → 750 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S5** 1750 → 218.75 | GOV | GOV | GOV (cap OPEN) | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **S6** 1000 → consume 2 → 500 | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |
| **S7** multiple payments | GOV | GOV | GOV | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | GOV | **OPEN** |
| **ES-1** consumption between | GOV | GOV | PARTIAL | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |
| **ES-2** V1 → V2 | GOV | **OPEN** | GOV (per version) / **OPEN** (aggregation) | GOV | GOV (permission) | **OPEN** | **OPEN** | **OPEN** | **OPEN** | **OPEN** |

**Scenarios analysed: 9.**

### 16.12 The Structural Finding

> ### The **Identity** column is `OPEN — NOT GOVERNED` in **all nine** scenarios — without exception.
>
> The columns to its left are governed. The columns to its right inherit its open status.
>
> **The scenario set cannot be completed without the identity answer.**

---

## 17. Identity Anchor × Scenario Matrix

### 17.1 Method

**Rows:** Anchors A–F.
**Columns:** Multiple Contributions · Partial Entitlement · Subsequent Contribution · Consumption Before Contribution · Financial Basis Version · Group Change · Subject Change · Carry-over.

**Every cell is classified as one of:** `SUPPORTED` · `PARTIALLY SUPPORTED` · `OPEN — NOT GOVERNED` · `SEMANTIC RISK`.

**No scoring. No ranking. No anchor is ordered by preference.**

### 17.2 The Matrix

| Anchor | Multiple Contributions | Partial Entitlement | Subsequent Contribution | Consumption Before Contribution | Financial Basis Version | Group Change | Subject Change | Carry-over |
|---|---|---|---|---|---|---|---|---|
| **A** — Financial Basis | `PARTIALLY SUPPORTED` | `SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **B** — Financial Contribution | `PARTIALLY SUPPORTED` | `SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **C** — Creation Event | `PARTIALLY SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **D** — Enrollment / Subject | `SUPPORTED` | `SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `SUPPORTED` | `SEMANTIC RISK` | `PARTIALLY SUPPORTED` |
| **E** — Period / Offering | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` |
| **F** — Composite | `PARTIALLY SUPPORTED` | `SUPPORTED` | `PARTIALLY SUPPORTED` | `OPEN — NOT GOVERNED` | `OPEN — NOT GOVERNED` | `PARTIALLY SUPPORTED` | `SEMANTIC RISK` | `OPEN — NOT GOVERNED` |

### 17.3 Cell Justifications

**`SUPPORTED` cells.**

| Cell | Justification |
|---|---|
| A × Partial Entitlement | GQ-PE-1 RATIFIED; Family 1 is a floor, not a completeness test |
| B × Partial Entitlement | Same — each qualifying partial contribution can produce an object |
| D × Multiple Contributions | SD-013 / SD-014 / ADR-046 Inv-2 govern the **scope**; multiple contributions fall within one subject enrollment |
| D × Partial Entitlement | Same |
| D × Group Change | SD-032 / ADR-029 **RATIFIED**: group transfer preserves enrollment. ADR-046 §13: *"Group transfer is within Enrollment boundary."* |
| F × Partial Entitlement | The tuple includes the governed scope component |

**`PARTIALLY SUPPORTED` cells.**

| Cell | Justification | What is missing |
|---|---|---|
| A × Multiple Contributions | MP-1 / C-3 govern accumulation **per basis** — the anchor aligns with C-3's own scope | Whether they address **one** entitlement |
| A × Subsequent Contribution | The basis is constant, so a later contribution targets a basis the anchor already covers | Whether the object is the same |
| A × Group Change | ADR-046 Inv-5 preserves the **count**; SD-026 analysis §13.3 adds *"independent of the Group's pricing"* (analysis-level) | Whether **identity** is preserved |
| B × Multiple Contributions | Structurally compatible with C-3's scope limit | No governing support; the anchor is a structural reading |
| C × Multiple Contributions | C-7 is the governed transition | C-7's cardinality and trigger are unstated |
| C × Partial Entitlement | C-7's precondition is the Family 1 SUFFICIENT verdict (GQ-PE-1 §6.1) | Whether the transition fires per contribution |
| C × Consumption Before Contribution | A creation event producing a second object leaves the first object's history intact | Whether a later event occurs at all |
| D × Carry-over | ADR-046 §13: carry-over is *"within Enrollment boundary"*; Inv-7 preserves remaining entitlement | Whether identity survives the carry |
| F × Multiple Contributions | The (enrollment × basis) tuple is constant across the sequence | Authority: the tuple is constructive |
| F × Subsequent Contribution | Same | Same |
| F × Group Change | The enrollment component is preserved (SD-032 RATIFIED) | Whether the basis component changes with the pricing configuration |

**`OPEN — NOT GOVERNED` cells.** Remainder of the matrix. In every case the corpus does not determine the identity consequence for that dimension × anchor pairing.

**`SEMANTIC RISK` cells.**

| Cell | Justification |
|---|---|
| **D × Subject Change** | **SD-035** (*"Subject change = new enrollment"* — CONFIRMED / **IMPLEMENTED**) vs **ADR-046 §15 Inv-6** (*"Subject change transfers applicable entitlement"* — RATIFIED) and **SD-033**. If the anchor is the enrollment and a subject change yields a **new enrollment**, the anchor changes while the corpus says entitlement **transfers**. **Two governed statements point in opposite directions** (§14.3, §22.6). |
| **F × Subject Change** | Same tension — the tuple's subject/enrollment components change on subject change while ADR-046 Inv-6 says transfer. |

### 17.4 Matrix Observations

| Observation | Note |
|---|---|
| No anchor is `SUPPORTED` across all eight columns | — |
| The **most-populated** row is **D** and **F** | This is a **coverage** observation, not a merit judgment |
| **D** has the only `SEMANTIC RISK` cells among the single-component anchors | Recorded because the risk arises from the governed tension, not from the anchor's construction |
| **E** is `OPEN — NOT GOVERNED` in **all eight** columns | The period concept itself is `OPEN` (GD-1) |
| **Subsequent Contribution** is `OPEN — NOT GOVERNED` or `PARTIALLY SUPPORTED` for **every** anchor | This is the **GQ-PE-6 question column** |
| **Consumption Before Contribution** is `OPEN — NOT GOVERNED` for four anchors and `PARTIALLY SUPPORTED` for one | The `SEMANTIC RISK` (§11.3) applies to the **models built on** the anchors, not to the anchors themselves |

> **No cell is marked with a merit or preference classification. No anchor is scored. No anchor is ranked.**

---

## 18. Decision Readiness of Each Anchor

### 18.1 Readiness Dimensions

For each anchor: **Semantic definition available?** · **Identity boundary defined?** · **Quantity relationship defined?** · **Balance relationship defined?** · **Consumption relationship defined?** · **Version relationship defined?** · **Contribution lineage defined?** · **Group/Subject relationship defined?** · **Carry-over relationship defined?**

### 18.2 Anchor A — Financial Basis

| Dimension | Result |
|---|---|
| Semantic definition available? | **PARTIAL** — G-DEC-3 = A adopts the concept; **detailed structure requires subsequent governance** |
| Identity boundary defined? | **NO** |
| Quantity relationship defined? | **NO** |
| Balance relationship defined? | **NO** |
| Consumption relationship defined? | **NO** |
| Version relationship defined? | **NO** — version-aware evaluation governed; identity `OPEN` |
| Contribution lineage defined? | **NO** |
| Group/Subject relationship defined? | **PARTIAL** — group: count preserved; subject: `OPEN` |
| Carry-over relationship defined? | **NO** |

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

### 18.3 Anchor B — Financial Contribution

| Dimension | Result |
|---|---|
| Semantic definition available? | **NO** — C-1 defines a contribution financially; no identity cardinality |
| Identity boundary defined? | **NO** |
| Quantity relationship defined? | **NO** — Q1 vs Q2 unestablished |
| Balance relationship defined? | **NO** — no aggregation rule |
| Consumption relationship defined? | **NO** — no selection rule |
| Version relationship defined? | **NO** |
| Contribution lineage defined? | **NO** — entitlement lineage NOT GOVERNED |
| Group/Subject relationship defined? | **NO** |
| Carry-over relationship defined? | **NO** |

**Classification: `SEMANTICALLY INSUFFICIENTLY DEFINED`** — the anchor has no governing support, and its two quantity readings produce defective totals in S1/S4.

### 18.4 Anchor C — Creation Event

| Dimension | Result |
|---|---|
| Semantic definition available? | **PARTIAL** — C-7 is the governed transition |
| Identity boundary defined? | **NO** — cardinality unstated |
| Quantity relationship defined? | **NO** |
| Balance relationship defined? | **NO** |
| Consumption relationship defined? | **PARTIAL** — per-object history would be preserved by construction |
| Version relationship defined? | **NO** |
| Contribution lineage defined? | **PARTIAL** — if one-per-contribution; otherwise no |
| Group/Subject relationship defined? | **NO** |
| Carry-over relationship defined? | **NO** — the trigger question recurs |
| **Additional blocker** | **C-7 admits *"establishes **or updates**"*** — the anchor's central term is unqualified (P-17) |

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

### 18.5 Anchor D — Enrollment / Subject

| Dimension | Result |
|---|---|
| Semantic definition available? | **YES** for the **scope** — SD-013 / SD-014 / ADR-046 §15 Inv-2 |
| Identity boundary defined? | **NO** — scope ≠ identity cardinality (§7.4) |
| Quantity relationship defined? | **NO** |
| Balance relationship defined? | **NO** |
| Consumption relationship defined? | **NO** |
| Version relationship defined? | **NO** |
| Contribution lineage defined? | **NO** |
| Group/Subject relationship defined? | **PARTIAL** — group: enrollment preserved (SD-032 RATIFIED); subject: `SEMANTIC RISK` |
| Carry-over relationship defined? | **PARTIAL** — within the boundary; identity across the carry `OPEN` |
| **Additional limitation** | The anchor is **constant across S1–S7 and ES-1** — it does not discriminate within the scenario set where GQ-PE-6 becomes live |

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`** — the anchor with the most governing support is also the one that does not discriminate across the question's live scenarios.

### 18.6 Anchor E — Period / Offering

| Dimension | Result |
|---|---|
| Semantic definition available? | **NO** — `ADR-046 §13`: *"Period definition and mechanics are governed by GD-1 (**OPEN**)."* |
| Identity boundary defined? | **NO** |
| Quantity relationship defined? | **NO** |
| Balance relationship defined? | **NO** |
| Consumption relationship defined? | **NO** |
| Version relationship defined? | **NO** |
| Contribution lineage defined? | **NO** |
| Group/Subject relationship defined? | **NO** |
| Carry-over relationship defined? | **NO** — and the carry **crosses** the anchor, making the anchor dependent on the undefined period |

**Classification: `SEMANTICALLY INSUFFICIENTLY DEFINED`** — the anchor's defining concept is itself `OPEN`.

### 18.7 Anchor F — Composite

| Dimension | Result |
|---|---|
| Semantic definition available? | **NO** — no source proposes a composite |
| Identity boundary defined? | **NO** — whether the version or the period is a component is unstated |
| Quantity relationship defined? | **NO** |
| Balance relationship defined? | **NO** |
| Consumption relationship defined? | **NO** |
| Version relationship defined? | **NO** — the composite's behaviour depends on whether the version is a component |
| Contribution lineage defined? | **NO** |
| Group/Subject relationship defined? | **PARTIAL** — enrollment component governed; subject component `SEMANTIC RISK` |
| Carry-over relationship defined? | **NO** |

**Classification: `REQUIRES ADDITIONAL GOVERNANCE`**

### 18.8 Readiness Summary

| Anchor | Classification |
|---|---|
| **A** — Financial Basis | `REQUIRES ADDITIONAL GOVERNANCE` |
| **B** — Financial Contribution | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **C** — Creation Event | `REQUIRES ADDITIONAL GOVERNANCE` |
| **D** — Enrollment / Subject | `REQUIRES ADDITIONAL GOVERNANCE` |
| **E** — Period / Offering | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **F** — Composite | `REQUIRES ADDITIONAL GOVERNANCE` |

| Classification | Count |
|---|---|
| `DECISION-READY` | **0** |
| `REQUIRES ADDITIONAL GOVERNANCE` | **4** |
| `SEMANTICALLY INSUFFICIENTLY DEFINED` | **2** |

> **No anchor is `DECISION-READY`.**
>
> **No anchor is selected. No ranking is applied. No preference is expressed.**

---

## 19. Effect on UPDATE / NEW / REPLACE

### 19.1 Scope of This Section

> **Only the logical dependency is analysed.**
>
> **UPDATE is not decided. NEW is not decided. REPLACE is not decided. None is evaluated as better or worse.**

### 19.2 Why Identity Must Be Defined First

The three formulations are **verbs**. Each verb takes an **object** — the entitlement. A lifecycle model states **what happens to that object**. If the object's identity is undefined, the model's central claim is unstatable.

| Formulation | Its claim | What the claim presupposes |
|---|---|---|
| **UPDATE** | *"Existing entitlement is updated"* | **That there is a determinable existing entitlement** — i.e. an identity rule determining which object is "the existing" one |
| **NEW** | *"A new entitlement is created"* | **That "new" is distinguishable from "existing"** — i.e. an identity rule |
| **REPLACE** | *"The existing entitlement is replaced"* | **That there is a determinable existing entitlement, and that "replaced" is distinguishable from "updated"** — i.e. an identity rule **and** a classification rule (§9.3 of the predecessor) |

**Without an identity rule, none of the three claims is falsifiable.** Each could be asserted about the same state, and no observation could distinguish them.

### 19.3 The Logical Dependency, Stated

```
        IDENTITY ANCHOR
        (undefined)
              │
              │  determines what "the existing entitlement" refers to
              ▼
     ┌────────────────────┐
     │  LIFECYCLE MODEL   │
     │ UPDATE / NEW /     │
     │ REPLACE            │
     └────────────────────┘
```

> **Identity is upstream of the lifecycle model. The lifecycle model is downstream of identity.**
>
> **This is a dependency of logical form, not a governance prerequisite invented by this artifact.**

### 19.4 Per-Model Determination

| Model | Determination |
|---|---|
| **UPDATE** | **Cannot be semantically evaluated completely until identity anchor governance is established.** |
| **NEW** | **Cannot be semantically evaluated completely until identity anchor governance is established.** |
| **REPLACE** | **Cannot be semantically evaluated completely until identity anchor governance is established.** — and additionally requires the classification question at §19.6 |
| **REPLACE — additional status** | **REPLACE IS NOT SEMANTICALLY DEFINED IN CURRENT GOVERNANCE** (predecessor §9.3). This status is independent of the identity anchor: REPLACE would require clarification **even if** the anchor were established. |

### 19.5 Limited Observations That Do NOT Require the Identity Anchor

Per instruction, any aspect evaluable without the anchor is distinguished from a lifecycle decision.

| Observable aspect | What is observable | Why it is not a lifecycle decision |
|---|---|---|
| **Financial layer** | Contributions, allocation, accumulation are governed (C-1, C-2, C-3, MP-1) | These operate on the financial side; identity of the entitlement is not implicated |
| **Calculation output** | The computed quantity and remainder are governed at each evaluation (PC-DEC-3) | The **value** is computable; the **basis** (Q1/Q2) is not governed |
| **Sufficiency verdict** | SUFFICIENT / NOT SUFFICIENT is governed (Family 1; E6) | A verdict on the financial input |
| **Creation permission** | GQ-PE-1 removes the categorical exclusion of partial contributions | A **permission**, not a model |
| **Consumption decrement** | SD-015 / SD-016 govern the decrement and the EXCUSED preservation | A **state operation** on an existing object; presupposes identity, does not determine it |
| **Scope** | Per subject enrollment (SD-013 / SD-014 / ADR-046 Inv-2) | A **scope**, not identity cardinality (§7.4) |
| **Count preservation on transfer** | ADR-046 Inv-5 / Inv-6 preserve the count | A statement about the **count**, not objecthood (§14.2) |
| **Ownership** | Enrollment owns entitlement (ADR-046 §12) | An **ownership** statement, not an identity rule |

> **These are governed facts. None of them selects or evaluates a lifecycle model.**

### 19.6 The Additional Classification Question for REPLACE

| Question | Status |
|---|---|
| Is REPLACE a distinct semantic model, an UPDATE variant, or a representation? | **OPEN — NOT GOVERNED** |
| If REPLACE is **representational**, which layer governs it? | The corpus assigns representation to **Technical Design** — ADR-046 §16 (*"Database schema | NOT YET — Implementation design"*) |
| Does this artifact classify it? | **NO** |

### 19.7 What This Section Does Not Do

> **This section does not decide UPDATE, NEW, or REPLACE.**
>
> **It does not rank them. It does not evaluate them as alternatives.**
>
> Its only finding is the **logical dependency**: each requires the identity anchor to be evaluable, and **none has been evaluated**.

---

## 20. Governance Questions

### 20.1 The Fifteen Required Questions

Each is classified as **SEMANTIC** · **BUSINESS GOVERNANCE** · **LIFECYCLE GOVERNANCE** · **TECHNICAL DESIGN**. **None is resolved.**

| ID | Question | Classification | Status | Basis |
|---|---|---|---|---|
| **GQ-IA-01** | **What is the identity anchor?** | **SEMANTIC** | **OPEN — NOT GOVERNED** | §5.3 — NO GOVERNED IDENTITY ANCHOR ESTABLISHED |
| **GQ-IA-02** | **Can multiple financial contributions belong to one entitlement?** | **SEMANTIC** | **OPEN — NOT GOVERNED** | §7.1, §7.2; S1–S7 |
| **GQ-IA-03** | **Can one contribution create multiple entitlement units under one identity?** | **SEMANTIC** | **GOVERNED — YES.** Calculation may produce N units from one contribution (C-4, C-5, PC-DEC-3; Family 1 §10 E5: 1000 DA → 4 units; E7: 1750 DA → 8 units). *Whether all N units share **one identity** is `OPEN — NOT GOVERNED`.* | C-4 / C-5 / PC-DEC-3 / E5 / E7 |
| **GQ-IA-04** | **Can one entitlement contain units originating from multiple contributions?** | **SEMANTIC** | **OPEN — NOT GOVERNED** | §7.1; §10.5 (analysis-level evidence only) |
| **GQ-IA-05** | **What happens to identity after consumption?** | **SEMANTIC / LIFECYCLE GOVERNANCE** | **PARTIAL** — C-8 establishes balance as a lifecycle state *"not a creation condition"*, so identity is not destroyed by consumption. Whether identity is **otherwise** affected is `OPEN — NOT GOVERNED`. | C-8; §13 |
| **GQ-IA-06** | **Can a later contribution modify an already-consumed entitlement?** | **SEMANTIC / LIFECYCLE GOVERNANCE** | **OPEN — NOT GOVERNED.** Flagged **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** where the modification is balance-targeted and computed from the aggregate (§11.3). | §11; S6; ES-1 |
| **GQ-IA-07** | **What happens when the Financial Basis version changes?** | **SEMANTIC** | **OPEN — NOT GOVERNED** — version-aware **evaluation** governed (F1-Q5); aggregation/identity not (P-20). **EL-DEC-4 is `[D] OPEN`.** | §12 |
| **GQ-IA-08** | **Does group change preserve entitlement identity?** | **LIFECYCLE GOVERNANCE** | **PARTIAL** — ADR-046 §13 places it within the Enrollment boundary; Inv-5 preserves the **count**; SD-032 / ADR-029 **RATIFIED** preserve the **enrollment**. **Identity not addressed.** | §14.1 |
| **GQ-IA-09** | **Does subject change preserve entitlement identity?** | **LIFECYCLE GOVERNANCE** | **SEMANTIC RISK** — ADR-046 Inv-6 / SD-033 say entitlement **transfers**; SD-035 says *"Subject change = new enrollment"* (CONFIRMED / **IMPLEMENTED**). **The two governed statements are in tension.** | §14.3; §22.6 |
| **GQ-IA-10** | **How does carry-over affect identity?** | **LIFECYCLE GOVERNANCE** | **OPEN — NOT GOVERNED.** Neither same-identity nor new-identity assumed. **EL-DEC-1/2/3 `[D] OPEN`.** | §15 |
| **GQ-IA-11** | **Is contribution lineage required at the entitlement level?** | **SEMANTIC** | **NOT GOVERNED** — no source definition exists. Only **financial allocation** lineage is governed. | §13.2 |
| **GQ-IA-12** | **Can one entitlement span multiple Financial Basis versions?** | **SEMANTIC** | **OPEN — NOT GOVERNED** | §12.4; ES-2 |
| **GQ-IA-13** | **Can multiple entitlement identities exist for one Financial Basis?** | **SEMANTIC** | **OPEN — NOT GOVERNED** | §7.1, §7.2; S7 |
| **GQ-IA-14** | **What is the relationship between identity and entitlement balance?** | **SEMANTIC** | **PARTIAL** — distinct (C-8: *"lifecycle STATE, not a creation condition"*); identity logically prior to balance (balance is defined *on* a record). The **balance update rule** is `OPEN — NOT GOVERNED` (GQ-PE-8). | §10 |
| **GQ-IA-15** | **What is the relationship between identity and consumption history?** | **SEMANTIC / LIFECYCLE GOVERNANCE** | **OPEN — NOT GOVERNED.** Whether consumption history must be preserved as a governed artifact is not established; whether a consumed quantity is irreversible is not established. | §11 |

### 20.2 Additional Questions Exposed

| ID | Question | Classification | Status |
|---|---|---|---|
| **GQ-IA-16** | What **triggers** an Entitlement Creation transition when entitlement already exists? | **LIFECYCLE GOVERNANCE** | **OPEN — NOT GOVERNED** — §7.3; `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §15 Q-2 / §17 Q-2 |
| **GQ-IA-17** | Is the Calculation for a **subsequent** contribution computed over the accumulated total (Q2) or per contribution (Q1)? | **SEMANTIC** | **OPEN — NOT GOVERNED** — §9.5 |
| **GQ-IA-18** | Does the Family 1 §10 **E6** accumulation rule (*"Individual payments are NOT independently evaluated"*) extend beyond the **qualification predicate** to Calculation? | **SEMANTIC** | **OPEN — NOT GOVERNED** — the sentence's stated scope is the predicate (§8.7) |
| **GQ-IA-19** | Is **REPLACE** a distinct semantic model, an UPDATE variant, or a representation? | **SEMANTIC** *(or TECHNICAL DESIGN, if representational)* | **OPEN — NOT GOVERNED** |
| **GQ-IA-20** | Is V1 and V2 **one** Financial Basis in two states, or **two** Financial Bases? | **SEMANTIC** | **OPEN — NOT GOVERNED** — §12.4 |
| **GQ-IA-21** | What becomes of an entitlement created at an **intermediate** step (S7)? | **SEMANTIC** | **OPEN — NOT GOVERNED** — §16.8 |
| **GQ-IA-22** | Is a **mutable total quantity** a property of a created entitlement at all? | **SEMANTIC** | **OPEN — NOT GOVERNED** — C-8 speaks only of unconsumed units (§9.5) |
| **GQ-IA-23** | Is **cap / over-basis** behaviour `OPEN`, and does it intersect the identity question? | **BUSINESS GOVERNANCE** | **OPEN — NOT GOVERNED** — E8: *"Cap behavior is UNGOVERNED"*; **no dependency established** (§21.5) |
| **GQ-IA-24** | Must **consumption history** be preserved as a governed artifact? | **LIFECYCLE GOVERNANCE** | **OPEN — NOT GOVERNED** — §6.10 |
| **GQ-IA-25** | Is a **monetary remainder** accumulated across contributions, or only preserved? | **SEMANTIC / BUSINESS GOVERNANCE** | **OPEN — NOT GOVERNED** — C-12 governs **preservation**; accumulation is asserted only at analysis level (P-16) |

### 20.3 Classification Summary

| Classification | Questions | Count |
|---|---|---|
| **SEMANTIC** | GQ-IA-01, 02, 03\*, 04, 05\*, 06\*, 07, 11, 12, 13, 14\*, 15\*, 17, 18, 19\*, 20, 21, 22, 25\* | **19** |
| **LIFECYCLE GOVERNANCE** | 05\*, 06\*, 08, 09, 10, 15\*, 16, 24 | **8** |
| **BUSINESS GOVERNANCE** | 23, 25\* | **2** |
| **TECHNICAL DESIGN** | *(none at question level — see §20.4)* | **0** |

\* Classified under more than one heading where the question spans layers. **Total questions exposed: 25** (GQ-IA-01 … GQ-IA-25), of which **24 are unresolved** and **1 is governed** (GQ-IA-03 — with an explicit open sub-part).

### 20.4 What Is Classified as Technical Design

**None of the twenty-five GQ-IA questions is a Technical Design question.** The corpus does assign several related items to Technical Design:

| Item | Classification | Source |
|---|---|---|
| The mechanism identifying the applicable Financial Basis version | **TECHNICAL DESIGN** | F1-Q5 implementation note |
| Database schema for entitlement state | **TECHNICAL DESIGN** | ADR-046 §16 |
| Integration consistency model, sequencing, delivery, retry, idempotency | **TECHNICAL DESIGN** | ADR-046 §14; Integration Contract §16 rows 18–23 |
| Where a Monetary Remainder is stored | **TECHNICAL DESIGN** | Dependency Map Q-11 |
| Whether an update is a mutable write or a compensating append | **TECHNICAL DESIGN** | ADR-046 §16 |

**Technical Design is NOT AUTHORIZED.**

### 20.5 What Is Not Exposed

Deliberately absent — creating them would invent scope:

- whether a partial contribution may create entitlement (**DECIDED — GQ-PE-1**)
- what the sufficiency predicate is (**DECIDED — GQ-PE-2 = Family 1**)
- the Unit Value derivation (**GOVERNED — Family 1 §4.2, G-DEC-2/4**)
- whether the balance is a single cumulative number (**GQ-PE-8 — OPEN, separate**)
- whether the entitlement is usable (**Usability policy — OPEN**)

**None of them is resolved here.**

---

## 21. Dependency Analysis

### 21.1 The Authoritative Dependency Map — Preserved

From `I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md` §5.1, row **Q-06** — reproduced verbatim:

> **Q-06 GQ-PE-6** | **C INDEPENDENT** | `GQ-PE-1 (RATIFIED); MP-1 (DECIDED)` | `Q-08 (soft — supplies the mechanism Q-08 describes)` | **NO DEPENDENCY — all declared prerequisites satisfied** | *"Same doc, §10 GQ-PE-6: '**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution).' GQ-PE-8 is **not** listed."* | **HIGH — absence of the GQ-PE-8 edge is explicit**

### 21.2 GQ-PE-6 Prerequisites — Satisfied

| Declared dependency | Status | Satisfied? |
|---|---|---|
| **GQ-PE-1 = YES** | **RATIFIED** — 2026-10-03 | **YES** |
| **MP-1 (cumulative contribution)** | **DECIDED** — MP-1 = B | **YES** |

> **GQ-PE-6 has no unmet dependency.** Preserved unaltered.

### 21.3 The GQ-PE-8 Relationship — Direction Preserved

| Field | Value |
|---|---|
| From | Q-08 — GQ-PE-8, Entitlement Balance (C-8) |
| **To** | **Q-06 — GQ-PE-6, UPDATE vs NEW on subsequent contribution** |
| Type | **SOFT** |
| Evidence | GQ-PE-8 body: *"**Subsequent payment = balance may increase (GQ-PE-6)**"* |
| **Direction** | **Q-06 → Q-08. The reverse is not evidenced.** |

> ### **The relationship is GQ-PE-6 → GQ-PE-8, SOFT.**
>
> ### **This direction is preserved. It is NOT reversed.**

**Reinforcement.** GQ-PE-8's second candidate formulation — *"Or is it tracked per-payment (each payment creates its own entitlement)?"* — **presupposes** the GQ-PE-6 answer. This is consistent with the established direction and does not reverse it.

### 21.4 GQ-PE-8 Does Not Block Identity-Anchor Preparation

> **GQ-PE-8 does not block identity-anchor preparation.**
>
> **Nor does it block the identity-anchor decision.** Both sources omit the edge in both directions; the Dependency Map classifies Q-06 as **C INDEPENDENT**.

### 21.5 Candidate Dependencies — Tested and NOT Introduced

| Candidate | Outcome | Evidence |
|---|---|---|
| **GQ-PE-8 blocks the identity anchor** | **NOT ESTABLISHED** | Both sources omit it; direction runs GQ-PE-6 → GQ-PE-8 |
| **GD-1 blocks the identity anchor** | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before **implementing** carry-over mechanics and entitlement balance computation."* An **implementation** gate. `STUDY_DUES_BUSINESS_TRUTH.md:854` records GD-1 as *"Blocks outstanding, entitlement, carry-over"* — **blocking scope not decomposed**, and no source states a **governance** prerequisite for the anchor. |
| **SD-026 blocks the identity anchor** | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before **implementing** entitlement creation logic."* An **implementation** gate. |
| **Cap / over-basis blocks the identity anchor** | **NOT ESTABLISHED** | E8: cap behaviour UNGOVERNED; Dependency Map Q-09: **NO EXPLICIT DEPENDENCY ESTABLISHED**. S5 is an **intersection**, not a dependency. |
| **Sub-threshold blocks the identity anchor** | **NOT ESTABLISHED** | Dependency Map Q-10: depends only on RATIFIED items |
| **EL-DEC-4 blocks the identity anchor** | **NOT ESTABLISHED** | `[D] OPEN` and directly relevant (§12.5), but **no source declares an ordering** |
| **NM-DEC-1 blocks the identity anchor** | **NOT ESTABLISHED** | A **naming** question (G-DEC §9.5); the identity question does not depend on the entity's name |
| **SD-017 blocks the identity anchor** | **NOT ESTABLISHED** | ADR-046 §17: *"Must be resolved before implementing consumption logic for ABSENT."* An **implementation** gate |
| **Consumption (SD-015) blocks the identity anchor** | **NOT ESTABLISHED** | No edge recorded. Consumption is a **specification requirement inside** the chosen model and the locus of the **SEMANTIC RISK** — not an upstream prerequisite |
| **Contribution lineage blocks the identity anchor** | **NOT ESTABLISHED** | Lineage is NOT GOVERNED (§13); no source declares it a prerequisite. It is a **consequence axis** (§13.5) |
| **Version identity (GQ-IA-20) blocks the identity anchor** | **NOT ESTABLISHED** | ES-2 is a **manifestation** of the identity question, not a prerequisite |
| **The identity anchor blocks GQ-PE-8** | **RECORDED AS CONSEQUENCE, NOT AS A NEW EDGE** | Consistent with the Map's existing *"supplies the mechanism Q-08 describes"* characterization. **Not reversed. Not introduced.** |

### 21.6 No Dependency Introduced

> ### **No dependency is introduced by this artifact.**
>
> Every candidate was tested against a source statement and classified. Where a source does not establish a dependency, the classification is **NOT ESTABLISHED** or **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**.
>
> **The authoritative dependency map is preserved unaltered.**

### 21.7 Sequencing Observation — Recorded, Not an Edge

| Observation | Note |
|---|---|
| GQ-PE-6's answer will **constrain** GQ-PE-8's representation options | One-object-per-scope closes GQ-PE-8's *"tracked per-payment"* formulation; one-object-per-contribution opens it |
| This is a **consequence of sequencing**, not a dependency edge | It does not reverse the direction; it does not make GQ-PE-8 a prerequisite |

**No prerequisite chain for the identity anchor is established by any source.**

---

## 22. Provenance and Contradictions

### 22.1 Preservation Discipline

> **All previously identified provenance contradictions are preserved.**
>
> **None is silently reconciled. No source artifact is changed.**

### 22.2 P-21 — Session Ledger Arithmetic (NEW)

**Source:** `STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md` §12.1–§12.3.

**The recorded ledger, verbatim:**

```
Session Wallet / Ledger:
  Date       | Operation              | +   | -   | Balance
  01/01      | January subscription   | 8   |     | 8
  05/01      | Attendance             |     | 1   | 7
  10/01      | Attendance             |     | 1   | 6
  15/01      | Excused absence        | 0   |     | 6
  20/01      | Attendance             |     | 1   | 5
  25/01      | Attendance             |     | 1   | 4
  28/01      | Attendance             |     | 1   | 3
  01/02      | February subscription  | 8   |     | 11
  01/02      | Carry-over             | 2   |     | 13
```

**The discrepancy.**

| Reading | Value |
|---|---|
| **January closing balance as the ledger states it** | **3** (8 − 5 attendance events; the excused absence is 0) |
| **Unused sessions stated in §12.1** | **2** — *"explicit example: 2 unused sessions carry from January to February"* |
| **§12.4 carry-over condition** | *"Remaining sessions at period end | YES — per academic policy"* — which points to the **3** the ledger shows |

**The two problems.**

| # | Problem |
|---|---|
| 1 | The ledger's implied remainder (**3**) and the stated example (**2**) **disagree**. |
| 2 | The ledger applies the carry-over entry (**+2**) on top of a balance (**11**) that already includes January's un-consumed units via the `3 + 8 = 11` roll-forward. Under the single running-wallet reading the column presents, the carry-over entry **adds units a second time**, producing **13** where either reading yields **11** (if 3 carry) or **10** (if 2 carry). |

**Disposition:** **PROVENANCE CONTRADICTION — PRESERVED, NOT RECONCILED.**

**Scope note.** The ledger is presented at §12.3 under the statement *"The MAS discussions explicitly approve a Session Ledger model"*. Whether the ledger is **illustrative**, **normative**, or **arithmetically revised in a later artifact** is not stated in the corpus inspected. **This artifact does not resolve it, and does not use the ledger as a source of governed semantics.**

**Relevance to the identity question.** The ledger's **structure** — one entry per event, including separate entries for a new-period subscription and for carry-over — is **evidence bearing on composition and granularity**. It is recorded as such. **It is not governance**, and **no identity conclusion is drawn from it.**

### 22.3 P-22 — Unit Type Configurability vs "Entitlement Is a Session Count" (NEW)

| Statement | Text | Source | Status |
|---|---|---|---|
| **G-DEC-1 = C** | *"Unit type is **CONFIGURABLE** per Group. Each Group may configure its own entitlement unit type (e.g., **lesson, session, module, period, class**). **The entitlement unit type is not fixed universally.**"* | `I-004_GDEC_RATIFICATION_DECISION.md` §4.1 | **RATIFIED** |
| **SD-026 invariant** | *"INV-02 | **Entitlement is a session count, not a monetary amount** | MAS evidence (Session Wallet) | MUST be preserved"* | `STUDY_DUES_SD026_..._ANALYSIS.md` §16.1 | Analysis-level; source recorded as *"MAS evidence (Session Wallet)"* |

**The contradiction.** G-DEC-1 = C (RATIFIED) establishes that the entitlement unit type is **configurable** and **explicitly enumerates "session" as one of several possible unit types** alongside *lesson, module, period, class*. INV-02 states that entitlement *"is a session count"* and marks it MUST be preserved. **If the unit type is configurable, "entitlement is a session count" cannot be a universal statement.**

**Corroborating evidence within the same corpus:**

| Evidence | Text |
|---|---|
| G-DEC-1 Explicit Non-Decisions | *"does NOT decide unit type taxonomy"* |
| G-DEC-5 review of `STUDY_DUES_BUSINESS_TRUTH.md` | *"MAS-specific values remain illustrative; may require classification update"* |
| G-DEC §8 | ADR-046 impact row: *"Unit type configurability decided; entity naming remains separate"* |

**Disposition:** **PROVENANCE CONTRADICTION — PRESERVED, NOT RECONCILED.**

**Scope note.** The contradiction concerns whether "session" is a **universal unit type** or a **MAS-specific configured value**. **This artifact does not resolve it.** It is recorded because the identity question is phrased in terms of *"a Lesson Entitlement"*, and the corpus's own unit-type configurability bears on whether "lesson"/"session" is a stable semantic unit or a configured label.

### 22.4 P-23 — Superseded Open-Item Registers (NEW)

Several artifacts record items as unresolved that have since been decided. **Historic accuracy is preserved; the records are not rewritten.**

| Artifact | Recorded as unresolved | Subsequently | Classification |
|---|---|---|---|
| `I-004_GDEC_RATIFICATION_DECISION.md` §5 rows 7–9 | *"Proportional calculation remains unresolved"* · *"SD-026-D remains unresolved"* · *"I-004 sufficiency predicate remains unresolved/blocked"* | PC-DEC-1..4 RATIFIED; SD-026-D-1..4 DECIDED; GQ-PE-2 RATIFIED | **HISTORICAL — superseded in substance** |
| Same, §9.1 | PC-DEC-1 *"[C] UNRATIFIED"*; PC-DEC-2/3/4 *"[D] OPEN"* | All four ratified | **HISTORICAL — superseded in substance** |
| Same, §9.2 | PP-DEC-1 *"[D] DEFERRED"*; PP-DEC-2/3 *"[D] OPEN"* | All three ratified | **HISTORICAL — superseded in substance** |
| Same, §9.3 | I-004-D1 *"[D] BLOCKED — SD-026-D"* | SD-026-D decided; GQ-PE-2 RATIFIED | **HISTORICAL — superseded in substance** |
| Same, §9.4 | **EL-DEC-1..4** *"[D] OPEN"* | **STILL OPEN** | **CURRENT — not superseded** |
| Same, §9.5 | **NM-DEC-1..3** *"[D] OPEN"* | **STILL OPEN** | **CURRENT — not superseded** |
| `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §14 / §15 Q-3 / §17 Q-3 | *"Does partial payment create entitlement? | **NOT DECIDED**"* | **GQ-PE-1 RATIFIED** | **HISTORICAL — superseded in substance** |
| Same, §15 Q-2 / §17 Q-2 | *"Is entitlement creation triggered by payment existence, invoice state, financial sufficiency, or another governed fact? | **OPEN**"* | **Partially answered** — Family 1 now supplies the sufficiency condition; the **trigger** remains `OPEN` (**GQ-IA-16**) | **PARTIALLY SUPERSEDED / PARTIALLY CURRENT** |
| Same, §15 Q-1 | *"What specific Finance fact constitutes the authoritative basis … | **PARTIALLY ANSWERED**"* | Family 1 supplies the predicate | **PARTIALLY SUPERSEDED** |
| Same, §15 Q-6 / §17 Q-6 | *"What correlation identity … | **PARTIALLY ANSWERED — enrollment_id is required; additional identity is DOWNSTREAM**"* | **STILL CURRENT** — and **still does not address the entitlement identity** (§5.4) | **CURRENT** |
| `STUDY_DUES_SD026_..._ANALYSIS.md` §16.2 | INV-P1…INV-P4 *"OPEN — SD-026 must decide"* | Permission and predicate decided; **proportionality governed** (PC-DEC-1 = C) | **HISTORICAL — superseded in substance** |
| Same, §17 / §18 | Candidate-mapping models A–F, with the analysis's **own verdict labels** | A different model set (mapping models, **not** identity anchors) | **HISTORICAL / CURRENT** — the analysis's verdict vocabulary applies to **its own** candidate set and **does not transfer** to the identity anchors |

**Disposition:** **HISTORICAL / SUPERSEDED IN SUBSTANCE — PRESERVED, NOT RECONCILED.**

> **Note on the SD-026 analysis §17 model set.** Its Models A–F are **fee→entitlement mapping** models. They are **not** identity anchors and are **not** the lifecycle models UPDATE/NEW/REPLACE. **This artifact does not transfer its verdict vocabulary, and does not adopt its verdicts.** The model sets in this corpus are distinct: §17's mapping models; the Sufficiency Predicate models; the GQ-PE-6 preparation's lifecycle models; the identity anchors of §7 here.

### 22.5 P-14 through P-20 — Preserved

| ID | Item | Disposition |
|---|---|---|
| **P-14** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §9.1 — sequential interaction model (Calculation before Sufficiency; Sufficiency directly before Usability, no Entitlement Creation node) | **PRESERVED — PROVENANCE CONTRADICTION.** Contradicts SD-026-D-2 = D and C-6 ≠ C-9 |
| **P-15** | Same doc §11.2 — `I-004 sufficiency predicate \| [D] BLOCKED` | **PRESERVED — HISTORICAL** |
| **P-16** | Same doc §9.2 — *"Financial remainder **accumulation**"* vs PC-DEC-3 **preservation** | **PRESERVED — UNRESOLVED.** Bears on **GQ-IA-25** |
| **P-17** | *"establishes or updates"* (C-7 · GQ-PE-1 §6.1) and *"creates or maintains"* (ADR-046 §13) vs GQ-PE-6 OPEN | **PRESERVED — PROVENANCE CONTRADICTION.** See §22.5.1 |
| **P-18** | SD-026 OPEN + formula prohibition vs ratified C-4 / PC-DEC-3 / proportional calculation | **PRESERVED — UNRESOLVED** |
| **P-19** | Financial accumulation identity vs entitlement identity as an unresolved semantic gap | **PRESERVED — UNRESOLVED SEMANTIC GAP.** This artifact's §8 tests and confirms the gap without closing it |
| **P-20** | **Governed version-aware evaluation vs ungoverned version-aware aggregation/identity** (F1-Q5) | **PRESERVED — UNRESOLVED.** This artifact's §12 extends it to anchor-level analysis. See §22.5.2 |

#### 22.5.1 P-17 — Special Attention (Required)

> **"establishes or updates"** in GQ-PE-1
> and
> **"creates or maintains"** in ADR-046
>
> **must NOT be interpreted as ratification of UPDATE semantics.**

**Evidence — three layers:**

| # | Location | Text | Layer |
|---|---|---|---|
| 1 | **C-7** — Business Semantics §4.1 | *"A governed Enrollment transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy."* | **CONCEPT DEFINITION** |
| 2 | **GQ-PE-1 record §6.1** | *"Nature \| A governed transition that **establishes or updates** LessonEntitlement according to the applicable entitlement-creation policy"* | **DECISION RECORD** |
| 3 | **ADR-046 §13** | *"The entitlement owner (Enrollment) receives a financial validity signal and **creates or maintains** entitlement."* | **APPROVED ADR** |

**Why not a ratification:**

| # | Reason | Source |
|---|---|---|
| 1 | C-7 **limits its own scope**: *"The exact authorization condition for entitlement creation remains subject to Sufficiency / Entitlement Governance and **is not decided by this proposal**."* | C-7 |
| 2 | GQ-PE-1 §6.4 excludes it: *"That entitlements survive a subsequent contribution **as an update or a replacement** (**GQ-PE-6 — OPEN**)"* | GQ-PE-1 §6.4 |
| 3 | GQ-PE-1 §18 item 6 lists GQ-PE-6 as **OPEN** | GQ-PE-1 §18 |
| 4 | ADR-046 §16 lists the *"Detailed Payment → Entitlement integration contract"* as **NOT YET** | ADR-046 §16 |
| 5 | ADR-046 §13 states the mechanism *"**is NOT decided by ADR-046**"* | ADR-046 §13 |
| 6 | ADR-046 §13 states agreement *"does NOT assume an event named `PaymentValidityConfirmed`"*; *"The exact authoritative financial fact that permits entitlement creation is a downstream decision."* | ADR-046 §13 |

> **Operative rule for readers of this corpus:**
>
> **A maintenance verb in ratified or approved text establishes that the transition is *capable* of producing a maintained state. It does NOT establish *when* maintenance applies, *what* it applies to, or *how many* entitlements exist.**
>
> ### **A verb is not a model.**

**Additional relevance to §7.3.** The `or updates` branch is a **direct analytical obstacle for Anchor C**: an anchor built on "the Creation event" cannot accommodate a transition that C-7 itself describes as *"establishes **or updates**"*.

#### 22.5.2 P-20 — Special Attention (Required)

> **Version-aware evaluation is governed, while version-aware aggregation/identity remains open.**

| Layer | Status | Source |
|---|---|---|
| **Version-aware evaluation** | **GOVERNED** — *"a semantic requirement of G-DEC-5, not a new governance concept"* | F1-Q5 |
| **Version-aware aggregation** | **OPEN — NOT GOVERNED** | §12.2 |
| **Version-aware identity** | **OPEN — NOT GOVERNED** | §12.2 |
| **The identification mechanism** | **TECHNICAL DESIGN** | F1-Q5 implementation note |

**Extended by this artifact (§12.4).** The distinction was tested at the anchor level: for **every** anchor, version-aware identity is `OPEN — NOT GOVERNED`, while version-aware evaluation remains governed. **EL-DEC-4** (*"Are existing entitlements affected by price changes?"*) is `[D] OPEN` and directly bears on it.

### 22.6 P-24 — Subject Change: Transfer vs New Enrollment (NEW)

| Statement | Text | Source | Status |
|---|---|---|---|
| **ADR-046 §15 Inv-6** | *"Subject change transfers applicable entitlement (SD-033)"* | ADR-046 | **RATIFIED** |
| **ADR-046 §13** | *"Subject change is within Enrollment boundary. Entitlement transfer follows enrollment subject lifecycle. Price difference (SD-034) may require Finance integration. **The exact mechanism is NOT decided by ADR-046.**"* | ADR-046 | **APPROVED** |
| **SD-033** | Subject Change Transfers Applicable Entitlement | `STUDY_DUES_BUSINESS_TRUTH.md` | CONFIRMED / **RATIFICATION NEEDED** |
| **SD-035** | *"Subject change = new enrollment"* | `STUDY_DUES_BUSINESS_TRUTH.md` | **CONFIRMED (IMPLEMENTED)** |

**The contradiction.** ADR-046 Inv-6 (RATIFIED) and SD-033 state that entitlement **transfers** across a subject change. SD-035 (CONFIRMED / IMPLEMENTED) states that a subject change **is a new enrollment**. If the entitlement's identity anchor were the enrollment, a new enrollment would mean a **new identity**, while the RATIFIED invariant says the entitlement **transfers**.

**Disposition:** **PROVENANCE CONTRADICTION — PRESERVED, NOT RECONCILED.**

**Relevance.** This is the **only** `SEMANTIC RISK` classification among the anchor × scenario cells (§17.2, D × Subject Change and F × Subject Change).

### 22.7 Provenance Summary

| # | Item | Classification | Preserved |
|---|---|---|---|
| P-14 | Sequential interaction model | **PROVENANCE CONTRADICTION** | ✅ |
| P-15 | `[D] BLOCKED` sufficiency predicate | **HISTORICAL** | ✅ |
| P-16 | Remainder accumulation vs preservation | **UNRESOLVED** | ✅ |
| P-17 | Maintenance verbs (three layers) | **PROVENANCE CONTRADICTION** | ✅ |
| P-18 | SD-026 OPEN vs ratified calculation | **UNRESOLVED** | ✅ |
| P-19 | Financial accumulation identity vs entitlement identity | **UNRESOLVED SEMANTIC GAP** | ✅ |
| P-20 | Governed version evaluation vs ungoverned version identity | **UNRESOLVED** | ✅ |
| **P-21** | **Session Ledger arithmetic non-conservation** | **PROVENANCE CONTRADICTION (NEW)** | ✅ |
| **P-22** | **Unit type configurability vs "entitlement is a session count"** | **PROVENANCE CONTRADICTION (NEW)** | ✅ |
| **P-23** | **Superseded open-item registers** | **HISTORICAL — superseded in substance (NEW)** | ✅ |
| **P-24** | **Subject change: transfer vs new enrollment** | **PROVENANCE CONTRADICTION (NEW)** | ✅ |

> ### **Eleven provenance items recorded. Zero reconciled. Zero source artifacts rewritten.**

---

## 23. Decision Preparation Conclusion

### 23.1 Scope Discipline

> **This section does NOT choose an identity anchor.**
>
> **It does NOT recommend an anchor.**
>
> **It determines the readiness of the decision.**

### 23.2 Determination 1 — Is the Identity Anchor Question Decision-Ready?

| Test | Result |
|---|---|
| Is an identity anchor established in the corpus? | **NO** — §5.3, §6.7: **NO GOVERNED IDENTITY ANCHOR ESTABLISHED** |
| Is "identity anchor" a formally defined concept? | **NO** — §5.3 |
| Is any candidate anchor `DECISION-READY`? | **NO** — 0 of 6 (§18.8) |
| Does the corpus supply the semantic dimensions each anchor would require? | **NO** — §18.2–18.7 |
| Can the Project Owner select an anchor and have its consequences determined? | **NO** — selecting an anchor would not determine the quantity basis, the consumption interaction, the version behaviour, or the lineage status (§7) |

> ### **The Identity Anchor question is NOT decision-ready.**

### 23.3 Determination 2 — Which Semantic Dimensions Are Sufficiently Defined?

**Sufficiently defined (usable as-is):**

| # | Dimension | Authority |
|---|---|---|
| 1 | **Financial Contribution** recording | C-1; ADR-035; INV-2 |
| 2 | **Payment Allocation** (which Financial Basis) | C-2; SD-026-D-3 = D; INV-11 |
| 3 | **Accumulation** (per Financial Basis) and its role as the qualification input | C-3; MP-1; INV-16; **Family 1 §10 E6** |
| 4 | **Calculation** — floor with monetary remainder | C-4; C-5; PC-DEC-3; INV-7 |
| 5 | **Sufficiency** — Family 1 | GQ-PE-2 RATIFIED; PP-DEC-2; INV-15 |
| 6 | **Creation permission** for partial contributions | GQ-PE-1 RATIFIED |
| 7 | **Ownership** boundaries | ADR-046; ADR-047; INV-2/3/4; G-DEC-4 |
| 8 | **Entitlement scope** — per subject enrollment | SD-013; SD-014; ADR-046 §15 Inv-2 |
| 9 | **Consumption decrement** and EXCUSED preservation | SD-015; SD-016; ADR-046 §15 Inv-3/4 (**RATIFICATION NEEDED** on SD-015/016) |
| 10 | **Version-aware evaluation** | **F1-Q5** — a requirement of G-DEC-5 |
| 11 | **No duplication of truth** | ADR-046 §15 Inv-12 |
| 12 | **Count preservation** on group / subject transfer | ADR-046 §15 Inv-5 / Inv-6 |

### 23.4 Determination 3 — Which Dimensions Remain Open?

| # | Open dimension | Status |
|---|---|---|
| 1 | **The identity anchor itself** | `OPEN — NOT GOVERNED` |
| 2 | **Identity cardinality within a governed scope** | `OPEN — NOT GOVERNED` |
| 3 | **The Calculation basis** (Q1 vs Q2) for a subsequent contribution | `OPEN — NOT GOVERNED` |
| 4 | **The scope of E6's non-independent-evaluation rule** (predicate only, or also Calculation) | `OPEN — NOT GOVERNED` |
| 5 | **The balance update rule** | `OPEN — NOT GOVERNED` (GQ-PE-8) |
| 6 | **Consumption interaction / restoration** | **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** |
| 7 | **Whether consumption history must be preserved** | `OPEN — NOT GOVERNED` |
| 8 | **Version-aware aggregation / identity** | `OPEN — NOT GOVERNED` (P-20) |
| 9 | **Whether V1 and V2 are one basis or two** | `OPEN — NOT GOVERNED` |
| 10 | **Entitlement-level contribution lineage** | `NOT GOVERNED` |
| 11 | **Group change identity consequence** | `OPEN — NOT GOVERNED` |
| 12 | **Subject change identity consequence** | **SEMANTIC RISK** (P-24) |
| 13 | **Carry-over identity consequence** | `OPEN — NOT GOVERNED` |
| 14 | **The Creation trigger** | `OPEN — NOT GOVERNED` (GQ-IA-16) |
| 15 | **REPLACE's semantic classification** | `OPEN — NOT GOVERNED` |
| 16 | **Cap / over-basis behaviour** | `OPEN — NOT GOVERNED` (E8) |
| 17 | **Mutable total quantity as a property** | `OPEN — NOT GOVERNED` |
| 18 | **Monetary remainder accumulation** | `OPEN — NOT GOVERNED` (P-16) |

### 23.5 Determination 4 — Is Additional Semantic Governance Required?

| Test | Result |
|---|---|
| Do the open dimensions require **governance** (not merely a technical choice)? | **YES** — §20 classifies **19 of 25** exposed questions as **SEMANTIC**, and **8** as **LIFECYCLE GOVERNANCE** |
| Could a technical design choice resolve them? | **NO** — §20.4: **no GQ-IA question is a Technical Design question**; identity is a semantic property, and representation is separately assigned to Technical Design |
| Does the corpus supply the missing dimensions from another source? | **NO** — §5.3, §13.2 |
| Would selecting an anchor today produce a determinate consequence set? | **NO** — §23.2 |

> ### **Additional semantic governance IS required.**

### 23.6 Determination 5 — Can the Project Owner Make a Meaningful Decision Without Resolving Another Prerequisite?

| Test | Result |
|---|---|
| Is a **dependency prerequisite** unmet? | **NO** — GQ-PE-6's declared dependencies are satisfied (§21.2) |
| Is a **semantic prerequisite** unmet? | **YES** — the anchor's **supporting dimensions** are undefined (§23.4) |
| Is the unmet semantic material **upstream of the anchor**, or **part of its consequences**? | **Both.** The Calculation basis and the Creation trigger are **upstream** (they describe the process that produces the object). Consumption interaction, version behaviour, group/subject/carry-over consequences, and lineage are **downstream consequences** of the anchor. |
| Can the Project Owner make a **meaningful** decision now? | **A decision can be made, but its consequences would not be determinable** — because the corpus does not specify the dimensions the chosen anchor would need to be operational |

> **Determination:** the Project Owner **can** decide, but the decision would not be **determinable in its consequences** until the supporting semantic dimensions are governed.

### 23.7 Classification

| Option | Determination |
|---|---|
| **A — DECISION-READY** | **NOT APPLICABLE** — 0 of 6 anchors are decision-ready; no anchor is established (§23.2) |
| **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE** | ✅ **DETERMINED** — §23.5 |
| **C — REQUIRES ADDITIONAL BUSINESS GOVERNANCE** | **NOT APPLICABLE as the primary classification** — the open dimensions are **structural/semantic**, not business-value judgments. **One business-governance question is exposed** (GQ-IA-23, cap/over-basis) and **does not block the anchor** (§21.5) |
| **D — REQUIRES TECHNICAL DESIGN BEFORE SEMANTIC DECISION** | **NOT APPLICABLE** — §20.4: no GQ-IA question is a Technical Design question; identity is semantic and representation is separately assigned. **A caveat is recorded**: if **REPLACE** is later classified as **representational** (§19.6), that **formulation** — not the anchor question — falls under D |

> ### **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE**

### 23.8 The Governance Question That Must Be Answered Next

> ### **What is the governed identity anchor of a Lesson Entitlement?** — **and what must be governed alongside it for the answer to be determinate?**

**The accompanying dimensions, without which an anchor selection would not be determinate:**

| # | Accompanying dimension | Why required with the anchor |
|---|---|---|
| 1 | The **Calculation basis** (Q1 vs Q2) for a subsequent contribution | Without it, the anchor fixes *which object* and leaves the *quantity* undetermined (S4: 7 vs 8) — §9.6 |
| 2 | The **Creation trigger** | Without it, anchor C's cardinality is undefined (§7.3) |
| 3 | The **balance update rule**'s relationship to the anchor | Without it, the **SEMANTIC RISK** (§11.3) is unaddressed |
| 4 | The **consumption interaction** | Without it, S6 and ES-1 cannot be completed |
| 5 | The **version treatment** | Without it, ES-2 cannot be completed and P-20 is unresolved |
| 6 | **Group / subject / carry-over** consequences | Without them, three of the matrix columns remain `OPEN` |

> **This artifact identifies the accompanying dimensions. It does not govern them, and it does not select the anchor.**

### 23.9 What This Section Does Not Do

> **No anchor is selected. No anchor is recommended. No lifecycle model is selected.**
>
> Its findings are: **(1)** not decision-ready; **(2)** the defined dimensions; **(3)** the open dimensions; **(4)** additional semantic governance required; **(5)** a decision is possible but not determinable in consequence. **Nothing more.**

---

## 24. Final Governance Boundary

> ### **Entitlement Identity Anchor = NOT DECIDED**
>
> ### **GQ-PE-6 = OPEN**
>
> **No identity anchor selected.**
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

### 24.1 What Was Established — and What Was Not

| Established (preparation) | Not established (decision) |
|---|---|
| The identity anchor is not a formally defined concept (§5.3) | Which anchor governs |
| Six candidate anchors analysed, none decision-ready (§18.8) | Which anchor governs; any ranking among anchors |
| Financial accumulation identity ≠ entitlement identity (§8) | How the two relate |
| Identity and quantity are orthogonal (§9.6) | Which quantity basis applies |
| Identity is logically prior to balance and to consumption history (§10, §11) | What a subsequent contribution changes |
| **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE** on consumed-unit restoration (§11.3) | Whether restoration is permitted or prohibited |
| Version-aware evaluation governed; identity not (P-20) | How a version change affects identity |
| Entitlement lineage NOT GOVERNED (§13) | Whether lineage is required |
| Subject change carries a governed tension (P-24) | Whether subject change preserves identity |
| Carry-over's identity consequence is `OPEN — NOT GOVERNED` (§15) | Whether carry-over preserves identity |
| Identity is logically upstream of UPDATE / NEW / REPLACE (§19) | Which lifecycle model is correct |
| The preparation classification is **B** (§23.7) | The anchor |

### 24.2 What Remains Open Adjacent to This Preparation

| Item | Status |
|---|---|
| **Entitlement Identity Anchor** | **NOT DECIDED** |
| **GQ-PE-6** | **OPEN** |
| UPDATE / NEW / REPLACE | **NOT SELECTED** |
| GQ-PE-8 — Entitlement Balance semantics | OPEN |
| Calculation basis (Q1 / Q2) | `OPEN — NOT GOVERNED` |
| Consumption interaction / restoration | **SEMANTIC RISK** |
| Consumption history preservation | `OPEN — NOT GOVERNED` |
| Version-aware aggregation / identity | `OPEN — NOT GOVERNED` |
| Contribution Lineage | `NOT GOVERNED` |
| Creation trigger | `OPEN — NOT GOVERNED` |
| REPLACE classification | `OPEN — NOT GOVERNED` |
| Cap / over-basis | `OPEN — NOT GOVERNED` |
| Sub-threshold treatment | `OPEN — NOT GOVERNED` |
| Monetary Remainder accumulation / storage / ownership | `OPEN — NOT GOVERNED` |
| Usability policy | `OPEN — NOT GOVERNED` |
| **EL-DEC-1 / EL-DEC-2 / EL-DEC-3 / EL-DEC-4** | `[D] OPEN` |
| **NM-DEC-1 / NM-DEC-2 / NM-DEC-3** | `[D] OPEN` |
| GD-1 · SD-017 · SP-DEC-6 · SP-DEC-7 · residual SP-DEC-1 | OPEN |
| Refund / reversal / discount / multi-period / prepayment / bonus / trial / manual | OPEN — SD-026-D deferred |
| AI-1 / AI-2 / AI-3 representational corrections | **UNAUTHORIZED / UNPERFORMED** |

### 24.3 What This Artifact Does Not Authorize

This artifact does **not** authorize: Technical Design · source code · schema · migrations · API · UI · tests · creation of any aggregate, entity, service, or value object · any change to entitlement machinery · resolution of any provenance item in §22 · the representational corrections recorded as AI-1, AI-2, AI-3.

Authorizing any of the above requires a separate, explicit Project Owner decision. **Nothing in this document constitutes one.**

### 24.4 Decision Authority

The Entitlement Identity Anchor decision belongs to the **Project Owner — Operative Architecture Authority**, under the EduNova Governance Authority Model. This preparation supports that decision. **It does not exercise that authority.**

---

## 25. Preservation Verification

### 25.1 Governance Baseline — Verified Unchanged

| # | Item | Result |
|---|---|---|
| 1 | **GQ-PE-1** | ✅ **UNCHANGED** — cited only |
| 2 | **GQ-PE-2** | ✅ **UNCHANGED** — Family 1 reproduced verbatim in §2.1 |
| 3 | **MP-1** | ✅ **UNCHANGED** — B (CUMULATIVE CONTRIBUTION) |
| 4 | **Decision 0 = PATH B** | ✅ **UNCHANGED** |
| 5 | **G-DEC-1..5** | ✅ **UNCHANGED** — C · B · A · B · A |
| 6 | **PC-DEC-1..4** | ✅ **UNCHANGED** — incl. PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER; PC-DEC-4 = D |
| 7 | **PP-DEC-1..3** | ✅ **UNCHANGED** — MODEL-C · C · C |
| 8 | **SD-026-D-1..4** | ✅ **UNCHANGED** — C · D · D · B |
| 9 | **ADR-046** | ✅ **UNCHANGED** — read-only |
| 10 | **ADR-047** | ✅ **UNCHANGED** — read-only |
| 11 | **Integration Contract source** | ✅ **UNCHANGED** — read-only |
| 12 | **`I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md`** | ✅ **UNCHANGED** — three-dimension model preserved; `BOARD-READY / PENDING` **not** upgraded |
| 13 | **`I-004_REMAINING_GOVERNANCE_DEPENDENCY_MAP.md`** | ✅ **UNCHANGED** — Q-06 = `C INDEPENDENT`; SOFT-1 direction Q-06 → Q-08 preserved; not modified |

### 25.2 Source Artifacts — Verified Unrewritten

| # | Check | Result |
|---|---|---|
| 1 | No source artifact rewritten | ✅ **VERIFIED** — read-only inspection throughout |
| 2 | `I-004_GQ_PE6_ENTITLEMENT_IDENTITY_SEMANTIC_CLARIFICATION.md` unchanged | ✅ **VERIFIED** — read in full; not modified |
| 3 | `I-004_GQ_PE6_DECISION_PREPARATION.md` unchanged | ✅ **VERIFIED** |
| 4 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` unchanged | ✅ **VERIFIED** |
| 5 | `I-004_GDEC_RATIFICATION_DECISION.md` unchanged | ✅ **VERIFIED** |
| 6 | Study Dues governance artifacts unchanged | ✅ **VERIFIED** |
| 7 | Finance governance artifacts unchanged | ✅ **VERIFIED** |
| 8 | No frozen governance artifact modified | ✅ **VERIFIED** |

### 25.3 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | Code changed | ✅ **NONE** |
| 2 | Schema changed | ✅ **NONE** |
| 3 | Migration changed | ✅ **NONE** |
| 4 | API changed | ✅ **NONE** |
| 5 | UI changed | ✅ **NONE** |
| 6 | Tests changed | ✅ **NONE** |
| 7 | Implementation authorized | ✅ **NONE** |

### 25.4 Additional Preservation Statements

| # | Check | Result |
|---|---|---|
| 1 | No anchor selected | ✅ CONFIRMED |
| 2 | No anchor ranked | ✅ CONFIRMED |
| 3 | No anchor recommended | ✅ CONFIRMED |
| 4 | No lifecycle model selected (UPDATE / NEW / REPLACE) | ✅ CONFIRMED |
| 5 | No new entitlement lifecycle rule created | ✅ CONFIRMED |
| 6 | No new business rule created | ✅ CONFIRMED |
| 7 | No dependency introduced | ✅ CONFIRMED — §21.6 |
| 8 | No ownership invented | ✅ CONFIRMED — §6.13 |
| 9 | No lineage requirement transferred from financial to entitlement | ✅ CONFIRMED — §13.4 |
| 10 | No transfer rule created | ✅ CONFIRMED — §14.4 |
| 11 | No period rule introduced | ✅ CONFIRMED — §7.5 |
| 12 | No cap rule introduced | ✅ CONFIRMED — §16.6 |
| 13 | Consumption risk detected, not prohibited | ✅ CONFIRMED — §11.4 |
| 14 | Provenance items recorded, not reconciled | ✅ CONFIRMED — §22.7 |
| 15 | Definitional gaps disclosed, not filled | ✅ CONFIRMED — §5.3, §6.11, §6.13 |
| 16 | No general software-architecture inference used to fill gaps | ✅ CONFIRMED — §0.3 |
| 17 | GQ-PE-8 direction preserved, not reversed | ✅ CONFIRMED — §21.3 |

---

## 26. Final Report

### 26.1 Report

| Item | Result |
|---|---|
| **Artifact path** | `backend/governance/I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` |
| **Revision** | **1.0** |
| **Status** | `GOVERNANCE DECISION PREPARATION — PRE-DECISION` |
| **Decision Authority** | Project Owner — Operative Architecture Authority |
| **Implementation Authorization** | `NOT AUTHORIZED` |
| **Sections completed** | **27** — §0 + §1–§26 |
| **Source corpus inspected** | **26 artifacts** across `backend/governance/` and `governance/`, including all 14 required categories; **read in full, read-only** |
| **Identity anchors analyzed** | **6** — A Financial Basis · B Financial Contribution · C Creation Event · D Enrollment/Subject · E Period/Offering · F Composite. **None selected, none ranked, none recommended.** |
| **Scenarios analyzed** | **9** — S1, S2, S3, S4, S5, S6, S7, ES-1, ES-2 — each across **10 dimensions** |
| **Semantic dimensions analyzed** | **12** — §6.1–§6.12, plus the seven adjacent-question separations of §4.2 |
| **Matrix cells classified** | **48** — 6 anchors × 8 columns; plus **90** scenario-dimension cells (9 × 10) |
| **Invariants preserved** | Baseline preserved unaltered: GQ-PE-1 · GQ-PE-2 · MP-1 · Decision 0 = PATH B · G-DEC-1..5 · PC-DEC-1..4 · PP-DEC-1..3 · SD-026-D-1..4 · ADR-046 · ADR-047 · Integration Contract source. **No new invariant created.** |
| **Unresolved questions** | **25 exposed** (GQ-IA-01 … GQ-IA-25) — **24 unresolved**, 1 governed with an open sub-part (GQ-IA-03) |
| **Dependency findings** | GQ-PE-6 prerequisites **satisfied** (GQ-PE-1 RATIFIED · MP-1 DECIDED). **No unmet dependency.** GQ-PE-6 → GQ-PE-8 **SOFT** — **direction preserved, not reversed.** GQ-PE-8 does **not** block identity-anchor preparation or the identity-anchor decision. **No dependency introduced.** |
| **Provenance findings** | **11** — P-14 … P-24, including **4 new** (P-21 Session Ledger arithmetic · P-22 unit-type configurability · P-23 superseded registers · P-24 subject change tension). **Zero reconciled. Zero sources rewritten.** |
| **Decision readiness** | **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE** |
| **Preservation verification** | ✅ All 13 baseline items unchanged · 8 source-artifact checks passed · 7 repository checks passed · 17 additional preservation statements confirmed |
| **Implementation boundary** | **NOT AUTHORIZED** |

### 26.2 Readiness Classification

| Option | Determined |
|---|---|
| **A** — DECISION-READY | **NOT APPLICABLE** — 0 of 6 anchors decision-ready |
| **B** — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE | ✅ **DETERMINED** |
| **C** — REQUIRES ADDITIONAL BUSINESS GOVERNANCE | **NOT APPLICABLE as primary** — one business-governance question exposed (cap/over-basis), does not block |
| **D** — REQUIRES TECHNICAL DESIGN BEFORE SEMANTIC DECISION | **NOT APPLICABLE** for the anchor question; **applies only to the REPLACE formulation if later classified as representational** |

### 26.3 Anchor Readiness

| Anchor | Classification |
|---|---|
| **A** — Financial Basis | `REQUIRES ADDITIONAL GOVERNANCE` |
| **B** — Financial Contribution | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **C** — Creation Event | `REQUIRES ADDITIONAL GOVERNANCE` |
| **D** — Enrollment / Subject | `REQUIRES ADDITIONAL GOVERNANCE` |
| **E** — Period / Offering | `SEMANTICALLY INSUFFICIENTLY DEFINED` |
| **F** — Composite | `REQUIRES ADDITIONAL GOVERNANCE` |

**`DECISION-READY`: 0 of 6.**

### 26.4 The Core Findings

> **1. The corpus establishes an entitlement SCOPE and no entitlement IDENTITY ANCHOR.**
> SD-013 / SD-014 / ADR-046 §15 Inv-2 govern the scope — per subject enrollment. Scoping is **necessary**; it is **not** a statement of identity cardinality. **Two entitlements could both be correctly scoped, and no source forbids it.**

> **2. Two governed identity statements exist — and neither is about the entitlement.**
> `STUDY_DUES_FINANCE_TO_ENROLLMENT_GOVERNANCE_ANALYSIS.md` §11.2 / §15 Q-6 / §16 establishes that **the financial fact** is identified by enrollment (`enrollment_id`). ADR-046 §15 Inv-2 establishes entitlement **scope**. **Neither is transferred by this artifact.**

> **3. Financial accumulation identity ≠ entitlement identity — and C-3 says so itself.**
> *"a financial FACT, **not an entitlement determination**."* The scope limit **is** the gap. **No rule is invented to bridge it.**

> **4. Family 1 §10 E6 is the one governed bridge — and its scope is the qualification predicate.**
> *"Individual payments are NOT independently evaluated — the accumulated total is the input to the qualification predicate."* E6 governs the **sufficiency input**. It does not govern Calculation, and it does not govern identity. E6's own gap column records *"Accumulation timing (GQ-PE-6)"*.

> **5. Identity and quantity are orthogonal, and the divergence has an exact condition.**
> S4 (1000 → 750) diverges by one unit because remainders `125 + 93.75` = **exactly 218.75**. S6 (1000 → consume 2 → 500) coincides because `125 + 62.50` = **187.50 < 218.75**. **The crossing is the event. The corpus does not govern the crossing.**

> **6. A semantic risk is detected and deliberately not resolved.**
> A balance-targeted recalculation computed from the accumulated aggregate can **restore already-consumed entitlement**. No source prohibits it; none authorizes it. **SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE.**

> **7. Entitlement lineage is NOT GOVERNED — and the financial-to-entitlement transfer is refused.**
> The source corpus governs **financial allocation lineage** only.

> **8. Version-aware evaluation is governed; version-aware identity is not.**
> F1-Q5 derives a rigorous evaluation rule from G-DEC-5. **EL-DEC-4** (*"Are existing entitlements affected by price changes?"*) is `[D] OPEN` and directly bears on it.

> **9. Subject change carries a governed tension, and it is the only SEMANTIC RISK cell among the single-component anchors.**
> ADR-046 §15 Inv-6 (RATIFIED) says entitlement **transfers**; SD-035 (CONFIRMED / IMPLEMENTED) says a subject change **is a new enrollment**.

> **10. Identity is logically upstream of UPDATE / NEW / REPLACE.**
> Each formulation's claim presupposes a determinable "existing entitlement". **Without an identity rule, none of the three is falsifiable — each could be asserted about the same state.** None has been evaluated.

> **11. No anchor is decision-ready, and the identity question is not decision-ready.**
> The preparation classification is **B — REQUIRES ADDITIONAL SEMANTIC GOVERNANCE**. The decision can be made, but **its consequences would not be determinable** until the accompanying dimensions of §23.8 are governed.

### 26.5 Closing Statement

> **Entitlement Identity Anchor = NOT DECIDED**
> **GQ-PE-6 = OPEN**
>
> **No identity anchor selected. No UPDATE decision. No NEW decision. No REPLACE decision. No GQ-PE-8 decision. No new governance decision created. No Technical Design authorization. No implementation authorization.**

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**Entitlement Identity Anchor:** **NOT DECIDED**
**GQ-PE-6:** **OPEN**
**Anchors selected:** NONE · **Anchors ranked:** NONE · **Anchors recommended:** NONE
**Lifecycle models selected:** NONE
**Decisions made by this document:** NONE
**Implementation authorized by this document:** NONE
