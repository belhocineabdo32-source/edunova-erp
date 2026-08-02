# TEACH-000: Teaching & Attendance Business Discovery

| Field | Value |
|---|---|
| **Task** | TEACH-000 |
| **Title** | Teaching & Attendance Business Discovery |
| **Status** | COMPLETED |
| **Domain** | Teaching BC, Attendance BC |
| **Classification** | Core (Teaching), Supporting (Attendance) |
| **Priority** | HIGH |
| **Dependencies** | ASM-005 (Assessment BC certified) |
| **Next Task** | TEACH-001 (Teaching BC Modeling) |

## Description

Business discovery for Teaching and Attendance domains. Analyze business responsibilities, cross-domain interactions, lifecycle, ownership, policies, events; determine if Teaching and Attendance are one Bounded Context or two.

## Deliverables

- [x] Build understanding of Teaching business responsibilities
- [x] Build understanding of Attendance business responsibilities
- [x] Determine Bounded Context count (recommendation: 2 - Teaching BC + Attendance BC)
- [x] Define Teaching BC boundaries, aggregate (Lesson), lifecycle, business rules, events, policies
- [x] Define Attendance BC boundaries, aggregate (SessionAttendance), lifecycle, business rules, events, policies
- [x] Define cross-domain interaction map
- [x] Define pipeline and event flow
- [x] Create `edunova-blueprint/docs/teaching/TEACHING_BUSINESS_DISCOVERY.md`
- [x] Create `edunova-blueprint/governance/TEACHING_BOUNDARY_REVIEW.md`
- [x] Create `edunova-blueprint/governance/TEACHING_PIPELINE.md`
- [x] Create `edunova-erp/tasks/TEACH-000.md`
- [x] No code implementation
- [x] Update `PROJECT_STATUS.yaml`, `HANDOFF.md`, `CHANGELOG.md`

## Result

### Recommended Architecture

| Aspect | Teaching BC | Attendance BC |
|---|---|---|
| Classification | Core Domain | Supporting Domain |
| Aggregate | Lesson | SessionAttendance |
| Entities | None | AttendanceEntry[] |
| Value Objects | LessonStatus, LessonNumber | AttendanceStatus, AttendanceEntryStatus |
| States | 5 (SCHEDULED, IN_PROGRESS, COMPLETED, CANCELLED, POSTPONED) | 3 (RECORDING, PUBLISHED, CORRECTED) |
| Business Rules | 15 (BR-TEA-01 to BR-TEA-15) | 11 (BR-ATT-01 to BR-ATT-11) |
| Domain Events | 9 (3 internal + 3 integration + 3 milestones) | 7 (3 internal + 4 integration) |
| Policies | 3 | 3 |

### Cross-Domain Events

| Event | Producer | Consumer |
|---|---|---|
| UnitCompleted | Teaching | Assessment |
| LevelMidpoint | Teaching | Assessment |
| LevelCompleted | Teaching | Assessment |
| AttendancePublished | Attendance | Finance (future) |
| StudentAbsent | Attendance | Finance (future) |
| StudentLate | Attendance | Finance (future) |

### Next: TEACH-001 (Teaching BC Modeling)

Model Lesson aggregate, LessonStatus, LessonNumber, business rules, and lesson completion event pipeline in a formal domain spec.
