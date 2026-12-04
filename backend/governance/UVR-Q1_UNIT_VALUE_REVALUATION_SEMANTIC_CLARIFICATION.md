# UVR-Q1 — Unit Value Revaluation Semantic Clarification

**Document Type:** Governance Semantic Clarification
**Status:** **SEMANTIC CLARIFICATION — NO DECISION — NO RATIFICATION — TECHNICAL DESIGN NOT AUTHORIZED — IMPLEMENTATION NOT AUTHORIZED**
**Decision Authority (for any resulting decision):** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Technical Design Authorization:** **NOT AUTHORIZED**
**Implementation Authorization:** **NOT AUTHORIZED**
**Created:** 2026-11-13
**Revision:** 1.3
**Scope:** What "Unit Value Revaluation" means within the existing governance corpus.

---

## 1. Purpose and Scope

**Purpose.** To establish, from repository evidence, what *Unit Value Revaluation* (UVR) denotes — its conceptual inputs and outputs where evidence supports them — and to record precisely what remains undefined.

**In scope.** The meaning of the term; its conceptual inputs and outputs; its relationship to adjacent governed concepts (Calculation, Sufficiency, Consumption, Monetary Remainder, Unit Value, Financial Basis Version).

**Out of scope.** Selecting a definition. Resolving the version-transition policy. Deciding whether monetary remainder conversion is permitted. Any technical design or implementation. Any formula not already present in an authoritative source.

**Question under clarification (from `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` UVR-Q1):**

> **What operation does Unit Value Revaluation represent, and what inputs, outputs, and governing boundaries define it?**

---

## 2. Governance Authority and Evidence Standard

**Authority.** Any decision on this subject rests with the Project Owner under `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED). This document decides nothing.

**Claim labels used throughout:**

| Label | Meaning |
|---|---|
| **`VERIFIED IN CURRENT GOVERNANCE SOURCE`** | Stated in a cited repository document, quoted or closely paraphrased, with path and section |
| **`CONVERSATION-APPROVED — NOT FORMALLY RATIFIED`** | Project Owner approval recorded in conversation, with no repository decision record |
| **`HISTORICAL STATEMENT`** | A prior audit conclusion, retained as record; may be superseded |
| **`ANALYTICAL INTERPRETATION`** | Reasoning by this document from cited evidence; carries no authority |
| **`OPEN — NO GOVERNING DECISION FOUND`** | No source establishes the matter |

**Evidence standard.** A claim is `VERIFIED` only if a source states it. Silence is recorded as `OPEN — NO GOVERNING DECISION FOUND`, never as an implied rule. No formula is introduced that does not already exist in a source.

---

## 3. Source Inventory

All paths relative to `backend/governance/` unless noted.

### 3.1 Sources that define the adjacent governed concepts

| # | Path | Identifier / revision | Status | Relevant sections |
|---|---|---|---|---|
| S1 | `I-004_GQ_PE1_DECISION_RECORD.md` | GQ-PE-1 Rev 1.0 | **RATIFIED / DECIDED BY PROJECT OWNER** | **§16** "Relationship to PC-DEC-3"; **§16.1** formula (line 716); §16.2 what it does not govern; §9.4 distinction preserved |
| S2 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | Rev 1.0 | **PRE-DECISION** | Concept table: **C-4** (line 112), **C-5** (113), **C-8** (116), **C-9** (117), **C-12** (120); separation table lines 128–134 |
| S3 | `../../governance/STUDY_DUES_BUSINESS_TRUTH.md` | — | per-rule | **SD-015** (line 281), **SD-016** (292), **SD-017** (301). *Path verified:* resolves from `backend/governance/` to the repository-root `governance/` directory |
| S4 | `I-004_ENTITLEMENT_IDENTITY_ANCHOR_DECISION_PREPARATION.md` | — | PRE-DECISION | **F1-Q5** quoted at lines 1075–1085; §12.2 distinction; **GQ-IA-07** line 1855; **GQ-IA-12**; **GQ-IA-25** line 1878 |
| S5 | `I-004_GDEC_RATIFICATION_DECISION.md` | — | **RATIFIED** | §4.1 G-DEC-1 (Unit Type); §4.5 G-DEC-5 (effective dating / versioning) |
| S6 | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | — | PRE-DECISION | **SP-DEC-1** line 422 (OPEN); SP-DEC-3 line 424 |
| S7 | `I-004_MONETARY_REMAINDER_AGGREGATION_QUESTION_BRIEF.md` | Rev 1.1, 2026-10-09 | **PRE-DECISION — QUESTION PREPARED, NOT DECIDED** | header; remainder question framing |
| S8 | `I-004_PC_DEC3_REMAINDER_SEMANTIC_VERIFICATION.md` | Rev 1.0 | **GOVERNANCE VERIFICATION — NO NEW DECISION** | whole document |

### 3.2 Sources that record the UVR conversation approvals

| # | Path | Status | Relevant sections |
|---|---|---|---|
| S9 | `I-004_UNIT_VALUE_REVALUATION_CONVERSATION_DECISIONS.md` | Record of conversation approvals — **NOT ratified** | **§3 UVR-01** (line 53), **§4 UVR-02** (78), **§5 UVR-03** (110), §6 separation, §7 identifier status, §8 open points |
| S10 | `I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md` | Governance audit | §3 matrix; **Supplement S-1** (C-19…C-21); **Supplement S-2** (C-23) |
| S11 | `I-004_UNIT_VALUE_VERSION_TRANSITION_DECISION_PREPARATION.md` | PRE-DECISION | **Supplement S-1** — Questions A (UV version identity), B (Financial Basis version), C (transition policy); V-1…V-9 |
| S12 | `I-004_UNIT_VALUE_REVALUATION_DECISION_QUEUE.md` | Queue — questions only | UVR-Q1…Q11; **Supplement S-1** (C-22 staging) |
| S13 | `I-004_GOVERNANCE_DECISION_CONSISTENCY_AUDIT.md`, `I-006_...`, `I-007_...`, `I-007-C1_...` | Audit record | conflict entries C-13…C-25; integrity classifications |

### 3.3 Critical inventory finding

**`VERIFIED IN CURRENT GOVERNANCE SOURCE`:** a repository-wide case-insensitive search for the string `revaluat` across all `*.md` files found the term **only within the conversation-introduced UVR record set and its related audit/governance records** — that is, the conversation-decision register, the dependency audit, the version-transition preparation, the decision queue, and the I-006 / I-007 / I-007-C1 audit documents listed in §3.2.

**No pre-existing governance source was found to define it** — no ADR, SD rule, GQ-PE record, G-DEC decision, SP-DEC record, preparation document, or verification artifact predating this conversation uses, defines, or references the term "revaluation".

> **`OPEN — NO GOVERNING DECISION FOUND`:** Unit Value Revaluation has **no repository definition**. The concept exists solely as a Project Owner conversation approval.

### 3.4 Documents reported as missing

| Expected subject | Finding |
|---|---|
| A Unit Value Revaluation decision record | **MISSING** — none exists |
| A Unit Value Version identity definition | **MISSING** — no source defines a Unit Value version entity |
| A version-transition policy | **MISSING** — no source establishes one |
| A definition of "consumption attempt" | **MISSING** — see §9 |
| A definition of "failed/rejected attempt" | **MISSING** — see §9 |

Not reconstructed from assumption.

---

## 4. Existing UVR Conversation Approvals

All three are `CONVERSATION-APPROVED — NOT FORMALLY RATIFIED`. Source: S9, and the Project Owner instruction of 2026-11-13.

| ID | Approved selection | Approved content (paraphrase of S9) | Repository decision record |
|---|---|---|---|
| **UVR-01** | **A — Consumption Attempt** | A consumption attempt triggers the UVR check. The trigger is the attempt itself, not successful consumption. Revaluation and consumption are separate operations. Does **not** authorize a unit deduction when the attempt fails. | **None** |
| **UVR-02** | **A — Revaluation Persists** | A failed or rejected attempt does not cancel an already-triggered revaluation. **The result persists.** No lesson unit is deducted when consumption does not succeed. Persistence and consumption success are independent facts. **Note:** persistence is a *semantic* rule; the **recording representation** of the result — its object, record, storage location or form — remains `OPEN — NO GOVERNING DECISION FOUND` (C-18). This approval establishes that the result does not vanish; it does not establish that a defined record exists. | **None** |
| **UVR-03** | **A — Idempotent Revaluation** | A revaluation must not be applied more than once for the **same Unit Value version**. Repeated attempts under the same version must not duplicate the conversion. A new version *may* permit a new revaluation, subject to a separately governed transition policy. | **None** |

**Identifier status** (`VERIFIED` from S9 §7): `UVR-01/02/03` are labels supplied by the Project Owner's instruction. They are **not** repository-registered identifiers. Formalization requires explicit approval (UVR-Q9, Stage 3).

**What the approvals do and do not cover** (`ANALYTICAL INTERPRETATION` of S9 §3–§5 and §8):

| Covered by the approvals | Not covered — remains `OPEN — NO GOVERNING DECISION FOUND` |
|---|---|
| *When* UVR is triggered (UVR-01) | *What* UVR computes |
| *Whether* a result persists on failure (UVR-02) | The result's form (units? amount? record?) |
| *How often* per version (UVR-03) | Its inputs |
| | Its output type |
| | Its relationship to PC-DEC-3 |
| | Whether it touches a Monetary Remainder |
| | Where a result is recorded |

---

## 5. Established Facts

Each entry is `VERIFIED IN CURRENT GOVERNANCE SOURCE` unless labelled otherwise.

### 5.1 Calculation and the Unit Value

| # | Fact | Source |
|---|---|---|
| F-1 | **PC-DEC-3 formula:** `Calculated Entitlement Quantity = floor(Financial Contribution / Unit Value)`; `Monetary Remainder = Financial Contribution − (Complete Units × Unit Value)` | S1 §16.1, line 716 |
| F-2 | The formula applies "where proportional calculation is enabled"; complete units are extracted and the residue preserved as a Monetary Remainder — no fractional entitlement | S1 §16.1 |
| F-3 | **PC-DEC-3 does not govern:** whether Entitlement Creation occurs; whether created entitlements are usable; the remainder's relation to usability (GQ-PE-4 — OPEN); storage or ownership of the remainder (OPEN); whether the remainder forms part of an Outstanding balance | S1 §16.2 |
| F-4 | **C-4 Calculation** = "the governed computation of entitlement quantity from the Accumulated Contribution and the applicable Group configuration (unit type, unit quantity, amount)" | S2 line 112 |
| F-5 | **C-5 Calculated Entitlement Quantity** = "the RESULT of Calculation: N complete entitlement units" | S2 line 113 |
| F-6 | **C-12 Monetary Remainder** = "the fractional monetary value preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit." Ownership listed as *"Finance/Enrollment (pending ownership governance)"* | S2 line 120 |

### 5.2 Balance, usability, consumption

| # | Fact | Source |
|---|---|---|
| F-7 | **C-8 Entitlement Balance** = "the current number of unconsumed entitlement units on a LessonEntitlement record. This is a lifecycle STATE, not a creation condition." | S2 line 116 |
| F-8 | **C-9 Usability** = "the downstream determination of whether an entitlement unit may be consumed… This is a separate lifecycle determination." | S2 line 117 |
| F-9 | **SD-015:** "When a student attends a lesson (PRESENT or LATE), their lesson entitlement is decremented." CONFIRMED — **RATIFICATION NEEDED** | S3 line 281 |
| F-10 | **SD-016:** EXCUSED absence leaves entitlement unchanged; "Only PRESENT and LATE consume entitlement." CONFIRMED — RATIFICATION NEEDED | S3 line 292 |
| F-11 | **SD-017:** ABSENT behaviour "is not yet explicitly defined"; Business Truth **OPEN**, Formal Governance **OPEN**. Note: *"Keep attendance status semantics separate from entitlement-consumption policy."* | S3 line 301 |

### 5.3 Version

| # | Fact | Source |
|---|---|---|
| F-12 | **F1-Q5:** *"Each financial contribution must be evaluated against the applicable Financial Basis version governing that contribution. The applicable version determines the Unit Value used for evaluation. This is a semantic requirement of G-DEC-5, not a new governance concept."* | S4 lines 1075–1085 |
| F-13 | F1-Q5 §12.2 distinction: version-aware **evaluation** is **GOVERNED**; version-aware **aggregation** and **identity** are **`OPEN — NOT GOVERNED`**; the mechanism identifying the applicable version is **Technical Design** | S4 §12.2 |
| F-14 | **G-DEC-5** establishes effective dating / versioning (RATIFIED); **G-DEC-1** establishes configurable Unit Type (RATIFIED) | S5 §4.5, §4.1 |
| F-15 | **GQ-IA-07** "What happens when the Financial Basis version changes?" — **`OPEN — NOT GOVERNED`** | S4 line 1855 |
| F-16 | **GQ-IA-12** entitlement spanning multiple Financial Basis versions — **`OPEN — NOT GOVERNED`** | S4 |

### 5.4 Remainder and sufficiency

| # | Fact | Source |
|---|---|---|
| F-17 | **GQ-IA-25** "Is a monetary remainder accumulated across contributions, or only preserved?" — **`OPEN — NOT GOVERNED`** | S4 line 1878 |
| F-18 | Monetary Remainder Aggregation brief — **`PRE-DECISION — QUESTION PREPARED, NOT DECIDED`**, Rev 1.1 | S7 |
| F-19 | **SP-DEC-1** "What is the Sufficiency Predicate?" — **OPEN — REQUIRES PROJECT OWNER DECISION** | S6 line 422 |
| F-20 | **SP-DEC-3** "How does sufficiency interact with accumulated contribution?" — **OPEN — depends on SP-DEC-1** | S6 line 424 |

---

## 6. Semantic Interpretations Under Review

**No interpretation is selected.** Each is assessed against the evidence in §3–§5.

### 6.1 Interpretation A — Monetary-to-Unit Conversion

**Claim:** UVR converts a monetary amount (or remainder) into lesson units using a Unit Value.

| Assessment | Content |
|---|---|
| **Supporting evidence** | UVR-02's worked example performs exactly this arithmetic: 700 DA ÷ 400 DA → 1 unit + 300 DA (`CONVERSATION-APPROVED`, S9 §4). The arithmetic matches PC-DEC-3's shape (F-1). |
| **Contradicting evidence** | **PC-DEC-3's input is a Financial Contribution** (F-1, F-4), not a remainder. Converting a **remainder** is expressly left open by GQ-IA-25 (F-17) and by the MRA brief's status (F-18). The example is labelled illustrative and does not establish a rule (S9 §4, C-13). |
| **Missing evidence** | What object is converted; whether a remainder may be the input; where the result is recorded. |
| **Assessment** | **PARTIALLY SUPPORTED — as the example's arithmetic, not as a governed operation.** `OPEN — NO GOVERNING DECISION FOUND` for the rule. |

### 6.2 Interpretation B — Entitlement Quantity Recalculation

**Claim:** UVR recalculates the total entitlement quantity from a monetary contribution and a Unit Value.

| Assessment | Content |
|---|---|
| **Supporting evidence** | Calculation (C-4) already computes quantity from Accumulated Contribution and Group configuration (F-4). A "recalculation" would reuse that shape. UVR-03's phrase *"must not duplicate the conversion"* (`CONVERSATION-APPROVED`) implies a quantity-producing operation. |
| **Contradicting evidence** | Calculation is governed at **contribution** time (F-4; F-12 ties it to the contribution's governing version). UVR-01 triggers at a **consumption attempt** — a different event. Nothing states that quantity may be recalculated at consumption time. Whether a created quantity is mutable is recorded `OPEN — NOT GOVERNED` in the lifecycle preparation. |
| **Missing evidence** | Any source connecting quantity recalculation to a consumption event. |
| **Assessment** | **UNRESOLVED.** No source supports it; none excludes it. `OPEN — NO GOVERNING DECISION FOUND`. |

### 6.3 Interpretation C — Monetary Remainder Revaluation

**Claim:** UVR re-evaluates an existing Monetary Remainder against a Unit Value.

| Assessment | Content |
|---|---|
| **Supporting evidence** | The UVR-02 example's input — *"Remaining monetary amount: 700 DA"* — reads as a monetary balance carried forward, most naturally a remainder. The example computes 1 unit + 300 DA from it (S9 §4). |
| **Contradicting evidence** | The phrase *"remaining monetary amount"* is **undefined** (C-17). It could equally denote an unconverted remainder, an unallocated contribution, or outstanding debt (C-10). No source permits converting a remainder: GQ-IA-25 is OPEN (F-17), the MRA brief is pre-decision (F-18), and PC-DEC-3's input is a Financial Contribution (F-1). |
| **Missing evidence** | A definition of the input; a decision permitting remainder conversion. |
| **Assessment** | **PARTIALLY SUPPORTED by the example's wording; UNRESOLVED as a rule.** `OPEN — NO GOVERNING DECISION FOUND`. |

### 6.4 Interpretation D — Other or Composite Meaning

**Claim:** UVR may denote more than one operation, or a compound of several.

| Assessment | Content |
|---|---|
| **Supporting evidence** | The three conversation approvals address three *different* aspects — trigger (UVR-01), persistence (UVR-02), repetition (UVR-03) — without ever naming the operation they govern. That pattern is consistent with a term used as a label for a process whose internals were never specified. |
| **Contradicting evidence** | None. No source asserts a composite meaning either. |
| **Missing evidence** | Any source defining the term at all. |
| **Assessment** | **`ANALYTICAL INTERPRETATION`:** a composite reading cannot be excluded, and is arguably the most consistent with the evidence, but **it is not established**. The three sub-interpretations A/B/C are **not merged** into an assumed rule; they are recorded as distinct open possibilities. |

### 6.5 Summary

| Interpretation | Status |
|---|---|
| A — Monetary-to-Unit Conversion | **PARTIALLY SUPPORTED (example arithmetic only)** |
| B — Entitlement Quantity Recalculation | **UNRESOLVED** |
| C — Monetary Remainder Revaluation | **PARTIALLY SUPPORTED (example wording only)** |
| D — Composite | **`ANALYTICAL INTERPRETATION` — not established** |

**No interpretation is approved. No formula is introduced beyond F-1's quoted PC-DEC-3 form, whose scope is confined to Calculation on a Financial Contribution.**

---

## 7. Conceptual Inputs — Confirmed vs. Unknown

| # | Candidate input | Status | Evidence |
|---|---|---|---|
| I-1 | A Unit Value | **`OPEN — NO GOVERNING DECISION FOUND`** as a UVR input. *Verified* as a PC-DEC-3 input (F-1) and as version-determined (F-12) | F-1, F-12 |
| I-2 | A monetary amount | **Undefined** — "remaining monetary amount" in UVR-02 has no referent (C-17) | S9 §4 |
| I-3 | A Monetary Remainder (C-12) | **`OPEN`** — conversion not authorized (F-17, F-18) | S2 line 120; F-17 |
| I-4 | Accumulated Contribution (C-4 input) | **`OPEN`** as a UVR input; *verified* as a Calculation input | F-4 |
| I-5 | A consumption attempt | **`CONVERSATION-APPROVED`** as the **trigger** (UVR-01) — but the attempt itself is **undefined** (see §9) | S9 §3; S3 |
| I-6 | Applicable Unit Value **version** | **`OPEN`** — version identity undefined (Question A); F1-Q5 governs only which version evaluates a contribution | S11 S-1.2; F-12 |
| I-7 | Previously converted quantity | **`OPEN`** | UVR-03 text; V-2 |
| I-8 | Previously persisted revaluation result | **`OPEN`** — No governing source defines or authorizes a separate recordable representation (C-18). | S10; S2 |

**Confirmed inputs: NONE.** The approvals confirm a *trigger*, not an input.

---

## 8. Conceptual Outputs — Confirmed vs. Unknown

| # | Candidate output | Status | Evidence |
|---|---|---|---|
| O-1 | Complete lesson units | **`OPEN`** as a UVR output. *Verified* as Calculation's output (C-5) | F-5 |
| O-2 | A Monetary Remainder | **`OPEN`** — the example produces 300 DA, but as illustration only (C-13) | S9 §4 |
| O-3 | A new or restated Entitlement Quantity | **`OPEN`** — mutable quantity `OPEN — NOT GOVERNED` | §6.2; lifecycle preparation |
| O-4 | A separate recorded revaluation result | **`OPEN — NO GOVERNING DECISION FOUND`** — No governing source defines or authorizes a separate recordable representation (C-18); `DOMAIN_EVENT_CATALOG.md` contains no entitlement/revaluation event. | S10; C-18; `DOMAIN_EVENT_CATALOG.md` |
| O-5 | A balance change (C-8) | **`OPEN`** — C-8 is a lifecycle state; no source links a revaluation to it | F-7 |

**Confirmed outputs: NONE.** UVR-02 confirms only that *whatever the output is* it **persists** after a failed attempt.

---

## 9. Distinction from Sufficiency Re-evaluation

**Two separate things are being asserted here, and they carry different authority.**

**1. `VERIFIED IN CURRENT GOVERNANCE SOURCE` — the conceptual separation.** The distinction between Calculation, Sufficiency and Usability is stated in the corpus: C-4/C-5/C-8/C-9 (S2 lines 112–117), F-3 (S1 §16.2), F-13 (S4 §12.2), and the `OPEN` status of SP-DEC-1 (F-19). That separation is governed.

**2. `CONVERSATION-APPROVED — NOT FORMALLY RATIFIED` — the two triggers.** Neither trigger is repository-governed:

| | **Sufficiency Re-evaluation** (D-01) | **Unit Value Revaluation** (UVR-01…03) |
|---|---|---|
| Question | Does the accumulated contribution satisfy the Sufficiency Predicate? | Undefined |
| Predicate | SP-DEC-1 — **`OPEN — REQUIRES PROJECT OWNER DECISION`** | None |
| **Trigger** | **Financially material events** — `CONVERSATION-APPROVED — NOT FORMALLY RECORDED/RATIFIED` (D-01) | **Consumption attempt** — `CONVERSATION-APPROVED — NOT FORMALLY RATIFIED` (UVR-01) |
| Explicit exclusion | Consumption attempts do **not** independently trigger — conversation-approved, not ratified | — |
| Decision status | `CONVERSATION-APPROVED — NOT FORMALLY RATIFIED` | `CONVERSATION-APPROVED — NOT FORMALLY RATIFIED` |
| Formal governance | **SP-DEC-1 remains `OPEN`** | No repository decision record exists |

**Authority note.** The D-01 trigger is recorded here as the Project Owner's conversation direction (`I-004_CONVERSATION_APPROVED_DECISIONS_REGISTER.md` D-01). It is **not** formally governed, and nothing in this table should be read as making it so. **SP-DEC-1 has not been resolved** — it remains `OPEN — REQUIRES PROJECT OWNER DECISION` (S6 line 422).

**`CONSEQUENCE OF CONVERSATION-APPROVED — NOT FORMALLY RATIFIED DECISIONS`:** under the conversation approvals, a consumption attempt may trigger Unit Value Revaluation without independently triggering Sufficiency Re-evaluation. The two processes remain distinct and are **not merged** here.

---

## 10. Distinction from Consumption

**`VERIFIED`:**

| Concept | Definition | Source |
|---|---|---|
| Consumption | Decrement of entitlement on attendance (PRESENT/LATE) | SD-015 (F-9); SD-016 (F-10) |
| Successful consumption | PRESENT or LATE attendance | F-9, F-10 |
| Usability | Whether a unit **may** be consumed — a separate lifecycle determination | C-9 (F-8) |
| Consumption **Attempt** | **`OPEN — NO GOVERNING DECISION FOUND`** — no repository source uses or defines the term | §3.3 |
| Failed / rejected attempt | **`OPEN — NO GOVERNING DECISION FOUND`** | §3.3 |
| ABSENT entitlement effect | **`OPEN / OPEN`** under SD-017 | F-11 |

**`VERIFIED`:** UVR-01 and UVR-02 treat revaluation and consumption as **separate operations**; a failed attempt does not deduct a unit (`CONVERSATION-APPROVED`).

**`OPEN`:** what makes an attempt "attempted", "failed", or "rejected" — the attempt concept is the weakest link in UVR-01/UVR-02's applicability.

---

## 11. Unit Value Version and Financial Basis Version Boundaries

**`VERIFIED`** (from S11 Supplement S-1):

| # | Question | Status |
|---|---|---|
| **A** | **Unit Value Version Identity** — what uniquely identifies the version scoping UVR-03's idempotency? | **`OPEN — NOT GOVERNED`** |
| **B** | **Financial Basis Version** — F1-Q5: the applicable version governs a contribution and determines its Unit Value | **GOVERNED — within F1-Q5's exact scope only** |
| **C** | **Version Transition Policy** — what happens to a persisted revaluation when a new version takes effect? | **`OPEN — NOT GOVERNED`** |

**Explicit limits (`VERIFIED`).** F1-Q5 establishes only that a contribution is evaluated against the version governing it and that the version determines the Unit Value used. It does **not** establish that Unit Value Version and Financial Basis Version are the same identifier, entity or lifecycle object. **No equivalence is assumed.**

**Cross-version accumulation** (Q-QB-17/18/19, GQ-IA-12) is a **separate** question from version transition and is not merged with it.

---

## 12. Semantic Ambiguities

| # | Ambiguity | Status |
|---|---|---|
| A-1 | The term "Unit Value Revaluation" has no repository definition | `OPEN — NO GOVERNING DECISION FOUND` |
| A-2 | The operation's input is undefined; "remaining monetary amount" has no referent (C-17) | `OPEN` |
| A-3 | The operation's output type is undefined | `OPEN` |
| A-4 | Whether remainder conversion is permitted (GQ-IA-25; MRA Decision Item 2) | `OPEN` |
| A-5 | Whether UVR recalculates quantity, converts a remainder, or is composite | `OPEN` |
| A-6 | "Consumption attempt" is undefined | `OPEN` |
| A-7 | "Failed / rejected attempt" is undefined | `OPEN` |
| A-8 | No governing source defines or authorizes a separate recordable representation (C-18) | `OPEN` |
| A-9 | Unit Value Version identity undefined (Question A) | `OPEN` |
| A-10 | Version transition policy undefined (Question C) | `OPEN` |
| A-11 | Whether a version change alone triggers revaluation | `OPEN` |
| A-12 | Relationship of UVR to PC-DEC-3 is unstated | `OPEN` |

**Previously recorded conflicts unaffected:** C-13 (remainder conversion), C-14 (undefined revaluation / trigger mismatch), C-15 (double-conversion surface), C-16 (dual "re-evaluation" triggers), C-17, C-18, C-19…C-25.

---

## 13. Decision Questions Requiring Project Owner Resolution

Neutral formulations. **Not answered here.**

**Q1 — What is the exact business object or value being revalued?**
Candidate objects, none selected: a Financial Contribution; a Monetary Remainder; an entitlement quantity; an accumulated balance; something else.

**Q2 — What are the conceptual inputs to the operation?**
Candidate inputs: Unit Value; applicable Unit Value version; a monetary amount or remainder; an existing entitlement or quantity; a consumption attempt identifier.

**Q3 — What is the conceptual output?**
Candidate outputs: complete units; a monetary remainder; a restated quantity; a recorded result object; a balance change.

**Q4 — Is monetary-to-unit conversion part of UVR, a separate operation, or still undecided?**

**Q5 — Is entitlement quantity recalculation part of UVR, a separate operation, or still undecided?**

**Q6 — Is monetary remainder revaluation part of UVR, a separate operation, or still undecided?**

**Q7 — What does the 700 DA / 400 DA example actually establish, and what does it not establish?**
Recorded as establishing only that: a revaluation result persists after a rejected consumption attempt, and no lesson unit is consumed. It does not establish a general remainder-conversion rule, an input definition, a version policy, or the arithmetic as normative.

**Supporting questions carried from the existing queue (not restated as decisions):** UVR-Q2 (meaning of "remaining monetary amount"), UVR-Q3 (may a remainder be converted), UVR-Q4 (version change as trigger), UVR-Q5 (double-conversion prevention), UVR-Q6 (transition policy), UVR-Q7 (UV version ≡ FB version), UVR-Q8 (where a result is recorded), UVR-Q11 (`ABSENT` / failed attempts).

---

## 14. Explicit Non-Decisions

This document does **not**:

- Define Unit Value Revaluation.
- Select any of Interpretations A, B, C or D.
- Ratify UVR-01, UVR-02 or UVR-03.
- Register the `UVR-` identifiers.
- Authorize monetary remainder conversion.
- Select Quantity Basis A, B or C.
- Resolve GQ-PE-6, GQ-PE-8, GQ-IA-07, GQ-IA-12, GQ-IA-25, SP-DEC-1…7, or EL-DEC-4.
- Establish equivalence between Unit Value Version and Financial Basis Version.
- Define a version-transition policy.
- Define "consumption attempt" or "failed attempt".
- Alter SD-015, SD-016, SD-017, SD-033, PC-DEC-3, ADR-046 or ADR-047.
- Use SD-033 for any UVR purpose.
- Authorize technical design or implementation.

---

## 15. Dependencies and Related Governance Records

| Relationship | Strength | Basis |
|---|---|---|
| UVR ↔ Consumption policy (SD-015, SD-016) | **SOFT** | Informs which statuses consume; does not define an attempt |
| UVR ↔ SD-017 (`ABSENT`) | **RELATED BUT INDEPENDENT** (ABSENT branch `OPEN`) | SD-017 establishes no rule |
| UVR ↔ C-9 Usability | **SOFT** | Locates rejection; does not define it |
| UVR ↔ PC-DEC-3 | **SOFT / `OPEN`** | Shares arithmetic; relation unstated |
| UVR ↔ GQ-IA-25 / MRA Decision Item 2 | **RELATED — SEMANTICALLY UNRESOLVED** | The illustration's arithmetic *resembles* remainder conversion, but its input — "remaining monetary amount" — is **undefined** (C-17). The example does **not** establish that a Monetary Remainder is the input, so it creates **no governing dependency** on GQ-IA-25 or on the MRA Decision Item 2. Those matters remain `OPEN` / `PRE-DECISION` and are not relied on by this document. |
| UVR ↔ GQ-PE-8 | **RELATED BUT INDEPENDENT** | Persistence ≠ balance semantics |
| UVR ↔ Unit Value Version Identity | **HARD** (identifier does not exist) | UVR-03 scoping |
| UVR ↔ F1-Q5 | **SOFT** | Governs evaluation of a contribution only |
| UVR ↔ Sufficiency (SP-DEC-1, D-01) | **RELATED BUT INDEPENDENT** | Separate processes |
| UVR ↔ GQ-PE-6 lifecycle | **NO EVIDENCE OF DEPENDENCY** | Different events |
| UVR ↔ SD-033 | **NO EVIDENCE OF DEPENDENCY** | Subject change vs monetary conversion |

This matches `I-004_UNIT_VALUE_REVALUATION_DEPENDENCY_AUDIT.md` §3 and Supplement S-2 (C-23). **No classification is changed here.**

---

## 16. Conclusion and Next Governance Gate

**Conclusion.**

> Unit Value Revaluation is a **conversation-introduced concept with no repository definition**. Its trigger, persistence and per-version idempotency are Project-Owner-approved in conversation. **What it computes — its inputs, outputs, and relationship to Calculation — is `OPEN — NO GOVERNING DECISION FOUND`.** The single recorded example demonstrates persistence-after-failure; it does not establish an operation.

**The clarification therefore cannot yet resolve Q1–Q7 from evidence.** It can only state precisely where the definition is missing, which is what §6–§12 do.

**Next governance gate.** The Project Owner must supply the operation's meaning — at minimum answers to Q1, Q2 and Q3. Until then:

- UVR-01…UVR-03 cannot be formalized (they govern an undefined operation);
- the version-transition preparation cannot produce candidate models (no source-grounded options exist);
- UVR-Q2, Q3, Q8 remain blocked behind Q1.

**Gate status:** `BLOCKED PENDING PROJECT OWNER SEMANTIC DEFINITION` — not a governance blocker of any other track; **GQ-PE-6 and GQ-PE-8 are unaffected.**

---

## 17. Revision History

| Rev | Date | Change |
|---|---|---|
| 1.0 | 2026-11-13 | Initial UVR-Q1 semantic clarification. Source inventory; four interpretations assessed; no interpretation selected; Q1–Q7 raised. |
| 1.1 | 2026-11-13 | UVR-Q1-C1 semantic precision and evidence-classification corrections. |
| 1.2 | 2026-11-14 | UVR-Q1-C2 final evidence wording precision corrections. |
| 1.3 | 2026-11-14 | UVR-Q1-C3 documentation consistency corrections: aligned the header revision with the revision history and replaced unsupported absolute statements in §7 I-8 and §12 A-8 with evidence-qualified wording. |
