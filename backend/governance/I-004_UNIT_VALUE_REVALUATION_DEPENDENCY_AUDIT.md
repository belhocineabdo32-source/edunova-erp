# I-004 — Unit Value Revaluation Dependency and Conflict Audit

**Document Type:** Governance Audit — Dependency and Consistency (supplemental)
**Status:** **GOVERNANCE AUDIT — NO DECISION — NO RATIFICATION — IMPLEMENTATION NOT AUTHORIZED**
**Decision Authority (for any resulting decision):** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0

---

## 1. Status Declaration

This audit decides nothing. It records how UVR-01…UVR-03 relate to the existing corpus, classifies each relationship, and lists conflicts without reconciling them.

Classification vocabulary (fixed by the authorizing instruction):

**HARD DEPENDENCY · SOFT DEPENDENCY · RELATED BUT INDEPENDENT · POTENTIAL CONFLICT · NO EVIDENCE OF DEPENDENCY**

---

## 2. Dependency Graph

```
                         ┌──────────────────────────────┐
                         │  UVR-01 Consumption Attempt  │
                         │  UVR-02 Persists on Failure  │
                         │  UVR-03 Idempotent per UV ver│
                         └───────────────┬──────────────┘
                                         │
        ┌────────────────────────────────┼────────────────────────────────┐
        │                                │                                │
        ▼                                ▼                                ▼
  Consumption governance          Version governance              Balance governance
  SD-015 (RAT. NEEDED)            F1-Q5 GOVERNED (which UV)       C-8 GOVERNED
  C-9 usability GOVERNED          GQ-IA-07 OPEN                   GQ-PE-8 DRAFT
  SD-016/017 (017 OPEN)           GQ-IA-12 OPEN
                                  Q-QB-17/18/19 OPEN
                                  EL-DEC-4 [D] OPEN
                                         │
                                         ▼
                                  Version transition (V-1…V-9 OPEN)

  ── separate track, no dependency ──
  Sufficiency: SP-DEC-1 OPEN · D-01 conversation approval
  Quantity Basis A/B/C: NOT SELECTED
  GQ-PE-6 lifecycle: OPEN
  SD-033 subject transfer: RATIFICATION NEEDED — distinct subject
```

**No edge in this graph was invented.** Every solid relationship is backed by a cited source in §3.

---

## 3. Relationship Matrix

| # | Relationship | UVR-01 | UVR-02 | UVR-03 | Basis for classification |
|---|---|---|---|---|---|
| 1 | **PC-DEC-3** — floor with monetary remainder | **SOFT DEPENDENCY** | **POTENTIAL CONFLICT** | **SOFT DEPENDENCY** | PC-DEC-3 defines `N = floor(FC/UV)`; a revaluation would reuse that arithmetic. But PC-DEC-3's input is a *Financial Contribution* evaluated at calculation, whereas UVR-02's example converts a **remaining monetary amount** — an input PC-DEC-3 does not address |
| 2 | **Quantity Basis A/B/C** | **RELATED BUT INDEPENDENT** | **POTENTIAL CONFLICT** | **RELATED BUT INDEPENDENT** | No source links revaluation to the calculation-input choice. However UVR-02's remainder conversion overlaps the remainder semantics that distinguish Option A (`R_A = Σrᵢ`, may exceed UV) from Option B (`R_B = (Σcᵢ) mod UV`) |
| 3 | **GQ-PE-6 lifecycle** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | Lifecycle governs identity/quantity on a subsequent contribution. Revaluation governs conversion at consumption. No artifact relates them |
| 4 | **GQ-PE-8 balance** | **SOFT DEPENDENCY** | **HARD DEPENDENCY** | **SOFT DEPENDENCY** | C-8 defines balance as unconsumed units; a persisted revaluation that produces units changes that balance. UVR-02 records a *persisted result*, which is a balance fact |
| 5 | **SP-DEC-1 / sufficiency** | **RELATED BUT INDEPENDENT** | **RELATED BUT INDEPENDENT** | **RELATED BUT INDEPENDENT** | The authorizing instruction mandates separation; the two processes answer different questions. No shared predicate |
| 6 | **D-01 — sufficiency trigger** | **RELATED BUT INDEPENDENT** | **RELATED BUT INDEPENDENT** | **RELATED BUT INDEPENDENT** | D-01 excludes consumption attempts as a *financial sufficiency* trigger; UVR-01 makes the attempt a *revaluation* trigger. Compatible only if kept separate (see C-16) |
| 7 | **D-02 / D-03 — UPDATE / accumulated recalculation** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | D-02/D-03 operate on subsequent contributions; UVR operates at consumption. No artifact connects them |
| 8 | **D-04 / D-07 — overconsumption** | **POTENTIAL CONFLICT** | **POTENTIAL CONFLICT** | **SOFT DEPENDENCY** | If revaluation can change the unit holding upward or downward after consumption, it can produce or worsen an overconsumed state. Neither concept defines the ordering |
| 9 | **Financial Basis versioning** | **SOFT DEPENDENCY** | **SOFT DEPENDENCY** | **HARD DEPENDENCY** | F1-Q5 governs *which* Unit Value evaluates a contribution. UVR-03 is explicitly scoped *per Unit Value version*, so it cannot be evaluated without the (open) version semantics of GQ-IA-07 / GQ-IA-12 / Q-QB-17…19 / EL-DEC-4 |
| 10 | **Existing consumption governance** (SD-015, C-8, C-9, SD-016/017) | **HARD DEPENDENCY** | **HARD DEPENDENCY** | **HARD DEPENDENCY** | UVR-01's trigger is "a consumption attempt"; "consumption" and "usability" are defined by C-9 and SD-015, and `ABSENT` is governed by the **OPEN** SD-017. A failed attempt (UVR-02) is a consumption-governance outcome |
| 11 | **SD-033 — subject change transfer** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | **NO EVIDENCE OF DEPENDENCY** | Different subject entirely (see §5) |

---

## 4. Can UVR-01…03 Be Recorded Independently of Quantity Basis and GQ-PE-6?

**Recording: YES.** No artifact establishes any dependency between revaluation and either Quantity Basis or GQ-PE-6 lifecycle. They can be recorded as conversation approvals — as this audit set now does — without touching those questions.

**Formalization: NO, not all three.**

| Decision | Formalization blocker |
|---|---|
| UVR-01 | Consumption governance must define "consumption attempt" and "failed attempt"; `ABSENT` (SD-017) is OPEN |
| UVR-02 | Depends on what a "remaining monetary amount" is and whether converting a **remainder** is permitted (GQ-IA-25 / MRA Decision Item 2 — both OPEN) |
| UVR-03 | Depends on version semantics (GQ-IA-07, GQ-IA-12, EL-DEC-4, Q-QB-17…19) and on a double-conversion rule that does not exist |

**Assessment:** recording is independent; formalization is not. This distinction is the audit's principal finding.

---

## 5. SD-033 Semantic Protection

### 5.1 What SD-033 actually is

`governance/STUDY_DUES_BUSINESS_TRUTH.md`:

> **SD-033: Subject Change Transfers Applicable Entitlement**
> *"When a student changes subjects, the applicable remaining entitlement is transferred to the new subject."*
> Business Truth: CONFIRMED · Formal Governance: **RATIFICATION NEEDED** · *"Technical implementation mechanism remains OPEN — no implementation decision is made here."*

### 5.2 The distinction

| | SD-033 | Unit Value Revaluation (UVR-01…03) |
|---|---|---|
| Subject | Movement of entitlement **between enrollments** on subject change | **Conversion of a monetary amount into units** using a Unit Value |
| Trigger | Subject change | Consumption attempt |
| Effect | Transfer of remaining entitlement | Recalculation of unit quantity |
| Related record | ADR-046 Inv-6; SD-035 | None — no prior artifact |

**SD-033 is untouched by this audit set.** It is not renamed, not repurposed, not reinterpreted, and its RATIFICATION NEEDED status is unchanged.

### 5.3 Traceability risk

A repository-wide search found **no** artifact associating Unit Value Revaluation with SD-033 — the term "revaluation" does not appear anywhere in the corpus. **No prior incorrect association was found.**

The risk is prospective: because both concern "remaining entitlement", a future author could fold revaluation into SD-033. **Recommendation (not a decision):** keep a distinct decision identity, and never record revaluation under an SD- identifier.

### 5.4 Pre-existing, untouched

`I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` GQ-IA-09 records a tension between ADR-046 Inv-6 / SD-033 (*transfers*) and SD-035 (*new enrollment*). That tension is **pre-existing and unrelated** to revaluation. It is **not** resolved, reinterpreted, or affected here.

---

## 6. Conflict Register (supplemental)

### C-13 — UVR-02's example converts a monetary remainder

| Field | Content |
|---|---|
| **Source A** | `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` §4 — 700 DA ÷ 400 DA → 1 unit + 300 DA |
| **Source B** | **GQ-IA-25** *"Is a monetary remainder accumulated across contributions, or only preserved?"* — `OPEN`; `MONETARY_REMAINDER_AGGREGATION_DECISION_RECORD_DRAFT.md` Decision Item 2 (conversion) **undecided**, alternatives 2-A/2-B/2-C all available; PC-DEC-3's input is a Financial Contribution |
| **Type** | **Potential** — the example's arithmetic is a remainder conversion |
| **Impact** | UVR-02's illustration presupposes a conversion the corpus has not authorized |
| **Recommendation** | **Escalate** — clarify whether UVR-02 concerns contributions, remainders, or both |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-14 — "Revaluation" is undefined; trigger point differs from PC-DEC-3

| Field | Content |
|---|---|
| **Source A** | UVR-01 — a **consumption attempt** triggers revaluation |
| **Source B** | PC-DEC-3 — calculation occurs on the Financial Contribution (`I-004_GQ_PE1_DECISION_RECORD.md §16.1`) |
| **Type** | **Potential** — two different points of conversion |
| **Impact** | Without a definition, it is unclear whether revaluation re-runs calculation, converts a remainder, or re-derives a quantity |
| **Recommendation** | **New decision** defining the operation before any semantics are formalized |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-15 — Per-version idempotency creates a double-conversion surface

| Field | Content |
|---|---|
| **Source A** | UVR-03 — *"A new Unit Value version may permit a new revaluation, subject to a separately governed version-transition policy"* |
| **Source B** | GQ-IA-07 `OPEN`; GQ-IA-12 `OPEN`; Q-QB-17/18/19 `OPEN`; EL-DEC-4 `[D] OPEN` — no version-transition policy exists |
| **Type** | **Potential** — the permission granted has no governing constraint |
| **Impact** | The same monetary value could be converted under two versions, creating units twice |
| **Recommendation** | **New decision** (version transition) before UVR-03 formalization |
| **Authority** | Project Owner |
| **Status** | **OPEN** |

### C-16 — Two different "re-evaluation" triggers

| Field | Content |
|---|---|
| **Source A** | D-01 — consumption attempts do **not** trigger Sufficiency re-evaluation |
| **Source B** | UVR-01 — consumption attempts **do** trigger Unit Value revaluation |
| **Type** | **Apparent** — no contradiction if the processes are kept distinct |
| **Impact** | A reader could treat the two triggers as one rule and conclude the corpus contradicts itself |
| **Recommendation** | **Clarify** — the separation is stated in the decisions register; any formalization must restate it |
| **Authority** | Governance author |
| **Status** | **OPEN (documentation hygiene)** |

### C-17 — "Remaining monetary amount" is undefined

| Field | Content |
|---|---|
| **Source A** | UVR-02 example — *"Remaining monetary amount: 700 DA"* |
| **Source B** | No corpus definition. Possible referents: an unconverted Monetary Remainder; an unallocated contribution; an outstanding balance (C-10) |
| **Type** | **Potential** — undefined term |
| **Impact** | The example is not reproducible against any governed object |
| **Recommendation** | **Clarify** |
| **Authority** | Project Owner |
| **Status** | **OPEN — NOT GOVERNED** |

### C-18 — No governed artifact for a "revaluation result"

| Field | Content |
|---|---|
| **Source A** | UVR-02 — *"the revaluation result remains recorded"* |
| **Source B** | No entity, field, event, or decision defines a revaluation record. `DOMAIN_EVENT_CATALOG.md` contains no entitlement or revaluation events |
| **Type** | **Potential** — undefined object |
| **Impact** | "Persists" has no defined meaning |
| **Recommendation** | **New decision** or explicit deferral |
| **Authority** | Project Owner |
| **Status** | **OPEN — NOT GOVERNED** |

---

## 7. Cross-Document Consistency

| Check | Result |
|---|---|
| UVR decisions merged with D-01…D-07? | **No** — separate documents, separate families |
| Any ratified decision reopened? | **No** |
| SD-033 modified? | **No** |
| Quantity Basis selected? | **No** |
| GQ-PE-6 lifecycle concluded? | **No** |
| Sufficiency re-evaluation conflated with revaluation? | **No** — §3 row 5–6 and C-16 |
| Implementation implied? | **No** |

---

## 8. What This Audit Does Not Do

- Does not reconcile any conflict.
- Does not select any option.
- Does not define "revaluation".
- Does not create repository identifiers.
- Does not authorize implementation or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial dependency and conflict audit (C-13…C-18). |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — corrections C-19, C-20, C-21. Individual dependency matrices replace the blanket classifications; the original §3 matrix is retained as historical audit wording. No governance question resolved. |
| 1.2 | 2026-11-13 | **Supplement S-2 appended** — correction C-23 (I-006): three dependency classifications revised against primary source text. §3 and Supplement S-1 retained verbatim as historical wording. |

---

## Supplement S-2 — Correction C-23: Dependency Classifications Revised Against Source

**Appended 2026-11-13 (Rev 1.2). §1–§8 and Supplement S-1 are unaltered. The classifications in Supplement S-1 §S-1.2.1 and §S-1.2.2 are superseded for the three relationships below; they remain in the file as historical audit wording.**

### S-2.1 Why this correction was required

Supplement S-1 assigned `HARD DEPENDENCY` to three relationships. Validation against the primary source text (I-006) found that **none of the three satisfies the HARD criterion** — that the decision *cannot be meaningfully defined or applied* without the referenced rule.

### S-2.2 Revised classifications

| Relationship | S-1 classification (historical) | **Revised** | Decisive source text |
|---|---|---|---|
| **UVR-01 ↔ SD-015** | HARD DEPENDENCY | **SOFT DEPENDENCY** | *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* — defines the **effect**, never a "consumption attempt" |
| **UVR-01 ↔ SD-017** | HARD DEPENDENCY (ABSENT branch) | **RELATED BUT INDEPENDENT** (ABSENT branch **OPEN**) | *"the entitlement behavior is not yet explicitly defined"* — SD-017 establishes **no rule** |
| **UVR-02 ↔ C-9** | HARD DEPENDENCY | **SOFT DEPENDENCY** | C-9 defines *Usability* only; it contains **no** rejection semantics |

### S-2.3 Reasoning, per relationship

**SD-015 (UVR-01).** UVR-01's trigger is *the attempt itself*. SD-015 governs what happens **after** successful attendance. The trigger can be stated completely without SD-015. SD-015 materially informs which statuses are consumptive, which is why the relationship is SOFT rather than INDEPENDENT.

**SD-017 (UVR-01).** A hard dependency requires a governing rule to depend on. SD-017 explicitly records the ABSENT behaviour as undefined and defers it to a future owner decision. Depending on a deferral is depending on an **absence**, not on a rule. Recording it as HARD would imply SD-017 governs ABSENT semantics when it expressly does not. The ABSENT branch of UVR-01's applicability remains **`OPEN — NOT GOVERNED`** (tracked as UVR-Q11).

**C-9 (UVR-02).** Supplement S-1's stated basis — *"Defines what 'failed/rejected' can mean"* — is **not supported by the C-9 text**. C-9 states only that usability is a separate, downstream determination. It is informative (it explains why an attempt can fail without consuming) but is not a prerequisite for stating the persistence rule.

### S-2.4 What did NOT change

- No UVR decision's approved selection or meaning.
- No governance status of any source decision.
- The classifications in S-1 §S-1.2 that were **not** among these three remain as recorded.
- The `HARD DEPENDENCY — worked example only` classification for GQ-IA-25 / Decision Item 2 stands.

### S-2.5 Conflicts

**C-23** — Dependency classifications in Supplement S-1 overstated three relationships relative to their source text. **Documentation corrected; no governance question resolved.** The underlying gaps (no definition of a consumption attempt; no definition of rejection; no ABSENT rule) remain `OPEN — NOT GOVERNED`.

Full analysis: `I-006_UVR_DEPENDENCY_CLASSIFICATION_AND_REPOSITORY_INTEGRITY_AUDIT.md` §5–§8.

---

## Supplement S-1 — Corrections C-19, C-20, C-21

**Appended 2026-11-13 (Rev 1.1). §1–§8 above are unaltered. Where a classification above is superseded, it is retained verbatim and the corrected classification is stated here.**

### S-1.1 Correction C-19 — Revaluation is not defined

§3 row 1 and §6 C-14 rely on the operation "revaluation" without defining it. Corrected framing:

> **What operation does Unit Value Revaluation represent, and what inputs, outputs, and governing boundaries define it?**

| Component | Status |
|---|---|
| Operation | **OPEN — NOT GOVERNED** |
| Input | **OPEN — NOT GOVERNED** |
| Output | **OPEN — NOT GOVERNED** |
| Relationship to PC-DEC-3 | **OPEN — NOT GOVERNED** |
| Converts a Monetary Remainder? | **OPEN — NOT GOVERNED** |
| Recalculates an entitlement quantity? | **OPEN — NOT GOVERNED** |
| Creates a separate record? | **OPEN — NOT GOVERNED** |

The approved UVR-01…UVR-03 semantics are unchanged. **Approving a trigger, a persistence rule and an idempotency rule does not define the operation they apply to.** Full statement: `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` Supplement S-1.

### S-1.2 Correction C-20 — Individual dependency matrices

The blanket classifications in §3 row 10 (*"HARD DEPENDENCY"* for all three decisions against "existing consumption governance") and row 4 (*UVR-02 → GQ-PE-8 HARD*) **overstate the relationships**. The correct treatment is decision-by-decision and concept-by-concept.

#### S-1.2.1 UVR-01 — Consumption Attempt Trigger

| Relationship | Source | Exact source meaning | Relationship to UVR-01 | Classification | Unresolved |
|---|---|---|---|---|---|
| **SD-015** | `STUDY_DUES_BUSINESS_TRUTH.md` §SD-015 | *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* CONFIRMED — **RATIFICATION NEEDED** | Defines which attendance statuses consume | **HARD DEPENDENCY** | The rule itself is unratified |
| **SD-017** | same, §SD-017 | *"Unjustified absence — entitlement behavior"* — **OPEN / OPEN** | Determines whether an `ABSENT` attempt is consuming, non-consuming, or undefined | **HARD DEPENDENCY (ABSENT branch only)** | Entire branch ungoverned |
| **C-9 Usability** | `I-004_PARTIAL_..._GOVERNANCE.md` | *"downstream determination of whether an entitlement unit may be consumed… a separate lifecycle determination"* | Locates where an attempt is evaluated | **SOFT DEPENDENCY** | Not needed to define the trigger itself |
| **PC-DEC-3** | `I-004_GQ_PE1_DECISION_RECORD.md §16.1` | `N = floor(FC/UV)`; calculation on a Financial Contribution | Shares Unit Value arithmetic only | **SOFT DEPENDENCY** | Revaluation's relation to PC-DEC-3 is OPEN (C-19) |
| **GQ-PE-8** | `I-004_GQ_PE8_..._DECISION_PREPARATION.md` | Balance = unconsumed units | A trigger does not require balance semantics | **RELATED BUT INDEPENDENT** | — |
| **D-01** | `I-004_CONVERSATION_APPROVED_DECISIONS_REGISTER.md` | Sufficiency re-evaluates on financially material events only | Different process; must not merge (C-16) | **RELATED BUT INDEPENDENT** | D-01 itself unformalized |

**Minimum clarifications before UVR-01 can be formalized:** the definition of a *consumption attempt*; the treatment of `ABSENT` (SD-017); whether a rejected attempt is still an "attempt".

#### S-1.2.2 UVR-02 — Persistence After a Failed Attempt

| Relationship | Source | Exact source meaning | Relationship to UVR-02 | Classification | Unresolved |
|---|---|---|---|---|---|
| **C-9 Usability** | as above | Determines whether consumption is permitted | Defines what "failed/rejected" can mean | **HARD DEPENDENCY** | Rejection grounds are not enumerated |
| **PC-DEC-3** | as above | Floor on a Financial Contribution | Shares arithmetic; **not sufficient** to support the 700/400 example | **SOFT DEPENDENCY** | Whether remainder conversion is permitted (C-13) |
| **GQ-IA-25 / Decision Item 2** | `I-004_PARTIAL_..._GOVERNANCE.md` C-12; MRA draft | Remainder aggregation `OPEN`; conversion 2-A/2-B/2-C undecided | Required by the **worked example**, not by the persistence rule | **HARD DEPENDENCY — example only** | The rule stands without it; the illustration does not |
| **GQ-PE-8** | GQ-PE-8 draft | Balance semantics | A persisted result *may* change a balance, but persistence does not require balance semantics | **RELATED BUT INDEPENDENT** *(supersedes the §3 row 4 "HARD" classification)* | Whether a result is expressed as a balance change |
| **D-04 / D-07** | Conversation register | Overconsumption suspension and state | Affects **subsequent usability**, not persistence | **RELATED BUT INDEPENDENT** for persistence; **POTENTIAL CONFLICT** only if revaluation alters consumed counts | D-04/D-07 unformalized |
| **SD-015** | as above | Consumption rule | Defines consumption, not rejection | **RELATED BUT INDEPENDENT** | — |

**Minimum clarifications:** what constitutes a *failed or rejected* attempt; whether the persisted result is a quantity, a balance, or a separate record (C-18); whether the example's remainder conversion is intended as rule or illustration.

#### S-1.2.3 UVR-03 — Idempotency Per Unit Value Version

| Relationship | Source | Exact source meaning | Relationship to UVR-03 | Classification | Unresolved |
|---|---|---|---|---|---|
| **Unit Value version identity** | No source | — | Scopes idempotency | **HARD DEPENDENCY** — the scoping identifier does not exist | **OPEN — NOT GOVERNED** |
| **F1-Q5** | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md:1075` | *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation."* | Establishes that a Unit Value is version-bound for **evaluation of a contribution** | **SOFT DEPENDENCY** | Does not define a "Unit Value version" entity |
| **GQ-IA-07** | same file `:1855` | Version change → **OPEN — NOT GOVERNED** | Affects transition policy, not the idempotency scope | **RELATED BUT INDEPENDENT** for idempotency; **HARD** for transition | Transition policy absent |
| **GQ-IA-12** | same file | One entitlement spanning versions → **OPEN** | Aggregation question, not idempotency | **RELATED BUT INDEPENDENT** | — |
| **Q-QB-17/18/19** | `I-004_GQ_PE6_QUANTITY_BASIS_...:1397` | Accumulation across version boundaries → **OPEN** | Cross-version **accumulation**, not Unit Value version transition | **RELATED BUT INDEPENDENT** | — |
| **EL-DEC-4** | `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md:1239` | *"Are existing entitlements affected by price changes?"* — `[D] OPEN` | Retroactive correction belongs to transition policy | **SOFT DEPENDENCY** | — |

**Minimum clarifications:** the identity that scopes idempotency. The **minimum prerequisite** is only that identity — not the full version-transition policy, which is a separate question.

### S-1.3 Correction C-21 — Three separate version questions

The audit must not present version identity, Financial Basis version, and transition policy as one subject.

| # | Question | Status | What it governs |
|---|---|---|---|
| **A** | **Unit Value Version Identity** — what uniquely identifies the Unit Value version that scopes UVR-03's idempotency? | **OPEN — NOT GOVERNED** | The idempotency boundary only |
| **B** | **Financial Basis Version** — F1-Q5: the applicable Financial Basis version governs a contribution and determines its Unit Value | **GOVERNED — within F1-Q5's exact scope only** | Evaluation of a contribution |
| **C** | **Version Transition Policy** — what happens to a persisted revaluation when a new applicable version becomes effective? | **OPEN — NOT GOVERNED** | Remaining amount, prior quantity, prior result, double conversion, retroactive correction, trigger |

**Explicit limits on B.** F1-Q5 establishes that a contribution is evaluated against the version governing it and that the version determines the Unit Value. It does **not** establish that a "Unit Value version" is the same identifier or entity as a Financial Basis version. **No equivalence is assumed.**

**Cross-version accumulation** (Q-QB-17/18/19, GQ-IA-12) is a **separate question** from Unit Value version transition and must not be merged with it.

### S-1.4 Conflict register additions

| ID | Conflict | Type | Status |
|---|---|---|---|
| **C-19** | "Revaluation" was described with a definition ("converts a monetary amount into units using the relevant Unit Value") that the corpus does not support; operation, input, output and boundaries are all OPEN | Documentation / definitional | **OPEN — wording corrected; governance question remains open** |
| **C-20** | Blanket dependency classifications overstated relationships — particularly UVR-02 → GQ-PE-8 and "existing consumption governance" for all three | Documentation / classification | **CORRECTED IN DOCUMENTATION; underlying questions remain open** |
| **C-21** | Unit Value Version Identity, Financial Basis Version and Version Transition were not separated | Documentation / conceptual | **CORRECTED IN DOCUMENTATION; A and C remain OPEN — NOT GOVERNED** |
| **C-22** | Decision-queue sequencing placed identifier approval before semantic clarification | Documentation / sequencing | **CORRECTED IN DOCUMENTATION** (see decision queue Supplement S-1) |

**None of C-19…C-22 is marked resolved as a governance question.** Each corrects documentation only. The underlying questions stay open.

### S-1.5 Historical wording retained

§3 rows 4, 9 and 10 above are preserved verbatim as the record of the 2026-11-13 audit. Their corrected interpretations are in §S-1.2. No conclusion about *governance status* changed; only the classification precision improved.
