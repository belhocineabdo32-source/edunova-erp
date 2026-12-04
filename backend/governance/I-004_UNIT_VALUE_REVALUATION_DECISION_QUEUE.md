# I-004 — Unit Value Revaluation Decision Queue

**Document Type:** Governance — Decision Queue (questions only, supplemental)
**Status:** **QUEUE OF OPEN QUESTIONS — NO DECISION MADE — NO RATIFICATION**
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.0

---

## 0. How to Read This Queue

Only questions requiring an explicit Project Owner decision appear here. No decision is made, no identifier is created, and no recommendation is binding.

This queue is **supplemental** to `I-004_PROJECT_OWNER_DECISION_QUEUE.md` (PQ-1…PQ-11) and does not replace or merge with it.

---

## UVR-Q1 — What operation is "Unit Value revaluation"?

| Field | Content |
|---|---|
| **Why necessary** | The term appears in no repository artifact. Without a definition, UVR-01…03 cannot be applied to any governed object. |
| **Depends on it** | Every other UVR question; UVR-01…03 formalization |
| **Candidate readings** | (a) re-run PC-DEC-3 over a financial contribution at consumption time · (b) convert a monetary remainder into units · (c) re-derive a quantity under a changed Unit Value · (d) something else |
| **Risks** | Each reading has different consequences; (b) requires GQ-IA-25, which is OPEN; (c) requires version transition, which does not exist |
| **Evidence note** | The corpus contains no source that supports any reading over another. This is genuinely undetermined. |
| **Blocks** | UVR-01, UVR-02, UVR-03 — all of them |
| **Related** | C-14 |

---

## UVR-Q2 — What is the "remaining monetary amount"?

| Field | Content |
|---|---|
| **Why necessary** | UVR-02's example revalues "700 DA remaining". Three different governed objects could bear that description. |
| **Depends on it** | UVR-02 formalization |
| **Candidate readings** | (a) an unconverted Monetary Remainder under PC-DEC-3 · (b) an unallocated financial contribution · (c) outstanding/debt (C-10) |
| **Risks** | Reading (c) would let revaluation convert a debt into entitlement — a substantial policy change; reading (a) invokes OPEN remainder aggregation |
| **Evidence note** | No source defines the phrase in this context. |
| **Blocks** | UVR-02 |
| **Related** | C-13, C-17 |

---

## UVR-Q3 — May a monetary **remainder** be converted into units?

| Field | Content |
|---|---|
| **Why necessary** | UVR-02's arithmetic (700 ÷ 400 → 1 unit + 300) is exactly a remainder conversion. The corpus has not authorized it. |
| **Depends on it** | UVR-02; any revaluation of a remainder |
| **Candidate readings** | (a) yes — remainder aggregation/conversion is permitted (would require closing GQ-IA-25 and Decision Item 2) · (b) no — only Financial Contributions convert · (c) defer |
| **Risks** | Granting (a) by implication would silently decide the Monetary Remainder Aggregation question, which remains a DRAFT |
| **Evidence note** | `MONETARY_REMAINDER_AGGREGATION_DECISION_RECORD_DRAFT.md` explicitly leaves 2-A/2-B/2-C undecided. GQ-IA-25 is OPEN — NOT GOVERNED. |
| **Blocks** | UVR-02 |
| **Related** | C-13 |

---

## UVR-Q4 — Does a version change itself trigger revaluation?

| Field | Content |
|---|---|
| **Why necessary** | UVR-01 names the **consumption attempt** as the trigger. UVR-03 refers to "a new Unit Value version may permit a new revaluation". The relationship between these two statements is unstated. |
| **Depends on it** | UVR-01 + UVR-03 together; V-8 |
| **Candidates** | (a) consumption attempt only · (b) version change only · (c) either · (d) both required |
| **Risks** | If a version change alone triggers, conversions could occur with no student action — a materially different policy |
| **Evidence note** | F1-Q5 governs which version evaluates a contribution; it says nothing about re-triggering. |
| **Blocks** | UVR-03 |
| **Related** | C-15; V-8 |

---

## UVR-Q5 — How is double conversion prevented across versions?

| Field | Content |
|---|---|
| **Why necessary** | UVR-03 permits a new revaluation under a new version, with no governing constraint. The same monetary value could otherwise be converted twice. |
| **Depends on it** | UVR-03 formalization |
| **Candidates** | (a) the remainder is consumed on first conversion, leaving nothing to reconvert · (b) conversion is bound to the original version permanently · (c) conversion may be superseded with an explicit reversal of the prior units · (d) defer |
| **Risks** | Each option interacts differently with consumption (units already used cannot be un-created) and with overconsumption (D-04/D-07) |
| **Evidence note** | No source addresses this. GQ-IA-12 (entitlement spanning versions) is OPEN. |
| **Blocks** | UVR-03 |
| **Related** | C-15 |

---

## UVR-Q6 — What is the version-transition policy?

| Field | Content |
|---|---|
| **Why necessary** | UVR-03 explicitly defers it. Nine sub-questions (V-1…V-9) are recorded in `I-004_UNIT_VALUE_VERSION_TRANSITION_DECISION_PREPARATION.md`. |
| **Depends on it** | UVR-03; any accumulation across versions |
| **Candidates** | **None source-grounded.** The preparation records decision dimensions, not options, because no source supports an option set. |
| **Risks** | Double conversion; conversion loss; retroactive correction effects (EL-DEC-4 `[D] OPEN`) |
| **Evidence note** | F1-Q5 §12.2 explicitly separates governed version-aware *evaluation* from ungoverned version-aware *aggregation/identity*. |
| **Blocks** | UVR-03 |
| **Related** | V-1…V-9; GQ-IA-07; GQ-IA-12 |

---

## UVR-Q7 — Is Unit Value version identical to Financial Basis version?

| Field | Content |
|---|---|
| **Why necessary** | UVR-03 scopes idempotency to "Unit Value version"; F1-Q5 ties the applicable Unit Value to the governing Financial Basis version. Whether the two are one thing is unstated. |
| **Depends on it** | UVR-03; version transition; Q-QB-18 |
| **Candidates** | (a) identical · (b) distinct with a defined mapping · (c) defer |
| **Risks** | Assuming identity would import all Financial Basis version rules (G-DEC-5) into Unit Value without a decision |
| **Evidence note** | **No source states they are the same.** This document does not assume it. |
| **Blocks** | UVR-03 |
| **Related** | V-7 |

---

## UVR-Q8 — Where is a "revaluation result" recorded?

| Field | Content |
|---|---|
| **Why necessary** | UVR-02 requires the result to "remain recorded", but no entity, field, or event exists to hold it. |
| **Depends on it** | UVR-02 |
| **Candidates** | (a) a new governed record · (b) a field on the entitlement · (c) an event in the catalog · (d) defer to technical design **after** semantics |
| **Risks** | Choosing (a)–(c) is semantic (what is recorded); choosing (d) risks an ungoverned gap |
| **Evidence note** | `DOMAIN_EVENT_CATALOG.md` has no entitlement or revaluation events. |
| **Blocks** | UVR-02 |
| **Related** | C-18 |

---

## UVR-Q9 — Are the identifiers UVR-01…UVR-03 approved?

| Field | Content |
|---|---|
| **Why necessary** | The labels come from the Project Owner's instruction; no repository identifier exists. Formalization requires approved IDs. |
| **Depends on it** | Any formal record of the three decisions |
| **Candidates** | (a) approve UVR-01…03 as-is · (b) assign a different family · (c) defer |
| **Risks** | Using unapproved IDs would create pseudo-governance |
| **Evidence note** | Repository search confirms the `UVR-` prefix is unused. |
| **Blocks** | Formalization of all three |
| **Related** | Register §7 |

---

## UVR-Q10 — How does revaluation interact with overconsumption?

| Field | Content |
|---|---|
| **Why necessary** | A revaluation that changes the unit holding after consumption can create or worsen an overconsumed state. D-04/D-07 are themselves unresolved. |
| **Depends on it** | UVR-02/03 formalization in any consumption-interacting path |
| **Candidates** | (a) revaluation cannot reduce below consumed · (b) it can, and overconsumption applies · (c) revaluation is blocked once consumption exists |
| **Risks** | Without an ordering rule, the same event could be both a revaluation and an overconsumption |
| **Evidence note** | Neither D-04 nor D-07 mentions revaluation; neither defines ordering. |
| **Blocks** | Neither directly; blocks consistency |
| **Related** | C-13…C-15; D-04/D-07 |

---

## UVR-Q11 — Does revaluation apply to `ABSENT`/failed attempts under SD-017?

| Field | Content |
|---|---|
| **Why necessary** | UVR-01's trigger is a consumption *attempt*, and UVR-02 concerns a *failed* attempt. `ABSENT` is currently treated as non-consuming while SD-017 is OPEN/OPEN. |
| **Depends on it** | UVR-01/UVR-02 formalization |
| **Candidates** | (a) any attempt triggers, regardless of outcome · (b) only attempts that pass usability · (c) defer until SD-017 |
| **Risks** | Option (a) would let an ungoverned attendance status trigger a conversion |
| **Evidence note** | SD-017 is `OPEN / OPEN`; the implementation's `NON_CONSUMING_STATUSES` includes `ABSENT`. |
| **Blocks** | UVR-01 |
| **Related** | C-12 (prior audit); SD-017 |

---

## Queue Summary

| ID | Question | Blocks UVR-01 | UVR-02 | UVR-03 |
|---|---|---|---|---|
| UVR-Q1 | Definition of revaluation | **Yes** | **Yes** | **Yes** |
| UVR-Q2 | Meaning of "remaining monetary amount" | No | **Yes** | No |
| UVR-Q3 | May a remainder be converted | No | **Yes** | No |
| UVR-Q4 | Version change as trigger | **Yes** | No | **Yes** |
| UVR-Q5 | Double-conversion prevention | No | No | **Yes** |
| UVR-Q6 | Version-transition policy | No | No | **Yes** |
| UVR-Q7 | UV version ≡ FB version | No | No | **Yes** |
| UVR-Q8 | Where the result is recorded | No | **Yes** | No |
| UVR-Q9 | Approve identifiers | **Yes** | **Yes** | **Yes** |
| UVR-Q10 | Interaction with overconsumption | No | Partially | Partially |
| UVR-Q11 | `ABSENT` / failed attempts | **Yes** | **Yes** | No |

**Critical path:** UVR-Q1 (definition) → UVR-Q9 (identifiers) → then UVR-02 via UVR-Q2/Q3/Q8 and UVR-03 via UVR-Q4/Q5/Q6/Q7. UVR-01 additionally requires UVR-Q11.

---

## What This Queue Does Not Do

- Does not decide any item.
- Does not create identifiers.
- Does not convert a recommendation into a decision.
- Does not authorize implementation or technical design.

**Revision history**

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial UVR decision queue (UVR-Q1…UVR-Q11). |
| 1.1 | 2026-11-13 | **Supplement S-1 appended** — correction C-22: sequencing restructured into three stages. Identifier approval removed from the analytical critical path. No question removed or answered. |

---

## Supplement S-1 — Correction C-22: Decision Sequencing

**Appended 2026-11-13 (Rev 1.1). The questions UVR-Q1…UVR-Q11 above are unchanged. Only their ordering is corrected.**

### S-1.1 The problem

The original summary stated:

> *"Critical path: UVR-Q1 (definition) → **UVR-Q9 (identifiers)** → then UVR-02…"* *(line 192, original wording)*

That places **identifier approval before semantic analysis**. Identifier governance is a **formal recording prerequisite**, not a prerequisite for thinking clearly about the question. The corrected sequencing is below.

### S-1.2 Stage 1 — Semantic clarification

**Primary question: UVR-Q1 — What operation does Unit Value Revaluation represent?**

Nothing else can be decided coherently until the operation, its inputs, its outputs and its boundaries are stated. Its components are all `OPEN — NOT GOVERNED` (see the decisions register, Supplement S-1).

| Output of Stage 1 | Status after Stage 1 |
|---|---|
| Definition of the operation | Provided by the Project Owner, or explicitly deferred |
| Input / output / boundaries | Stated, or explicitly deferred |

**No other question is sequenced before Stage 1.**

### S-1.3 Stage 2 — Decision-specific clarification

The remaining questions are grouped by the decision they serve, not by identifier order.

#### For UVR-01 (Consumption Attempt Trigger)

| Order | Question | Note |
|---|---|---|
| 2.1 | **UVR-Q11** — `ABSENT` / failed attempts | SD-017 is `OPEN / OPEN`; it determines whether an `ABSENT` attempt exists at all |
| 2.2 | Definition of "consumption attempt" | No corpus term exists; C-20 §S-1.2.1 lists the governing concepts |
| 2.3 | Failed vs rejected distinction | Feeds UVR-02 |

#### For UVR-02 (Persistence After Failure)

| Order | Question | Note |
|---|---|---|
| 2.4 | **UVR-Q2** — meaning of "remaining monetary amount" | Prerequisite to any input statement |
| 2.5 | **UVR-Q3** — may a remainder be converted | Determines whether the worked example is a rule or an illustration |
| 2.6 | **UVR-Q8** — where the result is recorded | "Persists" is meaningless without a recordable object |
| 2.7 | Persistence boundary / relationship to entitlement balance | GQ-PE-8 is **related, not a direct dependency** (C-20) |

#### For UVR-03 (Idempotency Per Version)

| Order | Question | Note |
|---|---|---|
| 2.8 | **Unit Value version identity** | The scoping prerequisite for idempotency |
| 2.9 | **UVR-Q5** — double-conversion prevention (idempotency scope) | Follows from identity |
| 2.10 | **UVR-Q4**, **UVR-Q6**, **UVR-Q7** — trigger on version change, transition policy, version equivalence | Transition policy; separate from identity (C-21) |

#### Cross-cutting

**UVR-Q10** (overconsumption interaction) is assessed after the relevant decision's semantics are stable — it does not gate Stage 1 or Stage 2 entry.

### S-1.4 Stage 3 — Identifier governance

**Only after Stage 1 and the relevant Stage 2 items are stable:**

| Step | Content |
|---|---|
| 3.1 | Verify available decision identifiers against the repository |
| 3.2 | Determine whether governance conventions require new identifiers |
| 3.3 | Present identifier proposals for Project Owner approval **if necessary** |

**UVR-Q9 is formally a Stage 3 item.** It is a **recording prerequisite** — it must happen before a decision is registered, but it does not gate analysis.

**No identifier is assigned or ratified by this document.**

### S-1.5 Corrected sequencing statement

| | Statement |
|---|---|
| **Superseded (historical)** | *"Critical path: UVR-Q1 → UVR-Q9 → …"* |
| **Corrected** | **Stage 1 (UVR-Q1) → Stage 2 (decision-specific) → Stage 3 (identifiers, only to record).** |

### S-1.6 What did not change

- No question was removed, merged, renumbered, or answered.
- UVR-Q9 remains a legitimate question — its **position** changed, not its content.
- The queue still runs **in parallel with** PQ-1…PQ-11 and neither blocks the other.
