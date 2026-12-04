# GQ-PE-1 Decision Record — Partial Contribution Entitlement Creation

**Document Type:** Governance Decision Record
**Decision ID:** GQ-PE-1
**Decision:** OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT
**Scope:** GQ-PE-1 — Whether a qualifying partial Financial Contribution may create Lesson Entitlement
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Status:** RATIFIED / DECIDED BY PROJECT OWNER
**Decision Date:** 2026-10-03
**Implementation Authorization:** NOT AUTHORIZED — This decision does NOT authorize implementation
**Source:** `I-004_GQ_PE1_DECISION_PREPARATION.md` (Revision 1.0)
**Created:** 2026-10-03
**Revision:** 1.0

**This document is a governance decision record.** It records a decision explicitly made by the Project Owner. It does not implement anything. It does not modify source code, tests, migrations, or existing governance decisions. It does not authorize implementation.

---

## 1. Decision Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Decision Record |
| Decision ID | GQ-PE-1 |
| Decision | OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT |
| Scope | GQ-PE-1 — Partial Contribution Entitlement Creation |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Decision date | 2026-10-03 |
| Status | RATIFIED / DECIDED BY PROJECT OWNER |
| Implementation authorization | NOT AUTHORIZED |
| Source document | `I-004_GQ_PE1_DECISION_PREPARATION.md` (Revision 1.0) |
| Supporting source | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Revision 1.3) |
| Decision provenance | Project Owner explicit selection of GQ-PE-1 = Option A |
| Related decision | GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD (RATIFIED 2026-10-03 — NOT reopened, NOT modified) |
| Related decisions | SD-026-D-1..D-4, MP-1; PC-DEC-1..4; PP-DEC-1..3; G-DEC-1..5; Decision 0 = PATH B; ADR-046; ADR-047 A1/B1/C1/D1 |
| Related open questions | SP-DEC-6, SP-DEC-7, GQ-PE-3..GQ-PE-8, and the items in §18 |
| Files modified by this document | None |

### Revision history

| Rev | Date | Change | Author |
|-----|------|--------|--------|
| 1.0 | 2026-10-03 | Original decision record — records Project Owner selection of GQ-PE-1 = Option A (Partial Contribution Creates Entitlement) | Governance Decision Record Agent |

---

## 2. Decision Statement

**The Project Owner has decided:**

> **GQ-PE-1 = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT**

**Formal semantic statement:**

> A qualifying partial Financial Contribution may create Lesson Entitlement **without requiring the full Financial Basis Amount to be satisfied.**

**Decision status:** RATIFIED / DECIDED BY PROJECT OWNER.

**Decision does NOT authorize implementation.** See §19.

### 2.1 Immediate Scope Statement

| Aspect | Content |
|--------|---------|
| What is now governed | Whether a qualifying partial Financial Contribution **may** create Lesson Entitlement |
| What the qualification condition is | Governed separately and already ratified — **GQ-PE-2 = FAMILY 1** |
| What is governed by this decision | The **Entitlement Creation relationship** — qualifying partial contribution + applicable Enrollment entitlement-creation policy → Lesson Entitlement Creation |
| What remains downstream | Usability, entitlement balance, subsequent-contribution behaviour, and every item in §18 |

### 2.2 Constraints Stated in the Decision Itself

| # | Constraint |
|---|------------|
| 2.2.1 | **"May"** is the operative term. This decision does **not** mean every payment creates entitlement. |
| 2.2.2 | This decision does **not** mean every partial contribution creates entitlement — the contribution must satisfy the ratified Family 1 predicate. |
| 2.2.3 | Calculation remains independent of Sufficiency. |
| 2.2.4 | Entitlement Creation remains an Enrollment-owned transition. |
| 2.2.5 | Usability remains a separate downstream concept. |
| 2.2.6 | No implementation authorization is granted. |

---

## 3. Formal GQ-PE-1 Rule

### 3.1 The Rule

> **Where a Financial Contribution satisfies the ratified Family 1 Sufficiency Predicate, a partial contribution — that is, a contribution less than the full Financial Basis Amount — is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.**

### 3.2 Rule Decomposition

```
Applicable Financial Basis Version
            │
            ▼
   Unit Value = Financial Basis Amount / Unit Quantity
            │
            ▼
┌───────────────────────────────────────────────┐
│  Family 1 Sufficiency Predicate  (GQ-PE-2)    │
│                                               │
│  Financial Contribution >= Unit Value         │
│        AND                                    │
│  no disqualifying fact (CANCELLED)            │
│            →  SUFFICIENT                      │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  GQ-PE-1 Partial Entitlement Creation Policy  │
│            (THIS DECISION)                    │
│                                               │
│  A qualifying partial contribution is         │
│  PERMITTED to create Lesson Entitlement       │
└───────────────────────────────────────────────┘
            │
            ▼
┌───────────────────────────────────────────────┐
│  Applicable Enrollment entitlement-creation   │
│  policy  (ADR-047 A1 / R-1 / R-2)             │
│                                               │
│  Entitlement quantity sourced from governed   │
│  Group session-configuration input            │
└───────────────────────────────────────────────┘
            │
            ▼
   Entitlement Creation
   (Enrollment-owned transition, ADR-046)
            │
            ▼
   Usability  —  downstream, separately governed
```

### 3.3 The Authorization Relationship

> **The authorization relationship is:**
>
> ```
> Family 1 Sufficiency
>     +
> GQ-PE-1 partial-entitlement policy
>     +
> applicable Enrollment entitlement-creation policy
>         →
> Entitlement Creation
> ```
>
> **Calculation supplies the calculated quantity where applicable. Calculation is NOT the authorization condition.**

### 3.4 What "Permitted" Means — and Does Not Mean

| "Permitted" means | "Permitted" does NOT mean |
|-------------------|--------------------------|
| A qualifying partial contribution is no longer categorically excluded from Entitlement Creation | Every raw payment automatically creates entitlement |
| Entitlement Creation is authorized **subject to** the applicable Enrollment entitlement-creation policy | Every partial contribution creates entitlement |
| The Entitlement Creation path for partial contributions now exists in governance | Family 1 qualification may be skipped |
| The full-basis path continues to operate unchanged | Calculation authorizes Entitlement Creation |
| — | Entitlement is usable (Usability is downstream) |

### 3.5 Prior Status Superseded

| Field | Value |
|-------|-------|
| Prior GQ-PE-1 status | **NOT DECIDED** |
| New GQ-PE-1 status | **RATIFIED / DECIDED BY PROJECT OWNER — OPTION A** |
| Prior source of the deferment | ADR-047 §7.1 ND-1 (*"Partial payment → entitlement behavior — OPEN — deferred to V1.1 governance gate"*) and §12 (*"Partial payment → entitlement — OPEN — DEFER to V1.1 governance gate"*), ADR-047 SD-026-D |
| Effect | The deferment item *"partial payment → entitlement behavior"* is **answered** by this decision. The other SD-026-D deferred sub-cases (discount, refund, prepayment allocation, bonus, trial, manual adjustment) **remain deferred** — see §18. |

---

## 4. Relationship to GQ-PE-2

### 4.1 The Two Decisions Are Complementary and Distinct

| Question | Governs | Status |
|----------|---------|--------|
| **GQ-PE-2** | The **Sufficiency Predicate** — the independently governed qualification condition under which a contribution is considered sufficient | **RATIFIED — FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** |
| **GQ-PE-1** | The **Partial Entitlement Creation Policy** — whether a qualifying partial contribution is permitted to create Lesson Entitlement | **RATIFIED — OPTION A (this decision)** |

**Statement of relationship:**

> **GQ-PE-2 = Sufficiency Predicate**
> **GQ-PE-1 = Partial Entitlement Creation Policy**
> **These are complementary but distinct.**

### 4.2 GQ-PE-2 Is Not Reopened

| Check | Status |
|-------|--------|
| GQ-PE-2 reopened | **NO** |
| GQ-PE-2 modified | **NO** |
| GQ-PE-2 predicate altered | **NO** |
| GQ-PE-2 Decision Record amended | **NO** |

The Family 1 predicate is **adopted as-is** and is the **required** qualification step for GQ-PE-1:

```
Financial Contribution >= Unit Value
        AND
no disqualifying fact (CANCELLED)
        →
SUFFICIENT
```

### 4.3 Direction of Dependency — Corrected Order

The earlier `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` §11 dependency map recorded GQ-PE-2 as depending on GQ-PE-1 = YES. **The Project Owner decided GQ-PE-2 first (2026-10-03), then GQ-PE-1 (2026-10-03).**

| Aspect | Record |
|--------|--------|
| Actual decision order | GQ-PE-2 first, then GQ-PE-1 |
| Prior documented order | GQ-PE-1 conditional for GQ-PE-2 |
| Classification | **Decision-ordering change, recorded — not an error corrected by rewriting the source** |
| Source file modified | **NO** — the earlier preparation is preserved as provenance |

### 4.4 Boundary Against Inference

The GQ-PE-2 Decision Record §12 states: *"No inference may be drawn from the adoption of Family 1 to the resolution of GQ-PE-1."* That statement governed at the time it was written. **GQ-PE-1 has now been resolved by explicit Project Owner decision** — not by inference from GQ-PE-2. The two decisions are recorded separately and neither is derived from the other.

---

## 5. Semantic Meaning

### 5.1 The Governing Invariant (Preserved)

```
Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability
```

**Sequence preserved:**

```
Sufficiency → Entitlement Creation → Usability
```

Sources: SD-026-D-2 (RATIFIED); PP-DEC-2 (RATIFIED); Integration Contract §5.2.4 (Board-decision language — see §20.4); `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3.

### 5.2 Ten Semantic Statements of This Decision

| # | Statement |
|---|-----------|
| 1 | A qualifying partial Financial Contribution **may** create Lesson Entitlement. |
| 2 | It does **not** mean every payment creates entitlement. |
| 3 | It does **not** mean every partial contribution creates entitlement. |
| 4 | The contribution **must** satisfy the ratified Family 1 predicate. |
| 5 | Calculation remains **independent** of Sufficiency. |
| 6 | Entitlement Creation remains an **Enrollment-owned** transition. |
| 7 | Usability remains a **separate downstream concept**. |
| 8 | The Monetary Remainder is a **Calculation output**, not an entitlement and not an Outstanding determination. |
| 9 | A sub-threshold contribution is **not** authorized to create entitlement by this decision. |
| 10 | The full-basis path operates **unchanged**. |

### 5.3 The Parallel Evaluation Model

This decision is expressed in, and preserves, the **parallel model** established in `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.1+:

```
Finance supplies the Financial Contribution (financial fact)
        │
        ├──► CALCULATION (independent branch)
        │        Produces the Calculated Entitlement Quantity
        │        where proportional calculation is institutionally enabled
        │
        └──► SUFFICIENCY PREDICATE (independent branch)
                 Family 1: Contribution >= Unit Value AND no disqualifying fact
        │
        ▼  (where SUFFICIENT)
   GQ-PE-1: qualifying partial contribution permitted
        │
        ▼
   Entitlement Creation  (applicable Enrollment policy)
        │
        ▼
   Usability  (downstream, not governed by this decision)
```

**The two branches are independent evaluations of the same governed Financial Contribution.** Neither establishes the other's result.

### 5.4 Independence Statements Preserved

1. Calculation may be evaluated **independently** of Sufficiency.
2. Sufficiency may evaluate the **same governed financial contribution** independently of the Calculation output.
3. The Calculation result **MUST NOT** establish Sufficiency.
4. Sufficiency **MUST NOT** alter the mathematical calculation result.
5. **Entitlement Creation** remains governed by the **applicable Enrollment policy**.

### 5.5 Illustrative Outcomes Under This Decision

**Illustrative basis (MAS-specific — see §8):** Financial Basis Amount = 1750 DA; Unit Quantity = 8; Unit Value = 218.75 DA.

| Financial Contribution | Family 1 Sufficiency | Calculation (if proportional enabled) | Under GQ-PE-1 Option A | Usability |
|------------------------|----------------------|--------------------------------------|------------------------|-----------|
| 1750 DA (full basis) | SUFFICIENT | 8 units | Entitlement Creation permitted — **full-basis path, unchanged** | Downstream |
| 1000 DA (qualifying partial) | **SUFFICIENT** | floor(1000 / 218.75) = 4 units + 125 DA remainder | **Entitlement Creation permitted** — 4 Lesson Entitlements created under the applicable policy | Downstream |
| 219 DA (minimum qualifying) | SUFFICIENT | 1 unit + 0.25 DA remainder | Entitlement Creation permitted | Downstream |
| 100 DA (sub-threshold) | **NOT SUFFICIENT** | 0 units | **Not authorized** — see §9 | n/a |
| 0 DA (no contribution) | NOT SUFFICIENT | 0 units | Not authorized | n/a |

**These outcomes are governed semantic consequences of the selected policy. They are NOT implementation artifacts and NOT implementation authorization.**

---

## 6. Entitlement Creation Boundary

### 6.1 What Entitlement Creation Is

| Aspect | Content |
|--------|---------|
| Owner | **Enrollment** (ADR-046 §19) |
| Nature | A governed transition that establishes or updates LessonEntitlement according to the applicable entitlement-creation policy |
| Precondition | A **SUFFICIENT** result under the ratified Family 1 predicate |
| Authorization | The applicable Enrollment entitlement-creation policy — **not** the Calculation result |
| Relationship to GQ-PE-1 | GQ-PE-1 **removes the categorical exclusion** of partial contributions from this transition |
| Relationship to Usability | **None.** Entitlement Creation is not Usability. |

### 6.2 Entitlement Creation ≠ Usability

| Question | Governed By | Status |
|----------|-------------|--------|
| May a qualifying partial contribution create entitlement? | **GQ-PE-1 (this decision)** | **DECIDED — YES** |
| Are created entitlements usable? | Downstream entitlement lifecycle / Usability policy | **NOT DECIDED — remains OPEN (§18 item 19)** |

**No statement in this document equates the Sufficiency determination with Entitlement Creation, or Entitlement Creation with Usability.**

### 6.3 Entitlement Creation ≠ Calculation

Calculation produces the **Calculated Entitlement Quantity**. It does not authorize Entitlement Creation.

| Element | Role |
|---------|------|
| Calculation | Supplies the calculated quantity where applicable |
| Family 1 Sufficiency | The monetary qualification condition |
| GQ-PE-1 | Permits the creation of entitlement from a qualifying partial contribution |
| Applicable Enrollment policy | Governs the transition |
| Calculation as authorization condition | **NO — Calculation is not the authorization condition** |

### 6.4 What This Decision Does Not Establish About Entitlement

| Not Established |
|-----------------|
| That entitlements exist in a particular balance state (Entitlement Balance semantics — OPEN) |
| That entitlements survive a subsequent contribution as an update or a replacement (GQ-PE-6 — OPEN) |
| That entitlements carry over, transfer, or expire (existing Enrollment lifecycle; not altered here) |
| That entitlements are usable (Usability policy — OPEN) |

---

## 7. Quantity / Calculation Boundary

### 7.1 The Bounded Specification Item

The preparation artifact identified **one bounded specification item**: *the entitlement-quantity rule for partial contributions*.

**This decision does NOT create a new governance concept for it.** The item is **bounded by existing ratified governance**:

| Existing Governance | Boundary Preserved |
|---------------------|--------------------|
| **ADR-047 A1** | Group configuration is the governed input; **Enrollment owns and applies the entitlement-creation rule**. |
| **ADR-047 R-1** | Entitlement count determined using the applicable Group session-configuration input for the relevant offering/period. |
| **ADR-047 R-2** | Enrollment owns and applies the entitlement-creation rule; Group provides configuration inputs; Finance establishes authoritative financial facts. |
| **ADR-047 R-4** | Payment amount confirms the financial basis; it does **not** mathematically derive the session count. |
| **G-DEC-1 = C** | Unit Type configurable per Group. |
| **G-DEC-2 = B** | Unit Quantity configurable per Group. |
| **G-DEC-4 = B** | Group owns Amount + Unit Type + Unit Quantity. |
| **PC-DEC-1 = C** | Proportional calculation configurable per Institution. |
| **PC-DEC-3** | FLOOR-WITH-MONETARY-REMAINDER. |

### 7.2 Quantity Where Proportional Calculation Is Enabled

```
Calculated Entitlement Quantity
        =
floor(Financial Contribution / Unit Value)
```

```
Monetary Remainder
        =
Financial Contribution − (Complete Units × Unit Value)
```

**Important — the calculation is not the authorization condition:**

> The authorization relationship remains:
>
> ```
> Family 1 Sufficiency
>     +
> GQ-PE-1 partial-entitlement policy
>     +
> applicable Enrollment entitlement-creation policy
>         →
> Entitlement Creation
> ```
>
> **Calculation supplies the calculated quantity where applicable. The mathematical calculation itself is NOT turned into the authorization condition for Entitlement Creation.**

### 7.3 Where Proportional Calculation Is Not Enabled

Where the institution has not enabled proportional calculation (PC-DEC-1 = C — configurable per institution), the Calculated Entitlement Quantity is **not** derived by that computation. The entitlement count remains sourced from the **applicable Group session-configuration input** applied by the Enrollment-owned rule (ADR-047 A1 / R-1 / R-2).

**This decision does not require proportional calculation to be enabled**, and does not alter PC-DEC-1.

### 7.4 What Is Not Decided Here

| Not Decided |
|-------------|
| Any change to PC-DEC-1, PC-DEC-3, or their interaction |
| The mechanism by which the Applicable Financial Basis Version is identified (Technical Design) |
| Any allocation-date, payment-date, or timestamp version-selection rule |
| Cap or overpayment behaviour |
| Storage or ownership of the Monetary Remainder |

---

## 8. MAS-Specific Illustrative Example

### 8.1 Status Declaration

> **1750 DA / 8 lessons is a MAS-specific example, NOT a universal EduNova value.**

Per ADR-047 §4.2 (B1 — APPROVED):

> The historical 1750 DA = 8 lessons relationship is **NOT** a universal governed formula.

Per `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §3 INV-19: *"1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula."*

Unit Type and Unit Quantity are governed **per Group** (G-DEC-1, G-DEC-2, G-DEC-4).

### 8.2 The Illustrative Values

```
Financial Basis Amount   = 1750 DA       (illustrative — MAS-specific)
Unit Quantity            = 8 lessons     (illustrative — MAS-specific)
Unit Value               = 1750 / 8 = 218.75 DA per lesson
```

### 8.3 The Illustrative Semantic Scenario

For a Financial Contribution of **1000 DA**:

| Step | Result |
|------|--------|
| Family 1 | `1000 >= 218.75` → **SUFFICIENT** |
| Calculation under proportional configuration | `floor(1000 / 218.75)` = **4 complete units** |
| Monetary Remainder | `1000 − (4 × 218.75)` = **125 DA** |
| Under GQ-PE-1 Option A | qualifying partial contribution → **Lesson Entitlement Creation** |
| Usability | **remains downstream and separately governed** |

**Full semantic chain:**

```
1000 DA
    →
SUFFICIENT  (Family 1)
    →
4 calculated complete units + 125 DA monetary remainder
    →
4 Lesson Entitlements created
    →
Usability remains downstream and separately governed
```

### 8.4 Status of This Scenario

> **CRITICAL:** This is a **governed semantic outcome of the selected GQ-PE-1 policy**, **NOT** implementation authorization.

| Aspect | Status |
|--------|--------|
| Illustrative basis | MAS-specific, not universal |
| 1000 DA → 4 units + 125 DA | Illustrative semantic outcome under the selected policy |
| Implementation artifact | **NO** |
| Implementation authorization | **NO** |
| Universal EduNova rule | **NO** |

### 8.5 Pre-Supersession Wording Preserved (Provenance)

Earlier artifacts referred to this scenario as *"1000 DA → 4 usable lessons"* and *"N units created as usable entitlement."* That wording predates `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` Rev 1.3, which separated Entitlement Creation from Usability.

**This decision record uses the Rev 1.3 wording: "4 Lesson Entitlements created."** The earlier wording is **preserved in its source files and not overwritten.**

---

## 9. Sub-Threshold Contribution

### 9.1 The Rule

**A contribution below Unit Value does NOT create entitlement under this decision.**

Example (illustrative — MAS-specific):

```
Financial Contribution = 100 DA
Unit Value             = 218.75 DA

Family 1:  100 < 218.75  →  NOT SUFFICIENT
```

**Therefore GQ-PE-1 does not authorize entitlement creation for this case.**

### 9.2 What Is Preserved

| Item | Status |
|------|--------|
| Family 1 predicate | Unchanged — the sub-threshold case fails the predicate |
| Sub-threshold contribution as a financial fact | **Preserved** — a contribution below Unit Value may remain a valid financial contribution (PP-DEC-1 / PP-DEC-3) while failing the Sufficiency Predicate |
| PC-DEC-4 = D (NO MINIMUM PAYMENT THRESHOLD) | **Preserved** — no universal minimum-payment **acceptance** rule is created. GQ-PE-1 defines an entitlement-qualification outcome, not a payment-acceptance rule. |

### 9.3 What Remains OPEN

> **The treatment of the sub-threshold financial contribution remains OPEN governance.**

**This decision does NOT decide:**

- where or how the sub-threshold amount is **stored**;
- whether it is **owned** by any bounded context in a particular way;
- whether it **later contributes to another qualification event**;
- the accounting, reporting, or reconciliation treatment of the amount.

These items remain OPEN under §18 unless already governed elsewhere. **No new rule is created here.**

### 9.4 Distinction Preserved

| Concept | Definition | Status |
|---------|-----------|--------|
| **Monetary Remainder** | Computation output of PC-DEC-3 — a residue arising where complete units are extracted | Governed by PC-DEC-3 |
| **Sub-threshold Financial Contribution** | A Financial Contribution whose amount is **less than Unit Value** | Treatment **OPEN** |

**These are distinct concepts and are not conflated by this decision.**

---

## 10. Accumulated Contribution

### 10.1 Preserved Decisions

| Decision | Value | Status |
|----------|-------|--------|
| **SD-026-D-1** | **C — ACCUMULATED CONTRIBUTION** | **UNCHANGED** |
| **MP-1** | **B — CUMULATIVE CONTRIBUTION** | **UNCHANGED** |

Therefore: multiple financial contributions allocated to the **same Financial Basis** may form the **governed accumulated contribution** evaluated under the existing governance.

### 10.2 The Accumulated Case Under This Decision

Where multiple contributions together satisfy the Family 1 predicate, the **accumulated contribution** is the evaluated quantity. GQ-PE-1's permission applies to the qualification result of that accumulated contribution.

**Illustrative (MAS-specific):** 500 DA + 500 DA = 1000 DA accumulated → `1000 >= 218.75` → SUFFICIENT → Entitlement Creation permitted.

### 10.3 Explicit Limits

> **Do NOT create a new Payment Allocation model.**

> **Do NOT decide complete multi-payment allocation semantics.**

| Not Decided by This Document |
|------------------------------|
| Any new allocation model or aggregate |
| The complete semantics of multi-payment allocation |
| Allocation ordering, timing, or sequencing rules |
| Whether a later contribution updates or replaces created entitlement (**GQ-PE-6 — OPEN**) |
| Multi-period allocation (**OPEN**) |
| Prepayment allocation (**OPEN**) |

**SD-026-D-3 = D (ALLOCATION-DRIVEN) is preserved and is not extended or reinterpreted here.**

---

## 11. CANCELLED Disqualifier

### 11.1 Preserved Decision

| Decision | Value | Status |
|----------|-------|--------|
| **SD-026-D-4** | **B — DISQUALIFYING CONDITION ONLY** | **UNCHANGED** |

### 11.2 The Rule

**CANCELLED remains the disqualifying financial fact in Family 1.**

```
Financial Contribution >= Unit Value
        AND
no disqualifying fact (CANCELLED)
        →
SUFFICIENT
```

### 11.3 GQ-PE-1 Does Not Override This

| Statement |
|-----------|
| GQ-PE-1 does **not** override the CANCELLED disqualifier. |
| A contribution that satisfies the monetary threshold but carries a disqualifying fact is **NOT SUFFICIENT** and does **not** create entitlement. |
| No option or interpretation in this decision record creates an exception to SD-026-D-4. |

### 11.4 Disqualification ≠ Threshold Failure

| Case | Reason for NOT SUFFICIENT |
|------|---------------------------|
| Contribution below Unit Value | Monetary threshold not met |
| Contribution at or above Unit Value with a disqualifying fact | **Disqualifying condition present (SD-026-D-4)** |

**Both are NOT SUFFICIENT. They are distinct governance reasons and are not conflated here.**

---

## 12. Ownership Boundaries

| Concept | Owner | Source | Changed by This Decision? |
|---------|-------|--------|---------------------------|
| LessonEntitlement and its lifecycle (creation, consumption, carry-over, transfer) | **Enrollment** | ADR-046 §12, §19 | **NO** |
| The Sufficiency Predicate | **Enrollment** | PP-DEC-2 = C | **NO** |
| The entitlement-creation rule | **Enrollment** (owner/applier) | ADR-047 A1 / R-2 | **NO** |
| Entitlement Creation transition | **Enrollment** | ADR-046 | **NO** |
| Financial Contribution (financial fact) | **Finance** | PP-DEC-1 / PP-DEC-3 | **NO** |
| Monetary truth — paid and outstanding amounts | **Finance** | ADR-046 §12 | **NO** |
| Financial Basis (governed concept) | Governed concept | G-DEC-3 = A | **NO** |
| Amount, Unit Type, Unit Quantity configuration | **Group** | G-DEC-4 = B | **NO** |
| Applicable Financial Basis Version identification mechanism | **Technical Design** (not governance) | Rev 1.2 / Rev 1.3 | **NO** |

**No ownership boundary is moved, created, or removed by this decision.**

---

## 13. Relationship to ADR-046

| Aspect | Content |
|--------|---------|
| ADR-046 status | **RATIFIED — ARCHITECTURE BOARD APPROVED (2026-09-14)** — **UNCHANGED** |
| Owned by Enrollment | Lesson Entitlement and its lifecycle, including entitlement balance, consumption, carry-over, and transfer semantics |
| ADR-046 §19 | *"Enrollment BC owns Lesson Entitlement and its lifecycle…"* |
| ADR-046 §13 | *"…The exact authoritative financial fact that permits entitlement creation is a downstream decision."* |
| Effect of GQ-PE-1 on ADR-046 | **None.** GQ-PE-1 fills a downstream gap identified by ADR-046 §13/§14/§16; it does not amend ADR-046. |
| Ownership moved | **NO** |

**Record:** ADR-046 §13 defers the *"exact authoritative financial fact that permits entitlement creation."* GQ-PE-2 supplies the sufficiency condition; **GQ-PE-1 supplies the partial-contribution permission**. Neither modifies ADR-046.

---

## 14. Relationship to ADR-047

| Decision | Value | Status |
|----------|-------|--------|
| SD-026-A | **A1 — APPROVED** — Group configuration is the governed input; Enrollment owns and applies the entitlement-creation rule | **UNCHANGED** |
| SD-026-B | **B1 — APPROVED** — there is NO universal mathematical formula converting payment amount into lesson-session count | **UNCHANGED** |
| SD-026-C | **C1 — APPROVED** — payment amount does NOT mathematically derive entitlement session count; payment confirms the financial basis | **UNCHANGED** |
| SD-026-D | **D1 — APPROVED DEFERMENT** — deferred cases acknowledged | **UNCHANGED as a deferment vehicle**; the *partial payment → entitlement behaviour* sub-case is now answered by this decision (see §3.5) |

### 14.1 Business Rules Preserved

| Rule | Content (ADR-047 §6) | Status |
|------|----------------------|--------|
| R-1 | Entitlement count determined using the applicable Group session-configuration input for the relevant offering/period | **PRESERVED** |
| R-2 | Enrollment owns and applies the entitlement-creation rule; Group provides configuration inputs; Finance establishes authoritative financial facts | **PRESERVED** |
| R-4 | Payment amount confirms the financial basis for standard paid entitlement creation; it does not mathematically derive the session count | **PRESERVED** |
| R-10 | Standard paid entitlement requires an authoritative financial basis from Finance (SD-012) | **PRESERVED** |

### 14.2 Consistency Check Against SD-026-B and SD-026-C

| Check | Result |
|-------|--------|
| Does GQ-PE-1 introduce a universal price → session formula? | **NO** — B1 preserved |
| Does GQ-PE-1 derive session count from payment amount? | **NO** — C1 preserved; entitlement count comes from Group configuration input via the Enrollment rule |
| Does GQ-PE-1 alter the Group configuration boundary? | **NO** — A1 preserved |

### 14.3 ADR-047 Amended?

**NO.** ADR-047 is preserved in full. This decision records an outcome for a sub-case ADR-047 explicitly deferred.

---

## 15. Relationship to SD-026-D

| Sub-decision | Value | Status |
|--------------|-------|--------|
| SD-026-D-1 | **C — ACCUMULATED CONTRIBUTION** | **UNCHANGED** |
| SD-026-D-2 | **D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION** | **UNCHANGED** |
| SD-026-D-3 | **D — ALLOCATION-DRIVEN** | **UNCHANGED** |
| SD-026-D-4 | **B — DISQUALIFYING CONDITION ONLY** | **UNCHANGED** |
| MP-1 | **B — CUMULATIVE CONTRIBUTION** | **UNCHANGED** |

### 15.1 SD-026-D-2 Is the Load-Bearing Invariant

> "Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, **independently of the Sufficiency Predicate**. The resulting entitlement quantity **does not by itself establish sufficiency or usability**."

| Check | Result |
|-------|--------|
| Does GQ-PE-1 make Calculation depend on Sufficiency? | **NO** |
| Does GQ-PE-1 make Sufficiency depend on Calculation? | **NO** |
| Does GQ-PE-1 make the resulting entitlement quantity establish sufficiency? | **NO** |
| Does GQ-PE-1 make the resulting entitlement quantity establish usability? | **NO** |

**SD-026-D-2 is preserved without qualification.**

### 15.2 Relationship Statement

| Question | Governs | Status |
|----------|---------|--------|
| SD-026-D | The financial-contribution → entitlement **mapping** framework (accumulated, contribution-first, allocation-driven, disqualifier) | RESOLVED — unchanged |
| GQ-PE-2 | The **Sufficiency Predicate** | RATIFIED |
| GQ-PE-1 | The **Partial Entitlement Creation Policy** | RATIFIED (this decision) |

The three are complementary. This decision does not re-resolve any SD-026-D sub-decision.

---

## 16. Relationship to PC-DEC-3

| Aspect | Content |
|--------|---------|
| PC-DEC-3 | **FLOOR-WITH-MONETARY-REMAINDER** |
| Status | **RATIFIED — UNCHANGED** |

### 16.1 What PC-DEC-3 Governs

Where proportional calculation is enabled, complete units are extracted and the residue is preserved as a Monetary Remainder — no fractional entitlement.

```
Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)
Monetary Remainder              = Financial Contribution − (Complete Units × Unit Value)
```

### 16.2 What PC-DEC-3 Does Not Govern

| Not Governed by PC-DEC-3 |
|--------------------------|
| Whether Entitlement Creation occurs (that is Sufficiency + GQ-PE-1 + Enrollment policy) |
| Whether created entitlements are usable |
| The relationship of the Monetary Remainder to Usability (**GQ-PE-4 — OPEN**) |
| Storage or ownership of the Monetary Remainder (**OPEN**) |
| Whether the Monetary Remainder forms part of an Outstanding balance (Finance-governed; not defined here) |

### 16.3 Monetary Remainder ≠ Outstanding

| Concept | Nature | Owner |
|---------|--------|-------|
| **Monetary Remainder** | Computation output (PC-DEC-3) | Enrollment computation result |
| **Outstanding** | Finance-governed financial state | **Finance** |

**This decision does not define, restate, or imply Finance's outstanding-balance semantics.** *"Basis Amount − Contribution"* is **not** asserted as a governed formula by this document.

### 16.4 No Fractional Entitlement

Preserved: PC-DEC-3 produces complete units only. **No fractional entitlement is introduced by this decision.**

---

## 17. Explicit Non-Decisions

**This decision record decides ONLY GQ-PE-1 = Option A.** The following are explicitly **NOT decided**:

| # | Not Decided |
|---|-------------|
| N-1 | Any reopening, modification, or reinterpretation of GQ-PE-2 |
| N-2 | Any modification of the Family 1 predicate |
| N-3 | Any change to PC-DEC-1, PC-DEC-2, PC-DEC-3, or PC-DEC-4 |
| N-4 | Any change to PP-DEC-1, PP-DEC-2, or PP-DEC-3 |
| N-5 | Any change to G-DEC-1 through G-DEC-5 |
| N-6 | Any change to SD-026-D-1, SD-026-D-2, SD-026-D-3, SD-026-D-4, or MP-1 |
| N-7 | Any change to Decision 0 (PATH B) |
| N-8 | Any change to ADR-046 |
| N-9 | Any change to ADR-047 (A1 / B1 / C1 / D1) |
| N-10 | Any upgrade of Integration Contract §5.2.4 from Board-decision language to ratified governance |
| N-11 | Any Finance aggregate definition or redefinition |
| N-12 | Finance's outstanding-balance semantics |
| N-13 | Any Usability rule or policy |
| N-14 | Any Entitlement Balance semantics |
| N-15 | Any rule for SP-DEC-6 (Calculation > 0 while Sufficiency = FALSE) |
| N-16 | Any rule for SP-DEC-7 (Sufficiency = TRUE while Calculation = 0) |
| N-17 | Any resolution of GQ-PE-3 through GQ-PE-8 |
| N-18 | Any cap or overpayment rule |
| N-19 | Any storage, ownership, or accounting rule for the sub-threshold contribution |
| N-20 | Any storage or ownership rule for the Monetary Remainder |
| N-21 | Any refund, reversal, discount, or prepayment-allocation semantics |
| N-22 | Any multi-period allocation semantics |
| N-23 | Any bonus, trial/free, or manual adjustment path semantics |
| N-24 | Any multi-payment allocation model or complete allocation semantics |
| N-25 | Any debt-based attendance authorization rule |
| N-26 | Any financial-consequence rule for attendance on debt |
| N-27 | Any carry-over, transfer, or expiry change |
| N-28 | Any new governance concept, configuration concept, or G-DEC extension |
| N-29 | Any allocation-date, payment-date, or timestamp version-selection rule |
| N-30 | Any correction or rewrite of the provenance inconsistencies recorded in `I-004_GQ_PE1_DECISION_PREPARATION.md` §4.3 |
| N-31 | Any Technical Design authorization |
| N-32 | Any implementation authorization |

---

## 18. Remaining Governance Questions

**GQ-PE-1 is resolved by this decision. The following remain OPEN and are NOT closed by it.**

| # | Item | Status |
|---|------|--------|
| 1 | **SP-DEC-6** — Calculation > 0 while Sufficiency = FALSE | **OPEN** |
| 2 | **SP-DEC-7** — Sufficiency = TRUE while Calculation = 0 | **OPEN** |
| 3 | **GQ-PE-3** — Partial vs full-basis sufficiency relationship | **OPEN** |
| 4 | **GQ-PE-4** — Monetary Remainder and Usability | **OPEN** |
| 5 | **GQ-PE-5** — Outstanding vs Usability vs attendance authorization | **OPEN** |
| 6 | **GQ-PE-6** — Subsequent contribution: UPDATE existing entitlement vs NEW entitlement | **OPEN** |
| 7 | **GQ-PE-7** — How MAS 1750/8 becomes governed Group configuration | **OPEN** |
| 8 | **GQ-PE-8** — Entitlement Balance semantics | **OPEN** |
| 9 | Cap / overpayment | **OPEN** |
| 10 | Sub-threshold contribution treatment | **OPEN** |
| 11 | Monetary Remainder storage / ownership | **OPEN** |
| 12 | Refund / reversal | **OPEN** — SD-026-D deferred |
| 13 | Discount | **OPEN** — SD-026-D deferred |
| 14 | Multi-period allocation | **OPEN** |
| 15 | Prepayment allocation | **OPEN** — SD-026-D deferred |
| 16 | Bonus / trial / manual adjustment paths | **OPEN** — SD-026-D deferred |
| 17 | Debt-based attendance authorization | **OPEN — NOT GOVERNED** |
| 18 | Financial consequence of attendance on debt | **OPEN — NOT GOVERNED** |
| 19 | Usability policy | **OPEN** |
| 20 | Any remaining Integration Contract entitlement-creation governance dimension not resolved by GQ-PE-1 | **OPEN** |

### 18.1 Additional Items Preserved as Open

| Item | Status |
|------|--------|
| Integration Contract §16 #3 — entitlement-creation dimension | **NOT RESOLVED by GQ-PE-2 or GQ-PE-1** |
| Gate 1 status conflict (recorded in `I-004_GQ_PE1_DECISION_PREPARATION.md` §4.3, item P-5) | **UNRESOLVED — flagged, not corrected here** |
| Residual scope of the SP-DEC-1 decision as named in earlier artifacts | **NOT formally closed** |

### 18.2 Explicit Statement

> **GQ-PE-1 does NOT close every entitlement-creation governance question.**
>
> **GQ-PE-2 = Sufficiency Predicate.**
> **GQ-PE-1 = Partial Entitlement Creation Policy.**
> **These are complementary but distinct.**

---

## 19. Implementation Boundary

**IMPLEMENTATION AUTHORIZATION = NOT AUTHORIZED**

### 19.1 Explicitly Not Authorized

| # | Not Authorized |
|---|----------------|
| 1 | Source code |
| 2 | Schema |
| 3 | Database |
| 4 | Migrations |
| 5 | API |
| 6 | UI |
| 7 | Tests |
| 8 | LessonEntitlement implementation |
| 9 | Payment calculation implementation |
| 10 | Proportional calculation implementation |
| 11 | Sufficiency Predicate implementation |
| 12 | Monetary Remainder storage implementation |
| 13 | Attendance behaviour |
| 14 | Debt authorization |
| 15 | Automatic payment workflows |
| 16 | Technical Design |

### 19.2 Required Precedent to Implementation

> **A separate Technical Design / implementation authorization gate is required.**

The gate must be explicitly authorized. This decision does not constitute, initiate, or imply that authorization.

### 19.3 Standing Basis

| Source | Verbatim |
|--------|----------|
| ADR-046 §16 | `Implementation details — NOT YET — Requires separate authorization` |
| ADR-046 closing | `ADR-046 RATIFIED — ARCHITECTURE BOARD APPROVED. No implementation was performed.` |
| ADR-047 §15 | `No implementation authorized` / `No code modified` |
| Integration Contract §19 item 26 | `No implementation authorization is granted by this decision.` |
| Integration Contract §24 | `This proposal does NOT authorize Technical Design.` |

### 19.4 Effect of the MAS Illustrative Scenario on Authorization

The `1000 DA → 4 units + 125 DA → 4 Lesson Entitlements created` chain in §8 is a **governed semantic outcome**, not an implementation artifact. **It authorizes nothing.**

---

## 20. Preservation Verification

### 20.1 Verification of the Eighteen Required Checks

| # | Check | Result |
|---|-------|--------|
| 1 | GQ-PE-2 remains RATIFIED and unchanged | ✅ **CONFIRMED** |
| 2 | GQ-PE-1 is now formally recorded as OPTION A | ✅ **CONFIRMED** |
| 3 | Family 1 remains unchanged | ✅ **CONFIRMED** |
| 4 | Calculation remains independent | ✅ **CONFIRMED** |
| 5 | Entitlement Creation remains distinct from Usability | ✅ **CONFIRMED** |
| 6 | PC-DEC-3 remains floor-with-monetary-remainder | ✅ **CONFIRMED** |
| 7 | PC-DEC-4 remains no universal minimum-payment acceptance rule | ✅ **CONFIRMED** |
| 8 | SD-026-D-1..D-4 remain unchanged | ✅ **CONFIRMED** |
| 9 | MP-1 remains unchanged | ✅ **CONFIRMED** |
| 10 | ADR-046 remains unchanged | ✅ **CONFIRMED** |
| 11 | ADR-047 remains unchanged | ✅ **CONFIRMED** |
| 12 | Decision 0 remains PATH B | ✅ **CONFIRMED** |
| 13 | No unrelated governance question is closed | ✅ **CONFIRMED** — see §18 |
| 14 | No existing source artifact is modified | ✅ **CONFIRMED** — see §20.2 |
| 15 | No code/schema/API/UI/migration/test change occurs | ✅ **CONFIRMED** |
| 16 | Implementation remains NOT AUTHORIZED | ✅ **CONFIRMED** |
| 17 | 1750 DA / 8 lessons remains MAS-specific, not universal | ✅ **CONFIRMED** — see §8.1 |
| 18 | 1000 DA → 4 units + 125 DA remains the illustrative semantic outcome under the selected policy and is not an implementation artifact | ✅ **CONFIRMED** — see §8.3, §8.4 |

### 20.2 Decisions Preserved — Full Register

| Decision | Value | Preserved? |
|----------|-------|------------|
| Decision 0 | **PATH B** | ✅ Unchanged |
| ADR-046 | Enrollment owns LessonEntitlement | ✅ Unchanged |
| ADR-047 SD-026-A | **A1** | ✅ Unchanged |
| ADR-047 SD-026-B | **B1** | ✅ Unchanged |
| ADR-047 SD-026-C | **C1** | ✅ Unchanged |
| ADR-047 SD-026-D | **D1** (deferment vehicle) | ✅ Unchanged |
| SD-026-D-1 | **C — ACCUMULATED CONTRIBUTION** | ✅ Unchanged |
| SD-026-D-2 | **D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION** | ✅ Unchanged |
| SD-026-D-3 | **D — ALLOCATION-DRIVEN** | ✅ Unchanged |
| SD-026-D-4 | **B — DISQUALIFYING CONDITION ONLY** | ✅ Unchanged |
| MP-1 | **B — CUMULATIVE CONTRIBUTION** | ✅ Unchanged |
| PC-DEC-1 | **C** | ✅ Unchanged |
| PC-DEC-2 | **B** | ✅ Unchanged |
| PC-DEC-3 | **FLOOR-WITH-MONETARY-REMAINDER** | ✅ Unchanged |
| PC-DEC-4 | **D — NO MINIMUM PAYMENT THRESHOLD** | ✅ Unchanged |
| PP-DEC-1 | **MODEL-C** | ✅ Unchanged |
| PP-DEC-2 | **C** | ✅ Unchanged |
| PP-DEC-3 | **C** | ✅ Unchanged |
| G-DEC-1 | **C** | ✅ Unchanged |
| G-DEC-2 | **B** | ✅ Unchanged |
| G-DEC-3 | **A** | ✅ Unchanged |
| G-DEC-4 | **B** | ✅ Unchanged |
| G-DEC-5 | **A** | ✅ Unchanged |
| **GQ-PE-2** | **FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** | ✅ **RATIFIED — UNCHANGED** |
| **GQ-PE-1** | **OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT** | ✅ **RATIFIED BY THIS DOCUMENT** |

### 20.3 Files Modified by This Document

| File | Modified? |
|------|-----------|
| `I-004_GQ_PE1_DECISION_PREPARATION.md` | **NO** |
| `I-004_GQ_PE2_DECISION_RECORD.md` | **NO** |
| `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | **NO** |
| `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` | **NO** |
| `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | **NO** |
| `I-004_SP_DECISION_1_PREPARATION.md` | **NO** |
| `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | **NO** |
| `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | **NO** |
| `I-004_SD026-D_DECISION_RECORD.md` | **NO** |
| `I-004_DECISION_0.md` | **NO** |
| `governance/ADR-046_*.md`, `governance/ADR-047_*.md` | **NO** |
| `governance/STUDY_DUES_*` | **NO** |
| Source code, tests, migrations, schema, API, UI | **NO** |
| **This file (new)** | **CREATED — additive only** |

### 20.4 Integration Contract §5.2.4 — Provenance Status Preserved

| Field | Value |
|-------|-------|
| Instrument | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` §5.2.4 |
| Document status | **BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL** |
| Approval record | `Decision \| [TO BE APPROVED / REJECTED / DEFERRED]` |
| Treatment by this document | **Cited as Board-decision language. NOT upgraded to ratified governance.** |
| Existing approved/recorded language | **PRESERVED as written** |
| Silent upgrade performed | **NO** |

Recorded for completeness, without upgrading its status: §5.2.4 states that the relevant financial facts *"do not themselves define the sufficiency condition"* and that the exact sufficiency condition *"remains subject to separate governance."* It also states: *"No numeric threshold is introduced."* — GQ-PE-1 does not introduce a numeric **payment-acceptance** threshold; the Family 1 Unit Value is an **entitlement-qualification** value ratified under GQ-PE-2.

Also preserved: §16 #3 (`OPEN / NOT DECIDED` → **RESOLVED BY GQ-PE-2**, per the GQ-PE-2 Decision Record §12), whose **entitlement-creation dimension remains unresolved** (§18.1).

### 20.5 Terminology Verification

| Check | Result |
|-------|--------|
| Required terminology used | ✅ Financial Contribution · Financial Basis · Applicable Financial Basis Version · Unit Value · Sufficiency Predicate · Calculation · Calculated Entitlement Quantity · Entitlement Creation · Usability · Outstanding · Monetary Remainder |
| Automatic entitlement asserted from a payment amount | ✅ **NOT asserted** |
| Automatic session count asserted from a payment amount | ✅ **NOT asserted** |
| Sufficiency equated with Usability | ✅ **NOT asserted** |
| Sufficiency equated with Entitlement Creation | ✅ **NOT asserted** |
| Calculation result treated as establishing Sufficiency | ✅ **NOT asserted** |
| A Finance aggregate asserted as current | ✅ **NOT asserted** |
| Outstanding given a governed formula | ✅ **NOT asserted** |
| Allocation-date / payment-date / timestamp version-selection wording introduced | ✅ **NOT introduced** |
| New governance or configuration concept created | ✅ **NOT created** |

### 20.6 Semantic Invariant Verification

| Invariant | Result |
|-----------|--------|
| `Calculation ≠ Sufficiency ≠ Entitlement Creation ≠ Usability` | ✅ Preserved |
| `Sufficiency → Entitlement Creation → Usability` sequence | ✅ Preserved |
| Calculation evaluated independently of Sufficiency | ✅ Preserved |
| Sufficiency does not alter the calculation result | ✅ Preserved |
| Calculation result does not establish Sufficiency | ✅ Preserved |
| Entitlement Creation governed by applicable Enrollment policy | ✅ Preserved |
| Entitlement Creation ≠ Usability | ✅ Preserved |
| Monetary Remainder ≠ Outstanding | ✅ Preserved |
| Sub-threshold Financial Contribution ≠ Monetary Remainder | ✅ Preserved |
| CANCELLED remains the disqualifying fact | ✅ Preserved |

---

## 21. Decision History

### 21.1 Provenance Chain

| Step | Artifact | Outcome |
|------|----------|---------|
| 1 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` (Rev 1.1) | Established the business semantics; raised GQ-PE-1…GQ-PE-10; classified 1750 DA / 8 lessons as MAS-specific |
| 2 | `I-004_SP_DECISION_1_PREPARATION.md` (Rev 1.1) | Prepared SP-DEC-1; classified Model A coherent, Model B excluded, Model C not decision-ready |
| 3 | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` (Rev 1.0) | Prepared GQ-PE-1 and GQ-PE-2 as a coupled package; Options A/B/C at §7.2 |
| 4 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Rev 1.0 → 1.3) | Validated Family 1; established the parallel model; separated Entitlement Creation from Usability; Classification A |
| 5 | `I-004_GQ_PE2_DECISION_RECORD.md` (Rev 1.0, 2026-10-03) | **GQ-PE-2 RATIFIED = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** |
| 6 | `I-004_GQ_PE1_DECISION_PREPARATION.md` (Rev 1.0, 2026-10-03) | Prepared GQ-PE-1 standalone; classified Option A as **SEMANTICALLY COHERENT** and a candidate; recorded eight preserved provenance inconsistencies (P-1…P-8); selected nothing |
| 7 | **`I-004_GQ_PE1_DECISION_RECORD.md` (Rev 1.0, 2026-10-03)** | **GQ-PE-1 RATIFIED = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT** |

### 21.2 Decision Chronology

| Date | Event |
|------|-------|
| 2026-09-14 | ADR-046 and ADR-047 ratified — Enrollment owns LessonEntitlement; SD-026-A/B/C approved; SD-026-D deferred |
| 2026-09-15 | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` established — Project Owner = Operative Architecture Authority |
| 2026-09-20 | Decision 0 = PATH B selected |
| 2026-09-21 | Business semantics proposal and SP-DEC-1 preparation issued |
| 2026-09-25 | GQ-PE-1 / GQ-PE-2 coupled decision preparation issued |
| **2026-10-03** | **GQ-PE-2 RATIFIED = FAMILY 1** (decided first) |
| **2026-10-03** | **GQ-PE-1 RATIFIED = OPTION A** (this decision) |

**Note on ordering:** GQ-PE-2 was decided **before** GQ-PE-1. The earlier coupled-preparation dependency map recorded the opposite order. This is recorded as a **decision-ordering change**; the earlier artifact is **preserved unmodified**.

### 21.3 Decision Status Ledger After This Record

| Question | Status |
|----------|--------|
| GQ-PE-2 | **RATIFIED = FAMILY 1** |
| **GQ-PE-1** | **RATIFIED = OPTION A** |
| SP-DEC-6 | OPEN |
| SP-DEC-7 | OPEN |
| GQ-PE-3 … GQ-PE-8 | OPEN |
| GQ-PE-9, GQ-PE-10 | OPEN |
| Items 9–20 of §18 | OPEN |

### 21.4 Revision History of This Document

| Rev | Date | Change |
|-----|------|--------|
| 1.0 | 2026-10-03 | Original decision record — records the Project Owner's explicit selection of GQ-PE-1 = Option A (Partial Contribution Creates Entitlement). Records the formal rule, its relationship to the ratified GQ-PE-2 Family 1 predicate, the Entitlement Creation and quantity boundaries, the MAS-specific illustrative scenario, the sub-threshold and accumulated-contribution boundaries, ownership boundaries, and the explicit non-decision and open-question sets. **No implementation authorized. No source artifact modified. No unrelated governance question closed.** |

---

**Document version:** 1.0
**Author:** Governance Decision Record Agent
**Date:** 2026-10-03
**Document Type:** Governance Decision Record
**Decision ID:** GQ-PE-1
**Decision:** **OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT**
**Status:** **RATIFIED / DECIDED BY PROJECT OWNER**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Source:** `I-004_GQ_PE1_DECISION_PREPARATION.md` (Revision 1.0)
**Related decision:** GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD (RATIFIED — unchanged)
**Implementation Authorization:** **NOT AUTHORIZED**
**Existing governance decisions modified by this document:** NONE
**Source artifacts modified by this document:** NONE
**Code / schema / API / UI / migrations / tests modified by this document:** NONE
**Next action:** Project Owner reviews the remaining OPEN governance questions in §18. A separate Technical Design / implementation authorization gate is required before any implementation.
