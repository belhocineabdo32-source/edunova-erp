# GQ-PE-2 Decision Record — Sufficiency Predicate

**Document Type:** Governance Decision Record
**Decision ID:** GQ-PE-2
**Decision:** FAMILY 1 — INDEPENDENT MONETARY THRESHOLD
**Scope:** GQ-PE-2 — The independently governed qualification condition under which a financial contribution is sufficient for entitlement creation
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Status:** RATIFIED / DECIDED BY PROJECT OWNER
**Decision Date:** 2026-10-03
**Implementation Authorization:** NOT AUTHORIZED — This decision does NOT authorize implementation
**Source:** `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Revision 1.3)
**Created:** 2026-10-03
**Revision:** 1.0

**This document is a governance decision record.** It records a decision explicitly made by the Project Owner. It does not implement anything. It does not modify source code, tests, migrations, or existing governance decisions. It does not authorize implementation.

---

## 1. Decision Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Decision Record |
| Decision ID | GQ-PE-2 |
| Decision | FAMILY 1 — INDEPENDENT MONETARY THRESHOLD |
| Scope | GQ-PE-2 — Sufficiency Predicate |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Decision date | 2026-10-03 |
| Status | RATIFIED / DECIDED BY PROJECT OWNER |
| Implementation authorization | NOT AUTHORIZED |
| Source document | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Revision 1.3) |
| Decision provenance | Project Owner explicit selection of GQ-PE-2 = Family 1 |
| Related decisions | SD-026-D-1..D-4, MP-1; PC-DEC-1..4; PP-DEC-1..3; G-DEC-1..5; Decision 0 = PATH B |
| Related open question | GQ-PE-1 — NOT DECIDED (see §13, §14) |
| Files modified by this document | None |

### Revision history

| Rev | Date | Change | Author |
|-----|------|--------|--------|
| 1.0 | 2026-10-03 | Original decision record — records Project Owner selection of GQ-PE-2 = Family 1 (Independent Monetary Threshold) | Governance Decision Record Agent |

---

## 2. Decision Statement

**The Project Owner has decided:**

> **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD**

The independently governed qualification condition that makes a financial contribution sufficient for the Entitlement Creation path is an **independent monetary threshold**:

- The threshold is the **Unit Value**.
- Unit Value is **derived** as `Financial Basis Amount / Unit Quantity`.
- Unit Value is derived from existing governed Group configuration under **G-DEC-2 / G-DEC-4**.
- No new configuration concept, G-DEC extension, or additional governance cycle is introduced by this decision.

**Decision status:** RATIFIED / DECIDED BY PROJECT OWNER.

**Decision does NOT authorize implementation.** See §15.

---

## 3. Adopted Predicate

**Formal predicate — adopted:**

```
Financial Contribution >= Unit Value
    AND no disqualifying fact (CANCELLED)
        → SUFFICIENT
```

**Terminology used in the predicate:**

| Term | Meaning |
|------|---------|
| Financial Contribution | Governed financial fact supplied by Finance |
| Unit Value | Derived threshold = Financial Basis Amount / Unit Quantity |
| Disqualifying fact | CANCELLED — a Finance monetary truth that disqualifies the contribution |
| SUFFICIENT | The result of the Enrollment-governed Sufficiency Predicate |

**Semantic notes:**

- The predicate is evaluated by **Enrollment**.
- The predicate is a **monetary comparison**, not a quantity computation.
- The predicate does **not** reference the Calculation result.
- The predicate is applied to the **Financial Contribution**, evaluated against the **applicable Financial Basis**.

---

## 4. Unit Value Derivation

```
Unit Value = Financial Basis Amount / Unit Quantity
```

| Component | Source | Governance | Owner |
|-----------|--------|------------|-------|
| Financial Basis Amount | Group configuration | G-DEC-4 | Group |
| Unit Quantity | Group configuration | G-DEC-2, G-DEC-4 | Group |
| Unit Type | Group configuration | G-DEC-1, G-DEC-4 | Group |
| Unit Value | **Derived**: Amount / Quantity | Derived from existing G-DEC fields | Enrollment (evaluated) |

**Properties of the derivation:**

1. **Deterministic** — given Amount and Unit Quantity, Unit Value is uniquely determined.
2. **Governed by existing configuration** — no new governance concept required.
3. **Semantically independent of Calculation** — the threshold is a monetary comparison, not a calculation output.
4. **Version-aware** — the applicable Financial Basis version determines the Unit Value used for evaluation. The mechanism by which the applicable version is identified remains a **Technical Design concern**.

### 4.1 MAS-specific illustrative example (NOT universal)

For the MAS-specific illustrative example:

```
Financial Basis Amount = 1750 DA
Unit Quantity          = 8 lessons
Unit Value             = 1750 / 8 = 218.75 DA
```

**The 1750 DA / 8 lesson values are MAS-specific examples. They are NOT universal EduNova values.**

See GQ-PE-7 (NOT DECIDED) — how this example becomes governed Group configuration remains an open governance question.

---

## 5. Semantic Meaning

The adopted Sufficiency Predicate means:

| # | Statement |
|---|-----------|
| 1 | Sufficiency is evaluated by **Enrollment**. |
| 2 | Financial Contribution is supplied as a **governed financial fact**. |
| 3 | The contribution is evaluated against the **applicable Financial Basis**. |
| 4 | The **applicable Financial Basis version** determines Unit Value. |
| 5 | **CANCELLED** is a disqualifying financial fact. |
| 6 | Calculation remains **independent** from Sufficiency. |
| 7 | Calculation result **MUST NOT** establish Sufficiency. |
| 8 | Sufficiency **MUST NOT** alter the mathematical Calculation result. |
| 9 | Entitlement Creation remains **subject to applicable Enrollment policy**. |
| 10 | Usability remains a **separate downstream concept**. |

**Concept separations preserved:**

```
Calculation           ≠  Sufficiency
Sufficiency           ≠  Entitlement Creation
Entitlement Creation  ≠  Usability
```

These concepts **MUST NOT** be collapsed.

Conceptual sequence where the distinctions hold:

```
Financial Contribution
        │
        ├────────► Calculation
        │
        └────────► Sufficiency
                     │
                     ▼
              Entitlement Creation
                     │
                     ▼
                  Usability
```

### 5.1 Illustrative outcomes (MAS example only)

| Contribution | Sufficiency | Calculation |
|-------------|-------------|-------------|
| 218.75 DA | TRUE | 1 unit |
| 500 DA | TRUE | 2 units + 62.50 DA remainder |
| 1000 DA | TRUE | 4 units + 125 DA remainder |
| 1750 DA | TRUE | 8 units |
| 100 DA | FALSE | Calculation may independently produce 0 units; 100 DA remains a financial contribution; **treatment of sub-threshold contribution remains open** |

These outcomes illustrate the adopted predicate. They do **not** constitute implementation authorization, and the 100 DA case does **not** decide sub-threshold treatment.

---

## 6. Ownership Boundaries

| Boundary | Owner | Basis |
|----------|-------|-------|
| Monetary truth; contribution; outstanding | **Finance** | ADR-035 |
| Allocation of contribution to Financial Basis | **Finance** | SD-026-D-3 |
| Disqualifying fact (CANCELLED) | **Finance** | SD-026-D-4 |
| Sufficiency Predicate | **Enrollment** | PP-DEC-2; this decision |
| Calculation | **Enrollment** | PC-DEC-1 |
| LessonEntitlement | **Enrollment** | ADR-046 |
| Pricing configuration (Amount, Unit Type, Unit Quantity) | **Group** | G-DEC-1, G-DEC-2, G-DEC-4 |

**Ownership preserved:** Finance supplies facts; Enrollment applies the predicate. Finance does **NOT** own sufficiency semantics. Enrollment does **NOT** own monetary truth.

---

## 7. Relationship to Calculation

| Property | Status |
|----------|--------|
| Calculation may be evaluated independently of Sufficiency | PRESERVED |
| Sufficiency may evaluate the same governed financial contribution independently of Calculation output | PRESERVED |
| Calculation result MUST NOT establish Sufficiency | PRESERVED |
| Sufficiency MUST NOT alter the mathematical Calculation result | PRESERVED |
| Calculation operates on the monetary input, producing a quantity output | PRESERVED |

**Calculation remains independent from Sufficiency.** The adopted predicate is a monetary comparison; Calculation is a quantity computation. Neither establishes the other's result.

When proportional calculation is institutionally enabled (PC-DEC-1), Calculation operates as `floor(Financial Contribution / Unit Value)` → N complete units + Calculated Monetary Remainder (PC-DEC-3).

The state "Calculation > 0 while Sufficiency = FALSE" remains **reachable** and is **not** resolved by this decision — see SP-DEC-6 (§14).

---

## 8. Relationship to Entitlement Creation

| Property | Status |
|----------|--------|
| Entitlement Creation remains subject to applicable Enrollment policy | PRESERVED |
| Entitlement Creation is distinct from Sufficiency | PRESERVED |
| Calculation output does not by itself create entitlement | PRESERVED |
| Calculation output does not by itself establish sufficiency or usability | PRESERVED (SD-026-D-2) |

**Entitlement Creation is not established by Calculation output.** It remains governed by the Sufficiency result together with the applicable Enrollment entitlement-creation policy.

This decision adopts the Sufficiency Predicate. It does **not** itself create entitlements and does **not** determine how many units are created.

---

## 9. Relationship to Usability

| Property | Status |
|----------|--------|
| Usability remains a separate downstream concept | PRESERVED |
| Family 1 does not establish Usability | PRESERVED |
| Family 1 does not govern lesson consumption | PRESERVED |
| Sufficiency ≠ Usability | PRESERVED |

**This decision does not decide Usability policy.** No direct `Sufficiency → Usability` rule is established. The conceptual sequence is:

```
Sufficiency → Entitlement Creation → Usability
```

Whether created entitlements may be consumed remains a separate downstream determination (see GQ-PE-4, GQ-PE-5, and item 17 in §14).

---

## 10. Relationship to SD-026-D

The adopted predicate is consistent with, and does not modify, the SD-026-D decisions:

| Decision | Recorded value | Relationship to GQ-PE-2 |
|----------|---------------|-------------------------|
| SD-026-D-1 | C — ACCUMULATED CONTRIBUTION | The predicate evaluates the **accumulated** financial contribution (with MP-1). Unchanged. |
| SD-026-D-2 | D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION | The adopted predicate operates independently of Calculation, exactly as D-2 requires. Unchanged. |
| SD-026-D-3 | D — ALLOCATION-DRIVEN | Finance allocation determines the relevant contribution allocated to the relevant Financial Basis. Unchanged. |
| SD-026-D-4 | B — DISQUALIFYING CONDITION ONLY | CANCELLED is the disqualifying fact reflected in the adopted predicate. Unchanged. |
| MP-1 | B — CUMULATIVE CONTRIBUTION | The predicate's input is the cumulative/accumulated contribution. Unchanged. |

**Decision 0 = PATH B** (SD-026-D governance precedes Sufficiency Predicate governance) — **unchanged**. This decision is the Sufficiency Predicate governance step that PATH B anticipated; it does not alter Decision 0.

---

## 11. Relationship to Integration Contract §5.2.4

**§5.2.4 exact language (preserved, unmodified):**

> "These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition. The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone."

**§5.2.4 Board Decision language (preserved, unmodified):**

> "This financial fact is a necessary input, not an automatic trigger."

| §5.2.4 Requirement | Compliance |
|--------------------|-----------|
| Financial facts supplied by Finance | Family 1 evaluates a Finance-supplied financial fact |
| Facts do not themselves define sufficiency | The financial fact does not define sufficiency — the adopted Enrollment-governed predicate does |
| Sufficiency not inferred from payment existence alone | Payment existence is not the predicate |
| Sufficiency not inferred from invoice state alone | Invoice state is not referenced |
| Sufficiency not inferred from payment amount alone | The raw payment amount alone is **not** the Enrollment-governed qualification predicate |
| Necessary input, not automatic trigger | The contribution is an input to the predicate, not an automatic trigger for entitlement |
| Exact sufficiency condition subject to separate governance | **Satisfied by this decision** — the exact condition is now governed (GQ-PE-2 = Family 1) |

**Integration Contract §5.2.4 is unchanged by this decision.** This decision supplies the separately-governed sufficiency condition that §5.2.4 anticipated.

---

## 12. Resolution of Integration Contract §16 #3

| Field | Value |
|-------|-------|
| Item | §16 #3 — "Exact sufficiency condition for standard paid entitlement creation" |
| Previous status | OPEN / NOT DECIDED |
| New status | **RESOLVED BY GQ-PE-2** |
| Resolution basis | Project Owner explicit selection of GQ-PE-2 = Family 1 — Independent Monetary Threshold |
| Resolution date | 2026-10-03 |

**Scope of the resolution — important:** §16 #3 is resolved **specifically** by GQ-PE-2, and only with respect to the exact sufficiency condition for standard paid entitlement creation.

**GQ-PE-1 remains NOT DECIDED.** GQ-PE-1 separately determines whether the business permits a qualifying partial financial contribution to create entitlement at all. Therefore:

- This decision does **NOT** close all standard paid entitlement creation governance.
- Standard paid entitlement creation governance remains incomplete until GQ-PE-1 is decided.
- No inference may be drawn from the adoption of Family 1 to the resolution of GQ-PE-1.

---

## 13. Explicit Non-Decisions

**This decision does NOT decide any of the following.** Each remains OPEN / NOT DECIDED:

| # | Question | Status |
|---|----------|--------|
| 1 | **GQ-PE-1** — Whether partial contribution should create entitlement at all | NOT DECIDED |
| 2 | **SP-DEC-6** — Calculation > 0 while Sufficiency = FALSE | NOT DECIDED |
| 3 | **SP-DEC-7** — Sufficiency = TRUE while Calculation = 0 | NOT DECIDED |
| 4 | **GQ-PE-3** — Whether partial and full-basis sufficiency are the same or different governance condition | NOT DECIDED |
| 5 | **GQ-PE-4** — Whether monetary remainder affects usability | NOT DECIDED |
| 6 | **GQ-PE-5** — Outstanding vs entitlement usability vs attendance authorization | NOT DECIDED |
| 7 | **GQ-PE-6** — Update vs new entitlement creation after subsequent payment | NOT DECIDED |
| 8 | **GQ-PE-7** — How the MAS 1750 ↔ 8 example becomes governed Group configuration | NOT DECIDED |
| 9 | **GQ-PE-8** — Impact on Entitlement Balance | NOT DECIDED |
| 10 | **Cap / overpayment behavior** | NOT DECIDED / UNGOVERNED |
| 11 | **Sub-threshold financial contribution treatment** | NOT DECIDED |
| 12 | **Remainder storage / ownership** | NOT DECIDED |
| 13 | **Refund / reversal behavior** | NOT DECIDED |
| 14 | **Discount behavior** | NOT DECIDED |
| 15 | **Multi-period allocation** | NOT DECIDED |
| 16 | **Debt-based attendance authorization** | NOT DECIDED |
| 17 | **Usability policy** | NOT DECIDED |

**No unrelated governance question was closed by this decision.**

---

## 14. Remaining Governance Questions

The following questions remain open. Family 1's adoption does not resolve them; several of them are now more precisely framed because the Sufficiency Predicate is governed.

| Question | Description | Dependency |
|----------|-------------|-----------|
| GQ-PE-1 | Does the business permit a qualifying partial contribution to create entitlement? | None — foundational |
| SP-DEC-6 | What is the governed treatment when Calculation > 0 and Sufficiency = FALSE? | GQ-PE-1 |
| SP-DEC-7 | What is the governed treatment when Sufficiency = TRUE and Calculation = 0 (e.g. PC-DEC-1 disabled)? | GQ-PE-1 |
| GQ-PE-3 | Is the sufficiency condition for partial the same as, or different from, full-basis? | GQ-PE-1 |
| GQ-PE-4 | Does the Calculated Monetary Remainder affect usability? | GQ-PE-1 |
| GQ-PE-5 | Outstanding vs entitlement usability vs attendance authorization? | GQ-PE-1 |
| GQ-PE-6 | Entitlement update vs new creation on subsequent payment? | GQ-PE-1 |
| GQ-PE-7 | How does the MAS 1750 ↔ 8 example become governed Group configuration? | G-DEC-1..5 |
| GQ-PE-8 | Impact on Entitlement Balance? | GQ-PE-1 |
| Cap / overpayment | Treatment of contribution exceeding full basis | None |
| Sub-threshold contribution | Treatment of a contribution below Unit Value | None |
| Remainder storage / ownership | Where and how Calculated Monetary Remainder is held | None |
| Refund / reversal | Behaviour on refund or reversal | None |
| Discount | Behaviour on discounts | None |
| Multi-period allocation | Allocation across multiple periods | None |
| Debt-based attendance authorization | Whether outstanding debt authorizes/blocks attendance | None |
| Usability policy | Which entitlements may be consumed, and when | None |

**Note on GQ-PE-2 vs GQ-PE-1:** GQ-PE-2 defines **the Sufficiency Predicate**. GQ-PE-1 separately determines **whether the business permits partial contribution to create entitlement**. These are distinct decisions and must not be conflated.

---

## 15. Implementation Boundary

**IMPLEMENTATION AUTHORIZATION = NOT AUTHORIZED.**

This governance decision records a governance decision only. It does **NOT** authorize implementation.

**Not authorized by this decision:**

| Item | Status |
|------|--------|
| Source code modification | NOT AUTHORIZED |
| Schema modification | NOT AUTHORIZED |
| Database modification | NOT AUTHORIZED |
| Migration creation | NOT AUTHORIZED |
| API modification | NOT AUTHORIZED |
| UI modification | NOT AUTHORIZED |
| Test modification | NOT AUTHORIZED |
| LessonEntitlement implementation | NOT AUTHORIZED |
| Proportional calculation implementation | NOT AUTHORIZED |
| Sufficiency Predicate implementation | NOT AUTHORIZED |
| Remainder storage implementation | NOT AUTHORIZED |
| Attendance behaviour implementation | NOT AUTHORIZED |

**Governance approval does NOT imply implementation authorization.** A separate implementation authorization gate is required before any of the above may begin.

---

## 16. Preservation Verification

### 16.1 Governance decisions — verified unchanged

| Decision | Recorded value | Status |
|----------|---------------|--------|
| G-DEC-1 | C — Unit type configurable | UNCHANGED |
| G-DEC-2 | B — Unit quantity configurable | UNCHANGED |
| G-DEC-3 | A — Financial Basis cross-BC | UNCHANGED |
| G-DEC-4 | B — Group owns Amount + Unit Type + Unit Quantity | UNCHANGED |
| G-DEC-5 | A — Effective-dated + Versioned | UNCHANGED |
| PC-DEC-1 | C — Configurable per institution | UNCHANGED |
| PC-DEC-2 | B — Compatible with SD-026-C | UNCHANGED |
| PC-DEC-3 | FLOOR-WITH-MONETARY-REMAINDER | UNCHANGED |
| PC-DEC-4 | D — No minimum payment threshold | UNCHANGED |
| PP-DEC-1 | MODEL-C — Financial fact | UNCHANGED |
| PP-DEC-2 | C — Governed sufficiency predicate | UNCHANGED |
| PP-DEC-3 | C — Governed financial contribution fact | UNCHANGED |
| SD-026-D-1 | C — Accumulated Contribution | UNCHANGED |
| SD-026-D-2 | D — Contribution-First, Sufficiency-Independent Calculation | UNCHANGED |
| SD-026-D-3 | D — Allocation-Driven | UNCHANGED |
| SD-026-D-4 | B — Disqualifying Condition Only | UNCHANGED |
| MP-1 | B — Cumulative Contribution | UNCHANGED |
| Decision 0 | PATH B | UNCHANGED |
| ADR-046 | Enrollment owns LessonEntitlement | UNCHANGED |
| ADR-047 / SD-026-A/B/C | Mapping decisions | UNCHANGED |
| Integration Contract §5.2.4 | Approved language | UNCHANGED |

### 16.2 Files modified by this document

**NONE.** This document creates a new governance record. It does not modify any existing governance document, decision, source file, schema, API, UI, migration, or test.

### 16.3 Terminology compliance

This record uses: Financial Contribution · Financial Basis · Applicable Financial Basis Version · Unit Value · Sufficiency Predicate · Calculation · Calculated Entitlement Quantity · Entitlement Creation · Usability · Outstanding · Monetary Remainder.

This record does **not** use the following prohibited constructions:

| Prohibited construction | Why prohibited |
|-------------------------|----------------|
| An invoice-type aggregate presented as the current Finance aggregate | The current Finance aggregate terminology is as governed elsewhere; not asserted here |
| A financial-contract-type aggregate presented as the current Finance aggregate | Same |
| Any rule deriving entitlement automatically from raw payment amount | Contradicts Integration Contract §5.2.4 and SD-026-C |
| Any rule deriving session count automatically from raw payment amount | Contradicts SD-026-C |
| Any equation equating Sufficiency with Usability | Collapses distinct concepts |
| Any equation equating Sufficiency with Entitlement Creation | Collapses distinct concepts |
| Any equation equating Calculation with Sufficiency | Contradicts SD-026-D-2 |

The only occurrences of the word "invoice" in this record are inside the verbatim quotation of Integration Contract §5.2.4 and its compliance row, where "invoice state" appears as part of the approved language being preserved.

---

## 17. Decision History

| Rev | Date | Change | Author |
|-----|------|--------|--------|
| 1.0 | 2026-10-03 | Original decision record. Records Project Owner selection: GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD. Resolves Integration Contract §16 #3 by GQ-PE-2. GQ-PE-1 remains NOT DECIDED. Implementation NOT AUTHORIZED. | Governance Decision Record Agent |

### Decision provenance chain

| Step | Document | Outcome |
|------|----------|---------|
| 1 | `I-004_GQ_PE_1_2_DECISION_PREPARATION.md` | GQ-PE-1 and GQ-PE-2 framed; candidate condition families identified |
| 2 | `I-004_FAMILY_1_SEMANTIC_DECISION_CHECK.md` (Rev 1.0 → 1.3) | Family 1 classified **A — SEMANTICALLY COHERENT AND DECISION-READY** |
| 3 | Project Owner decision (2026-10-03) | **GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD** |
| 4 | This document | Decision formally recorded |

---

**END OF DECISION RECORD**

**Decision: GQ-PE-2 = FAMILY 1 — INDEPENDENT MONETARY THRESHOLD**
**Status: RATIFIED / DECIDED BY PROJECT OWNER**
**Integration Contract §16 #3: RESOLVED BY GQ-PE-2**
**GQ-PE-1: NOT DECIDED**
**Implementation Authorization: NOT AUTHORIZED**
**No existing governance decision was modified. No implementation was authorized.**
