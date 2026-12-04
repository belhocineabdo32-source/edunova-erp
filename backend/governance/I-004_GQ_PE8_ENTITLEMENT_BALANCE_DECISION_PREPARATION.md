# GQ-PE-8 — Entitlement Balance Governance
## Decision Preparation — Draft v0.4 (Repository-Reconciled)

**Status:** DRAFT — NOT RATIFIED
**Decision Authority:** Project Owner
**Implementation Authorization:** NOT GRANTED
**Scope:** Study Dues — Entitlement Balance
**Preferred Candidate:** A2 — Total Entitlement Quantity + Remaining Balance
**Revision:** v0.4
**Revision Basis:** Final Precision Corrections following v0.3 Verification Review

---

## 1. Purpose

Define the business meaning of Entitlement Balance while preserving the established boundaries between Finance, Enrollment, and Attendance.

The proposed model must reflect MAS operational policy and EduNova governance principles.

This document is a decision-preparation artifact. It does not amend existing governance records or authorize implementation.

## 2. Governance Principles

The proposed model must preserve:

1. **Business First** — business reality takes precedence over implementation convenience.
2. **Single Ownership** — Enrollment owns Lesson Entitlement.
3. **Historical Preservation** — important business changes remain traceable.
4. **Financial Traceability** — eligible financial contributions remain independently traceable.
5. **No Duplicate Entitlement** — the same unit cannot be usable in source and destination simultaneously.
6. **Consumption Preservation** — subsequent contributions and transfers cannot restore consumed units, subject to the authorized attendance-correction exception in §9.
7. **Policy Before Software** — governance decisions precede technical implementation.

### 2.1 ADR-046 Historical Clarification

ADR-046's earlier ownership comparison contains a pre-ruling `UNOWNED` description. This is historical context, not the current ownership position.

The later ratified ownership ruling assigns Lesson Entitlement lifecycle, including balance, consumption, carry-over, and transfer semantics, to Enrollment.

## 3. Candidate A2 — Total Entitlement Quantity + Remaining Balance

The proposed model distinguishes:

- **Total Entitlement Quantity:** total units credited to the Enrollment / Subject Entitlement, including direct grants and eligible transfers received.
- **Consumed Quantity:** units consumed under applicable entitlement-consumption rules.
- **Transferred-Out Quantity:** units transferred from the Entitlement to another Entitlement.
- **Remaining Balance:** units remaining after consumption and authorized transfers out.

Conceptual relationship:

`Total = Direct Grants + Transfer In`

`Remaining = Total - Consumed - Transfer Out`

These expressions describe proposed business semantics. They do not prescribe database structure, event architecture, or implementation mechanics.

### 3.1 Terminology Boundary

The term **Entitlement** here refers to the governed business concept associated with Enrollment / Subject.

This document does not decide whether one or multiple physical Entitlement records may exist under a single Enrollment / Subject, nor does it define aggregation across such records.

## 4. Unit Provenance

The proposed model distinguishes two sources:

### DIRECT_GRANT

Units created through the applicable Enrollment entitlement-creation policy following an eligible contribution.

### TRANSFER_IN

Eligible units received from a previous Entitlement following an authorized transfer.

A transfer:

- Is not a new financial contribution.
- Must not be treated as newly earned financial entitlement.
- Must preserve the provenance of the transferred units.
- Must be traceable to its source Entitlement.
- Must have a corresponding source-side transfer-out fact.
- Must not leave the same units usable in both source and destination.

The financial meaning of contributions and allocations remains governed by the existing financial decisions, including SD-026-D-3 and ADR-047 C1.

### 4.1 Event Catalog Gap

Repository reconciliation reported that `governance/DOMAIN_EVENT_CATALOG.md` contains no entitlement transfer events.

This is a catalog gap to be addressed through a separately authorized governance and technical-design process if A2 is ratified.

This document does not define or authorize new events.

## 5. Group Change — SD-031

Proposed interpretation following the Project Owner's preliminary direction:

- Entitlement identity remains associated with the same Enrollment / Subject.
- Remaining quantity is preserved.
- Group change alone does not recalculate existing entitlement.
- New Group configuration applies to subsequent eligible contributions.
- Historical Group Assignment remains traceable.

SD-032 (ratified through ADR-029) is a related anchor for preservation of Enrollment across Group transfer.

Group provides session-configuration input under ADR-047 / SD-026-A (RATIFIED). The application of Group configuration to subsequent eligible contributions must remain consistent with this established boundary.

## 6. Subject Change — SD-033

Proposed interpretation following the Project Owner's preliminary direction:

- Subject change creates a new Enrollment identity.
- Eligible remaining balance transfers to the new Enrollment / Subject Entitlement.
- The previous Entitlement remains a historical record.
- Consumed units do not transfer.
- Transfer does not create new financial entitlement.
- The same transferred units cannot remain usable in both source and destination.
- Different Unit Types must not be assumed equivalent.

SD-035 is **IMPLEMENTED — current V1 behavior**: Subject change creates a new Enrollment. It is cited here as evidence of current system behavior, not as an independently ratified governance decision.

**G-DEC anchors:**

G-DEC-1 (ratified: Entitlement Unit Type configurability) is the direct anchor. G-DEC-2 through G-DEC-5 are ratified companion decisions covering Unit Quantity, Financial Basis, Pricing Ownership Scope, and Pricing Effective Dating.

Any conversion between different Unit Types requires an explicit applicable rule; this draft does not define a conversion formula.

Price differences remain a separate financial concern under SD-034 (**GOVERNANCE REQUIRED — calculation mechanism OPEN**).

## 7. Carry-Over — SD-022 and SD-023

The core principle is preservation of unused entitlement across applicable academic periods.

Carry-over does not create additional units and must not duplicate the existing balance.

Both records are relevant:

- **SD-022:** unused entitlement carries forward.
- **SD-023:** carry-over across periods.

Both remain subject to formal ratification according to the repository's current status.

The following remain open:

- Period definition and boundaries.
- Closing and carry-over timing.
- Academic-year boundary behavior.
- Multiple-Entitlement carry-over semantics.
- Expiry and maximum carry-over rules.
- Institution-specific versus universal policy.

SD-023 is explicitly recognized as a related unresolved governance matter. It is not added to the formally declared GQ-PE-8 hard-dependency list by this document.

## 8. Scenario Validation

| Scenario | Expected behavior | Assessment |
|---|---|---|
| Multiple contributions | Total reflects eligible grants; each contribution remains traceable | Conceptually compatible |
| Partial consumption | Remaining decreases; consumed units are not restored by new contributions or transfers | Compatible subject to correction exception |
| Carry-over | Eligible unused balance persists without duplication | Compatible in principle; operational rules open |
| Group change | Same Enrollment / Subject identity and preserved balance | Compatible in principle |
| Subject change | New identity receives eligible transferred balance | Compatible in principle; transfer controls required |

### 8.1 Current Implementation Gap

Repository reconciliation reports that the current `LessonEntitlement` entity contains `total_lessons` and `consumed_lessons`, without explicit transferred-in, transferred-out, or provenance quantities.

Therefore:

**A2 requires model extension if ratified. The current entity must not be assumed to represent the complete proposed semantics.**

This is an implementation observation, not implementation authorization.

## 9. Mandatory Invariants

The proposed model must preserve:

1. **Non-Duplication:** one unit cannot be usable in multiple source/destination Entitlements simultaneously.
2. **Consumption Preservation:** consumed units cannot be restored by subsequent financial contributions or entitlement transfers.
3. **Authorized Attendance Correction:** an authorized attendance correction may release a previously consumed unit only where the applicable governed policy permits it. Such correction must remain independently traceable.
4. **SD-016 / SD-030 Established Cases:** these decisions govern the established justified-absence entitlement-preservation cases.
5. **SD-017 Open Boundary:** the entitlement effect of `ABSENT` remains OPEN under SD-017. The current implementation behavior for `ABSENT` must not be interpreted as an approved business rule by this decision.
6. **Traceable Balance Evolution:** grants, consumption, authorized corrections, and transfers remain traceable.
7. **Historical Integrity:** source Entitlements remain historically accessible.
8. **Ownership Integrity:** Enrollment remains the authoritative owner of Entitlement.
9. **Financial Separation:** Monetary Remainder is not an Entitlement unit.
10. **No Automatic Usability:** creation or balance does not independently determine usability.
11. **No Financial Reinterpretation:** a transfer is not a new payment or financial contribution.

## 10. Open Governance Questions

The following matters are not decided by selecting A2:

- Multiple Entitlement records under one Enrollment / Subject.
- Aggregation semantics across multiple Entitlements.
- Consumption targeting where multiple Entitlements exist.
- Unit Type conversion during subject change.
- Transfer eligibility and exceptional administrative cases.
- Carry-over mechanics across multiple Entitlements.
- Contribution accumulation and quantity calculation details under GQ-PE-6.
- Cap and over-basis behavior.
- Sub-threshold contribution treatment.
- Monetary Remainder aggregation and ownership.
- Refund and reversal semantics.
- Detailed correction and exception handling beyond the existing SD-016 / SD-030 rules.
- **SD-017 — Unjustified absence entitlement behavior: OPEN / OPEN.** No decision on `ABSENT` entitlement release is made by GQ-PE-8.

These questions must not be silently resolved through implementation assumptions.

## 11. Compatibility and Dependency Status

### 11.1 Declared GQ-PE-8 Dependencies

| Dependency | Current status |
|---|---|
| GQ-PE-1 = YES | RATIFIED — satisfied |
| SD-022 | RATIFICATION NEEDED |
| SD-031 | RATIFICATION NEEDED |
| SD-033 | RATIFICATION NEEDED |

GQ-PE-6 has a soft relationship to GQ-PE-8. The established direction is GQ-PE-6 → GQ-PE-8.

GQ-PE-6 is not a declared hard prerequisite of GQ-PE-8.

SD-023 is a related unresolved carry-over matter, but is not added to the declared hard-dependency set.

**Readiness:** GQ-PE-8 is not ready for final ratification until its declared SD dependencies are formally resolved.

## 12. Explicit Non-Decisions

This preparation does not:

- Ratify A2.
- Amend any existing ADR or SD decision record.
- Change GQ-PE-1, GQ-PE-2, GQ-PE-4, GQ-PE-6, or GQ-PE-7.
- Resolve GQ-IA-25.
- Define database tables, columns, or event schemas.
- Authorize migrations, APIs, code, tests, or implementation.
- Authorize technical design.
- Add SD-023 to the formal GQ-PE-8 hard-dependency set.
- Decide Entitlement record cardinality or aggregation.
- Ratify or resolve SD-017.
- Approve the current implementation's `ABSENT` entitlement behavior.

## 13. Proposed Decision Statement

> The Enrollment / Subject Entitlement shall distinguish Total Entitlement Quantity from Remaining Entitlement Balance.
>
> Total Entitlement Quantity shall account for directly granted units and eligible units transferred into the Enrollment / Subject Entitlement.
>
> Remaining Entitlement Balance shall reflect the eligible quantity remaining after consumption and authorized transfers out.
>
> Transferred units shall preserve their provenance and shall not be treated as newly earned financial entitlement.
>
> Subsequent financial contributions and entitlement transfers shall not restore consumed units.
>
> Authorized attendance corrections may release previously consumed units only where an applicable governed policy permits it. The established justified-absence cases under SD-016 / SD-030 remain distinct from the unresolved `ABSENT` entitlement behavior under SD-017.
>
> Entitlement balance changes shall preserve historical traceability and prevent duplicate usable entitlement across source and destination.

**Proposed Option:** A2 — Total Entitlement Quantity + Remaining Balance.

**Decision Status:** PENDING PROJECT OWNER REVIEW AND FORMAL GOVERNANCE RATIFICATION.

**Implementation Authorization:** NONE.
