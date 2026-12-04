# SD-026-D Decision Record — Partial Payment Governance Decisions

**Document Type:** Governance Decision Record
**Scope:** SD-026-D — Partial Payment treatment with respect to standard paid Lesson Entitlement
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15)
**Status:** DECIDED — FIVE DECISIONS RECORDED
**Implementation Authorization:** NOT AUTHORIZED — This document does NOT authorize implementation
**Created:** 2026-09-20
**Revision:** 1.1

**This document is a governance decision record.** It records five decisions already selected by the Project Owner during the SD-026-D governance process. It does not implement anything. It does not modify source code, tests, migrations, or existing governance documents. It does not itself ratify these decisions — it documents decisions already made.

---

## 1. Metadata

| Field | Value |
|-------|-------|
| Document type | Governance Decision Record |
| Scope | SD-026-D — Partial Payment Governance Decisions |
| Decision authority | Project Owner — Operative Architecture Authority |
| Authority basis | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED 2026-09-15) |
| Implementation authorization | NOT AUTHORIZED — This document does NOT authorize implementation |
| Status | DECIDED — FIVE DECISIONS RECORDED |
| Revision history | 1.0 (2026-09-20): Original record. 1.1 (2026-09-21): D-4 wording clarification (Integration Contract §5.2.4 / §16 #3 reference); no governance decision changed. |
| Source proposal | `I-004_SD026-D_PARTIAL_PAYMENT_GOVERNANCE_PROPOSAL.md` (Revision 1.0) |
| Decision provenance | Project Owner governance decision process (already completed) |
| Related decision | I-004 Decision 0 = PATH B (SELECTED 2026-09-20) |
| Files modified by this document | None |

---

## 2. Authority Basis

This record is issued under the EduNova Governance Authority Model established by `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` (RATIFIED / ESTABLISHED, Effective Date 2026-09-15).

That decision established:

- **Project Owner = Operative Architecture Authority** for EduNova
- Project Owner may approve architecture decisions within EduNova scope
- Project Owner may ratify governance/design decisions unless explicitly delegated
- Project Owner may issue separate Implementation Authorization Acts
- Implementation authorization is NOT implied by architecture approval or governance ratification

**This record documents decisions already selected by the Project Owner in the capacity of Operative Architecture Authority.** The decisions documented herein were made through the Project Owner governance process and are recorded here for formal traceability.

---

## 3. Decision Provenance

The five decisions recorded in this document were selected by the Project Owner during the SD-026-D governance process initiated by I-004 Decision 0 (PATH B selected 2026-09-20).

**This document does NOT itself ratify these decisions.** It records decisions already made by the Project Owner through the established governance authority model. The decision provenance is the Project Owner's governance process, not this documentation artifact.

| Decision | Selected By | Selection Mechanism |
|----------|-------------|---------------------|
| SD-026-D-1 | Project Owner | Governance decision process |
| SD-026-D-2 | Project Owner | Governance decision process |
| SD-026-D-3 | Project Owner | Governance decision process |
| SD-026-D-4 / Q3 | Project Owner | Governance decision process |
| SD-026-D / MP-1 | Project Owner | Governance decision process |

---

## 4. Governance Sequence

```
G-DEC-1..5 (RATIFIED)
    ↓
PC-DEC-1..4 (RATIFIED)
    ↓
PP-DEC-1..3 (RATIFIED)
    ↓
Decision 0 = PATH B (SELECTED 2026-09-20)
    ↓
SD-026-D Governance ← THIS DOCUMENT
    ↓
Sufficiency Predicate / Decision 1 (BLOCKED — awaiting sufficiency governance)
    ↓
Implementation Authorization (NOT GRANTED)
```

---

## 5. Decision Table

| Decision | Selected Option | Status |
|----------|----------------|--------|
| SD-026-D-1 | C — ACCUMULATED CONTRIBUTION | SELECTED / CLOSED |
| SD-026-D-2 | D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION | SELECTED / CLOSED |
| SD-026-D-3 | D — ALLOCATION-DRIVEN | SELECTED / CLOSED |
| SD-026-D-4 / Q3 | B — DISQUALIFYING CONDITION ONLY | SELECTED / CLOSED |
| SD-026-D / MP-1 | B — CUMULATIVE CONTRIBUTION | SELECTED / CLOSED |

---

## 6. Decision Semantics

### 6.1 SD-026-D-1: C — ACCUMULATED CONTRIBUTION

**Governance meaning:**

"Partial payments are accumulated as governed financial contributions. Enrollment subsequently evaluates the accumulated financial contribution under its governed entitlement policy; accumulation itself does not automatically establish entitlement sufficiency or usability."

**What this means:**

- Finance records partial payments as financial facts
- Partial payments are accumulated as a governed financial contribution
- Enrollment evaluates the accumulated contribution under its entitlement policy
- Accumulation does NOT automatically create entitlement
- Accumulation does NOT automatically establish sufficiency
- Accumulation does NOT automatically establish usability

**What this does NOT mean:**

- Every partial payment automatically creates usable entitlement
- Accumulation is itself sufficient for entitlement creation
- Finance determines entitlement outcome through accumulation

### 6.2 SD-026-D-2: D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION

**Governance meaning:**

"Accumulated financial contribution may be evaluated by Enrollment's governed entitlement policy, including proportional calculation where institutionally enabled, independently of the Sufficiency Predicate. The resulting entitlement quantity does not by itself establish sufficiency or usability."

**What this means:**

- Enrollment evaluates the accumulated financial contribution under its entitlement policy
- Proportional calculation (where institutionally enabled per PC-DEC-1) may be applied
- This evaluation may occur independently of the Sufficiency Predicate
- The resulting entitlement quantity is a calculated fact, not a sufficiency determination
- Calculation ≠ Sufficiency ≠ Usability

**What this does NOT mean:**

- Calculated entitlement quantity is automatically sufficient
- Calculated entitlement quantity is automatically usable
- The Sufficiency Predicate is bypassed or rendered unnecessary
- Finance determines the entitlement quantity

### 6.3 SD-026-D-3: D — ALLOCATION-DRIVEN

**Governance meaning:**

"For multiple payments, Enrollment evaluates the financial contribution allocated by Finance to the relevant Financial Basis. Enrollment does not use an undifferentiated aggregate of student or family payments. Finance allocation remains monetary truth; Enrollment applies the governed entitlement policy to the allocated financial fact."

**What this means:**

- Finance allocates payments to the relevant Financial Basis
- Finance allocation is monetary truth (Finance's authority)
- Enrollment evaluates the allocated financial contribution
- Enrollment does NOT use an undifferentiated aggregate of all student/family payments
- Enrollment applies its governed entitlement policy to the allocated fact

**What this does NOT mean:**

- This decision defines the complete Payment Allocation policy
- Finance determines entitlement through allocation
- Enrollment owns the allocation mechanism
- All SD-026-D Payment Allocation sub-cases are resolved

**Scope limitation:** This decision only establishes that entitlement evaluation uses the financial contribution allocated to the relevant Financial Basis. The complete Payment Allocation policy is not resolved by this decision.

### 6.4 SD-026-D-4 / Q3: B — DISQUALIFYING CONDITION ONLY

**Governance meaning:**

"Invoice state is relevant only as a disqualifying financial fact when the applicable financial basis is CANCELLED. PENDING, PARTIALLY_PAID, and PAID are not by themselves sufficient conditions for entitlement creation; entitlement calculation and sufficiency remain governed by Enrollment policy. The exact sufficiency condition for standard paid entitlement creation remains subject to separate governance and must not be inferred from invoice state alone."

**What this means:**

- Invoice state CANCELLED is a disqualifying financial fact
- When the applicable financial basis is CANCELLED, entitlement is disqualified
- PENDING is not by itself sufficient for entitlement creation
- PARTIALLY_PAID is not by itself sufficient for entitlement creation
- PAID is not by itself sufficient for entitlement creation
- Entitlement calculation remains governed by Enrollment policy
- Sufficiency remains governed by Enrollment policy (PP-DEC-2)

**D-4 clarification (Revision 1.1):**

D-4 distinguishes two dimensions of invoice state:

1. **Invoice state as a Finance financial fact** — Finance owns invoice state (PENDING, PARTIALLY_PAID, PAID, CANCELLED) as monetary truth. This is not disputed.

2. **Invoice state as a sufficiency condition** — The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone (Integration Contract Decision Proposal §5.2.4, §16 #3).

D-4 establishes that CANCELLED acts as a disqualifying financial fact. D-4 does NOT establish that PAID, PARTIALLY_PAID, or PENDING act as sufficiency conditions. The Sufficiency Predicate (I-004 Decision 1) will determine the exact sufficiency condition.

**This clarification does NOT constitute a new governance decision.** It references the approved Integration Contract position and does not alter the D-4 decision choice (B — DISQUALIFYING CONDITION ONLY).

**What this does NOT mean:**

- PAID automatically creates entitlement (it does not; sufficiency is Enrollment's governed rule)
- PARTIALLY_PAID automatically creates entitlement (it does not)
- PARTIALLY_PAID automatically disqualifies entitlement (it does not; it is a financial fact evaluated by Enrollment policy)
- Invoice state is irrelevant (it is relevant as a disqualifying condition when CANCELLED)
- The Sufficiency Predicate is defined here (it is not)
- PAID is a ratified sufficiency condition (it is not; the Integration Contract explicitly states sufficiency remains subject to separate governance)

### 6.5 SD-026-D / MP-1: B — CUMULATIVE CONTRIBUTION

**Governance meaning:**

"Payments allocated to the same Financial Basis are accumulated as a governed financial contribution. Enrollment evaluates the accumulated contribution under the applicable entitlement policy rather than treating each payment as an independent entitlement event."

**What this means:**

- Payments allocated to the same Financial Basis are accumulated
- Accumulation creates a governed financial contribution
- Enrollment evaluates the accumulated contribution
- Each payment is NOT treated as an independent entitlement event
- The applicable entitlement policy governs the evaluation

**What this does NOT mean:**

- Threshold/cap behavior is decided (it is not)
- Overpayment behavior is decided (it is not)
- Prepayment behavior is decided (it is not)
- Multi-period allocation behavior is decided (it is not)
- The Sufficiency Predicate is defined (it is not)
- MP-2, MP-3, or MP-4 decisions are made (they are not)

---

## 7. Boundary Preservation

### 7.1 Finance

| Boundary | Status | Verification |
|----------|--------|--------------|
| Finance records monetary truth | ✅ PRESERVED | SD-026-D-1, D-3 establish Finance as financial fact recorder |
| Finance provides financial facts | ✅ PRESERVED | SD-026-D-1, D-3 establish fact provision |
| Finance owns allocation as monetary truth | ✅ PRESERVED | SD-026-D-3 establishes allocation as Finance's monetary truth |
| Finance does NOT calculate entitlement | ✅ PRESERVED | SD-026-D-2 explicitly states calculation belongs to Enrollment |
| Finance does NOT own sufficiency semantics | ✅ PRESERVED | SD-026-D-4 explicitly states sufficiency remains governed by Enrollment policy |
| Finance does NOT interpret entitlement semantics | ✅ PRESERVED | No decision transfers entitlement interpretation to Finance |

### 7.2 Enrollment

| Boundary | Status | Verification |
|----------|--------|--------------|
| Enrollment owns entitlement truth | ✅ PRESERVED | ADR-046 preserved; no decision alters ownership |
| Enrollment applies entitlement policy | ✅ PRESERVED | SD-026-D-1, D-2, D-4 establish Enrollment as policy applicator |
| Enrollment performs entitlement calculation | ✅ PRESERVED | SD-026-D-2 establishes Enrollment as entitlement calculator |
| Enrollment owns sufficiency semantics | ✅ PRESERVED | SD-026-D-2, D-4 explicitly state sufficiency is Enrollment's governed rule |
| Enrollment consumes financial facts | ✅ PRESERVED | SD-026-D-1, D-3 establish Enrollment as financial fact consumer |
| Enrollment does NOT own monetary truth | ✅ PRESERVED | No decision transfers monetary truth to Enrollment |

### 7.3 Group

| Boundary | Status | Verification |
|----------|--------|--------------|
| Group remains pricing configuration owner | ✅ PRESERVED | No decision alters Group's pricing configuration ownership |

### 7.4 Financial Basis

| Boundary | Status | Verification |
|----------|--------|--------------|
| Financial Basis remains cross-BC governed concept | ✅ PRESERVED | G-DEC-3 preserved; no decision alters Financial Basis status |
| Financial Basis does NOT become Finance-owned entitlement logic | ✅ PRESERVED | No decision transfers Financial Basis ownership to Finance |
| Financial Basis transfers governed facts | ✅ PRESERVED | SD-026-D-3 establishes fact transfer through allocation |
| Financial Basis does NOT transfer ownership of business meaning | ✅ PRESERVED | No decision transfers business meaning ownership |

---

## 8. Existing Decisions Verified Unchanged

The following existing decisions are verified consistent with, but NOT modified by, this record:

### Genericity (G-DEC)

| Decision | Selected Option | Status |
|----------|----------------|--------|
| G-DEC-1 | C — Entitlement Unit Type configurable per Group | UNCHANGED |
| G-DEC-2 | B — Entitlement Unit Quantity configurable per Group | UNCHANGED |
| G-DEC-3 | A — Financial Basis as governed cross-BC concept | UNCHANGED |
| G-DEC-4 | B — Group owns Amount + Unit Type + Unit Quantity; metadata separate | UNCHANGED |
| G-DEC-5 | A — Effective-dated + Versioned | UNCHANGED |

### Proportional Calculation (PC-DEC)

| Decision | Selected Option | Status |
|----------|----------------|--------|
| PC-DEC-1 | C — CONFIGURABLE-PER-INSTITUTION | UNCHANGED |
| PC-DEC-2 | B — COMPATIBLE WITH SD-026-C UNDER GOVERNED INSTITUTIONAL CONFIGURATION | UNCHANGED |
| PC-DEC-3 | FLOOR-WITH-MONETARY-REMAINDER | UNCHANGED |
| PC-DEC-4 | D — NO MINIMUM PAYMENT THRESHOLD | UNCHANGED |

### Partial Payment (PP-DEC)

| Decision | Selected Option | Status |
|----------|----------------|--------|
| PP-DEC-1 | MODEL-C — FINANCIAL FACT | UNCHANGED |
| PP-DEC-2 | C — GOVERNED SUFFICIENCY PREDICATE | UNCHANGED |
| PP-DEC-3 | C — GOVERNED FINANCIAL CONTRIBUTION FACT | UNCHANGED |

### SD-026-C

| Decision | Meaning | Status |
|----------|---------|--------|
| SD-026-C | Payment amount does NOT universally and automatically derive entitlement/session count | UNCHANGED |

**SD-026-C preservation note:** SD-026-C remains authoritative. PC-DEC-2 remains authoritative. Institutionally governed proportional calculation (PC-DEC-1, PC-DEC-2, PC-DEC-3) is not prohibited by SD-026-C. SD-026-D-2's reference to "proportional calculation where institutionally enabled" is consistent with PC-DEC-1 and PC-DEC-2.

### Decision 0

| Decision | Selection | Status |
|----------|-----------|--------|
| I-004 Decision 0 | PATH B — SELECTED (2026-09-20) | UNCHANGED |

---

## 9. Non-Decisions

This record explicitly preserves the following as NOT DECIDED:

### Sufficiency Governance

| Non-Decision | Status |
|-------------|--------|
| Sufficiency Predicate exact definition | NOT DECIDED — BLOCKED (awaiting sufficiency governance) |
| I-004 Decision 1 (Sufficiency Predicate) | NOT DECIDED — BLOCKED by this governance |
| Invoice-state role in Sufficiency Predicate (beyond CANCELLED disqualification) | NOT DECIDED |
| Payment-amount role in Sufficiency Predicate | NOT DECIDED |
| Group configuration role in Sufficiency Predicate | NOT DECIDED |

### Payment Allocation

| Non-Decision | Status |
|-------------|--------|
| MP-2 — Multiple Payment Sufficiency | UNDECIDED |
| MP-3 — Multiple Payment Entitlement Quantity | UNDECIDED |
| MP-4 — Multiple Payment Usability Timing | UNDECIDED |
| Complete Payment Allocation policy | NOT DECIDED — SD-026-D-3 establishes allocation-driven principle only |
| Monetary remainder storage/ownership mechanism | NOT DECIDED — PC-DEC-3 establishes remainder preservation; storage mechanism pending |

### Partial Payment Behaviors

| Non-Decision | Status |
|-------------|--------|
| Threshold/cap behavior | NOT DECIDED |
| Overpayment behavior | NOT DECIDED |
| Prepayment behavior | NOT DECIDED |
| Multi-period allocation behavior | NOT DECIDED |

### Other SD-026-D Sub-Cases

| Non-Decision | Status |
|-------------|--------|
| Discount → entitlement effect | DEFERRED — separate future governance |
| Refund → entitlement effect | DEFERRED — separate future governance |
| Reversal → entitlement effect | DEFERRED — separate future governance |
| Cancellation effect beyond D-4 disqualifying condition | DEFERRED — separate future governance |
| Multi-period prepayment quantity/allocation | DEFERRED — separate future governance |
| Bonus entitlement path | DEFERRED — separate future governance |
| Trial entitlement path | DEFERRED — separate future governance |
| Manual entitlement path | DEFERRED — separate future governance |

### Implementation

| Non-Decision | Status |
|-------------|--------|
| I-004 implementation authorization | NOT GRANTED |
| Any code modification | NOT AUTHORIZED |
| Any test modification | NOT AUTHORIZED |
| Any migration modification | NOT AUTHORIZED |

### Governance Artifact Preservation

| Non-Decision | Status |
|-------------|--------|
| Changes to ADR-035 (Finance owns monetary truth) | NOT PERMITTED (FROZEN) |
| Changes to ADR-046 (Enrollment owns LessonEntitlement) | NOT PERMITTED (RATIFIED) |
| Changes to ADR-047 (Enrollment applies fee → entitlement mapping) | NOT PERMITTED (RATIFIED) |
| Changes to Gate 1 | NOT PERMITTED (APPROVED) |
| Changes to Integration Contract Governance | NOT PERMITTED (APPROVED) |
| Changes to I-004 Decision 0 (PATH B) | NOT PERMITTED (SELECTED) |

---

## 10. Consistency Verification

### 10.1 SD-026-C Compatibility

| Decision | SD-026-C Compatible? | Verification |
|----------|---------------------|--------------|
| SD-026-D-1 (Accumulated Contribution) | ✅ YES | Accumulation does not derive entitlement count from payment |
| SD-026-D-2 (Contribution-First Calculation) | ✅ YES | Calculation is Enrollment's entitlement policy; does not derive count from payment |
| SD-026-D-3 (Allocation-Driven) | ✅ YES | Allocation is monetary truth; does not derive entitlement count from payment |
| SD-026-D-4 (Disqualifying Condition Only) | ✅ YES | Invoice state as disqualifying condition does not derive count from payment |
| SD-026-D / MP-1 (Cumulative Contribution) | ✅ YES | Cumulative contribution evaluation does not derive count from payment |

**SD-026-C remains unchanged:** Payment amount does NOT universally and automatically derive entitlement/session count. The calculation belongs to Enrollment entitlement policy, not Finance.

### 10.2 PC-DEC Compatibility

| Decision | PC-DEC Compatible? | Verification |
|----------|-------------------|--------------|
| SD-026-D-1 | ✅ YES | Accumulated contribution is consistent with configurable proportional calculation |
| SD-026-D-2 | ✅ YES | Contribution-first calculation with proportional calculation where institutionally enabled is consistent with PC-DEC-1 |
| SD-026-D-3 | ✅ YES | Allocation-driven is consistent with PC-DEC-1..4 |
| SD-026-D-4 | ✅ YES | Disqualifying condition only is consistent with no minimum threshold (PC-DEC-4) |
| SD-026-D / MP-1 | ✅ YES | Cumulative contribution is consistent with PC-DEC-1..4 |

**PC-DEC-3 verification:** Floor-with-Monetary-Remainder remains unchanged. SD-026-D-2's proportional calculation reference is consistent with PC-DEC-3.

**PC-DEC-4 verification:** No Minimum Payment Threshold remains unchanged. SD-026-D-4's disqualifying condition (CANCELLED only) is consistent with no minimum threshold. "No minimum threshold" does NOT mean "every payment is sufficient" — it means there is no minimum payment amount below which payment is categorically excluded from entitlement evaluation.

### 10.3 PP-DEC Compatibility

| Decision | PP-DEC Compatible? | Verification |
|----------|-------------------|--------------|
| SD-026-D-1 | ✅ YES | Accumulated contribution as financial fact is consistent with PP-DEC-1 (Model-C) |
| SD-026-D-2 | ✅ YES | Contribution-first calculation independent of sufficiency is consistent with PP-DEC-2 (governed sufficiency predicate) |
| SD-026-D-3 | ✅ YES | Allocation-driven is consistent with PP-DEC-3 (governed financial contribution fact) |
| SD-026-D-4 | ✅ YES | Disqualifying condition only is consistent with PP-DEC-2 (sufficiency remains governed by Enrollment) |
| SD-026-D / MP-1 | ✅ YES | Cumulative contribution is consistent with PP-DEC-1..3 |

### 10.4 Cross-Decision Consistency Matrix

| Pair | Consistent? | Notes |
|------|-------------|-------|
| SD-026-D-1 vs SD-026-D-2 | ✅ YES | Accumulated contribution (D-1) is the input to contribution-first calculation (D-2) |
| SD-026-D-1 vs SD-026-D-3 | ✅ YES | Accumulated contribution (D-1) operates on allocated contributions (D-3) |
| SD-026-D-1 vs SD-026-D-4 | ✅ YES | Accumulated contribution (D-1) does not conflict with CANCELLED as disqualifying condition (D-4) |
| SD-026-D-1 vs MP-1 | ✅ YES | Accumulated contribution (D-1) and cumulative contribution (MP-1) are consistent — MP-1 specifies accumulation across multiple payments |
| SD-026-D-2 vs SD-026-D-4 | ✅ YES | Contribution-first calculation (D-2) is independent of sufficiency; disqualifying condition (D-4) is a separate financial fact |
| SD-026-D-2 vs MP-1 | ✅ YES | Contribution-first calculation (D-2) evaluates the cumulative contribution (MP-1) |
| SD-026-D-3 vs MP-1 | ✅ YES | Allocation-driven (D-3) establishes the allocation; MP-1 establishes accumulation of allocated contributions |
| SD-026-D-4 vs MP-1 | ✅ YES | Disqualifying condition (D-4) and cumulative contribution (MP-1) are independent governance dimensions |

---

## 11. Interaction with Sufficiency Governance

### What SD-026-D Resolution Unlocks

With SD-026-D decisions now recorded, the Sufficiency Predicate (I-004 Decision 1) can incorporate these governance results:

- Partial payment creates a governed financial contribution (D-1)
- Accumulated contribution may be evaluated by Enrollment's entitlement policy (D-2)
- Allocation-driven evaluation applies (D-3)
- Invoice state CANCELLED is a disqualifying condition (D-4)
- Multiple payments to the same Financial Basis are accumulated (MP-1)

### What SD-026-D Resolution Does NOT Automatically Resolve

- The exact Sufficiency Predicate definition (I-004 Decision 1)
- MP-2 (Multiple Payment Sufficiency)
- MP-3 (Multiple Payment Entitlement Quantity)
- MP-4 (Multiple Payment Usability Timing)
- Complete Payment Allocation policy
- Other SD-026-D sub-cases (discount, refund, reversal, cancellation beyond D-4, multi-period prepayment, bonus/trial/manual)
- Implementation authorization

---

## 12. Implementation Status

| Element | Status |
|---------|--------|
| Source code | UNCHANGED |
| Tests | UNCHANGED |
| Database migrations | UNCHANGED |
| Implementation authorization | NOT AUTHORIZED |
| Implementation implied by these decisions | NO — governance decisions do not imply implementation |

**No code was modified, no tests were modified, no migrations were modified, and no implementation was performed or authorized by the recording of these governance decisions.**

---

## 13. Final Status

| Element | Status |
|---------|--------|
| SD-026-D-1 | **C — ACCUMULATED CONTRIBUTION** (SELECTED / CLOSED) |
| SD-026-D-2 | **D — CONTRIBUTION-FIRST, SUFFICIENCY-INDEPENDENT CALCULATION** (SELECTED / CLOSED) |
| SD-026-D-3 | **D — ALLOCATION-DRIVEN** (SELECTED / CLOSED) |
| SD-026-D-4 / Q3 | **B — DISQUALIFYING CONDITION ONLY** (SELECTED / CLOSED) |
| SD-026-D / MP-1 | **B — CUMULATIVE CONTRIBUTION** (SELECTED / CLOSED) |
| Decision 0 | PATH B — SELECTED (2026-09-20) — UNCHANGED |
| SD-026-C | RATIFIED — UNCHANGED |
| PC-DEC-1..4 | RATIFIED — UNCHANGED |
| PP-DEC-1..3 | RATIFIED — UNCHANGED |
| G-DEC-1..5 | RATIFIED — UNCHANGED |
| Sufficiency Predicate | BLOCKED — awaiting sufficiency governance |
| MP-2 | UNDECIDED |
| MP-3 | UNDECIDED |
| MP-4 | UNDECIDED |
| I-004 Implementation | NOT AUTHORIZED |
| Source code | UNCHANGED |
| Tests | UNCHANGED |
| Migrations | UNCHANGED |

---

## 14. Traceability

### 14.1 Decision Provenance Chain

```
EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md (RATIFIED / ESTABLISHED 2026-09-15)
    ↓
Project Owner = Operative Architecture Authority
    ↓
I-004 Decision 0 = PATH B (SELECTED 2026-09-20)
    ↓
I-004 SD-026-D Partial Payment Governance Proposal (Revision 1.0)
    ↓
Project Owner governance decision process
    ↓
SD-026-D-1..D-4, MP-1 (SELECTED / CLOSED)
    ↓
THIS DOCUMENT (Revision 1.0 — records decisions already made)
    ↓
Sufficiency Predicate / I-004 Decision 1 (BLOCKED — next governance step)
```

### 14.2 Cross-References

| Document | Path | Relationship |
|----------|------|--------------|
| Governance Authority Decision | `EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md` | Authority basis |
| SD-026-D Partial Payment Governance Proposal | `I-004_SD026-D_PARTIAL_PAYMENT_GOVERNANCE_PROPOSAL.md` | Source proposal |
| I-004 Decision 0 | `I-004_DECISION_0.md` | Prerequisite decision (PATH B) |
| I-004 Decision 0 Board Decision | `I-004_DECISION_0_BOARD_DECISION.md` | Historical board decision record |
| I-004 GDEC Ratification Decision | `I-004_GDEC_RATIFICATION_DECISION.md` | G-DEC-1..5 ratification |
| I-004 PC + PP Governance Consistency Review | `I-004_PC_PP_GOVERNANCE_CONSISTENCY_REVIEW.md` | Consistency verification |
| ADR-035 | — | Finance owns monetary truth (FROZEN) |
| ADR-046 | — | Enrollment owns LessonEntitlement (RATIFIED) |
| ADR-047 | — | Enrollment applies fee → entitlement mapping (RATIFIED) |
| SD-026-C | — | Payment amount does not derive session count (RATIFIED) |

---

**Document version:** 1.1
**Author:** Governance documentation (records decisions already selected by Project Owner)
**Date:** 2026-09-20 (original); 2026-09-21 (D-4 clarification)
**Status:** DECIDED — FIVE DECISIONS RECORDED
**Decision Authority:** Project Owner — Operative Architecture Authority
**Authority Basis:** `backend/governance/EDUNOVA_GOVERNANCE_AUTHORITY_DECISION.md`
**Implementation Authorization:** NOT AUTHORIZED
**Next action:** Proceed to Sufficiency Predicate governance (I-004 Decision 1) incorporating these SD-026-D decisions.
