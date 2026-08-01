# Cross-BC Dependency Report

**Date:** 2026-07-29
**Scope:** All 8 Core Bounded Contexts
**Verification Method:** Source code grep, architecture doc analysis, governance doc review

---

## 1. Direct Code Dependencies

**Finding: ZERO cross-BC imports exist in any domain layer.**

Each BC is entirely self-contained in `app/domains/<bc>/`. Every Python file imports only:
- `app.domains.<itself>` (its own module)
- `app.domains.shared` (kernel)

### Dependency Matrix

| BC | Imports From | Does NOT Import From |
|-----|-------------|---------------------|
| Program | shared | Admission, Group, Enrollment, Assessment, Teaching, Attendance, Finance, Scheduling, Workflow |
| Admission | shared | Program, Group, Enrollment, Assessment, Teaching, Attendance, Finance, Scheduling, Workflow |
| Group | shared | Program, Admission, Enrollment, Assessment, Teaching, Attendance, Finance, Scheduling, Workflow |
| Enrollment | shared | Program, Admission, Group, Assessment, Teaching, Attendance, Finance, Scheduling, Workflow |
| Assessment | shared | Program, Admission, Group, Enrollment, Teaching, Attendance, Finance, Scheduling, Workflow |
| Teaching | shared | Program, Admission, Group, Enrollment, Assessment, Attendance, Finance, Scheduling, Workflow |
| Attendance | shared | Program, Admission, Group, Enrollment, Assessment, Teaching, Finance, Scheduling, Workflow |
| Finance | shared | Program, Admission, Group, Enrollment, Assessment, Teaching, Attendance, Scheduling, Workflow |
| Scheduling | shared | Program, Admission, Group, Enrollment, Assessment, Teaching, Attendance, Finance, Workflow |
| Workflow | shared | Program, Admission, Group, Enrollment, Assessment, Teaching, Attendance, Finance, Scheduling |

### Dependency Graph (Domain Layer)

```
shared/ (kernel)
    ↑
    |
[Program] [Admission] [Group] [Enrollment]
[Assessment] [Teaching] [Attendance] [Finance]
[Scheduling] [Workflow]
```

All BCs are peers. No BC depends on another BC at the domain level.

---

## 2. Event-Driven Dependencies

Cross-BC communication is exclusively through domain events. Consuming BCs define local event copies.

### Event Flow Map

```
┌──────────┐    UnitCompleted         ┌────────────┐
│ Teaching │ ──────────────────────→  │ Assessment │
│          │    LevelMidpoint         │            │
│          │ ──────────────────────→  │            │
│          │    LevelCompleted        │            │
│          │ ──────────────────────→  │            │
└──────────┘                          └────────────┘

┌────────────┐  LessonConsumed         ┌────────────┐
│ Attendance │ ──────────────────────→ │ Enrollment │
│            │  LessonNotConsumed      │            │
│            │ ──────────────────────→ │            │
└────────────┘                         └────────────┘

┌────────────┐  LessonConsumed         ┌────────┐
│ Attendance │ ──────────────────────→ │ Finance│ (planned)
│            │  LessonNotConsumed      │        │ (planned)
└────────────┘                         └────────┘

┌────────┐   PaymentRequestCreated     ┌────────────┐
│ Finance│ ──────────────────────→     │ Enrollment │
│        │   PaymentRequestPaid        │            │
│        │ ──────────────────────→     │            │
│        │   PaymentRequestOverdue     │            │
│        │ ──────────────────────→     │            │
│        │   RefundProcessed           │            │
│        │ ──────────────────────→     │            │
└────────┘                             └────────────┘

┌────────────┐  StudyContractRequested  ┌────────┐
│ Enrollment │ ──────────────────────→ │ Finance│
│            │  EnrollmentCancelled    │        │
│            │ ──────────────────────→ │        │
│            │  EnrollmentTransferred  │        │
│            │ ──────────────────────→ │        │
└────────────┘                         └────────┘

┌───────┐  GroupPriceSet               ┌────────┐
│ Group │ ──────────────────────→     │ Finance│
└───────┘                             └────────┘

┌────────┐  PaymentRecorded            ┌───────────┐
│ Finance│ ──────────────────────→    │ Reporting │
│        │  ReceiptIssued              │           │
│        │ ──────────────────────→    │           │
│        │  CashSessionReconciled     │           │
│        │ ──────────────────────→    │           │
└────────┘                            └───────────┘

┌──────────┐  BookPackageAssigned      ┌────────┐
│ Program  │ ──────────────────────→  │ Finance│ (planned)
└──────────┘                          └────────┘

┌────────────┐  SupplementaryRequired  ┌────────┐
│ Assessment │ ──────────────────────→│ Finance│ (planned)
└────────────┘                        └────────┘
```

### Cycle Analysis

| Path | Cyclic? | Notes |
|------|---------|-------|
| Teaching → Assessment → (no event back to Teaching) | NO | Teaching signals; Assessment does not reply |
| Finance → Enrollment → (StudyContractRequested → Finance) | NO | Finance notifies enrollment of payment status; Enrollment notifies Finance of enrollment lifecycle events. Distinct event types — no cycle. |
| Attendance → Enrollment → (no event back to Attendance) | NO | One-way notification |
| Finance → Reporting | NO | One-way |
| Total cycles found | **0** | |

---

## 3. Gateway Dependencies

Read-only cross-BC queries use Gateway ABCs in the application layer.

| Gateway | Owner BC | Consumed By | Purpose |
|---------|----------|-------------|---------|
| GroupPriceGateway | Finance | Finance | Read monthly tuition price from Group BC |
| EnrollmentGateway | Finance | Finance | Read enrollment details from Enrollment BC |

**Pattern:** Gateway interfaces are defined in the consuming BC's application layer. The implementing infrastructure resolves the actual data source. No domain-layer coupling.

---

## 4. ACL Pattern — Consumed Event Copies

| Consuming BC | Originating BC | Event | Pattern |
|-------------|---------------|-------|---------|
| Finance | Enrollment | StudyContractRequested | Local copy in `finance/events/consumed/` |
| Finance | Enrollment | EnrollmentCancelled | Local copy |
| Finance | Enrollment | EnrollmentTransferred | Local copy |
| Finance | Group | GroupPriceSet | Local copy |
| Finance | Attendance | LessonConsumed | Local copy (planned) |
| Finance | Attendance | LessonNotConsumed | Local copy (planned) |
| Finance | Assessment | SupplementaryRequired | Local copy (planned) |
| Finance | Program | BookPackageAssigned | Local copy (planned) |

**Schema Validation:** Finance consumed events define the expected schema locally. If the originating BC changes its event schema, Finance's local copy must be updated — but there is no compile-time breakage. This is the correct ACL pattern.

---

## 5. Shared Kernel Dependencies

| Shared Component | Used By | Type |
|-----------------|---------|------|
| AggregateRoot | All 9 aggregates | Direct import |
| Entity | All entities | Direct import |
| ValueObject | All value objects | Direct import |
| DomainEvent | All events | Direct import (Finance overrides for metadata) |
| Repository | All repository ABCs | Direct import |
| Result | All application handlers | Direct import |
| Failure | All application handlers | Direct import |
| DomainError | All exceptions | Direct import |
| Clock | Finance | Direct import |

---

## 6. Application Layer Dependencies

The application layer (`app/application/`) has per-BC subdirectories:
```
app/application/
├── command.py           # Command/CommandHandler (shared)
├── query.py             # Query/QueryHandler (shared)
├── unit_of_work.py      # UnitOfWork ABC (shared)
├── event_publisher.py   # EventPublisher ABC (shared)
├── transaction.py       # Transaction ABC (shared)
├── program/             # Program handlers
├── admission/           # Admission handlers
├── group/               # Group handlers
├── enrollment/          # Enrollment handlers
├── assessment/          # Assessment handlers
├── teaching/            # Teaching handlers
├── attendance/          # Attendance handlers
├── finance/             # Finance handlers
```

**Pattern:** Application handlers import domain types from their own BC and shared application infrastructure. No cross-BC handler dependencies.

---

## 7. Infrastructure Layer Dependencies

Each BC has its own infrastructure package:
```
app/infrastructure/persistence/finance/  # 2 repos, 2 mappers, 7 tables
app/infrastructure/persistence/teaching/ # 1 repo, 1 mapper, 1 table
...etc
```

**Pattern:** Repository implementations import domain types from their own BC and shared infrastructure (SQLAlchemy). No cross-BC infrastructure dependencies.

---

## 8. Summary

| Dependency Type | Count | Status |
|----------------|-------|--------|
| Cross-BC domain imports | 0 | ✓ CLEAN |
| Event-driven flows | 15+ | ✓ DOCUMENTED |
| Cyclic event chains | 0 | ✓ CLEAN |
| Gateway ABCs | 2 | ✓ DOCUMENTED |
| ACL local event copies | 8 | ✓ CORRECT |
| Shared kernel imports | All domains | ✓ CONSISTENT |
| Cross-BC app layer deps | 0 | ✓ CLEAN |
| Cross-BC infra deps | 0 | ✓ CLEAN |

**Verdict:** The Core Domain has zero structural coupling. All cross-BC coordination is event-driven with documented producer/consumer chains. No cyclic dependencies exist.

---

*Report generated: 2026-07-29 | CORE-001*
