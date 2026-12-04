# I-004 — REMAINING GOVERNANCE DEPENDENCY MAP

**Document Type:** Governance Analysis — Dependency Mapping
**Revision:** 1.0
**Status:** GOVERNANCE ANALYSIS — PRE-DECISION / NO NEW DECISIONS / IMPLEMENTATION NOT AUTHORIZED
**Date:** 2026-10-03
**Authority:** Analysis prepared for the Project Owner — Operative Architecture Authority
**Scope:** The remaining OPEN I-004 entitlement governance questions, their dependencies, and a proposed (non-binding) governance sequence

---

## 0. Status Declaration

This document is a **governance dependency analysis only**.

It does NOT:

- make any new governance decision
- ratify any open question
- reopen GQ-PE-1 or GQ-PE-2
- modify ADR-046
- modify ADR-047
- modify the Integration Contract source
- authorize Technical Design
- authorize implementation
- modify source code, schema, migrations, API, UI, or tests

Any sequence proposed in Section 10 is **a proposal derived from evidence, not a decision**, and it does not bind the Project Owner.

**Governing rule applied throughout:** a dependency is recorded **only** where a source artifact states or necessarily entails it. Where the sources do not establish a dependency, this document writes, verbatim:

> **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**

No dependency has been introduced in order to produce a tidy or complete-looking sequence.

---

## 1. Purpose

### 1.1 Why this document exists

GQ-PE-2 (FAMILY 1 — INDEPENDENT MONETARY THRESHOLD) and GQ-PE-1 (OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT) were decided by the Project Owner on 2026-10-03. Those decisions resolved two specific dimensions of the entitlement-creation question. They did **not** resolve the remaining entitlement governance surface.

This document answers one question:

> **Given the ratified baseline, which remaining governance questions depend on which, and what does the evidence actually force?**

### 1.2 What this document is not

This document is **not**:

- a decision preparation artifact for any specific question
- a decision record for any question
- a restatement of GQ-PE-1 or GQ-PE-2
- an implementation plan or a Technical Design input
- a ratification of any business-truth item

### 1.3 The dependency question this document must answer honestly

The governance surface is large. There is a strong presentational temptation to arrange every remaining question into a single ordered pipeline. **The sources do not support a single pipeline.** On the evidence, the dominant finding of this analysis is:

> **Most of the remaining governance questions have no source-established dependency on each other.**

The corpus contains an explicit, ratified *no-dependency* statement on exactly this point (see Section 6.3 and Critical Question M). That statement is honoured here rather than overridden.

---

## 2. Authoritative Baseline

### 2.1 Source Artifacts Inspected

All artifacts below were inspected **read-only**. None was modified.

| # | Artifact | Revision / Status |
|---|---|---|
| 1 | `I-004_GQ_PE1_DECISION_RECORD.md` | Rev 1.0 — RATIFIED / DECIDED BY PROJECT OWNER |
| 2 | `I-004_GQ_PE1_DECISION_PREPARATION.md` | Rev 1.0 — GOVERNANCE DECISION PREPARATION / PRE-DECISION |
| 3 | `I-004_GQ_PE2_DECISION_RECORD.md` | RATIFIED |
| 4 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` | Rev 1.3 |
| 5 | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` | Rev 1.0 — GOVERNANCE ALIGNMENT / NOT A NEW DECISION |
| 6 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` | Rev 1.1 |
| 7 | `I-004_SP_DECISION_1_PREPARATION.md` | Rev 1.1 |
| 8 | `I-004_SD026-D_DECISION_RECORD.md` | RATIFIED |
| 9 | `I-004_DECISION_0_BOARD_DECISION.md` | RATIFIED |
| 10 | `I-004_DECISION_0.md`, `I-004_DECISION_0_PATH_ANALYSIS.md` | Supporting |
| 11 | `governance/STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | Proposal — §16 Board Decision Matrix |
| 12 | `governance/STUDY_DUES_BUSINESS_TRUTH.md` | Business Truth Register |
| 13 | `I-004_GDEC_AFFECTED_ARTIFACT_ALIGNMENT_REVIEW.md` | Style / alignment reference |
| 14 | `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md` | Finance entitlement configuration review |

### 2.2 Ratified Baseline — Verified Unchanged

The following decisions were verified present and unmodified during this analysis. This document does not reopen, reinterpret, or extend any of them.

**Entitlement-creation family:**

- **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** (RATIFIED 2026-10-03)
- **GQ-PE-1 = OPTION A — PARTIAL CONTRIBUTION CREATES ENTITLEMENT** (RATIFIED 2026-10-03)

**Sufficiency / calculation / allocation:**

- SD-026-D-1 = C (ACCUMULATED CONTRIBUTION)
- SD-026-D-2 = D (CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION)
- SD-026-D-3 = D (ALLOCATION-DRIVEN)
- SD-026-D-4 = B (DISQUALIFYING CONDITION ONLY)
- MP-1 = B (CUMULATIVE CONTRIBUTION)
- PC-DEC-1 = C · PC-DEC-2 = B · PC-DEC-3 = FLOOR-WITH-MONETARY-REMAINDER · PC-DEC-4 = D (NO MINIMUM PAYMENT THRESHOLD)
- PP-DEC-1 = MODEL-C · PP-DEC-2 = C (governed sufficiency predicate) · PP-DEC-3 = C
- G-DEC-1 = C · G-DEC-2 = B · G-DEC-3 = A · G-DEC-4 = B · G-DEC-5 = A

**Architectural:**

- Decision 0 = PATH B
- ADR-046 — Enrollment owns LessonEntitlement (RATIFIED)
- ADR-047 — A1 / B1 / C1 / D1 (RATIFIED; D1 = deferment vehicle)

### 2.3 Ratified Family 1 Sufficiency Predicate

```
Financial Contribution >= Unit Value
        AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
where Unit Value = Financial Basis Amount / Unit Quantity
```

Family 1 is an **independent monetary threshold**. It is a **floor**, not a completeness test: it does not require satisfaction of the full Financial Basis Amount.

### 2.4 Ratified GQ-PE-1 Rule

> Where a Financial Contribution satisfies the ratified Family 1 Sufficiency Predicate, a partial contribution — that is, a contribution less than the full Financial Basis Amount — is permitted to create Lesson Entitlement under the applicable Enrollment entitlement-creation policy.

### 2.5 Preserved Semantic Invariants

The following separations are mandatory and are treated as binding inputs to this analysis, not as questions:

| Invariant | Established By |
|---|---|
| Calculation ≠ Sufficiency | SD-026-D-2 |
| Sufficiency ≠ Entitlement Creation | SD-026-D-2, PP-DEC-2 |
| Entitlement Creation ≠ Usability | ADR-046, PP-DEC-2 |
| Sufficiency ≠ Usability | ADR-046, PP-DEC-2 |
| Accumulated Contribution ≠ Sufficiency | SD-026-D-1, PP-DEC-2 |
| Outstanding (C-10) ≠ Attendance Authorization (C-11) | SD-028 |
| Monetary Remainder (C-12) ≠ Calculated Quantity (C-5) | PC-DEC-3 |

Recognized sequence, preserved without collapse:

```
Sufficiency → Entitlement Creation → Usability
```

Recognized authorization relationship, preserved:

```
Family 1 Sufficiency
  + GQ-PE-1 partial-entitlement policy
  + applicable Enrollment entitlement-creation policy
  → Entitlement Creation
```

Calculation supplies the quantity. Calculation is **not** the authorization condition.

### 2.6 Status of Integration Contract §16 #3

The governing formulation, per `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §3.1, is preserved:

> **§16 #3 is resolved for the exact Sufficiency Predicate by GQ-PE-2 and for the partial-contribution entitlement-creation dimension by GQ-PE-1; remaining entitlement-creation questions remain OPEN.**

The alignment artifact models §16 #3 as three dimensions:

| Dimension | Subject | Status |
|---|---|---|
| Dimension 1 | Exact Sufficiency Predicate | RESOLVED — GQ-PE-2 |
| Dimension 2 | Partial Contribution → Entitlement Creation permission | RESOLVED — GQ-PE-1 |
| Dimension 3 | Remaining entitlement-creation governance | **OPEN** |

The original §16 row #3 in the Integration Contract Proposal still reads `OPEN / NOT DECIDED`. That is the source's historical wording and is **preserved as provenance, not reconciled** by this document.

### 2.7 Preserved Provenance Inconsistencies

Per the governing instruction, contradictory historical wording is **classified, not silently reconciled**. The following are carried forward unchanged from the source corpus. Each is recorded here because it affects how a dependency claim must be read.

| ID | Location | Inconsistency | Disposition |
|---|---|---|---|
| P-9 | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §7.1 vs §7.3 | §7.1 attributes **AD-3 (Attendance Authorization)** to `SD-029 (CONFIRMED)`; §7.3 states AD-3 is **NOT GOVERNED** for the entitlement-absent case | PRESERVED. The two statements are reconcilable only by an *unstated scope distinction* (entitlement-present vs entitlement-absent). The sources do not state that distinction explicitly. **Not reconciled here.** |
| P-10 | Same doc, §7.1 vs `STUDY_DUES_BUSINESS_TRUTH.md` | §7.1 column reads `SD-027 (CONFIRMED)` / `SD-029 (CONFIRMED)`; the Business Truth Register records SD-027 formal governance as **GOVERNANCE REQUIRED** and SD-029 as **RATIFICATION NEEDED** | PRESERVED. §7.1's `(CONFIRMED)` denotes *Business Truth* confirmation; §7.3's `NOT GOVERNED` denotes *formal governance*. The sources do not label which register each term draws from. **Not reconciled here.** |
| P-11 | `I-004_DECISION_0_BOARD_DECISION.md:61` vs `I-004_SD026-D_DECISION_RECORD.md:352–359` | Decision 0 lists "prepayment allocation" as its own deferred sub-case; SD-026-D records a single line, "Multi-period prepayment quantity/allocation" | PRESERVED. A **grouping** difference, not an ordering. Affects Critical Question L. |
| P-12 | `I-004_SP_DECISION_1_PREPARATION.md` §8.2 | SP-DEC-6 / SP-DEC-7 representability findings were made against **Model A**, i.e. before Family 1 was ratified | PRESERVED. Reachability of the SP-DEC-6 / SP-DEC-7 states under the *ratified* Family 1 predicate is **not established** by the current sources. Affects Critical Questions A and B. |
| P-13 | Gate 1 status | Integration Contract §16 #1 reads `ALREADY RATIFIED (Gate 1)`; other artifacts record Gate 1 as `PENDING` | PRESERVED (carried forward from `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §2.4). **Not a dependency.** Listed only to record that it was not resolved. |

---

## 3. Current Open Governance Questions

### 3.1 Questions Named for Mapping

Twenty (20) questions were named in the mapping scope. Each is assigned an identifier `Q-nn` used throughout this document.

| ID | Question | Source |
|---|---|---|
| Q-01 | **SP-DEC-6** — What happens when Calculation > 0 but Sufficiency = FALSE? | SP-DEC-1 Preparation §8.2 |
| Q-02 | **SP-DEC-7** — What happens when Sufficiency = TRUE but Calculation = 0? | SP-DEC-1 Preparation §8.2 |
| Q-03 | **GQ-PE-3** — Is the sufficiency condition for partial entitlement the SAME as or DIFFERENT from full-basis sufficiency? | Business Semantics Governance §10 |
| Q-04 | **GQ-PE-4** — Does the monetary remainder affect usability of calculated entitlement units? | Business Semantics Governance §10 |
| Q-05 | **GQ-PE-5** — How does outstanding/debt interact with entitlement usability and attendance authorization? | Business Semantics Governance §10 |
| Q-06 | **GQ-PE-6** — When subsequent payments complete the basis, does existing entitlement UPDATE or is a NEW entitlement created? | Business Semantics Governance §10 |
| Q-07 | **GQ-PE-7** — How does the 1750 DA ↔ 8 lessons business example translate to a governed rule? | Business Semantics Governance §10 |
| Q-08 | **GQ-PE-8** — If partial entitlement is governed, what happens to the concept of "Entitlement Balance" (C-8)? | Business Semantics Governance §10 |
| Q-09 | **Cap / overpayment** — treatment of a contribution exceeding the Financial Basis Amount | Business Semantics Governance §9.1 S-7, §9.3 |
| Q-10 | **Sub-threshold contribution treatment** — treatment of a contribution below Unit Value | Business Semantics Governance §9.2 S-17; GQ-PE-1 Decision Record §9 |
| Q-11 | **Monetary Remainder storage / ownership** | C-12 definition; GQ-PE-1 Decision Record §18 |
| Q-12 | **Refund / reversal** — entitlement effect | SD-026-D Decision Record:352–359 |
| Q-13 | **Discount** — entitlement effect | SD-026-D Decision Record:352–359 |
| Q-14 | **Multi-period allocation** | SD-026-D Decision Record:352–359 |
| Q-15 | **Prepayment allocation** | Decision 0 Board Decision:61; Integration Contract §16 row 17 |
| Q-16 | **Bonus / trial / manual adjustment** — entitlement effect | SD-026-D Decision Record:352–359 |
| Q-17 | **Debt-based attendance authorization (AD-3)** | Business Semantics Governance §7.1, §7.3 |
| Q-18 | **Financial consequence of attendance on debt (AD-4)** | Business Semantics Governance §7.3 |
| Q-19 | **Usability policy** (general) — C-9 | Business Semantics Governance §4.1 C-9 |
| Q-20 | **Remaining entitlement-creation governance questions** — §16 #3 Dimension 3 | §16 #3 Alignment Artifact §3, §6 |

### 3.2 Additional OPEN Items Identified During Mapping

The mapping scope also required identifying **any other OPEN item that is a true dependency relevant to this sequence**. Twelve (12) additional items were identified. Each is assigned `A-nn`.

| ID | Item | Source | True dependency relevant to this sequence? |
|---|---|---|---|
| A-01 | **SP-DEC-2** — Sufficiency ↔ Proportional Calculation | SP-DEC-1 Preparation §8.2 | NO — declared dependency (SP-DEC-1) is substantively satisfied |
| A-02 | **SP-DEC-3** — Sufficiency ↔ Accumulated Contribution | SP-DEC-1 Preparation §8.2 | NO — carries a **residual** open part (timing / re-evaluation), not a dependency on others |
| A-03 | **SP-DEC-4** — Sufficiency ↔ Multiple Payments | SP-DEC-1 Preparation §8.2 | NO — carries a **residual** open part (allocation mechanics), overlapping A-10 |
| A-04 | **GQ-PE-9** — Should business semantics be formalized before reopening the Sufficiency Predicate? | Business Semantics Governance §10 | NO — meta-governance; source states "Dependencies: None" |
| A-05 | **GQ-PE-10** — Relationship between this proposal and Model A/B/C | Business Semantics Governance §10 | NO — meta-governance; no dependency line captured in source |
| A-06 | **GD-1** — Billing cadence | Business Truth:835, :854; Integration Contract §16 row 15 | **YES** — source-declared blocker (see Section 6) |
| A-07 | **SD-017** — Unjustified ABSENT entitlement behaviour | Business Truth:654, :779; §16 row 12 | NO — OPEN, DEFER, no ordering declared |
| A-08 | **SD-034** — Price difference on subject change | Business Truth:671, :756; §16 row 14 | NO — GOVERNANCE REQUIRED (calculation mechanism OPEN) |
| A-09 | **Billing Account** (SD-038) | Integration Contract §16 row 16 | NO — DEFERRED, preserved as-is |
| A-10 | **Payment Allocation** (SD-040) | Integration Contract §16 row 17 | NO — DEFERRED, preserved as-is |
| A-11 | **Residual SP-DEC-1 scope** | GQ-PE-1 Decision Record §18.1; Alignment Artifact §6 | NO — scope not defined by the sources |
| A-12 | **Gate 1 status conflict** | Alignment Artifact §2.4 | **NO — not a dependency.** Provenance item (P-13) |

### 3.3 Items Considered and NOT Included

The following were considered and excluded because they are **downstream of governance**, not governance questions:

- Integration Contract §16 rows 18–23 — technical propagation mechanism, consistency model, retry/failure mechanism, idempotency implementation, database schema / aggregate structure, API / event / command design. Each is recorded in the source as `DOWNSTREAM — Technical Design`.

These are catalogued in Section 9.3, not classified as governance questions.

### 3.4 Mapping Tally

| Category | Count |
|---|---|
| Named questions mapped (Q-01 … Q-20) | 20 |
| Additional OPEN items identified (A-01 … A-12) | 12 |
| **Total items mapped** | **32** |
| — of which governance questions | 30 |
| — of which a container (§16 #3 Dim 3) | 1 (Q-20) |
| — of which a non-dependency provenance item | 1 (A-12) |

---

## 4. Dependency Classification

### 4.1 Class Definitions

| Class | Name | Meaning |
|---|---|---|
| **A** | **BLOCKING** | Another governance decision cannot be made coherently until this is resolved. Source-declared. |
| **B** | **DEPENDENT** | This question has at least one unmet prerequisite — either an OPEN governance question or a non-ratified business-truth item. |
| **C** | **INDEPENDENT** | This question's declared prerequisites are all already ratified/decided. It can be decided on its own. |
| **D** | **DOWNSTREAM** | Not a governance question at this layer. Belongs to Technical Design. |
| **E** | **NON-BLOCKING-DEFERRED** | Formally deferred by an existing ratified instrument. Nothing depends on it; it depends on nothing OPEN. |

**Binding rule applied:** a question is classified **A BLOCKING** only where a source states that another decision cannot proceed without it. Relatedness alone is never sufficient.

### 4.2 Dependency Type Definitions

| Type | Meaning |
|---|---|
| **HARD** | A source explicitly states the dependency, or the dependency is necessarily entailed by a source. |
| **SOFT** | A source cites or references another question as an input, without declaring it a prerequisite. |
| **NO DEPENDENCY** | All declared prerequisites are satisfied; no OPEN prerequisite is named. |
| **DOWNSTREAM** | The item is assigned by a source to a later, non-governance layer. |
| **DEFERRED-NON-BLOCKING** | A ratified instrument records the item as deferred and preserves it as-is. |

### 4.3 Evidence and Confidence Rule

The Evidence column in Section 5 cites the artifact and locator that supports the entry.

Confidence is recorded **only** where the source explicitly states the dependency set:

- **HIGH** — the source states the dependency (or the absence of one) explicitly.
- **NOT ESTABLISHED** — the sources do not establish the dependency. In these cases the Evidence column contains, verbatim: **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE**

No confidence value has been assigned by inference.

---

## 5. Dependency Matrix

### 5.1 Named Questions (Q-01 … Q-20)

| Question | Classification | Depends On | Blocks | Dependency Type | Evidence | Confidence |
|---|---|---|---|---|---|---|
| **Q-01** SP-DEC-6 | E NON-BLOCKING-DEFERRED | SP-DEC-1 (substantively addressed; residual scope OPEN — A-11) | — none established | DEFERRED-NON-BLOCKING | `I-004_SP_DECISION_1_PREPARATION.md` §8.2 SP-DEC-6 row: the only declared dependency is SP-DEC-1. No source names SP-DEC-6 as a prerequisite for any other question. | HIGH — dependency set explicitly stated |
| **Q-02** SP-DEC-7 | E NON-BLOCKING-DEFERRED | SP-DEC-1 (substantively addressed; residual scope OPEN — A-11) | — none established | DEFERRED-NON-BLOCKING | `I-004_SP_DECISION_1_PREPARATION.md` §8.2 SP-DEC-7 row. See P-12: representability finding was made against Model A. | HIGH — dependency set explicitly stated |
| **Q-03** GQ-PE-3 | C INDEPENDENT | GQ-PE-1 = YES (**RATIFIED** — satisfied) | — none established | NO DEPENDENCY | `I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §10 GQ-PE-3: "**Dependencies:** GQ-PE-1 = YES." | HIGH |
| **Q-04** GQ-PE-4 | C INDEPENDENT | GQ-PE-1 (**RATIFIED**); PC-DEC-3 (**RATIFIED**) | — none established | NO DEPENDENCY | Same doc, §10 GQ-PE-4: "**Dependencies:** GQ-PE-1 = YES, PC-DEC-3 (RATIFIED)." | HIGH |
| **Q-05** GQ-PE-5 | C INDEPENDENT | GQ-PE-1 (**RATIFIED**); SD-028 (Business Truth CONFIRMED); one internal unresolved case (§7.3 of the same doc) | — none established | NO DEPENDENCY on a separate OPEN artifact | Same doc, §10 GQ-PE-5: "**Dependencies:** GQ-PE-1 = YES, SD-028 (CONFIRMED), §7.3 (unresolved case)." The §7.3 case is internal to this question, not a separate artifact. | HIGH — dependency set explicitly stated |
| **Q-06** GQ-PE-6 | C INDEPENDENT | GQ-PE-1 (**RATIFIED**); MP-1 (**DECIDED**) | Q-08 (soft — supplies the mechanism Q-08 describes) | NO DEPENDENCY — all declared prerequisites satisfied | Same doc, §10 GQ-PE-6: "**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution)." GQ-PE-8 is **not** listed. See Critical Question C/D. | HIGH — absence of the GQ-PE-8 edge is explicit |
| **Q-07** GQ-PE-7 | C INDEPENDENT | G-DEC-1..5 (**RATIFIED**); ADR-047 (**RATIFIED**) | — none established | NO DEPENDENCY | Same doc, §10 GQ-PE-7: "**Dependencies:** G-DEC-1..5 (RATIFIED), ADR-047 (RATIFIED)." See Critical Question N. | HIGH |
| **Q-08** GQ-PE-8 | B DEPENDENT | GQ-PE-1 (**RATIFIED**); SD-022 (**RATIFICATION NEEDED**); SD-031 (**RATIFICATION NEEDED**); SD-033 (**RATIFICATION NEEDED**); Q-06 (soft, mechanism) | — none established | HARD (on SD-022 / SD-031 / SD-033) + SOFT (on Q-06) | Same doc, §10 GQ-PE-8: "**Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033." Statuses from `governance/STUDY_DUES_BUSINESS_TRUTH.md:735, :741, :742`. | HIGH — dependency set explicitly stated |
| **Q-09** Cap / overpayment | C INDEPENDENT | — | — none established | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | `I-004_PARTIAL_..._GOVERNANCE.md` §9.1 S-7 and §9.3 row: "Overpayment \| S-7 \| PARTIALLY — Model A produces SUFFICIENT; overpayment behavior not governed." `I-004_GQ_PE1_DECISION_RECORD.md` §18 lists cap/overpayment OPEN with no dependency statement. | NOT ESTABLISHED |
| **Q-10** Sub-threshold contribution | C INDEPENDENT | GQ-PE-1 (**RATIFIED**); PC-DEC-3 (**RATIFIED**, supplies the remainder definition) | — none established | NO DEPENDENCY on any OPEN question | `I-004_GQ_PE1_DECISION_RECORD.md` §9 distinguishes a Monetary Remainder from a sub-threshold contribution; §9.2 S-17 records the sub-threshold case as NOT GOVERNED. C-12 defines Monetary Remainder by reference to PC-DEC-3. | HIGH for the PC-DEC-3 dependency; NOT ESTABLISHED for any dependency on an OPEN remainder question |
| **Q-11** Monetary Remainder storage / ownership | D DOWNSTREAM (storage) · C INDEPENDENT (ownership semantics) | — | — none established | DOWNSTREAM · **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | C-12: "Finance/Enrollment (**pending ownership governance**)". Integration Contract §16 rows 18–23 assign technical realisation to Technical Design. | NOT ESTABLISHED |
| **Q-12** Refund / reversal | E NON-BLOCKING-DEFERRED | — | — none established | DEFERRED-NON-BLOCKING / NO DEPENDENCY | `I-004_SD026-D_DECISION_RECORD.md:352–359` — "DEFERRED — separate future governance". `I-004_DECISION_0_BOARD_DECISION.md:93` — ratified no-dependency statement. | HIGH — explicitly stated |
| **Q-13** Discount | E NON-BLOCKING-DEFERRED | — | — none established | DEFERRED-NON-BLOCKING / NO DEPENDENCY | As Q-12. Note: Refund and FinancialDiscount are recorded as **[A] RATIFIED Finance entities owned by BillingAccount** in `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md`. The **entity** is ratified; the **entitlement effect** is deferred. | HIGH |
| **Q-14** Multi-period allocation | E NON-BLOCKING-DEFERRED | — (co-located with Q-15 in SD-026-D — see P-11) | — none established | DEFERRED-NON-BLOCKING | `I-004_SD026-D_DECISION_RECORD.md:352–359`; `I-004_DECISION_0_BOARD_DECISION.md:167`. | HIGH |
| **Q-15** Prepayment allocation | E NON-BLOCKING-DEFERRED | — | — none established | DEFERRED-NON-BLOCKING / **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** for any ordering with Q-14 | `I-004_DECISION_0_BOARD_DECISION.md:61` lists "prepayment allocation" as a distinct deferred sub-case; `I-004_SD026-D_DECISION_RECORD.md:352–359` combines "Multi-period prepayment quantity/allocation" on one line. Integration Contract §16 row 17 `DEFER`. | HIGH for deferral; NOT ESTABLISHED for any ordering with Q-14 |
| **Q-16** Bonus / trial / manual adjustment | E NON-BLOCKING-DEFERRED | — | — none established | DEFERRED-NON-BLOCKING | `I-004_SD026-D_DECISION_RECORD.md:352–359`; `I-004_DECISION_0_BOARD_DECISION.md:93`. | HIGH |
| **Q-17** Debt-based attendance authorization (AD-3) | C INDEPENDENT | — | — none established | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | `I-004_PARTIAL_..._GOVERNANCE.md` §7.1 AD-3 row; §7.3 "NOT GOVERNED"; C-11 definition names SD-028 and SD-029 as governing sources without ordering them against C-9. See P-9 / P-10. | NOT ESTABLISHED |
| **Q-18** Financial consequence of attendance on debt (AD-4) | B DEPENDENT | **GD-1 (billing cadence)** — via SD-027 | — none established | **HARD** | `governance/STUDY_DUES_BUSINESS_TRUTH.md:428` — "GOVERNANCE REQUIRED — blocked by GD-1 (billing cadence). Overdue/ageing/grace-period semantics are OPEN." Also :432, :664, :755, :802. | HIGH — explicitly stated |
| **Q-19** Usability policy (general) | C INDEPENDENT (composite) | — | — | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | C-9 defines Usability as a separate lifecycle determination. §4.2 records C-6 ≠ C-9. The sources define Usability but do not state which artifact governs a general Usability *policy*, nor any ordering. Constituent relationship with Q-04 and Q-05(A) noted in §7.2 — **not** a dependency edge. | NOT ESTABLISHED |
| **Q-20** §16 #3 Dimension 3 | C INDEPENDENT (container) | — | — | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** — it is a container, not a single decision | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §3.1, §3.4, §6. | NOT ESTABLISHED |

### 5.2 Additional Items (A-01 … A-12)

| Item | Classification | Depends On | Blocks | Dependency Type | Evidence | Confidence |
|---|---|---|---|---|---|---|
| **A-01** SP-DEC-2 | C INDEPENDENT (substantively determined) | SP-DEC-1 (substantively satisfied) | — | NO DEPENDENCY | `I-004_SP_DECISION_1_PREPARATION.md` §8.2 SP-DEC-2 row: "If Option A: calculation is independent of sufficiency (mechanically determined)." Ratified Family 1 is Option-A-family. **Raised as a question only because the record does not show a formal disposition; that is an observation, not a dependency.** | HIGH |
| **A-02** SP-DEC-3 | E NON-BLOCKING-DEFERRED (residual OPEN) | SP-DEC-1; SD-026-D-1 + MP-1 (**DECIDED**) | — | DEFERRED-NON-BLOCKING | §8.2 SP-DEC-3 row: "(C) Any timing/re-evaluation behavior is NOT governed by SP-DEC-1 … Timing/re-evaluation remains UNRESOLVED." | HIGH |
| **A-03** SP-DEC-4 | E NON-BLOCKING-DEFERRED (residual OPEN) | SP-DEC-1; D-3 (**DECIDED**); MP-1 (**DECIDED**) | — | DEFERRED-NON-BLOCKING | §8.2 SP-DEC-4 row: "(D) Complete payment-allocation mechanics remain outside this decision package … Allocation mechanics remain UNRESOLVED." Overlaps A-10. | HIGH |
| **A-04** GQ-PE-9 | C INDEPENDENT | — | — | NO DEPENDENCY | Business Semantics Governance §10 GQ-PE-9: "**Dependencies:** None — meta-governance question." | HIGH |
| **A-05** GQ-PE-10 | C INDEPENDENT | — | — | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | Business Semantics Governance §10 GQ-PE-10 — no "Dependencies:" line present in the source section. | NOT ESTABLISHED |
| **A-06** GD-1 (billing cadence) | **A BLOCKING** (source-declared) | — (upstream) | SD-027 / Q-18; and, per the register, "outstanding, entitlement, carry-over" | **HARD** (declared blocker) | `STUDY_DUES_BUSINESS_TRUTH.md:835` ("Resolve GD-1 (billing cadence)") and `:854` ("Is GD-1 (billing cadence) resolved? \| **Blocks outstanding, entitlement, carry-over**"). Integration Contract §16 row 15: `UNRESOLVED` → `DEFER — separate governance gate`. | HIGH for the declared block; **the scope of the "entitlement" and "carry-over" parts is NOT decomposed by the sources** |
| **A-07** SD-017 | E NON-BLOCKING-DEFERRED | — | — | DEFERRED-NON-BLOCKING | `STUDY_DUES_BUSINESS_TRUTH.md:654, :779` — `OPEN`; Integration Contract §16 row 12 `DEFER`. | HIGH |
| **A-08** SD-034 | E NON-BLOCKING-DEFERRED | — | — | DEFERRED-NON-BLOCKING | `STUDY_DUES_BUSINESS_TRUTH.md:671, :756` — "GOVERNANCE REQUIRED (calculation mechanism OPEN)"; §16 row 14 `DEFER`. | HIGH |
| **A-09** Billing Account (SD-038) | E NON-BLOCKING-DEFERRED | — | — | DEFERRED-NON-BLOCKING | Integration Contract §16 row 16: `DEFER — preserved as-is`. | HIGH |
| **A-10** Payment Allocation (SD-040) | E NON-BLOCKING-DEFERRED | — | — | DEFERRED-NON-BLOCKING | Integration Contract §16 row 17: `DEFER — preserved as-is`. Overlaps A-03 residual. | HIGH |
| **A-11** Residual SP-DEC-1 scope | C INDEPENDENT | — | — | **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** | `I-004_GQ_PE1_DECISION_RECORD.md` §18.1; `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §6. The residual scope is not defined by any source. | NOT ESTABLISHED |
| **A-12** Gate 1 status conflict | — **NOT A DEPENDENCY** | n/a | n/a | NO DEPENDENCY | `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §2.4. Provenance item P-13. | HIGH — as a provenance finding; **NOT A DEPENDENCY** |

### 5.3 Critical Question Determinations (A – N)

Each critical question is answered on the evidence only.

---

**A. Does SP-DEC-6 block any current question?**

**NO.**

SP-DEC-6 asks what happens when Calculation > 0 but Sufficiency = FALSE. Its declared dependency set, per `I-004_SP_DECISION_1_PREPARATION.md` §8.2, is SP-DEC-1 alone. No source names SP-DEC-6 as a prerequisite for any other question in the corpus. Classification: **E NON-BLOCKING-DEFERRED**.

---

**B. Does SP-DEC-7 block any current question?**

**NO.**

SP-DEC-7 asks what happens when Sufficiency = TRUE but Calculation = 0. Its declared dependency set is SP-DEC-1 alone. No source names SP-DEC-7 as a prerequisite for any other question. Classification: **E NON-BLOCKING-DEFERRED**.

*Preservation note (P-12):* the source's representability finding for this state was made against **Model A**, i.e. before Family 1 was ratified. Whether the state remains reachable under the ratified Family 1 predicate is **not established** by the current sources. That is a matter for SP-DEC-7's own decision package, and it does not create a dependency on any other question.

---

**C. Does GQ-PE-6 (subsequent contribution: UPDATE vs NEW entitlement) depend on Entitlement Balance semantics?**

**NO dependency in that direction is established.**

GQ-PE-6's declared dependency set is "GQ-PE-1 = YES, MP-1 (cumulative contribution)". Neither is Entitlement Balance (C-8). GQ-PE-6 asks a **creation/update** question; GQ-PE-8 asks a **balance-representation** question, and GQ-PE-8's own body cites GQ-PE-6 as the mechanism by which a subsequent contribution may change the balance. The citation therefore runs **GQ-PE-6 → GQ-PE-8**, not the reverse.

---

**D. Does GQ-PE-8 (Entitlement Balance) need to precede GQ-PE-6?**

**NO.**

The sources do not establish that ordering. GQ-PE-8's declared dependency set is "GQ-PE-1 = YES, SD-022, SD-031, SD-033" — GQ-PE-6 is **not** listed. The only relationship evidenced is the soft citation described in C, running from GQ-PE-6 to GQ-PE-8.

---

**E. Does GQ-PE-4 (Monetary Remainder ↔ Usability) depend on remainder ownership/storage first?**

**NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE.**

GQ-PE-4's declared dependencies are "GQ-PE-1 = YES, PC-DEC-3 (RATIFIED)" — both satisfied. Remainder ownership/storage (Q-11) is a separately listed OPEN item, and no source states an ordering between Q-04 and Q-11 in either direction.

---

**F. Does remainder storage/ownership require GQ-PE-4 first, or can ownership be governed independently?**

**NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE in either direction.**

The item decomposes, on the evidence, into two parts:

- **Storage** — assigned by Integration Contract §16 rows 18–23 to `DOWNSTREAM — Technical Design`. Classification **D DOWNSTREAM**.
- **Ownership** — C-12 records "Finance/Enrollment (pending ownership governance)". No source states a prerequisite. It **can be governed independently**, and this document creates no ownership rule.

---

**G. Does GQ-PE-5 (Outstanding / Usability / Attendance Authorization) depend on Usability policy?**

**The sources do not establish a dependency on a separate Usability policy.**

GQ-PE-5's declared dependencies are "GQ-PE-1 = YES, SD-028 (CONFIRMED), §7.3 (unresolved case)" — the first is ratified, the second is a confirmed business truth, and the third is internal to the same document. GQ-PE-5's Dimension A **is a constituent** of usability policy (C-9), not a consumer of it. Recording this as a *constituent relationship* rather than a dependency edge is the evidence-faithful classification; treating it as a prerequisite would be inventing a dependency.

*Completeness observation (not a dependency):* deciding a general Usability policy without GQ-PE-5 would leave the outstanding dimension (C-10 × C-9) unspecified. That is an observation about coverage, not a source-established dependency.

---

**H. Does debt-based attendance authorization (AD-3) depend on the Usability decision (C-9)?**

**NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE.**

`I-004_PARTIAL_ENTITLEMENT_AND_SUFFICIENCY_BUSINESS_SEMANTICS_GOVERNANCE.md` §7.2 and §7.3 treat AD-3 as a distinct semantic dimension from C-9 (Usability). C-11 (Attendance Authorization) is defined as a separate lifecycle determination with its own named governing sources (SD-028, SD-029). No source orders AD-3 against C-9.

*Preserved provenance (P-9, P-10):* §7.1 attributes AD-3 to `SD-029 (CONFIRMED)` while §7.3 states AD-3 is `NOT GOVERNED`. These are reconcilable only by an unstated scope distinction, and the Business Truth Register records SD-029 formal governance as `RATIFICATION NEEDED`. **Not reconciled here.**

---

**I. Does financial consequence of attendance on debt (AD-4) depend on debt-based attendance authorization (AD-3)?**

**NO EXPLICIT DEPENDENCY ESTABLISHED between AD-3 and AD-4.**

However, AD-4 **is** dependent — on a different item. The financial-outstanding semantics are source-declared as blocked:

> `STUDY_DUES_BUSINESS_TRUTH.md:428` — "**Formal Governance:** GOVERNANCE REQUIRED — blocked by GD-1 (billing cadence). Overdue/ageing/grace-period semantics are OPEN."

So the dependency edge is **Q-18 (AD-4) → GD-1 (A-06)**, type **HARD**, and it is *not* an edge to AD-3. AD-3 and AD-4 sit in different domains on the evidence: AD-3 is administrative authority; AD-4 is Finance monetary truth.

---

**J. Does sub-threshold contribution treatment depend on remainder semantics?**

**No dependency on an OPEN remainder question is established.**

The remainder definition that exists is supplied by **PC-DEC-3, which is RATIFIED**. C-12 defines Monetary Remainder as the fractional monetary value preserved when Calculation floors to complete units, and §4.2 records the mandatory separation C-12 ≠ C-5. The sources separately distinguish a **Monetary Remainder** from a **sub-threshold Financial Contribution** (a contribution below Unit Value), and record the sub-threshold case (S-17) as NOT GOVERNED.

The open sub-questions inside S-17 — whether a sub-threshold amount is a contribution with no entitlement, or a remainder — are the **content** of Q-10, not a prerequisite for it. Q-10 is therefore **C INDEPENDENT**; its own decision must state its relationship to PC-DEC-3, and PC-DEC-3 is not an open dependency.

---

**K. Does cap/overpayment depend on Entitlement Balance?**

**NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE.**

`I-004_PARTIAL_..._GOVERNANCE.md` §9.1 records scenario S-7 (contribution 2000 DA against a 1750 DA basis) and §9.3 classifies overpayment as "PARTIALLY" governed. `I-004_GQ_PE1_DECISION_RECORD.md` §18 lists cap/overpayment as OPEN. No source states an ordering with GQ-PE-8 (C-8). An informational overlap exists; an informational overlap is not a dependency.

---

**L. Does prepayment allocation depend on multi-period allocation?**

**NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE.**

The artifacts differ in **grouping**, not in ordering (preserved as P-11):

- `I-004_DECISION_0_BOARD_DECISION.md:61` lists "prepayment allocation" as its own deferred sub-case.
- `I-004_SD026-D_DECISION_RECORD.md:352–359` records a single deferred line, "Multi-period prepayment quantity/allocation".

Neither establishes a sequence between them. Both are **E NON-BLOCKING-DEFERRED**.

---

**M. Do refund/reversal and discount depend on Entitlement Balance, or can they be governed independently?**

**They can be governed independently.**

This is the strongest-supported determination in this analysis, and it rests on a **ratified Board statement**:

> `I-004_DECISION_0_BOARD_DECISION.md:93` — "Resolving one SD-026-D sub-case does not automatically resolve every other deferred sub-case (discount, refund, reversal, cancellation effect, multi-period prepayment quantity, bonus, trial, manual remain deferred unless separately decided)."

Each deferred sub-case is therefore **independently decidable**, and **no dependency on Entitlement Balance (C-8) is established**.

*Nuance preserved for Q-13 (Discount):* Refund and FinancialDiscount are recorded as **[A] RATIFIED Finance entities owned by BillingAccount** in `EDUNOVA_GENERIC_FINANCIAL_ENTITLEMENT_CONFIGURATION_GOVERNANCE_REVIEW.md`. The **entity** is ratified. The **entitlement effect** is deferred. That distinction is preserved, not collapsed.

---

**N. Does GQ-PE-7 (MAS configuration) block any semantic governance question, or is it configuration realization rather than semantic dependency?**

**GQ-PE-7 does not block anything, and the evidence supports the configuration-realization reading.**

GQ-PE-7's declared dependency set is "G-DEC-1..5 (RATIFIED), ADR-047 (RATIFIED)" — every prerequisite is already satisfied. Its subject is the translation of the 1750 DA ↔ 8 lessons business example into a governed rule. The corpus repeatedly marks that example as **MAS-specific, not a universal EduNova value**.

Classification: **C INDEPENDENT / configuration realization. NO DEPENDENCY EDGE.** GQ-PE-7 is not a semantic prerequisite for any question in this map.

---

## 6. Hard Dependencies

A **HARD** dependency exists only where a source explicitly states it, or where it is necessarily entailed by a source. Three hard items were found. That number is small because the corpus is explicit about deferral and independence.

### 6.1 HARD-1 — Q-08 (GQ-PE-8, Entitlement Balance) → SD-022, SD-031, SD-033

| Field | Value |
|---|---|
| Dependent | Q-08 — GQ-PE-8, Entitlement Balance (C-8) |
| Prerequisite | SD-022 (unused entitlement carries over), SD-031 (group change transfers entitlement), SD-033 (subject change transfers applicable entitlement) |
| Type | HARD |
| Evidence | `I-004_PARTIAL_..._GOVERNANCE.md` §10 GQ-PE-8: "**Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033." |
| Status of prerequisites | All three recorded as `CONFIRMED` business truth / `RATIFICATION NEEDED` formal governance — `STUDY_DUES_BUSINESS_TRUTH.md:735, :741, :742` |
| Consequence for sequencing | GQ-PE-8 is **B DEPENDENT**. It cannot be decided coherently as an isolated question while the carry-over, group-change, and subject-change entitlement behaviours lack formal governance recording. |

### 6.2 HARD-2 — Q-18 (AD-4, financial outstanding) → GD-1 (billing cadence)

| Field | Value |
|---|---|
| Dependent | Q-18 — financial consequence of attendance on debt (AD-4); SD-027 |
| Prerequisite | GD-1 — billing cadence |
| Type | HARD |
| Evidence | `STUDY_DUES_BUSINESS_TRUTH.md:428` — "GOVERNANCE REQUIRED — blocked by GD-1 (billing cadence). Overdue/ageing/grace-period semantics are OPEN." Reinforced at :432, :664, :755, :802, :816. Integration Contract §16 row 15: `UNRESOLVED` → `DEFER — separate governance gate`. |
| Consequence for sequencing | The **outstanding** dimension of attendance-and-finance cannot be decided before GD-1. This is the only hard blocker found in the map. |

### 6.3 HARD-3 — GD-1 (A-06) as a declared blocker with undecomposed scope

| Field | Value |
|---|---|
| Blocking item | A-06 — GD-1 (billing cadence) |
| Declared effect | "**Blocks outstanding, entitlement, carry-over**" — `STUDY_DUES_BUSINESS_TRUTH.md:854` |
| Type | HARD (declared) |
| Evidence | `STUDY_DUES_BUSINESS_TRUTH.md:835`, `:854` |
| **Scope qualification — preserved, not reconciled** | The register states the block at the level of a summary table. It does **not** decompose what "entitlement" and "carry-over" mean in that sentence, nor which specific governance questions they cover. **This document does not decompose them either.** |
| Countervailing evidence, preserved | GQ-PE-1 and GQ-PE-2 were decided on 2026-10-03 with GD-1 unresolved. No source states that GD-1 blocked those decisions. Therefore GD-1 is **not** established as a blocker of the entitlement-semantics decisions already taken. |
| Consequence for sequencing | Only **HARD-2** (outstanding / SD-027) is unambiguously attributable to GD-1 on the evidence. The broader "entitlement, carry-over" reach of the block is recorded as declared-but-undecomposed. |

### 6.4 Satisfied Hard Dependencies (No Longer Blocking)

These dependencies are real but already met. They are listed so that they are not mistaken for open blockers.

| Question | Declared Dependencies | All Satisfied? | Evidence |
|---|---|---|---|
| Q-01 SP-DEC-6 | SP-DEC-1 | Substantively — for the predicate dimension | SP-DEC-1 Preparation §8.2 |
| Q-02 SP-DEC-7 | SP-DEC-1 | Substantively — for the predicate dimension | SP-DEC-1 Preparation §8.2 |
| Q-03 GQ-PE-3 | GQ-PE-1 | YES — RATIFIED | §10 |
| Q-04 GQ-PE-4 | GQ-PE-1; PC-DEC-3 | YES — both RATIFIED | §10 |
| Q-05 GQ-PE-5 | GQ-PE-1; SD-028 | YES — RATIFIED / Business Truth CONFIRMED | §10 |
| Q-06 GQ-PE-6 | GQ-PE-1; MP-1 | YES — RATIFIED / DECIDED | §10 |
| Q-07 GQ-PE-7 | G-DEC-1..5; ADR-047 | YES — all RATIFIED | §10 |
| Q-10 Sub-threshold | GQ-PE-1; PC-DEC-3 | YES — both RATIFIED | Decision Record §9 |
| A-01 SP-DEC-2 | SP-DEC-1 | Substantively determined | SP-DEC-1 Preparation §8.2 |
| A-02 SP-DEC-3 | SP-DEC-1; SD-026-D-1; MP-1 | Partly — residual timing/re-evaluation UNRESOLVED | SP-DEC-1 Preparation §8.2 |
| A-03 SP-DEC-4 | SP-DEC-1; D-3; MP-1 | Partly — residual allocation mechanics UNRESOLVED | SP-DEC-1 Preparation §8.2 |

**Reading note.** The residual parts of A-02 and A-03 (and the residual scope of A-11) are the only places where a satisfied dependency leaves something open. They are recorded as **residual**, and are **not** dependencies on any other question in this map.

---

## 7. Soft Dependencies

A **SOFT** dependency exists where a source cites or references another question as an input without declaring it a prerequisite. **One** soft dependency was established.

### 7.1 SOFT-1 — Q-08 (GQ-PE-8) references Q-06 (GQ-PE-6)

| Field | Value |
|---|---|
| From | Q-08 — GQ-PE-8, Entitlement Balance (C-8) |
| To | Q-06 — GQ-PE-6, UPDATE vs NEW on subsequent contribution |
| Type | SOFT |
| Evidence | GQ-PE-8 body: "**Subsequent payment = balance may increase (GQ-PE-6)**" — `I-004_PARTIAL_..._GOVERNANCE.md` §10 |
| Why SOFT and not HARD | GQ-PE-6 appears in GQ-PE-8's **body**, not in its `Dependencies:` line. The source declares GQ-PE-8's prerequisites as GQ-PE-1, SD-022, SD-031, SD-033. |
| Direction | Q-06 → Q-08. The reverse is not evidenced. |
| Consequence | If Q-06 is decided first, Q-08's balance-representation question becomes better specified. The sources do not require that order. |

### 7.2 Constituent Relationships — Recorded but NOT Classified as Dependencies

The following relationships exist in the corpus and are recorded so they are not mistaken for dependency edges.

| Relationship | Basis | Classification |
|---|---|---|
| Q-19 (Usability policy) **contains** Q-04 (GQ-PE-4) and Q-05 Dimension A (GQ-PE-5) | C-9 defines Usability as a lifecycle determination; §4.2 records C-6 ≠ C-9; GQ-PE-4 and GQ-PE-5(A) each address one dimension of it | **CONSTITUENT — NOT A DEPENDENCY.** No source orders the aggregate against its parts. |
| Q-20 (§16 #3 Dimension 3) **contains** the remaining entitlement-creation questions | §16 #3 Alignment Artifact §3.1, §6 | **CONTAINER — NOT A DEPENDENCY.** A container is not a decision and cannot be a prerequisite. |
| A-11 (residual SP-DEC-1 scope) **relates to** Q-01, Q-02, A-01, A-02, A-03 | GQ-PE-1 Decision Record §18.1; Alignment Artifact §6 | **SCOPE RELATION — NOT A DEPENDENCY.** Neither direction is stated. |
| A-03 (SP-DEC-4 residual) **overlaps** A-10 (Payment Allocation) | SP-DEC-1 Preparation §8.2: "Complete payment-allocation mechanics remain outside this decision package" | **OVERLAP — NOT A DEPENDENCY.** Neither direction is stated. |
| Q-09 (cap/overpayment) **overlaps** Q-03 and Q-08 conceptually | S-7 and §9.3 mark overpayment PARTIALLY governed | **OVERLAP — NOT A DEPENDENCY.** No source states an ordering. |
| Q-11 (remainder ownership) **sits in the same semantic area** as Q-04 | C-12; PC-DEC-3 | **OVERLAP — NOT A DEPENDENCY.** See Critical Questions E and F. |

### 7.3 Soft-Dependency Tally

| Type | Count |
|---|---|
| Established SOFT edges | **1** (SOFT-1) |
| Constituent / container / overlap relationships recorded as non-edges | 6 |

**Note on the small count.** This is the evidence-faithful result. The corpus does not weave the remaining questions into a dependency network; it explicitly defers most of them and explicitly declares their mutual independence. Producing a larger soft-dependency count would require inference the sources do not support.

---

## 8. Independent Questions

These questions have **no unmet prerequisite** and no source-established dependency on any other OPEN question. Any of them can be decided on its own.

| # | Question | Classification | Why independent |
|---|---|---|---|
| 1 | **Q-03** GQ-PE-3 | C INDEPENDENT | Only declared dependency (GQ-PE-1) is RATIFIED |
| 2 | **Q-04** GQ-PE-4 | C INDEPENDENT | GQ-PE-1 and PC-DEC-3 both RATIFIED |
| 3 | **Q-05** GQ-PE-5 | C INDEPENDENT | GQ-PE-1 RATIFIED; SD-028 Business Truth CONFIRMED; §7.3 case internal |
| 4 | **Q-06** GQ-PE-6 | C INDEPENDENT | GQ-PE-1 RATIFIED; MP-1 DECIDED |
| 5 | **Q-07** GQ-PE-7 | C INDEPENDENT | G-DEC-1..5 and ADR-047 all RATIFIED |
| 6 | **Q-09** Cap / overpayment | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| 7 | **Q-10** Sub-threshold contribution treatment | C INDEPENDENT | Depends only on RATIFIED items (GQ-PE-1, PC-DEC-3) |
| 8 | **Q-11** Remainder **ownership** semantics | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| 9 | **Q-17** Debt-based attendance authorization (AD-3) | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| 10 | **Q-19** Usability policy (composite) | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| 11 | **A-01** SP-DEC-2 | C INDEPENDENT | Substantively determined by ratified Family 1 |
| 12 | **A-04** GQ-PE-9 | C INDEPENDENT | Source states "Dependencies: None" |
| 13 | **A-05** GQ-PE-10 | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| 14 | **A-11** Residual SP-DEC-1 scope | C INDEPENDENT | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |

**Total independent: 14.**

The sources do **not** establish an order **among** these 14. Their relative order is a Project Owner scheduling choice, not a governance dependency.

---

## 9. Downstream Questions

### 9.1 Downstream Governance-Adjacent Item

| Item | Classification | Basis |
|---|---|---|
| **Q-11** Monetary Remainder **storage** | D DOWNSTREAM | Integration Contract §16 rows 18–23 assign technical realisation to `DOWNSTREAM — Technical Design`; C-12 records ownership as pending governance while leaving storage unaddressed |

### 9.2 Assignment Rationale

Storage is not a semantic entitlement question. It is a realisation question. The semantic question — whether a monetary remainder counts as an entitlement unit — is already closed by the mandatory separation **C-12 ≠ C-5** (`PC-DEC-3`, ratified). What remains downstream is *where the residue is held*, which no source at this layer governs.

### 9.3 Integration Contract §16 Items Recorded as DOWNSTREAM

The following six items are recorded in the Integration Contract source as `DOWNSTREAM — Technical Design`. They are catalogued, not classified as governance questions, and this document makes no determination about them.

| §16 Row | Item | Source status |
|---|---|---|
| 18 | Technical propagation mechanism | NOT DECIDED — DOWNSTREAM |
| 19 | Consistency model (technical) | NOT DECIDED — DOWNSTREAM |
| 20 | Retry/failure mechanism | NOT DECIDED — DOWNSTREAM |
| 21 | Idempotency implementation | NOT DECIDED — DOWNSTREAM |
| 22 | Database schema / aggregate structure | NOT DECIDED — DOWNSTREAM |
| 23 | API / event / command design | NOT DECIDED — DOWNSTREAM |

**Downstream total: 1 governance-adjacent item (Q-11 storage) + 6 Integration Contract rows.**

---

## 10. Proposed Governance Sequence

### 10.1 Status of This Section

> **This is a PROPOSED sequence only. It is NOT a decision. It is NOT a schedule. It does NOT bind the Project Owner.**

The staging below is derived **only** from the dependency edges established in Sections 6 and 7. Where the evidence does not force an order, this document says so rather than manufacturing one.

### 10.2 The Central Finding

**The evidence does not support a single ordered pipeline for the remaining governance surface.**

The corpus explicitly declares:

- mutual independence among the SD-026-D deferred sub-cases (Section 6.3, Critical Question M);
- that the majority of the GQ-PE questions already have all declared prerequisites satisfied;
- exactly **one** unambiguously attributable hard blocker (GD-1 → outstanding / SD-027).

Therefore the proposed sequence is **stage-based, not chain-based**. Within a stage, the evidence establishes no order.

### 10.3 Proposed Stages

---

**STAGE 0 — Baseline (already resolved; not proposed work)**

GQ-PE-2 · GQ-PE-1 · ADR-046 · ADR-047 (A1/B1/C1/D1) · Decision 0 (PATH B) · G-DEC-1..5 · PC-DEC-1..4 · PP-DEC-1..3 · SD-026-D-1..4 · MP-1.

*Nothing in Stage 0 is reopened by this document.*

---

**STAGE 1 — Decidable now; no unmet prerequisite; no established order among them**

| Question | Classification |
|---|---|
| Q-06 GQ-PE-6 | C INDEPENDENT |
| Q-03 GQ-PE-3 | C INDEPENDENT |
| Q-05 GQ-PE-5 | C INDEPENDENT |
| Q-04 GQ-PE-4 | C INDEPENDENT |
| Q-07 GQ-PE-7 | C INDEPENDENT |
| Q-10 Sub-threshold contribution treatment | C INDEPENDENT |
| Q-09 Cap / overpayment | C INDEPENDENT |
| Q-17 Debt-based attendance authorization (AD-3) | C INDEPENDENT |
| A-01 SP-DEC-2 | C INDEPENDENT |
| A-04 GQ-PE-9 | C INDEPENDENT |

**Ordering caveat.** The evidence establishes **no** precedence inside Stage 1. Any ordering shown in a reader's mental model would be an invention.

**Soft-edge caveat.** If Q-06 is decided early in Stage 1, Q-08 becomes better specified (SOFT-1). The sources do not require this.

---

**STAGE 2 — Requires a prerequisite to be resolved or ratified first**

| Question | Prerequisite | Type | Note |
|---|---|---|---|
| **Q-08** GQ-PE-8 (Entitlement Balance) | SD-022, SD-031, SD-033 formal ratification | HARD (HARD-1) | Also SOFT-linked to Q-06 |
| **Q-18** Financial consequence of attendance on debt (AD-4 / SD-027) | **GD-1 (billing cadence)** | HARD (HARD-2) | The only unambiguously attributable hard blocker in the map |

**Stage 2 note on GD-1.** Per Section 6.3, the Business Truth Register also states that GD-1 "Blocks outstanding, entitlement, carry-over". That broader reach is declared but **not decomposed** by the sources, and this document does not decompose it. Only the outstanding/SD-027 edge (HARD-2) is unambiguously attributable on the evidence.

---

**STAGE 3 — Independent deferred tracks; may be decided at any time; no ordering**

These carry ratified deferral instruments. They can be lifted individually and in any order.

| Question | Deferral instrument |
|---|---|
| Q-12 Refund / reversal | SD-026-D Decision Record:352–359 |
| Q-13 Discount | SD-026-D Decision Record:352–359 |
| Q-14 Multi-period allocation | SD-026-D Decision Record:352–359 |
| Q-15 Prepayment allocation | Integration Contract §16 row 17 |
| Q-16 Bonus / trial / manual adjustment | SD-026-D Decision Record:352–359 |
| Q-01 SP-DEC-6 | SP-DEC-1 Preparation §8.2 |
| Q-02 SP-DEC-7 | SP-DEC-1 Preparation §8.2 |
| A-02 SP-DEC-3 residual | SP-DEC-1 Preparation §8.2 |
| A-03 SP-DEC-4 residual | SP-DEC-1 Preparation §8.2 |
| A-07 SD-017 | Integration Contract §16 row 12 |
| A-08 SD-034 | Integration Contract §16 row 14 |
| A-09 Billing Account (SD-038) | Integration Contract §16 row 16 |
| A-10 Payment Allocation (SD-040) | Integration Contract §16 row 17 |

---

**STAGE 4 — Composite / aggregate items**

| Item | Character |
|---|---|
| **Q-19** Usability policy (general) | Composite. Constituents are Q-04 and Q-05 Dimension A. No source requires the aggregate to be decided before or after its constituents. |
| **Q-20** §16 #3 Dimension 3 | Container. It dissolves as its constituent questions are decided. It is not a decision in its own right. |
| **Q-11** Remainder **ownership** semantics | Independently governable (Critical Question F). Grouped here only because it is a boundary-setting question rather than an entitlement-semantics question. |

---

**STAGE 5 — Not governance; Technical Design boundary**

| Item | Status |
|---|---|
| Q-11 Remainder **storage** | DOWNSTREAM |
| Integration Contract §16 rows 18–23 | DOWNSTREAM |

**Stage 5 is recorded for completeness only.** This document does not authorize Technical Design, and no Stage 5 item is authorized by it.

### 10.4 Where the Evidence Deviates from a Convenient Staging

Recorded explicitly, as required:

1. **GQ-PE-8 does not precede GQ-PE-6.** A natural-looking ordering would place Entitlement Balance before the update/new question. The citation runs the other way (SOFT-1). See Critical Question D.
2. **GQ-PE-5 is not downstream of a general Usability policy.** GQ-PE-5 is a *constituent* of usability policy. See Critical Question G.
3. **AD-3 and AD-4 are not ordered against each other.** AD-4 is blocked by GD-1; AD-3 is not. See Critical Question I.
4. **Cap/overpayment, sub-threshold, and remainder are not a chain.** Each has no established edge to the others. See Critical Questions E, J, K.
5. **SP-DEC-6 and SP-DEC-7 are not prerequisites for anything.** They are non-blocking deferred items sitting at the end of the surface, not near the front. See Critical Questions A and B.
6. **GQ-PE-7 is not a prerequisite.** It is configuration realization. See Critical Question N.
7. **GD-1 does not block the already-taken entitlement-semantics decisions.** GQ-PE-1 and GQ-PE-2 were decided with GD-1 unresolved, and no source states otherwise.

### 10.5 What This Sequence Does Not Do

It does not:

- select which question to decide first
- rank the questions by importance
- authorize any decision package
- convert any Stage into an obligation
- ratify anything

---

## 11. Questions That Should NOT Be Treated as Blockers

The following must **not** be treated as blockers of other entitlement governance work. The basis is stated for each.

### 11.1 Non-Blocking by Ratified No-Dependency Statement

| Question | Basis |
|---|---|
| Q-12 Refund / reversal | `I-004_DECISION_0_BOARD_DECISION.md:93` — ratified statement that SD-026-D sub-cases do not resolve one another |
| Q-13 Discount | Same |
| Q-14 Multi-period allocation | Same |
| Q-16 Bonus / trial / manual adjustment | Same |
| Q-15 Prepayment allocation | Same, plus Integration Contract §16 row 17 `DEFER — preserved as-is` |

### 11.2 Non-Blocking by Declared Deferment

| Question | Basis |
|---|---|
| A-07 SD-017 | §16 row 12 `DEFER — separate governance gate` |
| A-08 SD-034 | §16 row 14 `DEFER — separate governance track` |
| A-09 Billing Account (SD-038) | §16 row 16 `DEFER — preserved as-is` |
| A-10 Payment Allocation (SD-040) | §16 row 17 `DEFER — preserved as-is` |
| A-03 SP-DEC-4 residual | SP-DEC-1 Preparation §8.2 — residual, not a prerequisite |

### 11.3 Non-Blocking by Explicit Dependency Statement

| Question | Basis |
|---|---|
| Q-01 SP-DEC-6 | Declared dependency set is SP-DEC-1 alone; no source names it as a prerequisite |
| Q-02 SP-DEC-7 | Same |
| Q-07 GQ-PE-7 | All declared dependencies RATIFIED; configuration realization |
| A-04 GQ-PE-9 | Source states "Dependencies: None" |

### 11.4 Non-Blocking — No Dependency Established

| Question | Basis |
|---|---|
| Q-09 Cap / overpayment | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| Q-10 Sub-threshold contribution treatment | Depends only on RATIFIED items |
| Q-11 Remainder ownership | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| Q-17 Debt-based attendance authorization (AD-3) | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| Q-19 Usability policy | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| Q-20 §16 #3 Dimension 3 | Container, not a decision |
| A-05 GQ-PE-10 | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |
| A-11 Residual SP-DEC-1 scope | NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE |

### 11.5 Non-Blocking by Scope — Affirmative Findings

| Item | Finding |
|---|---|
| **GD-1 (billing cadence)** | GD-1 **is** a hard blocker — but only of the **outstanding / SD-027 / AD-4** dimension (HARD-2). It is **not** established as a blocker of the entitlement-semantics decisions already taken on 2026-10-03, and no source states that it was. The register's broader "entitlement, carry-over" reach is declared but undecomposed. |
| **A-12 Gate 1 status conflict** | **NOT A DEPENDENCY.** A provenance item (P-13). It blocks nothing. |
| **P-9 / P-10 / P-11 / P-12** | Provenance inconsistencies. They affect how a dependency claim must be *read*; none of them is a blocker. |

### 11.6 Summary

**Twenty-four (24) items must not be treated as blockers** of other entitlement governance work. Only **one** item — GD-1, and only in its outstanding/SD-027 dimension — is an affirmatively established blocker in this map.

---

## 12. Preservation Verification

The following checks were performed. Results as recorded.

| # | Check | Result |
|---|---|---|
| 1 | No new governance decision was made | ✅ CONFIRMED — Status is PRE-DECISION; §10 is explicitly a proposal, not a decision |
| 2 | No open question was ratified | ✅ CONFIRMED — every mapped question retains its OPEN status; no status was changed |
| 3 | GQ-PE-1 was not reopened | ✅ CONFIRMED — recorded only as a satisfied prerequisite in §2.4 and §6.4 |
| 4 | GQ-PE-2 was not reopened | ✅ CONFIRMED — recorded only as a satisfied prerequisite in §2.3 and §6.4 |
| 5 | ADR-046 was not modified | ✅ CONFIRMED — read-only; cited only |
| 6 | ADR-047 was not modified | ✅ CONFIRMED — read-only; cited only; D1 deferment vehicle preserved |
| 7 | The Integration Contract source was not modified | ✅ CONFIRMED — read-only; §16 row statuses quoted as-is, including row 3 `OPEN / NOT DECIDED` |
| 8 | No Technical Design was authorized | ✅ CONFIRMED — §13; Stage 5 recorded as NOT authorized |
| 9 | No implementation was authorized | ✅ CONFIRMED — §13 |
| 10 | No source code, schema, migration, API, UI, or test was modified | ✅ CONFIRMED — documentation-only artifact; no non-governance path touched |
| 11 | Contradictory historical wording was classified, not silently reconciled | ✅ CONFIRMED — P-9, P-10, P-11, P-12 recorded in §2.7 and carried through Critical Questions A, B, H, L |
| 12 | The `BOARD-READY / PENDING ARCHITECTURE BOARD APPROVAL` status was not silently upgraded | ✅ CONFIRMED — not upgraded anywhere in this document |
| 13 | Confidence was not assigned by inference | ✅ CONFIRMED — "NOT ESTABLISHED" used wherever the sources are silent |
| 14 | No dependency was invented to produce a neat sequence | ✅ CONFIRMED — §5.3 A–N and §10.4 record the deviations rather than smoothing them |

**Additional preservation statements:**

- The ratified Family 1 predicate (§2.3) and the ratified GQ-PE-1 rule (§2.4) are reproduced as-preserved, without extension.
- The MAS 1750 DA ↔ 8 lessons example is treated throughout as **MAS-specific, not a universal EduNova value**.
- The mandatory separations in §2.5 are treated as binding inputs, not as questions.
- No ownership rule was created. C-12's "pending ownership governance" is preserved verbatim as pending.
- No minimum-payment threshold was introduced. PC-DEC-4 = D (NO MINIMUM PAYMENT THRESHOLD) is preserved.
- The prohibitions catalogued in the source corpus (for instance, treating a computed payment amount as automatically establishing entitlement or a session count, or collapsing Sufficiency into Usability) are **described here and nowhere asserted**.

---

## 13. Implementation Boundary

**IMPLEMENTATION IS NOT AUTHORIZED.**

This document does not authorize, and must not be construed as authorizing:

- **Technical Design** of any kind
- any **source code** change
- any **schema** or **database** change
- any **migration**
- any **API** change or endpoint
- any **UI** change
- any **test** change
- creation of any **aggregate**, **entity**, or **service**
- any change to the entitlement-creation machinery

It further does not authorize:

- creation of a decision package for any question
- ratification of any business-truth item
- resolution of any provenance inconsistency recorded in §2.7
- the representational corrections previously identified as AI-1, AI-2, and AI-3 in `I-004_INTEGRATION_CONTRACT_SECTION_16_3_ALIGNMENT.md` §3.5

Authorizing any of the above requires a separate, explicit Project Owner decision. Nothing in this document constitutes one.

**Sequence is not authorization.** A question's appearance in Stage 1 of §10.3 means only that no source-established prerequisite stands in front of it. It does not mean the question is ready to decide, that a decision package exists, or that work on it is permitted.

---

## 14. Conclusion

### 14.1 Summary of Findings

**32 items were mapped** — 20 named questions (Q-01 … Q-20) and 12 additional OPEN items identified during the mapping (A-01 … A-12).

| Classification | Count | Items |
|---|---|---|
| **A BLOCKING** | 1 | A-06 GD-1 (billing cadence) |
| **B DEPENDENT** | 2 | Q-08 GQ-PE-8; Q-18 AD-4 / SD-027 |
| **C INDEPENDENT** | 14 | Q-03, Q-04, Q-05, Q-06, Q-07, Q-09, Q-10, Q-11 (ownership), Q-17, Q-19, A-01, A-04, A-05, A-11 |
| **D DOWNSTREAM** | 1 | Q-11 (storage aspect) — plus the 6 Integration Contract §16 rows 18–23 |
| **E NON-BLOCKING-DEFERRED** | 13 | Q-01, Q-02, Q-12, Q-13, Q-14, Q-15, Q-16, A-02, A-03, A-07, A-08, A-09, A-10 |
| Container (not a decision) | 1 | Q-20 §16 #3 Dimension 3 |
| Not a dependency (provenance) | 1 | A-12 Gate 1 status conflict |

**Dependency edges established:**

- **Hard: 2** — HARD-1 (GQ-PE-8 → SD-022 / SD-031 / SD-033) and HARD-2 (AD-4 → GD-1).
- **Hard, declared but with undecomposed scope: 1** — HARD-3 (GD-1 "blocks outstanding, entitlement, carry-over").
- **Soft: 1** — SOFT-1 (GQ-PE-8 references GQ-PE-6).
- **Satisfied hard dependencies: 11** — listed in §6.4; not blockers.

### 14.2 The Honest Headline

**The remaining I-004 entitlement governance surface is not a chain.** On the evidence:

- fourteen questions are independently decidable now, with no order established among them;
- thirteen are already deferred by ratified instruments, with no dependency on anything OPEN;
- exactly **one** question has an unambiguously attributable hard blocker — the financial-outstanding dimension, blocked by GD-1 (billing cadence);
- one further question (GQ-PE-8) is dependent on three business-truth items whose formal governance is recorded as `RATIFICATION NEEDED`.

Any sequence presented as a single mandatory pipeline would be an artifact of presentation, not a finding of the sources. Section 10.4 records the seven specific places where the evidence deviates from a convenient staging.

### 14.3 The Limit of This Analysis

Two limits are recorded so they are not mistaken for completeness:

1. **The scope of HARD-3 is not decomposed.** The Business Truth Register states that GD-1 blocks "outstanding, entitlement, carry-over". Only the outstanding dimension is attributable with confidence. The remainder is declared but undecomposed, and this document does not decompose it.
2. **Four provenance inconsistencies remain unresolved by design.** P-9, P-10, P-11, and P-12 were classified, not reconciled. Any of them could alter how a future dependency claim should be read. Resolving them would require Project Owner action, which this document does not take.

Where the sources do not establish a dependency, this document has said so explicitly, and has written **NO EXPLICIT DEPENDENCY ESTABLISHED IN CURRENT GOVERNANCE** rather than inventing an edge to complete a sequence.

### 14.4 Standing

This artifact is a **governance analysis**. It is **PRE-DECISION**. It makes no decision, ratifies nothing, reopens nothing, and authorizes nothing.

It is submitted to the Project Owner — Operative Architecture Authority — for consideration.

---

**END OF DOCUMENT**

**Revision:** 1.0
**Status:** GOVERNANCE ANALYSIS — PRE-DECISION / NO NEW DECISIONS / IMPLEMENTATION NOT AUTHORIZED
**Decisions made by this document:** NONE
**Implementation authorized by this document:** NONE
