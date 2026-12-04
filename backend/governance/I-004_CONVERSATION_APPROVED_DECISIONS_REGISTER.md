# I-004 — Conversation-Approved Decisions Register

**Document Type:** Governance Register — Decision Provenance
**Status:** **RECORD OF CONVERSATION APPROVALS — NOT RATIFIED — NOT REGISTERED AS GOVERNANCE DECISIONS**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Implementation Authorization:** **NOT GRANTED**
**Technical Design Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0
**Scope:** D-01 through D-07 — decisions approved by the Project Owner in the current discussion, recorded here for provenance and reconciliation only.

---

## 0. Status Declaration

This register does **not** ratify anything. It records Project Owner approvals expressed in conversation so that they are traceable, that their dependencies are explicit, and that no reader mistakes them for repository decisions.

**The repository contains no decision record for any of D-01 through D-07.** Each entry is therefore classified:

> **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED**

Nothing in this register:

- reopens ADR-045, ADR-046, ADR-047, GQ-PE-1, GQ-PE-2, MP-1, SD-026-D, or any ratified decision;
- authorizes implementation, schema, events, APIs, or technical design;
- resolves SP-DEC-1…SP-DEC-7, GQ-PE-6, GQ-PE-8, or Quantity Basis A/B/C.

**Provenance convention.** "Conversation" means the Project Owner's instruction transmitted on 2026-11-13 in the current discussion. That instruction is the sole source for each D-entry. Where a decision's meaning depends on a repository artifact, the artifact is cited.

---

## 1. Register Summary

| ID | Title | Domain | Depends on | Conflict found | Formalization blocker |
|---|---|---|---|---|---|
| D-01 | Sufficiency Re-evaluation Trigger Policy | Sufficiency | SP-DEC-1, SP-DEC-3 | None direct; DEPENDENT | SP-DEC-1 undecided |
| D-02 | GQ-PE-6 Lifecycle Preference: UPDATE | Lifecycle | Identity Anchor D (ratified) | **C-01** (UPDATE gloss vs U-1) | U-1/U-2/U-3 unresolved |
| D-03 | Accumulated Recalculation Semantics | Quantity / Balance | Quantity Basis, PC-DEC-3 | **C-02, C-03, C-09** | Option B not selected |
| D-04 | Downward Adjustment After Consumption | Balance / Exception | SD-015, C-8 | **C-07** (state undefined) | Overconsumption concept undefined |
| D-05 | Financial Correction Event | Finance | SD-026-D D-1/D-3 | None direct; new event | No correction event in ADR-035 §7 |
| D-06 | Refund and Reversal Event | Finance | ADR-040 (recording only) | **C-05** (explicit deferral) | Scope change from DEFERRED |
| D-07 | Entitlement Overconsumption | Balance / Exception | D-04 | **C-06** (duplicates D-04) | Same as D-04 |

---

## 2. D-01 — Sufficiency Re-evaluation Trigger Policy

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | When Sufficiency is re-evaluated. Not what Sufficiency *is*. |

**Approved content.** Sufficiency is re-evaluated when a financially material event occurs — a new financial contribution, a confirmed financial correction, or a completed refund or reversal. A consumption attempt does not independently trigger a financial Sufficiency recalculation. A failed consumption attempt must not change financial contribution or create another entitlement.

**Related existing decisions.**

| Artifact | Statement | Status |
|---|---|---|
| `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` SP-DEC-3 | "How does sufficiency interact with accumulated contribution?" | **OPEN — depends on SP-DEC-1** |
| Same, line 216 | *"Accumulated contribution changes over time — Does sufficiency re-evaluate on each accumulation event?"* (listed as unresolved) | **OPEN** |
| Same, SP-DEC-1 | The Sufficiency Predicate itself | **OPEN — REQUIRES PROJECT OWNER DECISION** |
| `I-004_GQ_PE6_QUANTITY_BASIS_DECISION_PREPARATION.md` Q-QB-12 | Consumption is a balance operation (C-8, SD-015), not a financial fact — **GOVERNED: NO** | **GOVERNED** |
| `I-004_PARTIAL_..._GOVERNANCE.md` C-4 / C-8 / C-9 | Calculation ≠ Sufficiency ≠ Usability | **GOVERNED** |

**Assessment.**
- D-01 is **not a conflict** with SP-DEC-3; it answers the *trigger* question that SP-DEC-3 leaves open. But SP-DEC-3's substance ("how sufficiency interacts with accumulated contribution") remains open, and SP-DEC-1 — the predicate itself — is undecided.
- D-01's exclusion of consumption as a financial trigger **is supported** by Q-QB-12 and by the C-4/C-8 separation. No conflict.
- **Dependency:** D-01 cannot be formalized before SP-DEC-1, because "re-evaluate Sufficiency" refers to a predicate that does not yet exist. Classification: **DEPENDENT — not blocked by ambiguity, blocked by prerequisite.**

**Outstanding clarification.** Whether a *disqualifying* fact (SD-026-D D-4, CANCELLED) counts as a "financially material event" for re-evaluation. Not stated in the approval. Recorded as OPEN.

---

## 3. D-02 — GQ-PE-6 Lifecycle Preference: UPDATE

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | GQ-PE-6 **lifecycle** dimension only. Not identity, not quantity basis, not balance. |

**Approved content.** UPDATE rather than creating a duplicate entitlement for the same entitlement context: preserve the existing `LessonEntitlement` identity; do not create a duplicate for the same governed identity context; recalculate entitlement quantity from the correct accumulated financial contribution; preserve historical consumption; do not restore consumed units through recalculation.

**Identity disambiguation (mandatory).**

| Dimension | Status |
|---|---|
| **Identity Anchor** — D — ENROLLMENT / SUBJECT | **DECIDED / RATIFIED BY PROJECT OWNER** (`I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_RECORD.md`, 2026-10-08) — **not reopened** |
| **Lifecycle** — UPDATE vs NEW vs REPLACE | **OPEN** in every existing artifact; D-02 is the first approval |
| **Quantity Basis** — incremental vs accumulated | **OPEN** — A/B/C NOT SELECTED |
| **GQ-PE-8** — balance semantics | **DRAFT v0.4, NOT RATIFIED** |

D-02 concerns the second row only. It does not alter the Identity Anchor and does not decide Quantity Basis.

**Conflict C-01 — the source's own gloss of UPDATE contradicts the approved semantics.**

| Source | Statement |
|---|---|
| `I-004_GQ_PE6_LIFECYCLE_DECISION_PREPARATION.md` §2.5 | Alternative **A — UPDATE**: *"the original 4 units remain + 4 new units are added"* |
| Same, §9.3 | UPDATE is under-determined: **U-1** quantity-update, **U-2** balance-update, **U-3** additive-extension. *"The corpus does not select among U-1, U-2, and U-3."* |
| Project Owner, D-02 | UPDATE = *"recalculate entitlement quantity from the correct accumulated financial contribution"* |

The §2.5 gloss describes **U-3 (additive extension — original units remain)**, whereas D-02 describes **U-1 (quantity restated)**. These are different semantics that coincide numerically only in the no-consumption case.

**Conflict C-03 — U-1 presupposes an ungoverned property.**

`I-004_GQ_PE6_LIFECYCLE_DECISION_PREPARATION.md` §9.5 records: *"A created entitlement's quantity is mutable"* → `OPEN — NOT GOVERNED`; *"Whether a computed fact becomes a mutable object property"* → `OPEN — NOT GOVERNED`.

D-02's "recalculate entitlement quantity" requires exactly that property. **Formalizing D-02 therefore requires a new decision on mutable total quantity** (or a restatement in terms of a distinct balance property, which is U-2 and would fall under GQ-PE-8).

**Assessment.** D-02 is a genuine approval, but it is **not formalization-ready**. It selects the UPDATE family and, by its wording, prefers U-1 — a sub-reading the corpus explicitly leaves open, and which depends on a property the corpus does not establish.

---

## 4. D-03 — Accumulated Recalculation Semantics

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | The arithmetic of recalculation: what the new total is, and how remaining is derived. |

**Approved content.**
`UpdatedTotal = entitlement quantity determined from the correct accumulated contribution.`
`Remaining = UpdatedTotal − PreviouslyConsumed.`
Explicitly **not** `PreviousTotal + AccumulatedTotal` — the accumulated quantity is not added a second time.

**Verification against the ratified baseline.**

| Source | Statement | Verdict |
|---|---|---|
| SD-026-D **D-1** | *"Partial payments are accumulated as governed financial contributions. Enrollment subsequently evaluates the accumulated financial contribution…"* | **Supports** the accumulated input |
| SD-026-D **D-2** | *"Accumulated financial contribution **may** be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled…"* | **Permissive only** — does not mandate |
| MP-1 | *"Payments allocated to the same Financial Basis are accumulated as a governed financial contribution."* | **Supports the premise**, not the calculation input |
| PC-DEC-3 | `N = floor(FC / UV)`, `R = FC − N·UV` | **Compatible** |
| C-4 (`PARTIAL_...` §C-4) | *"…computation of entitlement quantity **from the Accumulated Contribution**…"* | **Wording favours accumulated**; but Q-QB-04 records whether C-4 is permissive, mandating or exclusionary as `OPEN — NOT GOVERNED` |
| Quantity Basis prep | Options A (incremental), B (accumulated), C (hybrid) — **NOT SELECTED** | **OPEN** |

**Conflict C-02 — D-03's formula entails a Quantity Basis input choice that the Project Owner has not made.**

`N_B = floor(Σcᵢ / UV)` is Option B's arithmetic. D-03's "quantity determined from the correct accumulated contribution" is that same input. In the corpus's own 1000 + 750 example: **Option A yields 7 units; Option B yields 8**. D-03 as written produces the Option B result.

The instruction accompanying this audit says *"Do not automatically select Quantity Basis Option B merely because this decision refers to accumulated contributions."* D-03 does not literally name Option B, but **its arithmetic is indistinguishable from Option B** unless a hybrid (Option C) is later defined that reaches 8 by a different route.

**Conflict C-03 (see D-02)** — U-1's mutable quantity is ungoverned.

**Conflict C-09 — cross-version accumulation is undefined.** Q-QB-17 (`OPEN`), Q-QB-18 (`OPEN — no single UV applies`), Q-QB-19 (`OPEN`). D-03 says "the correct accumulated contribution" but the corpus does not define accumulation across a Financial Basis version boundary.

**Assessment.** D-03 is internally coherent and consistent with D-1/D-2/MP-1/PC-DEC-3, but it **presupposes an unmade Quantity Basis selection** and an **undefined cross-version rule**. It is a **candidate semantic definition**, not yet a governed rule.

---

## 5. D-04 — Downward Adjustment After Consumption

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | What happens when recalculation falls below consumed units. |

**Approved content.** Preserve consumption history; never delete consumed units from historical records; do not allow negative remaining entitlement; record an explicit exceptional state `ENTITLEMENT_OVERCONSUMED`; suspend additional consumption until resolved; do not automatically create a financial debt or refund claim.

**Related existing decisions.**

| Source | Statement | Status |
|---|---|---|
| SD-015 | *"When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented."* | CONFIRMED — **RATIFICATION NEEDED** |
| C-8 | *"current number of unconsumed entitlement units… a lifecycle STATE, not a creation condition"* | GOVERNED |
| C-10 | Outstanding is a financial FACT; SD-028 confirms it does not block attendance | GOVERNED |
| SD-028 | Outstanding does not block attendance | CONFIRMED — RATIFICATION NEEDED |

**Conflict C-07 — `ENTITLEMENT_OVERCONSUMED` is not defined anywhere.** Neither C-8 nor any SD record contemplates a negative or over-consumed balance. The state is **PROPOSED**, not governed. Its lifecycle, resolution paths, and interaction with C-10 are all `OPEN — NOT GOVERNED`.

**Assessment.** D-04 is a **proposed new decision** requiring a proposed ID. It does not contradict any ratified rule; it introduces a concept the corpus lacks. It also **overlaps D-07** (see C-06).

---

## 6. D-05 — Financial Correction Event

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | How a correction to an existing financial contribution is represented and propagated. |

**Approved content.** An independent correction event; preserve the original financial event; link the correction to the original contribution; recalculate the valid accumulated contribution; trigger Sufficiency re-evaluation; update the existing entitlement per D-02; preserve previous consumption. Finance remains the owner of monetary truth.

**Related existing decisions.** ADR-035 (Finance = AR, monetary truth); ADR-046 (Enrollment owns entitlement); SD-026-D **D-3** (allocation is monetary truth).

**Assessment.**
- **Finance ownership is preserved** — the correction is a Finance fact, consistent with ADR-035 and D-3.
- **No correction event exists.** `ADR-035 §7` ratifies six events: `ContractCreated`, `ContractActivated`, `ContractCancelled`, `InvoiceIssued`, `PaymentRecorded`, `InvoiceSettled`. ADR-040 adds `RefundRecorded`. A `FinancialCorrection` event would be **new** → PROPOSED ID required.
- D-05 inherits D-01's dependency on SP-DEC-1 and D-02/D-03's unresolved semantics.
- No direct conflict found.

---

## 7. D-06 — Refund and Reversal Event

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | Completed refund/reversal → financial fact → entitlement recalculation. |

**Approved content.** A completed refund or reversal is a separate event linked to the original contribution; preserve the original payment event; a refund *request* is not a completed refund; recalculate net valid contribution only after Finance confirms completion; trigger Sufficiency re-evaluation; preserve entitlement identity and consumption history; apply the overconsumption policy where necessary.

**Conflict C-05 — D-06 is a governance scope change against an explicit deferral.**

| Source | Statement |
|---|---|
| `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md:80` | *"Refunds → entitlement effect \| **DEFERRED** \| Separate governance"* |
| Same `:81` | *"Reversals → entitlement effect \| **DEFERRED** \| Separate governance"* |
| `STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md:151` | *"How does refund affect entitlement? \| **DEFERRED**"* |
| Same `:152` | *"How does reversal affect entitlement? \| **DEFERRED**"* |
| Same `:204` | *"Refund — **DEFERRED** — ADR-040 refund ownership is ratified; **entitlement effect is not**"* |

D-06 proposes exactly the behaviour those four rows defer. **This is not an override and is not treated as one here.** Formalizing D-06 requires an explicit Project Owner act that names the deferral and lifts it — not a silent supersession.

**Assessment.** D-06 is coherent and aligns with Finance's ownership of the refund *fact* (ADR-040). Its **entitlement consequence is new scope**. It is the single most consequential of the seven decisions in governance terms.

---

## 8. D-07 — Entitlement Overconsumption

| Field | Content |
|---|---|
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED** |
| **Scope** | The overconsumption condition and its handling. |

**Approved content.** Record `ENTITLEMENT_OVERCONSUMED`; remaining must not go negative; preserve all historical consumption; prevent further consumption until resolution; route to a separately governed administrative/financial resolution; no automatic student debt or refund obligation.

**Conflict C-06 — D-07 restates D-04.** Every clause of D-07 appears in D-04. Two separate decision records with the same content would create duplicate governance.

**Recommendation (not a decision):** treat D-07 as the **detail clause of D-04**, or merge them into one decision with a single proposed ID. The audit does not merge them unilaterally.

---

## 9. Formalization Requirements (all D-decisions)

No D-decision may be formalized until all of the following are recorded:

| # | Requirement | Applies to |
|---|---|---|
| 1 | A proposed decision ID, approved by the Project Owner | all |
| 2 | An explicit status line distinguishing conversation approval from ratification | all |
| 3 | Resolution of the dependency named in §1 | all |
| 4 | Confirmation that no ratified decision is reopened | all |
| 5 | For D-02: the U-1 / U-2 / U-3 reading | D-02 |
| 6 | For D-03: whether Option B is being selected or presupposed | D-03 |
| 7 | For D-06: an explicit act lifting the deferral | D-06 |
| 8 | For D-04/D-07: one consolidated overconsumption decision | D-04, D-07 |

---

## 10. What This Register Does Not Do

- It does not ratify D-01…D-07.
- It does not create decision IDs.
- It does not resolve any conflict.
- It does not reopen or amend ADR-045, ADR-046, ADR-047, GQ-PE-1, GQ-PE-2, MP-1, SD-026-D, or any ratified record.
- It does not authorize implementation, schema, events, APIs, tests, or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial register — D-01…D-07 recorded from conversation, reconciled against the repository corpus. |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — scope expanded to a second decision family. No existing content changed. |

---

## Supplement S-1 — Scope Expansion: Unit Value Revaluation Family

**Appended 2026-11-13 (Rev 1.1). This section adds a scope note only. Nothing above it was altered, and none of the conclusions above were retracted.**

### S-1.1 What changed

The Project Owner has additionally approved three Unit Value Revaluation decisions in conversation. They are recorded in a **separate** document:

> `backend/governance/I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md`

with the same provenance classification used here:

> **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED OR RATIFIED**

### S-1.2 Why this register was not extended in place

D-01…D-07 and UVR-01…UVR-03 are separate decision families with separate subjects, separate dependencies and separate identifier labels. Mixing them in one register would invite the very conflation the corpus warns against — in particular between **Sufficiency Re-evaluation** (D-01) and **Unit Value Revaluation** (UVR-01).

### S-1.3 Relationship to D-01…D-07

| Statement | Verdict |
|---|---|
| Any UVR decision supersedes a D-decision | **No** |
| Any D-decision supersedes a UVR decision | **No** |
| They share a trigger | **No** — D-01 excludes consumption attempts as a *financial sufficiency* trigger; UVR-01 makes the attempt a *revaluation* trigger |
| They must be recorded together | **No** |

### S-1.4 Was the original register wrong?

**No.** Its scope was the D-family. Unit Value Revaluation was outside that scope. This supplement records a scope expansion, not a correction.

### S-1.5 Companion documents

| Document | Contents |
|---|---|
| `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` | UVR-01…03, provenance, worked example, open points |
| `I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md` | Relationship matrix, SD-033 distinction, conflicts C-13…C-18 |
| `I-004_UNIT_VALUE_VERSION_TRANSITION_DECISION_PREPARATION.md` | V-1…V-9 open questions; no options selected |
| `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` | UVR-Q1…Q11 |

**No ratification, no identifier registration, no implementation authorization is created by this supplement.**
