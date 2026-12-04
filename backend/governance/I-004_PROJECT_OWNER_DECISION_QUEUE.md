# I-004 — Project Owner Decision Queue

**Document Type:** Governance — Decision Queue (questions only)
**Status:** **QUEUE OF OPEN QUESTIONS — NO DECISION MADE — NO RATIFICATION**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0

---

## 0. How to Read This Queue

This file contains **only questions that require an explicit Project Owner decision**. It records no decisions and creates no IDs. Every entry names what depends on it, so the cost of deferral is visible.

Recommendations below are **analytical**, based on the cited evidence. They do not constitute a decision, and the Project Owner is free to decide otherwise.

**Ordering** follows the critical path identified in `I-004_GOVERNANCE_DECISION_CONSISTENCY_AUDIT.md` §7.

---

## PQ-1 — What is the Sufficiency Predicate?

| Field | Content |
|---|---|
| **Why necessary** | Every sufficiency question — including the re-evaluation trigger the Project Owner has already approved in conversation (D-01) — refers to a predicate that does not exist yet. SP-DEC-1 is the root of the sufficiency tree. |
| **Depends on it** | D-01; SP-DEC-2, SP-DEC-3, SP-DEC-4, SP-DEC-6, SP-DEC-7; any statement that a contribution is "sufficient" |
| **Candidates** | A: FULL-BASIS-SATISFIED · B: ENTITLEMENT-CREATING-CONTRIBUTION · C: HYBRID / GOVERNED-POLICY · (authority may select a materially different model) |
| **Risks** | Choosing A yields a coherent but narrow model; B is recorded in the preparation as *"semantically conflicted"*; C is recorded as *"not decision-ready"* |
| **Evidence-based note** | The SP preparation records Model A as coherent and Model B as conflicted. That is an observation about the preparation's analysis, not a recommendation to select A. |
| **Blocks** | Neither GQ-PE-6 nor GQ-PE-8 directly; **blocks D-01 and the whole sufficiency track** |
| **Related** | SP-DEC-1 (`I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md`) |

---

## PQ-2 — Which UPDATE sub-reading applies: U-1, U-2, or U-3?

| Field | Content |
|---|---|
| **Why necessary** | The Project Owner approved UPDATE in conversation (D-02). UPDATE is under-determined: the corpus records three sub-readings and states *"the corpus does not select among U-1, U-2, and U-3"*. Without this, "UPDATE" has no single semantic meaning. |
| **Depends on it** | D-02 formalization; D-03's arithmetic interpretation; whether a mutable total quantity is permitted; GQ-PE-8's "subsequent contribution" element |
| **Candidates** | **U-1** quantity-update (quantity restated) · **U-2** balance-update (quantity unchanged, balance moves — routes to GQ-PE-8) · **U-3** additive-extension (original units remain; further units added) |
| **Risks** | U-1 requires a property the corpus records as `OPEN — NOT GOVERNED` (mutable total). U-3 conflicts with the source's own §2.5 gloss only if the gloss is read as arithmetic. U-2 shifts the decision into GQ-PE-8, which is not ratified. |
| **Evidence-based note** | D-03's formula (`UpdatedTotal − PreviouslyConsumed`, never `PreviousTotal + AccumulatedTotal`) is compatible with U-1 and inconsistent with an additive reading of totals, though not necessarily with U-3's "original units remain" framing. This is the strongest available evidence bearing on the choice; it is not a selection. |
| **Blocks** | **GQ-PE-6 (directly)**; GQ-PE-8 partially |
| **Related** | Conflict C-01, C-03 |

---

## PQ-3 — Which Quantity Basis applies: A, B, C, or a defined hybrid?

| Field | Content |
|---|---|
| **Why necessary** | The lifecycle outcome is numeric only under a chosen basis. In the corpus's own example (1000 + 750 against UV 218.75), Option A yields **7** units and Option B yields **8**. The Project Owner has not selected either; the corpus records A/B/C as **NOT SELECTED**. |
| **Depends on it** | D-03 formalization; the numeric meaning of "UPDATE" in every scenario; cap/over-basis behaviour; remainder handling |
| **Candidates** | A — incremental · B — accumulated · C — governed hybrid (rule not defined) |
| **Risks** | Choosing A exposes Q-QB-40 (A's remainder may be ≥ UV — propriety unresolved). Choosing B must resolve cross-version accumulation (Q-QB-17/18/19). Choosing C requires specifying the hybrid rule, which the corpus explicitly forbids inventing. |
| **Evidence-based note** | D-03's approved wording ("quantity determined from the correct **accumulated** contribution") matches Option B's input. That is a **conflict to be resolved explicitly**, not a selection already made. |
| **Blocks** | **GQ-PE-6 (directly)**; affects GQ-PE-8 arithmetic |
| **Related** | Conflict C-02, C-09, C-10; Q-QB-01…07, Q-QB-17…19, Q-QB-40…42 |

---

## PQ-4 — How is overconsumption governed (single merged decision)?

| Field | Content |
|---|---|
| **Why necessary** | D-04 and D-07 describe the same rule twice. `ENTITLEMENT_OVERCONSUMED` appears nowhere in the corpus. C-8 defines balance as "unconsumed units" with no negative or over-consumed concept. |
| **Depends on it** | D-04 and D-07 formalization; interaction with C-10 (outstanding is a financial fact) and SD-028 (outstanding does not block attendance) |
| **Candidates** | (a) merge D-07 into D-04 as one decision · (b) keep separate with D-04 as principle and D-07 as detailed rule · (c) defer overconsumption entirely until the SUFFICIENCY and Quantity Basis decisions land |
| **Risks** | Duplicate records create ambiguity. Defining a state without a resolution path leaves a permanent limbo state. Creating an automatic debt would cross into Finance ownership. |
| **Evidence-based note** | All of D-07's clauses appear in D-04. A single decision is the lower-ambiguity structure. |
| **Blocks** | GQ-PE-6 partially (only if recalculation is downward-capable); GQ-PE-8 partially |
| **Related** | Conflict C-06, C-07 |

---

## PQ-5 — Are refunds and reversals lifted from their deferral?

| Field | Content |
|---|---|
| **Why necessary** | Two independent sources defer the entitlement effect of refunds and reversals: the SP proposal (`:80–81`) and the Integration Contract (`:151–152`, `:204`, including *"entitlement effect is not"* governed). D-06 would govern exactly that. Formalizing it without an explicit act would silently rewrite a deferral. |
| **Depends on it** | D-06; D-01 (refund is a "financially material event"); D-05 |
| **Candidates** | (a) lift the deferral and govern entitlement effect now · (b) keep deferred and treat D-06 as a directional preference only · (c) lift for reversals but not refunds (or vice versa) |
| **Risks** | Lifting requires the overconsumption rule (PQ-4) and the lifecycle reading (PQ-2). Doing it first creates a rule with no defined consequence. |
| **Evidence-based note** | ADR-040 ratifies refund **recording** ownership only. The corpus is consistent: the *fact* is governed, the *entitlement effect* is not. |
| **Blocks** | Neither GQ-PE-6 nor GQ-PE-8 directly; blocks D-06 |
| **Related** | Conflict C-05 |

---

## PQ-6 — Is a new financial correction event created?

| Field | Content |
|---|---|
| **Why necessary** | D-05 requires an independent correction event. ADR-035 §7 ratifies six events; ADR-040 adds `RefundRecorded`. No correction event exists. |
| **Depends on it** | D-05; D-01 (correction is a re-evaluation trigger) |
| **Candidates** | (a) create a new governed event with a proposed ID · (b) represent corrections through the existing refund/reversal events · (c) defer |
| **Risks** | A new event enters the Finance catalog and needs its own governance record; changing ADR-035 is not permitted, so the event must be added by a new decision, not by amendment. |
| **Blocks** | Neither; blocks D-05 |
| **Related** | Conflict C-11 |

---

## PQ-7 — How is accumulation handled across a Financial Basis version boundary?

| Field | Content |
|---|---|
| **Why necessary** | D-03 requires "the correct accumulated contribution". Q-QB-17/18/19 record that crossing a version boundary is `OPEN — NOT GOVERNED`, and that **no single Unit Value applies** to `floor(Σcᵢ / UV)`. |
| **Depends on it** | Any accumulated-basis decision (PQ-3) that spans versions; D-03 |
| **Candidates** | (a) accumulation is version-scoped (no crossing) · (b) crossing permitted with a defined UV rule · (c) defer |
| **Risks** | Without this, the same contribution sequence can produce different results depending on version timing. |
| **Blocks** | GQ-PE-6 partially |
| **Related** | Conflict C-09 |

---

## PQ-8 — Must PC-DEC-3's "monetary remainder" be a proper remainder (R < UV)?

| Field | Content |
|---|---|
| **Why necessary** | Under Option A, accumulated remainders can equal or exceed one Unit Value (Q-QB-40). PC-DEC-3's formula asserts `0 ≤ R < UV` for a single contribution. Whether the term requires propriety in the accumulated case is unresolved (Q-QB-40, Q-QB-41, Q-QB-42). |
| **Depends on it** | Whether Option A remains viable (PQ-3); the meaning of "Monetary Remainder" in accumulated contexts |
| **Candidates** | (a) proper remainder required · (b) improper accumulated remainder permitted and renamed · (c) defer |
| **Risks** | If propriety is required, Option A produces a defective concept for multi-contribution sequences. |
| **Blocks** | GQ-PE-6 partially (only if A is contemplated) |
| **Related** | Conflict C-10 |

---

## PQ-9 — How is `ABSENT` treated for entitlement (SD-017)?

| Field | Content |
|---|---|
| **Why necessary** | The implementation already treats `ABSENT` as non-consuming and releases entitlement on correction, while **SD-017 is OPEN / OPEN**. The behaviour has no business-truth standing. |
| **Depends on it** | Any ratification of consumption rules; GQ-PE-8 invariants §9.4–9.5; D-04's suspension rule |
| **Candidates** | (a) ABSENT preserves entitlement (current behaviour) · (b) ABSENT consumes · (c) ABSENT is handled by a separate administrative rule |
| **Risks** | Leaving it open means the shipped behaviour continues to apply an ungoverned rule. |
| **Blocks** | Neither directly; blocks ratification of consumption governance |
| **Related** | Conflict C-12 |

---

## PQ-10 — Are SD-022, SD-031 and SD-033 formally ratified?

| Field | Content |
|---|---|
| **Why necessary** | GQ-PE-8's declared hard dependencies. All three are **CONFIRMED — RATIFICATION NEEDED**. Until ratified, GQ-PE-8 cannot be ratified. |
| **Depends on it** | GQ-PE-8 ratification; carry-over and transfer semantics |
| **Candidates** | (a) ratify each as written · (b) ratify with qualification · (c) keep deferred |
| **Risks** | SD-022/023 carry-over mechanics are themselves partially open (period boundaries, expiry). SD-031/033 depend on transfer semantics that GQ-PE-8 defines. |
| **Blocks** | **GQ-PE-8 (directly)** |
| **Related** | GQ-PE-8 v0.4 §11.1 |

---

## PQ-11 — Is SD-023 part of the GQ-PE-8 dependency set?

| Field | Content |
|---|---|
| **Why necessary** | SD-023 (carry-over across periods) is CONFIRMED — RATIFICATION NEEDED and directly informs carry-over, but the dependency map does not list it. GQ-PE-8 v0.4 acknowledges it without adding it. |
| **Depends on it** | Whether GQ-PE-8's carry-over element can be considered covered |
| **Candidates** | (a) keep the declared set unchanged · (b) add SD-023 formally |
| **Risks** | Adding a dependency changes the readiness calculus for GQ-PE-8. |
| **Blocks** | GQ-PE-8 (indirectly) |
| **Related** | GQ-PE-8 v0.4 §7, §11 |

---

## Queue Summary

| PQ | Question | Blocks GQ-PE-6 | Blocks GQ-PE-8 | Critical path |
|---|---|---|---|---|
| PQ-1 | Sufficiency Predicate (SP-DEC-1) | No | No | **Yes (root)** |
| PQ-2 | U-1 / U-2 / U-3 | **Yes** | Partially | **Yes** |
| PQ-3 | Quantity Basis A/B/C | **Yes** | Arithmetic only | **Yes** |
| PQ-4 | Overconsumption (merge D-04/D-07) | Partially | Partially | No |
| PQ-5 | Refund/reversal deferral | No | No | No |
| PQ-6 | Correction event | No | No | No |
| PQ-7 | Cross-version accumulation | Partially | No | No |
| PQ-8 | Proper remainder (R < UV) | Partially | No | No |
| PQ-9 | `ABSENT` / SD-017 | No | No | No |
| PQ-10 | Ratify SD-022/031/033 | No | **Yes** | Separate track |
| PQ-11 | Add SD-023 to GQ-PE-8 deps | No | Indirectly | No |

**Critical path to GQ-PE-6:** PQ-2 → PQ-3 (with PQ-7/PQ-8 as conditionals).
**Critical path to GQ-PE-8:** PQ-10 (independent of the GQ-PE-6 track).

---

## What This Queue Does Not Do

- It does not decide any item.
- It does not create decision IDs.
- It does not convert a recommendation into a decision.
- It does not authorise implementation, schema, events, APIs, tests, or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial decision queue (PQ-1…PQ-11). |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — pointer to the Unit Value Revaluation decision queue. PQ-1…PQ-11 unchanged. |

---

## Supplement S-1 — Unit Value Revaluation Decisions (separate queue)

**Appended 2026-11-13 (Rev 1.1). Pointer only. PQ-1…PQ-11 above are unaltered.**

### S-1.1 Why a separate queue

The Project Owner has approved three Unit Value Revaluation decisions in conversation (UVR-01…UVR-03). They raise questions that are **independent of** the GQ-PE-6 / Quantity Basis critical path and must not be merged into it.

They are queued in:

> `backend/governance/I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` — **UVR-Q1 … UVR-Q11**

### S-1.2 Cross-reference

| UVR queue item | Corresponds to |
|---|---|
| UVR-Q1 — definition of revaluation | no PQ equivalent — new concept |
| UVR-Q2 / Q3 — remainder conversion | related to, but not the same as, PQ-8 (proper remainder) |
| UVR-Q6 / Q7 — version transition | related to PQ-7 (cross-version accumulation), different object |
| UVR-Q10 — overconsumption interaction | related to PQ-4 |
| UVR-Q11 — `ABSENT` / failed attempts | related to PQ-9 (SD-017) |

**No PQ is superseded, merged, or renumbered by this supplement.** The two queues run in parallel and neither blocks the other.
