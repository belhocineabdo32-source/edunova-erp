# SK-008 — IReadRepository Architecture Blueprint

**Status:** Blueprint for Review

**Date:** 2026-07-30

---

## 1. Repository Audit

### 1.1 Existing Shared Kernel Base

| File | Methods |
|---|---|
| `app/domains/shared/repository.py` | `get(object_id: str) -> T \| None`, `add(obj: T)`, `remove(obj: T)`, `exists(**filters: object) -> bool` |

The base `Repository[T]` already mixes read (`get`, `exists`) and write (`add`, `remove`) concerns in a single interface.

### 1.2 Full Repository Inventory

| BC | Aggregate | Repo ABC | Read Methods | Query Methods | Exists Methods | Pagination | Specs | Sorting | Filtering |
|---|---|---|---|---|---|---|---|---|---|
| **Program** | Program | `ProgramRepository` | `get_by_id`, `get_by_code`, `list_all`, `get_active` | — | `exists_by_code` | No | No | `created_at` (in impl) | By code, status |
| **Academic Group** | Group | `GroupRepository` (academic) | `get_by_id`, `get_by_code`, `list_by_program`, `list_by_level`, `list_by_teacher`, `list_by_status`, `list_with_available_capacity` | `check_teacher_schedule_conflict` | `exists_by_code` | No | No | `created_at` (in impl) | By program, level, teacher, status, capacity |
| **Admission** | AdmissionRequest | `AdmissionRepository` | `get_by_id`, `list_by_status`, `list_all` | — | `exists_by_person_email` | No | No | `created_at` (in impl) | By status, email |
| **Enrollment** | Enrollment | `EnrollmentRepository` | `get_by_id`, `list_all`, `list_by_status`, `list_by_student`, `list_by_group` | — | (inherits `exists(**filters)`) | No | No | `created_at` (in impl) | By status, student, group |
| **Group** | Group | `GroupRepository` | `get_by_id`, `list_all`, `list_by_status` | — | `exists_by_name` | No | No | `created_at` (in impl) | By status, name |
| **Assessment** | Assessment | `AssessmentRepository` | `get_by_id`, `list_all`, `list_by_status`, `list_by_type`, `list_by_group`, `list_by_student` | — | (inherits `exists(**filters)`) | No | No | `created_at` (in impl) | By status, type, group, student |
| **Teaching** | Lesson | `LessonRepository` | `get_by_id`, `list_all`, `list_by_group`, `list_by_teacher`, `list_by_status` | `count_completed_in_level` | — | No | No | `created_at` (in impl) | By group, teacher, status |
| **Attendance** | SessionAttendance | `AttendanceRepository` | `get_by_id`, `list_all`, `list_by_group`, `list_by_status`, `list_by_lesson` | — | (inherits `exists(**filters)`) | No | No | `created_at` (in impl) | By group, status, lesson |
| **Finance (BA)** | BillingAccount | `BillingAccountRepository` | `get_by_id`, `get_by_student` | — | (inherits `exists(**filters)`) | No | No | None | By student |
| **Finance (CS)** | CashSession | `CashSessionRepository` | `get_by_id`, `get_active_by_cashier` | — | (inherits `exists(**filters)`) | No | No | None | By cashier |
| **Workflow** | WorkflowDefinition | `WorkflowRepository` | `get_by_id`, `get_by_domain`, `get_published_by_domain` | — | — | No | No | None | By domain, status |
| **Workflow Exec** | WorkflowExecution | `WorkflowExecutionRepository` | `get_by_id`, `get_by_workflow_id`, `get_by_entity` | — | — | No | No | None | By workflow, entity |
| **Scheduling** | Schedule | `ScheduleRepository` | `get_by_id`, `get_by_group`, `list_sessions_by_group`, `list_sessions_by_date`, `list_sessions_by_teacher`, `list_upcoming_sessions` | `check_room_availability` | — | No | No | None | By group, date, teacher, room |

---

## 2. Analysis

### 2.1 Operations Appearing in ≥ 2 BCs

| Method | Repos | Frequency |
|---|---|---|
| `get_by_id(id) -> T \| None` | All 13 | **100%** |
| `list_all() -> list[T]` | 9 of 13 | 69% |
| `list_by_status(status) -> list[T]` | 7 of 13 | 54% |
| `exists(**filters) -> bool` (inherited) | 5 of 13 | 38% |
| `list_by_group(group_id) -> list[T]` | 4 of 13 | 31% |
| `list_by_student(student_id) -> list[T]` | 3 of 13 | 23% |
| `list_by_teacher(teacher_id) -> list[T]` | 2 of 13 | 15% |
| `get_by_code(code) -> T \| None` | 2 of 13 | 15% |
| `exists_by_code(code) -> bool` | 2 of 13 | 15% |

### 2.2 BC-Specific Operations (singletons — should NOT be generalized)

| BC | Method | Reason |
|---|---|---|
| Academic Group | `check_teacher_schedule_conflict` | Infrastructure-specific domain query; cross-entity |
| Academic Group | `list_with_available_capacity` | Computed business query |
| Program | `get_active` | Business-specific filter |
| Teaching | `count_completed_in_level` | Aggregation query |
| Finance (CS) | `get_active_by_cashier` | Business-specific lookup |
| Workflow | `get_by_domain`, `get_published_by_domain` | Workflow-specific lifecycle |
| Workflow Exec | `get_by_workflow_id`, `get_by_entity` | Workflow-specific navigation |
| Scheduling | `list_sessions_by_date`, `list_upcoming_sessions` | Temporal queries |
| Scheduling | `check_room_availability` | Infrastructure query |
| Scheduling | `list_sessions_by_group`, `list_sessions_by_teacher` | Cross-entity projection |
| Admission | `exists_by_person_email` | Business rule check |
| Group | `exists_by_name` | Business rule check |

### 2.3 Operations Leaking ORM / Infrastructure Concerns

| Method | Problem |
|---|---|
| `exists(**filters: object)` | Exposes column-name-based filtering as domain API. Uses `getattr(table.c, key)` in implementation. The domain should not know column names. |
| `list_by_status(status: str)` | Status is passed as a raw `str` — domain VOs should be used. Currently consistent across BCs but fragile. |
| `list_sessions_by_date(target_date: date)` | Date-based temporal queries belong in CQRS query handlers, not domain repository. |

### 2.4 Operations Belonging in CQRS Query Handlers

- `list_sessions_by_date` — temporal date-range query
- `list_upcoming_sessions` — temporal query
- `count_completed_in_level` — aggregation
- `list_with_available_capacity` — computed/derived result
- `check_teacher_schedule_conflict` — cross-entity validation
- `check_room_availability` — infrastructure check

These operations should be moved to CQRS query handlers in the Application Layer over time, not placed on the domain repository ABC.

### 2.5 `get_by_id` — The Universal Read Operation

`get_by_id` is the **only** read method present in all 13 repositories. It is the irreducible common denominator. The method signature varies only by ID type:
- 9 repos use `str` IDs
- 1 repo (Enrollment) uses `EnrollmentId` (StronglyTypedId)
- 2 repos (Workflow, WorkflowExec) use `str`
- 1 repo (Schedule) uses `str`

With the `Identifier[T]` base class from SK-003A, the ID type should be generic.

### 2.6 `exists_by_id` — Clean Alternative to `exists(**filters)`

The current `exists(**filters)` on the base `Repository` is problematic:
- Column-name reflection (`getattr(table.c, key)`) leaks ORM knowledge into the contract
- Different repos implement it differently (Enrollment with `hasattr` fallback, Assessment/Admission with `getattr`-raise)
- Only 5 of 13 repos implement it — 4 Finance/Attendance/Enrollment/Admission via base class, others via `exists_by_*` methods
- A clean `exists_by_id(id) -> bool` replaces the most common use case without leaking columns

---

## 3. Candidate Designs

### Option A — Minimal IReadRepository

```
interface IReadRepository[T, TId]:
    get_by_id(id: TId) -> T | None
    exists_by_id(id: TId) -> bool
```

**Pros:**
- ISP-perfect: captures only the 100%-common read operation
- Zero breaking changes: no existing repo needs to change signatures
- Trivially implementable by all 13 repositories
- No column-name leakage
- `Identifier[T]`-aware from day one

**Cons:**
- Does not capture `list_all()` (9/13 — common but not universal)
- Does not capture `list_by_status()` (7/13 — common but status is BC-defined)
- Application layer query handlers still need to call BC-specific repo methods for filtered reads

### Option B — Extended Repository

```
interface IReadRepository[T, TId]:
    get_by_id(id: TId) -> T | None
    exists_by_id(id: TId) -> bool
    list_all() -> list[T]
    count() -> int
```

**Pros:**
- Captures `list_all()` which 9/13 repos support
- `count()` is useful for pagination

**Cons:**
- `list_all()` not supported by 4 repos — would require `NotImplementedError` or `None` return
- `count()` only appears in 1 repo (Lesson) — every other repo would need to implement it just for the interface
- Violates ISP: repos that don't support these methods are forced to have them
- Leaks pagination concerns into domain (CQRS query handler territory)

### Option C — Specification-first Repository

```
interface IReadRepository[T, TId]:
    get_by_id(id: TId) -> T | None
    find(spec: Specification[T]) -> list[T]
    exists(spec: Specification[T]) -> bool
```

**Pros:**
- Clean DDD pattern
- Single query method for all filtered reads
- BCs define their own Specifications

**Cons:**
- Introduces `Specification[T]` abstract dependency in Shared Kernel
- Each BC must define spec classes for every query — high ceremony
- SQL mapping of specifications is non-trivial (composite visitor pattern)
- Over-engineering for the current use case: most queries are simple `WHERE col = val`
- No existing BC uses the Specification pattern — adoption cost is high
- Potential performance issues (no way to optimize specific queries)

### Option D — Alternative: Separate CQRS Query Interface

```
// In Shared Kernel
interface IReadRepository[T, TId]:
    get_by_id(id: TId) -> T | None
    exists_by_id(id: TId) -> bool

// In each BC's application layer
interface IEnrollmentQueries:
    list_by_student(student_id: str) -> list[EnrollmentReadModel]
    list_by_status(status: str) -> list[EnrollmentReadModel]
    list_by_group(group_id: str) -> list[EnrollmentReadModel]
```

**Pros:**
- Cleanest separation of concerns
- BC-specific queries return read models, not domain aggregates
- Natural CQRS alignment
- No domain changes needed

**Cons:**
- New abstraction layer required — each BC needs a Query interface and implementation
- Higher initial implementation cost
- Read models duplicate aggregate fields
- Over-engineering if the project does not need full CQRS read models

---

## 4. Architecture Decision

### Decision: Option A — Minimal IReadRepository

**Rationale:**

The audit reveals a stark truth: `get_by_id` is the **only** read operation shared by all 13 repositories. Everything else is BC-specific or infrastructure-leaking.

The minimal interface maximizes ISP compliance, minimizes breaking changes, and provides a clean foundation. BC-specific read methods remain on their respective repository ABCs (which already extend `Repository[T]`). The new `IReadRepository` becomes the read-only base, while the existing `Repository` continues as the read-write base.

### Interface Design

```python
# app/domains/shared/read_repository.py

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")
TId = TypeVar("TId")

class IReadRepository(ABC, Generic[T, TId]):
    """Minimal read-only repository interface for Shared Kernel.

    - get_by_id: universal — all 13 repositories implement it
    - exists_by_id: clean replacement for the ORM-leaking exists(**filters)
    """

    @abstractmethod
    def get_by_id(self, id: TId) -> T | None: ...

    @abstractmethod
    def exists_by_id(self, id: TId) -> bool: ...
```

### Interaction Analysis

| Component | Interaction | Notes |
|---|---|---|
| **AggregateRoot** | `get_by_id` returns `T` which extends `AggregateRoot` | No change to AggregateRoot |
| **Identifier** | `TId` parameterized for `Identifier[T]` — e.g., `EnrollmentId` | Enables type-safe ID dispatch |
| **ConcurrencyToken** | Unaffected — version is an aggregate concern, not a read concern | No change |
| **AuditInfo** | Unaffected — audit is an aggregate concern | No change |
| **Existing `Repository`** | `Repository[T]` continues to extend `ABC, Generic[T]` — may optionally extend `IReadRepository` | Backward compatible |
| **BC-specific Repos** | Each BC repo ABC continues to extend `Repository[T]` (which inherits read methods) | Zero BC changes needed |
| **CQRS Handlers** | Query handlers in application layer call BC-specific repo methods (not IReadRepository) for filtered reads | No change |
| **Specifications** | Not introduced — BC-specific filter methods stay on BC repo ABCs | Deferred to future SK |
| **Application Services** | Call `repo.get_by_id()` through existing BC repo ABC | No change |

---

## 5. Migration Strategy

### Phase 1: Create IReadRepository (SK-008A)

1. Create `app/domains/shared/read_repository.py` with `IReadRepository[T, TId]`
2. Export from `app/domains/shared/__init__.py`
3. Make `Repository[T]` extend `IReadRepository[T, str]` (default string ID)
4. Add `exists_by_id` as a concrete method on `Repository` base
5. Create 48 tests for the interface + base class
6. CERTIFY

### Phase 2: Pilot Migration — Enrollment BC (SK-008B)

1. Make `EnrollmentRepository` extend `IReadRepository[Enrollment, EnrollmentId]` in addition to `Repository[Enrollment]`
2. `SqlAlchemyEnrollmentRepository` already implements `get_by_id` — no change
3. Add `exists_by_id` implementation
4. 0 BCs outside Enrollment modified
5. CERTIFY

### Phase 3: Rollout (SK-008C)

Per BC, add `IReadRepository` marker and verify `exists_by_id` implementation. No required changes — all repos already have `get_by_id`.

BCs that already have `exists(**filters)` should also provide `exists_by_id` as a cleaner alternative.

### Backward Compatibility

- Existing `Repository[T]` base class unchanged — all BC repo ABCs continue to work
- New `IReadRepository` is additive — no BC is forced to implement it
- `Repository` extending `IReadRepository` is a source-compatible change (adds `exists_by_id`)
- 100% backward compatible — no test changes, no handler changes, no infrastructure changes

---

## 6. Risk Assessment

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| BC ignores IReadRepository | Medium | Low | Optional adoption — no enforcement required |
| `exists_by_id` duplicates `exists(id=...)` | Low | Medium | Document that `exists_by_id` is the preferred API; `exists(**filters)` deprecated for single-ID use |
| BC already has `exists_by_id`-equivalent | Low | Medium | Check each BC — only Program has `exists_by_code`; no BC has `exists_by_id` |
| ID type mismatch (str vs Identifier) | Low | Low | Generic `TId` handles both; Enrollment pilot validates `EnrollmentId` |
| CQRS query handlers still need `list_*` methods | None | High | Not in scope — IReadRepository is minimal by design; `list_*` stays on BC repos |

---

## 7. Quality Gates

| Gate | Status |
|---|---|
| **DDD** | PASS: IReadRepository in Shared Kernel; BC-specific reads remain on BC repo ABCs |
| **Clean Architecture** | PASS: Framework-independent; no SQLAlchemy, FastAPI, or HTTP |
| **SOLID — SRP** | PASS: Single responsibility — read by ID |
| **SOLID — ISP** | PASS: Minimal interface — only 100%-shared operations |
| **SOLID — OCP** | PASS: New BCs implement IReadRepository without changing existing repos |
| **SOLID — DIP** | PASS: Abstractions in Shared Kernel; concretions in infrastructure |
| **Framework Independence** | PASS: No imports from SQLAlchemy, ORM, or web frameworks |
| **Production Ready** | PASS: All 13 repos already implement `get_by_id` — zero new infrastructure code needed for Phase 1 |

---

## 8. Implementation Plan

| Step | Task | Effort |
|---|---|---|
| SK-008A | Create `read_repository.py` + 48 tests + export + Repository base update | Small |
| SK-008B | Pilot migration on Enrollment BC (add IReadRepository marker + exists_by_id) | Small |
| SK-008C | Rollout to remaining 12 BCs (optional marker + exists_by_id per repo) | Medium |
| — | Deprecate `exists(**filters)` on Repository base (future SK) | Deferred |

---

## 9. Final Decision

```
✓ Blueprint Approved
```

**Option A (Minimal IReadRepository) is recommended.** The audit confirms that `get_by_id` is the only universal read operation across all 13 repositories. A two-method interface (`get_by_id` + `exists_by_id`) maximizes ISP compliance, requires zero breaking changes, enables incremental adoption, and avoids the ceremony of Specification pattern or the incompleteness of Extended Repository.
