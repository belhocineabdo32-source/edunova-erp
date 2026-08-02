# Enrollment BC — Boundary Review

**Date:** 2026-07-29 | **Reviewer:** CORE-001A
**Status:** CERTIFIED — All boundaries clearly defined.

---

## 1. Domain Classification

**Supporting Domain** — The Enrollment BC owns the student enrollment lifecycle, including activation, withdrawal, transfer, promotion, cancellation, and study contract management.

---

## 2. Owned Capabilities

| Capability | Sub-capabilities |
|---|---|
| Enrollment Lifecycle | Create, activate, withdraw, transfer, promote, cancel, complete |
| Study Contract Management | Request study contracts for financial processing |
| Progression Tracking | Track enrollment-level advancement (promotion, failure) |

## 3. Not Owned (Explicitly Excluded)

| Capability | Owner BC | Boundary Mechanism |
|---|---|---|
| Group Assignment | Group BC | References group by ID only |
| Financial Processing | Finance BC | StudyContractRequested event consumed by Finance |
| Attendance Recording | Attendance BC | LessonConsumed/NotConsumed events consumed from Attendance |
| Billing/Payments | Finance BC | Payment events consumed from Finance |
| Assessment | Assessment BC | References enrollment by ID only |
| Academic Program | Program BC | References program/level by ID only |

## 4. Shared Kernel Dependencies

| Shared Type | Usage |
|---|---|
| AggregateRoot[str] | Enrollment aggregate base class |
| Entity | Enrollment (self-referencing aggregate), GroupAssignment |
| ValueObject | EnrollmentStatus, EnrollmentNumber |
| DomainEvent | All 9 events extend shared DomainEvent |
| Repository (ABC) | EnrollmentRepository ABC |

## 5. Cross-BC Event Boundaries

| Event | Direction | Mechanism |
|---|---|---|
| StudyContractRequested | Enrollment → Finance | Integration event consumed via ACL |
| EnrollmentCancelled | Enrollment → Finance | Integration event consumed via ACL |
| EnrollmentTransferred | Enrollment → Finance | Integration event consumed via ACL |
| LessonConsumed | Attendance → Enrollment | Consumed event (local copy pattern) |
| LessonNotConsumed | Attendance → Enrollment | Consumed event (local copy pattern) |

## 6. Integrity Verification

| Check | Result |
|---|---|
| No cross-BC imports in domain layer | ✓ (confirmed via grep) |
| Aggregate is singly-owned | ✓ |
| Event payloads are complete | ✓ |
| Shared kernel compliance | ✓ |
| No infrastructure leakage | ✓ |
