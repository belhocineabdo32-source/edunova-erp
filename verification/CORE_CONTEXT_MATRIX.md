# Core Domain Context Matrix

**Date:** 2026-07-29
**Scope:** 8 Core Bounded Contexts of EduNova ERP

---

## BC Overview

| BC | Classification | Aggregate(s) | Status | Tests | Certification |
|---|---|---|---|---|---|
| Program | Reference Domain | Program | REFERENCE DOMAIN CERTIFIED | 100/100 | 9.85/10 |
| Admission | Supporting | AdmissionRequest | FULLY_IMPLEMENTED | 152/152 | — |
| Group | Supporting | Group | FULLY_IMPLEMENTED | 120/120 | — |
| Enrollment | Supporting | Enrollment | FULLY_IMPLEMENTED | 94/94 | — |
| Assessment | Core | Assessment | CERTIFIED | 129/129 | 9.70/10 |
| Teaching | Core | Lesson | CERTIFIED | 140/140 | 9.85/10 |
| Attendance | Supporting | SessionAttendance | CERTIFIED | 149/149 | 100/100 |
| Finance | Supporting | BillingAccount, CashSession | CERTIFIED | 210/210 | v1.0 |
| **Total** | | **9 aggregates** | | **1,094+** | |

---

## Domain Layer

| BC | VOs | Events | Policies | Exceptions | Repos |
|-----|-----|--------|----------|------------|-------|
| Program | 4 | 7 | 2 (Promotion, Placement ABCs) | 2 | ProgramRepository |
| Admission | 6 | 10 | 0 (deferred) | 1 | AdmissionRepository |
| Group | 1 | 9 | 0 | 1 | GroupRepository |
| Enrollment | 1 | 9 | 0 | 1 | EnrollmentRepository |
| Assessment | 6 | 10 | 5 | 2 | AssessmentRepository |
| Teaching | 2 | 9 | 3 | 1 | LessonRepository |
| Attendance | 5 | 11 | 6 | 2 | AttendanceRepository |
| Finance | 13 | 25 | 5 | 7 | 2 repos (BA + CS) |

---

## Application Layer

| BC | Commands | Queries | Command Handlers | Query Handlers | DTOs |
|-----|----------|---------|-----------------|----------------|------|
| Program | 8 | 4 | 8 | 4 | 2 |
| Admission | 12 | 3 | 12 | 3 | 5 |
| Group | 11 | 3 | 11 | 3 | 5 |
| Enrollment | 8 | 4 | 8 | 4 | 1 |
| Assessment | 8 | 6 | 8 | 6 | 3 |
| Teaching | 8 | 6 | 8 | 6 | 1 |
| Attendance | 11 | 6 | 11 | 6 | 3 |
| Finance | 18 | 5 | 18 | 5 | 12 |
| **Total** | **84** | **37** | **84** | **37** | **32** |

---

## Infrastructure Layer

| BC | Tables | Repository Impl | Mappers | Optimistic Locking |
|-----|--------|-----------------|---------|-------------------|
| Program | 3+ | SqlAlchemyProgramRepository | 1 | ✓ |
| Admission | 3+ | SqlAlchemyAdmissionRepository | 1 | ✓ |
| Group | 5 | SqlAlchemyGroupRepository | 1 | ✓ |
| Enrollment | 1 | SqlAlchemyEnrollmentRepository | 1 | ✓ |
| Assessment | 4 | SqlAlchemyAssessmentRepository | 1 | ✓ |
| Teaching | 1 | SqlAlchemyLessonRepository | 1 | ✓ |
| Attendance | 3 | SqlAlchemyAttendanceRepository | 1 | ✓ |
| Finance | 7 | 2 repos (BA + CS) | 2 | ✓ (6/7 tables) |

---

## Cross-BC Event Flows

| From | To | Events | Status |
|------|----|--------|--------|
| Teaching | Assessment | UnitCompleted, LevelMidpoint, LevelCompleted | ✓ Implemented |
| Attendance | Enrollment | LessonConsumed, LessonNotConsumed | ✓ Implemented |
| Attendance | Finance | LessonConsumed, LessonNotConsumed | 🔄 Planned (future) |
| Finance | Enrollment | PaymentRequestCreated, PaymentRequestPaid, PaymentRequestOverdue, RefundProcessed | ✓ Implemented |
| Enrollment | Finance | StudyContractRequested, EnrollmentCancelled, EnrollmentTransferred | ✓ Implemented |
| Group | Finance | GroupPriceSet | ✓ Implemented |
| Program | Finance | BookPackageAssigned | 🔄 Planned (future) |
| Assessment | Finance | SupplementaryRequired | 🔄 Planned (future) |
| Finance | Reporting | PaymentRecorded, ReceiptIssued, CashSessionReconciled | ✓ Implemented |

---

## Shared Kernel Dependencies

All 8 BCs depend exclusively on `app/domains/shared/`:

| Base Class | Used By |
|------------|---------|
| AggregateRoot | All 9 aggregates |
| Entity | All entities across all BCs |
| ValueObject | All value objects across all BCs |
| DomainEvent | All event classes (Finance overrides for metadata) |
| Repository | All repository ABCs |
| Result | All application handlers |
| Failure | All application handlers |
| DomainError + subclasses | All exception classes |

---

## Boundary Review Status

| BC | Boundary Review | Key Ownership Clarifications |
|---|---|---|
| Program | ⚠ Missing | Program owns definition; Teaching owns progress |
| Admission | ✓ ADMISSION_BOUNDARY_REVIEW.md | |

---

## Ownership Resolutions (ADR-020)

| ID | Conflict | Resolution |
|----|----------|------------|
| C1 | Unit/Lesson definition vs progress | Split: Definition (Program) + Progress (Teaching) |
| C2 | Teaching progress vs Group position | Event flow formalized |
| C3 | Level completion (BR-056) cross-domain | Cross-domain policy in Workflow Engine |
| C4 | Student Progress split | CurriculumProgress + AcademicPerformance + AssessmentResult |
| C5 | Schedule config → execution | GroupScheduleConfigured event defined |
| C6 | Workflow definition ownership | Engine owns sequencing; Domains own step handlers |
| C7 | Assessment domain missing spec | ASSESSMENT_DOMAIN_SPEC.md created |
| C8 | Price snapshot for billing | Deferred (documented) |
| C9 | Enrollment cancellation → refund | Deferred (documented) |
| C10 | Assessment configuration split | Three-way split documented |

---

*Matrix generated: 2026-07-29 | CORE-001*
