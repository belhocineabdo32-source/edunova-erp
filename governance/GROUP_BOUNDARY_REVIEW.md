# Group BC — Boundary Review

**Date:** 2026-07-29 | **Reviewer:** CORE-001A
**Status:** CERTIFIED — All boundaries clearly defined.

---

## 1. Domain Classification

**Supporting Domain** — The Group BC owns the lifecycle of student groups, including teacher assignment, schedule configuration, tuition adjustment, and capacity management.

---

## 2. Owned Capabilities

| Capability | Sub-capabilities |
|---|---|
| Group Lifecycle | Group create, activate, close, name edit |
| Teacher Assignment | Assign/reassign teacher to group |
| Schedule Configuration | Configure group schedule (day, time, room) |
| Tuition Adjustment | Record tuition changes per group |
| Capacity Management | Track group capacity changes and history |

## 3. Not Owned (Explicitly Excluded)

| Capability | Owner BC | Boundary Mechanism |
|---|---|---|
| Lesson Scheduling | Scheduling BC | Consumes ScheduleConfiguration via event |
| Group Pricing | Finance BC | GroupPriceSet event consumed by Finance |
| Student Enrollment | Enrollment BC | Groups referenced by enrollment by ID only |
| Attendance Recording | Attendance BC | Groups referenced by ID only |
| Student Progress | Teaching/Assessment BC | Groups referenced by ID only |

## 4. Shared Kernel Dependencies

| Shared Type | Usage |
|---|---|
| AggregateRoot[str] | Group aggregate base class |
| Entity | TeacherAssignment, ScheduleAssignment, TuitionHistoryEntry, CapacityHistoryEntry |
| ValueObject | GroupStatus |
| DomainEvent | All 9 events extend shared DomainEvent |
| Repository (ABC) | GroupRepository ABC |

## 5. Cross-BC Event Boundaries

| Event | Direction | Mechanism |
|---|---|---|
| GroupCreated | Internal | No cross-BC consumers |
| GroupPriceSet | Group → Finance | Integration event consumed via ACL |
| ScheduleAssigned | Group → Scheduling | Integration event consumed by Scheduling BC |
| TeacherAssigned | Internal | No cross-BC consumers |

## 6. Integrity Verification

| Check | Result |
|---|---|
| No cross-BC imports in domain layer | ✓ (confirmed via grep) |
| Aggregate is singly-owned | ✓ |
| Event payloads are complete | ✓ |
| Shared kernel compliance | ✓ |
| No infrastructure leakage | ✓ |
