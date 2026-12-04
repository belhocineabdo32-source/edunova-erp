# I-004 — Unit Value Version Transition — Decision Preparation

**Document Type:** Governance Decision Preparation
**Status:** **DECISION PREPARATION — PRE-DECISION — NO OPTION SELECTED**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0
**Scope:** What happens when a new Unit Value version becomes applicable after a revaluation has already been persisted.

---

## 1. Status Declaration

This is a preparation artifact. It **selects nothing**. It records what the corpus governs, what it leaves open, and what a future decision would have to cover.

Where the corpus does not establish a fact, this document writes **OPEN — NOT GOVERNED**.

---

## 2. The Question

> **When a new Unit Value version becomes applicable after a previous revaluation has already been persisted, what happens?**

Related but distinct: GQ-IA-07 — *"What happens when the Financial Basis version changes?"* — **OPEN — NOT GOVERNED** (`I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md:1855`).

---

## 3. What the Corpus Establishes

### 3.1 Governed

| Fact | Source | Status |
|---|---|---|
| Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution; the applicable version determines the Unit Value | **F1-Q5** (quoted in `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md:1075–1085`) | **GOVERNED** — a semantic requirement of G-DEC-5 |
| Contributions must remain interpreted against their applicable Financial Basis version | F1-Q5 | **GOVERNED** |
| The Financial Basis is versioned and effective-dated | **G-DEC-5** (`I-004_GDEC_RATIFICATION_DECISION.md §4.5`) | **RATIFIED** |
| Finance allocation determines the contribution allocated to the relevant Financial Basis; it does not by itself define which version governs | F1-Q5 | **GOVERNED** |
| Which version's effective dates govern a contribution's Unit Value | **Q-QB-20** | **GOVERNED by F1-Q5** |

### 3.2 Explicitly not governed

| Fact | Source | Status |
|---|---|---|
| Whether version-aware **aggregation** spans a version boundary | F1-Q5 §12.2; Q-QB-17 | **OPEN — NOT GOVERNED** |
| Whether a V1-derived entitlement shares **identity** with a V2 product | F1-Q5 §12.2; GQ-IA-12 | **OPEN — NOT GOVERNED** |
| Which Unit Value applies when accumulation spans versions | Q-QB-18 | **OPEN — NOT GOVERNED** — *"no single UV applies"* |
| Whether one calculation may combine contributions at different Unit Values | Q-QB-19 | **OPEN — NOT GOVERNED** |
| Whether a pricing change retroactively alters a completed calculation | Q-QB-21; **EL-DEC-4 `[D] OPEN`** | **OPEN — NOT GOVERNED** |
| What happens on Financial Basis version change | GQ-IA-07 | **OPEN — NOT GOVERNED** |
| Whether an entitlement may span multiple Financial Basis versions | GQ-IA-12 | **OPEN — NOT GOVERNED** |
| Whether Unit Value version ≡ Financial Basis version | No source | **OPEN — NOT GOVERNED** |

---

## 4. The Open Sub-Questions

Each is recorded as required. **None is answered.**

| # | Question | Status |
|---|---|---|
| V-1 | Does a new Unit Value version apply only to the **remaining monetary amount**? | **OPEN — NOT GOVERNED** |
| V-2 | Does previously converted **unit quantity remain unchanged**? | **OPEN — NOT GOVERNED** |
| V-3 | Is previously converted **monetary value reconsidered**? | **OPEN — NOT GOVERNED** |
| V-4 | How is the **monetary remainder** carried across versions? | **OPEN — NOT GOVERNED** |
| V-5 | Can the **same monetary contribution** be converted under multiple versions? | **OPEN — NOT GOVERNED** |
| V-6 | How is **double conversion** prevented? | **OPEN — NOT GOVERNED** |
| V-7 | What is the relationship between **Unit Value version** and **Financial Basis version**? | **OPEN — NOT GOVERNED** |
| V-8 | Can a **version change itself** trigger revaluation, or does a consumption attempt remain necessary? | **OPEN — NOT GOVERNED** |
| V-9 | What happens if a version is **corrected retroactively**? | **OPEN — NOT GOVERNED** (Q-QB-21; EL-DEC-4) |

**Mandatory note.** The corpus does **not** state that Unit Value version and Financial Basis version are the same thing. V-7 must not be answered by assumption.

---

## 5. Why There Is No Candidate-Model Set

The instruction for this preparation permits candidate models *"only when supported by source evidence"*.

**The corpus contains no source-grounded model for Unit Value revaluation version transition.** Specifically:

- No artifact uses the term "revaluation" (repository-wide search: zero matches).
- No artifact defines a "revaluation result" as a recordable object.
- No artifact addresses conversion of a *persisted* conversion under a *later* version.
- The nearest governance — F1-Q5 — addresses **which version evaluates a contribution**, not **what happens to a completed conversion when the version changes**. F1-Q5's own §12.2 explicitly separates these.

**Consequence:** presenting "Model A / Model B / Model C" here would be invention. This document therefore records **decision dimensions** rather than models, and states plainly that the Project Owner's options are not yet evidenced.

If the Project Owner wishes to choose among options, the options must first be defined in a Project Owner-authorized preparation that states which source (if any) supports them.

---

## 6. Decision Dimensions (framing only — not options, not recommendations)

A future decision would have to state, at minimum:

| Dimension | Why it must be stated |
|---|---|
| Scope of a new version | Determines whether V-1 and V-2 hold simultaneously without contradiction |
| Status of prior conversions | Determines whether V-3 occurs at all |
| Carry of remainder across versions | V-4; interacts with Q-QB-18's *"no single UV applies"* |
| Double-conversion prevention | V-5, V-6; directly implicated by UVR-03's *"a new Unit Value version may permit a new revaluation"* |
| Identity of Unit Value version vs Financial Basis version | V-7; currently undefined |
| Trigger on version change | V-8; interacts with UVR-01's consumption-attempt trigger |
| Retroactive correction | V-9; EL-DEC-4 `[D] OPEN` |

---

## 7. Risks if the Question Remains Open

| # | Risk | Consequence |
|---|---|---|
| R-1 | **Double conversion** — the same monetary value converted under two versions | Units created twice from one amount; entitlement inflation with no financial basis |
| R-2 | **Conversion loss** — a prior conversion invalidated without a compensating rule | Entitlement removed after consumption; interacts with overconsumption (D-04/D-07) |
| R-3 | **Version conflation** — treating Unit Value version as Financial Basis version | Aggregation rules built on a false identity |
| R-4 | **Trigger ambiguity** — version change vs consumption attempt | Two different systems of record for the same event |
| R-5 | **Retroactive correction** — a price correction after conversion | No governed behaviour; Q-QB-21 and EL-DEC-4 both open |

None of these risks authorizes a rule. They are recorded so the cost of deferral is visible.

---

## 8. Readiness

# NOT READY

**Why:** the concept itself has no governance definition; four upstream questions (C-13, C-15, GQ-IA-07, EL-DEC-4) are open; and the corpus provides no option set to choose from.

**What would unblock preparation:** an explicit Project Owner statement of what a "revaluation result" is and where it lives (see `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` §8), after which the version-transition dimensions in §6 can be framed as options.

---

## 9. What This Document Does Not Do

- Does not select a policy.
- Does not define candidate models.
- Does not resolve any sub-question.
- Does not assume Unit Value version ≡ Financial Basis version.
- Does not authorize implementation or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial preparation; nine open sub-questions recorded. |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — correction C-21: version identity, Financial Basis version and transition policy separated into three questions. No policy selected. |

---

## Supplement S-1 — Correction C-21: Three Version Questions, Not One

**Appended 2026-11-13 (Rev 1.1). §1–§9 above are unaltered. This supplement separates three questions that the original text treated together.**

### S-1.1 Why the separation is required

The original preparation asked *"when a new Unit Value version becomes applicable…"* without establishing:
- what identifies a Unit Value version,
- what F1-Q5 actually governs, and
- whether transition policy is the same question as version identity.

Treating them as one question invites an unstated equivalence between **Unit Value version** and **Financial Basis version**, which no source establishes.

### S-1.2 Question A — Unit Value Version Identity

> **What uniquely identifies the Unit Value version that scopes UVR-03's idempotency?**

| Field | Value |
|---|---|
| **Status** | **OPEN — NOT GOVERNED** |
| **Why it is required** | UVR-03 idempotency is defined *"per same applicable Unit Value version"*. Without an identity for that version, the idempotency scope cannot be stated |
| **What it is not** | It is **not** the same question as "what happens when the version changes" |
| **Minimum prerequisite** | This identity alone is what UVR-03 needs. It does **not** require a full transition policy |
| **Source** | No repository artifact defines a Unit Value version entity |

### S-1.3 Question B — Financial Basis Version (governed, within scope only)

F1-Q5, quoted verbatim from `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md:1075–1085`:

> *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation. This is a semantic requirement of G-DEC-5, not a new governance concept."*

| Field | Value |
|---|---|
| **Status** | **GOVERNED — within F1-Q5's exact scope** |
| **What it establishes** | A contribution is evaluated against the version governing it; that version determines the Unit Value used |
| **What it does not establish** | That a "Unit Value version" is the same identifier, entity, or lifecycle object as a Financial Basis version |
| **Explicit limit** | F1-Q5 must not be expanded beyond the sentence quoted above. In particular it does not decide aggregation across versions (Q-QB-17), identity across versions (GQ-IA-12), or what happens on version change (GQ-IA-07) |

### S-1.4 Question C — Version Transition Policy

> **What happens to an already persisted revaluation result when a new applicable version becomes effective?**

| Field | Value |
|---|---|
| **Status** | **OPEN — NOT GOVERNED** |
| **Coverage required** | remaining monetary amount · previously converted quantity · previously persisted result · repeated-conversion prevention · retroactive correction · whether a new attempt is required · whether a version change itself triggers revaluation |
| **Relationship to A** | C presupposes A. You cannot state what happens to a result "under a new version" without knowing what a version is |
| **Relationship to B** | C is **not** implied by B. F1-Q5 governs evaluation of a contribution, not the fate of a completed conversion |
| **Selection** | **None. No policy is selected here.** |

### S-1.5 Cross-version accumulation is a fourth, separate question

| Question | Source | Status | Why separate |
|---|---|---|---|
| Does accumulation span a version boundary? Which Unit Value applies? May one calculation combine Unit Values? | Q-QB-17 / 18 / 19 | **OPEN — NOT GOVERNED** | Concerns *calculation input* across versions, not *transition of a persisted revaluation* |

**It must not be merged with Question C.**

### S-1.6 Effect on the original document

| Original element | Status after correction |
|---|---|
| §3.2 row "Whether Unit Value version ≡ Financial Basis version" | **Retained as historical wording.** Corrected: the equivalence is not merely unstated — the two questions are structurally different (A vs B) |
| §6 dimension "Identity of Unit Value version vs Financial Basis version" | **Superseded by S-1.2–S-1.3** — retained as historical |
| V-1…V-9 | **Unchanged** — all remain `OPEN — NOT GOVERNED` |
| No option selected | **Unchanged** |

**No policy is selected by this supplement.**
