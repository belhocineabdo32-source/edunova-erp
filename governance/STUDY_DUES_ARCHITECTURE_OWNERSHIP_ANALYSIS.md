# EDUNOVA — STUDY DUES ARCHITECTURE OWNERSHIP ANALYSIS

**Document Type:** Architecture Ownership Analysis
**Date:** 2026-09-13
**Status:** BOARD-READY — PENDING ARCHITECTURE BOARD DECISION
**Mode:** ANALYSIS ONLY — NO CODE, NO SCHEMA, NO MIGRATION, NO API, NO TESTS, NO ADR CREATION
**Prerequisites:** STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_ARCHITECTURE_REVIEW.md

---

## 1. PURPOSE

This document establishes the architectural decision context for ADR-046 (Lesson Entitlement Ownership). It answers: **Who should own the Lesson Entitlement concept, and what are the boundary, invariant, transaction, and integration implications of each candidate?**

**Business truth is established.** The owner's MAS business evidence — including the 1750 DA study fee, 8-lesson entitlement, prepayment, carry-over, and attendance consumption model — IS authoritative. These are confirmed business facts from the MAS Academy operational model (SD-001 through SD-043).

**Architectural ownership is UNDECIDED.** No ADR or governance document has decided which bounded context owns lesson entitlement, billing account, or payment allocation. This is an architecture gap, not a business truth gap.

**This document does NOT decide ownership.** It analyzes candidates, recommends a direction, and identifies the downstream consequences. Final ownership remains UNDECIDED pending ADR-046.

---

## 2. CURRENT BOUNDED CONTEXT BOUNDARIES

The following boundaries are established by ratified ADRs and must not be weakened or altered by the Study Dues capability.

### 2.1 Finance BC (ADR-035, FROZEN)

| Owned | Not Owned |
|---|---|
| FinancialContract | Enrollment |
| Invoice | Attendance |
| Payment | Academic configuration |
| Refund | Book catalog |
| Monetary truth | Student identity |
| Financial balance | Entitlement (unowned) |

**Finance owns monetary truth.** Financial obligation, invoice, payment, refund, and balance computation belong to Finance. Finance does not own academic enrollment, attendance, book catalog, or student identity.

### 2.2 Enrollment BC

| Owned | Not Owned |
|---|---|
| Enrollment | Financial truth |
| Subject enrollment | Attendance records |
| Group assignment (append-only) | Book catalog |
| Academic enrollment lifecycle | Entitlement (unowned) |

**Enrollment owns the academic enrollment lifecycle.** One enrollment per subject. Enrollment emits events that Finance consumes (`StudyContractRequested`).

### 2.3 Attendance BC (ADR-032)

| Owned | Not Owned |
|---|---|
| LearningSession | Financial truth |
| AttendanceRecord | Monetary amounts |
| Attendance status (PRESENT/LATE/ABSENT/EXCUSED) | Payment state |
| Session scheduling | Entitlement (unowned) |

**Attendance owns attendance recording.** Attendance is a recording surface for session occurrence and student status (ADR-032 §5). Attendance does not own financial facts, entitlement, or credit.

### 2.4 Group / Academic Configuration

| Owned | Not Owned |
|---|---|
| Operational pricing policy (ADR-044) | Monetary truth |
| Level | Financial obligation |
| Subject | Invoice lifecycle |
| Book requirements | Payment |

**Group owns operational pricing.** Finance consumes pricing but does not own it. ADR-044 establishes this boundary.

### 2.5 Books BC (ADR-044)

| Owned | Not Owned |
|---|---|
| BookProduct | Pricing (operational pricing belongs to Group) |
| BookPackage | Payment truth |
| Book configuration | Financial obligations |
| Book catalog | Monetary truth |

**Books own catalog and configuration.** Books do NOT own pricing, payment, or financial truth (ADR-044). Book pricing is operational and belongs to Group.

### 2.6 Invariants Preserved Across All BCs

| Invariant | Source |
|---|---|
| Student ≠ Payer | SD-036, ADR-037, OD-8 |
| Guardian ≠ Billing Account | SD-037, ADR-037 |
| Each concept has exactly ONE owner | Domain-driven design principle |
| No duplicate sources of truth | I-11 |

---

## 3. THE CRITICAL GAP: UNOWNED CONCEPTS

The following concepts exist as confirmed business truth but have NO bounded context owner:

| Concept | Business Truth Status | Owner Status |
|---|---|---|
| Lesson Entitlement | CONFIRMED (SD-012) | **UNOWNED** |
| Entitlement Balance | CONFIRMED (SD-002, SD-022) | **UNOWNED** |
| Entitlement Consumption | CONFIRMED (SD-015) | **UNOWNED** |
| Carry-Over | CONFIRMED (SD-022, SD-023) | **UNOWNED** |
| Billing Account | CONFIRMED (SD-038) | **UNOWNED / DEFERRED** |
| Payment Allocation | CONFIRMED (SD-010, SD-040) | **UNOWNED / DEFERRED** |

**Lesson Entitlement is the critical gap.** Payment creates entitlement (SD-012). Attendance consumes entitlement (SD-015). Carry-over exists (SD-022). But no bounded context owns these concepts. This document analyzes where they should live.

---

## 4. CONCEPT OWNERSHIP MATRIX

| Concept | Current Owner | Study Dues Impact | Ownership Status |
|---|---|---|---|
| FinancialContract | Finance | May need entitlement reference | STABLE |
| Invoice | Finance | May need line items (SD-006) | STABLE |
| Payment | Finance | May need prepayment support (SD-009) | STABLE |
| Refund | Finance | None identified | STABLE |
| Monetary Truth | Finance | Finance continues to own | STABLE |
| Operational Pricing | Group (ADR-044) | Fee source for entitlement | STABLE |
| Enrollment | Enrollment | Entitlement anchor (SD-013) | STABLE |
| Group Membership | Enrollment | Entitlement transfer (SD-031) | STABLE |
| Subject Enrollment | Enrollment | Entitlement scope (SD-014) | STABLE |
| Attendance Record | Attendance | Entitlement consumption trigger (SD-015) | STABLE |
| Attendance Status | Attendance | Consumption semantics input (SD-015/016/017) | STABLE |
| **Lesson Entitlement** | **NONE** | **CRITICAL GAP** | **UNOWNED** |
| **Entitlement Balance** | **NONE** | **CRITICAL GAP** | **UNOWNED** |
| **Entitlement Consumption** | **NONE** | **CRITICAL GAP** | **UNOWNED** |
| **Carry-Over** | **NONE** | **CRITICAL GAP** | **UNOWNED** |
| Billing Account | **NONE** | SD-038/SD-039 | DEFERRED |
| Payment Allocation | **NONE** | SD-010/SD-040 | DEFERRED |
| Book Purchase History | **NONE** | SD-042 | DEFERRED (direction ratified ADR-044) |
| Book Obligation | **NONE** | SD-041 | OPEN |

---

## 5. LESSON ENTITLEMENT OWNERSHIP ANALYSIS

### 5.1 The Question

**Where should the Lesson Entitlement capability live while preserving Finance's ownership of monetary truth and Attendance's ownership of attendance truth?**

### 5.2 Candidate Evaluation

#### Candidate A: Finance BC

**Description:** Finance BC would own lesson entitlement alongside FinancialContract, Invoice, Payment, and Refund.

**Ownership claim:** Entitlement is financially motivated (payment creates entitlement), so Finance should own it.

**Invariants preserved:**
- Payment → Entitlement creation would be within Finance boundary (synchronous consistency)
- Monetary truth and entitlement truth in same boundary

**Invariants at risk:**
- Attendance consumption (SD-015) would cross into Finance boundary — Finance would need to understand attendance status
- Enrollment scope (SD-013, SD-014) would be read by Finance — Finance would need enrollment context
- Group transfer (SD-031) and subject change (SD-033) would require Finance to understand academic operations
- Finance would expand beyond its established boundary of monetary truth

**Lifecycle:** Entitlement created on payment, consumed on attendance, carried over at period end.

**Consistency boundary:** Finance consistency boundary would expand to include attendance consumption events. Payment and entitlement would be strongly consistent; attendance consumption would need event-based coordination.

**Concurrency:** Multiple attendance records consuming entitlement concurrently would need serialization within Finance.

**Integration:** Finance would need to consume attendance status events and potentially group change / enrollment cancellation events. Finance would emit entitlement state events for Attendance/Enrollment to read.

**Assessment:** Finance owning entitlement couples monetary truth with academic/attendance operations. Finance's established boundary is monetary truth. Adding entitlement crosses into academic concepts that Finance has no existing reason to understand. Risk of Finance becoming a god context that owns everything financial AND academic-entitlement-related.

#### Candidate B: Enrollment BC

**Description:** Enrollment BC would own lesson entitlement alongside Enrollment, GroupAssignment, and subject enrollment.

**Ownership claim:** Entitlement is scoped to subject enrollment (SD-013, SD-014), and is affected by group transfer (SD-031) and subject change (SD-033). Enrollment already owns these concepts.

**Invariants preserved:**
- Entitlement scoped to subject enrollment (SD-013, SD-014) — Enrollment already owns subject enrollment scope
- Group transfer preserves entitlement (SD-031) — Enrollment owns GroupAssignment
- Subject change transfers entitlement (SD-033) — Enrollment owns subject enrollment lifecycle

**Invariants at risk:**
- Payment → Entitlement creation (SD-012) crosses into Finance boundary — Enrollment would need to validate payment validity through an integration contract
- Attendance consumption (SD-015) crosses into Attendance boundary — Enrollment would need attendance status through an integration contract
- Monetary truth separation — Enrollment would reference payment validity without owning monetary amounts

**Lifecycle:** Entitlement created based on payment validity, consumed on attendance, carried over at period end.

**Consistency boundary:** Entitlement and enrollment are strongly consistent. Payment validation and attendance consumption are eventual consistency through integration contracts.

**Concurrency:** Group transfer and subject change are within Enrollment boundary (advantage). Attendance consumption is cross-context.

**Integration:** Enrollment would need to receive financial validity signals from Finance and attendance status signals from Attendance. Enrollment would emit entitlement state for Finance (outstanding balance) and Attendance (consumption eligibility).

**Assessment:** Enrollment has natural scope ownership — entitlement is per subject enrollment, and is affected by group and subject changes that Enrollment already manages. The cross-context integrations (payment validity, attendance status) are well-defined one-directional contracts. Risk: Enrollment becomes a coordination point. Mitigation: clear integration contracts with minimal shared state.

**Current recommendation:** Enrollment is the leading candidate because entitlement is scoped to Subject Enrollment and is affected by Group Transfer and Subject Change. Final ownership remains UNDECIDED pending ADR-046.

#### Candidate C: Attendance BC

**Description:** Attendance BC would own lesson entitlement alongside LearningSession and AttendanceRecord.

**Ownership claim:** Consumption happens through attendance (SD-015), so Attendance should own entitlement.

**Invariants preserved:**
- Attendance consumption (SD-015) would be within Attendance boundary (synchronous consistency)
- Consumption semantics (SD-015, SD-016, SD-017) would be owned by Attendance

**Invariants at risk:**
- Payment → Entitlement creation (SD-012) crosses into Finance boundary — Attendance would need to validate payment validity
- Entitlement scope per subject enrollment (SD-013, SD-014) — Attendance would need enrollment context
- Group transfer (SD-031) — Attendance would need to understand enrollment group changes
- Subject change (SD-033) — Attendance would need to understand enrollment subject changes
- Attendance is designed as a simple recording surface (ADR-032 §5) — adding entitlement creation crosses into financial concepts

**Lifecycle:** Entitlement created based on payment validity, consumed on attendance, carried over at period end.

**Consistency boundary:** Consumption and attendance recording would be strongly consistent; payment validation and enrollment changes would need event-based coordination.

**Concurrency:** Attendance consumption would be within Attendance boundary (advantage for idempotency). Payment → entitlement creation would be cross-context.

**Integration:** Attendance would need to receive financial validity signals from Finance and enrollment context from Enrollment. Attendance would emit consumption events for Finance/Enrollment.

**Assessment:** Attendance has natural consumption ownership (SD-015). However, Attendance is a simple recording surface (ADR-032 §5). Adding entitlement creation from payments crosses into financial concepts. Risk of Attendance becoming more than a recording surface. The consumption advantage is real but can be addressed through integration contracts without expanding Attendance's boundary.

#### Candidate D: New Study Dues Bounded Context

**Description:** Dedicated bounded context for lesson entitlement, entitlement balance, entitlement consumption, carry-over.

**Ownership claim:** Study Dues spans Finance (payment validity), Enrollment (scope), and Attendance (consumption) — no existing BC can own it cleanly.

**Minimal BC principle evaluation:**
- Does existing Finance BC own entitlement? No — Finance owns monetary truth.
- Does existing Enrollment BC own entitlement? Not yet — but Enrollment has natural scope ownership.
- Does existing Attendance BC own entitlement? Not yet — but Attendance has natural consumption ownership.
- Domain cohesion: Study Dues spans payment validity, entitlement creation, attendance consumption, carry-over.
- Source-of-truth separation: Entitlement truth would be separate from monetary truth (Finance) and attendance truth (Attendance).
- Cross-context coupling: Study Dues would need to consume events from Finance, Enrollment, and Attendance.

**Assessment:** A new BC is justified ONLY if existing BCs cannot preserve invariants cleanly. Candidate B (Enrollment) may achieve this through integration contracts. A new BC should be the LAST resort, not the first option. The coupling argument cuts both ways — a new BC still needs the same integrations, just in a different location. If Candidate B proves insufficient due to coupling or consistency requirements that exceed Enrollment's boundary, a new BC becomes justified. This requires evidence from ADR-046 analysis, not assumption.

---

## 6. SD-026: FEE → ENTITLEMENT MAPPING

SD-026 (Fee → Entitlement Mapping) remains **OPEN** in both Business Truth and Formal Governance status.

**What SD-026 requires governance over:**

1. **What business rule determines entitlement granted from a financial obligation or payment.** The normal example is 1750 DA → 8 lessons (SD-001, SD-002), but this is an example, not a universal formula. The exact mapping mechanism must be governed.

2. **Who owns that rule.** The entitlement rule owner must be identified — is it a Finance policy, an Enrollment policy, an Academic Configuration policy, or a cross-cutting governance rule?

3. **What source provides the rule.** The authoritative source for the mapping (operational pricing, fee schedule, manual entry, or formula) must be identified.

4. **How the rule interacts with operational pricing.** Group/Academic Configuration owns operational pricing (ADR-044). Finance owns monetary truth. The entitlement rule must bridge these without violating either boundary.

5. **How Finance monetary truth is kept separate from entitlement truth.** The financial amount on a FinancialContract (Finance-owned) must remain distinct from the entitlement count (owner TBD). These are two different truths maintained by potentially different bounded contexts.

**Boundary preservation:**
- Group / Academic Configuration → operational pricing policy
- Finance → financial obligation, invoice, payment, monetary truth
- Entitlement Owner (TBD) → entitlement truth and application of the approved entitlement rule

**Do not assume a mathematical formula.** Do not implement or propose `payment_amount / 1750 * 8` or any similar mapping until SD-026 is governed and ratified.

---

## 7. CARRY-OVER: BUSINESS TRUTH vs OPERATIONAL MECHANICS

**Carry-over exists as confirmed business truth.** The following are established facts from owner/MAS business evidence:

| Rule | Status | Source |
|---|---|---|
| SD-022: Unused entitlement carries over | CONFIRMED | Owner/MAS business evidence |
| SD-023: Carry-over can cross periods | CONFIRMED | Owner/MAS business evidence |

**What remains unresolved is the operational/governance mechanics:**

| Question | Status |
|---|---|
| Definition of the period | OPEN — depends on GD-1 (billing cadence) |
| Period boundaries | OPEN |
| Closing mechanism | OPEN |
| Timing of carry-over | OPEN |
| Academic-year boundary behavior | OPEN |
| Exact balance calculation at close | OPEN |
| Interaction with billing cadence | OPEN — GD-1 unresolved |

**Carry-over exists. Its exact operational mechanics remain subject to governance.** GD-1 may block the operational definition of periods and cadence, but it does NOT invalidate the existence of carry-over as business truth.

---

## 8. INVARIANT OWNERSHIP MATRIX

| Invariant | SD Reference | Candidate Owner | Reason | Boundary Implications |
|---|---|---|---|---|
| **I-1** Entitlement scoped to subject enrollment | SD-013, SD-014 | **Enrollment** (candidate) | Enrollment owns subject enrollment scope | Entitlement entity would live within Enrollment boundary |
| **I-2** Valid payment/prepayment may grant entitlement according to approved rule | SD-012, SD-019, SD-026 (OPEN) | **Entitlement owner** (applies rule) / **Finance** (validates payment) | Finance owns payment validity; entitlement owner applies entitlement rule | Integration contract required between Finance and entitlement owner |
| **I-3** PRESENT/LATE consumes entitlement | SD-015 | **Entitlement owner** (decrements balance) / **Attendance** (records status) | Attendance records status; entitlement owner owns balance | Integration contract required between Attendance and entitlement owner |
| **I-4** EXCUSED preserves entitlement | SD-016 | **Entitlement owner** (no decrement) / **Attendance** (records EXCUSED) | Attendance records status; entitlement owner applies preservation rule | Same integration contract as I-3 |
| **I-5** Unjustified ABSENT remains OPEN | SD-017 | **OPEN** — requires owner decision | SD-017 is OPEN; behavior undefined | Blocking — must be resolved before implementation |
| **I-6** Carry-over exists; operational mechanics remain subject to governance | SD-022, SD-023 | **Entitlement owner** (candidate) | Carry-over is about entitlement balance across periods | Period definition (GD-1) is OPEN |
| **I-7** Group transfer preserves entitlement | SD-031 | **Enrollment** (candidate) | Enrollment owns GroupAssignment | Within Enrollment boundary if Enrollment owns entitlement |
| **I-8** Subject change transfer behavior | SD-033, SD-034 (GOVERNANCE REQUIRED) | **Enrollment** (entitlement transfer, candidate) / **Finance** (price difference if applicable) | Enrollment owns subject enrollment lifecycle; Finance owns monetary calculation | Integration contract between entitlement owner and Finance if price difference applies |
| **I-9** Duplicate attendance must not double-consume | SD-015 (implicit) | **Entitlement owner** (idempotency guard) | Attendance records; entitlement owner ensures idempotent consumption | Integration contract must include idempotency key |
| **I-10** Duplicate payment must not double-grant | SD-012 (implicit) | **Finance** (payment idempotency) + **Entitlement owner** (entitlement idempotency) | Finance prevents duplicate payment; entitlement owner prevents duplicate grant | Both layers need idempotency guards |
| **I-11** No competing entitlement source of truth | All entitlement SDs | **Single owner** (TBD) | Only one BC may create/mutate entitlement | All other BCs read through integration contracts |
| **I-12** Financial balance ≠ entitlement balance | SD-027, SD-012 | **Finance** (financial balance) / **Entitlement owner** (entitlement balance) | Two distinct balances owned by different BCs | No assumption that balances are equal |

---

## 9. TRANSACTION BOUNDARY ANALYSIS

### Scenario A: Payment → Possible Entitlement Grant

**Authoritative source of truth:** Finance (payment recording) → Entitlement Owner (entitlement creation)
**Consistency requirement:** Finance must confirm payment is a valid financial fact before the entitlement owner grants entitlement. Payment validity is synchronous within Finance. Entitlement creation follows through an integration contract.
**Idempotency concern:** HIGH — duplicate payment events must not double-grant entitlement (I-10). Finance must provide an idempotency key. The entitlement owner must deduplicate.
**Failure/retry concern:** If Finance records payment but the integration event fails to reach the entitlement owner, payment exists but entitlement is not granted — temporary inconsistency. Retry must be idempotent.
**Synchronous vs eventual:** Finance payment recording = synchronous. Finance → Entitlement Owner communication = eventual consistency. Acceptable because payment existence is the source of monetary truth; entitlement is derived.

**Note:** ADR-046 does NOT decide the payment integration event. A future integration ADR, if created, must determine: "What authoritative financial fact is sufficient to permit the entitlement owner to grant entitlement?" Possible candidates include: the existing `PaymentRecorded` event, another existing financial fact, a dedicated integration event, or a combination. This is NOT decided here.

### Scenario B: Duplicate Payment Delivery

**Authoritative source of truth:** Finance
**Consistency requirement:** Finance must reject or deduplicate duplicate payments at the payment recording layer. Finance owns this invariant.
**Idempotency concern:** HIGH — Finance must enforce idempotency via idempotency_key on Payment.
**Failure/retry concern:** If operator retries payment recording, Finance must return the same Payment or 409 Conflict.
**Synchronous vs eventual:** Synchronous within Finance. No cross-context concern.

### Scenario C: Attendance → Possible Entitlement Consumption

**Authoritative source of truth:** Attendance (recording) → Entitlement Owner (consumption)
**Consistency requirement:** Attendance records status. The entitlement owner consumes entitlement based on status. Consumption follows through an integration contract.
**Idempotency concern:** HIGH — duplicate attendance status events must not double-consume entitlement (I-09). Attendance must provide an idempotency key. The entitlement owner must deduplicate.
**Failure/retry concern:** If Attendance records status but the integration event fails to reach the entitlement owner, attendance exists but entitlement is not consumed — temporary inconsistency.
**Synchronous vs eventual:** Attendance recording = synchronous. Attendance → Entitlement Owner communication = eventual consistency. Acceptable because attendance record is the source of attendance truth; consumption is derived.

### Scenario D: Duplicate Attendance Delivery

**Authoritative source of truth:** Attendance
**Consistency requirement:** Attendance must reject or deduplicate duplicate attendance records. Attendance owns this invariant.
**Idempotency concern:** HIGH — Attendance must enforce idempotency via enrollment_id + session_id uniqueness or idempotency key.
**Failure/retry concern:** If operator retries attendance recording, Attendance must return the same record or 409 Conflict.
**Synchronous vs eventual:** Synchronous within Attendance. No cross-context concern.

### Scenario E: PRESENT → EXCUSED Correction

**Authoritative source of truth:** Attendance (status correction) → Entitlement Owner (consumption reversal)
**Correct sequence:**
1. Attendance initially records PRESENT.
2. Entitlement consumption occurs (entitlement decremented).
3. Attendance is corrected from PRESENT to EXCUSED.
4. EXCUSED means entitlement must be preserved (SD-016).
5. A compensating/reversal operation is required if consumption had already occurred.

**If the correction event is successfully processed:**
- Attendance = EXCUSED
- Entitlement consumption is reversed (entitlement restored)

**If the correction event fails after Attendance has been corrected:**
- Attendance = EXCUSED
- Entitlement may temporarily remain consumed (eventual-consistency divergence)

**This is temporary eventual-consistency divergence.** A retry/compensating operation must eventually restore the entitlement state to match the corrected attendance status.

**Idempotency concern:** MEDIUM — correction must be idempotent. The entitlement owner must handle "undo consumption" correctly without double-reversal.
**Failure/retry concern:** Compensation retry must restore entitlement to the correct state regardless of how many times it executes.
**Synchronous vs eventual:** Attendance correction = synchronous. Attendance → Entitlement Owner correction = eventual consistency with compensation.

### Scenario F: Group Transfer

**Authoritative source of truth:** Enrollment
**Consistency requirement:** Group transfer is within Enrollment boundary. Entitlement transfers with enrollment (SD-031). If Enrollment owns entitlement, no cross-context transaction needed.
**Idempotency concern:** LOW — group transfer is within Enrollment boundary.
**Failure/retry concern:** Failure is within Enrollment. No cross-context consistency concern.
**Synchronous vs eventual:** Synchronous within Enrollment boundary. No cross-context concern IF the entitlement owner is Enrollment.

**If entitlement owner is NOT Enrollment:** Cross-context transfer coordination required. Consistency and idempotency concerns increase.

### Scenario G: Subject Change

**Authoritative source of truth:** Enrollment (entitlement transfer) + Finance (price difference if applicable, SD-034)
**Consistency requirement:** Enrollment creates new enrollment and handles entitlement transfer (SD-033). If price difference applies (SD-034, GOVERNANCE REQUIRED), Finance calculates and invoices the difference. Two-phase: entitlement transfer + price difference calculation.
**Idempotency concern:** MEDIUM — subject change must be idempotent across entitlement transfer and price difference calculation.
**Failure/retry concern:** If entitlement transfers but Finance fails to calculate price difference, entitlement is transferred but price difference is not invoiced — partial completion.
**Synchronous vs eventual:** Entitlement transfer = within Enrollment boundary (if Enrollment owns entitlement). Finance price difference = eventual after integration event.

### Scenario H: Period Close / Carry-Over

**Authoritative source of truth:** Entitlement Owner (candidate) — carry-over is entitlement balance across periods
**Consistency requirement:** Period close requires computing remaining entitlement and carrying forward (SD-022, SD-023). This is a batch operation within the entitlement owner's boundary. Period definition and mechanics are governed by GD-1 (OPEN).
**Idempotency concern:** MEDIUM — period close must be idempotent. Re-running carry-over must not double-carry.
**Failure/retry concern:** If period close fails mid-computation, entitlement state must be consistent. Partial carry-over must be recoverable.
**Synchronous vs eventual:** Synchronous within the entitlement owner's boundary. No cross-context concern IF period definition is resolved (GD-1 OPEN).

**Carry-over exists as business truth (SD-022, SD-023). Its operational mechanics (period definition, closing mechanism, timing) remain subject to governance (GD-1).**

---

## 10. AGGREGATE BOUNDARY ANALYSIS

**This section discusses modeling questions, NOT approved architecture.** The entitlement owner (TBD by ADR-046) will need to design aggregates as part of later implementation design. This section identifies the modeling questions that arise.

### 10.1 Could Entitlement Belong to an Existing Aggregate?

**Within FinancialContract aggregate (Finance BC):**
- Finance already manages the financial lifecycle. Adding entitlement would keep payment and entitlement in the same consistency boundary.
- However, Finance's established boundary is monetary truth. Entitlement is an academic concept. This would widen Finance's aggregate beyond its current responsibility.

**Within Enrollment aggregate (Enrollment BC):**
- Enrollment already manages the academic lifecycle. Adding entitlement would keep enrollment scope and entitlement in the same consistency boundary.
- This preserves the natural relationship: entitlement is per subject enrollment (SD-013), affected by group transfer (SD-031) and subject change (SD-033).
- Payment and attendance integrations would be cross-context, requiring integration contracts.

**Within AttendanceRecord aggregate (Attendance BC):**
- Attendance already manages status recording. Adding entitlement consumption would keep status and consumption in the same consistency boundary.
- However, Attendance is a recording surface (ADR-032 §5). Adding entitlement creation from payments crosses beyond recording.

### 10.2 Could Entitlement Be a Separate Aggregate Within an Existing BC?

**Separate aggregate within Enrollment BC (possible modeling approach):**
- A new aggregate for entitlement balance, scoped to subject enrollment
- Entities and value objects to be designed later
- Invariants: scoped to subject enrollment (I-1), idempotent consumption (I-9), idempotent grant (I-10)
- This approach preserves Enrollment's natural scope ownership while keeping entitlement as a distinct consistency boundary

**Separate aggregate within Finance BC (possible modeling approach):**
- A new aggregate for entitlement ledger, scoped to financial contract
- This couples monetary and academic concepts within Finance

### 10.3 Would a New BC Be Justified?

See Section 5.2, Candidate D analysis. A new BC is justified ONLY if existing BCs cannot preserve invariants cleanly. This requires evidence from ADR-046 analysis, not assumption.

**These are modeling questions that require later aggregate design.** The choice of aggregate approach depends on the ownership decision in ADR-046 and the integration contracts in future ADRs.

---

## 11. EVENT / INTEGRATION CONTRACT ANALYSIS

### 11.1 Existing Events (Implemented)

| Event | Emitting BC | Consuming BC | Purpose |
|---|---|---|---|
| `StudyContractRequested` | Enrollment | Finance | Requests financial contract |
| `GroupChanged` | Enrollment | — | Records group transfer |
| `EnrollmentCancelled` | Enrollment | — | Terminal status |
| `EnrollmentWithdrawn` | Enrollment | — | Terminal status |
| `AttendanceRecorded` | Attendance | — | Records attendance |
| `LearningSessionCreated` | Attendance | — | Scheduling |

### 11.2 Integration Contracts Required (after ADR-046 decides ownership)

**A future integration ADR will determine:** What authoritative financial fact is sufficient to permit the entitlement owner to grant entitlement?

Possible candidates (NOT decided here):
- The existing `PaymentRecorded` event
- Another existing financial fact
- A dedicated integration event
- A combination of financial facts

**ADR-047 will determine:** What attendance information must flow to the entitlement owner for consumption?

Possible candidates (NOT decided here):
- The existing `AttendanceRecorded` event with status
- A dedicated consumption trigger
- A combination of attendance facts

**These integration contracts are downstream of ADR-046.** They are NOT decided in this document.

### 11.3 Events That Would Need to Exist (ownership-dependent)

If a dedicated entitlement owner is established, the following integration points would need definition in future integration ADRs:

- Finance → Entitlement Owner: financial validity signal (event TBD)
- Attendance → Entitlement Owner: attendance status signal (event TBD)
- Entitlement Owner → Finance: entitlement consumption for outstanding balance (conditional on GD-1 resolution)

**These events are NOT prescribed.** Their exact form, schema, and semantics depend on ADR-046 and future integration ADRs.

---

## 12. BOUNDARY VIOLATIONS AND RISKS

| # | Risk | Description | Severity | Mitigation |
|---|---|---|---|---|
| 1 | **Finance boundary expansion** | If Finance owns entitlement, Finance boundary expands beyond monetary truth to include academic concepts | HIGH | Keep entitlement outside Finance |
| 2 | **Attendance boundary expansion** | If Attendance owns entitlement creation, Attendance expands beyond recording surface | HIGH | Keep entitlement creation outside Attendance |
| 3 | **Enrollment as coordination point** | If Enrollment owns entitlement, Enrollment consumes events from Finance and Attendance | MEDIUM | Well-defined integration contracts with idempotency |
| 4 | **No entitlement owner (current state)** | Business truth exists but no ownership decision | CRITICAL | ADR-046 |
| 5 | **GD-1 unresolved** | Billing cadence OPEN — blocks period mechanics for carry-over and outstanding | HIGH | Resolve GD-1 before implementing entitlement balance |
| 6 | **SD-026 OPEN** | Fee → Entitlement Mapping undefined — blocks entitlement creation logic | HIGH | Owner governance decision required |
| 7 | **SD-017 OPEN** | Unjustified absence behavior undefined — blocks consumption logic for ABSENT | MEDIUM | Owner governance decision required |
| 8 | **Billing Account unowned** | SD-038/SD-039 confirm family billing — no entity, no ownership | LOW (V1) / HIGH (V1.1+) | DEFERRED |
| 9 | **Payment Allocation unowned** | SD-010/SD-040 confirm multi-child payment — no entity, no ownership | LOW (V1) / HIGH (V1.1+) | DEFERRED |
| 10 | **Pricing boundary confusion** | Operational pricing (Group) vs monetary amount (Finance) may be confused | MEDIUM | Preserve ADR-044 boundary |

---

## 13. ADR CANDIDATES

### REQUIRED NOW

| ADR | Title | Why Required |
|---|---|---|
| **ADR-046** | Lesson Entitlement Ownership | No BC owns entitlement. This is the critical gap that blocks all downstream design. Must decide: Finance, Enrollment, Attendance, or new BC. |

### CONDITIONAL AFTER ADR-046

These ADRs are required ONLY IF ADR-046 establishes an ownership boundary that requires integration contracts:

| ADR | Title | Condition |
|---|---|---|
| Payment → Entitlement Integration Contract | Required if entitlement owner is not Finance | ADR-046 must first decide the owner |
| Attendance → Entitlement Consumption Integration Contract | Required if entitlement owner is not Attendance | ADR-046 must first decide the owner |

### FUTURE / DEPENDENT QUESTIONS

These are downstream design questions that may become part of later ADRs, integration contracts, aggregate design, or implementation design decisions — depending on what ADR-046 and future integration ADRs actually decide. They are NOT automatically numbered ADRs:

- Carry-over operational mechanics (period definition, closing mechanism, timing) — depends on GD-1
- Entitlement balance computation — depends on ownership decision and carry-over mechanics
- Outstanding balance integration with entitlement — depends on ownership and GD-1
- Family Billing Account entity shape and ownership — DEFERRED
- Payment Allocation mechanism — DEFERRED
- Books → Finance obligation integration — depends on SD-041 governance
- Subject change price difference mechanism — depends on SD-034 governance
- Transfer serialization strategy — depends on ownership and transfer mechanics
- Entitlement idempotency strategy — part of integration contract design

---

## 14. EXISTING FINANCE ARCHITECTURE: COEXISTENCE ANALYSIS

**Can existing Finance continue to own FinancialContract, Invoice, Payment, Refund, and Monetary Truth while Lesson Entitlement is owned elsewhere?**

**Analysis:** Yes, with well-defined integration contracts.

Finance's current boundary is monetary truth:
- FinancialContract: enrollment-anchored financial obligation
- Invoice: flat amount, auto-issued
- Payment: per-invoice, 6 methods, overpayment rejected (V1)
- Refund: recording only
- Balance: computed from obligation minus payments

If entitlement is owned by another BC (e.g., Enrollment), Finance continues to own all monetary concepts. The integration points are:

1. **Finance provides payment validity** to the entitlement owner (mechanism TBD by future integration ADRs)
2. **Finance receives entitlement consumption signals** for outstanding balance computation (conditional on GD-1)
3. **Finance does NOT own entitlement truth** — entitlement balance, consumption, and carry-over belong to the entitlement owner

**If this separation is insufficient** — for example, if entitlement creation requires synchronous consistency with payment recording that cannot be achieved through integration contracts — then Finance's boundary would need to change. This would require evidence in ADR-046 analysis.

**Current assessment:** Finance-monetary / EntitlementOwner-entitlement separation is architecturally viable. Integration contracts handle the cross-context coordination. No Finance boundary change is required at this stage.

---

## 15. NEW BOUNDED CONTEXT: NECESSITY ANALYSIS

A dedicated Study Dues BC must NOT be justified merely because the domain has several concepts. It must be evaluated against:

| Criterion | Assessment |
|---|---|
| Minimal BC principle | Candidate B (Enrollment) may achieve clean ownership without a new BC |
| Existing Finance BC | Finance owns monetary truth — adding entitlement would expand beyond established boundary |
| Existing Enrollment BC | Enrollment has natural scope ownership — entitlement is per subject enrollment |
| Existing Attendance BC | Attendance has natural consumption ownership — but is a recording surface |
| Domain cohesion | Entitlement spans payment validity, enrollment scope, attendance consumption |
| Source-of-truth separation | Entitlement truth should be separate from monetary truth |
| Operational complexity | Entitlement lifecycle (create, consume, carry-over, transfer) is a distinct concern |
| Cross-context coupling | A new BC still needs the same integrations as Enrollment-owned entitlement |

**Conclusion:** A new BC is NOT yet justified. Candidate B (Enrollment) is the leading candidate for clean ownership. If ADR-046 analysis demonstrates that Enrollment's boundary cannot preserve invariants cleanly — due to coupling, consistency requirements, or operational complexity that exceeds Enrollment's established responsibility — then a new BC becomes justified. This requires evidence, not assumption.

---

## 16. PRESERVED BUSINESS TRUTHS

The following business truths are CONFIRMED and must NOT be reopened, downgraded, or treated as uncertain merely because implementation is unresolved:

| ID | Rule | Business Truth | Formal Governance |
|---|---|---|---|
| SD-001 | Normal study fee = 1750 DA/subject (example) | CONFIRMED | RATIFICATION NEEDED |
| SD-002 | Normal entitlement = 8 lessons (example) | CONFIRMED | RATIFICATION NEEDED |
| SD-005 | Financial obligation belongs to enrollment | CONFIRMED | RATIFIED (ADR-035) |
| SD-007 | One contract per enrollment | CONFIRMED | RATIFIED (ADR-035) |
| SD-008 | Payment against invoice | CONFIRMED | RATIFIED (ADR-035) |
| SD-009 | Prepayment allowed | CONFIRMED | RATIFICATION NEEDED |
| SD-012 | Payment creates lesson entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-013 | Entitlement scope per subject enrollment | CONFIRMED | RATIFICATION NEEDED |
| SD-014 | Entitlement is per-subject | CONFIRMED | RATIFICATION NEEDED |
| SD-015 | PRESENT/LATE consumes entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-016 | EXCUSED preserves entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-018 | Attendance statuses: PRESENT/LATE/ABSENT/EXCUSED | CONFIRMED | RATIFIED (ADR-032) |
| SD-022 | Unused entitlement carries over | CONFIRMED | RATIFICATION NEEDED |
| SD-023 | Carry-over across periods | CONFIRMED | RATIFICATION NEEDED |
| SD-028 | Outstanding does not block attendance | CONFIRMED | RATIFICATION NEEDED |
| SD-031 | Group change transfers entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-032 | Group transfer preserves enrollment | CONFIRMED | RATIFIED (ADR-029) |
| SD-033 | Subject change transfers applicable entitlement | CONFIRMED | RATIFICATION NEEDED |
| SD-034 | Subject change may require price difference | CONFIRMED | GOVERNANCE REQUIRED |
| SD-035 | Subject change = new enrollment | CONFIRMED | IMPLEMENTED |
| SD-036 | Student ≠ Payer | CONFIRMED | RATIFIED (ADR-037) |
| SD-037 | Guardian ≠ Billing Account | CONFIRMED | RATIFIED (ADR-037) |
| SD-038 | Billing Account covers multiple students | CONFIRMED | DEFERRED |
| SD-039 | Family financial responsibility | CONFIRMED | DEFERRED |
| SD-040 | Single payment may cover multiple children | CONFIRMED | DEFERRED |
| SD-041 | Books create financial obligations | CONFIRMED | RATIFICATION NEEDED |
| SD-042 | Book purchase history preserved | CONFIRMED | RATIFIED (direction, ADR-044) |
| SD-043 | Book pricing example, not universal; Group owns pricing | CONFIRMED | RATIFIED (ADR-044) |

**The distinction is mandatory:**
- A rule can be **CONFIRMED** business truth
- while **awaiting governance/architecture decision**
- and **not implemented**

This does not make the business truth uncertain. It makes the formal governance and implementation pending.

---

## 17. RECOMMENDED DECISION SEQUENCE

### Phase 1: Foundational (REQUIRED)

1. **ADR-046 — Lesson Entitlement Ownership** (REQUIRED)
   - Which BC owns entitlement? Candidates: Finance, Enrollment, Attendance, new BC.
   - Enrollment is the leading candidate due to scope ownership (SD-013, SD-014) and transfer relevance (SD-031, SD-033).
   - Final ownership UNDECIDED pending Board decision.

2. **GD-1 Resolution — Billing Cadence** (REQUIRED)
   - Monthly, per-term, or per-subject?
   - Blocks period mechanics for carry-over and outstanding balance.

3. **SD-026 Governance — Fee → Entitlement Mapping** (REQUIRED)
   - Owner must decide the mapping mechanism.
   - Blocks entitlement creation logic.

4. **SD-017 Governance — Unjustified Absence Behavior** (REQUIRED)
   - Owner must decide if ABSENT consumes entitlement.
   - Blocks consumption logic.

### Phase 2: Integration (CONDITIONAL — after ADR-046)

5. **Payment → Entitlement Integration Contract** (CONDITIONAL)
   - Only if ADR-046 establishes an entitlement owner other than Finance.

6. **Attendance → Entitlement Consumption Integration Contract** (CONDITIONAL)
   - Only if ADR-046 establishes an entitlement owner other than Attendance.

### Phase 3: Downstream (FUTURE — dependent on Phase 1–2 outcomes)

- Carry-over operational mechanics
- Entitlement balance computation
- Outstanding balance integration
- Family Billing Account
- Payment Allocation
- Books → Finance obligation integration
- Subject change price difference mechanism

**These are NOT automatically numbered ADRs.** They become formal ADRs only if ADR-046 and future integration ADRs analysis demonstrates they require separate governance.

---

## 18. STOP CONDITION

**STATUS:**
BOARD-READY — PENDING ARCHITECTURE BOARD DECISION

**NEXT DECISION:**
ADR-046 — Lesson Entitlement Ownership

**PURPOSE OF THIS DOCUMENT:**
To establish the architectural decision context for ADR-046. This document analyzes candidates, identifies invariants, maps transaction scenarios, and preserves boundary integrity. It does NOT decide ownership.

**NO IMPLEMENTATION AUTHORIZED.**

- No code
- No schema
- No migration
- No API
- No tests
- No database changes
- No ADR creation
- No aggregate design
- No event schema design
- No integration contract finalization

The Architecture Board must review this analysis and decide ownership in ADR-046 before any implementation proceeds.

---

**END OF DOCUMENT**
