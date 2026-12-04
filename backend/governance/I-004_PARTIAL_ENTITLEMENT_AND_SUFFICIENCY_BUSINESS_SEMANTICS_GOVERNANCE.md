# I-004 Partial Entitlement and Sufficiency — Business Semantics Governance

**Document Type:** Governance Business Semantics Proposal — Pre-Decision
**Scope:** Business semantic reconstruction for partial payment → entitlement, sufficiency, usability, and attendance-on-debt
**Status:** GOVERNANCE BUSINESS SEMANTICS PROPOSAL — PRE-DECISION
**Decision Authority:** N/A — This is a proposal, not a decision
**Implementation Authorization:** NOT AUTHORIZED
**Created:** 2026-09-21
**Revision:** 1.1
**Revision History:** 1.0 (2026-09-21): Original proposal. 1.1 (2026-09-21): Semantic cleanup — neutralized C-7 entitlement-creation presumption; decoupled GQ-PE-2 candidate from Calculation; clarified SD-028 boundary; distinguished entitlement-backed vs entitlement-absent attendance semantically; retained dual-threshold as hypothesis only; ensured 1000 DA → 4 lessons remains Project Owner Intent (not governed); no governance decisions changed.

**This document is a governance business semantics proposal.** It reconstructs the precise business meaning of 12 concepts that must be separated before the Sufficiency Predicate decision can be made. It does NOT select a model, ratify a decision, authorize implementation, or modify any existing governance artifact. Revision 1.1 performs semantic cleanup only — no governance decisions changed.

---

## 1. Purpose

The current Sufficiency Predicate governance process (I-004) has reached an impasse:

- **Model A (FULL-BASIS-SATISFIED)** is semantically coherent but may be too narrow — it always returns NOT SUFFICIENT for partial payment regardless of proportional calculation results.
- **Model B (ENTITLEMENT-CREATING-CONTRIBUTION)** is semantically conflicted — "contribution qualifies under entitlement policy" collapses Calculation into Sufficiency, violating SD-026-D-2 (RATIFIED).
- **Model C (HYBRID)** is not decision-ready — its configured case inherits Model B's conflict.

**The underlying problem is not the models — it is that the business semantics have not been formally reconstructed.** The Project Owner has clarified the business concept: 1750 DA ↔ 8 lessons, so 1000 DA → 4 complete lessons + 125 DA remainder. This creates a critical governance question:

> **Do the 4 complete units from 1000 DA partial payment become actual usable Lesson Entitlement, or do they exist only as a calculation result that cannot be realized until the full basis is satisfied?**

This question cannot be answered by any of the current models because the business semantics of each concept have not been formally separated. This proposal reconstructs those semantics.

**What this proposal does:**

- Reconstructs precise business definitions for 12 governance concepts
- Establishes mandatory semantic separation between concepts
- Investigates the Project Owner's clarified business concept (1750 DA ↔ 8 lessons)
- Formalizes partial payment → entitlement semantics as PROJECT OWNER INTENT
- Investigates attendance-on-debt semantics (SD-028)
- Creates a scenario matrix covering 15+ cases
- Reframes the sufficiency question to expose why current approaches are insufficient
- Produces governance questions GQ-PE-1 through GQ-PE-10
- Identifies the semantic gap that must be bridged before SP-DEC-1

**What this proposal does NOT do:**

- Select a Sufficiency Predicate model
- Decide SP-DEC-1 through SP-DEC-7
- Authorize implementation
- Modify any existing governance artifact
- Force behavior into existing Model A/B/C

---

## 2. Authoritative Source Inventory

| # | File | Status | Key Content for This Proposal |
|---|------|--------|-------------------------------|
| 1 | `STUDY_DUES_BUSINESS_TRUTH.md` | PROPOSED → PENDING BOARD RATIFICATION | SD-001..SD-043; 1750 DA = 8 lessons as [C] MAS-specific example; SD-012 (Payment Creates Entitlement); SD-028 (Outstanding Does Not Block Attendance) |
| 2 | `ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | RATIFIED | SD-026-A/B/C; "Payment amount does NOT derive session count"; 1750 DA = 8 lessons is a BUSINESS EXAMPLE |
| 3 | `ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | RATIFIED | Enrollment owns LessonEntitlement lifecycle; Finance owns monetary truth; SD-028 confirmed |
| 4 | `ADR-035-finance-domain-modernization.md` | FROZEN | Finance = Accounts Receivable; single-writer; Ledger = SSoT; Finance aggregate roots: BillingAccount, CashSession |
| 5 | `I-004_SD026-D_DECISION_RECORD.md` | DECIDED (Rev 1.1) | D-1: Accumulated Contribution; D-2: Contribution-First, Sufficiency-Independent Calculation; D-3: Allocation-Driven; D-4: Disqualifying Condition Only; MP-1: Cumulative Contribution |
| 6 | `I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md` | COMPLETED (Rev 1.0) | Model A = coherent; Model B = conflicted; Model C = not decision-ready; 4 new governance questions (GQ-1..GQ-4) |
| 7 | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | PROPOSAL (Rev 1.1) | Models A/B/C; Calculation ≠ Sufficiency ≠ Usability; SP-DEC-1..7 |
| 8 | `I-004_SP_DECISION_1_PREPARATION.md` | PRE-DECISION (Rev 1.1) | Option A (FULL-BASIS-SATISFIED); Option B (New Governance Track); Model B excluded; Model C not decision-ready |
| 9 | `I-004_DECISION_0.md` | DECIDED — PATH B | Governance sequencing; SD-026-D must be resolved first |
| 10 | `STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | BOARD-READY | §5.2.4: sufficiency remains subject to separate governance; §16 #3: OPEN / NOT DECIDED |
| 11 | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | PASS (Rev 1.1) | All PC-DEC and PP-DEC mutually consistent |
| 12 | `I-004_GDEC_RATIFICATION_DECISION.md` | RATIFIED | G-DEC-1..5; Financial Basis as cross-BC concept |
| 13 | `FINANCE-BUSINESS-TRUTH-RECONCILIATION-V1.1.md` | PROPOSED → PENDING BOARD RATIFICATION | Finance V1 is intentionally narrow AR slice; original MAS truth included Family/Billing Account model |
| 14 | `STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md` | BOARD-READY | 12 integration invariants; cross-boundary fact relationships |

---

## 3. Governance Invariants Preserved

The following invariants are fixed by existing governance decisions and must not be changed by this proposal:

| # | Invariant | Source | Status |
|---|-----------|--------|--------|
| INV-1 | Calculation ≠ Sufficiency ≠ Usability | SD-026-D-2, PP-DEC-2, Integration Contract §5.2.4 | RATIFIED |
| INV-2 | Finance owns monetary truth | ADR-035 | FROZEN |
| INV-3 | Enrollment owns LessonEntitlement lifecycle | ADR-046 | RATIFIED |
| INV-4 | Group provides pricing configuration | G-DEC-1..5 | RATIFIED |
| INV-5 | Payment amount does NOT derive session count | SD-026-C / ADR-047 | RATIFIED |
| INV-6 | Proportional calculation configurable per institution | PC-DEC-1 | RATIFIED |
| INV-7 | Floor with monetary remainder (no fractional units) | PC-DEC-3 | RATIFIED |
| INV-8 | No minimum payment threshold | PC-DEC-4 | RATIFIED |
| INV-9 | Accumulated contribution is financial fact | SD-026-D-1 | DECIDED |
| INV-10 | Calculation may occur independently of Sufficiency Predicate | SD-026-D-2 | RATIFIED |
| INV-11 | Finance allocation determines contribution to Financial Basis | SD-026-D-3 | DECIDED |
| INV-12 | Invoice state CANCELLED = disqualifying financial fact | SD-026-D-4 | DECIDED |
| INV-13 | PAID is NOT a ratified sufficiency condition | SD-026-D-4 (Rev 1.1), Integration Contract §5.2.4 | DECIDED/APPROVED |
| INV-14 | Partial payment = financial fact | PP-DEC-1 | RATIFIED |
| INV-15 | Sufficiency = governed predicate owned by Enrollment | PP-DEC-2 | RATIFIED |
| INV-16 | Payments to same Financial Basis accumulated | MP-1 | DECIDED |
| INV-17 | Outstanding does not automatically block attendance | SD-028 | CONFIRMED |
| INV-18 | Financial Basis = governed cross-BC concept | G-DEC-3 | RATIFIED |
| INV-19 | 1750 DA = 8 lessons is a [C] MAS-specific business example, not a universal formula | ADR-047, SD-001, SD-002 | RATIFIED/CONFIRMED |

---

## 4. Twelve-Concept Semantic Separation

The following 12 concepts MUST be treated as distinct governance dimensions. Each has a different owner, a different definition, and a different point in the business lifecycle. Collapsing any two of these concepts produces governance contradictions.

### 4.1 Concept Definitions

| # | Concept | Definition | Owner | Lifecycle Point |
|---|---------|-----------|-------|-----------------|
| C-1 | **Financial Contribution** | The monetary amount that Finance has recorded as paid toward a specific Financial Basis. This is a financial FACT, not a governance determination. | Finance (monetary truth) | Payment recording |
| C-2 | **Payment Allocation** | Finance's determination of which Financial Basis a payment (or portion thereof) is allocated to. Allocation is Finance's monetary truth. | Finance (allocation truth) | Payment allocation |
| C-3 | **Accumulated Contribution** | The sum of all allocated Financial Contributions to a specific Financial Basis. This is a financial FACT, not an entitlement determination. | Finance (monetary truth, MP-1) | After allocation of all payments |
| C-4 | **Calculation** | The governed computation of entitlement quantity from the Accumulated Contribution and the applicable Group configuration (unit type, unit quantity, amount). May include proportional calculation where institutionally enabled (PC-DEC-1). | Enrollment (entitlement policy) | After financial facts received |
| C-5 | **Calculated Entitlement Quantity** | The RESULT of Calculation: N complete entitlement units + monetary remainder. This is a computed FACT, not a sufficiency determination. | Enrollment (computation result) | After Calculation |
| C-6 | **Sufficiency** | The governed condition under which the Accumulated Contribution is considered sufficient for entitlement creation. This is a separate governance DETERMINATION, not derived from Calculation. | Enrollment (PP-DEC-2) | After financial facts received; may be evaluated independently of Calculation |
| C-7 | **Entitlement Creation** | A governed Enrollment transition that establishes or updates LessonEntitlement according to the applicable entitlement-creation policy. The exact authorization condition for entitlement creation remains subject to Sufficiency / Entitlement Governance and is not decided by this proposal. | Enrollment (ADR-046) | After authorization condition is satisfied |
| C-8 | **Entitlement Balance** | The current number of unconsumed entitlement units on a LessonEntitlement record. This is a lifecycle STATE, not a creation condition. | Enrollment (ADR-046) | After Creation; updated by consumption |
| C-9 | **Usability** | The downstream determination of whether an entitlement unit may be consumed (e.g., attendance at a lesson session). This is a separate lifecycle determination. | Enrollment + Attendance | At attendance time |
| C-10 | **Outstanding / Debt** | The remaining financial obligation (Financial Basis amount minus Accumulated Contribution). This is a financial FACT. SD-028 confirms it does not automatically block attendance. | Finance (monetary truth) | After each payment/allocation |
| C-11 | **Attendance Authorization** | The administrative determination of whether a student may attend a lesson session. SD-028 confirms this is separate from financial status. SD-029 confirms administrative blocking is separate. | Attendance (SD-028, SD-029) | At session time |
| C-12 | **Monetary Remainder** | The fractional monetary value preserved when Calculation floors to complete units (PC-DEC-3). This is a financial residue, not an entitlement unit. | Finance/Enrollment (pending ownership governance) | After Calculation |

### 4.2 Mandatory Separations

The following separations are MANDATORY and established by existing governance:

| Separation | Established By | Violation If Collapsed |
|------------|---------------|----------------------|
| C-1 (Financial Contribution) ≠ C-4 (Calculation) | ADR-035, ADR-046 | Finance would own entitlement calculation |
| C-3 (Accumulated Contribution) ≠ C-6 (Sufficiency) | SD-026-D-1, PP-DEC-2 | Financial fact would determine sufficiency |
| C-4 (Calculation) ≠ C-6 (Sufficiency) | SD-026-D-2 (RATIFIED) | Calculated quantity would establish sufficiency |
| C-5 (Calculated Quantity) ≠ C-7 (Entitlement Creation) | SD-026-D-2, PP-DEC-2 | Computed result would automatically create entitlement without governed authorization |
| C-6 (Sufficiency) ≠ C-9 (Usability) | ADR-046, PP-DEC-2 | Sufficiency would automatically make entitlement usable |
| C-10 (Outstanding) ≠ C-11 (Attendance Authorization) | SD-028 | Financial debt would block attendance |
| C-12 (Monetary Remainder) ≠ C-5 (Calculated Quantity) | PC-DEC-3 | Remainder would count as entitlement units |

### 4.3 Critical Separation: Calculation ≠ Sufficiency

This separation is the foundation of the entire SD-026-D governance:

```
SD-026-D-2 (RATIFIED):
"Accumulated financial contribution may be evaluated by Enrollment's
governed entitlement policy, including proportional calculation where
institutionally enabled, INDEPENDENTLY OF THE SUFFICIENCY PREDICATE.
The resulting entitlement quantity DOES NOT BY ITSELF ESTABLISH
SUFFICIENCY or usability."
```

**What this means in practice:**

| State | Calculation | Sufficiency | Entitlement Creation | Permitted? |
|-------|-------------|-------------|---------------------|------------|
| N > 0 units calculated | Calculated | TRUE | Governed by entitlement-creation policy | Authorized if entitlement-creation policy is satisfied |
| N > 0 units calculated | Calculated | FALSE | **Not authorized under current Sufficiency = FALSE** | **YES — this is the D-2 separation: Calculation does not establish Sufficiency** |
| 0 units calculated | None | TRUE | Depends on SP-DEC-7 | Governance decision required |
| 0 units calculated | None | FALSE | Not authorized | Consistent |

**Important:** Row 1 says "Authorized if entitlement-creation policy is satisfied" — this proposal does NOT decide what the entitlement-creation policy is. The entitlement-creation authorization condition is governed by SP-DEC-1 / SP-DEC-6, which are OPEN.

**The key state is Row 2:** Calculation produces N > 0 units, but Sufficiency is independently FALSE. This state MUST be representable. Any model that cannot represent this state collapses Calculation into Sufficiency and violates D-2.

**Critical distinction:** The invariant "Calculation must not automatically establish Sufficiency" does NOT itself determine whether partial payment can create entitlement. It only requires that entitlement creation authorization conditions be governed independently of the Calculation result. Whether those authorization conditions permit partial-payment entitlement creation is a separate governance question (GQ-PE-1).

---

## 5. Project Owner's Business Concept Investigation

### 5.1 The Clarified Business Concept

The Project Owner has clarified the MAS Academy business concept:

```
Financial Basis: 1750 DA per subject
Entitlement: 8 lessons per subject
Unit Value: 1750 / 8 = 218.75 DA per lesson

Example: 1000 DA payment against 1750 DA basis
Calculation: floor(1000 / 218.75) = floor(4.571...) = 4 complete units
Monetary Remainder: 1000 - (4 × 218.75) = 1000 - 875 = 125 DA
```

### 5.2 The Critical Governance Question

**Do the 4 units from 1000 DA become actual usable Lesson Entitlement?**

This question has TWO dimensions that must be separated:

**Dimension 1: Entitlement Creation**

The governance question is: does the 1000 DA partial payment satisfy the authorization condition for entitlement creation? Under the current governance, this authorization condition is not yet defined (SP-DEC-1 / SP-DEC-6 are OPEN). The question is: does the 1000 DA partial payment meet whatever authorization condition will be governed?

- Under Model A: **NO** — 1000 < 1750, so Sufficiency = FALSE. The 4 calculated units would NOT be created as entitlement.
- Under Model B (if it were coherent): **YES** — the 4 units qualify under entitlement policy, so Sufficiency = TRUE.
- Under Model C (configured case, if it were coherent): **DEPENDS** — same ambiguity as Model B.

**Dimension 2: Usability**

Even if entitlement IS created (Dimension 1 = YES), usability is a separate determination. The 4 entitlement units would exist on the LessonEntitlement record, but:

- Can the student attend lessons using these 4 units?
- Does outstanding debt (750 DA remaining) affect usability?
- SD-028 says outstanding does not block attendance — but does SD-028 apply to entitlement-based attendance or only to attendance recording?

### 5.3 Classification: PROJECT OWNER INTENT (Not Governed)

The following business semantics are classified as **PROJECT OWNER INTENT** — they represent the Project Owner's understanding of the MAS Academy business model, but they have NOT been formally governed. Each item is classified into one of four categories:

- **(A) Existing governed decisions** — established by ratified/decided governance artifacts
- **(B) Project Owner business intent** — confirmed by Project Owner but not yet governed
- **(C) Semantic analysis** — analytical findings from this proposal
- **(D) Open governance questions** — unresolved and requiring Project Owner decision

| Business Intent | Category | Status |
|----------------|----------|--------|
| 1750 DA = 8 lessons (per subject) | (B) Project Owner Intent | CONFIRMED as business truth; classified as [C] MAS-specific example (ADR-047); RATIFICATION NEEDED |
| 1000 DA → 4 complete units + 125 DA remainder | (C) Semantic analysis | Calculation result: floor(1000/218.75) = 4 units; remainder = 125 DA. This is a mathematical fact under PC-DEC-3 (RATIFIED). NOT a governed entitlement outcome. |
| The 4 lessons from partial payment should be usable | (B) Project Owner Intent | **NOT GOVERNED** — requires explicit governance decision (GQ-PE-1) |
| Outstanding balance does not prevent using entitled lessons | (B) Project Owner Intent | Partially confirmed by SD-028 (attendance recording); usability of entitled lessons NOT GOVERNED (GQ-PE-5) |
| The 125 DA remainder should be preserved | (A) Governed decision | Governed by PC-DEC-3 (RATIFIED) — remainder is preserved, not lost |

### 5.4 What Is NOT Governed

The following semantics are NOT established by any existing governance decision:

| Semantic | Why Not Governed |
|----------|-----------------|
| Whether partial payment creates usable entitlement | This is SP-DEC-6 / SP-DEC-7, which are OPEN |
| Whether calculated units become entitlement when Sufficiency = FALSE | This is SP-DEC-6, which is OPEN |
| Whether outstanding debt affects entitlement usability | SD-028 addresses attendance recording, not entitlement usability |
| Whether entitlement can exist without full basis satisfaction | This is the core of the Sufficiency Predicate question |

---

## 6. Partial Payment → Entitlement Semantics

### 6.1 What "Partial Payment Creates Entitlement" Could Mean

The phrase "partial payment creates entitlement" has at least four distinct semantic interpretations. These MUST be distinguished:

| Interpretation | Semantics | Governance Implication |
|---------------|-----------|----------------------|
| **IP-1: Partial creates full entitlement** | A 1000 DA payment against 1750 DA basis creates the same 8-lesson entitlement as a full 1750 DA payment | VIOLATES SD-026-C (payment does not derive session count); VIOLATES proportional calculation logic |
| **IP-2: Partial creates proportional entitlement** | A 1000 DA payment creates 4 lessons (proportional to payment) — these are REAL, USABLE entitlement units | Requires authorization condition for partial entitlement creation; requires governance decision; may or may not be compatible with Model A depending on threshold configuration |
| **IP-3: Partial creates calculated but non-usable entitlement** | A 1000 DA payment produces 4 calculated units, but these are NOT created as entitlement until full basis is satisfied | Consistent with Model A; Calculation ≠ Sufficiency preserved; 4 units are calculation result, not entitlement |
| **IP-4: Partial creates suspended entitlement** | A 1000 DA payment creates 4 lessons in a SUSPENDED state; they become USABLE when Sufficiency is met | Requires new governance concept (suspended entitlement); not currently in the model |

### 6.2 Which Interpretation Is Governed?

| Interpretation | Currently Governed? | Governance Decision Required |
|---------------|--------------------|-----------------------------|
| IP-1 | **NO** — violates SD-026-C | Would require supersedent governance of SD-026-C |
| IP-2 | **NO** — requires governed authorization condition for partial entitlement creation | SP-DEC-1 (sufficiency predicate) + SP-DEC-6 (entitlement creation when calculated exists) |
| IP-3 | **YES under Model A** — Model A produces this behavior automatically | No additional decision needed if Model A is selected |
| IP-4 | **NO** — requires new governance concept | New governance track for "suspended entitlement" |

### 6.3 The Semantic Gap

```
                    ┌─────────────────────────────────────┐
                    │     PROJECT OWNER INTENT             │
                    │                                     │
                    │  1000 DA → 4 usable lessons         │
                    │  (IP-2 interpretation)               │
                    └──────────────┬──────────────────────┘
                                   │
                                   │ GAP: No existing model
                                   │ produces this behavior
                                   │ while preserving D-2
                                   ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│    Model A        │    │    Model B        │    │    Model C        │
│                  │    │                  │    │                  │
│ 1000 DA → NOT    │    │ 1000 DA → SUFF.  │    │ 1000 DA → ?      │
│ SUFFICIENT       │    │ (but violates    │    │ (configured case │
│ (4 units NOT     │    │  D-2)            │    │  inherits B's    │
│  created)        │    │                  │    │  conflict)       │
└──────────────────┘    └──────────────────┘    └──────────────────┘
```

**The semantic gap is:** How can partial contribution create usable entitlement while preserving Calculation ≠ Sufficiency ≠ Usability?

- Model A preserves D-2 but does NOT create entitlement from partial payment.
- Model B creates entitlement from partial payment but VIOLATES D-2.
- Model C is ambiguous.

**This gap exists because no current model defines an independent sufficiency condition that:**

1. Allows partial payment to be sufficient (for entitlement creation of calculated units)
2. Does NOT make sufficiency a function of calculation
3. Preserves the D-2 separation

---

## 7. Attendance-on-Debt Semantics

### 7.1 SD-028: Established Business Truth

SD-028 (CONFIRMED, RATIFICATION NEEDED) states:

> "Outstanding financial debt does NOT automatically prevent a student from attending lessons. Financial status and administrative attendance permission are separate concepts."

### 7.2 Four Semantic Dimensions of Attendance

The intersection of attendance and finance involves four distinct semantic dimensions. These MUST NOT be collapsed:

| # | Dimension | Definition | SD-028 Covers? | Governing Source |
|---|-----------|-----------|---------------|-----------------|
| AD-1 | **Attendance Recording** | The act of marking a student as PRESENT / LATE / ABSENT / EXCUSED | YES — outstanding does not block recording | SD-028 (CONFIRMED) |
| AD-2 | **Entitlement Consumption** | The decrement of LessonEntitlement balance when attendance occurs (PRESENT / LATE) | NO — separate from SD-028 | SD-015 (CONFIRMED) |
| AD-3 | **Attendance Authorization** | The administrative determination of whether a student may attend a session | NO — SD-028 addresses recording, not authorization; SD-029 addresses administrative blocking separately | SD-029 (CONFIRMED) |
| AD-4 | **Financial Outstanding** | The remaining financial obligation (Financial Basis minus Accumulated Contribution) | NO — SD-028 does not redefine financial meaning | SD-027 (CONFIRMED) |

**SD-028 establishes:** AD-1 (attendance recording) is not blocked by AD-4 (outstanding).

**SD-028 does NOT establish:**
- That outstanding always authorizes attendance (AD-3)
- That outstanding never affects entitlement usability (AD-2 × AD-4 interaction)
- That entitlement-less attendance is governed (AD-2 absent + AD-4 present)

**Outstanding does not automatically block attendance.** This does NOT mean "outstanding always authorizes attendance." The two statements are logically distinct.

### 7.3 Unresolved Case: No Entitlement + Outstanding Debt

The following case is NOT governed by any existing source:

```
Student has NO prepaid LessonEntitlement.
Student HAS outstanding financial debt.
Student attends a lesson session.
```

| Dimension | Status |
|-----------|--------|
| Can the student attend (AD-1)? | SD-028 says outstanding does not block attendance recording — but the student has no entitlement, so SD-028's framing (outstanding vs. attendance) may not be the right question |
| Does attendance consume entitlement (AD-2)? | NO entitlement exists — consumption is N/A |
| Is attendance authorized (AD-3)? | NOT GOVERNED — no authoritative source addresses entitlement-absent attendance |
| What financial consequence follows (AD-4)? | NOT GOVERNED — does attendance create or increase outstanding? |

**This is an open governance question.** It cannot be resolved by extending SD-028, because SD-028 addresses the relationship between outstanding and attendance recording, not the relationship between entitlement absence and attendance authorization.

### 7.4 Two Semantic Attendance Paths

Without creating a new domain entity or model, two distinct semantic attendance paths can be identified:

**Path A: Entitlement-Backed Attendance**

```
Student has LessonEntitlement units (Balance > 0).
Student attends session.
Attendance consumes entitlement (SD-015).
Outstanding may exist but does not block (SD-028).
```

| Aspect | Status |
|--------|--------|
| Entitlement exists? | YES |
| Outstanding exists? | MAY or MAY NOT |
| Attendance recording? | GOVERNED (SD-028) |
| Entitlement consumption? | GOVERNED (SD-015) |
| Financial effect? | Outstanding may remain; attendance does not affect outstanding |

**Path B: Entitlement-Absent / Debt-Backed Attendance**

```
Student has NO LessonEntitlement units (Balance = 0 or no entitlement record).
Student HAS outstanding financial debt.
Student attends session.
```

| Aspect | Status |
|--------|--------|
| Entitlement exists? | NO |
| Outstanding exists? | YES |
| Attendance recording? | GOVERNED (SD-028 — recording not blocked) |
| Entitlement consumption? | N/A — no entitlement to consume |
| Attendance authorization? | **NOT GOVERNED** — no authoritative source addresses this |
| Financial consequence? | **NOT GOVERNED** — unclear whether attendance affects outstanding |

**This proposal identifies Path B as a semantic case requiring governance.** It does NOT define a new domain object, entity, state, or implementation. Path B is a governance gap, not a technical design.

### 7.5 Attendance-on-Debt Scenario Matrix

| # | Scenario | Entitlement Exists? | Outstanding Exists? | Attendance Path | Attendance Recording (AD-1) | Entitlement Consumption (AD-2) | Attendance Authorization (AD-3) | Financial Consequence (AD-4) |
|---|----------|-------------------|-------------------|----------------|---------------------------|-------------------------------|-------------------------------|------------------------------|
| A-1 | Full payment, attend | YES | NO | A (entitlement-backed) | GOVERNED (SD-028) | GOVERNED (SD-015) | GOVERNED (administrative) | None |
| A-2 | Full payment, carry-over, attend | YES | NO | A (entitlement-backed) | GOVERNED (SD-028) | GOVERNED (SD-015, SD-022) | GOVERNED (administrative) | None |
| A-3 | Partial payment, entitlement created (if governed), attend | YES | YES | A (entitlement-backed) | GOVERNED (SD-028) | GOVERNED (SD-015) | GOVERNED (administrative) | Outstanding remains |
| B-1 | Partial payment, NO entitlement, attend | NO | YES | **B (entitlement-absent)** | GOVERNED (SD-028) | N/A | **NOT GOVERNED** | **NOT GOVERNED** |
| B-2 | No payment, attend | NO | YES | **B (entitlement-absent)** | GOVERNED (SD-028) | N/A | **NOT GOVERNED** | **NOT GOVERNED** |
| B-3 | Full payment, entitlement consumed, attend | NO | NO | **B (entitlement-absent)** | GOVERNED (SD-028) | N/A | **NOT GOVERNED** | **NOT GOVERNED** |

**Rows B-1, B-2, B-3 are governance gaps.** SD-028 says outstanding does not block attendance recording, but does NOT address whether attendance is authorized (and what financial consequence follows) when no entitlement exists.

**Important:** Path B scenarios are NOT resolved by SD-028. SD-028 establishes that outstanding does not block attendance recording. It does NOT establish that entitlement-absent attendance is authorized, nor that it has no financial consequence.

---

## 8. Sufficiency Reframe: Why Current Questions Are Insufficient

### 8.1 The Current Sufficiency Question

The current governance process asks:

> **"Is the entire Financial Basis paid?"** (Model A)
> or
> **"Does the contribution qualify under entitlement policy?"** (Model B)

Both questions are insufficient.

### 8.2 Why "Is entire Financial Basis paid?" Is Insufficient

Model A's question (`contribution >= basis?`) is semantically coherent but operationally narrow:

| Problem | Explanation |
|---------|-------------|
| Partial payment always NOT SUFFICIENT | Under Model A, 1000 DA against 1750 DA is always NOT SUFFICIENT, regardless of proportional calculation producing 4 units |
| Calculated units are orphaned | 4 units exist as a calculation result but cannot become entitlement |
| Business intent not served | If the Project Owner intends 1000 DA → 4 usable lessons, Model A does not produce this behavior |
| Usable entitlement delayed until full payment | The student cannot use any entitlement until the full 1750 DA is paid |

### 8.3 Why "Calculation > 0 therefore Sufficiency = TRUE" Is Insufficient

Model B's implicit question (`calculation produces N > 0 → sufficient?`) is semantically conflicted:

| Problem | Explanation |
|---------|-------------|
| Violates D-2 | Calculation producing units would establish sufficiency, directly contradicting "does not by itself establish sufficiency" |
| Collapses independent predicates | Calculation and Sufficiency become the same operation |
| Makes Sufficiency redundant | If sufficiency = calculation result, the sufficiency predicate adds no governance value |
| Cannot represent N > 0 / Sufficiency = FALSE | The critical state required by D-2 becomes impossible |

### 8.4 The Missing Question

The actual governance question that neither Model A nor Model B answers is:

> **"Under what conditions should partial financial contribution create USABLE entitlement, and what is the relationship between that condition and the full-basis sufficiency condition?"**

This question requires THREE sub-questions:

| # | Sub-Question | Current Status |
|---|-------------|---------------|
| SQ-1 | Should partial payment create ANY entitlement (even if not fully usable)? | NOT GOVERNED (SP-DEC-6) |
| SQ-2 | If yes, what is the sufficiency condition for partial entitlement creation? | NOT GOVERNED (SP-DEC-1, SP-DEC-6) |
| SQ-3 | Is the sufficiency condition for partial entitlement the SAME as or DIFFERENT from full-basis sufficiency? | NOT GOVERNED — this is the gap between Model A and Model B |

### 8.5 Candidate Semantic Hypothesis: Dual-Threshold Model

**Status: CANDIDATE SEMANTIC HYPOTHESIS — NOT SELECTED, NOT GOVERNED**

One possible way to represent the Project Owner's business intent (1000 DA → 4 usable lessons) is a dual-threshold model:

```
Threshold 1: PARTIAL ENTITLEMENT CREATION (hypothetical)
    Condition: Contribution meets an independently governed minimum
    Result: Calculated units become USABLE entitlement
    Outstanding: Remaining balance is debt

Threshold 2: FULL BASIS SATISFACTION (hypothetical)
    Condition: Contribution >= Financial Basis amount
    Result: All entitlement created; no outstanding
```

**This is ONE possible semantic representation of the business intent.** It has NOT been selected. It may or may not be necessary. It requires governance decisions before adoption.

**Important:**

- This proposal does NOT establish two Sufficiency Predicates.
- This hypothesis does NOT determine the sufficiency condition for either threshold.
- The relationship between Threshold 1 and Threshold 2 is NOT governed by this proposal.
- Whether two thresholds are needed at all is a governance question (GQ-PE-3).
- This hypothesis is presented to help the Project Owner evaluate whether the business intent requires a single sufficiency predicate or multiple thresholds.

---

## 9. Scenario Matrix

### 9.1 Core Scenarios

| # | Scenario | Contribution | Basis | Calculated Units | Remainder | Model A Result | Model B Result | Model C Result | Business Intent |
|---|----------|-------------|-------|-----------------|-----------|---------------|---------------|---------------|-----------------|
| S-1 | Full payment, no proportional calc | 1750 DA | 1750 DA | 8 | 0 | SUFFICIENT (8 created) | SUFFICIENT (8 created) | SUFFICIENT (8 created) | 8 lessons |
| S-2 | Full payment, proportional calc | 1750 DA | 1750 DA | 8 | 0 | SUFFICIENT (8 created) | SUFFICIENT (8 created) | SUFFICIENT (8 created) | 8 lessons |
| S-3 | Partial payment, proportional calc | 1000 DA | 1750 DA | 4 | 125 DA | NOT SUFFICIENT (0 created) | SUFFICIENT? (4 created) | ? (4 created?) | **4 lessons (PROJECT OWNER INTENT)** |
| S-4 | Partial payment, no proportional calc | 1000 DA | 1750 DA | 0 | 1000 DA | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | No lessons |
| S-5 | Minimum payment, proportional calc | 219 DA | 1750 DA | 1 | 0.25 DA | NOT SUFFICIENT (0 created) | SUFFICIENT? (1 created?) | ? (1 created?) | **1 lesson (PROJECT OWNER INTENT?)** |
| S-6 | Below unit value | 100 DA | 1750 DA | 0 | 100 DA | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | No lessons |
| S-7 | Overpayment | 2000 DA | 1750 DA | 8 | 250 DA | SUFFICIENT (8 created) | SUFFICIENT (8 created) | SUFFICIENT (8 created) | 8 lessons + 250 DA overpayment |
| S-8 | CANCELLED invoice | 1750 DA | 1750 DA | 8 | 0 | NOT SUFFICIENT (D-4 disqualifies) | NOT SUFFICIENT (D-4) | NOT SUFFICIENT (D-4) | No lessons |
| S-9 | Zero payment | 0 DA | 1750 DA | 0 | 0 | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | NOT SUFFICIENT (0 created) | No lessons |
| S-10 | Accumulated partial payments | 500 + 500 DA | 1750 DA | 4 | 125 DA | NOT SUFFICIENT (0 created) | SUFFICIENT? (4 created?) | ? (4 created?) | **4 lessons (PROJECT OWNER INTENT)** |

### 9.2 Advanced Scenarios

| # | Scenario | Description | Key Governance Question |
|---|----------|-------------|------------------------|
| S-11 | **Partial + subsequent full** | Student pays 1000 DA, entitlement created (if governed per Project Owner Intent), then pays 750 DA to complete | Does entitlement update to 8? Does the student get 4 additional lessons? (GQ-PE-6) |
| S-12 | **Partial across subjects** | Student enrolled in 2 subjects (3500 DA total); pays 1750 DA allocated to one subject | Finance allocation (D-3) determines which subject; 8 lessons for that subject |
| S-13 | **Partial + attendance + outstanding (Path A)** | Student has 4 entitlement units (if governed per Project Owner Intent), outstanding 750 DA, attends lesson | Path A: entitlement-backed attendance. SD-028: recording not blocked; SD-015: entitlement consumed; outstanding unaffected by attendance |
| S-13b | **Partial + attendance + no entitlement (Path B)** | Student has NO entitlement, outstanding 750 DA, attends lesson | Path B: entitlement-absent attendance. SD-028: recording not blocked. Attendance authorization (AD-3): **NOT GOVERNED**. Financial consequence (AD-4): **NOT GOVERNED** |
| S-14 | **Entitlement consumed before full payment** | Student uses 4 entitlement units, then pays remaining 750 DA | Does entitlement increase? Or is this a new entitlement creation? |
| S-15 | **Multiple students, shared billing** | Guardian pays 3500 DA covering 2 students (1750 DA each) | Finance allocation (D-3) determines per-student contribution |
| S-16 | **Partial payment with carry-over** | Student has 2 carried-over lessons from previous period + 4 new from partial payment (if governed per Project Owner Intent) | Total entitlement = 6; carry-over semantics (SD-022, SD-023) apply |
| S-17 | **Proportional calc produces 0 units** | Student pays 100 DA against 1750 DA basis; proportional calc: floor(100/218.75) = 0 units | What happens to the 100 DA? Is it a contribution with no entitlement? Is it a remainder? |

### 9.3 Scenario Classification

| Category | Scenarios | Governed? |
|----------|-----------|----------|
| Full payment, standard | S-1, S-2 | YES — Model A produces correct result |
| Partial payment, proportional | S-3, S-5, S-10 | **NOT GOVERNED** — Model A produces NOT SUFFICIENT; Model B violates D-2 |
| Partial payment, non-proportional | S-4, S-6 | YES — Model A produces correct result (NOT SUFFICIENT) |
| Overpayment | S-7 | PARTIALLY — Model A produces SUFFICIENT; overpayment behavior not governed |
| Disqualifying condition | S-8 | YES — D-4 preserved |
| Zero payment | S-9 | YES — Model A produces correct result |
| Accumulated partial | S-10, S-11 | **NOT GOVERNED** — same as partial payment scenarios |
| Cross-boundary | S-12, S-15 | PARTIALLY — D-3 allocation governed; entitlement effect not governed |
| Attendance interaction (Path A) | S-13, S-14 | PARTIALLY — SD-028 governs attendance recording; entitlement consumption governed by SD-015; entitlement-creation from partial payment not governed |
| Attendance interaction (Path B) | S-13b | **NOT GOVERNED** — entitlement-absent attendance authorization (AD-3) and financial consequence (AD-4) are governance gaps |
| Carry-over interaction | S-16 | PARTIALLY — SD-022/SD-03 govern carry-over; entitlement-creation from partial payment not governed |
| Edge case | S-17 | **NOT GOVERNED** — 0-unit calculation with partial payment not addressed |

---

## 10. Governance Questions GQ-PE-1 through GQ-PE-10

### GQ-PE-1: Should partial financial contribution create usable Lesson Entitlement?

**Context:** The Project Owner's business intent (1000 DA → 4 usable lessons) implies that partial payment should create entitlement. However, no existing governance decision establishes this.

**If YES:**
- SP-DEC-1 must define a sufficiency condition that allows partial payment to be sufficient
- SP-DEC-6 must define entitlement creation behavior when calculated units exist
- The D-2 separation (Calculation ≠ Sufficiency) must be preserved — sufficiency for partial entitlement must be an INDEPENDENT condition, not a function of calculation

**If NO:**
- Model A (FULL-BASIS-SATISFIED) is sufficient
- Partial payment always results in NOT SUFFICIENT regardless of calculation
- The Project Owner's business intent (4 usable lessons from 1000 DA) is NOT served

**Dependencies:** None — this is the foundational question.

### GQ-PE-2: If partial contribution creates entitlement, what is the independently governed qualification condition?

**Context:** If GQ-PE-1 = YES, the qualification condition for partial entitlement creation must be defined. This condition MUST be:
- Independent of Calculation result (to preserve D-2: Calculation does not establish Sufficiency)
- A governed predicate owned by Enrollment (PP-DEC-2)
- Compatible with SD-026-D-2

**Candidate conditions (each requires semantic validation under D-2):**

- **Minimum monetary threshold:** Contribution >= independently governed monetary value (e.g., unit value defined by Group configuration) — This condition is on the monetary dimension, not the calculation dimension. It does NOT reference Calculation.
- **Any non-zero contribution:** Contribution > 0 AND no disqualifying fact — This condition is on the contribution dimension. It does NOT reference Calculation.
- **Institutionally configured threshold:** Contribution meets institutionally governed minimum — This condition is on the configuration dimension. It does NOT reference Calculation.
- ~~**Minimum unit threshold: Contribution produces >= 1 calculated unit**~~ — **EXCLUDED from independent conditions.** This condition references Calculation (N >= 1 is the Calculation result). Under D-2, Calculation producing N > 0 does NOT establish Sufficiency. If this condition were adopted, it would collapse Calculation into Sufficiency, violating the D-2 separation. The Project Owner must decide whether this condition is semantically valid under D-2.

**Key requirement:** Any qualification condition for partial entitlement creation must be independently defined from the Calculation result. The condition must answer: "What monetary or configuration fact authorizes entitlement creation?" — not "What did the Calculation produce?"

**Dependencies:** GQ-PE-1 = YES.

### GQ-PE-3: Is the sufficiency condition for partial entitlement the SAME as or DIFFERENT from full-basis sufficiency?

**Context:** If GQ-PE-1 = YES, there may be two sufficiency conditions:
- Threshold 1: For partial entitlement creation
- Threshold 2: For full basis satisfaction (no outstanding)

**If SAME:**
- A single sufficiency predicate governs both cases
- This is the current Model A approach (contribution >= basis)

**If DIFFERENT:**
- Two sufficiency predicates exist
- This is a NEW governance concept not represented by any current model
- Requires explicit governance of the relationship between the two thresholds

**Dependencies:** GQ-PE-1 = YES.

### GQ-PE-4: Does the monetary remainder affect usability of calculated entitlement units?

**Context:** When Calculation produces N units + remainder (PC-DEC-3), the remainder is a monetary residue. If entitlement IS created (GQ-PE-1 = YES):
- Are the N units fully usable regardless of the remainder?
- Does the remainder affect entitlement balance?
- Does the remainder affect outstanding/debt calculation?

**If remainder does NOT affect usability:**
- N units are fully usable
- Remainder is separate financial residue
- Outstanding = basis - contribution (includes remainder)

**If remainder DOES affect usability:**
- N units may be partially usable
- This creates a complex governance relationship between remainder and entitlement

**Dependencies:** GQ-PE-1 = YES, PC-DEC-3 (RATIFIED).

### GQ-PE-5: How does outstanding/debt interact with entitlement usability and attendance authorization?

**Context:** SD-028 says outstanding does not block attendance recording. This is a statement about AD-1 (attendance recording), NOT about AD-3 (attendance authorization) or C-9 (usability). The following dimensions must be distinguished:

**Dimension A: Outstanding vs. Entitlement Usability (C-9)**
If partial payment creates entitlement (GQ-PE-1 = YES):
- Is the entitlement usable immediately, even with outstanding debt?
- Or does outstanding debt suspend usability until the debt is cleared?

**If outstanding does NOT affect usability:**
- Entitlement is usable immediately upon creation
- Student can attend lessons using entitled units while owing money

**If outstanding DOES affect usability:**
- Entitlement exists but is not usable until debt is cleared
- This requires a new governance concept (e.g., "suspended entitlement")
- Requires new governance

**Dimension B: Outstanding vs. Attendance Authorization (AD-3)**
SD-028 establishes that outstanding does not block attendance RECORDING. This does NOT establish that outstanding authorizes attendance. The distinction:

| Statement | Meaning | Governed? |
|-----------|---------|-----------|
| "Outstanding does not block attendance recording" | SD-028 — the recording action is not prevented by financial status | YES (SD-028) |
| "Outstanding authorizes attendance" | A positive permission claim — attendance is permitted because of outstanding | **NOT GOVERNED — SD-028 does not make this claim** |
| "Outstanding has no effect on attendance authorization" | Attendance authorization is independent of financial status | **NOT GOVERNED — requires explicit decision** |

**Dimension C: Entitlement-Absent Attendance (Path B)**
When a student has NO entitlement and HAS outstanding debt (§7.3, Path B):
- Is attendance authorized? (NOT GOVERNED)
- What financial consequence follows? (NOT GOVERNED)
- SD-028's scope does not cover this case

**Dependencies:** GQ-PE-1 = YES, SD-028 (CONFIRMED), §7.3 (unresolved case).

### GQ-PE-6: When subsequent payments complete the basis, does existing entitlement UPDATE or is a NEW entitlement created?

**Context:** If a student pays 1000 DA, gets 4 lessons (GQ-PE-1 = YES), then pays 750 DA to complete the 1750 DA basis:
- Do the original 4 units remain + 4 new units are added (UPDATE)?
- Or is the original 4 units replaced by 8 units (REPLACE)?
- Or is a NEW 8-unit entitlement created alongside the 4-unit one?

**This affects:**
- Entitlement balance calculation
- Consumption tracking
- Carry-over semantics

**Dependencies:** GQ-PE-1 = YES, MP-1 (cumulative contribution).

### GQ-PE-7: How does the Project Owner's 1750 DA ↔ 8 lessons business example translate to a governed rule?

**Context:** The Project Owner has clarified 1750 DA ↔ 8 lessons as the MAS Academy business model. This is classified as [C] MAS-specific business example (ADR-047, SD-001, SD-002). The question is: how does this example become a governed rule without creating a universal formula?

**Options:**
- **Instance configuration:** Each Group is configured with its own amount, unit type, unit quantity (G-DEC-1..4). The 1750/8 example becomes a Group configuration.
- **Pricing policy:** The institution defines a pricing policy that maps amount to entitlement. The 1750/8 example is one policy instance.
- **No governed rule:** The example remains an example; no universal mapping is governed. Each case is evaluated independently.

**Dependencies:** G-DEC-1..5 (RATIFIED), ADR-047 (RATIFIED).

### GQ-PE-8: If partial entitlement is governed, what happens to the Concept of "Entitlement Balance" (C-8)?

**Context:** If partial payment creates entitlement (GQ-PE-1 = YES), the Entitlement Balance (C-8) becomes more complex:
- Initial balance = calculated units from first payment
- Subsequent payment = balance may increase (GQ-PE-6)
- Attendance = balance decreases (SD-015)
- Carry-over = balance persists across periods (SD-022)

**The governance question is:**
- Is Entitlement Balance a single cumulative number?
- Or is it tracked per-payment (each payment creates its own entitlement)?
- How does this interact with Group change (SD-031) and Subject change (SD-033)?

**Dependencies:** GQ-PE-1 = YES, SD-022, SD-031, SD-033.

### GQ-PE-9: Should the business semantics be formalized BEFORE reopening the Sufficiency Predicate decision?

**Context:** The current governance process has attempted to select a Sufficiency Predicate (SP-DEC-1) without formalizing the business semantics of partial payment → entitlement. This has produced:
- Model A: coherent but potentially too narrow
- Model B: semantically conflicted
- Model C: not decision-ready

**If YES (formalize first):**
- This proposal (GQ-PE-1 through GQ-PE-10) should be resolved
- The business semantics should be formally governed
- Then SP-DEC-1 should be decided with clear business semantics as input

**If NO (proceed with SP-DEC-1):**
- SP-DEC-1 may be decided with Model A (coherent but narrow)
- Or a new governance track may be initiated (Option B from SP-DEC-1 Preparation)
- Business semantics remain implicit

**Dependencies:** None — meta-governance question.

### GQ-PE-10: What is the relationship between this proposal and the existing Model A/B/C?

**Context:** This proposal does NOT force behavior into existing models. The relationship is:

| Model | Relationship to This Proposal |
|-------|------------------------------|
| A: FULL-BASIS-SATISFIED | Compatible with GQ-PE-1 = NO; incompatible with GQ-PE-1 = YES (unless a dual-threshold extension is defined) |
| B: ENTITLEMENT-CREATING-CONTRIBUTION | Semantically conflicted (excluded by Semantic Review); this proposal exposes WHY it is conflicted |
| C: HYBRID / GOVERNED-POLICY | Not decision-ready; this proposal exposes the semantic gap that prevents decision-readiness |

**This proposal establishes the semantic foundation that ANY future model must satisfy.** The decision of which model (or new model) to adopt remains with the Project Owner.

---

## 11. Non-Scope

This proposal does NOT decide:

| Non-Scope Item | Status | Reason |
|----------------|--------|--------|
| SP-DEC-1 (Sufficiency Predicate) | OPEN — BLOCKED by this proposal | Business semantics must be established first |
| SP-DEC-2 through SP-DEC-7 | OPEN — depend on SP-DEC-1 | Downstream decisions |
| Implementation | NOT AUTHORIZED | Separate governance gate |
| Storage schema | NOT IN SCOPE | Technical design |
| API behavior | NOT IN SCOPE | Technical design |
| UI behavior | NOT IN SCOPE | Technical design |
| Complete Payment Allocation policy | UNDECIDED | Separate governance track |
| Refunds → entitlement effect | DEFERRED | Separate governance |
| Reversals → entitlement effect | DEFERRED | Separate governance |
| Discounts → entitlement effect | DEFERRED | Separate governance |
| Trial/Bonus/Manual entitlement paths | DEFERRED | Separate governance |
| Model A/B/C selection | NOT DECIDED | This proposal does not select a model |

---

## 12. Governance Status

| Element | Status |
|---------|--------|
| Business Semantics Proposal | **GOVERNANCE BUSINESS SEMANTICS PROPOSAL — PRE-DECISION** |
| Implementation Authorization | **NOT AUTHORIZED** |
| SP-DEC-1 (Sufficiency Predicate) | **BLOCKED — awaiting business semantics resolution** |
| GQ-PE-1 through GQ-PE-10 | **OPEN — REQUIRES PROJECT OWNER DECISION** |
| Decision 0 | PATH B — SELECTED (2026-09-20) — UNCHANGED |
| SD-026-D | RESOLVED (D-1..D-4, MP-1) — UNCHANGED |
| SD-026-C | RATIFIED — UNCHANGED |
| PC-DEC-1..4 | RATIFIED — UNCHANGED |
| PP-DEC-1..3 | RATIFIED — UNCHANGED |
| G-DEC-1..5 | RATIFIED — UNCHANGED |
| Source code | UNCHANGED |
| Tests | UNCHANGED |
| Migrations | UNCHANGED |

---

## 13. Traceability

### 13.1 Cross-References

| Document | Path | Relationship |
|----------|------|--------------|
| Study Dues Business Truth | `STUDY_DUES_BUSINESS_TRUTH.md` | SD-001..SD-043 business rules |
| ADR-047 | `ADR-047_FEE_TO_LESSON_ENTITLEMENT_MAPPING.md` | SD-026-A/B/C (RATIFIED) |
| ADR-046 | `ADR-046_LESSON_ENTITLEMENT_OWNERSHIP.md` | Enrollment owns LessonEntitlement (RATIFIED) |
| ADR-035 | `ADR-035-finance-domain-modernization.md` | Finance owns monetary truth (FROZEN) |
| SD-026-D Decision Record | `I-004_SD026-D_DECISION_RECORD.md` | D-1..D-4, MP-1 (DECIDED) |
| Sufficiency Predicate Proposal | `I-004_SUFFICIENCY_PREDICATE_GOVERNANCE_PROPOSAL.md` | Models A/B/C |
| Semantic Review | `I-004_SUFFICIENCY_PREDICATE_SEMANTIC_REVIEW.md` | Model A coherent, B conflicted, C not ready |
| Decision Preparation | `I-004_SP_DECISION_1_PREPARATION.md` | Option A / Option B |
| Decision 0 | `I-004_DECISION_0.md` | PATH B (SELECTED) |
| Integration Contract | `STUDY_DUES_INTEGRATION_CONTRACT_DECISION_PROPOSAL.md` | §5.2.4, §16 #3 |

### 13.2 Decision Provenance

This proposal is issued under the EduNova Governance Authority Model. It does not itself ratify or decide any governance question. It establishes the business semantic foundation for the Sufficiency Predicate governance process.

---

**Document version:** 1.1
**Author:** Governance Business Semantics Agent
**Date:** 2026-09-21
**Status:** GOVERNANCE BUSINESS SEMANTICS PROPOSAL — PRE-DECISION
**Decision Authority:** N/A — This is a proposal, not a decision
**Implementation Authorization:** NOT AUTHORIZED
**Existing governance decisions modified:** NONE
**New governance decisions made:** NONE
**Next action:** Project Owner reviews GQ-PE-1 through GQ-PE-10 and establishes business semantic foundation before proceeding with SP-DEC-1.

---

## 14. Revision 1.1 Cleanup Summary

This revision performs semantic cleanup only. No governance decisions were added, modified, or ratified.

| # | Correction | Section(s) Changed | Description |
|---|-----------|-------------------|-------------|
| 1 | **C-7 neutralized** | §4.1 (C-7 definition), §4.2 (C-5≠C-7 separation), §4.3 (table + explanatory text) | Removed circular presumption that entitlement creation occurs "ONLY when Sufficiency is established." C-7 now states the exact authorization condition remains subject to governance. |
| 2 | **GQ-PE-2 decoupled from Calculation** | §10 (GQ-PE-2) | Rewrote candidate conditions to require independent qualification condition. Explicitly excluded ">= 1 calculated unit" as a candidate that collapses Calculation into Sufficiency under D-2. |
| 3 | **SD-028 boundary clarified** | §7.1, §7.2 (new), §7.3 (new), §7.4 (new), §7.5 (new) | Rewrote §7 to establish four semantic dimensions (AD-1 through AD-4). Explicitly identified the unresolved case: student has no entitlement + outstanding debt. Distinguished "outstanding does not block attendance recording" from "outstanding authorizes attendance." |
| 4 | **Entitlement-backed vs entitlement-absent attendance** | §7.4 (new) | Introduced two semantic attendance paths (Path A: entitlement-backed, Path B: entitlement-absent) without creating a new domain entity or model. Identified Path B as a governance gap. |
| 5 | **Dual-threshold retained as hypothesis only** | §8.5 | Rewrote as "Candidate Semantic Hypothesis" with explicit disclaimers: not selected, not governed, may or may not be necessary, does not establish two Sufficiency Predicates. |
| 6 | **Project Owner Intent remains non-governed** | §5.2 (Dimension 1), §5.3 (four-category classification), §6.1 (IP-2), §6.2, §9.2 (S-11, S-13, S-13b, S-16) | Ensured 1000 DA → 4 lessons remains PROJECT OWNER INTENT, not governed. Added four-category classification (A/B/C/D). Added S-13b for Path B attendance. Updated S-11 and S-16 to reference "if governed per Project Owner Intent." |
| 7 | **Core invariant preserved without prejudging** | §4.3 (new paragraph after table) | Added clarification: "Calculation must not automatically establish Sufficiency" does NOT imply "partial calculation can never create entitlement." That is the unresolved governance question. |
| 8 | **Scenario matrix reviewed** | §9.1 (S-3, S-5, S-10), §9.2 (S-11, S-13, S-13b, S-16) | Verified S-3, S-5, S-10 use "PROJECT OWNER INTENT" labels. Added S-13b for entitlement-absent attendance. Updated S-11, S-13, S-16 for consistency. |
| 9 | **GQ-PE questions reviewed** | §10 (GQ-PE-1, GQ-PE-2, GQ-PE-5, GQ-PE-6) | GQ-PE-1 remains OPEN. GQ-PE-2 requires independent condition. GQ-PE-5 distinguishes outstanding from usability and attendance authorization. GQ-PE-6 remains open. All 10 questions retained. |
| 10 | **Document metadata updated** | Header (revision history), Footer (version 1.1) | Revision 1.1 with cleanup summary. |

**Confirmations:**

- No existing governance decisions modified (G-DEC-1..5, PC-DEC-1..4, PP-DEC-1..3, SD-026-D-1..4, MP-1, Decision 0, ADR-044, ADR-046, ADR-047, Finance baseline, Integration Contract decisions — all UNCHANGED)
- No new governance decisions made
- Calculation ≠ Sufficiency ≠ Usability remains intact
- C-7 does not prejudge the Sufficiency decision
- GQ-PE-2 does not make Calculation → Sufficiency
- SD-028 is not over-interpreted
- 1000 DA → 4 lessons remains Project Owner Intent, not ratified
- Dual-threshold remains a hypothesis only
- Implementation remains NOT AUTHORIZED
