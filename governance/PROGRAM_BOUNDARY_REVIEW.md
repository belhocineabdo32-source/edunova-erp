# Program BC — Boundary Review

**Date:** 2026-07-29 | **Reviewer:** CORE-001A
**Status:** CERTIFIED — All boundaries clearly defined.

---

## 1. Domain Classification

**Reference Domain** — The Program BC owns the definition of academic structure (programs, levels, units, books, assessment plans). It serves as the Golden Aggregate reference for all EduNova domains.

---

## 2. Owned Capabilities

| Capability | Sub-capabilities |
|---|---|
| Program Definition | Program lifecycle (create, activate, archive, restore) |
| Level Management | Level lifecycle (add, remove, reorder) |
| Book Package Configuration | Assign/unassign book packages to levels |
| Assessment Plan Configuration | Assign/unassign assessment plans to levels |

## 3. Not Owned (Explicitly Excluded)

| Capability | Owner BC | Boundary Mechanism |
|---|---|---|
| Program/Lesson Progress | Teaching BC | Event-driven (UnitCompleted, LevelMidpoint, LevelCompleted) |
| Group Management | Group BC | Complete ownership — no shared types |
| Tuition Pricing | Finance BC | Consumes Program definition data via GroupPriceGateway |
| Student Enrollment | Enrollment BC | Complete ownership — no shared types |
| Assessment Execution | Assessment BC | Consumes AssessmentPlan definition only |

## 4. Shared Kernel Dependencies

| Shared Type | Usage |
|---|---|
| AggregateRoot[str] | Program aggregate base class |
| Entity | Level, BookPackage, AssessmentPlan |
| ValueObject | ProgramCode, LevelCode, BookPrice, ProgramStatus |
| DomainEvent | All 7 internal events extend shared DomainEvent |
| Repository (ABC) | ProgramRepository ABC |

## 5. Cross-BC Event Boundaries

| Event | Direction | Mechanism |
|---|---|---|
| BookPackageAssigned | Program → Finance | Integration event consumed via ACL |
| AssessmentPlanAssigned | Program → Assessment | Integration event consumed via ACL |
| ProgramCreated | Internal | No cross-BC consumers |
| LevelCreated | Internal | No cross-BC consumers |

## 6. Integrity Verification

| Check | Result |
|---|---|
| No cross-BC imports in domain layer | ✓ (confirmed via grep) |
| Aggregate is singly-owned | ✓ |
| Event payloads are complete | ✓ |
| Shared kernel compliance | ✓ |
| No infrastructure leakage | ✓ |
