# Study Dues — Integration Contract Governance Analysis

**Document Type:** Governance — Architecture Analysis
**Date:** 2026-09-14
**Status:** BOARD-READY ANALYSIS — PENDING INTEGRATION GOVERNANCE DECISION
**Mode:** GOVERNANCE / ARCHITECTURE ANALYSIS ONLY — NO IMPLEMENTATION
**Prerequisites:** ADR-046 (RATIFIED), ADR-047 (RATIFIED), STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_ARCHITECTURE_REVIEW.md, STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md, STUDY_DUES_SD026_FEE_TO_ENTITLEMENT_GOVERNANCE_ANALYSIS.md, STUDY_DUES_SD026_BOARD_DECISION_PROPOSAL.md

---

## 1. Purpose

ADR-046 has been ratified by the Architecture Board. Enrollment BC owns Lesson Entitlement, Entitlement Balance, Entitlement Consumption, and Carry-Over.

This document analyzes the cross-boundary integration relationships that arise from this ownership decision. It establishes:

- which authoritative facts cross boundaries
- why they cross boundaries
- which BC remains authoritative for each fact
- what business invariant each interaction protects
- what information must conceptually be available across boundaries
- what questions require a future Integration Contract decision
- what must remain explicitly undecided

**This is analysis only.** No integration mechanism, event, command, API, payload, broker, or implementation is prescribed or decided.

---

## 2. Governance Baseline

The following decisions are RATIFIED:

**ADR-046:** Enrollment BC owns Lesson Entitlement and its lifecycle.

**ADR-047:** Fee → Lesson Entitlement Mapping — SD-026-A (A1 APPROVED: Group provides session-configuration input; Enrollment owns/applies the entitlement-creation rule), SD-026-B (B1 APPROVED: no universal price→session formula), SD-026-C (C1 APPROVED: payment amount confirms financial basis, does NOT derive session count), SD-026-D (D1 APPROVED DEFERMENT: 15 cases explicitly deferred).

| BC | Authoritative For |
|---|---|
| **Enrollment** | Lesson Entitlement, Entitlement Balance, Entitlement Consumption, Carry-Over, Enrollment lifecycle, Group Assignment, Subject Enrollment |
| **Finance** | FinancialContract, Invoice, Payment, Refund, Monetary Truth, Financial Settlement |
| **Attendance** | LearningSession, AttendanceRecord, Attendance Statuses (PRESENT/LATE/ABSENT/EXCUSED) |
| **Group / Academic Configuration** | Operational Pricing Policy, Session Configuration for offering/period, Level, Subject, Book Requirements |
| **Books** | BookProduct, BookPackage, BookPackageItem, Book Catalog, Book Configuration, Operational Purchase History |

This document does NOT reopen ADR-046.

---

## 3. Ratified Ownership

The following ownership boundaries are established by ratified ADRs and must not be weakened:

| Boundary | ADR | Status |
|---|---|---|
| Finance owns monetary truth | ADR-035 | FROZEN |
| Enrollment owns academic enrollment lifecycle | ADR-029 | APPROVED |
| Attendance owns attendance recording | ADR-032 | APPROVED |
| Group owns operational pricing | ADR-044 | RATIFIED |
| Books owns book catalog/config | ADR-044 | RATIFIED |
| Enrollment owns Lesson Entitlement | ADR-046 | RATIFIED |
| Fee → Entitlement mapping rule (Group input, Enrollment rule, no universal formula) | ADR-047 | RATIFIED |

**Cross-cutting invariants (preserved):**

| Invariant | Source |
|---|---|
| Student ≠ Payer | SD-036, ADR-037 |
| Guardian ≠ Billing Account | SD-037, ADR-037 |
| Each concept has exactly one owner | DDD principle |
| No duplicate sources of truth | Architectural invariant |

---

## 4. Integration Boundary

ADR-046 establishes ownership but acknowledges that Enrollment will interact with Finance and Attendance through cross-context integration contracts. The exact form, mechanism, and semantics of these contracts are NOT decided by ADR-046.

This document identifies what must cross each boundary, why, and what questions remain.

**Principle:** An integration contract exists because a business invariant requires information from another BC's authoritative source. The contract protects the invariant; it does not transfer ownership.

---

## 5. Finance → Enrollment

### 5.1 What Fact Belongs to Finance

Finance is the authoritative source for:

- Whether a valid payment exists for a given enrollment
- The monetary amount paid
- The monetary amount outstanding
- The financial obligation amount
- Invoice state (PENDING / PARTIALLY_PAID / PAID / CANCELLED)

Finance owns the **payment fact** — the authoritative record that money has been received against a specific invoice for a specific enrollment.

### 5.2 What State Belongs to Enrollment

Enrollment is the authoritative source for:

- Whether entitlement exists for a given subject enrollment
- How much entitlement remains
- Whether entitlement has been consumed
- Entitlement carry-over state

Enrollment owns the **entitlement truth** — the authoritative record of how many lessons a student is entitled to attend.

### 5.3 Why Finance Should NOT Directly Mutate Entitlement

Finance's boundary is monetary truth (ADR-035, FROZEN). Entitlement involves:

- Enrollment scope (SD-013, SD-014) — Finance does not own subject enrollment
- Attendance consumption semantics (SD-015, SD-016) — Finance does not own attendance status
- Group transfer (SD-031) — Finance does not own group assignment
- Subject change (SD-033) — Finance does not own subject enrollment lifecycle
- Carry-over (SD-022, SD-023) — Finance does not own period mechanics

If Finance owned entitlement, Finance would need to understand enrollment context, attendance status, group changes, and subject changes — crossing its boundary into academic operations.

### 5.4 Why Enrollment Should NOT Own Monetary Truth

Enrollment does not and should not own:

- How much a student has paid
- Invoice state
- Financial obligation amounts
- Refund mechanics

Enrollment references payment **validity** — the fact that a sufficient financial basis exists — without owning monetary amounts. This preserves the Finance boundary.

### 5.5 What Conceptual Information Must Cross the Boundary

From Finance to Enrollment, the following conceptual information must eventually be available:

- A valid payment exists for a specific enrollment
- The payment constitutes an authoritative financial basis for entitlement creation (per the ratified entitlement-creation rule, ADR-047: Finance establishes the authoritative financial basis; Enrollment owns and applies the entitlement-creation rule using Group session-configuration input)

From Enrollment to Finance (if needed):

- Entitlement exists and has a balance (informational only — Finance does not consume this for monetary truth)

### 5.6 What Invariant Is Protected

**Invariant I-12 (ADR-046):** No second source of truth is created. Finance remains the sole source for monetary/payment truth. Enrollment remains the sole source for entitlement truth. The integration contract ensures that Enrollment can determine entitlement creation **based on** an authoritative financial fact, without duplicating financial truth.

**Invariant I-10 (ADR-046):** Finance remains the sole owner of monetary truth. Enrollment references payment validity but does not own monetary amounts.

**ADR-047 Boundary Invariant:** Group provides configuration inputs (session count, operational price). Finance establishes authoritative financial facts. Enrollment owns and applies the entitlement-creation rule. No BC may unilaterally perform another BC's role in this chain.

**ADR-047 Formula Invariant:** There is no universal mathematical formula converting payment amount to entitlement session count. Payment amount confirms the financial basis; it does not mathematically derive the session count.

**SD-028:** Financial debt does not automatically block attendance. The integration must not introduce a financial gate on attendance.

### 5.7 What Happens When the Financial Fact Exists But Entitlement Has Not Been Updated

If a valid payment exists in Finance but Enrollment has not yet created entitlement:

- **Authoritative source:** Finance (payment fact exists)
- **Affected owner:** Enrollment (entitlement not yet created)
- **Conceptual risk:** The student has paid but cannot access entitled lessons
- **Governance requirement:** The integration contract must eventually propagate the financial fact to Enrollment
- **What remains undecided:** The consistency model, timing, delivery semantics, and retry behavior

### 5.8 What Happens When Entitlement Creation Is Attempted Without an Authoritative Financial Basis

If Enrollment attempts to create entitlement without a valid payment fact:

- **For the standard paid entitlement path, entitlement creation without an authoritative financial basis must not happen.** This violates the business model (SD-012) and the ratified boundary (ADR-047: Finance establishes the authoritative financial basis; Enrollment owns and applies the entitlement-creation rule)
- **Non-standard paths are unaffected.** This invariant does not resolve or prohibit separately governed non-standard entitlement paths (bonus, trial/free, manual adjustment), which remain deferred under ADR-047 / SD-026-D
- **Governance requirement:** Enrollment must have access to the authoritative financial fact before creating standard paid entitlement
- **What remains undecided:** The exact mechanism by which Enrollment validates the financial fact; the consistency model and timing of financial fact propagation

---

## 6. Attendance → Enrollment

### 6.1 What Fact Belongs to Attendance

Attendance is the authoritative source for:

- Whether a student attended a specific learning session
- The attendance status: PRESENT, LATE, ABSENT, EXCUSED (SD-018, ADR-032)
- The attendance record itself (AttendanceRecord)

Attendance owns the **attendance fact** — the authoritative record of a student's status in a specific learning session.

### 6.2 What State Belongs to Enrollment

Enrollment is the authoritative source for:

- Entitlement consumption state (how much entitlement remains)
- Whether consumption should occur based on attendance status
- Entitlement preservation rules (EXCUSED preserves entitlement per SD-016)

Enrollment owns the **consumption decision** — whether a given attendance event results in entitlement decrement.

### 6.3 Why Attendance Should NOT Own Entitlement

Attendance is a recording surface (ADR-032 §5). Entitlement involves:

- Enrollment scope (SD-013, SD-014) — Attendance does not own subject enrollment
- Payment validity context (SD-012) — Attendance does not own financial truth
- Group transfer (SD-031) — Attendance does not own group assignment
- Subject change (SD-033) — Attendance does not own subject enrollment lifecycle
- Carry-over (SD-022, SD-023) — Attendance does not own period mechanics

If Attendance owned entitlement, Attendance would need to understand financial validity, enrollment scope, group changes, and subject changes — crossing its boundary significantly.

### 6.4 Why Enrollment Should NOT Own Attendance Records

Enrollment does not and should not own:

- Learning session occurrence
- Student attendance status for a specific session
- Attendance recording mechanics

Enrollment uses attendance **information** — the fact that a student was present, late, absent, or excused — without owning attendance records. This preserves the Attendance boundary.

### 6.5 What Conceptual Attendance Information Must Cross the Boundary

From Attendance to Enrollment, the following conceptual information must eventually be available:

- Student enrollment identifier
- Learning session identifier
- Attendance status (PRESENT / LATE / ABSENT / EXCUSED)
- Whether this is a new record or a correction

### 6.6 What Invariant Is Protected

**Invariant I-3 (ADR-046):** PRESENT/LATE consumption is represented correctly. Attendance status (PRESENT/LATE) triggers entitlement consumption; the attendance fact drives the consumption decision.

**Invariant I-4 (ADR-046):** EXCUSED preserves entitlement. When attendance status is EXCUSED, entitlement must not be decremented.

**Invariant I-11 (ADR-046):** Attendance remains the authoritative owner of attendance records. Enrollment consumes attendance information but does not own the records.

**SD-028:** Outstanding financial debt does not automatically block attendance. Attendance recording must not be gated by financial state.

### 6.7 What Happens When Attendance Is Recorded But Consumption Has Not Yet Been Reflected

If Attendance records PRESENT but Enrollment has not yet decremented entitlement:

- **Authoritative source:** Attendance (record exists)
- **Affected owner:** Enrollment (consumption not yet reflected)
- **Conceptual risk:** Entitlement balance is temporarily overstated
- **Governance requirement:** The integration contract must eventually propagate the attendance fact to Enrollment
- **What remains undecided:** The consistency model, timing, delivery semantics, and retry behavior

### 6.8 What Happens When PRESENT Is Corrected to EXCUSED

If Attendance corrects a status from PRESENT to EXCUSED:

- **Authoritative source:** Attendance (correction)
- **Affected owner:** Enrollment (consumption reversal required)
- **Conceptual risk:** If consumption already occurred, entitlement was incorrectly decremented. A compensating operation is required.
- **Governance requirement:** The integration contract must handle correction semantics — the correction fact must eventually reach Enrollment
- **What remains undecided:** The exact correction mechanism, compensation semantics, and ordering guarantees

### 6.9 What Happens When Duplicate Attendance Information Is Encountered

If duplicate attendance information reaches entitlement processing:

- **Authoritative source:** Attendance (idempotency guard is Attendance's responsibility per ADR-046 §14)
- **Affected owner:** Enrollment (must not create duplicate consumption)
- **Conceptual risk:** Double consumption of entitlement
- **Governance requirement:** The integration contract must support idempotent processing — duplicate attendance facts must not cause duplicate consumption
- **What remains undecided:** The exact idempotency key and deduplication mechanism

---

## 7. Group Change

### 7.1 Analysis

Group change is established business truth:

- **SD-031:** Group change transfers remaining entitlement as-is
- **SD-032:** Group transfer preserves enrollment (RATIFIED — ADR-029)
- **ADR-029:** Enrollment owns group assignment lifecycle

### 7.2 Is This Internal to Enrollment

**Yes.** Group change is fully internal to Enrollment.

- Enrollment owns GroupAssignment (ADR-029)
- Enrollment owns Lesson Entitlement (ADR-046)
- Group transfer does not involve financial truth (Finance is not affected)
- Group transfer does not involve attendance records (Attendance is not affected)

The entitlement transfer on group change stays entirely within Enrollment's transaction boundary.

### 7.3 Why No Finance Ownership Transfer Is Required

Finance owns monetary truth, not entitlement. When a student changes groups:

- The financial obligation remains anchored to the enrollment (SD-005, ADR-035)
- The enrollment identity is preserved (SD-032, ADR-029)
- No monetary fact changes — the student still owes the same amount and has paid the same amount
- Finance is unaffected

### 7.4 Why Attendance Does Not Become Entitlement Owner

Attendance records are tied to learning sessions, not to group assignments. Group change does not alter attendance records. Attendance remains the recording surface; entitlement remains Enrollment's concern.

### 7.5 What Invariant Is Protected

**Invariant I-5 (ADR-046):** Group transfer preserves remaining entitlement. The entitlement balance moves with the enrollment to the new group as-is.

**ADR-047 Confirmation:** Group change does not re-apply the entitlement-creation rule. Entitlement is transferred as-is within Enrollment's boundary.

### 7.6 What Remains Within Enrollment's Boundary

Conceptually, group change + entitlement transfer is a single Enrollment operation:

1. Enrollment updates the group assignment
2. Enrollment transfers entitlement to the new group context
3. No cross-context interaction is required

---

## 8. Subject Change

### 8.1 Analysis

Subject change is established business truth:

- **SD-033:** Subject change transfers applicable remaining entitlement
- **SD-034:** Subject change may require price difference payment (GOVERNANCE REQUIRED)
- **SD-035:** Subject change = new enrollment (IMPLEMENTED)

### 8.2 Which Part Is Owned by Enrollment

Entitlement transfer is owned by Enrollment:

- Enrollment owns entitlement (ADR-046)
- Enrollment owns subject enrollment lifecycle (ADR-029)
- The transfer of remaining entitlement from the old subject to the new subject is an Enrollment operation
- The entitlement-creation rule is NOT re-applied on subject change (ADR-047)

### 8.3 Which Part May Require Finance Involvement

Price difference calculation (SD-034) may require Finance:

- If the new subject has a different study fee, the student/guardian may owe a difference
- The pricing fact belongs to Group (operational pricing, ADR-044)
- The monetary obligation belongs to Finance (ADR-035)
- The calculation of the price difference and the creation of any new financial obligation are Finance concerns

### 8.4 Why Entitlement Transfer Is Not a Finance Responsibility

Entitlement transfer involves:

- Remaining entitlement amount (Enrollment owns this)
- Source subject enrollment identity (Enrollment owns this)
- Target subject enrollment identity (Enrollment owns this)

Finance does not own any of these facts. Finance should not calculate or execute entitlement transfer.

### 8.5 Why Price Difference Remains a Finance Concern

Price difference involves:

- Monetary amounts (Finance owns this)
- Financial obligation creation (Finance owns this)
- Pricing facts (Group owns operational pricing; Finance consumes)

### 8.6 What Is Still Unresolved by SD-034

SD-034 remains GOVERNANCE REQUIRED:

- The exact calculation mechanism for price difference
- The exact pricing source (Group's operational pricing? A snapshot? A formula?)
- The exact representation of the obligation/adjustment
- The timing of the financial adjustment
- The integration mechanism between Enrollment and Finance for subject-change adjustments

---

## 9. Period Transition / Carry-Over

### 9.1 Analysis

Carry-over is established business truth:

- **SD-022:** Unused entitlement carries over
- **SD-023:** Carry-over can cross periods

### 9.2 Why Enrollment Owns Carry-Over (ADR-046)

ADR-046 ratified that Enrollment owns Carry-Over because:

- Carry-over is about entitlement balance across periods (Enrollment owns entitlement)
- Carry-over is within Enrollment's boundary
- No financial fact changes during carry-over (Finance is unaffected)
- No attendance record changes during carry-over (Attendance is unaffected)

### 9.3 What Period Information Is Conceptually Required

Carry-over requires a concept of "period" — a time boundary at which entitlement is evaluated and unused balance is carried forward.

Period information is conceptually required but:

- **GD-1 remains unresolved** — the billing cadence / period mechanics are not yet defined
- The exact definition of a period (monthly? academic? custom?) is a governance decision
- The exact closing mechanism is a governance decision

### 9.4 Which Mechanics Depend on GD-1

The following mechanics depend on GD-1:

- Period definition (what constitutes a period boundary)
- Period transition timing (when does carry-over occur)
- Period close mechanics (how is remaining entitlement evaluated and carried forward)

### 9.5 What Is Already Established Business Truth

- Carry-over exists (SD-022, CONFIRMED)
- Carry-over can cross periods (SD-023, CONFIRMED)
- Enrollment owns carry-over (ADR-046, RATIFIED)
- Carry-over is separate from entitlement creation (ADR-047, RATIFIED — carry-over does not re-apply the entitlement-creation rule)

### 9.6 What Remains Governance-Open

- Period definition (GD-1)
- Period transition timing (GD-1)
- Period close mechanics (GD-1)
- Carry-over computation algorithm
- Whether carry-over is manual, automatic, or batch

---

## 10. Source-of-Truth Matrix

| Fact / Concept | Authoritative BC | Consumers | Cross-Context? | Governance Status |
|---|---|---|---|---|
| Payment fact (amount, validity) | Finance | Enrollment (entitlement creation) | Yes — Finance → Enrollment | Integration contract needed (DOWNSTREAM) |
| Financial balance / outstanding | Finance | Reporting, UI display | Yes — Finance → UI | Governance required (GD-1 blocks) |
| Invoice state | Finance | Payment recording | Within Finance | RATIFIED (ADR-035) |
| Entitlement truth (balance) | Enrollment | Attendance consumption validation | Yes — Enrollment reads attendance facts | Ownership RATIFIED (ADR-046) |
| Remaining entitlement | Enrollment | Carry-over, transfer | Within Enrollment | Ownership RATIFIED (ADR-046) |
| Entitlement consumption state | Enrollment | — | Within Enrollment | Ownership RATIFIED (ADR-046) |
| Attendance status | Attendance | Enrollment (consumption decision) | Yes — Attendance → Enrollment | Integration contract needed (DOWNSTREAM) |
| Learning session | Attendance | Attendance recording | Within Attendance | RATIFIED (ADR-032) |
| Group assignment | Enrollment | Entitlement transfer | Within Enrollment | RATIFIED (ADR-029) |
| Subject enrollment | Enrollment | Entitlement scope | Within Enrollment | RATIFIED (ADR-029) |
| Operational pricing | Group | Finance (consumption) | Yes — Group → Finance | RATIFIED (ADR-044) |
| Session configuration (offering/period) | Group | Enrollment (entitlement-creation rule input) | Yes — Group → Enrollment | RATIFIED (ADR-047) |
| Entitlement-creation rule | Enrollment | — | Within Enrollment | RATIFIED (ADR-047) |
| Carry-over | Enrollment | — | Within Enrollment | Ownership RATIFIED (ADR-046); mechanics OPEN (GD-1) |
| Book purchase history | Books | Historical preservation | Within Books | RATIFIED direction (ADR-044) |

**No duplicate sources of truth exist.** Each fact has exactly one authoritative owner.

---

## 11. Integration Invariants

The following invariants MUST be preserved by any future integration contracts:

| # | Invariant | Source | Owner |
|---|---|---|---|
| 1 | Finance remains sole owner of monetary truth | ADR-035 | Finance |
| 2 | Enrollment remains sole owner of entitlement truth | ADR-046 | Enrollment |
| 3 | Attendance remains sole owner of attendance truth | ADR-032 | Attendance |
| 4 | PRESENT/LATE consume entitlement | SD-015 | Enrollment (decision) / Attendance (fact) |
| 5 | EXCUSED preserves entitlement | SD-016 | Enrollment (decision) / Attendance (fact) |
| 6 | Group change preserves remaining entitlement | SD-031 | Enrollment (internal) |
| 7 | Subject change transfers applicable entitlement | SD-033 | Enrollment (internal) |
| 8 | Financial debt does not automatically block attendance | SD-028 | Finance / Attendance (boundary preserved) |
| 9 | Duplicate payment must not create duplicate financial truth | ADR-035 | Finance |
| 10 | Duplicate attendance must not create duplicate entitlement consumption | SD-015 (implicit) | Enrollment |
| 11 | Corrections must not permanently destroy valid entitlement | SD-016 | Enrollment |
| 12 | No second source of truth is created | ADR-046 | All BCs |
| 13 | Group provides configuration inputs; Enrollment owns/applies the entitlement-creation rule; Finance establishes authoritative financial facts | ADR-047 | Group / Enrollment / Finance |
| 14 | No universal mathematical formula converts payment amount to entitlement session count | ADR-047 | Finance / Enrollment |
| 15 | Payment amount confirms financial basis; it does not mathematically derive session count | ADR-047 | Finance / Enrollment |
| 16 | Entitlement-creation rule is not re-applied on group change | ADR-047 | Enrollment |
| 17 | Entitlement-creation rule is not re-applied on subject change | ADR-047 | Enrollment |
| 18 | Carry-over does not re-run entitlement creation | ADR-047 | Enrollment |

---

## 12. Failure / Temporal Scenarios

### Scenario A: Financial Fact Exists, Entitlement Not Yet Updated

- **Authoritative source:** Finance (payment fact exists)
- **Affected owner:** Enrollment (entitlement not yet created)
- **Invariant:** SD-012 (payment creates entitlement)
- **Conceptual risk:** Student has paid but entitlement not reflected
- **Governance requirement:** The integration contract must eventually propagate the financial fact
- **What remains undecided:** Consistency model, timing, retry behavior

### Scenario B: Attendance Recorded, Consumption Not Yet Reflected

- **Authoritative source:** Attendance (PRESENT/LATE recorded)
- **Affected owner:** Enrollment (consumption not yet reflected)
- **Invariant:** SD-015 (attendance consumes entitlement)
- **Conceptual risk:** Entitlement balance temporarily overstated
- **Governance requirement:** The integration contract must eventually propagate the attendance fact
- **What remains undecided:** Consistency model, timing, retry behavior

### Scenario C: PRESENT Corrected to EXCUSED

- **Authoritative source:** Attendance (correction)
- **Affected owner:** Enrollment (consumption reversal required)
- **Invariant:** SD-016 (EXCUSED preserves entitlement)
- **Conceptual risk:** Entitlement was incorrectly decremented; compensation required
- **Governance requirement:** The integration contract must handle correction semantics
- **What remains undecided:** Correction mechanism, compensation semantics, ordering guarantees

### Scenario D: Duplicate Payment Information

- **Authoritative source:** Finance (idempotency guard is Finance's invariant per ADR-046 §14)
- **Affected owner:** Finance (duplicate must be rejected at source)
- **Invariant:** ADR-035 (payment idempotency)
- **Conceptual risk:** Duplicate financial truth
- **Governance requirement:** Finance must preserve payment idempotency at the recording layer
- **What remains undecided:** Concrete deduplication mechanism (downstream implementation decision)

### Scenario E: Duplicate Attendance Information

- **Authoritative source:** Attendance (idempotency guard is Attendance's invariant per ADR-046 §14)
- **Affected owner:** Enrollment (must not create duplicate consumption)
- **Invariant:** SD-015 (implicit — duplicate attendance must not cause duplicate consumption)
- **Conceptual risk:** Double consumption of entitlement
- **Governance requirement:** Attendance must preserve attendance-record idempotency; Enrollment must process idempotently
- **What remains undecided:** Concrete deduplication mechanism (downstream implementation decision)

### Scenario F: Group Change While Entitlement Remains Unused

- **Authoritative source:** Enrollment (group change + entitlement transfer)
- **Affected owner:** Enrollment (internal)
- **Invariant:** SD-031 (group change preserves remaining entitlement)
- **Conceptual risk:** Entitlement lost during transfer
- **Governance requirement:** Entitlement transfer must be part of the group change operation within Enrollment
- **What remains undecided:** Implementation mechanism (internal to Enrollment)

### Scenario G: Subject Change With Remaining Entitlement

- **Authoritative source:** Enrollment (entitlement transfer)
- **Affected owner:** Enrollment (internal)
- **Invariant:** SD-033 (subject change transfers applicable entitlement)
- **Conceptual risk:** Entitlement lost during transfer
- **Governance requirement:** Entitlement transfer must be part of the subject change operation within Enrollment
- **What remains undecided:** Implementation mechanism (internal to Enrollment)

### Scenario H: Subject Change Requiring Financial Adjustment

- **Authoritative source:** Enrollment (entitlement transfer) + Finance (price difference if applicable)
- **Affected owners:** Enrollment and Finance
- **Invariant:** SD-034 (subject change may require price difference payment)
- **Conceptual risk:** Financial obligation not created or incorrectly calculated
- **Governance requirement:** Cross-context interaction between Enrollment and Finance for price difference
- **What remains undecided:** SD-034 calculation mechanism, exact integration mechanism, pricing source

---

## 13. Future Integration Contract Decision Surface

The following items will eventually need to be decided when integration contracts are formalized. This document classifies their governance status but does NOT decide them.

### 13.1 Finance → Enrollment Interaction

| Item | Classification |
|---|---|
| Authoritative financial basis for standard paid entitlement | DECIDED — Finance establishes the authoritative financial basis; Enrollment determines entitlement according to ADR-047 |
| Producer/owner of the fact | DECIDED — Finance |
| Consumer of the fact | DECIDED — Enrollment |
| Entitlement-creation rule ownership | DECIDED — Enrollment (ADR-047) |
| Session-configuration input source | DECIDED — Group (ADR-047: Group provides session-configuration input for offering/period) |
| Business trigger (when does the fact become relevant) | SHOULD BE DECIDED |
| Semantic meaning of the fact | MUST BE DECIDED |
| Identity/correlation requirements (enrollment_id, payment_id) | SHOULD BE DECIDED |
| Ordering requirements | NOT YET DECIDED |
| Duplicate semantics | SHOULD BE DECIDED |
| Correction semantics (payment reversal / refund) | NOT YET DECIDED |
| Failure semantics (what if propagation fails) | NOT YET DECIDED |
| Consistency expectations | NOT YET DECIDED |
| Delivery semantics | NOT YET DECIDED |
| Versioning | NOT YET DECIDED |
| Compatibility | NOT YET DECIDED |

### 13.2 Attendance → Enrollment Interaction

| Item | Classification |
|---|---|
| Authoritative attendance fact sufficient for consumption | MUST BE DECIDED |
| Producer/owner of the fact | DECIDED — Attendance |
| Consumer of the fact | DECIDED — Enrollment |
| Business trigger (when does the fact become relevant) | SHOULD BE DECIDED |
| Semantic meaning of the fact (status + session + enrollment) | MUST BE DECIDED |
| Identity/correlation requirements (enrollment_id, session_id) | SHOULD BE DECIDED |
| Ordering requirements | NOT YET DECIDED |
| Duplicate semantics | SHOULD BE DECIDED |
| Correction semantics (PRESENT → EXCUSED) | MUST BE DECIDED |
| Failure semantics (what if propagation fails) | NOT YET DECIDED |
| Consistency expectations | NOT YET DECIDED |
| Delivery semantics | NOT YET DECIDED |
| Versioning | NOT YET DECIDED |
| Compatibility | NOT YET DECIDED |

### 13.3 Subject Change → Finance Interaction

| Item | Classification |
|---|---|
| Whether price difference is applicable | DECIDED by SD-034 (CONFIRMED) |
| Exact calculation mechanism | OUT OF SCOPE (SD-034 governance-required) |
| Pricing source | OUT OF SCOPE (SD-034 governance-required) |
| Integration mechanism | NOT YET DECIDED |
| All other contract items | NOT YET DECIDED |

---

## 14. Governance Dependencies

The following governance items must be resolved before or alongside integration contract decisions:

| Item | Status | Impact on Integration |
|---|---|---|
| SD-017 (unjustified ABSENT) | OPEN | Affects attendance → entitlement consumption semantics |
| SD-026-A/B/C (fee → entitlement mapping) | RATIFIED (ADR-047) | Entitlement-creation rule and boundary approved; integration contract must respect ratified boundary |
| SD-026-D (deferred sub-cases) | DEFERRED (ADR-047) | Partial payment, discount, refund, prepayment allocation, bonus, trial, manual paths remain OPEN |
| Gate 1 (Finance → Enrollment integration principle) | PENDING | Must be formally approved before Integration Contract Governance proceeds |
| GD-1 (billing cadence) | UNRESOLVED | Affects carry-over mechanics; period definition required |
| SD-034 (price-difference calculation) | GOVERNANCE REQUIRED | Affects subject-change → finance integration |
| Billing Account | DEFERRED | May affect payment → entitlement scoping |
| Payment Allocation | DEFERRED | May affect payment → entitlement scoping |

---

## 15. Non-Decisions

This document explicitly does NOT decide:

| Item | Status | Reason |
|---|---|---|
| Event name | NOT DECIDED | Implementation mechanism |
| Event payload | NOT DECIDED | Implementation mechanism |
| Event schema | NOT DECIDED | Implementation mechanism |
| Command vs Event | NOT DECIDED | Integration mechanism choice |
| API call | NOT DECIDED | Integration mechanism choice |
| Synchronous vs Asynchronous | NOT DECIDED | Integration mechanism choice |
| Message broker | NOT DECIDED | Infrastructure choice |
| Outbox / Inbox | NOT DECIDED | Infrastructure choice |
| Retry mechanism | NOT DECIDED | Implementation detail |
| Idempotency implementation | NOT DECIDED | Implementation detail |
| Consistency model | NOT DECIDED | Architecture decision |
| Transaction choreography | NOT DECIDED | Architecture decision |
| Database schema | NOT DECIDED | Implementation detail |
| Aggregate structure | NOT DECIDED | Implementation detail |
| API design | NOT DECIDED | Implementation detail |
| SD-017 (ABSENT behavior) | OPEN | Requires governance decision |
| SD-026-A/B/C (fee → entitlement boundary/rule) | RATIFIED (ADR-047) | No longer open — boundary and rule approved |
| SD-026-D (deferred sub-cases: partial payment, discount, refund, prepayment allocation, bonus, trial, manual) | DEFERRED (ADR-047) | Requires future governance gate |
| GD-1 (billing cadence) | UNRESOLVED | Requires governance decision |
| SD-034 (price-difference calculation) | GOVERNANCE REQUIRED | Requires governance decision |
| Billing Account | DEFERRED | Known but deferred for V1 |
| Payment Allocation | DEFERRED | Known but deferred for V1 |

---

## 16. Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Integration contract design inconsistency | MEDIUM | Clear governance analysis before implementation |
| SD-026-A/B/C blocks entitlement creation | RESOLVED (ADR-047) | Entitlement-creation rule and boundary ratified; integration contract must respect ratified boundary |
| SD-026-D deferred sub-cases remain open | MEDIUM | Partial payment, discount, refund, prepayment allocation require future governance before integration |
| SD-017 blocks consumption logic | MEDIUM | Must be resolved before attendance → enrollment integration |
| GD-1 blocks carry-over mechanics | HIGH | Must be resolved before carry-over implementation |
| SD-034 blocks subject-change finance integration | MEDIUM | Must be resolved before subject-change → finance integration |
| Temporary inconsistency during integration propagation | MEDIUM | Governance must define acceptable consistency expectations |
| Correction semantics not defined | MEDIUM | PRESENT → EXCUSED correction must be governed |
| Duplicate processing risk | LOW | Idempotency requirements must be defined in integration contracts |

---

## 17. Board Questions

The following questions require Board decisions before integration contracts can be formalized:

1. **What authoritative Finance fact is sufficient to permit entitlement creation?** ADR-047 has established that Finance establishes the authoritative financial basis and that payment amount confirms this basis without mathematically deriving session count. The integration contract must propagate this financial fact to Enrollment. The remaining question is the **timing and mechanism** of propagation — not the business rule (which is now ratified).

2. **What authoritative Attendance fact is sufficient to cause entitlement consumption?** Is it the attendance status alone? Does it require session context? This determines what information Enrollment needs from Attendance.

3. **How should corrections such as PRESENT → EXCUSED be represented at the governance level?** Is correction a separate fact type? Does it carry the original fact reference? This determines correction semantics in the integration contract.

4. **What identity/correlation information must cross boundaries?** Which identifiers (enrollment_id, session_id, payment_id) are required for integration contracts? This determines the correlation model.

5. **What ordering requirements exist?** Must payment facts arrive before attendance facts? Must corrections arrive in order? This determines ordering guarantees.

6. **What duplicate/correction semantics are required?** Must integration contracts support idempotent processing? Must corrections carry sequence information? This determines deduplication and compensation requirements.

7. **What consistency expectations are acceptable?** Is eventual consistency acceptable for payment → entitlement? For attendance → consumption? This determines the consistency model.

8. **What failure semantics must be guaranteed?** If an integration contract fails, what is the recovery path? Retry? Manual intervention? This determines failure handling.

9. **Which questions require separate ADRs versus implementation design?** Some questions (e.g., consistency model) may require ADR-level governance; others (e.g., retry mechanism) may be implementation design. This determines the governance boundary.

---

## 18. Recommendation

The Integration Contract Governance Analysis is complete. The analysis establishes:

- **Ownership boundaries** are clear and ratified (ADR-046, ADR-047)
- **Fee → Entitlement mapping rule** is ratified (ADR-047: Group provides configuration inputs; Finance establishes authoritative financial facts; Enrollment owns and applies the entitlement-creation rule; no universal price→session formula)
- **Cross-boundary facts** are identified and classified
- **Integration invariants** are defined
- **Failure scenarios** are analyzed at the governance level
- **Decision surface** is classified into DECIDED / MUST BE DECIDED / SHOULD BE DECIDED / NOT YET DECIDED / OUT OF SCOPE

The Board should review the analysis and answer the Board Questions (Section 17) to advance integration governance. Gate 1 must be formally approved before Integration Contract Governance proceeds.

---

## 19. Next Governance Step

The next governance step is:

**Gate 1 Approval** — the Gate 1 governance proposal (Finance establishes authoritative financial facts; Enrollment determines entitlement state according to governed rules) remains a separate governance decision and must be formally approved before Integration Contract Governance proceeds. ADR-047 does NOT ratify Gate 1.

**Integration Contract Decision** — a future governance act that formalizes the specific cross-context interactions based on this analysis, the Gate 1 approval, and the Board's answers to the Board Questions.

This future act will:

- Answer the Board Questions (Section 17)
- Resolve the MUST BE DECIDED items (Section 13)
- Produce integration contract specifications
- May require a separate ADR if the complexity warrants it

**This document does NOT authorize that next step.** The Board must explicitly authorize it.

---

**Integration Contract Governance Analysis complete. No implementation was performed.**
