# I-004 — GQ-PE-6 Quantity Basis Decision Preparation

**Document Type:** Governance Decision Preparation
**Revision:** **1.1**
**Status:** **`GOVERNANCE DECISION PREPARATION — PRE-DECISION`**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** **NOT AUTHORIZED**
**Technical Design Authorization:** **NOT AUTHORIZED**
**Created:** 2026-10-08
**Revised:** 2026-10-08
**Subject:** Preparation of the Project Owner decision on the Quantity Basis used to determine the calculated entitlement quantity for a subsequent Financial Contribution

---

## 1. Status Declaration

### 1.1 Status

> ### **`GOVERNANCE DECISION PREPARATION — PRE-DECISION`**

This artifact **prepares** a Project Owner decision. **It does not make one.**

### 1.2 What This Artifact May Decide

> ### **NOTHING.**

### 1.3 Revision History

| Rev | Date | Change | Impact |
|---|---|---|---|
| **1.0** | 2026-10-08 | Original preparation | — |
| **1.1** | 2026-10-08 | ### **MATHEMATICAL CORRECTION** | See below |

#### 1.3.1 Rev 1.1 — Mathematical Correction

> ### **Defect corrected. Rev 1.0 defined Option A's remainder inconsistently with Option A's unit formula.**

| Field | Value |
|---|---|
| **Defect** | Rev 1.0 defined Option A as `N_A = Σ floor(cᵢ/UV)` **and** `R_A = (Σ cᵢ) mod UV` |
| **Why inconsistent** | `(Σcᵢ) mod UV` is the **post-conversion** residual — it presupposes that accumulated remainders have been **converted into units**, which is **Option B's** behaviour. Option A, by contrast, computes units **per contribution** and does not convert |
| **Consequence in Rev 1.0** | Every remainder figure for Option A was **understated**, and the claims that the options' remainders are identical were **wrong** |
| **Correction** | Option A's remainder is now `R_A = Σ rᵢ` where `rᵢ = cᵢ − floor(cᵢ/UV)·UV` — the **accumulated remainder, NOT converted**. Option B's `R_B = (Σ cᵢ) mod UV` is unchanged |
| **Corrected relationship** | `N_B − N_A = k` and `R_A − R_B = k · UV`, where `k = floor(Σ rᵢ / UV)` |
| **Impact on the options' semantic distinction** | ### **NONE — the distinction is preserved and now stated precisely**: A leaves accumulated remainders unconverted; B converts them |
| **Impact on the scenario results** | Option A remainders revised in **S1, S2, S4, S5** (0 → 218.75) and **S7** (31.25 → 250). Option B results and all unit counts **unchanged**. **S3 and S6 unchanged** |
| **Impact on the analysis** | Four claims were corrected: "residual remainder is always identical"; "options differ only in unit count"; "A and B preserve the same monetary remainder"; and the corresponding readiness grounds. The claim "options differ only when crossings occur" **survived** |
| **New finding exposed** | ### **Option A's remainder may equal or exceed one Unit Value** — `R_A ≥ UV` in S1, S2, S4, S5, S7. Whether PC-DEC-3 requires a **proper** remainder is `OPEN — NOT GOVERNED` (§14.4a; Q-QB-40 … Q-QB-42) |
| **Impact on governance status** | ### **NONE.** No option selected; GQ-PE-6 OPEN; GQ-PE-8 OPEN; no dependency created; no source artifact modified; implementation and Technical Design remain `NOT AUTHORIZED` |
| **Governance questions** | **39 → 42** (Q-QB-40, Q-QB-41, Q-QB-42 added) |
| **Sections affected** | §8.2, §8.3, §8.6, §12.1, §12.2–§12.8, §12.9, §12.10, §13.2, §14.3, §14.4, §14.4a *(new)*, §14.6, §19 (Q-QB-15, Q-QB-16, Q-QB-40–42, counts), §20.3, §20.4, §21.3, §23.1 |

> **The correction is a mathematical repair, not a governance change. No decision was made, unmade, or altered by it.**

### 1.4 Prohibited in This Artifact

| # | Not done |
|---|---|
| 1 | select Option A |
| 2 | select Option B |
| 3 | select Option C |
| 4 | recommend or rank any option |
| 5 | decide entitlement lifecycle |
| 6 | reopen the Identity Anchor decision |
| 7 | reopen GQ-PE-1, GQ-PE-2, MP-1, or SD-026-D |
| 8 | decide UPDATE / NEW / REPLACE |
| 9 | decide GQ-PE-8 |
| 10 | decide remainder storage, ownership, or conversion |
| 11 | create a new Payment Allocation model |
| 12 | create a new lifecycle rule |
| 13 | create a new business rule |
| 14 | modify any source artifact |
| 15 | authorize Technical Design |
| 16 | authorize implementation |

### 1.5 Gap Discipline

> **Where the corpus does not establish a semantic fact, this artifact writes:**
>
> ### `OPEN — NOT GOVERNED`
>
> **No gap is filled by inference, general architectural knowledge, or assumption.**

### 1.6 Corpus Re-Reading Disclosure — Mandatory

> ### **This preparation re-read the primary source texts and records a correction to a prior characterization.**

**Prior artifacts** recorded the quantity basis as `OPEN — NOT GOVERNED`, on the basis that C-4's phrase *"from the Accumulated Contribution"* might *"describe the then-current input"* rather than govern the subsequent calculation.

**On re-reading the primary texts**, three governed sources state more than that characterization credited:

| Source | Verbatim | Status |
|---|---|---|
| **C-4** | *"The governed computation of entitlement quantity **from the Accumulated Contribution** and the applicable Group configuration (unit type, unit quantity, amount)."* | Concept definition |
| **SD-026-D-1** | *"Enrollment subsequently evaluates **the accumulated financial contribution** under its governed entitlement policy."* | ### **SELECTED / CLOSED** |
| **SD-026-D-2** | *"**Accumulated financial contribution** may be evaluated by Enrollment's governed entitlement policy, **including proportional calculation where institutionally enabled**, independently of the Sufficiency Predicate."* | ### **SELECTED / CLOSED** |

> **This is disclosed because it changes the evidentiary weight bearing on the options. It is a correction to a prior characterization, not a change to any source, and not a selection of an option.**
>
> **The disclosure does not select an option. It records that the corpus says more about this question than earlier artifacts recorded.**

---

## 2. Decision Question

### 2.1 The Question

> ### **"When a subsequent Financial Contribution is received for the same Enrollment / Subject, what contribution basis is used to determine the calculated entitlement quantity?"**

### 2.2 Scope of the Question

| In scope | Out of scope |
|---|---|
| The **input** to the quantity calculation for a subsequent contribution | The lifecycle consequence of that quantity |
| The **contribution basis** selected for that input | Balance representation |
| | Entitlement creation, update, or replacement |
| | Consumption, carry-over, version, or period mechanics |

### 2.3 The Mandatory Limitation

> ### **This is a QUANTITY BASIS decision only.**
>
> ### **Do NOT decide entitlement lifecycle.**

### 2.4 The Question's Position in the Governed Pipeline

```
Finance records contribution
        ↓
Finance allocates to the relevant Financial Basis      (SD-026-D-3)
        ↓
Accumulation                                          (MP-1; SD-026-D-1)
        ↓
┌───────────────────────────────────────────────┐
│  QUANTITY BASIS  —  which figure is the input │  ←  THIS DECISION
└───────────────────────────────────────────────┘
        ↓
Calculation — floor with monetary remainder           (C-4; PC-DEC-3)
        ↓
Sufficiency — Family 1 predicate                      (GQ-PE-2; E6)
        ↓
Entitlement Creation / Lifecycle                      (GQ-PE-6 — OPEN)
        ↓
Usability
```

> **The Quantity Basis decision sits between Accumulation and Calculation. It does not reach Lifecycle.**

### 2.5 Why the Question Exists

The calculation is defined as being computed **from a contribution figure**. When there is **one** contribution, there is one figure and no question. When there are **multiple** contributions to the same Financial Basis, **two distinct figures are available**:

| Available figure | Definition |
|---|---|
| **The newly allocated contribution** | The contribution received in the current event |
| **The accumulated contribution** | The sum of all contributions allocated to the relevant Financial Basis |

> **The corpus does not merely leave the choice unstated — it uses the word "Accumulated" in the definition of Calculation (C-4) and in two SELECTED / CLOSED decisions (SD-026-D-1, SD-026-D-2). This is the central evidentiary fact of this preparation.**

---

## 3. Decision Authority

| Field | Value |
|---|---|
| **Decision Authority** | **Project Owner — Operative Architecture Authority** |
| **Authority basis** | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| **Decision to be made** | The Quantity Basis for the calculated entitlement quantity |
| **Status of that decision** | ### **NOT MADE** |

### 3.1 Authority Boundary

This preparation **supports** the Project Owner's decision. **It does not exercise that authority.**

### 3.2 Ownership of the Decision

The Calculation concept is owned by **Enrollment (entitlement policy)** — C-4. The decision therefore sits inside the **Enrollment** boundary.

---

## 4. Scope

### 4.1 In Scope

| # | In scope |
|---|---|
| 1 | The definition and comparison of the three candidate Quantity Bases |
| 2 | The relationship of each candidate to MP-1 |
| 3 | The relationship of each candidate to SD-026-D-1 / D-2 / D-3 |
| 4 | Scenario analysis across the mandated seven scenarios |
| 5 | Remainder behaviour under each candidate |
| 6 | Consumption interaction |
| 7 | Financial Basis version interaction |
| 8 | Allocation interaction |
| 9 | The four required semantic invariant checks |
| 10 | Decision readiness of each candidate |
| 11 | The governance questions required for readiness |

### 4.2 Out of Scope

Decision · lifecycle · balance · remainder storage · remainder ownership · remainder conversion · allocation mechanics · version mechanics · carry-over · implementation · Technical Design.

> **Remainder storage, ownership, transfer, expiration, and conversion timing are expressly OUT OF SCOPE (§7 of the mandate).**

---

## 5. Fixed Baseline

**Preserved exactly. Not reopened.**

### 5.1 Identity Anchor

> ### **D — ENROLLMENT / SUBJECT**
>
> **"The governed identity anchor of a Lesson Entitlement is the applicable Enrollment / Subject context."**
>
> **Status: DECIDED / RATIFIED BY PROJECT OWNER — 2026-10-08.**

### 5.2 GQ-PE-2 — Family 1 Sufficiency Predicate

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
```

**RATIFIED.**

### 5.3 GQ-PE-1

> A qualifying partial Financial Contribution may create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

**RATIFIED.**

### 5.4 MP-1

> Payments allocated to the same Financial Basis are **accumulated** as a governed financial contribution.

**DECIDED (MP-1 = B).**

### 5.5 SD-026-D

| Decision | Content | Status |
|---|---|---|
| **D-1** | **C — ACCUMULATED CONTRIBUTION** | ### **SELECTED / CLOSED** |
| **D-2** | **D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION** | ### **SELECTED / CLOSED** |
| **D-3** | **D — ALLOCATION-DRIVEN** | ### **SELECTED / CLOSED** |
| **D-4** | **B — DISQUALIFYING CONDITION ONLY** | ### **SELECTED / CLOSED** |

### 5.6 PC-DEC-3

> **Floor-with-Monetary-Remainder.** Fractional entitlement → complete units + monetary remainder.

**RATIFIED.** PC-DEC-1 = C **CONFIGURABLE-PER-INSTITUTION** — RATIFIED.

### 5.7 G-DEC-1..5

**All unchanged.**

### 5.8 Decision 0

> **Decision 0 = PATH B.**

### 5.9 Current Open Status

| Item | Status |
|---|---|
| **GQ-PE-6** | ### **OPEN** |
| **UPDATE** | ### **NOT SELECTED** |
| **NEW** | ### **NOT SELECTED** |
| **REPLACE** | ### **NOT SELECTED** |
| **GQ-PE-8** | ### **OPEN** |
| **GQ-PE-6 → GQ-PE-8** | ### **SOFT** |

### 5.10 The Mandatory Semantic Separation

```
Financial Contribution
   ≠
Accumulated Contribution
   ≠
Calculation
   ≠
Sufficiency
   ≠
Entitlement Creation
   ≠
Usability
```

```
Quantity
   ≠
Balance
   ≠
Consumption History
   ≠
Identity
```

### 5.11 The Mandatory Non-Collapse

> ### **This preparation MUST NOT collapse: `Quantity Basis → Lifecycle Model`.**

---

## 6. Identity Anchor Constraint

### 6.1 The Anchor — Recorded, Not Reopened

> ### **D — ENROLLMENT / SUBJECT.**

**The Identity Anchor decision is not reopened by this artifact.**

### 6.2 Prohibited Substitutions

> **The following must NOT be used as a replacement identity anchor:**

| # | Not an identity anchor |
|---|---|
| 1 | Payment |
| 2 | Financial Contribution |
| 3 | Accumulated Contribution |
| 4 | Financial Basis |
| 5 | Creation Event |

**Each remains `NOT identity anchor by the Identity Anchor decision`.**

### 6.3 The Constraint on This Decision

> ### **A Quantity Basis decision must NOT become an Identity decision.**

**The anchor remains the Enrollment / Subject context regardless of which contribution basis is selected.**

### 6.4 The Specific Risk to Guard

| Risk | Statement |
|---|---|
| **Identity leakage** | Option B uses the accumulated contribution as a **calculation input**. Using a financial figure as an input does **not** make it an identity. **The anchor is unaffected.** |
| **Conflation risk** | Because the accumulated figure is **also** the sufficiency predicate's input (**E6**), Option B creates a surface on which the figure could be **mistaken** for the object. **This is recorded as a risk, not a violation.** |
| **Guard** | The standing prohibition from the ratified anchor: **the financial accumulation boundary must not determine the entitlement object boundary.** |

### 6.5 Status

> **Identity Anchor: `RESOLVED — D — Enrollment / Subject`, unchanged by this preparation.**

---

## 7. MP-1 Constraint

### 7.1 What MP-1 Establishes

> **"Payments allocated to the same Financial Basis are accumulated as a governed financial contribution."**

| Established by MP-1 |
|---|
| Payments are **accumulated** |
| The accumulation is **scoped to the Financial Basis** |
| The accumulated result is a **governed financial contribution** |

### 7.2 The Mandatory Boundary

> ### **Do NOT automatically infer: "therefore Calculation MUST always use accumulated contribution."**

> ### **That would be an additional semantic step.**

**MP-1 is a financial accumulation invariant. It establishes the existence and scope of a financial figure. It does not, by itself, state that Calculation consumes that figure.**

### 7.3 The Precise Separation

> ### **Financial accumulation ≠ Calculation input basis.**

| Layer | Governed by | What it determines |
|---|---|---|
| **Financial accumulation** | **MP-1**; **SD-026-D-1** | Which payments are summed, against which Financial Basis |
| **Calculation input basis** | — | Which figure Calculation floors |

> **The two layers are distinct. That they are distinct is the entire reason a Quantity Basis decision is required.**

### 7.4 What MP-1 Does For Each Candidate

| Candidate | MP-1's relationship |
|---|---|
| **A — INCREMENTAL** | **Permitted, not excluded.** MP-1 does not prohibit evaluating an individual contribution. MP-1 is **silent** on the Calculation input. **However** — MP-1 means that under Option A the **accumulated figure exists and is governed** while the calculation does not use it. Whether that is permissible or excluded is **not stated by MP-1**. |
| **B — ACCUMULATED** | **Supported as a premise, not mandated as a use.** MP-1 establishes the figure Option B consumes. MP-1 does not itself require Option B — the requirement, if any, comes from **C-4** and **SD-026-D-1 / D-2** (§7.6). |
| **C — GOVERNED HYBRID** | **Permitted, not excluded.** A hybrid may select either basis at governed points. MP-1 is silent. |

### 7.5 What MP-1 Leaves Open

> ### **MP-1 leaves the Calculation input basis `OPEN — NOT GOVERNED`.**

**MP-1 answers "what is accumulated". It does not answer "what is calculated from".**

### 7.6 The Additional Corpus Evidence — Separately Attributed

> **The following is NOT part of MP-1. It is recorded separately because the mandate requires the MP-1 boundary to be respected.**

| Source | Text | Bearing |
|---|---|---|
| **C-4** | *"The governed computation of entitlement quantity **from the Accumulated Contribution** and the applicable Group configuration…"* | Names the **Accumulated Contribution** as the computation source |
| **SD-026-D-1** | *"Enrollment subsequently evaluates **the accumulated financial contribution** under its governed entitlement policy"* | **SELECTED / CLOSED** |
| **SD-026-D-2** | *"**Accumulated financial contribution** may be evaluated … **including proportional calculation where institutionally enabled**, independently of the Sufficiency Predicate."* | **SELECTED / CLOSED** — proportional calculation is expressly contemplated **on the accumulated** contribution |
| **SD-026-D-3** | *"For multiple payments, Enrollment evaluates the financial contribution **allocated by Finance to the relevant Financial Basis**. Enrollment does not use an **undifferentiated aggregate** of student or family payments."* | The aggregate must be **allocation-scoped to the basis**, not the incremental payment and not a global total |

> **Recorded as evidence bearing on the options. This is a finding about the corpus, not a selection.**

### 7.7 MP-1 Constraint — Summary

| Question | Answer |
|---|---|
| Does MP-1 **support** Option B? | It supports B's **premise** (the figure exists) |
| Does MP-1 **require** Option B? | ### **NO** |
| Does MP-1 **permit** Option A? | #**Not stated.** MP-1 neither permits nor excludes it |
| Does MP-1 **constrain** the sufficiency input? | Not by itself — **E6** constrains it to the accumulated total |
| Does MP-1 **leave open** the Calculation input? | ### **YES** |

---

## 8. Quantity Basis Definitions

### 8.1 Common Configuration

> **The MAS-specific example is used only as an illustrative configuration. Neither 1750 nor 8 is a universal EduNova value.**
>
> **INV-19 (RATIFIED):** *"1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula."*

| Field | Value |
|---|---|
| Financial Basis Amount | **1750 DA** |
| Unit Quantity | **8 units** |
| **Unit Value (UV)** | `1750 / 8` = **218.75 DA** |
| Proportional calculation | Enabled (**PC-DEC-1 = C**) |
| Rounding | Floor (**PC-DEC-3**) |

### 8.2 Option A — INCREMENTAL CONTRIBUTION

> ### **The quantity calculation for a subsequent contribution uses the newly allocated contribution independently.**

**Formal statement.** For contributions `c₁ … cₙ` allocated to the relevant Financial Basis, define the **per-contribution** unit count and remainder:

```
uᵢ  =  floor(cᵢ / UV)                    per-contribution units
rᵢ  =  cᵢ  −  uᵢ · UV                    per-contribution remainder,  0 ≤ rᵢ < UV
```

**Then Option A is:**

```
N_A  =  Σ uᵢ                              units, computed independently per contribution
R_A  =  Σ rᵢ                              accumulated remainder, NOT converted into units
```

> ### **Option A does NOT reduce `R_A` modulo `UV`.**
>
> ### **Consequently `R_A` may equal or exceed one Unit Value.**

**Reconciliation identity for Option A:**

```
N_A · UV  +  R_A  =  Σ cᵢ
```

**Illustrative example under Option A:**

| Event | Contribution | uᵢ | rᵢ |
|---|---|---|---|
| P1 | 1000 DA | **4** | **125 DA** |
| P2 | 750 DA | **3** | **93.75 DA** |
| **Total** | **Σcᵢ = 1750 DA** | **`N_A` = 7 units** | **`R_A` = 218.75 DA** |

**Check:** `7 × 218.75 + 218.75 = 1531.25 + 218.75 = 1750 DA` ✅

> ### **The accumulated remainder is 218.75 DA — exactly one Unit Value — and it is left UNCONVERTED.**

**The mandate's illustrative example:**

| Event | Contribution | Calculation |
|---|---|---|
| P1 | 1000 DA | `floor(1000 / 218.75)` = **4 units** + **125 DA** remainder |
| P2 | 750 DA | `floor(750 / 218.75)` = **3 units** + **93.75 DA** remainder |

> **Do NOT decide whether those 3 units become a NEW entitlement, UPDATE an existing entitlement, or anything else.**
>
> **This option is only about the calculation input.**

### 8.3 Option B — ACCUMULATED CONTRIBUTION

> ### **The quantity calculation uses the accumulated allocated contribution applicable to the relevant Financial Basis.**

**Formal statement.**

```
N_B  =  floor( (Σ cᵢ) / UV )
R_B  =  (Σ cᵢ)  −  N_B · UV              equivalently:  (Σ cᵢ) mod UV
```

> ### **Option B DOES reduce the remainder modulo `UV`.**
>
> ### **Consequently `0 ≤ R_B < UV` always.**

**Equivalence — recorded explicitly.** Because `Σcᵢ = UV · Σuᵢ + Σrᵢ`:

```
R_B  =  (Σ cᵢ) mod UV  =  (Σ rᵢ) mod UV
```

> **Option B's remainder is the accumulated remainder `Σrᵢ` reduced modulo `UV`. The difference `Σrᵢ − R_B` is exactly the money Option B converts into units.**

**Reconciliation identity for Option B:**

```
N_B · UV  +  R_B  =  Σ cᵢ
```

**The mandate's illustrative example:**

| Event | Contribution | Accumulated |
|---|---|---|
| P1 | 1000 DA | 1000 DA |
| P2 | 750 DA | **1750 DA** |
| Calculation | | `floor(1750 / 218.75)` = **8 units** + **0 DA** remainder |

> **Do NOT decide whether the result updates an existing entitlement, creates a new entitlement, or replaces anything.**

### 8.4 Option C — GOVERNED HYBRID

> ### **A governed policy explicitly determines when calculation uses incremental contribution and when it uses accumulated contribution.**

> ### **Do NOT invent the hybrid rule.**

**What a hybrid would need to specify:**

| # | Required specification |
|---|---|
| 1 | The **trigger** that selects incremental or accumulated |
| 2 | Whether the trigger is a **governed concept** or a policy choice |
| 3 | **Who owns** the rule (Enrollment policy / institution / Group configuration) |
| 4 | Whether the rule is **deterministic** — the same inputs always select the same basis |
| 5 | Whether the rule may be **retroactive** |
| 6 | Whether the rule may **vary per Group** (cf. G-DEC-1/G-DEC-2 configurability) |
| 7 | Whether the rule may **vary per institution** (cf. PC-DEC-1 configurability) |
| 8 | Whether the rule may **vary over time** |

### 8.5 The Structural Difference Between the Options

> ### **Option A produces deltas. Option B produces totals.**

| Option | Output shape per invocation |
|---|---|
| **A** | A **per-contribution** unit count — a delta |
| **B** | A **whole-accumulation** unit count — a total |

> **This is a factual description of the two operations. It is not a lifecycle determination (§17).**

### 8.6 The Exact Relationship Between the Options — Analytical Result

> **This result is derived from PC-DEC-3 (floor division) and is stated for precision. It is not a selection.**

**Let `c₁ … cₙ` be contributions allocated to the same Financial Basis, `UV` the Unit Value, `uᵢ = floor(cᵢ/UV)`, and `rᵢ = cᵢ − uᵢ·UV`. Define the number of remainder crossings:**

```
k  =  floor( Σ rᵢ  /  UV )          the number of complete Unit Values
                                     contained in the accumulated remainder
```

**Then the exact relationship between the two options is:**

```
N_B  =  N_A  +  k

R_A  =  Σ rᵢ                        (unconverted)
R_B  =  Σ rᵢ  −  k · UV             (converted)

therefore

R_A  −  R_B  =  k · UV
```

**Consequences:**

| # | Consequence |
|---|---|
| **1** | **The unit counts differ by exactly `k`** — the number of remainder crossings. **`N_A ≤ N_B` always**, and the difference equals the number of times the accumulated per-contribution remainders reach or exceed one Unit Value. |
| **2** | **The monetary remainders are NOT identical.** They differ by exactly `k · UV` — precisely the money that Option B converts into `k` units and Option A leaves unconverted. |
| **3** | **Both options reconcile to the same total.** `N_A · UV + R_A = N_B · UV + R_B = Σ cᵢ`. **Total money is conserved under both; the options differ only in how the total is SPLIT between units and unconverted remainder.** |
| **4** | **Where no crossing occurs (`k = 0`), the options are numerically identical** — same units, same remainder. |
| **5** | **Under Option A, `R_A` may equal or exceed `UV`** — it is not reduced modulo `UV`. Under Option B, `R_B < UV` always. |

> ### **Because `N · UV + R = Σ cᵢ` is invariant, the unit count and the unconverted remainder are two views of the same quantity: increasing the units by one necessarily decreases the unconverted remainder by exactly one Unit Value.**

> ### **The Quantity Basis decision is therefore precisely a decision about whether accumulated fractional remainders become entitlement units — and, equivalently, about how much of the allocated total is held as unconverted remainder.**

**Verified exactly against the scenarios in §12. The identity `R_A − R_B = k · UV` holds in all seven.**

---

## 9. Option A Analysis

### 9.1 Semantic Character

Option A treats each allocated contribution as an **independent calculation input**. Each contribution yields its own complete-unit count and its own monetary remainder.

### 9.2 What Option A Preserves

| Preserved | Basis |
|---|---|
| Floor-with-monetary-remainder | **PC-DEC-3** — applied per contribution |
| Calculation ≠ Sufficiency | The calculation is computed without the sufficiency verdict — **SD-026-D-2** satisfied |
| Allocation-scoped input | Each contribution is the **allocated** contribution — **SD-026-D-3** honoured |
| Financial accumulation ≠ identity | The financial figure is not treated as the object — the anchor is unaffected |

### 9.3 What Option A Does Not Satisfy — The Accumulated Residual

> **Under Option A, the monetary remainder accumulates across contributions but is never itself converted into units by the calculation.**

**S1 demonstration:**

| Event | Units | Remainder |
|---|---|---|
| P1 = 1000 | 4 | 125 DA |
| P2 = 750 | 3 | 93.75 DA |
| **Total** | **7 units** | **218.75 DA** |

> **The student has paid the full 1750 DA basis. Option A yields 7 units, and 218.75 DA — exactly one Unit Value — is left as monetary remainder.**
>
> **Whether a further unit is ever entitled from that remainder is `OPEN — NOT GOVERNED`.**

**This is Option A's defining residual question:**

> ### **Does an accumulated remainder convert to an entitlement unit — and if so, when and under whose governance?**

| Related item | Status |
|---|---|
| Remainder **preservation** | **GOVERNED** — PC-DEC-3 |
| Remainder **conversion to units** | ### `OPEN — NOT GOVERNED` |
| Remainder **storage / ownership / transfer / expiration** | ### **OUT OF SCOPE** by mandate |

### 9.4 Option A's Evidentiary Position

| Consideration | Finding |
|---|---|
| Corpus sources naming Option A as the calculation input | ### **NONE** |
| C-4 | Defines Calculation as *"from the **Accumulated** Contribution"* — **does not name the incremental contribution** |
| SD-026-D-1 / D-2 | Name the **accumulated** financial contribution as the evaluated object — ### **SELECTED / CLOSED** |
| SD-026-D-3 | *"Enrollment does not use an undifferentiated aggregate"* — **constrains the accumulation's scope, and does not require per-payment evaluation** |
| E6 scope | E6's *"individual payments are NOT independently evaluated"* is **scoped to the qualification predicate** — it does **not** by its terms reach Calculation |

> **Recorded factually. Option A has no corpus source naming it, and it would require reconciling with C-4's definitional wording.**

### 9.5 The Conflict Test for Option A

| Test | Result |
|---|---|
| Does Option A violate a **ratified invariant**? | ### **NO — not established** |
| Is Option A **in tension** with C-4's definitional wording? | ### **YES — recorded** |
| Is that tension **resolved** by the corpus? | ### **NO** |
| Would Option A **applied to the sufficiency predicate** violate E6? | ### **YES** — but Option A as scoped to **Calculation only** does not |

> **Whether C-4's definitional wording *excludes* Option A is `OPEN — NOT GOVERNED`.**
>
> **Option A is therefore NOT classified as `CONFLICTED WITH RATIFIED INVARIANT`. It is recorded as carrying an unresolved conflict test.**

### 9.6 Option A — Additional Governance Required

| # | Required governance |
|---|---|
| 1 | **Cross-contribution remainder conversion** — whether 218.75 DA of accumulated remainder ever yields a unit |
| 2 | **Under-count tolerance** — whether a holding of 7 against a completed basis of 8 is acceptable |
| 3 | **Reconciliation with C-4** — whether *"from the Accumulated Contribution"* permits a per-contribution input |
| 4 | **Reconciliation with SD-026-D-1 / D-2** — whether those decisions permit a non-accumulated calculation input |

---

## 10. Option B Analysis

### 10.1 Semantic Character

Option B treats the **accumulated allocated contribution** as the single calculation input. Each calculation produces a **whole-accumulation** unit count.

### 10.2 What Option B Preserves

| Preserved | Basis |
|---|---|
| Floor-with-monetary-remainder | **PC-DEC-3** |
| Calculation ≠ Sufficiency | The floor is computed **without reference to the sufficiency verdict** — **SD-026-D-2** satisfied (*"independently of the Sufficiency Predicate"*) |
| Allocation-scoped input | The accumulation is **scoped to the relevant Financial Basis** — **SD-026-D-3** honoured; no undifferentiated aggregate is used |
| Financial accumulation ≠ identity | The figure is an **input**, not an identity — the anchor is unaffected |
| Accumulation as a governed financial fact | **MP-1**; **SD-026-D-1** |

### 10.3 The Corpus Support for Option B

> **Recorded as a finding about the corpus. It is not a selection.**

| Source | Status | Text |
|---|---|---|
| **C-4** | Concept definition | *"The governed computation of entitlement quantity **from the Accumulated Contribution** and the applicable Group configuration…"* |
| **SD-026-D-1** | ### **SELECTED / CLOSED** | *"Enrollment subsequently evaluates **the accumulated financial contribution** under its governed entitlement policy; accumulation itself does not automatically establish entitlement sufficiency or usability."* |
| **SD-026-D-2** | ### **SELECTED / CLOSED** | *"**Accumulated financial contribution** may be evaluated by Enrollment's governed entitlement policy, **including proportional calculation where institutionally enabled**, independently of the Sufficiency Predicate."* |
| **SD-026-D-2** (*"What this means"*) | ### **SELECTED / CLOSED** | *"Enrollment evaluates the accumulated financial contribution under its entitlement policy"* · *"Proportional calculation (where institutionally enabled per PC-DEC-1) may be applied"* |
| **SD-026-D-3** | ### **SELECTED / CLOSED** | *"For multiple payments, Enrollment evaluates the financial contribution **allocated by Finance to the relevant Financial Basis**."* |
| **E6** | GOVERNED (predicate scope) | *"the accumulated total is the input to the qualification predicate"* |

**Observed reading.** Of the three candidates, **Option B is the only one named by any governed source**, and it is named by four — one definitional and three decided — with **SD-026-D-2** expressly contemplating **proportional calculation applied to the accumulated contribution** and **SD-026-D-3** expressly framing the case as one of **multiple payments**.

> **Of the three candidates, Option B is the only one named by any governed source. This is a finding about the corpus. It is neither a ranking nor a selection.**

### 10.4 Option B's Language — Permissive, Not Mandating

> ### **SD-026-D-2 uses permissive language: *"may be evaluated."***

| Question | Finding |
|---|---|
| Does SD-026-D-2 **mandate** that Calculation use the accumulated figure? | ### **NO** — *"may"* |
| Does it **contemplate and permit** it? | ### **YES** |
| Does it **exclude** the incremental reading? | ### **NOT STATED** |
| Does C-4's definitional wording **mandate** it? | C-4 states the computation **is** *"from the Accumulated Contribution"* — **definitional**, and stronger than permissive; whether it is **exclusionary** is `OPEN — NOT GOVERNED` |

> **The corpus's support for Option B is substantial. Whether it is *permissive* or *mandating* — i.e. whether Option A is excluded — is `OPEN — NOT GOVERNED`, and that question is precisely what the Project Owner's decision would settle.**

### 10.5 What Option B Leaves Open

| # | Open under Option B | Status |
|---|---|---|
| 1 | **Cross-version accumulation** — does the accumulation span V1 and V2? | ### `OPEN — NOT GOVERNED` — **P-20**; **EL-DEC-4** `[D] OPEN` |
| 2 | **Cap / over-basis** — may the accumulated figure exceed the basis and yield more units than Unit Quantity? | ### `OPEN — NOT GOVERNED` — E8: *"Cap behavior is UNGOVERNED"* |
| 3 | **The lifecycle interface** — a total must be applied to entitlement state | **GQ-PE-6 — OPEN** (§17) |
| 4 | **Re-computation determinism** — whether a re-run may differ from a prior run if the accumulation changed | `OPEN — NOT GOVERNED` |
| 5 | **Whether a prior output is restated when the accumulation grows** | `OPEN — NOT GOVERNED` |

### 10.6 Option B — Additional Governance Required

| # | Required governance |
|---|---|
| 1 | **Cross-version accumulation** — whether the accumulation is version-scoped |
| 2 | **Cap / over-basis behaviour** when the accumulated figure exceeds the Basis Amount |
| 3 | **The lifecycle interface** — how a total is applied (GQ-PE-6) |
| 4 | **Restatement semantics** — whether a growing accumulation restates a prior result |
| 5 | Whether C-4's definitional wording is **exclusionary** of other bases |

---

## 11. Option C Analysis

### 11.1 Semantic Character

Option C is a **governed policy** that explicitly determines, at governed points, whether calculation uses the incremental or the accumulated contribution.

### 11.2 Why It Is Not Defined

> ### **No hybrid rule exists in the corpus.**

| Check | Result |
|---|---|
| Any source defining a trigger for basis selection | ### **NONE** |
| Any source defining ownership of such a rule | ### **NONE** |
| Any source defining whether such a rule is deterministic | ### **NONE** |
| Any source contemplating a hybrid | ### **NONE** |

> **The mandate requires that the hybrid rule NOT be invented. It is not invented here.**

### 11.3 What Would Make Option C Decision-Ready

| # | Required governance |
|---|---|
| 1 | **The trigger** — what selects incremental vs accumulated |
| 2 | **Trigger ownership** — Enrollment policy, institution policy, or Group configuration |
| 3 | **Determinism** — the same inputs must always select the same basis, or the calculation is not reproducible |
| 4 | **Retroactivity** — whether a rule change may alter a completed calculation |
| 5 | **Configurability** — whether the trigger may vary per Group (cf. G-DEC-1 / G-DEC-2) or per institution (cf. PC-DEC-1) |
| 6 | **The interaction with E6** — if the hybrid selected a **non-accumulated** basis for the **sufficiency predicate**, it would conflict with E6; the hybrid must therefore be **scoped to Calculation** |
| 7 | **The interaction with SD-026-D-2** — if the hybrid made the calculation depend on the **sufficiency verdict**, it would violate *"independently of the Sufficiency Predicate"* |
| 8 | **The interaction with C-4** — C-4 defines Calculation as *"from the Accumulated Contribution"*; a hybrid that sometimes uses the incremental figure would require reconciling with that definition |

### 11.4 The Hybrid's Structural Situations

**Two distinct hybrid forms exist. The corpus distinguishes neither.**

| Form | Semantic claim |
|---|---|
| **C-1 — Switched Hybrid** | A governed trigger selects one basis for a given situation; only one basis applies in any given case |
| **C-2 — Layered Hybrid** | One basis applies for part of the lifecycle and the other for another part (e.g., incremental at creation, accumulated thereafter) |

> **Both are recorded. Neither is selected.**

### 11.5 Option C's Evidentiary Position

| Consideration | Finding |
|---|---|
| Corpus support for a hybrid | ### **NONE** |
| Would a hybrid be **inconsistent** with C-4? | Only if it ever used a non-accumulated basis in a case C-4 covers — ### `OPEN — NOT GOVERNED` |
| Would a hybrid be **inconsistent** with SD-026-D-2? | Only if it made calculation depend on the sufficiency verdict — **avoidable by scope** |

### 11.6 Option C — Status

> ### **INSUFFICIENTLY DEFINED.**

**No hybrid rule exists; eight distinct governance items would be required to create one; and two structural forms are available without the corpus distinguishing them.**

> **Creating a hybrid would be creating a new lifecycle-adjacent governance rule. That is not within this preparation's authority.**

---

## 12. Scenario Matrix

### 12.1 Method

For each scenario, the **calculated units** and the **monetary remainder held** are recomputed **from the formulas** under Option A and Option B (§8.2, §8.3) — not copied from a prior table. Option C is not computable without a hybrid rule and is recorded as `NOT COMPUTABLE — RULE UNDEFINED`.

**Column meanings:**

| Column | Meaning |
|---|---|
| **A units** | `N_A = Σuᵢ` — units computed independently per contribution |
| **A rem.** | `R_A = Σrᵢ` — the **accumulated remainder, NOT converted**; **may be ≥ UV** |
| **B units** | `N_B = floor(Σcᵢ/UV)` |
| **B rem.** | `R_B = (Σcᵢ) mod UV` — **always `< UV`** |
| **Δ units** | `N_B − N_A = k` — the number of remainder crossings (§8.6) |
| **Δ rem.** | `R_A − R_B = k·UV` — the money Option B converts that Option A leaves unconverted |

**Every row is reconciled against `N · UV + R = Σ cᵢ`.**

### 12.2 S1 — P1 = 1000, no prior consumption, P2 = 750

| | Units | Remainder held | Per-contribution detail |
|---|---|---|---|
| **A** | **7** | **218.75** | `u₁ = 4, r₁ = 125` · `u₂ = 3, r₂ = 93.75` → `N_A = 7`, `R_A = 125 + 93.75 =` **218.75** *(NOT converted)* |
| **B** | **8** | **0** | `AC = 1750` → `floor(1750/218.75) = 8`; `R_B = 1750 − 8 × 218.75 =` **0** |
| **C** | ### NOT COMPUTABLE | — | Rule undefined |
| **Δ** | ### **1** | ### **218.75** | `k = floor(218.75 / 218.75) = 1` crossing · `R_A − R_B = 1 × 218.75 =` **218.75** |

**Reconciliation:** A → `7 × 218.75 + 218.75 = 1750` ✅ · B → `8 × 218.75 + 0 = 1750` ✅

> ### **Option A leaves exactly one Unit Value — 218.75 DA — sitting as unconverted remainder. Option B converts it into the 8th unit.**

### 12.3 S2 — P1 = 1000, 2 units consumed, P2 = 750

| | Units | Remainder held |
|---|---|---|
| **A** | **7** | **218.75** |
| **B** | **8** | **0** |
| **C** | ### NOT COMPUTABLE | — |
| **Δ** | ### **1** | ### **218.75** |

**Reconciliation:** A → `7 × 218.75 + 218.75 = 1750` ✅ · B → `8 × 218.75 + 0 = 1750` ✅

> **Consumption does not alter either calculation (§13.3).**

> ### **Analytical finding: consumption is not an input to Calculation under either option.**
>
> **S2's arithmetic is identical to S1's.** Consumption is governed as a **balance** operation (**C-8**; SD-015); the Calculation is *"sufficiency-independent"* (**SD-026-D-2**) and, on the present analysis, **consumption-independent** as well.
>
> **This separates the Quantity Basis decision from the consumption question entirely. How the resulting quantity interacts with the consumed balance is a lifecycle question (§13).**

### 12.4 S3 — P1 = 1000, P2 = 500

| | Units | Remainder | Detail |
|---|---|---|---|
| **A** | **6** | **187.50** | P1: 4 + 125 · P2: 2 + 62.50 · Σr = **187.50** |
| **B** | **6** | **187.50** | AC = 1500 → `floor(1500/218.75)` = 6, rem 187.50 |
| **C** | ### NOT COMPUTABLE | — | — |
| **Δ** | ### **0** | **0** | No crossing |

> **The options coincide — in both units and remainder.**

### 12.5 S4 — P1 = 1000, P2 = 500, P3 = 250

| | Units | Remainder held | Detail |
|---|---|---|---|
| **A** | **7** | **218.75** | `4 + 2 + 1 = 7` · `Σr = 125 + 62.50 + 31.25 =` **218.75** *(NOT converted)* |
| **B** | **8** | **0** | `AC = 1750` → `8`; `R_B = 1750 − 8 × 218.75 =` **0** |
| **C** | ### NOT COMPUTABLE | — | — |
| **Δ** | ### **1** | ### **218.75** | `k = 1` crossing · `R_A − R_B = 1 × 218.75 =` **218.75** |

**Reconciliation:** A → `7 × 218.75 + 218.75 = 1750` ✅ · B → `8 × 218.75 + 0 = 1750` ✅

### 12.6 S5 — P1 = 500, P2 = 500, P3 = 750

| | Units | Remainder held | Detail |
|---|---|---|---|
| **A** | **7** | **218.75** | `2 + 2 + 3 = 7` · `Σr = 62.50 + 62.50 + 93.75 =` **218.75** *(NOT converted)* |
| **B** | **8** | **0** | `AC = 1750` → `8`; `R_B = 1750 − 8 × 218.75 =` **0** |
| **C** | ### NOT COMPUTABLE | — | — |
| **Δ** | ### **1** | ### **218.75** | `k = 1` crossing · `R_A − R_B = 1 × 218.75 =` **218.75** |

**Reconciliation:** A → `7 × 218.75 + 218.75 = 1750` ✅ · B → `8 × 218.75 + 0 = 1750` ✅

### 12.7 S6 — P1 = 218.75, P2 = 218.75

| | Units | Remainder held | Detail |
|---|---|---|---|
| **A** | **2** | **0** | `1 + 1 = 2` · `Σr = 0 + 0 =` **0** |
| **B** | **2** | **0** | `AC = 437.50` → `floor(437.50/218.75) = 2`; `R_B =` **0** |
| **C** | ### NOT COMPUTABLE | — | — |
| **Δ** | ### **0** | ### **0** | `k = 0` — no crossing |

**Reconciliation:** A → `2 × 218.75 + 0 = 437.50` ✅ · B → `2 × 218.75 + 0 = 437.50` ✅

> **Each contribution equals exactly one Unit Value. The options coincide exactly, and no remainder arises.**
>
> **This is the Family 1 boundary case (E3).**

### 12.8 S7 — P1 = 1000, P2 = 1000

| | Units | Remainder held | Detail |
|---|---|---|---|
| **A** | **8** | ### **250** | `4 + 4 = 8` · `Σr = 125 + 125 =` **250** *(NOT converted — **and 250 > UV = 218.75**)* |
| **B** | **9** | **31.25** | `AC = 2000` → `floor(2000/218.75) = 9`; `R_B = 2000 − 9 × 218.75 =` **31.25** |
| **C** | ### NOT COMPUTABLE | — | — |
| **Δ** | ### **1** | ### **218.75** | `k = floor(250 / 218.75) = 1` crossing · `R_A − R_B = 1 × 218.75 =` **218.75** |

**Reconciliation:** A → `8 × 218.75 + 250 = 1750 + 250 = 2000` ✅ · B → `9 × 218.75 + 31.25 = 1968.75 + 31.25 = 2000` ✅

> ### **S7 is the case in which Option A's remainder EXCEEDS one Unit Value.**
>
> **`R_A = 250 DA` while `UV = 218.75 DA`. The remainder therefore contains one complete Unit Value plus 31.25 DA.**
>
> **Option A does not reduce it modulo `UV`; Option B does.**

**Numerical coincidence — recorded with its condition.** In S7, Option A's output (8 units, 250 DA remainder) coincides numerically with a **capped** accumulated reading (8 units, 250 DA residual). This coincidence is **scenario-specific**: it requires `Σuᵢ` to equal the cap. It is **not** a general equivalence between Option A and a capped Option B, and no cap rule is established here (E8: *"Cap behavior is UNGOVERNED"*).

> **This is the over-basis case.** The accumulated contribution (**2000 DA**) **exceeds** the Basis Amount (**1750 DA**).
>
> **Family 1 §10 E8, verbatim:** *"**Cap behavior is UNGOVERNED.** Neither capped nor uncapped is selected by this semantic check."*
>
> **Under a capped reading at Unit Quantity 8:** 8 units + **250 DA** residual. **Cap behaviour is `OPEN — NOT GOVERNED`.**
>
> **S7 is therefore an intersection of the Quantity Basis question with the ungoverned cap question. It is recorded as an intersection, not a dependency.**

### 12.9 Summary

| Scenario | Contributions | Σc | **A units** `N_A` | **A rem.** `R_A` | **B units** `N_B` | **B rem.** `R_B` | **Δ units** `k` | **Δ rem.** `k·UV` | A recon. | B recon. |
|---|---|---|---|---|---|---|---|---|---|---|
| **S1** | 1000, 750 | 1750 | **7** | ### **218.75** | **8** | **0** | **1** | **218.75** | 1750 ✅ | 1750 ✅ |
| **S2** | 1000, (consume 2), 750 | 1750 | **7** | ### **218.75** | **8** | **0** | **1** | **218.75** | 1750 ✅ | 1750 ✅ |
| **S3** | 1000, 500 | 1500 | **6** | 187.50 | **6** | 187.50 | **0** | **0** | 1500 ✅ | 1500 ✅ |
| **S4** | 1000, 500, 250 | 1750 | **7** | ### **218.75** | **8** | **0** | **1** | **218.75** | 1750 ✅ | 1750 ✅ |
| **S5** | 500, 500, 750 | 1750 | **7** | ### **218.75** | **8** | **0** | **1** | **218.75** | 1750 ✅ | 1750 ✅ |
| **S6** | 218.75, 218.75 | 437.50 | **2** | **0** | **2** | **0** | **0** | **0** | 437.50 ✅ | 437.50 ✅ |
| **S7** | 1000, 1000 | 2000 | **8** | ### **250.00** | **9** | **31.25** | **1** | **218.75** | 2000 ✅ | 2000 ✅ |

**Reconciliation columns** verify `N · UV + R = Σ cᵢ` for **both** options. **All seven scenarios reconcile under both options.**

**Scenarios analyzed: 7.**

### 12.10 The Matrix's Structural Finding

> ### **Total money is conserved under both options in every scenario — both reconcile to `Σ cᵢ`.**
>
> ### **The options differ in BOTH the unit count AND the remainder held unconverted, and only when accumulated remainders reach one Unit Value.**
>
> ### **`N_A ≤ N_B` and `R_A ≥ R_B` hold in every scenario, with `N_B − N_A = k` and `R_A − R_B = k · UV`.**

**Where the options coincide (S3, S6), the Quantity Basis decision is semantically inert. Where they diverge (S1, S2, S4, S5, S7), the decision determines exactly one unit per crossing.**

---

## 13. Consumption Interaction

### 13.1 The Mandated Scenario

```
P1 = 1000            →  4 units
2 units consumed     →  balance 2
P2 = 750
```

### 13.2 The Mathematical Comparison

| | Units from the calculation | Remainder held |
|---|---|---|
| **A** | **7** (4 + 3) | ### **218.75** |
| **B** | **8** | **0** |
| **Δ** | ### **1** | ### **218.75** |

**Reconciliation:** A → `7 × 218.75 + 218.75 = 1750` ✅ · B → `8 × 218.75 + 0 = 1750` ✅

### 13.3 The Key Finding

> ### **Consumption does not enter either calculation.**
>
> **S2's arithmetic (§12.3) is identical to S1's.** Both options compute the same result whether or not consumption occurred.

**Grounds:**

| # | Ground | Source |
|---|---|---|
| 1 | Calculation is *"sufficiency-independent"* | **SD-026-D-2** — SELECTED / CLOSED |
| 2 | Calculation is computed *"from the Accumulated Contribution and the applicable Group configuration"* — neither of which includes consumption | **C-4** |
| 3 | Consumption is defined as a **balance** operation on a record | **C-8**; SD-015 |
| 4 | Balance is *"a lifecycle STATE, **not a creation condition**"* | **C-8** |

> **The Quantity Basis governs what is computed. Consumption governs what remains. They operate on different inputs.**

### 13.4 What This Section Does Not Decide

> **This section does NOT decide whether the resulting quantity:**
>
> - **replaces** balance
> - **adds to** balance
> - **creates** another entitlement
> - **restores consumed** units

> ### **Those belong to Lifecycle Governance.**

### 13.5 The Boundary — Stated Precisely

| Question | Owner | Status |
|---|---|---|
| What figure does the calculation floor? | **Quantity Basis** | ### **THIS DECISION** |
| Does consumption affect that figure? | **Quantity Basis** | **NO — on the present analysis** |
| What happens to the resulting figure in relation to the balance? | **Lifecycle / GQ-PE-8** | ### `OPEN` |
| Could a lifecycle model restore consumed units? | **Lifecycle** | **SEMANTIC RISK — §17.4** |

### 13.6 The Purpose of This Section

> ### **The purpose is to expose consequences, not resolve them.**

---

## 14. Remainder Interaction

### 14.1 PC-DEC-3 — Preserved

> **Floor-with-Monetary-Remainder.** *"Fractional entitlement → complete units + monetary remainder."* RATIFIED (PC-DEC-1 = C CONFIGURABLE-PER-INSTITUTION, RATIFIED).

### 14.2 The Governing Rule

Where proportional calculation is enabled:

| Step | Rule |
|---|---|
| **1** | Complete units are calculated by **floor division** |
| **2** | The fractional monetary value is **preserved as monetary remainder** |

### 14.3 How Each Quantity Basis Affects the Resulting Quantity and Remainder

> **This is the only remainder analysis in scope (§7 of the mandate).**

| | Option A | Option B |
|---|---|---|
| **Where remainders arise** | Per contribution | Once, on the accumulated total |
| **Remainder held** | `R_A = Σ rᵢ` — **NOT reduced modulo `UV`** | `R_B = (Σ cᵢ) mod UV` — **always `< UV`** |
| **Conversion of accumulated remainders into units** | ### **NONE — remainders are left unconverted** | ### **FULL — `k = floor(Σrᵢ/UV)` units are created** |
| **Remainder equal?** | ### **NO — they differ by `k · UV`** | ### **NO — they differ by `k · UV`** |
| **Unit count** | Lower or equal | Higher or equal |
| **Total money conserved?** | ### **YES — `N_A·UV + R_A = Σcᵢ`** | ### **YES — `N_B·UV + R_B = Σcᵢ`** |
| **Where they differ** | Only at a remainder crossing (`k > 0`) | Only at a remainder crossing (`k > 0`) |
| **`R_A ≥ UV` possible?** | ### **YES** — in S1, S2, S4, S5 (`= UV`) and S7 (`> UV`) | **NO — never** |

### 14.4 The Precise Finding

> ### **The Quantity Basis decision does not place the total monetary value at risk.**
>
> ### **Both options conserve the allocated total: `N · UV + R = Σ cᵢ` in all seven scenarios.**
>
> ### **What the decision governs is the SPLIT of that total between complete entitlement units and monetary remainder held unconverted.**

**Stated as the decision's true shape:**

| The decision governs | The decision does not govern |
|---|---|
| Whether accumulated remainders convert into units | Whether the remainder is preserved at all — **both options retain it** |
| How many units result (`k`) | The **total** monetary value (`Σcᵢ` — conserved under both) |
| Consequently, how much money is held unconverted (`R_A − R_B = k · UV`) | Remainder **storage / ownership / transfer / expiration / conversion timing** |
| Whether the remainder may exceed one Unit Value | |

> ### **Because the total is conserved, the unit count and the unconverted remainder are two views of one quantity: one more unit means exactly one Unit Value less held as remainder.**

### 14.4a The Improper-Remainder Finding

> ### **Under Option A, the remainder may equal or exceed one Unit Value.**

**PC-DEC-3, verbatim:** *"Floor-with-Monetary-Remainder. Fractional entitlement → complete units + monetary remainder."*

| Reading | Consequence |
|---|---|
| If `"monetary remainder"` is a **proper remainder** — `0 ≤ R < UV` | Option A in S1, S2, S4, S5, S7 produces a remainder **outside** that range, because `R_A = Σrᵢ` is not reduced modulo `UV` |
| If `"monetary remainder"` is simply **the money not converted into units** | Option A is consistent — but then `R_A` is not a "fractional" value in the strict sense |

> ### **Whether PC-DEC-3's *"monetary remainder"* is required to be a proper remainder (`R < UV`) is `OPEN — NOT GOVERNED`.**

**Recorded as a governance question (§19, Q-QB-40). It is not resolved here, and no reading is selected.**

**A consequence of the improper remainder — recorded, not resolved.** An Option A remainder of `250 DA` (S7) or of exactly `218.75 DA` (S1, S2, S4, S5) is money that **already contains one complete Unit Value**. Whether that fact has any governance consequence — for PC-DEC-3's reading, for any later conversion, or for remainder ownership — is `OPEN — NOT GOVERNED`.

### 14.5 Explicitly Not Decided

> **Do NOT decide:**
>
> - remainder **storage mechanism**
> - remainder **ownership**
> - remainder **transfer**
> - remainder **expiration**
> - remainder **conversion timing**

**All five are OUT OF SCOPE.**

### 14.6 The Option A Residual Question — Recorded

> **Under Option A, a completed basis leaves its accumulated remainder unconverted (S1: 218.75 DA — exactly one Unit Value) with no corresponding unit.**
>
> **Whether that remainder ever converts to a unit is `OPEN — NOT GOVERNED`, and it is Option A's defining open question (§9.3).**
>
> **Under Option B the same remainder is converted: the crossing yields the 8th unit and leaves 0 DA.**

> **Related provenance: P-16** — *"Financial remainder **accumulation**"* vs PC-DEC-3 **preservation**. **Preserved as `UNRESOLVED`; not reconciled.**

---

## 15. Financial Basis Version Interaction

### 15.1 G-DEC-5 — Preserved

> **Pricing is effective-dated and versioned.**

### 15.2 The Governed Evaluation Principle — Preserved

> **The applicable Financial Basis version determines evaluation inputs.**

**F1-Q5, verbatim:** *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation."*

### 15.3 What This Preparation Does Not Decide

> **Do NOT decide:**
>
> - cross-version **accumulation**
> - cross-version **quantity aggregation**
> - **version as entitlement identity**
> - cross-version **carry-over**

### 15.4 The Version Question's Bearing on Quantity Basis

> **The version question bears on Quantity Basis directly — because it determines what the accumulated figure IS.**

| Question | Bearing | Status |
|---|---|---|
| **Does the accumulation span V1 and V2?** | Under Option B, determines the accumulated figure's value | ### `OPEN — NOT GOVERNED` |
| **May one accumulation contain contributions at different Unit Values?** | If yes, Option B's `floor(Σcᵢ / UV)` has **no single UV** | ### `OPEN — NOT GOVERNED` |
| **Is the accumulation version-scoped?** | If yes, Option B is computed per version | ### `OPEN — NOT GOVERNED` |
| **Under Option A, does each contribution use its own version's UV?** | F1-Q5 governs **per-contribution evaluation** — which aligns with Option A's structure | ### **GOVERNED for evaluation** — but see below |

### 15.5 The Analytical Point of Maximum Tension

> ### **Under Option B, if the accumulation spans a version boundary, there is no single Unit Value to divide by.**

**Illustration:**

| Version | Effective Period | Basis Amount | Unit Quantity | Unit Value |
|---|---|---|---|---|
| **V1** | 2026-09-01 → 2026-12-31 | 1750 DA | 8 | **218.75 DA** |
| **V2** | 2027-01-01 → | 2000 DA | 8 | **250 DA** |

| Case | Condition | Conspicuous feature |
|---|---|---|
| **V-scoped accumulation** | Contributions are accumulated per version | Option B is computed **once per version**; two calculations; the relationship between them is `OPEN — NOT GOVERNED` |
| **V-spanning accumulation** | Contributions are accumulated across versions | The divisor is **ambiguous** — no single UV applies — **and the corpus provides no rule** |

> **F1-Q5 governs the *evaluation of each contribution*. It does not state how contributions governed by different versions combine into a single accumulated figure for calculation.**
>
> **Recorded as `OPEN — NOT GOVERNED`.**

### 15.6 Related Register Items — Preserved

| Item | Status | Source |
|---|---|---|
| **EL-DEC-4:** *"Are existing entitlements affected by price changes?"* | ### **`[D] OPEN`** | G-DEC §9.4 |
| **G-DEC-3:** Financial Basis *"detailed structure… require subsequent governance"* | `OPEN` | G-DEC §4.3 |
| **G-DEC-5 Explicit Non-Decisions:** version retention policy · effective dating granularity | **NOT DECIDED** | G-DEC §4.5 |
| **P-20** | Governed version **evaluation** vs ungoverned version **identity** | **UNRESOLVED** |

> **These are recorded as OPEN GOVERNANCE QUESTIONS (§19).**

---

## 16. Allocation Interaction

### 16.1 SD-026-D-3 — Preserved

> **"For multiple payments, Enrollment evaluates the financial contribution allocated by Finance to the relevant Financial Basis. Enrollment does not use an undifferentiated aggregate of student or family payments. Finance allocation remains monetary truth; Enrollment applies the governed entitlement policy to the allocated financial fact."**

**SELECTED / CLOSED.**

### 16.2 The Constraint on Quantity Basis

> ### **Quantity Basis operates only on the governed allocated financial fact.**

| Constraint | Meaning |
|---|---|
| The input is **allocated** | Not the raw payment |
| The scope is the **relevant Financial Basis** | Not a student-level or family-level total |
| The aggregate must **not** be undifferentiated | The accumulation is basis-scoped |

### 16.3 What This Section Does Not Do

> **Do NOT create a new Payment Allocation model.**
>
> **Do NOT infer complete allocation mechanics.**

| Not created | Not inferred |
|---|---|
| A new allocation model | Partial-allocation mechanics |
| A new allocation rule | Allocation across multiple bases |
| An allocation identity | Allocation timing |

> **Allocation remains `Finance's monetary truth` (C-2), governed by SD-026-D-3.**

### 16.4 The Allocation Question's Bearing on Quantity Basis

| Question | Bearing | Status |
|---|---|---|
| Which contributions are in the accumulation? | Determines Option B's input | **Governed to the extent of SD-026-D-3** — basis-scoped, allocated |
| May a payment be allocated to multiple bases? | Determines whether one payment yields multiple accumulated figures | ### `OPEN — NOT GOVERNED` |
| Is allocation recorded per contribution? | Determines Option A's input granularity | ### `OPEN — NOT GOVERNED` |
| **Billing Account** scope | DEFERRED per the corpus | ### **DEFERRED** |
| **Payment Allocation** model | DEFERRED per the corpus | ### **DEFERRED** |

> **Recorded as `OPEN — NOT GOVERNED` where the corpus does not state a rule.**

---

## 17. Lifecycle Boundary

### 17.1 The Status — Preserved

> ### **UPDATE = NOT SELECTED**
> ### **NEW = NOT SELECTED**
> ### **REPLACE = NOT SELECTED**

| Item | Status |
|---|---|
| **GQ-PE-6** | ### **OPEN** |
| **Entitlement lifecycle** | ### **NOT DECIDED** |

### 17.2 The Prohibitions

> ### **Do NOT rank these.**
>
> ### **Do NOT recommend one.**
>
> ### **Do NOT infer one from Quantity Basis.**

### 17.3 The Independence Principle

> ### **A Quantity Basis can be selected independently of Lifecycle.**

**Grounds:**

| # | Ground |
|---|---|
| 1 | The Quantity Basis determines the **input figure** to a computation. The lifecycle determines **what happens to the object**. Different questions. |
| 2 | **Calculation ≠ Entitlement Creation** is a mandatory separation |
| 3 | **C-5 ≠ C-7** exists so that *"computed result would [not] automatically create entitlement without governed authorization"* |
| 4 | **GQ-PE-1 §6.3:** the authorization condition is *"the applicable Enrollment entitlement-creation policy — **not** the Calculation result"* |

### 17.4 The Interface Observation — Recorded, Not a Determination

> **The two decisions meet at an interface. The interface rule is not governed.**

| Option | Output shape | What a lifecycle model must accept |
|---|---|---|
| **A** | A **delta** (per-contribution units) | A model that consumes per-contribution increments |
| **B** | A **total** (whole-accumulation units) | A model that consumes a whole-accumulation figure — **or** an interface rule deriving a delta from two totals |

| Observation |
|---|
| **Neither option *requires* a particular lifecycle model.** |
| **Each option produces a differently-shaped output, and each lifecycle model consumes a differently-shaped input.** |
| **The rule that reconciles the shape — the interface rule — is `OPEN — NOT GOVERNED`.** |

> **This is an interface observation. It records that the two decisions meet, and that the meeting point is ungoverned. It does not select either.**
>
> **Whether the interface rule is part of GQ-PE-6 or a separate governance item is `OPEN — NOT GOVERNED`.**

### 17.5 The Lifecycle Risks That Are Not This Decision's

| Risk | Owner |
|---|---|
| Restoring consumed units through aggregate recalculation | **Lifecycle / Balance** — `SEMANTIC RISK — REQUIRING EXPLICIT GOVERNANCE` |
| Duplicate economic entitlement | **Lifecycle** |
| Loss of consumption history | **Lifecycle** |
| Replacement semantics | **Lifecycle** — REPLACE `INSUFFICIENTLY DEFINED` |

> **None of these is resolved, worsened, or created by the Quantity Basis decision.**

---

## 18. GQ-PE-8 Interaction

### 18.1 Status Preserved

> ### **GQ-PE-8 = OPEN**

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

### 18.3 Does Quantity Basis Create a Dependency Relevant to GQ-PE-8?

> **Identified only. No dependency is invented.**

| Question | Finding |
|---|---|
| Is there an **established edge** from Quantity Basis to GQ-PE-8? | ### **NO** — no source records one |
| Does Quantity Basis act as a **specification input** to GQ-PE-8's options? | ### **YES** — descriptively |

**Why it is an input, not a prerequisite:**

| # | Reason |
|---|---|
| 1 | GQ-PE-8's first formulation — *"Is Entitlement Balance a single cumulative number?"* — **can be answered without knowing the quantity basis** |
| 2 | GQ-PE-8's second formulation — *"Or is it tracked per-payment?"* — presupposes the **GQ-PE-6 lifecycle** answer, **not** the quantity basis |
| 3 | The quantity basis determines **what figure is computed**, not **how the balance is held** |

### 18.4 The One Bounded Observation

| Observation |
|---|
| Under **Option B**, the calculation's output is a **whole-accumulation figure**. If a balance were set to that figure, the accumulated financial contribution would determine the balance — the mechanism implicated in the consumed-unit restoration risk. |
| Under **Option A**, the calculation's output is a **per-contribution increment**, which does not produce a whole-accumulation figure directly. |

> **This is recorded as a *consequence of the output shape*, not as a dependency, and not as a determination.**
>
> **It does not create an edge in the dependency map. It does not reverse the existing edge. It does not decide GQ-PE-8.**

### 18.5 Prohibitions

> ### **This preparation does NOT decide GQ-PE-8.**
>
> ### **It does NOT invent a new dependency.**
>
> ### **It does NOT reverse `GQ-PE-6 → GQ-PE-8`.**

---

## 19. Governance Questions

> **These are questions. None is resolved here unless already explicitly governed.**

### A. Relationship to MP-1

| ID | Question | Status |
|---|---|---|
| **Q-QB-01** | Does MP-1's accumulation requirement extend to the Calculation input? | `OPEN — NOT GOVERNED` — MP-1 is silent |
| **Q-QB-02** | Is accumulating a financial figure the same as being required to calculate from it? | `OPEN — NOT GOVERNED` |
| **Q-QB-03** | Where is the boundary between *financial accumulation* and *Calculation input basis* formally recorded? | `OPEN — NOT GOVERNED` |

### B. Incremental vs Accumulated Calculation

| ID | Question | Status |
|---|---|---|
| **Q-QB-04** | Is C-4's *"from the Accumulated Contribution"* permissive, mandating, or exclusionary? | ### `OPEN — NOT GOVERNED` |
| **Q-QB-05** | Does SD-026-D-2's *"may be evaluated"* permit a non-accumulated calculation input? | `OPEN — NOT GOVERNED` |
| **Q-QB-06** | Is the incremental contribution a permissible calculation input? | `OPEN — NOT GOVERNED` |
| **Q-QB-07** | Which figure is the governed Calculation input for a subsequent contribution? | ### **THIS DECISION** |

### C. Repeated Contributions

| ID | Question | Status |
|---|---|---|
| **Q-QB-08** | How many calculations occur for a sequence of contributions? | `OPEN — NOT GOVERNED` |
| **Q-QB-09** | May a prior calculation's result be restated when a further contribution arrives? | `OPEN — NOT GOVERNED` |

### D. Consumption Before a Subsequent Contribution

| ID | Question | Status |
|---|---|---|
| **Q-QB-10** | Is consumption an input to Calculation under any basis? | **On the present analysis: `NO`** — but `OPEN — NOT GOVERNED` as a formal statement |
| **Q-QB-11** | Must the calculation be identical whether or not consumption occurred? | `OPEN — NOT GOVERNED` |
| **Q-QB-12** | Does consumption affect the accumulated contribution? | **GOVERNED — `NO`.** Consumption is a balance operation (C-8; SD-015) and is not a financial fact |

### E. Remainder Handling

| ID | Question | Status |
|---|---|---|
| **Q-QB-13** | Under Option A, does an accumulated remainder ever convert to a unit? | ### `OPEN — NOT GOVERNED` |
| **Q-QB-14** | Under Option A, is a holding of 7 against a completed basis of 8 acceptable? | `OPEN — NOT GOVERNED` |
| **Q-QB-15** | Is the remainder held identically under both options? | ### **DERIVED: NO** — they differ by `k · UV` (§8.6, §12.9) — **not ratified** |
| **Q-QB-16** | Is the total monetary value preserved identically under both options? | ### **DERIVED: YES** — both reconcile to `Σ cᵢ`; only the split differs — **not ratified** |
| **Q-QB-40** | Must PC-DEC-3's *"monetary remainder"* be a **proper remainder** (`R < UV`)? | ### `OPEN — NOT GOVERNED` — Option A produces `R_A ≥ UV` in S1, S2, S4, S5, S7 (§14.4a) |
| **Q-QB-41** | If a remainder may equal or exceed `UV`, is it still a *"monetary remainder"* in PC-DEC-3's sense? | ### `OPEN — NOT GOVERNED` |
| **Q-QB-42** | Does an improper accumulated remainder have any governance consequence for later conversion, ownership, or expiration? | ### `OPEN — NOT GOVERNED` |

### F. Financial Basis Version

| ID | Question | Status |
|---|---|---|
| **Q-QB-17** | Does the accumulation span a Financial Basis version boundary? | ### `OPEN — NOT GOVERNED` |
| **Q-QB-18** | If it spans, what Unit Value applies to `floor(Σcᵢ / UV)`? | ### `OPEN — NOT GOVERNED` — **no single UV applies** |
| **Q-QB-19** | May one calculation combine contributions at different Unit Values? | `OPEN — NOT GOVERNED` |

### G. Effective Dating

| ID | Question | Status |
|---|---|---|
| **Q-QB-20** | Which version's effective dates govern a contribution's Unit Value? | **GOVERNED by F1-Q5** — the version governing that contribution |
| **Q-QB-21** | Does a pricing change retroactively alter a completed calculation? | ### `OPEN — NOT GOVERNED` — **EL-DEC-4 `[D] OPEN`** |

### H. Allocation

| ID | Question | Status |
|---|---|---|
| **Q-QB-22** | Which contributions enter the accumulation? | **Governed to the extent of SD-026-D-3** — basis-scoped, allocated |
| **Q-QB-23** | May one payment be allocated to multiple Financial Bases? | `OPEN — NOT GOVERNED` |
| **Q-QB-24** | Is allocation recorded at per-contribution granularity? | `OPEN — NOT GOVERNED` — bears directly on Option A's input |

### I. Prepayment

| ID | Question | Status |
|---|---|---|
| **Q-QB-25** | How does a prepayment enter the accumulated contribution? | `OPEN — NOT GOVERNED` |
| **Q-QB-26** | Is a prepayment calculated on the accumulated basis or separately? | `OPEN — NOT GOVERNED` — **multi-period prepayment is a SD-026-D deferred sub-case** |

### J. Multiple Periods

| ID | Question | Status |
|---|---|---|
| **Q-QB-27** | Does the accumulation reset at a period boundary? | `OPEN — NOT GOVERNED` — **GD-1 OPEN** |
| **Q-QB-28** | May one accumulation span multiple periods? | `OPEN — NOT GOVERNED` |

### K. Carry-Over

| ID | Question | Status |
|---|---|---|
| **Q-QB-29** | Does carry-over affect the accumulated contribution? | **`NO` on the corpus** — carry-over is an entitlement operation, not a financial one |
| **Q-QB-30** | Does a carried-over balance participate in a subsequent calculation? | ### `OPEN — NOT GOVERNED` |

### L. Contribution Timing

| ID | Question | Status |
|---|---|---|
| **Q-QB-31** | Does the order of contributions affect the calculated quantity? | **DERIVED: under Option A, `NO`** (addition is commutative); **under Option B, `NO`**. **Not ratified.** |
| **Q-QB-32** | Is a contribution applied at receipt or at a governed evaluation point? | `OPEN — NOT GOVERNED` — cf. the accumulation-deferred candidate in the lifecycle preparation |

### M. Interaction With Lifecycle

| ID | Question | Status |
|---|---|---|
| **Q-QB-33** | Which lifecycle models consume a delta, and which a total? | ### `OPEN — NOT GOVERNED` |
| **Q-QB-34** | What is the interface rule reconciling the quantity output's shape with the lifecycle's input? | ### `OPEN — NOT GOVERNED` — **GQ-PE-6** |
| **Q-QB-35** | May a Quantity Basis be selected without selecting a lifecycle model? | ### **YES — the two decisions are independent** |

### N. Interaction With Balance

| ID | Question | Status |
|---|---|---|
| **Q-QB-36** | Is the calculated quantity also the balance? | ### **`NO`** — Quantity ≠ Balance; **C-8** |
| **Q-QB-37** | May a balance be set to the calculated quantity? | ### **GQ-PE-8 — OPEN** |

### O. Interaction With GQ-PE-8

| ID | Question | Status |
|---|---|---|
| **Q-QB-38** | Does Quantity Basis create a dependency on GQ-PE-8? | ### **NO** — no established edge (§18.3) |
| **Q-QB-39** | Is Quantity Basis a specification input to GQ-PE-8's options? | ### **YES — descriptively** (§18.3) |

### 19.1 Question Summary

| Group | Count |
|---|---|
| A — Relationship to MP-1 | **3** |
| B — Incremental vs accumulated | **4** |
| C — Repeated contributions | **2** |
| D — Consumption before subsequent contribution | **3** |
| E — Remainder handling | **7** |
| F — Financial Basis version | **3** |
| G — Effective dating | **2** |
| H — Allocation | **3** |
| I — Prepayment | **2** |
| J — Multiple periods | **2** |
| K — Carry-over | **2** |
| L — Contribution timing | **2** |
| M — Interaction with lifecycle | **3** |
| N — Interaction with balance | **2** |
| O — Interaction with GQ-PE-8 | **2** |
| ### **Total** | ### **42** |

**All 42 are recorded. None is resolved here.**

---

## 20. Decision Readiness

### 20.1 The Four Required Semantic Checks

> **Mandated. Each is tested explicitly.**

#### Check 1 — "Calculation ≠ Sufficiency"

| Option | Result |
|---|---|
| **A** | ### **PASSES** — the floor is computed without the sufficiency verdict. **SD-026-D-2** (*"independently of the Sufficiency Predicate"*) satisfied. |
| **B** | ### **PASSES** — the floor is computed without the sufficiency verdict. `floor(AC/UV)` does not consult `AC >= UV`. **SD-026-D-2** satisfied. **Conflation risk recorded:** both sufficiency and calculation consume the same figure (**E6**), creating a surface on which the two operations could be operationally merged. **Risk, not violation.** |
| **C** | ### **CONDITIONAL** — passes **only if** the hybrid does not make the calculation depend on the sufficiency verdict. A hybrid that selected its basis based on the sufficiency outcome would **violate SD-026-D-2**. |

#### Check 2 — "Quantity Basis ≠ Lifecycle"

| Option | Result |
|---|---|
| **A** | ### **PASSES** — a per-contribution input does not determine what happens to the object. **The delta shape is an output property, not a lifecycle rule.** |
| **B** | ### **PASSES** — a whole-accumulation input does not determine what happens to the object. **The total shape is an output property, not a lifecycle rule.** |
| **C** | ### **PASSES in principle** — a hybrid selects an input basis, not a lifecycle model. |

> **Interface caution recorded:** each option's output shape (delta vs total) must be reconciled with whichever lifecycle model is later selected. **The interface rule is `OPEN — NOT GOVERNED` (§17.4). The existence of an ungoverned interface is not a violation; it is an open item.**

#### Check 3 — "Financial Accumulation ≠ Entitlement Identity"

| Option | Result |
|---|---|
| **A** | ### **PASSES** — the accumulated figure is not the calculation input, and neither is an identity. |
| **B** | ### **PASSES** — the accumulated figure is a **calculation input**, not an identity. **The Identity Anchor remains D — Enrollment / Subject.** **Conflation risk recorded:** because Option B consumes the same figure that sufficiency consumes, the figure's role is prominent; the risk is that it be **mistaken** for the object. **Mitigated by the standing prohibition** from the ratified anchor (§6.4). **Risk, not violation.** |
| **C** | ### **PASSES in principle** |

#### Check 4 — "Quantity ≠ Balance"

| Option | Result |
|---|---|
| **A** | ### **PASSES** — the option determines a quantity; the balance is separate. **C-8**. |
| **B** | ### **PASSES** — the option determines a quantity; the balance is separate. **However:** because Option B's output is a whole-accumulation figure, the temptation to **set** the balance to it is structurally present. **That is GQ-PE-8's question, not this decision's.** **Risk, not violation.** |
| **C** | ### **PASSES in principle** |

### 20.2 Check Summary

| Check | A | B | C |
|---|---|---|---|
| **Calculation ≠ Sufficiency** | PASSES | PASSES *(conflation risk)* | CONDITIONAL |
| **Quantity Basis ≠ Lifecycle** | PASSES | PASSES | PASSES |
| **Financial Accumulation ≠ Entitlement Identity** | PASSES | PASSES *(conflation risk)* | PASSES |
| **Quantity ≠ Balance** | PASSES | PASSES *(conflation risk)* | PASSES |

> ### **No candidate violates a ratified invariant as stated.**

### 20.3 Option A — INCREMENTAL CONTRIBUTION

**Classification:** ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE**

| Ground |
|---|
| **Arithmetically coherent** — floor per contribution under PC-DEC-3 |
| **Preserves** Calculation ≠ Sufficiency, Quantity Basis ≠ Lifecycle, Financial Accumulation ≠ Identity, Quantity ≠ Balance |
| **Conserves the allocated total** — `N_A · UV + R_A = Σ cᵢ` in all seven scenarios (§12.9) |
| **Leaves accumulated remainders unconverted** — `R_A = Σ rᵢ`, which may be `≥ UV` (§8.2, §14.4a) |
| **Differs from Option B in both unit count and unconverted remainder** by exactly `k` and `k · UV` respectively (§8.6) |
| **No corpus source names it** as the Calculation input |
| **In tension** with C-4's definitional wording (*"from the Accumulated Contribution"*) — **whether that wording excludes it is `OPEN — NOT GOVERNED`** |
| **Defining open question:** a completed basis leaves exactly one Unit Value stranded as money with no corresponding unit (S1) — **whether that remainder ever converts is `OPEN — NOT GOVERNED`** |
| **Requires 4 additional governance items** (§9.6) |

> **Option A is recorded as carrying an unresolved conflict test. It is not classified as `CONFLICTED WITH RATIFIED INVARIANT`.**

### 20.4 Option B — ACCUMULATED CONTRIBUTION

**Classification:** ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE**

| Ground |
|---|
| **Arithmetically coherent** — a single floor on the accumulated total under PC-DEC-3 |
| **Preserves** all four required semantic checks |
| **Conserves the allocated total** — `N_B · UV + R_B = Σ cᵢ` in all seven scenarios (§12.9) |
| **Converts accumulated remainders into units** — `k = floor(Σrᵢ/UV)` units, leaving `R_B < UV` (§8.3) |
| **Differs from Option A in both unit count and unconverted remainder** by exactly `k` and `k · UV` respectively (§8.6) |
| ### **Named by four corpus sources — C-4 (definitional) and SD-026-D-1, SD-026-D-2, SD-026-D-3 (all SELECTED / CLOSED)** |
| **SD-026-D-2 expressly contemplates proportional calculation on the accumulated contribution; SD-026-D-3 expressly frames the case as multiple payments** |
| **Residual open items:** cross-version accumulation; cap / over-basis (S7); the lifecycle interface; restatement semantics |
| **Language is permissive** (*"may be evaluated"*) — whether it **excludes** other bases is `OPEN — NOT GOVERNED` |
| **Requires 5 additional governance items** (§10.6) |

> **Recorded as a finding about the corpus: of the three candidates, Option B is the only one named by any governed source. It is neither a ranking nor a selection.**

### 20.5 Option C — GOVERNED HYBRID

**Classification:** ### **INSUFFICIENTLY DEFINED**

| Ground |
|---|
| **No hybrid rule exists in the corpus** |
| **Not invented here** — the mandate expressly forbids it |
| **Eight governance items required** to create the rule (§11.3) |
| **Two structural forms available** (switched / layered) without the corpus distinguishing them |
| **Would require reconciling with C-4** if it ever used a non-accumulated basis where C-4 applies |
| **Would require scoping away from the sufficiency predicate** to avoid conflicting with E6 |

### 20.6 Readiness Summary

| Option | Classification |
|---|---|
| **A** — INCREMENTAL CONTRIBUTION | ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE** |
| **B** — ACCUMULATED CONTRIBUTION | ### **SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE** |
| **C** — GOVERNED HYBRID | ### **INSUFFICIENTLY DEFINED** |

| Classification | Count |
|---|---|
| `SEMANTICALLY COHERENT / DECISION-READY` | ### **0** |
| `SEMANTICALLY COHERENT / REQUIRES ADDITIONAL GOVERNANCE` | **2** |
| `INSUFFICIENTLY DEFINED` | **1** |
| `CONFLICTED WITH RATIFIED INVARIANT` | ### **0** |

### 20.7 The Explicit Statement

> ### **No option is selected.**
>
> ### **No option is ranked. No option is recommended.**
>
> ### **The Project Owner must make the Quantity Basis decision separately.**

### 20.8 What Would Make Option A Decision-Ready

| # | Required |
|---|---|
| 1 | Governance of cross-contribution remainder conversion |
| 2 | Resolution of whether a holding below the basis-derived count is acceptable |
| 3 | Reconciliation with C-4's definitional wording |
| 4 | Reconciliation with SD-026-D-1 / D-2 |

### 20.9 What Would Make Option B Decision-Ready

| # | Required |
|---|---|
| 1 | Cross-version accumulation rule |
| 2 | Cap / over-basis behaviour |
| 3 | The lifecycle interface rule |
| 4 | Restatement semantics |
| 5 | Statement of whether C-4's wording is exclusionary |

---

## 21. Preservation Verification

### 21.1 Baseline — Verified Unchanged

| # | Item | Result |
|---|---|---|
| 1 | **Identity Anchor D — ENROLLMENT / SUBJECT** | ✅ **UNCHANGED** — not reopened |
| 2 | **GQ-PE-1** | ✅ **UNCHANGED** |
| 3 | **GQ-PE-2** | ✅ **UNCHANGED** |
| 4 | **MP-1** | ✅ **UNCHANGED** |
| 5 | **SD-026-D-1..4** | ✅ **UNCHANGED** |
| 6 | **PC-DEC-1..4** | ✅ **UNCHANGED** |
| 7 | **G-DEC-1..5** | ✅ **UNCHANGED** |
| 8 | **Decision 0 = PATH B** | ✅ **UNCHANGED** |
| 9 | **ADR-046** | ✅ **UNCHANGED** — read-only |
| 10 | **ADR-047** | ✅ **UNCHANGED** — read-only |
| 11 | **GQ-PE-6** | ✅ **REMAINS OPEN** |
| 12 | **UPDATE / NEW / REPLACE** | ✅ **REMAIN NOT SELECTED** |
| 13 | **GQ-PE-8** | ✅ **REMAINS OPEN** |
| 14 | **GQ-PE-6 → GQ-PE-8** | ✅ **REMAINS SOFT** |

### 21.2 Repository — Verified Unmodified

| # | Check | Result |
|---|---|---|
| 1 | No existing source modified | ✅ **NONE** |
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
| **P-16** | Remainder accumulation vs preservation | ### **UNRESOLVED** | ✅ |
| **P-17** | Maintenance verbs | **PROVENANCE CONTRADICTION** | ✅ |
| **P-18** | SD-026 OPEN vs ratified calculation | **UNRESOLVED** | ✅ |
| **P-19** | Financial accumulation identity vs entitlement identity | **UNRESOLVED SEMANTIC GAP** | ✅ |
| **P-20** | Governed version evaluation vs ungoverned version identity | ### **UNRESOLVED** | ✅ |
| **P-21** | Session Ledger arithmetic non-conservation | **PROVENANCE CONTRADICTION** | ✅ |
| **P-22** | Unit type configurability vs *"entitlement is a session count"* | **PROVENANCE CONTRADICTION** | ✅ |
| **P-23** | Superseded open-item registers | **HISTORICAL** | ✅ |
| **P-24** | Subject change: transfer vs new enrollment | **PROVENANCE CONTRADICTION** | ✅ |
| **P-25** | Identity-titled section omits entitlement identity | **UNRESOLVED — ABSENCE** | ✅ |
| **P-26** | Citation scope in a duplicate-entitlement invariant | **UNRESOLVED — CITATION SCOPE** | ✅ |

**Thirteen provenance findings preserved. Zero reconciled. Zero source artifacts rewritten.**

**Note on P-16.** This preparation's §14 bears directly on P-16 (*"Financial remainder **accumulation**"* vs PC-DEC-3 **preservation**). §8.6 and §12.9 establish that the **total** money is conserved under both options while the **remainder held** differs by `k · UV`; §14.4a records that Option A's remainder may be `≥ UV` and that whether PC-DEC-3 requires a proper remainder is `OPEN — NOT GOVERNED`. **That is evidence bearing on P-16 but does not reconcile it. P-16 remains `UNRESOLVED`.**

### 21.4 Additional Preservation Statements

| # | Statement | Result |
|---|---|---|
| 1 | No option selected | ✅ CONFIRMED |
| 2 | No option ranked or scored | ✅ CONFIRMED |
| 3 | No option recommended | ✅ CONFIRMED |
| 4 | No lifecycle decision made | ✅ CONFIRMED |
| 5 | No lifecycle model inferred from Quantity Basis | ✅ CONFIRMED |
| 6 | No remainder storage / ownership / conversion rule created | ✅ CONFIRMED |
| 7 | No Payment Allocation model created | ✅ CONFIRMED |
| 8 | No version rule created | ✅ CONFIRMED |
| 9 | No cardinality rule created | ✅ CONFIRMED |
| 10 | No balance rule created | ✅ CONFIRMED |
| 11 | No dependency created or reversed | ✅ CONFIRMED |
| 12 | Identity Anchor not reopened | ✅ CONFIRMED |
| 13 | Financial accumulation semantics not transferred into entitlement identity | ✅ CONFIRMED |
| 14 | Calculation not collapsed into Lifecycle | ✅ CONFIRMED |
| 15 | Quantity Basis not collapsed into Lifecycle Model | ✅ CONFIRMED |
| 16 | The corpus re-reading was disclosed, not silently applied | ✅ CONFIRMED — §1.5 |
| 17 | No implementation or Technical Design authorized | ✅ CONFIRMED |

---

## 22. Implementation Boundary

### 22.1 Authorization Status

> ### **Implementation Authorization: `NOT AUTHORIZED`**
>
> ### **Technical Design Authorization: `NOT AUTHORIZED`**

### 22.2 Prohibited Actions — Not Performed

| # | Not done |
|---|---|
| 1 | modify code |
| 2 | modify schema |
| 3 | modify ORM |
| 4 | modify API |
| 5 | create migrations |
| 6 | modify events |
| 7 | modify UI |
| 8 | modify tests |

### 22.3 Governing Principle — Preserved

> **From `I-004_GDEC_RATIFICATION_DECISION.md` §10, verbatim:**
>
> ### *"Implementation authorization is NOT implied by architecture approval or governance ratification. A decision that is ratified or approved does not authorize implementation. Implementation requires a separate, explicit authorization act."*

**This preparation is not even a ratification. It is a preparation.**

### 22.4 Files Created

| # | File | Action |
|---|---|---|
| 1 | `backend/governance/I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` | **CREATED** |
| 2 | — | ### **No other file was created.** |

---

## 23. Conclusion

### 23.1 What This Preparation Establishes

| # | Finding |
|---|---|
| 1 | **The Quantity Basis decision is precisely a decision about whether accumulated fractional remainders become complete entitlement units** — and, equivalently, how much of the allocated total is held unconverted (§8.6, §14.4) |
| 2 | **Total money is conserved under both options in all seven scenarios** — `N · UV + R = Σcᵢ` holds for A and B alike (§12.9) |
| 3 | **The options differ in BOTH the unit count and the remainder held**: `N_B − N_A = k` and `R_A − R_B = k · UV`, where `k = floor(Σrᵢ / UV)` (§8.6) |
| 4 | **`N_A ≤ N_B` and `R_A ≥ R_B` always**, with equality exactly when no remainder crossing occurs (§8.6) |
| 5 | **Under Option A the remainder may equal or exceed `UV`** — `R_A = 218.75` in S1/S2/S4/S5 and `250` in S7 — so Option A's remainder is **not reduced modulo `UV`**; whether PC-DEC-3 requires a proper remainder is `OPEN — NOT GOVERNED` (§14.4a) |
| 7 | **Where no crossing occurs (S3, S6), the decision is semantically inert** — both options produce identical units and identical remainders |
| 8 | **Consumption is not an input to Calculation under either option** — S2's arithmetic is identical to S1's (§13.3) |
| 9 | **MP-1 alone does not require Option B** — MP-1 is silent on the Calculation input; it leaves it `OPEN — NOT GOVERNED` (§7.5) |
| 10 | **Four corpus sources name the accumulated contribution** as the calculation object — C-4 (definitional) and SD-026-D-1, SD-026-D-2, SD-026-D-3 (all SELECTED / CLOSED); of the three candidates, **Option B is the only one named by any governed source** (§10.3) |
| 11 | **That language is permissive** (*"may be evaluated"*); whether it excludes other bases is `OPEN — NOT GOVERNED` (§10.4) |
| 12 | **Option A has no corpus source naming it**, and carries an unresolved conflict test against C-4's definitional wording (§9.4, §9.5) |
| 13 | **Option C cannot be evaluated** — no hybrid rule exists, and inventing one is forbidden (§11) |
| 14 | **No candidate violates a ratified invariant as stated** — four conflation risks are recorded, not violations (§20.2) |
| 15 | **The two decisions meet at an ungoverned interface** — Option A emits deltas, Option B emits totals, and the reconciling rule is `OPEN — NOT GOVERNED` (§17.4) |
| 16 | **Under Option B, a cross-version accumulation has no single Unit Value to divide by** — an unresolved structural consequence (§15.5) |
| 17 | **S7 is an intersection** of the Quantity Basis question with the ungoverned cap question (E8) — an intersection, not a dependency (§12.8) |
| 18 | **42 governance questions** are required for readiness; none is resolved here (§19) |
| 19 | **No option is `DECISION-READY`** — two require additional governance; one is insufficiently defined (§20.6) |
| 20 | ### **Rev 1.1 corrected a mathematical defect in Rev 1.0's Option A remainder formula; the corrected results are stated in §12.9.** |

### 23.2 What This Preparation Does Not Establish

| Not established |
|---|
| Which Quantity Basis applies |
| Any ranking, ordering, or preference among the options |
| Any lifecycle model |
| Any cardinality rule |
| Any remainder storage, ownership, or conversion rule |
| Any allocation model |
| Any version or period rule |
| Any balance rule |
| Any dependency |
| Any implementation or Technical Design obligation |

### 23.3 Final Conclusion

> ### **Quantity Basis Decision = NOT DECIDED**
>
> ### **Option A = NOT SELECTED**
>
> ### **Option B = NOT SELECTED**
>
> ### **Option C = NOT SELECTED**
>
> ### **GQ-PE-6 = OPEN**
>
> ### **Identity Anchor = RESOLVED — Enrollment / Subject**
>
> ### **UPDATE / NEW / REPLACE = NOT SELECTED**
>
> ### **GQ-PE-8 = OPEN**
>
> ### **GQ-PE-6 → GQ-PE-8 = SOFT**
>
> ### **No lifecycle decision has been made.**
>
> ### **No implementation authorized.**

### 23.4 Closing Statement

> **This is a decision preparation artifact.**
>
> **It prepares the Project Owner for the Quantity Basis decision.**
>
> **It does not make that decision, and it does not indicate which option the decision should select.**

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** `GOVERNANCE DECISION PREPARATION — PRE-DECISION`
**Decision Authority:** Project Owner — Operative Architecture Authority
**Quantity Basis Decision:** **NOT DECIDED**
**Option A:** **NOT SELECTED** · **Option B:** **NOT SELECTED** · **Option C:** **NOT SELECTED**
**Identity Anchor:** **RESOLVED — D — ENROLLMENT / SUBJECT**
**GQ-PE-6:** **OPEN**
**GQ-PE-8:** **OPEN**
**GQ-PE-6 → GQ-PE-8:** **SOFT**
**Technical Design:** **NOT AUTHORIZED**
**Implementation:** **NOT AUTHORIZED**
**Options selected:** NONE · **Options ranked:** NONE
**Decisions made by this document:** NONE
