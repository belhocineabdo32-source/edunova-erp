# CORE-001A — Certification Note Closure Report

**Date:** 2026-07-29
**Scope:** Close all 8 certification notes from CORE-001
**Target:** CERTIFIED (upgrade from CERTIFIED WITH NOTES)

---

## Note Closure Summary

| # | Description | Category | Severity | Resolution | Status |
|---|---|---|---|---|---|
| N1 | 3 BCs (Program, Group, Enrollment) missing boundary review docs | Documentation | Low | Closed — docs created | ✓ CLOSED |
| N2 | 6 events with "Payload undefined" in governance DOMAIN_EVENT_CATALOG.md | Documentation | Low | Closed — catalog created with all payloads | ✓ CLOSED |
| N3 | 7 Scheduling events with no specified consumers | Documentation | Low | Closed — consumers documented in catalog | ✓ CLOSED |
| N4 | 4 Finance consumed events marked "Planned" | Deferred Feature | Low | Deferred — v1.1 target | 🔄 DEFERRED |
| N5 | BR-001 to BR-007 numbering collision (Admission, Program, Attendance) | Governance | Low | Accepted Risk — per-BC prefixes used in code | ✓ ACCEPTED RISK |
| N6 | Shared kernel DomainEvent lacks mandatory metadata (Finance overrides) | Architecture | Low | Closed — shared DomainEvent already has all metadata | ✓ CLOSED |
| N7 | No unified cross-BC traceability matrix | Traceability | Note | Closed — TRACEABILITY_INDEX.md created | ✓ CLOSED |
| N8 | C8 (Price snapshot), C9 (Refund coordination) deferred | Deferred Feature | Low | Deferred — confirmed v1.1 target | 🔄 DEFERRED |

---

## Detailed Analysis

### N1 — Missing Boundary Review Docs

| Detail | Value |
|---|---|
| **Category** | Documentation |
| **Affected BCs** | Program, Group, Enrollment |
| **Severity** | Low |
| **Resolution** | Closed |
| **Action Taken** | Created governance/PROGRAM_BOUNDARY_REVIEW.md, governance/GROUP_BOUNDARY_REVIEW.md, governance/ENROLLMENT_BOUNDARY_REVIEW.md |
| **Evidence** | Each doc defines owned/not-owned capabilities, shared kernel deps, cross-BC event boundaries, and integrity verification. |

### N2 — Events with "Payload undefined" in Governance Catalog

| Detail | Value |
|---|---|
| **Category** | Documentation |
| **Affected BCs** | Admission, Enrollment (as reported by CORE-001) |
| **Severity** | Low |
| **Resolution** | Closed |
| **Action Taken** | Created governance/DOMAIN_EVENT_CATALOG.md with all 87 events documented. Every event has fully specified payloads derived from source code. All 6 previously-undefined payloads are now defined. |
| **Evidence** | DOMAIN_EVENT_CATALOG.md — Events Missing Payload Definitions: 0. |

### N3 — Scheduling Events with No Consumers

| Detail | Value |
|---|---|
| **Category** | Documentation |
| **Affected BCs** | Scheduling |
| **Severity** | Low |
| **Resolution** | Closed |
| **Action Taken** | Documented all Scheduling event consumers in DOMAIN_EVENT_CATALOG.md. ScheduleCreated → Group BC, SessionsGenerated → Teaching BC, SessionCancelled → Teaching BC, TeacherReplaced → Teaching BC, CarryForwardCreated → Group BC. |
| **Evidence** | DOMAIN_EVENT_CATALOG.md — Scheduling BC section. |

### N4 — Finance Consumed Events Marked "Planned"

| Detail | Value |
|---|---|
| **Category** | Deferred Feature |
| **Affected BCs** | Finance |
| **Severity** | Low |
| **Resolution** | Deferred |
| **Events** | LessonConsumed, LessonNotConsumed, SupplementaryRequired, BookPackageAssigned |
| **Business Justification** | These handlers require integration logic that spans Attendance/Assessment/Program BCs. They are not required for basic billing operations. The consumed event ACL classes exist; only the handler logic is pending. |
| **Technical Justification** | Implementing these handlers requires defining the business rules for how each event triggers financial actions (e.g., LessonConsumed → lesson-based billing trigger). This is a "nice to have" feature that augments, rather than enables, core billing functionality. |
| **Target Milestone** | v1.1 |
| **Owner** | Finance BC Team |

### N5 — BR-001 to BR-007 Numbering Collision

| Detail | Value |
|---|---|
| **Category** | Governance |
| **Affected BCs** | Admission, Program, Attendance |
| **Severity** | Low |
| **Resolution** | Accepted Risk |
| **Rationale** | The BR-001–007 range is shared between three BCs in the BUSINESS_RULES_INDEX.md. However, every BC uses per-BC prefixes in source code (BR-ADM, BR-PRO/BR-061, BR-ATT). No implementation ambiguity exists. The governance-level numbering is a secondary concern that can be resolved in a future governance cleanup pass. |
| **Impact if not addressed** | None — implementation correctness is unaffected. |

### N6 — Shared Kernel DomainEvent Lacks Mandatory Metadata

| Detail | Value |
|---|---|
| **Category** | Architecture |
| **Affected BCs** | All |
| **Severity** | Low |
| **Resolution** | Closed |
| **Action Taken** | Verified by source code inspection. The shared `DomainEvent` class at `app/domains/shared/domain_event.py` already includes: event_id, occurred_at, aggregate_id, aggregate_type, event_version (default 1), correlation_id, causation_id. The `to_dict()` method serializes all fields. Finance events extend this class directly (e.g., `class PaymentRequestCreated(DomainEvent)`). The original note was based on a review of an earlier version of the code. |
| **Evidence** | `backend/app/domains/shared/domain_event.py` — all mandatory metadata present. All BCs use shared DomainEvent. |

### N7 — No Unified Cross-BC Traceability Matrix

| Detail | Value |
|---|---|
| **Category** | Traceability |
| **Affected BCs** | All |
| **Severity** | Note |
| **Resolution** | Closed |
| **Action Taken** | Created TRACEABILITY_INDEX.md at project root. Links business capabilities → owner BCs → aggregates → application handlers → infrastructure repos → tests across all 8 core BCs. Includes business rule → BC → test mapping and domain event producer/consumer matrix. |

### N8 — C8 (Price Snapshot), C9 (Refund Coordination) Deferred from ADR-020

| Detail | Value |
|---|---|
| **Category** | Deferred Feature |
| **Affected BCs** | Finance (cross-BC) |
| **Severity** | Low |
| **Resolution** | Deferred |
| **C8 — Price Snapshot** | Creating a snapshot of group prices at billing time to prevent price changes from affecting already-issued invoices. |
| **C9 — Refund Coordination** | Coordinating enrollment cancellation with automatic refund generation through Finance BC. |
| **Business Justification** | Both features add robustness but are not required for the current billing workflow. Price stability is handled by business process (prices are not changed mid-cycle). Refunds can be issued manually. |
| **Technical Justification** | Both require cross-BC orchestration logic (Finance ↔ Group for prices, Finance ↔ Enrollment for refunds). This is best implemented as part of the planned v1.1 cross-BC workflow enhancements. |
| **Target Milestone** | v1.1 |
| **Owner** | Finance BC Team / Architecture Team |

---

## Resolution Status Totals

| Resolution | Count | Items |
|---|---|---|
| Closed | 5 | N1, N2, N3, N6, N7 |
| Accepted Risk | 1 | N5 |
| Deferred | 2 | N4, N8 |
| Rejected | 0 | — |
