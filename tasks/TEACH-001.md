# TEACH-001: Teaching BC Architectural Review

| Field | Value |
|---|---|
| **Task** | TEACH-001 |
| **Title** | Teaching BC Architectural Review |
| **Status** | COMPLETED |
| **Domain** | Teaching BC |
| **Classification** | Core Domain |
| **Priority** | HIGH |
| **Dependencies** | TEACH-000 (Business Discovery) |
| **Next Task** | TEACH-002 (Teaching BC Implementation) |

## Description

Architecture review of Teaching BC before Blueprint Freeze. Validate aggregate boundary, entities, value objects, domain events, policies, lifecycle, ownership, cross-domain interactions, and traceability.

**No implementation.** Architecture review only.

## Deliverables

- [x] Review 1 — Ubiquitous Language (12 terms, 4 existing code conflicts identified)
- [x] Review 2 — Aggregate Boundary (Lesson is sole aggregate; 4 existing entities rejected: LevelProgress, UnitProgress, CurriculumProgress, Homework, LearningOutcome)
- [x] Review 3 — Lifecycle (5-state: SCHEDULED, IN_PROGRESS, COMPLETED, CANCELLED, POSTPONED; 6 allowed transitions, 5 forbidden)
- [x] Review 4 — Value Objects (LessonStatus, LessonNumber; 4 existing VOs replaced)
- [x] Review 5 — Domain Events (9 events: 6 internal + 3 integration; 12 existing events replaced/removed)
- [x] Review 6 — Policies (3 policies: LessonCompletionPolicy, SubstituteEligibilityPolicy, MilestoneThresholdPolicy)
- [x] Review 7 — Ownership (Teaching owns lesson lifecycle; does NOT own per-student progress, homework, outcomes)
- [x] Review 8 — Cross-Domain Integration (Reads Group BC; emits milestone events to Assessment BC)
- [x] Review 9 — Existing Code Refactoring Plan (existing TeachingProgress → Lesson; existing entities/VOs/events replaced)
- [x] Create `edunova-blueprint/docs/teaching/TEACHING_ARCHITECTURE_REVIEW.md`
- [x] Create `edunova-blueprint/governance/TEACHING_TRACEABILITY_MATRIX.md`
- [x] Create `edunova-erp/tasks/TEACH-001.md`
- [x] Update `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`

## Result

### Architecture Verdict: CERTIFIED

| Review | Verdict |
|---|---|
| 1. Ubiquitous Language | CERTIFIED |
| 2. Aggregate Boundary | CERTIFIED |
| 3. Lifecycle | CERTIFIED |
| 4. Value Objects | CERTIFIED |
| 5. Domain Events | CERTIFIED |
| 6. Policies | CERTIFIED |
| 7. Ownership | CERTIFIED |
| 8. Cross-Domain Integration | CERTIFIED |
| 9. Existing Code Refactoring Plan | CERTIFIED |

### Key Architecture Decisions

| # | Decision | Rationale |
|---|---|---|
| 1 | Single aggregate: Lesson (flat, no child entities) | Simplest design that enforces all 15 BRs |
| 2 | TeacherNote is scalar field (not Entity) for v1 | Can promote later if needed |
| 3 | Level/unit completion is query-derived | Teaching does not track hierarchy |
| 4 | Per-student progress is out of scope | CurriculumProgress, Homework, LearningOutcome removed |
| 5 | Existing code refactored in TEACH-002 | Frozen blueprint defines target |

### Traceability Summary

| Dimension | Count | Coverage |
|---|---|---|
| Business Rules | 15 | 100% |
| Policies | 3 | 100% |
| Aggregate Operations | 7 | 100% |
| Value Objects | 2 | 100% |
| Events | 9 | 100% |

### Next: TEACH-002 (Implementation)

Refactor existing code to match frozen blueprint: Lesson aggregate, LessonStatus, LessonNumber, 9 events, 3 policies, LessonRepository. Remove: TeachingProgress, LevelProgress, UnitProgress, CurriculumProgress, Homework, LearningOutcome, TeachingDomainService.
