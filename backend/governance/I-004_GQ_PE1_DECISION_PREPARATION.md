# I-004 GQ-PE-1 — Decision Preparation

**Document Type:** Governance Decision Preparation
**Status:** GOVERNANCE DECISION PREPARATION — PRE-DECISION
**Question Prepared:** GQ-PE-1 — Partial Contribution Entitlement Creation
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** NOT AUTHORIZED
**Created:** 2026-10-03
**Revision:** 1.0
**Prepared by:** Governance Decision Preparation Agent

**This document is a decision preparation artifact.** It prepares the decision space for GQ-PE-1. It does **NOT** make the GQ-PE-1 decision. It does **NOT** select an option. It does **NOT** ratify any business rule. It does **NOT** authorize implementation.

> **GQ-PE-1 STATUS: NOT DECIDED**
> No option in this document is selected. Section 15 is intentionally blank of any decision.

---

## 1. Document Control / Decision Metadata

### 1.1 Metadata

| Field | Value |
|-------|-------|
| Document Type | Governance Decision Preparation |
| Question | GQ-PE-1 — Partial Contribution Entitlement Creation |
| Question Status | **NOT DECIDED** |
| Decision Authority | Project Owner — Operative Architecture Authority |
| Authority Basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Preparation Status | GOVERNANCE DECISION PREPARATION — PRE-DECISION |
| Implementation Authorization | **NOT AUTHORIZED** |
| Governance Decisions Made by This Document | **NONE** |
| Existing Governance Decisions Modified by This Document | **NONE** |
| Source Code / Tests / Migrations Modified | **NONE** |
| Created | 2026-10-03 |
| Revision | 1.0 |

### 1.2 Position of This Document in the GQ-PE Track

| Artifact | Question | Status |
|----------|----------|--------|
| `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` (Rev 1.0) | GQ-PE-1 + GQ-PE-2 (coupled) | PRE-DECISION — partly superseded (see §4.3) |
| `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Rev 1.3) | Family 1 semantic validation | COMPLETED — Classification A |
| `I-004_GQ_PE2_DECISION_RECORD.md` (Rev 1.0) | GQ-PE-2 | **RATIFIED — DECIDED BY PROJECT OWNER (2026-10-03)** |
| **This document** | **GQ-PE-1** | **PRE-DECISION — NOT DECIDED** |

### 1.3 What This Document Is Not

| Boundary | Status |
|----------|--------|
| Records a GQ-PE-1 decision | **NO** — prohibited |
| Selects Option A, B, C, or D | **NO** — prohibited |
| Reopens or revises GQ-PE-2 | **NO** — GQ-PE-2 is RATIFIED and immutable for this preparation |
| Reopens or revises SD-026-D, PC-DEC-1..4, PP-DEC-1..3, G-DEC-1..5, Decision 0, ADR-046, ADR-047 | **NO** |
| Authorizes implementation | **NO** |
| Modifies any source artifact | **NO** — this preparation is additive only |
| Silently resolves a source inconsistency | **NO** — see §4.3 |

---

## 2. Question Statement

### 2.1 The Question

> **GQ-PE-1 — PARTIAL CONTRIBUTION ENTITLEMENT CREATION**
>
> **Does the business permit a qualifying partial financial contribution to create Lesson Entitlement?**

### 2.2 Question Restated — Terms Used

The question is stated in the ratified terminology of `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Rev 1.3):

> **Under the applicable Enrollment entitlement policy, may a Financial Contribution that is less than the full Financial Basis Amount — but that satisfies the governing qualification condition — result in Entitlement Creation?**

Expanded:

| Element | Meaning in This Question |
|---------|--------------------------|
| *"qualifying"* | Satisfying whatever independently governed qualification condition the Project Owner establishes. **This preparation does NOT define that condition** — see §12. |
| *"partial financial contribution"* | A Financial Contribution whose amount is **less than** the applicable Financial Basis Amount. It is a **financial fact** (PP-DEC-1 / PP-DEC-3). It is not, in itself, an entitlement. |
| *"create Lesson Entitlement"* | The **Entitlement Creation** transition (ADR-046; Enrollment-owned). This is **not** the same as Usability. |
| *"Lesson Entitlement"* | The Enrollment-owned aggregate (ADR-046 §12, §19). |

### 2.3 Question Boundary — What It Does Not Ask

GQ-PE-1 does **not** ask:

| Not Asked Here | Separate Governance |
|----------------|---------------------|
| What the qualification condition **is** | GQ-PE-2 (predicate now RATIFIED as Family 1) |
| How many units a contribution produces | PC-DEC-3 (RATIFIED) + Calculation |
| Whether created entitlements are **usable** | GQ-PE-5 / Enrollment lifecycle policy (OPEN) |
| What happens when entitlements exist but the full basis is not paid | SP-DEC-6 (OPEN) |
| What happens when sufficiency holds but the calculation produces zero units | SP-DEC-7 (OPEN) |
| How the Financial Basis version is identified | Technical Design (not governance) |

### 2.4 Provenance Note on Question Wording

GQ-PE-1 has previously been stated as: *"Should a qualifying partial financial contribution create **usable** Lesson Entitlement?"* (`I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` Rev 1.1, §10; repeated in `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §2 and §7.2).

That formulation carries pre-Rev-1.3 wording. `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3 established that **Entitlement Creation is a distinct concept from Usability**, and required that wording making Entitlement Creation equal to Usability be removed.

**Action taken:** this preparation restates the question **without** the collapse — *"create Lesson Entitlement"*, not *"create usable Lesson Entitlement."* The prior wording is **preserved, not overwritten** — see §4.3 item P-4.

---

## 3. Current Ratified Baseline

This section records the governance state that GQ-PE-1 must be decided **within**. Nothing listed here is reopened, reinterpreted, or modified by this preparation.

### 3.1 Ratified / Decided Decisions

| Decision | Value | Status | Source |
|----------|-------|--------|--------|
| Decision 0 | **PATH B** | SELECTED (2026-09-20) | `I-004_DECISION_0.md` |
| ADR-046 | Enrollment owns LessonEntitlement and its lifecycle | **RATIFIED** (2026-09-14) | `governance/ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` |
| ADR-047 SD-026-A | **A1 — APPROVED** — Group config input; Enrollment owns/applies the rule | **RATIFIED** (2026-09-14) | `governance/ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` |
| ADR-047 SD-026-B | **B1 — APPROVED** — no universal price → session formula | **RATIFIED** | ADR-047 §4.2 |
| ADR-047 SD-026-C | **C1 — APPROVED** — payment confirms the financial basis; it does not derive session count | **RATIFIED** | ADR-047 §4.3 |
| ADR-047 SD-026-D | **D1 — APPROVED DEFERMENT** — deferred sub-cases acknowledged | **RATIFIED** | ADR-047 §4.4 |
| SD-026-D-1 | **C — ACCUMULATED CONTRIBUTION** | DECIDED | `I-004_SD026-D_DECISION_RECORD.md` |
| SD-026-D-2 | **D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION** | DECIDED | `I-004_SD026-D_DECISION_RECORD.md` |
| SD-026-D-3 | **D — ALLOCATION-DRIVEN** | DECIDED | `I-004_SD026-D_DECISION_RECORD.md` |
| SD-026-D-4 | **B — DISQUALIFYING CONDITION ONLY** | DECIDED | `I-004_SD026-D_DECISION_RECORD.md` |
| MP-1 | **B — CUMULATIVE CONTRIBUTION** | DECIDED | `I-004_SD026-D_DECISION_RECORD.md` |
| PC-DEC-1 | **C — PROPORTIONAL CALCULATION CONFIGURABLE PER INSTITUTION** | RATIFIED | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §96 |
| PC-DEC-2 | **B** (compatible with SD-026-C) | RATIFIED | ibid. |
| PC-DEC-3 | **FLOOR-WITH-MONETARY-REMAINDER** | RATIFIED | ibid. |
| PC-DEC-4 | **D — NO MINIMUM PAYMENT THRESHOLD** | RATIFIED | ibid. |
| PP-DEC-1 | **MODEL-C** — financial fact | RATIFIED | ibid. |
| PP-DEC-2 | **C — GOVERNED SUFFICIENCY PREDICATE** (owned by Enrollment) | RATIFIED | ibid. |
| PP-DEC-3 | **C — GOVERNED FINANCIAL CONTRIBUTION FACT** | RATIFIED | ibid. |
| G-DEC-1 | **C — Unit Type configurable per Group** | RATIFIED | ibid. |
| G-DEC-2 | **B — Unit Quantity configurable per Group** | RATIFIED | ibid. |
| G-DEC-3 | **A — Financial Basis is a governed concept** | RATIFIED | ibid. |
| G-DEC-4 | **B — Group owns Amount + Unit Type + Unit Quantity** | RATIFIED | ibid. |
| G-DEC-5 | **A — Effective-dated + Versioned** | RATIFIED | ibid. |
| SD-028 | Outstanding does not block attendance **recording** | CONFIRMED | `STUDY_DUES_BUSINESS_TRUTH.md` |
| **GQ-PE-2** | **FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** | **RATIFIED — DECIDED BY PROJECT OWNER (2026-10-03)** | `I-004_GQ_PE2_DECISION_RECORD.md` |
| **GQ-PE-1** | **—** | **NOT DECIDED** | — |

### 3.2 The Ratified GQ-PE-2 Predicate (Reproduced for Reference Only)

Per `I-004_GQ_PE2_DECISION_RECORD.md` §3, the adopted predicate is:

```
Financial Contribution >= Unit Value
        AND
no disqualifying fact (CANCELLED)
        →
SUFFICIENT

where
Unit Value = Financial Basis Amount / Unit Quantity
```

**Scope of that predicate (per GQ-PE-2 Decision Record §12):** it resolves the **sufficiency condition** question. It does **not** close all standard paid entitlement creation governance. **GQ-PE-1 remains NOT DECIDED**, and *"No inference may be drawn from the adoption of Family 1 to the resolution of GQ-PE-1."*

This preparation honors that boundary. §6 analyzes the **relationship** between the two questions. It does not derive GQ-PE-1 from GQ-PE-2.

### 3.3 The SD-026-D-2 Text (RATIFIED — Governing Invariant)

> "Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, **independently of the Sufficiency Predicate**. The resulting entitlement quantity **does not by itself establish sufficiency or usability**."

### 3.4 Integration Contract §5.2.4 (Board-Decision Language — Status Caveat Recorded)

§5.2.4 is the recommended governance position in `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md`. Its own §23 Approval Record reads **BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL**. **Its status is recorded here, not silently upgraded.** See §4.3 item P-5.

Verbatim §5.2.4, first paragraph block:

> Finance provides the authoritative financial facts required for Enrollment to evaluate whether the governed entitlement-creation condition is satisfied.
>
> The relevant financial facts include payment existence, the association to the applicable enrollment, and the applicable invoice financial state.
>
> These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition.
>
> The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone.

And, from §19 Contract 1 item 5:

> This financial fact is a necessary input, not an automatic trigger. Enrollment must apply the ratified ADR-047 entitlement-creation rule using Group session-configuration input.

### 3.5 Integration Contract §16 #3 — Status After GQ-PE-2

| Field | Value |
|-------|-------|
| Item | Exact sufficiency condition for standard paid entitlement creation |
| Prior status | OPEN / NOT DECIDED |
| Status after GQ-PE-2 | **RESOLVED BY GQ-PE-2** (predicate adopted) |
| GQ-PE-1 relationship | **GQ-PE-1 remains NOT DECIDED and is not resolved by that status change.** |

---

## 4. Why GQ-PE-1 Remains Open

### 4.1 The Structural Reason

Every ratified artifact that touches entitlement creation **defers** the partial-contribution question:

| Source | Verbatim |
|--------|----------|
| ADR-047 §7.1 (Business Rules — NOT Decided) | `ND-1 — Partial payment → entitlement behavior — OPEN — deferred to V1.1 governance gate` |
| ADR-047 §7.1 | `ND-9 — Minimum payment threshold for entitlement — OPEN — requires future governance decision` |
| ADR-047 §12 (Deferred Governance) | `Partial payment → entitlement — OPEN — DEFER to V1.1 governance gate` |
| ADR-047 §8.2 (Constraints) | `Partial payment requires governance — OPEN — future gate` |
| ADR-047 SD-026-D proposal §6.7 (Scoping Statement) | `This decision is deliberately scoped to standard full-payment entitlement creation.` … `Partial payment → entitlement — NOT DECIDED — No MAS evidence; requires separate governance` |
| Integration Contract §5.2.3 | `What is the exact sufficiency condition for partial payment? — DEFERRED (SD-026-D) — Requires future governance` |
| ADR-046 §13 | `The exact authoritative financial fact that permits entitlement creation is a downstream decision.` |
| ADR-046 §16 | `Exact fee → entitlement formula — OPEN — Depends on SD-026` |

**Conclusion:** no ratified artifact permits **or** prohibits partial-contribution entitlement creation. The question is genuinely open by explicit deferment, not by omission.

### 4.2 Why GQ-PE-2 Did Not Close It

GQ-PE-2 answered *what makes a contribution sufficient*. GQ-PE-1 asks *whether the sufficiency result is what authorizes Entitlement Creation, and if so for what quantity*.

The two are separable because the concept chain contains a distinct step:

```
Financial Contribution
        │
        ├──► Calculation  ──────────►  Calculated Entitlement Quantity
        │
        └──► Sufficiency Predicate ─►  Sufficiency
                                            │
                                            ▼
                                   Entitlement Creation  ◄── governed by applicable Enrollment policy
                                            │
                                            ▼
                                        Usability
```

A sufficiency result feeding an **Entitlement Creation governed by applicable Enrollment policy** means the policy layer is still a governance question. GQ-PE-2 defined the predicate. GQ-PE-1 defines whether and how that predicate result converts into created entitlement.

### 4.3 Source Provenance Register — Inconsistencies Identified and Preserved

**Instruction honored:** *If any source is inconsistent, do not silently overwrite it. Identify the inconsistency and preserve provenance.*

The following inconsistencies were identified across the source corpus. **None has been corrected in its source file.** Each is recorded here with its location, its current wording, the ratified wording that supersedes it, and its disposition.

| ID | Location | Inconsistency | Superseded By | Disposition |
|----|----------|---------------|---------------|-------------|
| **P-1** | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §9.4 | Presents a **sequential** semantic structure: *"Calculation (where institutionally enabled per PC-DEC-1): Applied AFTER Sufficiency = TRUE"*, Step 4b *"If TRUE → SUFFICIENT → proceed to Calculation"*, Step 5 Calculation, Step 6 Entitlement Creation. This makes Calculation depend on Sufficiency. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.1+ **parallel model** (Calculation and Sufficiency are independent branches evaluating the same contribution). | **PRESERVED.** §9.4 is explicitly labelled *"CANDIDATE SEMANTIC HYPOTHESIS — NOT SELECTED, NOT GOVERNED"* and therefore carries no governance weight. **This preparation uses the parallel model only.** No edit made to the source. |
| **P-2** | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §9.4 Step 7 | *"Outstanding = Basis Amount - Contribution (financial fact)"* — states a formula for Outstanding. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.2 Correction 2: Family 1 does **not** define Finance's outstanding-balance semantics; *"Basis Amount − Contribution"* is illustrative only. | **PRESERVED as hypothesis.** This preparation does not assert any Outstanding formula. Outstanding remains Finance-governed. No edit made to the source. |
| **P-3** | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §7.2 Option A implications table (PC-DEC-4 row) | *"PC-DEC-4 (RATIFIED) — PRESERVED — no minimum payment threshold **at the Calculation level**; GQ-PE-2 may introduce a threshold at the **Sufficiency level** (this is semantically distinct)"*. This is the **pre-cleanup** PC-DEC-4 reading, which treats PC-DEC-4 as a Calculation-level-only rule. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.1 §12.2: PC-DEC-4 means EduNova imposes **no universal minimum-payment acceptance rule**; Family 1 is an **entitlement-qualification** condition, not a payment-acceptance rule. | **PRESERVED, flagged, restated in §5.3.** No edit made to the source. |
| **P-4** | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` Rev 1.1 §10 (GQ-PE-1 heading); `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §2, §7.2, §9.4 Step 6, §13/§14 tables | Uses *"usable Lesson Entitlement"* / *"N units created as usable entitlement"* / *"4 USABLE lessons"* / *"8 usable lessons"* / `D7 Entitlement \| Family 1-4: 1 usable lesson` — collapsing Entitlement Creation into Usability. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3: **Entitlement Creation is NOT Usability**; the sequence is Sufficiency → Entitlement Creation → Usability; created entitlements are described as *"N lesson entitlements created."* | **PRESERVED, flagged, restated in §2.4 and §5.2.** The GQ-PE-1 question is restated without the collapse. No edit made to the source. |
| **P-5** | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` §3.1 + §16 #1 versus `governance/STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md` §14/§19 and `ADR-047` §11 | **Gate 1 status conflict.** Proposal §16 #1 reads *"ALREADY RATIFIED (Gate 1)"*. Analysis §14 reads *"Gate 1 … PENDING — Must be formally approved before Integration Contract Governance proceeds"*; ADR-047 §11 agrees: *"Gate 1 remains a separate governance decision and must be formally approved before the Integration Contract Governance gate proceeds."* | Unresolved. No artifact supersedes either reading. | **PRESERVED, flagged.** This preparation therefore cites §5.2.4 as **Board-decision language**, never as ratified governance (§3.4). No edit made to any source. |
| **P-6** | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §11 (Dependency Map), §13.2, §14.1, §14.3 | Assumes **GQ-PE-2 depends on GQ-PE-1 = YES** (GQ-PE-2 listed as conditional on GQ-PE-1). | **Decision-ordering change, not an error of reasoning.** The Project Owner decided **GQ-PE-2 first** (2026-10-03). GQ-PE-1 is now prepared **after** GQ-PE-2. | **PRESERVED as historical ordering.** Recorded here as a sequencing change. No edit made to the source. |
| **P-7** | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` §226 | PP-DEC-2 row reads *"Enrollment governed sufficiency predicate determines usability"*. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3: Sufficiency **does not** determine Usability; they are distinct. | **PRESERVED, flagged.** This preparation does not use the *"determines usability"* reading. No edit made to the source. |
| **P-8** | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §6 (Path X / Path Y), §7.3 header *"Business intent served? YES / NO / TBD"*, §14.1 *"Business intent served?"* | Uses *"served"* for business intent, and *"Path X"* is drawn as a sequential chain. | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.2 Correction 3: *"served"* → *"representable"*. | **PRESERVED, flagged.** This preparation uses *"representable"* (§7.6). No edit made to the source. |

**Consolidated statement:** this preparation treats `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` **Rev 1.3** as the authoritative semantic reference where it and an earlier artifact differ. Earlier artifacts are **cited as provenance**, never as the governing semantics. **No source file was modified to achieve this consistency.**

### 4.4 Why This Matters for GQ-PE-1

Each inconsistency above touches a concept that Option analysis depends on:

- **P-1** determines whether Calculation may be positioned after Sufficiency (it may not).
- **P-3** determines whether a qualification threshold is a permitted governance instrument (it is — as an entitlement-qualification condition).
- **P-4** determines whether *"creates entitlement"* implies *"usable"* (it does not).
- **P-6** determines whether GQ-PE-2 is available as an input to GQ-PE-1 (it is, as ratified baseline).

Deciding GQ-PE-1 against the uncorrected readings would produce a decision that contradicts the ratified GQ-PE-2 record and Rev 1.3.

---

## 5. Semantic Separation

### 5.1 The Governing Invariant

```
Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability
```

with the concept sequence:

```
Sufficiency → Entitlement Creation → Usability
```

Sources: SD-026-D-2 (RATIFIED); PP-DEC-2 (RATIFIED); Integration Contract §5.2.4 (Board-decision language); `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3 §3.6, §4.3.

**This invariant is not modified, weakened, or reinterpreted by this preparation.** Any GQ-PE-1 outcome must preserve it.

### 5.2 The Four Distinctions GQ-PE-1 Must Not Collapse

| # | Distinction | Why a GQ-PE-1 Outcome Must Preserve It |
|---|-------------|----------------------------------------|
| **D-α** | A **Financial Contribution** is a financial fact; it is **not** an entitlement. | PP-DEC-1 / PP-DEC-3. A partial contribution is a financial fact before it is anything else. |
| **D-β** | The **Sufficiency Predicate** and **Calculation** are **independent evaluations** of the same Financial Contribution. | SD-026-D-2. Calculation may be evaluated independently of Sufficiency; Sufficiency must not alter the calculation result. |
| **D-γ** | **Entitlement Creation** is **not** **Usability**. | Rev 1.3. *"N lesson entitlements created"* ≠ *"usable."* Usability is a downstream concept Family 1 does not govern. |
| **D-δ** | **Monetary Remainder** is **not** **Outstanding**. | Rev 1.2 Correction 2 / §11.1. The Monetary Remainder is a Calculation output (PC-DEC-3); Outstanding is a Finance-governed financial state whose semantics Family 1 does not define. |

### 5.3 PC-DEC-4 as Now Read (Post-Cleanup)

Per `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.1 §12.2 and the P-3 provenance entry:

> PC-DEC-4 means that EduNova does **not** impose a universal minimum-payment **acceptance** rule that rejects or invalidates a financial contribution merely because the amount is below a threshold. Family 1 does **not** impose a minimum-payment acceptance rule; it defines an **entitlement-qualification** condition. A contribution below Unit Value may remain a **valid financial contribution** while failing the Sufficiency Predicate.

**Consequence for GQ-PE-1:** a qualification threshold is a permissible governance instrument because it is an entitlement-qualification condition, not a payment-acceptance rule. **No universal minimum-payment acceptance rule is created by any option in §8.**

### 5.4 Independence Statements Preserved

1. Calculation may be evaluated **independently** of Sufficiency.
2. Sufficiency may evaluate the **same governed financial contribution** independently of the Calculation output.
3. The Calculation result **MUST NOT** establish Sufficiency.
4. Sufficiency **MUST NOT** alter the mathematical calculation result.
5. **Entitlement Creation** remains governed by the **applicable Enrollment policy**.

### 5.5 Terminology Contract

**Permitted and required in this document:**

| Term | Status |
|------|--------|
| Financial Contribution | Required |
| Financial Basis | Required |
| Applicable Financial Basis Version | Required |
| Unit Value | Required |
| Sufficiency Predicate | Required |
| Calculation | Required |
| Calculated Entitlement Quantity | Required |
| Entitlement Creation | Required |
| Usability | Required |
| Outstanding | Required |
| Monetary Remainder | Required |

**Prohibited constructions (described, not reproduced as literal strings):**

| # | Prohibited Construction | Preserved Semantics Instead |
|---|-------------------------|-----------------------------|
| PC-1 | Treating the `Invoice` aggregate as Finance's current authoritative aggregate for the standard paid path | Finance supplies authoritative financial facts; §5.2.4 is Board-decision language, not a ratified Finance aggregate definition (P-5). |
| PC-2 | Treating the `FinancialContract` aggregate as Finance's current authoritative aggregate | Same as PC-1. |
| PC-3 | Inferring automatic Entitlement Creation from a payment amount | *"This financial fact is a necessary input, not an automatic trigger"* (Integration Contract §19 item 5). |
| PC-4 | Inferring an automatic session count from a payment amount | SD-026-B (B1) / SD-026-C (C1) — payment confirms the financial basis, it does not derive session count. |
| PC-5 | Equating the Sufficiency determination with the Usability determination | Rev 1.3 — distinct concepts; sequence is Sufficiency → Entitlement Creation → Usability. |
| PC-6 | Equating the Sufficiency determination with Entitlement Creation | Rev 1.3 — Entitlement Creation is governed by the applicable Enrollment policy. |
| PC-7 | Treating the Calculation result as establishing Sufficiency | SD-026-D-2 — prohibited. |

**Verification:** §17.3 confirms none of PC-1…PC-7 appears as an asserted construction anywhere in this document.

---

## 6. Relationship to GQ-PE-2

### 6.1 What GQ-PE-2 Settled — and What It Did Not

| Settled by GQ-PE-2 | Not Settled by GQ-PE-2 |
|--------------------|------------------------|
| The **Sufficiency Predicate** for Lesson Entitlement qualification (`Contribution >= Unit Value` AND no disqualifying fact) | Whether **Sufficiency converts into Entitlement Creation**, and by what policy |
| The **Unit Value** derivation (`Financial Basis Amount / Unit Quantity`) | The **quantity** of entitlement created from a qualifying partial contribution |
| The **disqualifying fact** role (CANCELLED only) | Whether a **second** threshold governs full-basis / outstanding-clearing states |
| The Integration Contract §16 #3 sufficiency-condition item | The Integration Contract §16 #3 **entitlement-creation** dimension |

### 6.2 The Boundary (Per GQ-PE-2 Decision Record §12)

> **"GQ-PE-1 remains NOT DECIDED."**
> **"No inference may be drawn from the adoption of Family 1 to the resolution of GQ-PE-1."**

**This preparation obeys those statements.** §6.3 identifies a *relationship requiring Project Owner attention*; it does **not** derive an answer.

### 6.3 The Interaction That Must Be Recorded — Without Deciding It

**Observation (governance relationship, not a GQ-PE-1 decision):**

The ratified Family 1 predicate is a **floor**, not a completeness test:

| Scenario | Financial Contribution | Unit Value | Family 1 Sufficiency |
|----------|-----------------------|------------|----------------------|
| Full contribution | 1750 DA | 218.75 DA | **SUFFICIENT** |
| Qualifying partial contribution | 1000 DA | 218.75 DA | **SUFFICIENT** |
| Sub-threshold contribution | 100 DA | 218.75 DA | NOT SUFFICIENT |

Therefore the **full-basis / completeness state is no longer co-extensive with Sufficiency.** Family 1 returns SUFFICIENT for contributions that are *less than* the full Financial Basis Amount.

**Consequence to record:** the earlier Option B formulation (*"Sufficiency = Financial Contribution >= Financial Basis Amount"*, i.e. Model A / FULL-BASIS-SATISFIED) is **not expressible as the sole Sufficiency Predicate** following GQ-PE-2. Option B remains available as a **governance outcome**, but only if restated as an **Entitlement Creation policy distinct from the Sufficiency Predicate** — see §10.2.

**This is a consequence of the ratified baseline.** It is **not** a statement that GQ-PE-1 = YES, and **not** a statement that GQ-PE-1 = NO.

### 6.4 The GQ-PE-3 Interface

GQ-PE-3 (*"Is the sufficiency condition for partial entitlement the SAME as or DIFFERENT from full-basis sufficiency?"*) becomes the natural companion question to any GQ-PE-1 outcome. **GQ-PE-3 is not decided here.**

---

## 7. Business Intent

### 7.1 The Stated Business Intent

| ID | Business Statement | Classification |
|----|--------------------|----------------|
| BI-1 | Normal study fee is 1750 DA per subject | Project Owner Intent — MAS-specific example |
| BI-2 | Normal entitlement is 8 lessons per subject | Project Owner Intent — MAS-specific example |
| BI-3 | Unit Value = 1750 DA / 8 lessons = **218.75 DA per lesson** | Derived semantic figure |
| BI-4 | A 1000 DA contribution → **4 complete units** + **125 DA remainder** | Derived semantic scenario |
| BI-5 | The 4 units from a partial contribution should result in Lesson Entitlement | **NOT GOVERNED** — this is GQ-PE-1 |

### 7.2 Provenance and Classification

All figures above are classified **`[C] MAS-specific business example`** per ADR-047 and `STUDY_DUES_BUSINESS_TRUTH.md` (SD-001, SD-002). ADR-047 §4.2 (B1) states verbatim:

> The historical 1750 DA = 8 lessons relationship is **NOT** a universal governed formula.

INV-19 (`I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §3) records the same: *"1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula."*

### 7.3 The Arithmetic (Semantic Illustration Only)

```
Financial Basis Amount    = 1750 DA        (illustrative — MAS-specific)
Unit Quantity             = 8 lessons      (illustrative — MAS-specific)
Unit Value                = 1750 / 8 = 218.75 DA per lesson

Financial Contribution    = 1000 DA
Calculation               = floor(1000 / 218.75) = floor(4.571...) = 4 complete units
Monetary Remainder        = 1000 − (4 × 218.75) = 1000 − 875 = 125 DA
```

**These values are illustrative.** They are **NOT** universal EduNova values, **NOT** a governed formula, and **NOT** ratified policy. Per G-DEC-1/G-DEC-2/G-DEC-4, Unit Type and Unit Quantity are governed per Group.

### 7.4 What the Business Intent Does Not Establish

| Not Established by Business Intent | Why |
|------------------------------------|-----|
| That partial contribution **does** create entitlement | Requires GQ-PE-1 |
| That created entitlements are **usable** | Separate downstream determination (Rev 1.3) |
| That 4 units is the entitlement **quantity** | Requires the applicable Enrollment policy |
| That the 125 DA remainder **is** Outstanding | Outstanding is Finance-governed (Rev 1.2 Correction 2) |
| A universal 1750/8 rule | ADR-047 B1 — no universal formula |

### 7.5 Status Declaration

> **This business intent is classified as Project Owner Intent — not as a governed rule.**
> It informs the decision space. It does not decide it.
> **It must not be silently converted into ratified policy.**

### 7.6 Representability (Not "Service")

Using the Rev 1.2 Correction 3 wording — *representable*, not *served*:

| Option | Business Intent Representable? |
|--------|-------------------------------|
| Option A | ✅ Representable — **if** adopted and **if** the applicable Enrollment policy permits it |
| Option B | ❌ Not representable for BI-4/BI-5 under the FULL-BASIS formulation |
| Option C | ◐ Representable only if the governed policy enables it |
| Option D | — Deferred; representability unchanged until a further decision |

---

## 8. Decision Options

**Four options are presented. None is selected. Each is classified in §10.**

### 8.1 Option A — Partial Contribution Creates Entitlement

> **Statement:** A qualifying partial Financial Contribution **creates** Lesson Entitlement, in a quantity determined by the applicable Enrollment policy, without requiring the full Financial Basis Amount to be satisfied.

| Aspect | Content |
|--------|---------|
| Selection | **NOT SELECTED** |
| Semantic character | Entitlement Creation is decoupled from full-basis completeness; it is governed by an independently governed qualification condition |
| Required preservation | Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability (all four distinctions) |
| Governed quantity source | Applicable Enrollment policy; Calculation supplies the Calculated Entitlement Quantity where the institution enables proportional calculation (PC-DEC-1) |
| Sub-threshold contributions | Still NOT SUFFICIENT under Family 1 — not created |
| Business intent BI-4/BI-5 | Representable |
| Prior-art equivalence | Corresponds to *"Option A: YES — Partial Contribution Creates Entitlement"* in `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §7.2 (with the P-3/P-4 restatements applied) |

### 8.2 Option B — Partial Contribution Does Not Create Entitlement

> **Statement:** Only satisfaction of the full Financial Basis Amount permits Entitlement Creation. A qualifying partial contribution does not create entitlement, regardless of the Sufficiency Predicate's result.

| Aspect | Content |
|--------|---------|
| Selection | **NOT SELECTED** |
| Semantic character | Entitlement Creation requires full-basis completeness |
| **Unresolved requirement** | **If this option is considered, an independent condition distinguishing it from the ratified Family 1 Sufficiency Predicate is required. That condition is NOT defined, and this preparation DOES NOT invent it.** |
| Why a condition is required | Under ratified Family 1, a qualifying partial contribution returns SUFFICIENT. Option B therefore needs a *separate* Entitlement Creation condition, or an explicit statement that the Sufficiency result does not drive Entitlement Creation in this case. Both are governance questions. |
| Business intent BI-4/BI-5 | Not representable |
| Prior-art equivalence | Corresponds to *"Option B: NO — Full Basis Only"* in `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §7.2, whose predicate formulation is affected by P-1 and GQ-PE-2 (see §6.3) |

**Explicit non-invention statement:** this preparation identifies that an independent condition *would be required*, and stops there. It does not name it, propose it, or imply its content.

### 8.3 Option C — Governed Partial-Entitlement Policy

> **Statement:** EduNova adopts a **governed policy** under which partial-contribution Entitlement Creation is permitted, prohibited, or conditionally enabled according to institutionally governed configuration.

| Aspect | Content |
|--------|---------|
| Selection | **NOT SELECTED** |
| Semantic character | The outcome of a qualifying partial contribution is a function of a **governed policy**, not a fixed rule |
| Additional governance required | At minimum: (1) what the policy selects between; (2) the default; (3) who configures; (4) the relationship to the ratified Sufficiency Predicate; (5) interaction with PC-DEC-1 institutional proportionality |
| **Constraint honored** | *Do not create a new configuration concept unless governance explicitly requires it.* This preparation does **NOT** define a new configuration concept. It records that Option C would require one, and **does not name or create it**. |
| Business intent BI-4/BI-5 | Representable only where the governed configuration enables it |
| Prior-art equivalence | Closest to *"Model C — HYBRID / GOVERNED-POLICY"*, classified **NOT DECISION-READY** in `I-004_SP_DECISION_1_PREPARATION.md` §4.3. **Note:** the earlier §7.2 in `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` used the label *"Option C: NEW GOVERNANCE SEMANTICS"* for a **different** concept (an open governance track) — see the term-mapping note in §8.5. |

### 8.4 Option D — Separate Governance Track

> **Statement:** GQ-PE-1 is not resolved now. A separate, explicitly authorized governance track is opened to define the partial-contribution entitlement semantics.

| Aspect | Content |
|--------|---------|
| Selection | **NOT SELECTED** |
| Semantic character | **Deferral with an explicit owner and gate.** This is a valid governance outcome and is not a failure state. |
| Effect on the question | Does not resolve GQ-PE-1; preserves it as OPEN under a named track |
| Statutory basis | Precedent: ADR-047 SD-026-D (D1 — APPROVED DEFERMENT); `I-004_SP_DECISION_1_PREPARATION.md` §5 *"Option B — OPEN A NEW SUFFICIENCY GOVERNANCE TRACK"* |
| Required if selected | A named owning authority, an entry condition, a required artifact set, and a stop condition |
| Business intent BI-4/BI-5 | Deferred; representability unchanged |

### 8.5 Term-Mapping Note (Terminology Provenance)

The option labels **A/B/C/D** used in this document are **defined in §8.1–§8.4 of this document**. They are **not identical** to labels used in earlier artifacts.

| This Document | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §7.2 | `I-004_SP_DECISION_1_PREPARATION.md` §5 | `I-004_PARTIAL_..._GOVERNANCE.md` §10 |
|---------------|------------------------------------------------|------------------------------------------|----------------------------------------|
| Option A | Option A — YES | — | GQ-PE-1 = YES |
| Option B | Option B — NO (Full Basis Only) | Option A — FULL-BASIS-SATISFIED | Model A |
| Option C | Model C (not an option there) | Model C — NOT DECISION-READY | Model C |
| Option D | Option C — NEW GOVERNANCE SEMANTICS | Option B — NEW SUFFICIENCY GOVERNANCE TRACK | — |

**Recorded because** the earlier label *"Option C"* denotes deferral while this document's *"Option C"* denotes a governed policy. **This mapping is provenance, not a correction.** No source was edited.

---

## 9. Scenario Matrix

### 9.1 Scenario Set S1–S7 and Provenance

The seven scenarios below are the **core scenario set**, corresponding to S-1 through S-7 of `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` Rev 1.1 §9.1. The extended set (S-8 … S-17) is **preserved in that source** and cross-referenced in §9.4; it is not reproduced here because it does not bear on GQ-PE-1 differently from S1–S7.

**Illustrative basis (all rows):** Financial Basis Amount = 1750 DA; Unit Quantity = 8; **Unit Value = 218.75 DA**. MAS-specific illustration only.

### 9.2 Scenario Matrix Across the Seven Dimensions

Dimensions: **FC** = Financial Contribution · **F1S** = Family 1 Sufficiency · **CALC** = Calculation · **CQ** = Calculated Entitlement Quantity · **EC** = Entitlement Creation · **USAB** = Usability · **MR** = Monetary Remainder

| # | Scenario | FC | F1S (Family 1) | CALC | CQ | EC | USAB | MR |
|---|----------|----|----------------|------|----|----|------|----|
| **S1** | Full contribution, proportional calculation disabled | 1750 DA | **SUFFICIENT** (1750 ≥ 218.75) | Not performed | 8 (from Group session-configuration input, SD-026-A) | Full-basis path — governed by applicable Enrollment policy | Downstream — not governed by this question | 0 DA |
| **S2** | Full contribution, proportional calculation enabled | 1750 DA | **SUFFICIENT** | floor(1750 / 218.75) = 8 | 8 | Full-basis path | Downstream | 0 DA |
| **S3** | **Qualifying partial contribution, proportional calculation enabled** | **1000 DA** | **SUFFICIENT** (1000 ≥ 218.75) | floor(1000 / 218.75) = 4 | **4** | **UNRESOLVED — this is GQ-PE-1** | Downstream | **125 DA** |
| **S4** | Partial contribution, proportional calculation disabled | 1000 DA | SUFFICIENT (1000 ≥ 218.75) | Not performed | Not derivable from Calculation | **UNRESOLVED — this is GQ-PE-1** | Downstream | Not a Calculation output |
| **S5** | Minimum qualifying contribution, proportional calculation enabled | 219 DA | **SUFFICIENT** (219 ≥ 218.75) | floor(219 / 218.75) = 1 | **1** | **UNRESOLVED — this is GQ-PE-1** | Downstream | 0.25 DA |
| **S6** | **Sub-threshold contribution** | 100 DA | **NOT SUFFICIENT** (100 < 218.75) | floor(100 / 218.75) = 0 | 0 | **NOT AUTHORIZED** by the ratified predicate | n/a | 100 DA residual — **sub-threshold treatment remains OPEN** |
| **S7** | Overpayment | 2000 DA | SUFFICIENT | floor(2000 / 218.75) = 9 → capped/derived per applicable policy | 8 (per applicable policy) | Full-basis path + overpayment handling (OPEN) | Downstream | 250 DA overpayment — **treatment OPEN** |

### 9.3 Observations From the Matrix

| # | Observation |
|---|-------------|
| O-1 | **Family 1 decouples Sufficiency from completeness.** S3, S4, S5 return SUFFICIENT while the Financial Basis Amount is not fully satisfied. This is the ratified predicate's design. |
| O-2 | **Calculation and Sufficiency are independent in every row.** S4 shows SUFFICIENT with no Calculation performed — a state only representable under the parallel model (P-1). |
| O-3 | **S6 is the boundary the ratified predicate draws.** A sub-threshold contribution fails Sufficiency; its treatment as a financial fact, and the ownership of the residual, remain OPEN. |
| O-4 | **S7 is not a GQ-PE-1 scenario** — the full basis is satisfied. Overpayment handling is separately OPEN. |
| O-5 | **Entitlement Creation is UNRESOLVED in exactly S3, S4, S5** — precisely, qualifying partial contributions. That is the whole scope of GQ-PE-1. |
| O-6 | **Usability is downstream in every row.** No row's Usability column is determined by Sufficiency, Calculation, or Entitlement Creation. No option in §8 may claim to settle Usability. |
| O-7 | **Monetary Remainder ≠ Outstanding.** S3's 125 DA is a Calculation output; S6's 100 DA residual is a sub-threshold contribution. Neither column is an Outstanding determination. |

### 9.4 Extended Scenarios — Referenced, Not Reproduced

| Scenario | Bearing on GQ-PE-1 |
|----------|--------------------|
| S-8 — CANCELLED state | Disqualifying condition (D-4). Not a GQ-PE-1 scenario; confirms no option may override D-4. |
| S-9 — Zero contribution | Not a partial contribution; no Entitlement Creation question. |
| S-10 — Accumulated partial contributions (500 + 500 DA) | **Materially a GQ-PE-1 scenario** — MP-1 (cumulative contribution) yields 1000 DA. Row behaves as S3. |
| S-11 — Partial, then completion | Post-creation behaviour; depends on GQ-PE-1 **and** GQ-PE-6. |
| S-12 / S-15 — Cross-subject / cross-student allocation | D-3 allocation determines the Financial Contribution; GQ-PE-1 then applies per contribution. |
| S-13 / S-14 — Attendance interaction (Path A) | Entitlement-backed attendance; depends on Usability policy (GQ-PE-5), not on GQ-PE-1 alone. |
| S-13b — Entitlement-absent attendance (Path B) | AD-3 (attendance authorization) and AD-4 (financial consequence) are **NOT GOVERNED**. Out of scope. |
| S-16 — Carry-over interaction | Depends on GQ-PE-1 **and** SD-022. |
| S-17 — Proportional calculation yields 0 units from a sub-threshold contribution | Duplicate of S6 semantically; sub-threshold treatment OPEN. |

---

## 10. Option-by-Option Semantic Analysis

Each option is classified on four axes. **Classification is not selection.**

Classification vocabulary (as instructed):

| Label | Meaning |
|-------|---------|
| **SEMANTICALLY COHERENT** | Compatible with all ratified decisions and with the four distinctions in §5.2 |
| **SEMANTICALLY CONFLICTED** | Requires collapsing a ratified invariant |
| **REQUIRES ADDITIONAL GOVERNANCE** | Coherent in principle, but not decidable without further governance artifacts |
| **DECISION-READY** | Coherent **and** fully specified **and** decidable now |

### 10.1 Option A — Partial Contribution Creates Entitlement

| Axis | Finding |
|------|---------|
| **Semantic coherence** | ✅ **COHERENT.** Entitlement Creation is decoupled from full-basis completeness and governed by an independently governed condition. D-α/D-β/D-γ/D-δ all preserved. |
| **D-2 / SD-026-D-2** | ✅ **PRESERVED.** Calculation remains independent. Sufficiency is a monetary evaluation that does not reference the Calculation result. Family 1 is a monetary floor, not a calculation output. |
| **PC-DEC-3** | ✅ **PRESERVED.** Calculation remains floor-with-monetary-remainder; the remainder is a Calculation output, not an entitlement state. |
| **PC-DEC-4** | ✅ **PRESERVED** under the §5.3 reading. Family 1 is an entitlement-qualification condition, **not** a payment-acceptance rule. No universal minimum-payment acceptance rule is created. |
| **PP-DEC-2** | ✅ **PRESERVED.** Sufficiency remains an Enrollment-owned governed predicate; Entitlement Creation is likewise governed by applicable Enrollment policy. |
| **ADR-046 / ADR-047** | ✅ **PRESERVED.** ADR-046 §19 (Enrollment owns lifecycle); ADR-047 A1 (Enrollment owns and applies the entitlement-creation rule using Group session-configuration input). |
| **Integration Contract §5.2.4** | ✅ **PRESERVED.** The condition is Enrollment-governed, not inferred from payment existence, invoice state, or payment amount alone. |
| **ADR-047 SD-026-D / D-1 (partial payment deferred)** | ⚠ **THIS IS THE DEFERMENT BEING ANSWERED.** Option A is the resolution of a deferred item — permissible only by explicit Project Owner decision. |
| **Remaining specification gap** | The **quantity** of entitlement created must be sourced. ADR-047 A1/R-1/R-2 places the entitlement count on the **applicable Group session-configuration input**, applied by the Enrollment-owned rule. **Option A does not supply that rule.** |
| **Classification** | **SEMANTICALLY COHERENT — DECISION-READY IN SUBSTANCE, SUBJECT TO ONE SPECIFICATION ITEM** |
| **Why "decision-ready"** | No ratified invariant is at risk and the predicate already exists (Family 1). The outstanding item — the entitlement-quantity rule for partial contributions — is **specifiable by the same decision**, and is already bounded by ADR-047 A1/R-2 and PC-DEC-3. |
| **Candidate for Project Owner decision?** | **YES — identified as a candidate (§14). NOT SELECTED.** |

### 10.2 Option B — Partial Contribution Does Not Create Entitlement

| Axis | Finding |
|------|---------|
| **Semantic coherence — isolated** | ✅ Coherent if Entitlement Creation requires full-basis completeness. This was Model A's characterisation. |
| **Semantic coherence — against the ratified baseline** | ⚠ **TENSION.** Under ratified Family 1, a qualifying partial contribution (S3/S4/S5) returns **SUFFICIENT**. Option B therefore requires an **Entitlement Creation condition stricter than the Sufficiency Predicate**. |
| **Missing element** | **An independent condition distinguishing Option B from the ratified Sufficiency Predicate is REQUIRED and is NOT currently defined. This preparation does not invent it.** |
| **If the condition is not supplied** | Option B would be statable only as *"the Sufficiency result does not drive Entitlement Creation for partial contributions"* — which relocates the question rather than answering it, and would require explicit reconciliation with GQ-PE-2. |
| **Relationship to GQ-PE-3** | Option B forces GQ-PE-3 (SAME vs DIFFERENT threshold) to be answered, because it requires a **second**, stricter condition. |
| **D-2 / SD-026-D-2** | ✅ **PRESERVED** — Option B keeps Calculation independent; `Calculation > 0 AND Sufficiency = FALSE` remains representable (S6). |
| **PC-DEC-3 / PC-DEC-4** | ✅ **PRESERVED.** |
| **PP-DEC-2** | ⚠ **REQUIRES RECONCILIATION** — two conditions would sit in Enrollment's sufficiency/policy space, and their relationship is undefined. |
| **ADR-047 SD-026-D deferment** | Option B would leave the deferment substantively in place for the partial case. |
| **Business intent BI-4/BI-5** | ❌ Not representable. |
| **Classification** | **REQUIRES ADDITIONAL GOVERNANCE** — coherent as an outcome, but **not decidable now** because the distinguishing condition is undefined and may not be invented by this preparation. |
| **Candidate for Project Owner decision?** | **NO — not decision-ready in its current form.** |

### 10.3 Option C — Governed Partial-Entitlement Policy

| Axis | Finding |
|------|---------|
| **Semantic coherence** | ✅ Coherent **at the top level** — a governed policy is a legitimate governance instrument. |
| **Substance gap** | The **content** of the policy is undefined. A policy that permits partial-creation reduces to Option A where enabled; one that prohibits reduces to Option B. Option C is therefore **option-A-or-B selected by configuration**, and inherits whichever conflict the selected branch has. |
| **Additional governance required** | (1) What the policy selects between; (2) the default in absence of configuration; (3) the configuring authority; (4) the relationship to the ratified Sufficiency Predicate; (5) interaction with PC-DEC-1 institutional proportionality; (6) whether a new configuration concept is required at all. |
| **Explicit constraint honored** | **This preparation does NOT create, name, or propose a new configuration concept.** It records only that Option C would require one. |
| **Prior-art classification** | `I-004_SP_DECISION_1_PREPARATION.md` §4.3 classifies the analogous *Model C* as **NOT DECISION-READY — ADDITIONAL GOVERNANCE REQUIRED**, missing (1) a case selection rule, (2) an independent configured-case sufficiency condition, (3) case relationship rules. |
| **Ratified decisions** | ✅ No ratified decision is violated by the concept. |
| **Classification** | **REQUIRES ADDITIONAL GOVERNANCE — NOT DECISION-READY** |
| **Candidate for Project Owner decision?** | **NO.** |

### 10.4 Option D — Separate Governance Track

| Axis | Finding |
|------|---------|
| **Semantic coherence** | ✅ Fully coherent. Deferral with a named owner and gate violates no invariant. |
| **Precedent** | ADR-047 SD-026-D (D1 — APPROVED DEFERMENT); `I-004_SP_DECISION_1_PREPARATION.md` §5 Option B (open a new governance track); `I-004_GQ_PE2_DECISION_RECORD.md` §14 (Remaining Governance Questions). |
| **Effect** | Preserves GQ-PE-1 as OPEN under a named track. Resolves nothing. |
| **Is it a decision?** | Yes — the *deferral* is decidable, and this is **a valid outcome** per the task framing. |
| **What it must supply if selected** | A named owning authority; an entry condition; the required artifact set (proposal → semantic review → decision preparation → decision); a stop condition; and an explicit statement of what remains representable/non-representable in the interim. |
| **Cost** | One additional governance cycle; the partial-contribution case remains ungoverned meanwhile. |
| **Classification** | **SEMANTICALLY COHERENT — PROCEDURALLY DECISION-READY (deferral only)** |
| **Candidate for Project Owner decision?** | **Available as a procedural alternative — NOT SELECTED.** It is decision-ready only in the sense that deferral is always decidable; it does **not** advance the semantic question. |

### 10.5 Classification Summary

| Option | Semantic Coherence | Conflict With Ratified Baseline | Additional Governance Needed | Decision-Ready | Candidate |
|--------|--------------------|--------------------------------|------------------------------|----------------|-----------|
| **A** — Partial creates entitlement | ✅ COHERENT | None | No — predicate exists (Family 1); one specification item (entitlement-quantity rule) is bounded by ADR-047 A1/R-2 + PC-DEC-3 | **YES** (subject to that item) | **Yes — identified as candidate, NOT selected** |
| **B** — Partial does not create entitlement | ◐ Coherent as an outcome | ⚠ **TENSION with ratified Family 1** | **YES — an independent distinguishing condition is required and is NOT defined; may not be invented here** | **NO** | No |
| **C** — Governed partial-entitlement policy | ◐ Coherent as a container | None at concept level | **YES** — six items in §10.3, including a possible new configuration concept | **NO** | No |
| **D** — Separate governance track | ✅ COHERENT | None | N/A — deferral | **YES (deferral only)** | Procedural alternative |

**No option is selected. Section 15 remains empty of decision.**

---

## 11. Governance Consequences

### 11.1 Consequences Common to Any Outcome

| # | Consequence |
|---|-------------|
| C-1 | The four distinctions in §5.2 remain binding; no outcome may collapse them. |
| C-2 | SD-026-D-2 remains unmodified. |
| C-3 | PC-DEC-3 (floor-with-monetary-remainder) remains unmodified; no option introduces fractional entitlement. |
| C-4 | PC-DEC-4 remains unmodified; **no universal minimum-payment acceptance rule** may be created by any outcome (§5.3). |
| C-5 | Outstanding remains Finance-governed. No outcome may define Finance's outstanding-balance semantics. |
| C-6 | Usability remains a downstream determination. No outcome may settle Usability. |
| C-7 | The Applicable Financial Basis Version mechanism remains a Technical Design concern. No option may introduce version-selection, allocation-date, payment-date, or timestamp semantics. |
| C-8 | ADR-046 §19 ownership is unaffected: Enrollment owns LessonEntitlement and its lifecycle. |
| C-9 | ADR-047 A1/B1/C1 remain unaffected: no universal price → session formula; payment confirms the financial basis but does not derive session count. |

### 11.2 Consequence Specific to Option A

| # | Consequence |
|---|-------------|
| A-1 | The Entitlement Creation quantity rule for partial contributions must be specified — sourced from the applicable Group session-configuration input, applied by the Enrollment-owned rule (ADR-047 A1/R-1/R-2), bounded by PC-DEC-3. |
| A-2 | SP-DEC-6 (`Calculation > 0 AND Sufficiency = FALSE` behaviour) becomes **more salient** — the state remains reachable via S6. |
| A-3 | GQ-PE-3 (SAME vs DIFFERENT threshold) becomes an explicit companion question. |
| A-4 | GQ-PE-6 (UPDATE vs REPLACE on subsequent completion) becomes live for the S11 path. |
| A-5 | GQ-PE-8 (Entitlement Balance semantics) becomes live. |
| A-6 | The Implementation Boundary remains **NOT AUTHORIZED** regardless of Option A. |

### 11.3 Consequences Specific to Option B

| # | Consequence |
|---|-------------|
| B-1 | An independent Entitlement Creation condition must be governed, distinct from the ratified Sufficiency Predicate. **It is not defined and may not be invented.** |
| B-2 | Reconciliation with the ratified GQ-PE-2 record is required, since Family 1 returns SUFFICIENT for contributions below the full Financial Basis Amount. |
| B-3 | GQ-PE-3 must be answered. |
| B-4 | SP-DEC-6 must be resolved: the S6 state is common under Option B. |
| B-5 | Business intent BI-4/BI-5 remains non-representable. |

### 11.4 Consequences Specific to Option C

| # | Consequence |
|---|-------------|
| C-1 | A policy instrument must be governed: its selection set, default, configuring authority, and relationship to the ratified predicate. |
| C-2 | **If** a new configuration concept is required, that requirement must be established by governance **before** the concept is created. |
| C-3 | All of §11.2 **and** §11.3 become conditionally applicable, depending on the configured branch. |

### 11.5 Consequences Specific to Option D

| # | Consequence |
|---|-------------|
| D-1 | GQ-PE-1 remains OPEN under a named track. |
| D-2 | The partial-contribution case remains ungoverned in the interim; **no implementation may proceed on it**. |
| D-3 | A track charter is required (owner, entry condition, artifact set, stop condition). |

### 11.6 Consequences Independent of the Outcome

| # | Consequence |
|---|-------------|
| I-1 | No source artifact is modified by this preparation or by the eventual decision's preparation. |
| I-2 | Implementation remains NOT AUTHORIZED in every branch. |
| I-3 | GQ-PE-2 remains RATIFIED and unchanged. |
| I-4 | The provenance inconsistencies in §4.3 remain **preserved** unless separately corrected by their own governance action. |

---

## 12. Open Dependencies

The following remain **OPEN** and are **not** resolved by this preparation.

### 12.1 Directly Coupled to GQ-PE-1

| ID | Question | Status |
|----|----------|--------|
| SP-DEC-6 | What happens when Calculation > 0 but Sufficiency = FALSE? | **OPEN — requires explicit decision** |
| SP-DEC-7 | What happens when Sufficiency = TRUE but Calculation = 0? | **OPEN — requires explicit decision (if applicable)** |
| GQ-PE-3 | Is the sufficiency condition for partial entitlement the SAME as or DIFFERENT from full-basis sufficiency? | **OPEN** |
| GQ-PE-6 | When subsequent contributions complete the basis, does existing entitlement UPDATE or is a NEW entitlement created? | **OPEN** |
| GQ-PE-8 | If partial entitlement is governed, what happens to the Entitlement Balance concept? | **OPEN** |
| GQ-PE-9 | Should the business semantics be formalized before reopening the Sufficiency Predicate decision? | **OPEN — meta-governance** |
| GQ-PE-10 | What is the relationship between this proposal and the existing Model A/B/C? | **OPEN** |

### 12.2 Downstream of GQ-PE-1 = YES

| ID | Question | Status |
|----|----------|--------|
| GQ-PE-4 | Does the monetary remainder affect usability of calculated entitlement units? | **OPEN — depends on GQ-PE-1 = YES** |
| GQ-PE-5 | How does outstanding/debt interact with entitlement usability and attendance authorization? | **OPEN — depends on GQ-PE-1 = YES** |
| GQ-PE-7 | How does the 1750 DA ↔ 8 lessons business example translate to a governed rule? | **OPEN** — G-DEC-1..5 and ADR-047 are RATIFIED inputs |

### 12.3 Governance Items Preserved as Open Regardless of the Outcome

| Item | Status |
|------|--------|
| Cap / overpayment treatment (S7) | **OPEN** |
| Sub-threshold contribution treatment (S6) | **OPEN** |
| Monetary Remainder storage and ownership | **OPEN** |
| Refund / reversal semantics | **OPEN** — SD-026-D deferred |
| Discount semantics | **OPEN** — SD-026-D deferred |
| Prepayment allocation | **OPEN** — SD-026-D deferred |
| Bonus / trial-free / manual adjustment paths | **OPEN** — SD-026-D deferred |
| Multi-period allocation | **OPEN** |
| Debt-based attendance authorization (AD-3) | **NOT GOVERNED** |
| Financial consequence of attendance on debt (AD-4) | **NOT GOVERNED** |
| Entitlement Usability policy | **OPEN** — downstream of Entitlement Creation |
| Integration Contract §16 #3 — entitlement-creation dimension | **NOT RESOLVED by GQ-PE-2** |
| Gate 1 status conflict (P-5) | **UNRESOLVED — flagged** |
| SP-DEC-1 (Sufficiency Predicate decision, as named in earlier artifacts) | **Substantively addressed by GQ-PE-2 = Family 1**; its residual scope is not formally closed by this preparation |

---

## 13. Non-Decisions

**This document decides NOTHING.** The following are explicitly **NOT decided**:

| # | Not Decided |
|---|-------------|
| N-1 | Whether a qualifying partial contribution creates Lesson Entitlement |
| N-2 | Any selection among Options A, B, C, D |
| N-3 | Any qualification condition, threshold, or configuration concept |
| N-4 | Any entitlement-quantity rule for partial contributions |
| N-5 | Any change to the ratified Family 1 predicate |
| N-6 | Any change to GQ-PE-2 or its Decision Record |
| N-7 | Any change to SD-026-A/B/C, SD-026-D-1..4, MP-1 |
| N-8 | Any change to PC-DEC-1, PC-DEC-2, PC-DEC-3, PC-DEC-4 |
| N-9 | Any change to PP-DEC-1, PP-DEC-2, PP-DEC-3 |
| N-10 | Any change to G-DEC-1..5 |
| N-11 | Any change to Decision 0 (PATH B) |
| N-12 | Any change to ADR-046 or ADR-047 |
| N-13 | Any interpretation of Integration Contract §5.2.4 as ratified governance (P-5) |
| N-14 | Finance's outstanding-balance semantics |
| N-15 | Any Usability rule |
| N-16 | Any Entitlement Balance semantics |
| N-17 | Any carry-over, transfer, or expiry semantics |
| N-18 | Any resolution of SP-DEC-6 or SP-DEC-7 |
| N-19 | Any resolution of GQ-PE-3 through GQ-PE-10 |
| N-20 | Any treatment of overpayment, cap, sub-threshold residual, refund, reversal, discount, prepayment allocation, bonus, trial-free, or manual adjustment |
| N-21 | Any attendance-authorization or financial-consequence rule (AD-3 / AD-4) |
| N-22 | Any Financial Basis version-selection, allocation-date, payment-date, or timestamp mechanism (Technical Design) |
| N-23 | Any correction of the provenance inconsistencies in §4.3 |
| N-24 | Any implementation authorization |
| N-25 | Any Technical Design authorization |

---

## 14. Recommendation on Whether the Decision Is Ready

### 14.1 Readiness Assessment

| Question | Finding |
|----------|---------|
| Is GQ-PE-1 decidable now? | **YES — one option is decision-ready; the others are not.** |
| Is the decision space complete? | **YES.** Four options are enumerated (§8), analyzed (§10), and classified (§10.5). |
| Are the ratified invariants stable? | **YES.** §3 records the baseline; GQ-PE-2 is ratified. |
| Is any input missing for Option A? | **One bounded specification item** — the entitlement-quantity rule for partial contributions. It is bounded by ADR-047 A1/R-1/R-2 and PC-DEC-3, and is specifiable within the same decision. |
| Is any input missing for Option B? | **YES — a critical one.** An independent Entitlement Creation condition is required and is undefined. **It may not be invented by this preparation.** Option B is **not decision-ready**. |
| Is any input missing for Option C? | **YES — six items** (§10.3). Not decision-ready. |
| Is Option D available? | **YES.** Deferral is procedurally decidable at any time. |

### 14.2 Statement of Candidate Status

> **Option A is identified as a candidate for Project Owner decision.**
> **It is NOT selected, NOT endorsed, and NOT ratified by this document.**
>
> **Option D is identified as the available procedural alternative.**
> **Options B and C are not decision-ready as currently formulated.**

### 14.3 What a Project Owner Decision on Option A Would Also Require

If the Project Owner were to select Option A, the decision would need to state, at minimum:

1. That a qualifying partial Financial Contribution permits Entitlement Creation.
2. That the entitlement quantity is sourced from the applicable Group session-configuration input, applied by the Enrollment-owned rule (ADR-047 A1/R-1/R-2), bounded by PC-DEC-3.
3. That Entitlement Creation is not Usability.
4. That Calculation remains independent of Sufficiency (SD-026-D-2 preserved).
5. That no minimum-payment **acceptance** rule is created (PC-DEC-4 preserved).
6. That SP-DEC-6, SP-DEC-7, and GQ-PE-3…GQ-PE-10 remain OPEN.
7. That implementation is NOT AUTHORIZED.

**This list is preparation support only. It is not a draft decision, and it is not a recommendation to decide.**

### 14.4 Recommendation

> **The decision is READY for Project Owner action on Option A.**
> Options B and C require additional governance artifacts before they can be decided.
> Option D is always available.
> **This document makes no selection.**

---

## 15. Project Owner Decision Section

**GQ-PE-1 STATUS: NOT DECIDED**

| Field | Value |
|-------|-------|
| Decision | — *(blank by design)* |
| Selected Option | — *(blank by design)* |
| Decision Date | — *(blank by design)* |
| Decision Authority | Project Owner — Operative Architecture Authority |
| Decision Record Artifact | NOT YET CREATED |
| Implementation Authorization Following This Decision | NOT AUTHORIZED |

**No option is selected. No decision is recorded. This section remains empty until the Project Owner acts.**

---

## 16. Implementation Boundary

| Field | Value |
|-------|-------|
| Implementation Authorization | **NOT AUTHORIZED** |
| Technical Design Authorization | **NOT AUTHORIZED** |
| Source Code Modified | **NONE** |
| Tests Modified | **NONE** |
| Migrations Modified | **NONE** |
| Schema / API / Events Modified | **NONE** |
| Governance Decisions Made | **NONE** |
| Governance Decisions Modified | **NONE** |
| Source Artifacts Modified | **NONE** |

**Standing basis:** ADR-046 §16 (`Implementation details — NOT YET — Requires separate authorization`; closing line `No implementation was performed`); ADR-047 §13/§15 (`No implementation authorized` / `No code modified`); Integration Contract §19 item 26 (`No implementation authorization is granted by this decision`); §24 (`This proposal does NOT authorize Technical Design`).

**No GQ-PE-1 outcome — including Option A — authorizes implementation.** Implementation requires a separate, explicit authorization, after Technical Design.

---

## 17. Preservation Verification

### 17.1 Decisions Preserved

| Decision | Preserved? |
|----------|------------|
| Decision 0 = PATH B | ✅ Unchanged |
| ADR-046 (Enrollment owns LessonEntitlement) | ✅ Unchanged |
| ADR-047 SD-026-A = A1 | ✅ Unchanged |
| ADR-047 SD-026-B = B1 | ✅ Unchanged |
| ADR-047 SD-026-C = C1 | ✅ Unchanged |
| ADR-047 SD-026-D = D1 (deferment) | ✅ Unchanged |
| SD-026-D-1 = C | ✅ Unchanged |
| SD-026-D-2 = D | ✅ Unchanged |
| SD-026-D-3 = D | ✅ Unchanged |
| SD-026-D-4 = B | ✅ Unchanged |
| MP-1 = B | ✅ Unchanged |
| PC-DEC-1 = C | ✅ Unchanged |
| PC-DEC-2 = B | ✅ Unchanged |
| PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER | ✅ Unchanged |
| PC-DEC-4 = D (NO MINIMUM PAYMENT THRESHOLD) | ✅ Unchanged |
| PP-DEC-1 = MODEL-C | ✅ Unchanged |
| PP-DEC-2 = C | ✅ Unchanged |
| PP-DEC-3 = C | ✅ Unchanged |
| G-DEC-1 = C | ✅ Unchanged |
| G-DEC-2 = B | ✅ Unchanged |
| G-DEC-3 = A | ✅ Unchanged |
| G-DEC-4 = B | ✅ Unchanged |
| G-DEC-5 = A | ✅ Unchanged |
| **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** | ✅ **RATIFIED — UNCHANGED** |
| **GQ-PE-1** | ✅ **REMAINS NOT DECIDED** |

### 17.2 Files Modified by This Preparation

| File | Modified? |
|------|-----------|
| `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | **NO** |
| `I-004_GQ_PE2_DECISION_RECORD.md` | **NO** |
| `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` | **NO** |
| `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | **NO** |
| `I-004_SP_DECISION_1_PREPARATION.md` | **NO** |
| `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | **NO** |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | **NO** |
| `I-004_SD026-D_DECISION_RECORD.md` | **NO** |
| `governance/ADR-046_*.md`, `governance/ADR-047_*.md` | **NO** |
| `governance/STUDY_DUES_*` | **NO** |
| Source code, tests, migrations | **NO** |
| **This file (new)** | **CREATED — additive only** |

### 17.3 Terminology Verification

| Check | Result |
|-------|--------|
| Required terminology used (§5.5 permitted list) | ✅ Present |
| PC-1 / PC-2 (Finance aggregate claims) asserted anywhere | ✅ **NOT asserted** |
| PC-3 / PC-4 (automatic creation / automatic count from payment amount) | ✅ **NOT asserted** |
| PC-5 (Sufficiency equated with Usability) | ✅ **NOT asserted** |
| PC-6 (Sufficiency equated with Entitlement Creation) | ✅ **NOT asserted** |
| PC-7 (Calculation result equated with Sufficiency) | ✅ **NOT asserted** |
| "usable Lesson Entitlement" used as the GQ-PE-1 question wording | ✅ **NOT used** — restated per §2.4 |
| "Business intent served" used | ✅ **NOT used** — "representable" used per §7.6 |
| Entitlement described as "N usable units" | ✅ **NOT used** — "N lesson entitlements created" |
| Outstanding given a formula | ✅ **NOT given** |
| Allocation-date / payment-date / timestamp version-selection wording | ✅ **NOT introduced** |

### 17.4 Provenance Verification

| Check | Result |
|-------|--------|
| Source inconsistencies identified | ✅ 8 recorded (§4.3, P-1…P-8) |
| Source inconsistencies silently overwritten | ✅ **NONE** |
| Source files edited to resolve an inconsistency | ✅ **NONE** |
| Superseding artifact named for each | ✅ Present |
| Disposition recorded for each | ✅ Present |
| Earlier option-label usage disambiguated | ✅ §8.5 |

### 17.5 Semantic Invariant Verification

| Invariant | Result |
|-----------|--------|
| `Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability` | ✅ Preserved throughout |
| `Sufficiency → Entitlement Creation → Usability` sequence | ✅ Preserved |
| Calculation independent of Sufficiency (branching model) | ✅ Preserved |
| Sufficiency does not alter the calculation result | ✅ Preserved |
| Calculation result does not establish Sufficiency | ✅ Preserved |
| Entitlement Creation governed by applicable Enrollment policy | ✅ Preserved |
| Monetary Remainder ≠ Outstanding | ✅ Preserved |
| Sub-threshold Financial Contribution ≠ Monetary Remainder | ✅ Preserved |

### 17.6 Decision-Safety Verification

| Check | Result |
|-------|--------|
| Does this document record a GQ-PE-1 decision? | ✅ **NO** |
| Does it select an option? | ✅ **NO** |
| Does it recommend a specific option? | ✅ **NO** — it identifies a candidate and states no selection |
| Does it infer GQ-PE-1 from GQ-PE-2? | ✅ **NO** |
| Does it invent an Option B condition? | ✅ **NO** |
| Does it create a new configuration concept for Option C? | ✅ **NO** |
| Does it authorize implementation? | ✅ **NO** |
| Is it consistent with GQ-PE-2 Decision Record §12? | ✅ **YES** |

---

## 18. Revision History

| Revision | Date | Change |
|----------|------|--------|
| **1.0** | 2026-10-03 | Initial preparation. Prepares GQ-PE-1 (Partial Contribution Entitlement Creation) as a standalone pre-decision artifact following the ratification of GQ-PE-2 = Family 1 (2026-10-03). Records the ratified baseline, restates the question without the Entitlement Creation / Usability collapse, preserves eight identified source inconsistencies without overwriting them, analyzes Options A/B/C/D and classifies (without selecting) them, analyzes scenarios S1–S7 across seven dimensions, and records the open dependency set. **Records no GQ-PE-1 decision.** Implementation remains NOT AUTHORIZED. No source artifact modified. |

---

**Document version:** 1.0
**Author:** Governance Decision Preparation Agent
**Date:** 2026-10-03
**Status:** **GOVERNANCE DECISION PREPARATION — PRE-DECISION**
**Question Prepared:** GQ-PE-1 — Partial Contribution Entitlement Creation
**GQ-PE-1 Status:** **NOT DECIDED**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Implementation Authorization:** **NOT AUTHORIZED**
**Governance decisions made by this document:** NONE
**Existing governance decisions modified by this document:** NONE
**Source artifacts modified by this document:** NONE
**Next action:** Project Owner reviews GQ-PE-1 and, if acting, selects an option — or opens the Option D governance track. **No decision is recorded here.**
