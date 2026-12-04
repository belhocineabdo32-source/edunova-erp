# Study Dues — Integration Contract Governance Decision Proposal

---

## 1. Document Control

| Field | Value |
|---|---|
| Document Type | Governance — Board Decision Proposal |
| Date | 2026-09-14 |
| Status | BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL |
| Mode | GOVERNANCE DECISION ONLY — NO IMPLEMENTATION |
| Target | Architecture Board |
| Prerequisites | ADR-046 (RATIFIED), ADR-047 (RATIFIED), Gate 1 (APPROVED), STUDY_DUES_INTEGRATION_CONTRACT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_BUSINESS_TRUTH.md |

**This document does NOT modify any existing ADR or governance document. It does NOT define technical integration mechanisms.**

---

## 2. Executive Summary

Gate 1 has been approved: "Finance establishes authoritative financial facts. Enrollment determines entitlement state according to governed rules."

The Integration Contract Governance Analysis has identified the cross-boundary relationships, invariants, failure scenarios, and decision surface. This proposal converts that analysis into explicit **business-level contract decisions** for Architecture Board approval.

Three integration contracts are analyzed:

1. **Finance → Enrollment:** Financial fact propagation for entitlement evaluation/creation
2. **Attendance → Enrollment:** Attendance fact propagation for entitlement consumption evaluation
3. **Enrollment → Finance:** Entitlement-related information for financial views (evaluated; relationship not required for V1 governance)

For each contract, this proposal answers the existing Board Questions, classifies decisions into three levels (Already Ratified / Board Decision Required Now / Downstream), and recommends governance positions supported by existing business truth and ratified ADRs.

**No implementation is authorized. No technical mechanisms are defined.**

---

## 3. Governance Prerequisites

The following governance decisions are prerequisites for this proposal. They are NOT reopened.

### 3.1 Level 1 — Already Ratified

| Decision | Source | Status |
|---|---|---|
| Enrollment owns Lesson Entitlement and its lifecycle | ADR-046 | RATIFIED |
| Fee → entitlement mapping rule (Group input, Enrollment rule, no universal formula) | ADR-047 (SD-026-A/B/C) | RATIFIED |
| SD-026-D deferred sub-cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual) | ADR-047 | APPROVED DEFERMENT |
| Finance owns monetary truth | ADR-035 | FROZEN |
| Finance owns FinancialContract, Invoice, Payment, Refund | ADR-035 | FROZEN |
| Enrollment owns enrollment lifecycle, group assignment, subject enrollment | ADR-029 | APPROVED |
| Attendance owns attendance records and statuses | ADR-032 | APPROVED |
| Group owns operational pricing and session configuration | ADR-044 | RATIFIED |
| Books owns book catalog, book configuration, operational purchase history | ADR-044 | RATIFIED |
| Gate 1: Finance establishes authoritative financial facts; Enrollment determines entitlement state | Gate 1 Board Decision | APPROVED |
| Financial obligation anchored to enrollment | SD-005, ADR-035 | RATIFIED |
| Payment creates lesson entitlement (business trigger) | SD-012 | CONFIRMED |
| Prepayment is allowed and creates entitlement | SD-009, SD-019 | CONFIRMED |
| Entitlement scoped to subject enrollment | SD-013, SD-014 | CONFIRMED |
| Financial debt does not automatically block attendance | SD-028 | CONFIRMED |
| Student ≠ Payer | SD-036, ADR-037 | RATIFIED |
| Guardian ≠ Billing Account | SD-037, ADR-037 | RATIFIED |
| Group change transfers entitlement | SD-031 | CONFIRMED |
| Subject change transfers applicable entitlement | SD-033 | CONFIRMED |
| Carry-over exists and crosses periods | SD-022, SD-023 | CONFIRMED |
| PRESENT/LATE consume entitlement | SD-015 | CONFIRMED |
| EXCUSED preserves entitlement | SD-016 | CONFIRMED |

### 3.2 Cross-Cutting Invariants (Preserved)

| Invariant | Source |
|---|---|
| Each concept has exactly one owner | DDD principle |
| No duplicate sources of truth | Architectural invariant |
| Financial debt does not automatically block attendance | SD-028 |

---

## 4. Integration Contract Governance Scope

### 4.1 What This Document Decides

Business-level semantics of the cross-boundary integration contracts:

- Which business facts must cross boundaries
- Which BC is the authoritative source for each fact
- What business invariant each contract protects
- Business-level identity/correlation requirements
- Business-level ordering requirements where they constitute invariants
- Business-level correction semantics
- Business-level consistency expectations where they constitute invariants
- Business-level failure/recovery governance

### 4.2 What This Document Does NOT Decide

| Category | Items |
|---|---|
| Technical mechanism | Events, commands, APIs, message payloads, schemas |
| Infrastructure | Broker, Outbox/Inbox, retry, idempotency implementation |
| Architecture | Sync/async, transaction choreography, consistency model implementation |
| Implementation | Database schema, aggregate structure, repository design, code |
| Authorization | No implementation authorization is granted |

### 4.3 Three-Level Classification

Every decision item is classified into one of three levels:

| Level | Meaning |
|---|---|
| **LEVEL 1 — ALREADY RATIFIED** | Existing ADR/business decision. Not reopened. |
| **LEVEL 2 — BOARD DECISION REQUIRED NOW** | Business semantics necessary for the integration contract. |
| **LEVEL 3 — DOWNSTREAM / NOT DECIDED HERE** | Technical mechanism or unresolved business case. Separate governance gate or implementation design. |

---

## 5. Contract 1 — Finance → Enrollment

### 5.1 Purpose

Finance establishes authoritative financial facts. Enrollment needs to receive these facts to evaluate and create entitlement according to the ratified entitlement-creation rule (ADR-047).

### 5.2 Question Q1: What Finance Fact Is Sufficient to Permit Standard Paid Entitlement Creation?

#### 5.2.1 What Is Already Decided

| Aspect | Decision | Source | Level |
|---|---|---|---|
| Finance is the authoritative source for payment facts | Finance owns monetary truth | ADR-035 (FROZEN) | LEVEL 1 |
| Finance establishes the authoritative financial basis | Gate 1 principle | Gate 1 (APPROVED) | LEVEL 1 |
| Enrollment owns and applies the entitlement-creation rule | Fee → entitlement mapping | ADR-047 A1 (RATIFIED) | LEVEL 1 |
| Group provides session-configuration input | Fee → entitlement mapping | ADR-047 A1 (RATIFIED) | LEVEL 1 |
| Payment amount confirms financial basis; does NOT derive session count | Fee → entitlement mapping | ADR-047 C1 (RATIFIED) | LEVEL 1 |
| No universal price → session formula exists | Fee → entitlement mapping | ADR-047 B1 (RATIFIED) | LEVEL 1 |
| Standard paid entitlement requires an authoritative financial basis | Fee → entitlement mapping | ADR-047, SD-012 | LEVEL 1 |
| Non-standard paths (bonus, trial, manual) are deferred | Deferred sub-cases | ADR-047 D1 | LEVEL 1 |

#### 5.2.2 What Requires Board Decision Now

| Question | Recommended Position | Level |
|---|---|---|
| Which Finance facts must be available to Enrollment for standard paid entitlement creation? | **Payment existence** (a valid payment has been recorded against an invoice associated with the enrollment via FinancialContract) and **invoice state** (the invoice is not CANCELLED) | LEVEL 2 |
| What is the semantic meaning of the financial fact as received by Enrollment? | The fact conveys: (a) a payment exists, (b) the payment is associated with a specific enrollment, (c) the invoice state is not CANCELLED. It does NOT convey: payment amount as a session-count determinant. | LEVEL 2 |
| When does the fact become relevant? | When a payment is recorded or modified in Finance against an invoice associated with the enrollment. | LEVEL 2 |

#### 5.2.3 What Remains Downstream / Not Decided Here

| Question | Status | Reason |
|---|---|---|
| What is the exact sufficiency condition for partial payment? | DEFERRED (SD-026-D) | Requires future governance |
| What is the entitlement quantity from prepayment? | DEFERRED (SD-026-D) | Requires future governance |
| How does refund affect entitlement? | DEFERRED | Requires integration contract governance |
| How does reversal affect entitlement? | DEFERRED | Requires future governance |
| How does invoice cancellation affect entitlement? | DEFERRED | Requires future governance |
| What is the exact propagation mechanism? | LEVEL 3 | Technical implementation design |
| What is the consistency model? | LEVEL 3 | Technical architecture decision |
| What is the retry/failure behavior? | LEVEL 3 | Technical implementation design |

#### 5.2.4 Recommended Governance Position

**For the standard paid entitlement path:**

Finance provides the authoritative financial facts required for Enrollment to evaluate whether the governed entitlement-creation condition is satisfied.

The relevant financial facts include payment existence, the association to the applicable enrollment, and the applicable invoice financial state.

These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition.

The exact semantic condition under which the financial basis is considered sufficient for standard paid entitlement creation remains subject to separate governance and must not be inferred from payment existence, invoice state, or payment amount alone.

**Non-standard paths are unaffected.** This position does not resolve or prohibit separately governed non-standard entitlement paths (bonus, trial/free, manual adjustment), which remain deferred under ADR-047 SD-026-D.

**No numeric threshold is introduced.** No payment amount minimum is established. ADR-047 B1 (no universal price → session formula) is preserved.

### 5.3 Identity / Correlation for Contract 1

| Requirement | Status | Level |
|---|---|---|
| Enrollment identity must be available to Finance (already exists: FinancialContract.enrollment_id) | LEVEL 1 — Already exists per ADR-035 | LEVEL 1 |
| Payment → Invoice → FinancialContract → Enrollment correlation chain | LEVEL 1 — Already exists per ADR-035 | LEVEL 1 |
| Subject enrollment identity (if entitlement is per-subject) | Business-level requirement: the financial fact must identify which enrollment it pertains to. The existing FinancialContract.enrollment_id is the correlation identity. | LEVEL 2 |
| Payment identity (for traceability) | Business-level requirement: the financial fact should carry enough identity for Enrollment to trace it back to Finance. The payment identity exists within Finance; the integration contract must convey that a payment exists, not the internal Finance aggregate identity. | LEVEL 2 |

### 5.4 Ordering for Contract 1

| Requirement | Status | Level |
|---|---|---|
| Must payment facts arrive before entitlement can be created? | **Yes** — for the standard paid path, the financial fact must exist before entitlement creation. This is a business invariant (SD-012, ADR-047). | LEVEL 2 |
| Must earlier payment facts arrive before later ones? | Not a business invariant for V1 (single payment per enrollment). When multiple payments are introduced (Billing Account), ordering may become relevant — deferred. | LEVEL 3 |
| Must corrections (refund, reversal) arrive in order relative to the original payment? | DEFERRED — refund/reversal semantics are not yet governed. | LEVEL 3 |

### 5.5 Duplicate Semantics for Contract 1

| Requirement | Status | Level |
|---|---|---|
| Duplicate payment facts must not create duplicate financial truth | Business invariant (ADR-035) — Finance preserves this at the recording layer | LEVEL 1 |
| Duplicate financial fact propagation must not cause duplicate entitlement creation | Business invariant — Enrollment must process idempotently. The same financial fact reaching Enrollment twice must not create two entitlements. | LEVEL 2 |
| Exact idempotency mechanism | LEVEL 3 — Technical implementation design |

### 5.6 Correction Semantics for Contract 1

| Scenario | Business Governance Position | Level |
|---|---|---|
| Payment reversal | DEFERRED — requires future governance (not yet governed) | DEFERRED |
| Refund | DEFERRED — requires future integration contract governance (ADR-040 refund ownership is ratified; entitlement effect is not) | DEFERRED |
| Invoice cancellation | DEFERRED — requires future governance | DEFERRED |

---

## 6. Contract 2 — Attendance → Enrollment

### 6.1 Purpose

Attendance records student attendance facts. Enrollment needs to receive these facts to evaluate entitlement consumption.

### 6.2 Question Q2: What Attendance Fact Is Sufficient to Cause Entitlement Consumption?

#### 6.2.1 What Is Already Decided

| Aspect | Decision | Source | Level |
|---|---|---|---|
| Attendance owns attendance records and statuses | Attendance ownership | ADR-032 (APPROVED) | LEVEL 1 |
| Enrollment owns entitlement consumption decision | Entitlement ownership | ADR-046 (RATIFIED) | LEVEL 1 |
| PRESENT/LATE consume entitlement | Consumption rule | SD-015 (CONFIRMED) | LEVEL 1 |
| EXCUSED preserves entitlement | Preservation rule | SD-016 (CONFIRMED) | LEVEL 1 |
| ABSENT does NOT consume entitlement (absence is not consumption) | Business truth | SD-015 (CONFIRMED) | LEVEL 1 |
| Financial debt does not automatically block attendance | Boundary invariant | SD-028 (CONFIRMED) | LEVEL 1 |

#### 6.2.2 What Requires Board Decision Now

| Question | Recommended Position | Level |
|---|---|---|
| Which Attendance facts must be available to Enrollment for consumption evaluation? | **The attendance status** (PRESENT / LATE / ABSENT / EXCUSED), **the learning session identity**, and **the enrollment identity** (or subject enrollment identity). The attendance status alone is the business trigger; the session and enrollment identities provide the necessary context. | LEVEL 2 |
| What is the semantic meaning of the attendance fact? | The fact conveys: a specific student was recorded with a specific attendance status for a specific learning session within a specific enrollment context. | LEVEL 2 |
| Does the attendance fact require session context? | **Yes.** Consumption is scoped to the subject enrollment (SD-013, SD-014). The session provides the context; the enrollment provides the scope. | LEVEL 2 |

#### 6.2.3 What Remains Downstream / Not Decided Here

| Question | Status | Reason |
|---|---|---|
| What is the exact propagation mechanism? | LEVEL 3 | Technical implementation design |
| What is the consistency model? | LEVEL 3 | Technical architecture decision |
| What is the retry/failure behavior? | LEVEL 3 | Technical implementation design |

### 6.3 SD-017 — Unjustified ABSENT

**SD-017 remains OPEN.** The business rule for how unjustified ABSENT affects entitlement is NOT decided by this proposal. This proposal does NOT resolve SD-017.

The existing business truth states ABSENT does not consume entitlement (SD-015). Whether unjustified ABSENT has any other entitlement consequence (e.g., a penalty, a reduction, a different rule) is a separate governance question that remains OPEN.

### 6.4 Identity / Correlation for Contract 2

| Requirement | Status | Level |
|---|---|---|
| Enrollment identity | Business-level requirement: the attendance fact must identify which enrollment it pertains to | LEVEL 2 |
| Subject enrollment identity | Business-level requirement: consumption is per-subject (SD-013, SD-014); the attendance fact must identify the subject enrollment | LEVEL 2 |
| Learning session identity | Business-level requirement: the attendance fact must identify which session was attended | LEVEL 2 |

### 6.5 Ordering for Contract 2

| Requirement | Status | Level |
|---|---|---|
| Must attendance facts arrive in session order? | Not a strict business invariant — a student attending session 5 before session 3 can be recorded in any order. However, corrections must reference the correct session. | LEVEL 3 |
| Must corrections arrive after the original fact? | Business-level requirement: a correction must reference an existing attendance fact. The ordering of correction arrival relative to the original is a technical concern. | LEVEL 2 (business requirement) / LEVEL 3 (technical ordering) |

### 6.6 Duplicate Semantics for Contract 2

| Requirement | Status | Level |
|---|---|---|
| Duplicate attendance facts must not cause duplicate entitlement consumption | Business invariant (SD-015 implicit) — Enrollment must process idempotently | LEVEL 2 |
| Attendance must preserve attendance-record idempotency | Business invariant (ADR-032) — Attendance owns record idempotency | LEVEL 1 |

### 6.7 Correction Semantics for Contract 2 — Question Q3

#### 6.7.1 What Is Already Decided

- EXCUSED preserves entitlement (SD-016) — if a PRESENT/LATE status is corrected to EXCUSED, the previously consumed entitlement must be restored
- Corrections must not permanently destroy valid entitlement (integration invariant)

#### 6.7.2 Business-Level Correction Position

| Aspect | Position | Level |
|---|---|---|
| A corrected attendance state must supersede the previously applicable attendance state for the same learning session and enrollment | Business correction invariant | LEVEL 2 |
| The entitlement consequence must reflect the corrected attendance state | Business correction invariant | LEVEL 2 |
| A correction from PRESENT/LATE to EXCUSED requires entitlement restoration | Business invariant (SD-016) | LEVEL 1 |
| A correction from EXCUSED to PRESENT/LATE requires entitlement consumption | Business invariant (SD-015, inverse of SD-016) | LEVEL 1 |
| The exact mechanism of correction propagation (new fact vs. update vs. compensation) | LEVEL 3 | Technical implementation design |
| Whether corrections carry sequence/version information | LEVEL 3 | Technical implementation design |

#### 6.7.3 Recommended Governance Position

A corrected attendance state must supersede the previously applicable attendance state for the same learning session and enrollment, and the entitlement consequence must reflect the corrected attendance state.

Enrollment processes the correction by evaluating the entitlement consequence of the corrected status against the previously applied consequence. If the correction reverses a consumption-triggering status (PRESENT/LATE → EXCUSED), entitlement is restored. If the correction applies a consumption-triggering status (EXCUSED → PRESENT/LATE), entitlement is consumed.

This preserves all existing invariants without prescribing technical mechanisms.

---

## 7. Contract 3 — Enrollment → Finance (Evaluated)

### 7.1 Evaluation

The Integration Contract Governance Analysis identified a potential Enrollment → Finance relationship: "Entitlement exists and has a balance (informational only — Finance does not consume this for monetary truth)."

### 7.2 Analysis

| Question | Assessment |
|---|---|
| Does Finance need entitlement information for monetary truth? | **No.** Finance owns monetary truth (ADR-035). Entitlement information does not affect financial obligations, payment recording, or invoice state. |
| Does Finance need entitlement information for any other governance purpose? | **Not for V1.** Potential future uses: reporting, UI display of entitlement alongside financial data. These are presentation concerns, not integration contract invariants. |
| Does a Finance → Enrollment integration contract require a reciprocal Enrollment → Finance contract? | **No.** The Finance → Enrollment contract is unidirectional at the governance level. Finance provides financial facts; Enrollment consumes them. There is no governance invariant that requires Enrollment to provide entitlement facts back to Finance. |

### 7.3 Recommended Position

**Contract 3 (Enrollment → Finance) is NOT required for V1 governance.**

Enrollment does not need to propagate entitlement facts to Finance as part of the integration contract governance. Any future requirement for Finance to display entitlement information (e.g., in reporting or UI) is a presentation-layer concern that does not affect the integration contract invariants.

If a future governance gate determines that Finance requires entitlement information for a business invariant (not just display), a separate analysis will be required.

---

## 8. Cross-Contract Invariants

The following invariants MUST be preserved across all integration contracts. These are governance-level invariants that any technical implementation must respect:

| # | Invariant | Source | Enforced By |
|---|---|---|---|
| 1 | Finance remains sole owner of monetary truth | ADR-035 | Finance |
| 2 | Enrollment remains sole owner of entitlement truth | ADR-046 | Enrollment |
| 3 | Attendance remains sole owner of attendance truth | ADR-032 | Attendance |
| 4 | PRESENT/LATE consume entitlement | SD-015 | Enrollment (decision) / Attendance (fact) |
| 5 | EXCUSED preserves entitlement | SD-016 | Enrollment (decision) / Attendance (fact) |
| 6 | Group change preserves remaining entitlement as-is | SD-031 | Enrollment (internal) |
| 7 | Subject change transfers applicable entitlement; rule not re-applied | SD-033, ADR-047 | Enrollment (internal) |
| 8 | Financial debt does not automatically block attendance | SD-028 | Finance / Attendance boundary |
| 9 | Duplicate payment must not create duplicate financial truth | ADR-035 | Finance |
| 10 | Duplicate attendance must not create duplicate entitlement consumption | SD-015 (implicit) | Enrollment |
| 11 | Corrections must not permanently destroy valid entitlement | SD-016 | Enrollment |
| 12 | No second source of truth is created | ADR-046 | All BCs |
| 13 | Group provides inputs; Enrollment owns/applies the rule; Finance establishes financial facts | ADR-047 | Group / Enrollment / Finance |
| 14 | No universal mathematical formula converts payment amount to session count | ADR-047 | Finance / Enrollment |
| 15 | Payment amount confirms financial basis; does not mathematically derive session count | ADR-047 | Finance / Enrollment |
| 16 | Entitlement-creation rule is not re-applied on group change | ADR-047 | Enrollment |
| 17 | Entitlement-creation rule is not re-applied on subject change | ADR-047 | Enrollment |
| 18 | Carry-over does not re-run entitlement creation | ADR-047 | Enrollment |
| 19 | For the standard paid path, entitlement creation without an authoritative financial basis must not happen | ADR-047, SD-012 | Enrollment |

---

## 9. Correlation / Business Identity Requirements

### 9.1 Business-Level Correlation Model

The following business-level identities must be available across boundaries:

| Identity | Used In | Business Purpose | Status |
|---|---|---|---|
| **Enrollment identity** | Finance → Enrollment, Attendance → Enrollment | Correlates financial facts and attendance facts to the correct enrollment | Exists (FinancialContract.enrollment_id per ADR-035) |
| **Subject enrollment identity** | Attendance → Enrollment | Consumption is per-subject (SD-013, SD-014); attendance facts must identify the subject enrollment | Business requirement — exact representation is LEVEL 3 |
| **Learning session identity** | Attendance → Enrollment | Attendance facts must identify which session was attended | Business requirement — exact representation is LEVEL 3 |
| **Payment identity** | Finance → Enrollment | Traceability — Enrollment should be able to trace the financial fact back to Finance | Business requirement — payment identity exists within Finance; the integration contract conveys existence, not internal Finance aggregate identity |

### 9.2 Correlation Scope

| Scope | Assessment |
|---|---|
| V1 (one payment, one invoice, one enrollment) | Existing FinancialContract.enrollment_id is sufficient |
| Future (Billing Account, multiple enrollments) | Correlation may need expansion — deferred to Billing Account governance |

### 9.3 What Is NOT Prescribed

- Database column names or types
- UUID formats
- Payload structures
- Schema definitions
- Internal BC aggregate identifiers

---

## 10. Ordering Semantics

### 10.1 Business-Level Ordering Requirements

| Requirement | Classification | Level |
|---|---|---|
| Financial fact must exist before standard paid entitlement can be created | Business invariant (SD-012, ADR-047) | LEVEL 2 |
| Attendance fact must exist before entitlement can be consumed | Business invariant (SD-015) | LEVEL 2 |
| Corrections must reference an existing attendance fact | Business requirement | LEVEL 2 |
| Earlier payment facts must arrive before later ones | Not a business invariant for V1 | LEVEL 3 |
| Attendance facts must arrive in session order | Not a business invariant | LEVEL 3 |
| Corrections must identify the applicable attendance state for the same learning session and enrollment | Business requirement; technical arrival ordering remains a downstream concern | LEVEL 2 (business requirement) / LEVEL 3 (technical ordering) |

### 10.2 What Is NOT Prescribed

- Message ordering guarantees
- Sequence numbers
- Causal ordering
- Total ordering
- Partition ordering

These are technical implementation concerns (LEVEL 3).

---

## 11. Correction and Duplicate Semantics

### 11.1 Correction Semantics (Business Level)

| Scenario | Business Position | Level |
|---|---|---|
| PRESENT/LATE corrected to EXCUSED | Entitlement consumed must be restored (SD-016) | LEVEL 1 |
| EXCUSED corrected to PRESENT/LATE | Entitlement must be consumed (SD-015) | LEVEL 1 |
| Duplicate attendance fact for same session + enrollment | Corrected state supersedes previously applicable state; duplicate must not cause duplicate consumption | LEVEL 2 |
| Payment reversal / refund correction | DEFERRED — requires future governance | DEFERRED |
| Invoice cancellation correction | DEFERRED — requires future governance | DEFERRED |

### 11.2 Duplicate Semantics (Business Level)

| Scenario | Business Position | Level |
|---|---|---|
| Duplicate payment fact reaching Enrollment | Must not create duplicate entitlement (business invariant) | LEVEL 2 |
| Duplicate attendance fact reaching Enrollment | Must not create duplicate consumption (business invariant) | LEVEL 2 |
| Exact idempotency key / deduplication mechanism | LEVEL 3 — Technical implementation design |

---

## 12. Consistency Expectations

### 12.1 Business-Level Consistency Requirements

| Requirement | Classification | Level |
|---|---|---|
| Authoritative facts and their governed consequences must not remain permanently divergent | Business invariant — the integration contract must preserve the invariant that the consumer's governed state ultimately reflects the authoritative source fact | LEVEL 2 |
| For the standard paid path, entitlement creation must not occur without the financial fact being available to Enrollment | Business invariant (SD-012, ADR-047) | LEVEL 2 |
| Attendance consumption must not occur without the attendance fact being available to Enrollment | Business invariant (SD-015) | LEVEL 2 |
| Corrections must be reflected in entitlement state | Business invariant (SD-016) | LEVEL 2 |
| The mechanism, timing, consistency model, and propagation strategy remain downstream technical-design decisions | LEVEL 3 | Technical architecture decision |

### 12.2 What Is NOT Decided Here

| Item | Status |
|---|---|
| Synchronous vs. asynchronous processing | LEVEL 3 |
| Eventual consistency vs. strong consistency technical model | LEVEL 3 |
| Transaction boundaries across BCs | LEVEL 3 |
| Saga / choreography / orchestration | LEVEL 3 |

---

## 13. Failure / Recovery Governance

### 13.1 Business-Level Failure Requirements

| Scenario | Business Requirement | Level |
|---|---|---|
| Financial fact fails to reach Enrollment | Failure to propagate an authoritative cross-boundary fact must not result in permanent divergence between the authoritative source fact and the governed consumer state. The business requirement is preservation of the invariant and recoverability of the governed state. | LEVEL 2 |
| Attendance fact fails to reach Enrollment | Failure to propagate an authoritative cross-boundary fact must not result in permanent divergence between the authoritative source fact and the governed consumer state. The business requirement is preservation of the invariant and recoverability of the governed state. | LEVEL 2 |
| Correction fails to reach Enrollment | Failure to propagate an authoritative cross-boundary fact must not result in permanent divergence between the authoritative source fact and the governed consumer state. The business requirement is preservation of the invariant and recoverability of the governed state. | LEVEL 2 |

### 13.2 What Is NOT Decided Here

| Item | Status |
|---|---|
| Retry strategy | LEVEL 3 |
| Recovery mechanism | LEVEL 3 |
| Delivery guarantees | LEVEL 3 |
| Dead-letter handling | LEVEL 3 |
| Monitoring / alerting | LEVEL 3 |
| Manual recovery path | LEVEL 3 |

---

## 14. Deferred Business Cases

The following cases are explicitly deferred. This proposal does NOT resolve them.

### 14.1 ADR-047 SD-026-D Deferred Cases

| Case | Status | Disposition |
|---|---|---|
| Partial payment → entitlement behavior | DEFERRED (SD-026-D) | Future governance gate |
| Discount → entitlement effect | DEFERRED (SD-026-D) | Future governance gate |
| Refund → entitlement effect | DEFERRED (SD-026-D) | Future integration contract governance |
| Multi-period prepayment allocation | NOT DECIDED (SD-026-D) | Future governance gate |
| Bonus entitlement paths | NOT DECIDED (SD-026-D) | Future governance (non-standard) |
| Trial / free entitlement paths | NOT DECIDED (SD-026-D) | Future governance (non-standard) |
| Manual adjustment paths | NOT DECIDED (SD-026-D) | Future governance (non-standard) |
| Carry-over limits / mechanics (where unresolved) | OPEN | Future governance under Enrollment ownership |
| Minimum payment threshold | OPEN | Future governance |

### 14.2 Other Deferred / Open Cases

| Case | Status | Source |
|---|---|---|
| SD-017 — Unjustified ABSENT behavior | OPEN | STUDY_DUES_BUSINESS_TRUTH.md |
| SD-034 — Subject-change price difference | GOVERNANCE REQUIRED | STUDY_DUES_BUSINESS_TRUTH.md |
| GD-1 — Billing cadence / period mechanics | UNRESOLVED | STUDY_DUES_BUSINESS_TRUTH.md |
| Billing Account | DEFERRED | SD-038 |
| Payment Allocation | DEFERRED | SD-040 |
| Entitlement expiration / validity | NOT DECIDED | — |
| Payment reversal → entitlement effect | DEFERRED | — |
| Invoice cancellation → entitlement effect | DEFERRED | — |
| Multiple subjects from one payment | NOT DECIDED | SD-010 DEFERRED |

---

## 15. ADR vs Technical Design Classification

| Question | Classification | Reason |
|---|---|---|
| Q1: What Finance fact permits entitlement creation? | GOVERNANCE — answered at business level in this proposal | Business semantics of cross-boundary fact |
| Q2: What Attendance fact causes consumption? | GOVERNANCE — answered at business level in this proposal | Business semantics of cross-boundary fact |
| Q3: How are corrections represented? | GOVERNANCE — answered at business level in this proposal | Business semantics of correction |
| Q4: Correlation identities | GOVERNANCE — business-level identity requirements stated | Business requirement for cross-boundary correlation |
| Q5: Ordering requirements | MIXED — business invariants identified (LEVEL 2); technical ordering is LEVEL 3 | Business invariants are governance; message ordering is technical |
| Q6: Duplicate/correction semantics | MIXED — business invariants identified (LEVEL 2); technical deduplication is LEVEL 3 | Business invariants are governance; idempotency keys are technical |
| Q7: Consistency expectations | MIXED — business requirements identified (LEVEL 2); technical consistency model is LEVEL 3 | Business-level consistency/invariant-preservation requirements are governance; the technical consistency model remains LEVEL 3 |
| Q8: Failure semantics | MIXED — business requirement identified (LEVEL 2); retry/recovery is LEVEL 3 | Business-level invariant preservation and recoverability requirements are governance; retry, delivery, and recovery mechanisms remain LEVEL 3 |
| Q9: ADR vs implementation | THIS PROPOSAL answers governance questions; technical questions are LEVEL 3 | See classification throughout |

---

## 16. Board Decision Matrix

| # | Decision Item | Current Status | Recommended Board Decision | Source |
|---|---|---|---|---|
| 1 | Finance establishes authoritative financial facts for standard paid entitlement | ALREADY RATIFIED (Gate 1) | **LEVEL 1 — Already approved** — Finance establishes authoritative financial facts | Gate 1 (APPROVED) |
| 2 | Which business facts are required by Contract 1 (Finance → Enrollment) | MUST BE DECIDED | **APPROVE** — payment existence, enrollment association, applicable invoice financial state | This proposal |
| 3 | Exact sufficiency condition for standard paid entitlement creation | OPEN / NOT DECIDED | **DO NOT APPROVE** — remains subject to separate governance; must not be inferred from this resolution | ADR-047, this proposal |
| 4 | Attendance fact for consumption | MUST BE DECIDED | **APPROVE** — attendance status + session identity + enrollment identity | This proposal |
| 5 | Correction semantics (business level) | MUST BE DECIDED | **APPROVE** — corrected attendance state supersedes previously applicable state; entitlement consequence reflects corrected state | This proposal |
| 6 | Enrollment → Finance contract | NOT REQUIRED | **APPROVE** — not required for V1 governance | This proposal |
| 7 | Business-level correlation identities | SHOULD BE DECIDED | **APPROVE** — enrollment identity (exists), subject enrollment identity, learning session identity | This proposal |
| 8 | Business-level ordering invariants | SHOULD BE DECIDED | **APPROVE** — financial fact must exist before standard paid entitlement creation; attendance fact must exist before consumption | This proposal |
| 9 | Business-level duplicate invariants | SHOULD BE DECIDED | **APPROVE** — duplicate facts must not cause duplicate entitlement/consumption | This proposal |
| 10 | Business-level consistency requirements | NOT YET DECIDED | **APPROVE** — authoritative facts and governed consequences must not remain permanently divergent | This proposal |
| 11 | Business-level failure requirements | NOT YET DECIDED | **APPROVE** — failure to propagate must not result in permanent divergence; invariant preservation and recoverability required | This proposal |
| 12 | SD-017 (unjustified ABSENT) | OPEN | **DEFER** — separate governance gate | SD-017 |
| 13 | SD-026-D deferred sub-cases | DEFERRED | **DEFER** — preserved as-is | ADR-047 |
| 14 | SD-034 (price-difference) | GOVERNANCE REQUIRED | **DEFER** — separate governance track | SD-034 |
| 15 | GD-1 (billing cadence) | UNRESOLVED | **DEFER** — separate governance gate | GD-1 |
| 16 | Billing Account | DEFERRED | **DEFER** — preserved as-is | SD-038 |
| 17 | Payment Allocation | DEFERRED | **DEFER** — preserved as-is | SD-040 |
| 18 | Technical propagation mechanism | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |
| 19 | Consistency model (technical) | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |
| 20 | Retry/failure mechanism | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |
| 21 | Idempotency implementation | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |
| 22 | Database schema / aggregate structure | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |
| 23 | API / event / command design | NOT DECIDED | **DOWNSTREAM** — Technical Design | — |

---

## 17. Options Considered

### Option A — Define Only Business-Level Semantics, Defer All Technical Questions

**Description:** Approve only the business-level contract semantics (what facts cross, who owns them, what invariants they protect). Defer all technical questions (mechanism, consistency model, retry, idempotency) to Technical Design.

**Assessment:** This is the recommended approach. It answers the Board Questions at the governance level without prescribing technical mechanisms.

### Option B — Define Business Semantics and Choose Sync/Async

**Description:** Approve business-level semantics AND make a governance-level decision on synchronous vs. asynchronous processing.

**Assessment:** Not recommended. Sync/async is a technical architecture decision, not a business governance decision. The business requires preservation of the invariant that authoritative facts and their governed consequences must not remain permanently divergent; the mechanism for achieving this is a technical concern.

### Option C — Define Full Integration Contract Including Payloads

**Description:** Approve business-level semantics AND define message payloads, schemas, and event structures.

**Assessment:** Not recommended. This would cross the governance/implementation boundary. Payload design is a technical concern that depends on implementation choices.

### Option D — Defer All Integration Contract Decisions

**Description:** Do not decide anything now; defer all questions to a future governance gate.

**Assessment:** Not recommended. The governance analysis is complete. The Board Questions have clear answers supported by existing business truth and ratified ADRs. Deferring would create unnecessary governance delay.

---

## 18. Recommended Governance Position

**Option A is recommended.**

The Board should approve the business-level integration contract semantics as defined in this proposal. This answers the Board Questions from the Integration Contract Governance Analysis without prescribing technical mechanisms.

The recommended position:

1. **Finance → Enrollment:** Finance supplies the authoritative financial facts required by Enrollment to evaluate the governed entitlement-creation condition. The exact sufficiency condition remains subject to future governance. Enrollment applies the ADR-047 entitlement-creation rule.
2. **Attendance → Enrollment:** Attendance status + session identity + enrollment identity is the attendance fact for consumption. PRESENT/LATE consume; EXCUSED preserves; ABSENT does not consume.
3. **Corrections:** A corrected attendance state supersedes the previously applicable state for the same session and enrollment; entitlement consequence reflects the corrected state.
4. **Enrollment → Finance:** Not required for V1 governance.
5. **Consistency:** Authoritative facts and governed consequences must not remain permanently divergent. The mechanism, timing, and propagation strategy are downstream technical-design decisions.
6. **Failure:** Failure to propagate must not result in permanent divergence. The business requirement is invariant preservation and recoverability.
7. **Duplicates:** Must not create duplicate truth.
8. **Deferred cases:** All SD-026-D, SD-017, SD-034, GD-1, Billing Account, Payment Allocation cases remain as-is.

---

## 19. Proposed Board Resolution

> **PROPOSED RESOLUTION — Study Dues Integration Contract Governance Decision**
>
> **Status:** BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL
>
> ---
>
> **The Architecture Board is asked to decide:**
>
> **APPROVED / REJECTED / DEFERRED**
>
> ---
>
> **Decision:**
>
> The Architecture Board approves the business-level integration contract governance semantics for Study Dues as defined in this proposal.
>
> ---
>
> **Contract 1 — Finance → Enrollment:**
>
> 1. For the standard paid entitlement path, Finance supplies the authoritative financial facts required by Enrollment to evaluate the governed entitlement-creation condition.
> 2. The relevant financial facts include payment existence, the association to the applicable enrollment, and the applicable invoice financial state.
> 3. These facts constitute the financial basis supplied by Finance; they do not themselves define the sufficiency condition.
> 4. The exact sufficiency condition remains subject to future governance and is not established by this resolution.
> 5. This financial fact is a necessary input, not an automatic trigger. Enrollment must apply the ratified ADR-047 entitlement-creation rule using Group session-configuration input.
> 6. Payment amount does not mathematically derive session count (ADR-047 B1).
> 7. No numeric payment threshold is established.
> 8. Non-standard entitlement paths (bonus, trial/free, manual) remain deferred under ADR-047 SD-026-D.
>
> **Contract 2 — Attendance → Enrollment:**
>
> 9. The attendance fact sufficient for Enrollment to evaluate consumption is: the attendance status (PRESENT / LATE / ABSENT / EXCUSED), the learning session identity, and the enrollment identity.
> 10. PRESENT/LATE consume entitlement (SD-015). EXCUSED preserves entitlement (SD-016). ABSENT does not consume entitlement.
> 11. A corrected attendance state must supersede the previously applicable attendance state for the same learning session and enrollment, and the entitlement consequence must reflect the corrected attendance state. PRESENT/LATE → EXCUSED restores applicable consumed entitlement. EXCUSED → PRESENT/LATE consumes applicable entitlement.
> 12. SD-017 (unjustified ABSENT behavior) remains OPEN — this decision does not resolve it.
>
> **Contract 3 — Enrollment → Finance:**
>
> 13. Not required for V1 governance. No reciprocal entitlement propagation to Finance is mandated.
>
> **Cross-Cutting:**
>
> 14. Authoritative facts and their governed consequences must not remain permanently divergent. The integration contract must preserve the invariant that the consumer's governed state ultimately reflects the authoritative source fact.
> 15. Failure to propagate an authoritative cross-boundary fact must not result in permanent divergence. The business requirement is preservation of the invariant and recoverability of the governed state.
> 16. Duplicate facts must not create duplicate truth (entitlement or financial).
> 17. Business-level correlation requirements: enrollment identity, subject enrollment identity, learning session identity.
> 18. Business-level ordering invariant: financial fact must exist before standard paid entitlement creation; attendance fact must exist before consumption.
>
> **Deferred:**
>
> 19. SD-026-D cases (partial payment, discount, refund, prepayment allocation, bonus, trial, manual) remain deferred.
> 20. SD-017 (unjustified ABSENT) remains open.
> 21. SD-034 (subject-change price difference) remains governance-required.
> 22. GD-1 (billing cadence / period mechanics) remains unresolved.
> 23. Billing Account and Payment Allocation remain deferred.
> 24. Refund / reversal / invoice cancellation entitlement effects remain deferred.
>
> **Non-Decisions:**
>
> 25. This resolution does NOT decide: event names, payloads, schemas, APIs, brokers, sync/async, outbox/inbox, retries, idempotency implementation, transaction choreography, database schema, aggregate structure, repository design, or any technical integration mechanism.
> 26. No implementation authorization is granted by this decision.
>
> **Next Governance Step:** Technical Design — the technical mechanism for implementing these business-level contracts.
>
> ---
>
> **Board Decision Block:**
>
> | Field | Value |
> |---|---|
> | Status | PENDING |
> | Decision | [TO BE APPROVED / REJECTED / DEFERRED] |
> | Date | [TO BE RECORDED] |
> | Rationale | [TO BE RECORDED] |

---

## 20. Consequences

### 20.1 Positive Consequences

| Consequence | Explanation |
|---|---|
| Board Questions answered | The 9 Board Questions from the Integration Contract Governance Analysis are answered at the governance level |
| Business invariants preserved | All 19 cross-contract invariants are maintained |
| Ownership boundaries preserved | Finance, Enrollment, Attendance, Group, Books boundaries unchanged |
| No duplicate truth | Single source of truth per concept maintained |
| Technical freedom preserved | The Board does not constrain technical mechanism choices |
| Deferred cases preserved | All open/deferred governance items remain untouched |
| Foundation for Technical Design | Clear business semantics enable Technical Design without governance ambiguity |

### 20.2 Remaining Work

| Item | Explanation |
|---|---|
| Technical Design | The technical mechanism (events, commands, APIs, payloads, consistency model, retry, idempotency) must be designed in a separate governance/implementation phase |
| SD-017 | Unjustified ABSENT behavior requires separate governance |
| SD-026-D | Deferred sub-cases require future governance gates |
| SD-034 | Subject-change price difference requires separate governance |
| GD-1 | Billing cadence / period mechanics require separate governance |
| Billing Account | Requires future governance |
| Payment Allocation | Requires future governance |

---

## 21. Non-Decisions

This proposal explicitly does NOT decide:

| Item | Status | Reason |
|---|---|---|
| Event name | NOT DECIDED | Technical implementation |
| Event payload | NOT DECIDED | Technical implementation |
| Event schema | NOT DECIDED | Technical implementation |
| Command vs Event | NOT DECIDED | Technical architecture |
| API design | NOT DECIDED | Technical implementation |
| Synchronous vs Asynchronous | NOT DECIDED | Technical architecture |
| Message broker | NOT DECIDED | Infrastructure |
| Outbox / Inbox | NOT DECIDED | Infrastructure |
| Retry mechanism | NOT DECIDED | Technical implementation |
| Idempotency implementation | NOT DECIDED | Technical implementation |
| Consistency model (technical) | NOT DECIDED | Technical architecture |
| Transaction choreography | NOT DECIDED | Technical architecture |
| Database schema | NOT DECIDED | Technical implementation |
| Aggregate structure | NOT DECIDED | Technical implementation |
| Repository design | NOT DECIDED | Technical implementation |
| SD-017 (ABSENT behavior) | OPEN | Requires governance decision |
| SD-026-D (deferred sub-cases) | DEFERRED | Requires future governance |
| SD-034 (price-difference) | GOVERNANCE REQUIRED | Requires governance decision |
| GD-1 (billing cadence) | UNRESOLVED | Requires governance decision |
| Billing Account | DEFERRED | Known but deferred |
| Payment Allocation | DEFERRED | Known but deferred |
| Payment reversal → entitlement | DEFERRED | Requires future governance |
| Invoice cancellation → entitlement | DEFERRED | Requires future governance |
| Refund → entitlement | DEFERRED | Requires future governance |
| Entitlement expiration / validity | NOT DECIDED | Requires governance |

---

## 22. Traceability

| Decision / Principle | Source | Gate Relevance | Status |
|---|---|---|---|
| Enrollment owns Lesson Entitlement | ADR-046 | Ownership basis | RATIFIED |
| Fee → entitlement mapping rule | ADR-047 (A1/B1/C1) | Entitlement-creation rule | RATIFIED |
| SD-026-D deferred cases | ADR-047 (D1) | Deferred cases preserved | APPROVED DEFERMENT |
| Finance owns monetary truth | ADR-035 | Financial fact ownership | FROZEN |
| Enrollment owns enrollment lifecycle | ADR-029 | Enrollment scope | APPROVED |
| Attendance owns attendance records | ADR-032 | Attendance independence | APPROVED |
| Group owns operational pricing/config | ADR-044 | Configuration input ownership | RATIFIED |
| Gate 1 principle | Gate 1 (APPROVED) | Finance → Enrollment governance | APPROVED |
| Financial fact for standard paid entitlement | Gate 1, ADR-047, this proposal | Contract 1 | LEVEL 2 — PROPOSED |
| Attendance fact for consumption | SD-015, SD-016, this proposal | Contract 2 | LEVEL 2 — PROPOSED |
| Correction semantics (business) | SD-015, SD-016, this proposal | Contract 2 | LEVEL 2 — PROPOSED |
| Enrollment → Finance not required | This proposal | Contract 3 | LEVEL 2 — PROPOSED |
| Business-level consistency | This proposal | Cross-contract | LEVEL 2 — PROPOSED |
| Business-level failure/recovery | This proposal | Cross-contract | LEVEL 2 — PROPOSED |
| SD-017 (unjustified ABSENT) | STUDY_DUES_BUSINESS_TRUTH.md | Deferred | OPEN |
| SD-034 (price-difference) | STUDY_DUES_BUSINESS_TRUTH.md | Deferred | GOVERNANCE REQUIRED |
| GD-1 (billing cadence) | STUDY_DUES_BUSINESS_TRUTH.md | Deferred | UNRESOLVED |
| Billing Account | SD-038 | Deferred | DEFERRED |
| Payment Allocation | SD-040 | Deferred | DEFERRED |

---

## 23. Approval Record

| Field | Value |
|---|---|
| Status | BOARD-READY DECISION PROPOSAL — PENDING ARCHITECTURE BOARD APPROVAL |
| Decision | [TO BE APPROVED / REJECTED / DEFERRED] |
| Date | [TO BE RECORDED] |
| Rationale | [TO BE RECORDED] |
| Recorded by | [TO BE RECORDED] |

**This document is the proposal requiring explicit Board action. Integration Contract Governance has NOT been approved.**

---

## 24. Next Governance Step

If this proposal is approved, the next governance step is:

**Technical Design** — the technical mechanism for implementing the business-level integration contracts approved by this decision.

This will include:

- Event / command design
- Payload and schema design
- API contract design
- Consistency model selection (technical)
- Idempotency mechanism design
- Retry and failure handling design
- Database schema and aggregate structure

**This proposal does NOT authorize Technical Design.** The Board must explicitly authorize it.

**Implementation Authorization** follows after Technical Design is complete and approved.

---

## 25. Quality Verification

| # | Check | Result |
|---|---|---|
| 1 | ADR-046 remains RATIFIED | ✅ CONFIRMED — not modified |
| 2 | ADR-047 remains RATIFIED | ✅ CONFIRMED — not modified |
| 3 | Gate 1 recorded as APPROVED | ✅ CONFIRMED — §3.1, §16 |
| 4 | A1/B1/C1 remain approved | ✅ CONFIRMED — §3.1 |
| 5 | D1 remains deferred | ✅ CONFIRMED — §3.1, §14, §16 |
| 6 | No technical integration contract created | ✅ CONFIRMED — §4.2, §21 |
| 7 | No implementation authorized | ✅ CONFIRMED — §19, §24 |
| 8 | No code/schema/API modified | ✅ CONFIRMED |
| 9 | No numeric payment threshold invented | ✅ CONFIRMED — §5.2.4 |
| 10 | No universal price → session formula introduced | ✅ CONFIRMED — §5.2.1 |
| 11 | SD-017 remains open | ✅ CONFIRMED — §6.3, §14.2, §16 |
| 12 | SD-034 remains governance-required | ✅ CONFIRMED — §14.2, §16 |
| 13 | GD-1 remains unresolved | ✅ CONFIRMED — §14.2, §16 |
| 14 | Billing Account remains deferred | ✅ CONFIRMED — §14.2, §16 |
| 15 | Payment Allocation remains deferred | ✅ CONFIRMED — §14.2, §16 |
| 16 | Finance remains monetary truth owner | ✅ CONFIRMED — §3.1, §8 |
| 17 | Enrollment remains entitlement owner | ✅ CONFIRMED — §3.1, §8 |
| 18 | Group remains configuration input provider | ✅ CONFIRMED — §3.1, §8 |
| 19 | No existing ADR modified | ✅ CONFIRMED |
| 20 | No existing governance document modified | ✅ CONFIRMED |
| 21 | Only target file modified | ✅ CONFIRMED |
| 22 | Exact financial sufficiency condition remains OPEN / NOT DECIDED | ✅ CONFIRMED — §5.2.4, §16 #3, §19 item 4 |
| 23 | No sync/async decision made | ✅ CONFIRMED — §12.2, §21 |
| 24 | No technical consistency model selected | ✅ CONFIRMED — §12.1, §12.2, §21 |
| 25 | No retry/idempotency mechanism selected | ✅ CONFIRMED — §13.2, §21 |

---

**Integration Contract Governance Decision Proposal complete. No implementation was performed.**
