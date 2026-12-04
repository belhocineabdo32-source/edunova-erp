# I-004 — Unit Value Revaluation: Conversation-Approved Decisions

**Document Type:** Governance Register — Decision Provenance (supplemental)
**Status:** **RECORD OF CONVERSATION APPROVALS — NOT RATIFIED — NOT REGISTERED AS GOVERNANCE DECISIONS**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0
**Scope:** UVR-01, UVR-02, UVR-03 — Unit Value Revaluation decisions approved in conversation.
**Companion documents:** `I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md`, `I-004_UNIT_VALUE_VERSION_TRANSITION_DECISION_PREPARATION.md`, `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md`

---

## 0. Status Declaration

This register ratifies nothing. It records three Project Owner approvals expressed in conversation so that they are traceable and their dependencies are explicit.

**Classification of every entry:**

> **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED OR RATIFIED**

Nothing here authorizes implementation, schema, events, APIs, or technical design. Nothing here reopens ADR-045, ADR-046, ADR-047, GQ-PE-1, GQ-PE-2, the Identity Anchor, SD-026-D, or any ratified decision.

---

## 1. Scope Expansion Notice

The four audit artifacts of 2026-11-13 (`I-004_CONVERSATION_APPROVED_DECISIONS_REGISTER.md`, `I-004_GQ_PE6_FINAL_DEPENDENCY_AND_READINESS_AUDIT.md`, `I-004_GOVERNANCE_DECISION_CONSISTENCY_AUDIT.md`, `I-004_PROJECT_OWNER_DECISION_QUEUE.md`) covered the **D-01…D-07** family. That scope did not include Unit Value Revaluation.

**The coverage gap was a scope limitation, not an error in those documents.** This register extends the record with a separate decision family. D-01…D-07 and UVR-01…UVR-03 are kept in separate documents and separate identifier families; they are not merged.

---

## 2. What "Unit Value Revaluation" Means Here

The term is **not defined anywhere in the repository**. No governance artifact — ADR, SD, GQ-PE, SP-DEC, QB, Decision Record, or preparation — uses "revaluation". A repository-wide search returned zero matches before this document.

Consequently this register records the approvals **exactly as expressed** and does not supply a definition the corpus lacks. What the corpus *does* govern is:

| Concept | Status | Source |
|---|---|---|
| Unit Value as a calculation input | **GOVERNED** | PC-DEC-3 (`I-004_GQ_PE1_DECISION_RECORD.md §16.1`) |
| Which version's Unit Value applies to a contribution | **GOVERNED — F1-Q5** | Version-aware evaluation is a semantic requirement of G-DEC-5 |
| Whether a later Unit Value version may re-evaluate an already-converted amount | **OPEN — NOT GOVERNED** | GQ-IA-07; Q-QB-17/18/19/21; EL-DEC-4 `[D] OPEN` |
| Conversion of a monetary **remainder** into units | **OPEN — NOT GOVERNED** | GQ-IA-25; `MONETARY_REMAINDER_AGGREGATION_DECISION_RECORD_DRAFT.md` (DRAFT) |

Anything the approvals require beyond these rows is new, and is marked as such below.

---

## 3. UVR-01 — Revaluation Trigger

| Field | Content |
|---|---|
| **Approved selection** | **A — Consumption Attempt** |
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED OR RATIFIED** |
| **Scope** | What event triggers a Unit Value revaluation check. |

**Approved content.** A consumption attempt triggers the Unit Value revaluation check. The trigger is **the attempt itself**, not necessarily successful consumption. Revaluation and consumption are **separate operations**. The decision does **not** authorize a unit deduction when the attempt fails.

**What the approval does not supply.** It does not state *what is revalued*, *against which amount*, or *why* a consumption attempt rather than a contribution event is the trigger. Those are recorded as open in §6 and in the version-transition preparation.

**Related existing governance.**

| Artifact | Statement | Status |
|---|---|---|
| PC-DEC-3 | `N = floor(FC / UV)` — calculation at contribution evaluation | **RATIFIED** |
| SD-015 | Attendance (PRESENT/LATE) consumes entitlement | CONFIRMED — **RATIFICATION NEEDED** |
| C-8 / C-9 | Balance is a lifecycle state; usability is a separate determination | **GOVERNED** |
| F1-Q5 | Each contribution evaluated against the version governing it | **GOVERNED** |
| D-01 (conversation) | Consumption attempts do **not** trigger Sufficiency re-evaluation | conversation approval |

---

## 4. UVR-02 — Failed Attempt Persistence

| Field | Content |
|---|---|
| **Approved selection** | **A — Revaluation Persists** |
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED OR RATIFIED** |
| **Scope** | Whether a failed consumption attempt cancels an already-triggered revaluation. |

**Approved content.** A failed or rejected consumption attempt does **not** cancel an already-triggered revaluation. The revaluation result remains recorded. A failed attempt does **not** deduct a lesson unit. Revaluation persistence and consumption success are **independent facts**.

**Approved worked example** (reproduced exactly; illustrative only, authorizes nothing):

| Step | Value |
|---|---|
| Remaining monetary amount | **700 DA** |
| Applicable Unit Value | **400 DA** |
| Revaluation result | **1 unit + 300 DA monetary remainder** |
| Consumption attempt | **rejected** |
| Revaluation result | **persists** |
| Lesson unit consumed | **none** |

**Critical observation recorded by this audit (not a decision).** The worked example applies the floor operation to a *monetary amount described as "remaining"* rather than to a Financial Contribution. Converting a monetary remainder into units is precisely the operation the corpus leaves **OPEN**:

- **GQ-IA-25** — monetary remainder accumulation — `OPEN — NOT GOVERNED`.
- `MONETARY_REMAINDER_AGGREGATION_DECISION_RECORD_DRAFT.md` — **DRAFT**, with Decision Item 2 (conversion) explicitly undecided; 2-A / 2-B / 2-C all still available.
- **PC-DEC-3** applies its formula to a *Financial Contribution*, not to a post-conversion remainder.

The example therefore **illustrates the approved semantics** as instructed, and simultaneously **depends on an undecided question**. This is recorded as conflict **C-13** in the dependency audit. It is not resolved here.

---

## 5. UVR-03 — Idempotent Revaluation

| Field | Content |
|---|---|
| **Approved selection** | **A — Idempotent Revaluation** |
| **Provenance** | Project Owner instruction, 2026-11-13. No repository artifact. |
| **Status** | **PROJECT OWNER APPROVED IN CONVERSATION — NOT YET FORMALLY RECORDED OR RATIFIED** |
| **Scope** | Duplicate prevention **per Unit Value version**. |

**Approved content.** A revaluation must not be applied more than once for the **same applicable Unit Value version**. Repeated attempts under the same Unit Value version must not duplicate the conversion. The previously recorded revaluation result remains stable for that version. **A new Unit Value version may permit a new revaluation, subject to a separately governed version-transition policy.**

**Explicit limit in the approval.** *"Do not interpret idempotency as deciding how monetary balances are carried across versions."*

**Observation recorded by this audit (not a decision).** The clause *"a new Unit Value version may permit a new revaluation"* creates a **double-conversion surface**: if 700 DA is converted at UV 400 → 1 unit + 300 DA, and the same 700 DA is later re-converted at UV 350 → 2 units, the same monetary value yields units twice unless the version-transition policy prevents it. The approval defers that policy. Recorded as conflict **C-15**.

**Related governance on version identity.**

| Artifact | Statement | Status |
|---|---|---|
| F1-Q5 | Applicable version determines the Unit Value used for evaluation | **GOVERNED** |
| GQ-IA-07 | What happens when the Financial Basis version changes | **OPEN — NOT GOVERNED** |
| GQ-IA-12 | Can one entitlement span multiple Financial Basis versions | **OPEN — NOT GOVERNED** |
| Q-QB-17/18/19 | Accumulation across versions; which UV applies; combining UVs | **OPEN — NOT GOVERNED** |
| Q-QB-21 | Does a pricing change retroactively alter a completed calculation | **OPEN — NOT GOVERNED**; EL-DEC-4 `[D] OPEN` |

**Unit Value version ≠ Financial Basis version.** The corpus does not state that they are identical. F1-Q5 ties the applicable Unit Value to the Financial Basis version that governs a contribution; it does not establish that a Unit Value has no independent version. The identification is `OPEN — NOT GOVERNED` and is not assumed in this document.

---

## 6. Mandatory Semantic Separation — Sufficiency Re-evaluation vs Unit Value Revaluation

These are **different governance processes**. This register does not merge their triggers, purposes, calculations, or records.

| Dimension | **Sufficiency Re-evaluation** (D-01) | **Unit Value Revaluation** (UVR-01…03) |
|---|---|---|
| Question asked | Does the accumulated contribution satisfy the governed Sufficiency Predicate? | How is an applicable monetary amount converted into units using the relevant Unit Value? |
| Trigger (conversation approvals) | Financially material events: new contribution, confirmed correction, completed refund/reversal | A consumption attempt |
| Explicit exclusion | Consumption attempts do **not** independently trigger | — |
| Predicate involved | SP-DEC-1 (OPEN) | None |
| Quantity involved | None (boolean/predicate) | Unit Value conversion |
| Persistence on failure | Not addressed | Revaluation persists (UVR-02) |
| Repeat behaviour | Not addressed | Idempotent per UV version (UVR-03) |
| Governing status | SP-DEC-1…7 **OPEN** | **No source concept exists** |

> **A consumption attempt can trigger Unit Value revaluation without independently triggering Sufficiency re-evaluation.** The two approvals are compatible on this point and are to be applied separately.

---

## 7. Identifier Status

| Item | Finding |
|---|---|
| Repository decision ID for any of these three semantics | **None exists** |
| Pre-existing `UVR-` prefix anywhere in the repository | **None** (`grep` across `backend/governance/` and `governance/` returned zero matches) |
| `UVR-01`, `UVR-02`, `UVR-03` | **Labels supplied by the Project Owner's instruction.** They are used here for traceability only. They are **not** repository-registered identifiers and require explicit Project Owner approval before formalization |
| Overlap with SD-033 | **None.** SD-033 is subject-change transfer; Unit Value revaluation is a separate subject (see dependency audit §5) |

**No identifier was invented.** The three labels are quoted from the authorization, not created by this audit.

---

## 8. Open Points Carried Forward

| # | Point | Status |
|---|---|---|
| 1 | What "Unit Value revaluation" computes, and against which amount | **OPEN — NOT GOVERNED** |
| 2 | Whether "remaining monetary amount" in the UVR-02 example is an unconverted remainder, an unallocated contribution, or outstanding | **OPEN — NOT GOVERNED** |
| 3 | Whether converting a monetary remainder requires GQ-IA-25 / Decision Item 2 | **OPEN — NOT GOVERNED** |
| 4 | What permits a new revaluation under a new Unit Value version | **OPEN — NOT GOVERNED** |
| 5 | Whether Unit Value version and Financial Basis version are the same | **OPEN — NOT GOVERNED** |
| 6 | Whether a version change alone triggers revaluation (UVR-01 says consumption attempt) | **OPEN — NOT GOVERNED** |
| 7 | Where a "revaluation result" is recorded | **OPEN — NOT GOVERNED** |

---

## 9. What This Register Does Not Do

- Does not ratify UVR-01, UVR-02 or UVR-03.
- Does not register the `UVR-` identifiers.
- Does not merge them with D-01…D-07.
- Does not resolve any conflict or open question.
- Does not authorize implementation, schema, events, APIs, tests, or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial record of UVR-01…UVR-03; scope expansion of the 2026-11-13 audit set. |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — correction C-19: the definition of Revaluation must remain open. No approved selection changed. |

---

## Supplement S-1 — Correction C-19: The Definition of Revaluation Must Remain Open

**Appended 2026-11-13 (Rev 1.1). Nothing above is rewritten. Where a phrase above implied a definition, this supplement records the corrected interpretation and preserves the original as historical audit wording.**

### S-1.1 The problem

§6 of this register described the Unit Value Revaluation question as:

> *"How is an applicable monetary amount converted into units using the relevant Unit Value?"* *(original wording, lines 145)*

**That phrasing is too narrow.** It assumes:
- that revaluation **converts a monetary amount**,
- that the conversion uses **the relevant Unit Value**, and
- that its output is **units**.

None of those is established by any repository source, and UVR-Q1 leaves the operation's meaning unresolved.

### S-1.2 Corrected framing

The question is:

> **What operation does Unit Value Revaluation represent, and what inputs, outputs, and governing boundaries define it?**

### S-1.3 Status of every component

| Component | Status |
|---|---|
| The precise operation Revaluation represents | **OPEN — NOT GOVERNED** |
| Its **input** | **OPEN — NOT GOVERNED** |
| Its **output** | **OPEN — NOT GOVERNED** |
| Its relationship to **PC-DEC-3** | **OPEN — NOT GOVERNED** |
| Whether it **converts a Monetary Remainder** | **OPEN — NOT GOVERNED** |
| Whether it **recalculates an entitlement quantity** | **OPEN — NOT GOVERNED** |
| Whether it **creates a separate record** | **OPEN — NOT GOVERNED** |

### S-1.4 What the Project Owner did approve

The Project Owner approved **three semantics**, and only those:

1. **UVR-01** — the *trigger* is a consumption attempt, not successful consumption.
2. **UVR-02** — the revaluation *persists* after a failed attempt, and a failed attempt deducts no unit.
3. **UVR-03** — the revaluation is *idempotent per Unit Value version*.

> **Approving a trigger, a persistence rule and an idempotency rule does not define the operation those rules apply to.** The approval governs *when* and *how often*; it does not govern *what is computed*.

### S-1.5 The UVR-02 worked example is illustrative only

The 700 DA / 400 DA example in §4 demonstrates the approved semantics — a result persisting after a rejected attempt, with no unit consumed. It is **not**:

- a general calculation rule;
- evidence that remainder conversion is governed;
- a definition of what "remaining monetary amount" means;
- an authorization to apply floor arithmetic to any monetary figure.

Applying the example as a rule would decide **GQ-IA-25** and **Decision Item 2** of the Monetary Remainder Aggregation draft by implication. Those remain `OPEN` / `DRAFT`.

### S-1.6 Historical wording retained

§2 and §6 above are preserved unchanged as the record of what was written on 2026-11-13. Their *scope* statements remain accurate; their *definitional* implication is corrected here.

**No approved selection, meaning, or status of UVR-01…UVR-03 is changed by this supplement.**
