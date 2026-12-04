# ADR-046 — Lesson Entitlement Ownership

**Status:** RATIFIED — ARCHITECTURE BOARD APPROVED
**Date:** 2026-09-14
**Mode:** GOVERNANCE / ARCHITECTURE DECISION DOCUMENT ONLY — NO IMPLEMENTATION
**Prerequisites:** STUDY_DUES_BUSINESS_TRUTH.md, STUDY_DUES_ARCHITECTURE_REVIEW.md, STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md
**Note:** ADR-045 (Generic Document & Report Generation Engine) is an existing, unrelated ADR. It is not modified by this document.

---

## 1. Context

The MAS Academy business model includes a Lesson Entitlement concept: when a guardian or payer pays (or prepays) for a student's subject enrollment, the student receives the right to attend a certain number of lessons. Attendance (PRESENT/LATE) consumes entitlement. Excused absence preserves it. Unused entitlement can carry over across periods. Group changes and subject changes affect entitlement transfer.

This business truth is established across 43 governance rules (SD-001 through SD-043) in `governance/STUDY_DUES_BUSINESS_TRUTH.md`. However, no bounded context currently owns the Lesson Entitlement concept. The existing bounded contexts — Finance, Enrollment, Attendance, Group/Academic Configuration, Books — each own specific aspects of the student lifecycle, but entitlement sits in an ownership gap.

This ADR resolves that gap by determining which bounded context should own Lesson Entitlement and its lifecycle.

---

## 2. Decision Question

**Which existing bounded context should own Lesson Entitlement and its lifecycle?**

The candidate owners are:

- **A.** Finance
- **B.** Enrollment
- **C.** Attendance
- **D.** New dedicated Study Dues bounded context

---

## 3. Established Business Truth

The following business truths are CONFIRMED from owner/MAS business evidence and must be preserved by whatever ownership decision is made. They are not reopened by this ADR.

| ID | Rule | Status |
|---|---|---|
| SD-001 | Normal study fee = 1750 DA per subject (business example) | CONFIRMED |
| SD-002 | Normal entitlement = 8 lessons (business example) | CONFIRMED |
| SD-003 | Multiple subjects are supported | CONFIRMED |
| SD-004 | Study fee is per subject enrollment, not per student | CONFIRMED |
| SD-005 | Financial obligation is anchored to enrollment | CONFIRMED (RATIFIED — ADR-035) |
| SD-006 | Study dues may include study fees and books | CONFIRMED |
| SD-007 | One contract per enrollment | CONFIRMED (RATIFIED — ADR-035) |
| SD-008 | Payment is recorded against invoice | CONFIRMED (RATIFIED — ADR-035) |
| SD-009 | Prepayment is allowed | CONFIRMED |
| SD-012 | Payment may create or support lesson entitlement | CONFIRMED |
| SD-013 | Entitlement is scoped to the relevant subject enrollment | CONFIRMED |
| SD-014 | Entitlement is per-subject, not student-global | CONFIRMED |
| SD-015 | PRESENT and LATE consume entitlement | CONFIRMED |
| SD-016 | EXCUSED preserves entitlement | CONFIRMED |
| SD-017 | Unjustified ABSENT behavior remains OPEN | OPEN |
| SD-018 | Attendance statuses: PRESENT/LATE/ABSENT/EXCUSED | CONFIRMED (RATIFIED — ADR-032) |
| SD-022 | Unused entitlement carries over | CONFIRMED |
| SD-023 | Carry-over can cross periods | CONFIRMED |
| SD-026 | Fee → Entitlement Mapping remains OPEN | OPEN |
| SD-027 | Outstanding financial balance exists | CONFIRMED |
| SD-028 | Outstanding does not automatically block attendance | CONFIRMED |
| SD-031 | Group change transfers remaining entitlement as-is | CONFIRMED |
| SD-032 | Group transfer preserves enrollment | CONFIRMED (RATIFIED — ADR-029) |
| SD-033 | Subject change transfers applicable remaining entitlement | CONFIRMED |
| SD-034 | Subject change may require price difference payment | CONFIRMED |
| SD-035 | Subject change = new enrollment | CONFIRMED (IMPLEMENTED) |
| SD-036 | Student ≠ Payer | CONFIRMED (RATIFIED — ADR-037) |
| SD-037 | Guardian ≠ Billing Account | CONFIRMED (RATIFIED — ADR-037) |
| SD-038 | Billing Account covers multiple students | CONFIRMED (DEFERRED) |
| SD-039 | Family financial responsibility | CONFIRMED (DEFERRED) |
| SD-040 | Single payment may cover multiple children | CONFIRMED (DEFERRED) |
| SD-041 | Books create financial obligations | CONFIRMED |
| SD-042 | Book purchase history must be preserved | CONFIRMED (RATIFIED direction — ADR-044) |
| SD-043 | Book pricing is example, not universal; Group owns pricing | CONFIRMED (RATIFIED — ADR-044) |

**Open governance items preserved by this ADR:**

- **SD-017** (unjustified ABSENT behavior) — OPEN, not resolved here
- **SD-026** (fee → entitlement mapping) — OPEN, not resolved here
- **GD-1** (billing cadence / period mechanics) — unresolved, not resolved here
- **Billing Account** — DEFERRED, not resolved here
- **Payment Allocation** — DEFERRED, not resolved here

---

## 4. Current Bounded Context Boundaries

The following boundaries are established by ratified ADRs and must not be weakened by this decision.

### Finance BC (ADR-035, FROZEN)

Finance owns: FinancialContract, Invoice, Payment, Refund, monetary truth, financial settlement.

Finance does NOT own: enrollment, attendance, academic configuration, book catalog, entitlement.

### Enrollment BC (ADR-029, APPROVED)

Enrollment owns: Enrollment, subject enrollment, group assignment (append-only history), academic enrollment lifecycle.

Enrollment does NOT own: financial facts, attendance records, book catalog, entitlement.

### Attendance BC (ADR-032, APPROVED)

Attendance owns: LearningSession, AttendanceRecord, attendance statuses (PRESENT/LATE/ABSENT/EXCUSED), session scheduling.

Attendance does NOT own: financial facts, monetary amounts, payment state, entitlement.

### Group / Academic Configuration (ADR-044, RATIFIED)

Group owns: operational pricing policy, Level, Subject, book requirements.

Group does NOT own: monetary truth, financial obligations, invoice lifecycle, payment.

### Books BC (ADR-044, RATIFIED)

Books own: BookProduct, BookPackage, BookPackageItem, book catalog, book configuration.

Books do NOT own: pricing (Group owns), payment truth, monetary truth, financial obligations.

### Cross-Cutting Invariants

| Invariant | Source |
|---|---|
| Student ≠ Payer | SD-036, ADR-037, OD-8 |
| Guardian ≠ Billing Account | SD-037, ADR-037 |
| Each concept has exactly one owner | Domain-driven design principle |
| No duplicate sources of truth | Architectural invariant |

---

## 5. Ownership Gap

The following concepts exist as confirmed business truth but have no bounded context owner:

| Concept | Business Truth | Owner |
|---|---|---|
| Lesson Entitlement | CONFIRMED (SD-012) | **UNOWNED** |
| Entitlement Balance | CONFIRMED (SD-002, SD-022) | **UNOWNED** |
| Entitlement Consumption | CONFIRMED (SD-015) | **UNOWNED** |
| Carry-Over | CONFIRMED (SD-022, SD-023) | **UNOWNED** |

This ADR resolves the ownership of these four concepts by assigning them to a single bounded context.

---

## 6. Candidate A — Finance

### Description

Finance BC would own lesson entitlement alongside FinancialContract, Invoice, Payment, and Refund.

### Ownership Claim

Entitlement is financially motivated (payment creates entitlement per SD-012), so Finance should own it.

### Invariants Preserved

- Payment → Entitlement creation would be within Finance boundary (synchronous consistency).
- Monetary truth and entitlement truth in the same boundary.

### Invariants at Risk

- **Attendance consumption (SD-015):** Finance would need to understand attendance status (PRESENT/LATE/EXCUSED) to decrement or preserve entitlement. This crosses Finance's boundary into academic operations.
- **Enrollment scope (SD-013, SD-014):** Finance would need to read enrollment context to scope entitlement to subject enrollment.
- **Group transfer (SD-031):** Finance would need to understand enrollment group changes to transfer entitlement.
- **Subject change (SD-033):** Finance would need to understand enrollment subject changes to transfer and adjust entitlement.

### Lifecycle

Entitlement created on payment, consumed on attendance, carried over at period end.

### Consistency Boundary

Finance's consistency boundary would expand to include attendance consumption events. Payment and entitlement would be strongly consistent; attendance consumption would need event-based coordination.

### Concurrency

Multiple attendance records consuming entitlement concurrently would need serialization within Finance.

### Integration

Finance would need to consume attendance status events and potentially group change / enrollment cancellation events. Finance would emit entitlement state events for Attendance/Enrollment to read.

### Assessment

Finance owning entitlement couples monetary truth with academic/attendance operations. Finance's established boundary is monetary truth (ADR-035, FROZEN). Adding entitlement crosses into academic concepts that Finance has no existing reason to understand. Risk: Finance becomes a god context owning everything financial AND academic-entitlement-related. The boundary expansion is significant and violates the established Finance BC contract.

---

## 7. Candidate B — Enrollment

### Description

Enrollment BC would own lesson entitlement alongside Enrollment, GroupAssignment, and subject enrollment.

### Ownership Claim

Entitlement is scoped to subject enrollment (SD-013, SD-014), and is affected by group transfer (SD-031) and subject change (SD-033). Enrollment already owns these concepts.

### Invariants Preserved

- **Entitlement scoped to subject enrollment (SD-013, SD-014):** Enrollment already owns subject enrollment scope. Entitlement naturally belongs to the same boundary.
- **Group transfer preserves entitlement (SD-031):** Enrollment owns GroupAssignment. Entitlement transfer on group change stays within the Enrollment boundary.
- **Subject change transfers entitlement (SD-033):** Enrollment owns subject enrollment lifecycle. Entitlement transfer on subject change stays within the Enrollment boundary.
- **Enrollment identity preserved:** Entitlement remains tied to enrollment identity throughout its lifecycle.

### Invariants at Risk

- **Payment → Entitlement creation (SD-012):** Crosses into Finance boundary. Enrollment would need to receive a financial validity signal from Finance through an integration contract. This is an integration concern, not an ownership concern.
- **Attendance consumption (SD-015):** Crosses into Attendance boundary. Enrollment would need to receive attendance status from Attendance through an integration contract. This is an integration concern, not an ownership concern.
- **Monetary truth separation:** Enrollment references payment validity without owning monetary amounts. This preserves the Finance boundary.

### Lifecycle

Entitlement created based on financial validity signal, consumed on attendance status, carried over at period end, transferred on group/subject changes.

### Consistency Boundary

Entitlement and enrollment are strongly consistent. Payment validation and attendance consumption cross bounded-context boundaries and will require explicit integration contracts. The consistency model and interaction mechanism are not decided by ADR-046.

### Concurrency

Group transfer and subject change are within Enrollment boundary (advantage). Attendance consumption is cross-context but managed through integration contracts.

### Integration

Enrollment would receive financial validity signals from Finance and attendance status signals from Attendance. Enrollment may participate in downstream integration contracts with Finance and Attendance as required. The exact direction, event or fact, payload, consumer, and semantics of those contracts are intentionally undecided and must be determined by future integration governance.

### Assessment

Enrollment has natural scope ownership. Entitlement is per subject enrollment, and is affected by group and subject changes that Enrollment already manages. The required cross-context interactions (payment validity, attendance status) are identifiable and can be expressed as explicit integration contracts. Their exact contracts remain downstream decisions. Risk: Enrollment becomes a coordination point. Mitigation: clear integration contracts with minimal shared state.

---

## 8. Candidate C — Attendance

### Description

Attendance BC would own lesson entitlement alongside LearningSession and AttendanceRecord.

### Ownership Claim

Consumption happens through attendance (SD-015), so Attendance should own entitlement.

### Invariants Preserved

- **Attendance consumption (SD-015):** Would be within Attendance boundary (synchronous consistency).
- **Consumption semantics (SD-015, SD-016, SD-017):** Would be owned by Attendance.

### Invariants at Risk

- **Payment → Entitlement creation (SD-012):** Crosses into Finance boundary. Attendance would need to validate payment validity.
- **Entitlement scope per subject enrollment (SD-013, SD-014):** Attendance would need enrollment context to scope entitlement.
- **Group transfer (SD-031):** Attendance would need to understand enrollment group changes.
- **Subject change (SD-033):** Attendance would need to understand enrollment subject changes.
- **Attendance is a recording surface (ADR-032 §5):** Adding entitlement creation from payments crosses into financial concepts. This contradicts Attendance's established role.

### Lifecycle

Entitlement created based on financial validity, consumed on attendance, carried over at period end.

### Consistency Boundary

Consumption and attendance recording would be strongly consistent; payment validation and enrollment changes would need event-based coordination.

### Concurrency

Attendance consumption would be within Attendance boundary (advantage for idempotency). Payment → entitlement creation would be cross-context.

### Integration

Attendance would need to receive financial validity signals from Finance and enrollment context from Enrollment. Attendance would emit consumption events for Finance/Enrollment.

### Assessment

Attendance has natural consumption ownership (SD-015). However, Attendance is a simple recording surface (ADR-032 §5). Adding entitlement creation from payments crosses into financial concepts. Risk: Attendance becomes more than a recording surface. The consumption advantage is real but can be addressed through integration contracts without expanding Attendance's boundary.

---

## 9. Candidate D — New Study Dues Bounded Context

### Description

Dedicated bounded context for lesson entitlement, entitlement balance, entitlement consumption, carry-over.

### Ownership Claim

Study Dues spans Finance (payment validity), Enrollment (scope), and Attendance (consumption) — no existing BC can own it cleanly.

### Minimal BC Principle Evaluation

| Criterion | Assessment |
|---|---|
| Does Finance own entitlement? | No — Finance owns monetary truth. |
| Does Enrollment own entitlement? | Not yet — but Enrollment has natural scope ownership. |
| Does Attendance own entitlement? | Not yet — but Attendance has natural consumption ownership. |
| Domain cohesion | Entitlement spans payment validity, entitlement creation, attendance consumption, carry-over. |
| Source-of-truth separation | Entitlement truth would be separate from monetary truth (Finance) and attendance truth (Attendance). |
| Cross-context coupling | A new BC would need to consume events from Finance, Enrollment, and Attendance. |

### Assessment

A new BC is justified ONLY if existing BCs cannot preserve invariants cleanly. The analysis in Sections 6–8 demonstrates that Enrollment (Candidate B) can preserve the critical invariants through integration contracts. A new BC should be the LAST resort. The coupling argument cuts both ways — a new BC still needs the same integrations, just in a different location. This introduces additional bounded-context complexity, duplicated concepts, cross-context synchronization overhead, migration cost, and integration complexity without clear benefit over Enrollment-owned entitlement.

If ADR-046 analysis demonstrates that Enrollment's boundary cannot preserve invariants cleanly — due to coupling, consistency requirements, or operational complexity that exceeds Enrollment's established responsibility — then a new BC becomes justified. This requires evidence, not assumption. The current evidence does not support this conclusion.

---

## 10. Comparative Evaluation

| Criterion | Finance | Enrollment | Attendance | New BC |
|---|---|---|---|---|
| Domain affinity | Financial | Academic | Recording | Cross-cutting |
| Existing BC responsibility | Monetary truth | Academic lifecycle | Attendance recording | None |
| Lifecycle ownership | Would expand | Natural fit | Would expand | Clean but complex |
| Subject-enrollment scope (SD-013) | Cross-context | Within boundary | Cross-context | Cross-context |
| Group transfer (SD-031) | Cross-context | Within boundary | Cross-context | Cross-context |
| Subject transfer (SD-033) | Cross-context | Within boundary | Cross-context | Cross-context |
| Carry-over | Cross-context | Within boundary | Cross-context | Cross-context |
| Attendance consumption (SD-015) | Cross-context | Cross-context | Within boundary | Cross-context |
| Finance integration | Within boundary | Identifiable interaction | Identifiable interaction | Identifiable interaction |
| Boundary expansion risk | HIGH | LOW | HIGH | LOW (but new BC cost) |
| Duplicated source of truth risk | LOW | LOW | LOW | MEDIUM (new boundary) |
| Consistency implications | Complex | Manageable | Complex | Complex |
| Governance complexity | HIGH | MEDIUM | HIGH | HIGH |
| Migration complexity | HIGH | MEDIUM | HIGH | HIGH |
| Fit with EduNova architecture | Poor | Good | Poor | Acceptable |

### Why Enrollment Is Preferred

1. **Natural scope ownership:** Entitlement is per subject enrollment (SD-013, SD-014). Enrollment already owns subject enrollment scope.
2. **Transfer invariants preserved:** Group transfer (SD-031) and subject change (SD-033) are within Enrollment boundary.
3. **Minimal boundary expansion:** Enrollment gains entitlement lifecycle but does not cross into financial or attendance recording concerns.
4. **Identifiable integration interactions:** Payment validity (Finance → Enrollment) and attendance status (Attendance → Enrollment) are identifiable one-directional interactions that can be expressed as explicit integration contracts. Their exact contracts remain downstream decisions.
5. **Existing architectural precedent:** Enrollment already emits `StudyContractRequested` for Finance consumption. The same pattern extends to entitlement integration.
6. **No new bounded context required:** Avoids the complexity, migration cost, and cross-context synchronization of a new BC.

---

## 11. Recommendation

**Recommendation: Enrollment should own Lesson Entitlement, subject to Architecture Board approval.**

The analysis demonstrates that Enrollment is the leading candidate because:
- Entitlement is scoped to subject enrollment (SD-013, SD-014)
- Entitlement is affected by group transfer (SD-031) and subject change (SD-033), both within Enrollment boundary
- Cross-context interactions with Finance (payment validity) and Attendance (attendance status) are identifiable and can be expressed as explicit integration contracts; their exact contracts remain downstream decisions
- No new bounded context is required
- Boundary expansion is minimal and consistent with Enrollment's existing responsibility

This is only a recommendation. The Architecture Board must approve this decision.

---

## 12. Proposed Ownership Boundary

If the Architecture Board approves Enrollment as the owner of Lesson Entitlement, the ownership boundary is:

### Enrollment Owns

- Lesson Entitlement lifecycle (creation, consumption, carry-over, transfer)
- Entitlement scope (per subject enrollment)
- Remaining entitlement
- Carry-over state
- Transfer semantics associated with enrollment, group, and subject changes
- Entitlement truth (the authoritative source for how much entitlement a student has)

### Attendance Owns (unchanged)

- Attendance records (AttendanceRecord)
- Session records (LearningSession)
- Attendance statuses (PRESENT/LATE/ABSENT/EXCUSED)
- Attendance recording

Attendance consumes entitlement but does not thereby become its owner. Attendance is the authoritative source for whether a student was present, late, absent, or excused. Enrollment uses this information to determine entitlement consumption.

### Finance Owns (unchanged)

- Financial obligations (FinancialContract)
- Invoices
- Payments
- Refunds
- Monetary settlement
- Financial balance

Finance may provide the authoritative financial fact that causes entitlement creation, but Finance does not own the educational entitlement. Finance is the authoritative source for how much a student has paid and how much remains outstanding.

### Group / Academic Configuration Owns (unchanged)

- Operational pricing policy
- Academic configuration (Level, Subject, book requirements)

### Books Owns (unchanged)

- Book catalog (BookProduct, BookPackage, BookPackageItem)
- Book configuration
- Operational book purchase history (as ratified by ADR-044)

---

## 13. Integration Principles

Ownership does not mean isolation. The owning BC may consume facts from other BCs. The following integration relationships are anticipated but NOT defined by this ADR. They are downstream decisions.

### Payment → Possible Entitlement Grant

Finance records payment. The entitlement owner (Enrollment) receives a financial validity signal and creates or maintains entitlement. The exact mechanism for this integration is NOT decided by ADR-046. It requires a future integration contract.

**Important:** ADR-046 does NOT assume an event named `PaymentValidityConfirmed`. The exact authoritative financial fact that permits entitlement creation is a downstream decision.

### Attendance → Possible Entitlement Consumption

Attendance records status. The entitlement owner (Enrollment) receives attendance information and determines consumption. The exact mechanism for this integration is NOT decided by ADR-046. It requires a future integration contract.

### Group Change → Entitlement Transfer

Group transfer is within Enrollment boundary. Entitlement transfer follows enrollment group assignment. No cross-context integration required if Enrollment owns entitlement.

### Subject Change → Entitlement Transfer / Adjustment

Subject change is within Enrollment boundary. Entitlement transfer follows enrollment subject lifecycle. Price difference (SD-034) may require Finance integration. The exact mechanism is NOT decided by ADR-046.

### Period Transition → Carry-Over

Carry-over is within Enrollment boundary. Period definition and mechanics are governed by GD-1 (OPEN). The exact mechanism is NOT decided by ADR-046.

---

## 14. Consistency / Transaction Analysis

### Duplicate Payment

**Authoritative source:** Finance. Finance must preserve payment idempotency. The concrete duplicate-handling mechanism is a downstream implementation decision. This is Finance's invariant. No cross-context concern.

### Duplicate Attendance

**Authoritative source:** Attendance. Attendance must preserve attendance-record idempotency. The concrete duplicate-handling mechanism is a downstream implementation decision. This is Attendance's invariant. No cross-context concern.

### Payment Followed by Entitlement Creation

**Authoritative source:** Finance (payment) → Enrollment (entitlement creation). Finance remains authoritative for the payment fact. Entitlement creation depends on a downstream integration contract whose consistency model, sequencing, and delivery semantics are not decided by ADR-046. If the integration fails, payment exists but entitlement is not granted — temporary inconsistency is possible. The concrete retry and idempotency strategy are downstream implementation decisions.

### Attendance Followed by Entitlement Consumption

**Authoritative source:** Attendance (recording) → Enrollment (consumption). Attendance remains authoritative for attendance status. Entitlement consumption depends on a downstream integration contract whose consistency model, sequencing, and delivery semantics are not decided by ADR-046. If the integration fails, attendance exists but entitlement is not consumed — temporary inconsistency is possible.

### Attendance Correction (PRESENT → EXCUSED)

**Authoritative source:** Attendance (corrects status) → Enrollment (consumption reversal). Attendance corrects status from PRESENT to EXCUSED. EXCUSED means entitlement must be preserved (SD-016). If consumption had already occurred, a compensating/reversal operation is required. The exact integration mechanism, consistency model, and delivery semantics are not decided by ADR-046. Temporary inconsistency is possible until the integration completes.

### Group Transfer

**Authoritative source:** Enrollment. Group transfer is within Enrollment boundary. Entitlement transfers with enrollment (SD-031). If Enrollment owns entitlement, no cross-context transaction needed.

### Subject Change

**Authoritative source:** Enrollment (entitlement transfer) + Finance (price difference if applicable, SD-034). Entitlement transfer is within Enrollment boundary. Subject change may require a separate Finance-side financial adjustment if SD-034 is governed accordingly. The transaction boundary, sequencing, consistency model, and integration mechanism are not decided by this ADR.

### Period Close / Carry-Over

**Authoritative source:** Enrollment (entitlement owner). Carry-over requires computing remaining entitlement and carrying forward (SD-022, SD-023). This is within Enrollment boundary. Period definition and mechanics are governed by GD-1 (OPEN). The exact mechanism is NOT decided by ADR-046.

---

## 15. Invariants

The following invariants must be preserved by the ownership decision:

| # | Invariant | SD Reference | Owner (if Enrollment approved) |
|---|---|---|---|
| 1 | Entitlement has one authoritative owner | — | Enrollment |
| 2 | Entitlement is scoped to the correct subject enrollment | SD-013, SD-014 | Enrollment |
| 3 | PRESENT/LATE consumption is represented correctly | SD-015 | Enrollment (consumes based on Attendance status) |
| 4 | EXCUSED preserves entitlement | SD-016 | Enrollment (no decrement for EXCUSED) |
| 5 | Group transfer preserves remaining entitlement | SD-031 | Enrollment (within boundary) |
| 6 | Subject change transfers applicable entitlement | SD-033 | Enrollment (within boundary) |
| 7 | Carry-over does not lose valid remaining entitlement | SD-022, SD-023 | Enrollment (within boundary) |
| 8 | Duplicate attendance must not cause duplicate consumption | SD-015 (implicit) | Enrollment (idempotency guard) |
| 9 | Financial debt does not automatically block attendance | SD-028 | Preserved (Finance and Attendance boundaries unchanged) |
| 10 | Finance remains the sole owner of monetary truth | ADR-035 | Finance (unchanged) |
| 11 | Attendance remains the authoritative owner of attendance records | ADR-032 | Attendance (unchanged) |
| 12 | No second source of truth is created | — | Single owner: Enrollment |

---

## 16. Non-Decisions / Deferred Decisions

This ADR explicitly does NOT decide:

| Item | Status | Reason |
|---|---|---|
| SD-017 — Unjustified ABSENT behavior | OPEN | Requires owner governance decision |
| SD-026 — Fee → Entitlement Mapping | OPEN | Requires owner governance decision |
| Exact fee → entitlement formula | OPEN | Depends on SD-026 |
| Variable-session charging mechanics | OPEN | Depends on SD-025 |
| Exact carry-over mechanics | OPEN | Depends on GD-1 (billing cadence) |
| Billing Account entity | DEFERRED | Known but deferred for V1 |
| Payment Allocation mechanism | DEFERRED | Known but deferred for V1 |
| Detailed Payment → Entitlement integration contract | NOT YET | Downstream of ADR-046 |
| Detailed Attendance → Entitlement integration contract | NOT YET | Downstream of ADR-046 |
| Subject-change price-difference calculation | NOT YET | Depends on SD-034 governance |
| Exact transaction / idempotency strategy | NOT YET | Implementation design |
| Database schema | NOT YET | Implementation design |
| API design | NOT YET | Implementation design |
| Event payloads / schemas | NOT YET | Implementation design |
| Implementation details | NOT YET | Requires separate authorization |

---

## 17. Consequences

### Positive Consequences

1. **Ownership gap resolved.** Lesson Entitlement has a clear, single owner.
2. **Boundary integrity preserved.** Finance keeps monetary truth. Attendance keeps attendance recording. Enrollment keeps academic lifecycle.
3. **Transfer invariants preserved.** Group transfer and subject change remain within Enrollment boundary.
4. **No new bounded context required.** Avoids additional BC complexity and migration cost.
5. **Cross-context interactions are identifiable.** The required interactions from Finance and Attendance to Enrollment can be expressed as explicit integration contracts. Their exact contracts remain downstream decisions.
6. **Existing architectural pattern extended.** Enrollment already emits `StudyContractRequested` for Finance. The same pattern extends to entitlement integration.

### Negative Consequences

1. **Enrollment becomes a coordination point.** Enrollment consumes events from Finance (payment validity) and Attendance (attendance status). This increases Enrollment's integration surface.
2. **Enrollment boundary expands.** Entitlement lifecycle is a new responsibility for Enrollment. The boundary must be carefully managed.
3. **Cross-context consistency considerations.** Payment → entitlement creation and attendance → entitlement consumption cross bounded-context boundaries. The final consistency model depends on downstream integration-contract decisions. Temporary inconsistencies are possible.

### Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Enrollment coordination complexity | MEDIUM | Clear integration contracts, minimal shared state |
| Temporary inconsistency (payment/entitlement) | MEDIUM | Idempotent integration, retry mechanisms |
| Temporary inconsistency (attendance/consumption) | MEDIUM | Idempotent integration, retry mechanisms |
| GD-1 blocks carry-over mechanics | HIGH | Resolve GD-1 before implementing carry-over |
| SD-026 blocks entitlement creation | HIGH | Owner governance decision required |
| SD-017 blocks consumption logic | MEDIUM | Owner governance decision required |

### Migration Implications

- Entitlement ownership assignment is an architectural decision, not a database migration.
- Implementation will require a persistence design for Lesson Entitlement within the owning bounded context. The concrete schema, aggregate structure, tables, and persistence strategy are implementation-design decisions and are not decided by this ADR.
- All migrations must be additive per ADR-028.

### Governance Dependencies

- **GD-1 (billing cadence):** Must be resolved before implementing carry-over mechanics and entitlement balance computation.
- **SD-026 (fee → entitlement mapping):** Must be resolved before implementing entitlement creation logic.
- **SD-017 (unjustified ABSENT):** Must be resolved before implementing consumption logic for ABSENT status.

---

## 18. Dependencies

This ADR depends on and references:

| Document | Relationship |
|---|---|
| `governance/STUDY_DUES_BUSINESS_TRUTH.md` | Authoritative business truth (SD-001 through SD-043) |
| `governance/STUDY_DUES_ARCHITECTURE_REVIEW.md` | Architecture review of ownership candidates |
| `governance/STUDY_DUES_ARCHITECTURE_OWNERSHIP_ANALYSIS.md` | Board-ready analysis (basis for this ADR) |
| ADR-029 (Enrollment Domain Extension) | Enrollment BC ownership and lifecycle |
| ADR-032 (Attendance Domain Modernization) | Attendance BC ownership and recording surface |
| ADR-035 (Finance Domain Modernization) | Finance BC ownership and monetary truth |
| ADR-037 (Students Domain Modernization) | Student ≠ Payer, Guardian ≠ Billing Account |
| ADR-044 (Configuration-Driven Academic Model) | Group owns operational pricing, Books catalog |

---

## 19. Architecture Board Decision

**Status:** APPROVED

**Decision:** Enrollment BC owns Lesson Entitlement and its lifecycle, including entitlement balance, consumption, carry-over, and transfer semantics.

**Decision Date:** 2026-09-14

**Rationale:** Enrollment is the best existing bounded context because entitlement is scoped to subject enrollment and is directly affected by group transfer and subject change, which are already Enrollment responsibilities. Finance remains authoritative for monetary truth, while Attendance remains authoritative for attendance records and statuses. Cross-context interactions are required but their exact integration contracts remain downstream governance decisions.

---

**ADR-046 RATIFIED — ARCHITECTURE BOARD APPROVED. No implementation was performed.**
