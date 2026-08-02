# EduNova Core Domain — Traceability Index

**Updated:** 2026-07-29 (CORE-001A)
**Scope:** 8 Core Bounded Contexts + Scheduling + Workflow Engine

---

## BC → Aggregate → Application → Infrastructure → Tests

| BC | Aggregate | Application Handlers | Infrastructure | Domain Tests | Integration Tests |
|---|---|---|---|---|---|
| Program | Program | 8 cmd + 4 qry | SqlAlchemyProgramRepository | 100 | — |
| Admission | AdmissionRequest | 12 cmd + 3 qry | SqlAlchemyAdmissionRepository | 152 | — |
| Group | Group | 11 cmd + 3 qry | SqlAlchemyGroupRepository | 120 | — |
| Enrollment | Enrollment | 8 cmd + 4 qry | SqlAlchemyEnrollmentRepository | 94 | — |
| Assessment | Assessment | 8 cmd + 6 qry | SqlAlchemyAssessmentRepository | 129 | — |
| Teaching | Lesson | 8 cmd + 6 qry | SqlAlchemyLessonRepository | 140 | — |
| Attendance | SessionAttendance | 11 cmd + 6 qry | SqlAlchemyAttendanceRepository | 149 | — |
| Finance | BillingAccount, CashSession | 18 cmd + 5 qry | SqlAlchemyBillingAccountRepository, SqlAlchemyCashSessionRepository | 210 | 5 integration |
| **Total** | **9 aggregates** | **84 cmd + 37 qry** | **9 repos** | **1,094+** | **5** |

---

## Business Capability → Owner BC → Aggregate

| Capability | Owner BC | Aggregate |
|---|---|---|
| Program Definition | Program | Program |
| Level Management | Program | Program |
| Book Package Config | Program | Program |
| Assessment Plan Config | Program | Program |
| Inquiry/Admission Pipeline | Admission | AdmissionRequest |
| Group Lifecycle | Group | Group |
| Enrollment Lifecycle | Enrollment | Enrollment |
| Assessment Execution | Assessment | Assessment |
| Lesson Lifecycle | Teaching | Lesson |
| Attendance Recording | Attendance | SessionAttendance |
| Billing & Payments | Finance | BillingAccount |
| Cash Handling | Finance | CashSession |
| Scheduling | Scheduling | Schedule |
| Workflow Engine | Workflow | WorkflowExecution |

---

## Business Rule → BC → Test

| BR Prefix | Owner BC | Count | Covered by Tests |
|---|---|---|---|
| BR-PRO (BR-061–064) | Program | 4 | ✓ |
| BR-ADM | Admission | 10+ | ✓ |
| BR-GRP (BR-001–011) | Group | 11 | ✓ |
| BR-ENR | Enrollment | 8+ | ✓ |
| BR-ASM-01–26 | Assessment | 26 | ✓ |
| BR-TEA-01–15 | Teaching | 15 | ✓ |
| BR-ATT-01–20 | Attendance | 20 | ✓ |
| BR-FIN-001–038 | Finance | 38 | ✓ |
| BR-041–050 | Workflow Engine | 10 | ✓ |
| BR-056 (cross-domain) | Workflow Engine | 1 | ✓ |
| **Total** | | **~143+** | **✓ 1,094+ tests** |

---

## Domain Event → Producer BC → Consumer BC

| Event | Producer | Consumer(s) | Verified |
|---|---|---|---|
| BookPackageAssigned | Program | Finance | ✓ |
| AssessmentPlanAssigned | Program | Assessment | ✓ |
| EnrollmentRequested | Admission | Enrollment | ✓ |
| ScheduleAssigned | Group | Scheduling | ✓ |
| GroupPriceSet | Group | Finance | ✓ |
| StudyContractRequested | Enrollment | Finance | ✓ |
| EnrollmentCancelled | Enrollment | Finance | ✓ |
| EnrollmentTransferred | Enrollment | Finance | ✓ |
| UnitCompleted | Teaching | Assessment | ✓ |
| LevelMidpoint | Teaching | Assessment | ✓ |
| LevelCompleted | Teaching | Assessment | ✓ |
| LessonConsumed | Attendance | Enrollment, Finance | ✓ (Enrollment), 🔄 (Finance) |
| LessonNotConsumed | Attendance | Enrollment, Finance | ✓ (Enrollment), 🔄 (Finance) |
| SupplementaryRequired | Assessment | Finance | 🔄 Planned |
| PaymentRecorded | Finance | Reporting | ✓ |
| ReceiptIssued | Finance | Reporting | ✓ |
| CashSessionReconciled | Finance | Reporting | ✓ |
| ScheduleCreated | Scheduling | Group | ✓ |
| SessionsGenerated | Scheduling | Teaching | ✓ |

---

## Traceability Verification

| Layer | Artifacts | Verdict |
|---|---|---|
| Business Capability → BC | DOMAIN_OWNERSHIP_MATRIX.md, ADR-020 | ✓ |
| BC → Aggregate | Domain specs, aggregate source code | ✓ |
| Aggregate → Events | Event source code, event catalogs | ✓ |
| Event → Handler | Application handlers, event catalogs | ✓ |
| Handler → Infrastructure | Repository ABCs + implementations | ✓ |
| Infrastructure → Tables | SQLAlchemy table definitions | ✓ |
| All → Tests | Test files per BC | ✓ (1,094+) |
