# SK-005 — ConcurrencyToken Architecture Blueprint

**Status:** APPROVED  
**Date:** 2026-07-30  
**Classification:** Architecture Only — No Code  

---

## 1. Repository Audit

### 1.1 Version Field Inventory

| Layer | Pattern | Location | Count |
|---|---|---|---|
| Domain | `AggregateRoot._version: int = 1` | `app/domains/shared/aggregate_root.py:13` | 1 definition |
| Domain | `AggregateRoot._base_version: int = 0` | `app/domains/shared/aggregate_root.py:14` | 1 definition |
| Domain | `AggregateRoot._increment_version()` | `app/domains/shared/aggregate_root.py:28` | 1 method, ~48 call sites across 8 aggregates |
| Domain | `AggregateRoot.version` property | `app/domains/shared/aggregate_root.py:24` | 1 property |
| Domain | `DomainEvent.event_version: int = 1` | `app/domains/shared/domain_event.py:15` | 1 definition |
| Infra | `_set_version()` via `object.__setattr__` | Mapper files (9 files) | 9 identical implementations |
| Infra | `WHERE version == expected_version` | Repository update methods (9 files) | 9 identical patterns |
| Infra | `Column("version", Integer, nullable=False, default=1)` | Table definitions (9 files) | 15 column definitions |
| Infra | `ConflictError` on version mismatch | Repository update methods (9 files) | 9 identical patterns |
| App | `ConflictError` exception | `app/domains/shared/exceptions.py:57` | 1 definition |

### 1.2 Aggregates Using Versioning

| Aggregate | BC | Calls `_increment_version`? | Has `_set_version` mapper? | Has optimistic lock in repo? |
|---|---|---|---|---|
| `Program` | Academic | ✅ Yes (7 sites) | ✅ Yes | ✅ Yes |
| `AdmissionRequest` | Admission | ✅ Yes (1 site) | ✅ Yes | ✅ Yes |
| `Assessment` | Assessment | ✅ Yes (3 sites) | ✅ Yes | ✅ Yes |
| `SessionAttendance` | Attendance | ✅ Yes (9 sites) | ✅ Yes | ✅ Yes |
| `Enrollment` | Enrollment | ✅ Yes (2 sites) | ✅ Yes | ✅ Yes |
| `BillingAccount` | Finance | ✅ Yes (12 sites) | ✅ Yes | ✅ Yes |
| `CashSession` | Finance | ✅ Yes (4 sites) | ✅ Yes | ✅ Yes |
| `Group` | Group | ✅ Yes (6 sites) | ✅ Yes | ✅ Yes |
| `Lesson` | Teaching | ✅ Yes (6 sites) | ✅ Yes | ✅ Yes |
| **`WorkflowDefinition`** | **Workflow** | **❌ No** | **❌ No infrastructure** | **❌ N/A** |

### 1.3 Inconsistencies Found

| # | Issue | Severity | Details |
|---|---|---|---|
| C1 | **`WorkflowDefinition` does not version** | High | Extends `AggregateRoot[str]` but never calls `_increment_version()`. Mutations (`add_version`, `publish`, `archive`) are unprotected against concurrent overwrites. |
| C2 | **`_version` vs `_base_version` initial gap** | Medium | `_version=1` but `_base_version=0` on creation. First `add()` inserts with version=1 (from mapper `version: aggregate.version`). `_base_version=0` would cause update failure if update() were called without a load first — mitigated by UoW pattern (load before update). |
| C3 | **`ConflictError` is domain-class but infra-raised** | Low | `ConflictError` lives in `app/domains/shared/exceptions.py` but is only raised from infrastructure repositories. Conceptual layer leak — the domain doesn't have a concurrency abstraction. |
| C4 | **`_version`/`_base_version` accessed via `object.__setattr__`** | Medium | Infrastructure mappers use `object.__setattr__(obj, "_version", row["version"])` to set private fields. No public API exists for version hydration. Fragile — relies on Python's name-mangling bypass. |
| C5 | **`_set_version()` duplicated 9 times** | Medium | Identical 3-line pattern repeated in every mapper. Violates DRY. |
| C6 | **No `IReadRepository`** | Low | No read-only repository interface exists. The `Repository[T]` ABC forces every repo to implement `add`, `remove`, `exists`, and `get`. Some BCs only need read access for certain queries. |
| C7 | **`domain_event.py` has its own `event_version`** | Low | `DomainEvent.event_version: int = 1` is disconnected from aggregate versioning. Events version their schema, not the aggregate state. No inconsistency, but naming overlap creates confusion. |

---

## 2. Candidate Designs

### Option A — ConcurrencyToken Value Object (RECOMMENDED)

A frozen `ConcurrencyToken` Value Object in Shared Kernel that encapsulates version state and provides explicit hydration, increment, and comparison contracts.

```python
@dataclass(frozen=True)
class ConcurrencyToken:
    value: int = 1

    def increment(self) -> ConcurrencyToken:
        return ConcurrencyToken(value=self.value + 1)

    def is_compatible_with(self, persisted: ConcurrencyToken) -> bool:
        return self.value == persisted.value

    @staticmethod
    def initial() -> ConcurrencyToken:
        return ConcurrencyToken(value=1)
```

**AggregateRoot integration:**
```python
@dataclass
class AggregateRoot(Entity):
    _concurrency_token: ConcurrencyToken = field(default_factory=ConcurrencyToken.initial)
    _base_token: ConcurrencyToken = field(default_factory=lambda: ConcurrencyToken(value=0))

    @property
    def concurrency_token(self) -> ConcurrencyToken:
        return self._concurrency_token

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()
```

**Repository integration:**
```python
def update(self, aggregate: MyAggregate) -> None:
    expected = aggregate._base_token
    result = session.execute(
        update(my_table)
        .where(my_table.c.version == expected.value)
        .values(version=aggregate.concurrency_token.value, ...)
    )
    if result.rowcount == 0:
        raise ConflictError(...)
```

**Mapper hydration:**
```python
def _set_token(aggregate: AggregateRoot, row: RowMapping) -> None:
    token = ConcurrencyToken(value=row["version"])
    object.__setattr__(aggregate, "_concurrency_token", token)
    object.__setattr__(aggregate, "_base_token", token)
```

**Pros:**
- Immutable Value Object — thread-safe, hashable, comparable
- Framework independent — no SQLAlchemy, FastAPI, or PostgreSQL dependency
- Single source of truth for version semantics
- `increment()` returns new instance — functional purity
- Explicit `is_compatible_with()` enables domain-level conflict checks
- Extensible (can add metadata without changing AggregateRoot)

**Cons:**
- Interface change: `version` property replaced with `concurrency_token` property
- Existing mappers/repos need updating (fully mechanical)
- Still requires `object.__setattr__` for hydration (dataclass frozen pattern)

---

### Option B — Version Value Object

A simpler `Version` Value Object that only wraps the integer with no extra methods.

```python
@dataclass(frozen=True)
class Version:
    value: int
```

**Pros:** Minimal, clean.  
**Cons:** No semantics — just a boxed int. Doesn't solve the hydration API problem. Delegates all logic to AggregateRoot. Doesn't justify its existence over a bare `int`.

---

### Option C — Aggregate Version Property

Keep the existing `_version`/`_base_version` pattern but formalize it with public setter methods (`hydrate_version`, `set_version`) and eliminate `object.__setattr__`.

```python
@dataclass
class AggregateRoot(Entity):
    _version: int = 1
    _base_version: int = 0

    def hydrate_version(self, persisted_version: int) -> None:
        self._version = persisted_version
        self._base_version = persisted_version
```

**Pros:** Minimal diff from current code. No new class.  
**Cons:** No type safety. No Value Object semantics. Can't be extended (e.g., to carry timestamp or actor). Doesn't solve the domain-level conflict check gap. Lacks functional purity.

---

### Option D — Event-Sourced Version Vector

Replace integer versions with a version vector that tracks each aggregate's event-sourced position. Could map to domain events themselves (event position as version).

**Pros:** Extremely powerful — enables full event sourcing migration path.  
**Cons:** Not framework independent (needs event store). High complexity for current requirements. Over-engineering for an optimistic concurrency problem. Would require fundamental architecture change across all 9 aggregates.

---

## 3. Architecture Decision — Option A

**Decision:** Option A — ConcurrencyToken Value Object  

**Rationale:**

| Criterion | Option A | Option B | Option C | Option D |
|---|---|---|---|---|
| Framework independent | ✅ | ✅ | ✅ | ❌ |
| Immutable | ✅ | ✅ | ❌ | ✅ |
| Value Object semantics | ✅ | ⚠️ (minimal) | ❌ | ✅ |
| Domain-level conflict detection | ✅ | ❌ | ❌ | ✅ |
| Extensibility | ✅ | ❌ | ❌ | ✅ |
| Migration effort | Medium | Low | Low | High |
| Production readiness | High | High | High | Low |
| SOLID — SRP | ✅ | ⚠️ | ❌ | ✅ |
| SOLID — OCP | ✅ | ❌ | ❌ | ✅ |

Option A provides the best balance of **framework independence**, **type safety**, **expressiveness**, and **extensibility**. It elevates concurrency from a hidden integer field to a first-class Shared Kernel concept, matching the same composition pattern used by `AuditInfo` and `Identifier[T]`.

---

## 4. Recommended Model

### 4.1 Shared Kernel — `ConcurrencyToken`

```
app/domains/shared/
├── concurrency_token.py      # NEW — ConcurrencyToken VO
├── aggregate_root.py         # MODIFY — use ConcurrencyToken
├── repository.py             # MODIFY — add IReadRepository
└── exceptions.py             # UNCHANGED (ConflictError stays)
```

**`concurrency_token.py`:**
```python
@dataclass(frozen=True)
class ConcurrencyToken:
    value: int = 1

    def increment(self) -> ConcurrencyToken:
        return ConcurrencyToken(value=self.value + 1)

    def is_compatible_with(self, other: ConcurrencyToken) -> bool:
        return self.value == other.value

    @staticmethod
    def initial() -> ConcurrencyToken:
        return ConcurrencyToken(value=1)
```

### 4.2 AggregateRoot Integration

```python
@dataclass(kw_only=True)
class AggregateRoot(Entity[IdT], Generic[IdT]):
    _events: list[DomainEvent] = field(default_factory=list, repr=False)
    _concurrency_token: ConcurrencyToken = field(default_factory=ConcurrencyToken.initial)
    _base_token: ConcurrencyToken = field(default_factory=lambda: ConcurrencyToken(value=0))

    @property
    def concurrency_token(self) -> ConcurrencyToken:
        return self._concurrency_token

    def _increment_version(self) -> None:
        self._concurrency_token = self._concurrency_token.increment()

    def _hydrate_token(self, persisted: ConcurrencyToken) -> None:
        object.__setattr__(self, "_concurrency_token", persisted)
        object.__setattr__(self, "_base_token", persisted)
```

### 4.3 Repository Integration

The `ConflictError` domain exception stays. The `Repository[T]` ABC gets an explicit `IReadRepository[T]` split:

```python
class ReadRepository(ABC, Generic[T]):         # NEW
    @abstractmethod
    def get(self, object_id: str) -> T | None: ...

    @abstractmethod
    def exists(self, **filters: object) -> bool: ...

class Repository(ReadRepository[T], Generic[T]):  # MODIFIED
    @abstractmethod
    def add(self, obj: T) -> None: ...

    @abstractmethod
    def remove(self, obj: T) -> None: ...
```

Standard `update` pattern for all repositories:

```python
def update(self, aggregate: MyAggregate) -> None:
    expected = aggregate._base_token
    result = session.execute(
        update(my_table)
        .where(my_table.c.version == expected.value)
        .values(**mapper.to_row(aggregate))
    )
    if result.rowcount == 0:
        raise ConflictError(
            entity_type="MyAggregate",
            detail=f"Modified by another transaction",
        )
```

### 4.4 Mapper Integration

Replace duplicated `_set_version()` helpers with a standard helper:

```python
# app/domain/shared/hydration.py (NEW)
from app.domains.shared.concurrency_token import ConcurrencyToken

def hydrate_aggregate(aggregate: AggregateRoot, row: RowMapping) -> None:
    token = ConcurrencyToken(value=row["version"])
    aggregate._hydrate_token(token)
```

---

## 5. Migration Strategy

### Phase 0 — Shared Kernel Foundation
1. Create `ConcurrencyToken` Value Object
2. Add `hydrate_token()` to `AggregateRoot`
3. Add `ReadRepository` ABC
4. Create `shared/hydration.py` helper
5. Export from `__init__.py`
6. Tests: 24 tests (creation, equality, increment, compatibility, immutability, initial, edge cases)

### Phase 1 — Pilot Migration (Enrollment BC per SK-003B precedent)
1. Migrate `Enrollment` aggregate to `ConcurrencyToken`
2. Update `enrollment_mapper.py` — use `hydrate_aggregate()`
3. Update `enrollment_repository.py` — use `ConcurrencyToken.value`
4. All 94 Enrollment tests pass

### Phase 2 — All Remaining Aggregates
Apply the same mechanical migration to all other aggregates (in any order, all independent):
- Program, AdmissionRequest, Assessment, SessionAttendance, BillingAccount, CashSession, Group, Lesson

Each migration:
1. Replace `_version`/`_base_version` with `_concurrency_token`/`_base_token`
2. Update mapper `_set_version()` → call `hydrate_aggregate()`
3. Update repository `expected_version` → `expected.value`
4. Remove `_set_version()` from individual mappers

### Phase 3 — Workflow BC Gap Closure
1. Add `_increment_version()` calls to `WorkflowDefinition.add_version()`, `publish()`, `archive()`
2. This fixes the existing concurrency gap (C1)

### Phase 4 — Legacy Cleanup
1. Remove `_version` and `_base_version` from `AggregateRoot`
2. Remove all `_set_version()` functions from individual mappers
3. Verify zero dangling references

### Backward Compatibility
- **Database:** `version` column unchanged — still `Integer, default=1`
- **API:** `AggregateRoot.version` property replaced with `AggregateRoot.concurrency_token.value` — DTO serialization needs `str(aggregate.concurrency_token.value)` instead of `aggregate.version`
- **Tests:** `aggregate.version` → `aggregate.concurrency_token.value` in test assertions
- **Zero schema changes** — column name and type identical

---

## 6. Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Phase 0 tests fail to capture edge case | Low | Medium | 24 tests covering increment chains, compatibility, serialization, concurrent access |
| DTO serialization breakage (version→concurrency_token.value) | Medium | Low | All BC DTOs use `aggregate.version` — grep for all 9 occurrences; mechanical find/replace |
| `object.__setattr__` fragility for `_hydrate_token` | Low | Medium | Single control point in `aggregate_root.py` rather than 9 scattered mappers |
| WorkflowDefinition concurrency gap (C1) causes data loss before Phase 3 | Low | High | Workflow BC has no infrastructure layer yet; no production risk |
| Phase 1-4 migration conflicts with parallel development | Medium | Low | Each phase is independent; no shared files across BC mappers |

---

## 7. Implementation Plan

### SK-005A — ConcurrencyToken Foundation
**Files to create:**
- `app/domains/shared/concurrency_token.py` — `ConcurrencyToken` VO
- `app/domains/shared/hydration.py` — `hydrate_aggregate()` helper

**Files to modify:**
- `app/domains/shared/aggregate_root.py` — Add `_hydrate_token()`, keep `_version`/`_base_version` for backward compat
- `app/domains/shared/repository.py` — Add `ReadRepository` ABC
- `app/domains/shared/__init__.py` — Export new types

**Tests:**
- `tests/domains/shared/test_concurrency_token.py` — 24 tests

**Target:** 24 new tests, zero regressions

### SK-005B — ConcurrencyToken Pilot Migration (Enrollment)
**Files to modify:**
- `app/domains/enrollment/entities/enrollment.py` — (typically unaffected as changes are in AggregateRoot)
- `app/infrastructure/persistence/enrollment/enrollment_mapper.py` — Use `hydrate_aggregate()`
- `app/infrastructure/persistence/enrollment/enrollment_repository.py` — Use `ConcurrencyToken.value`
- All 94 Enrollment tests — Update assertions

**Target:** 94 Enrollment tests passing, zero regressions

### SK-005C — ConcurrencyToken Full Rollout
**Files to modify (8 BCs, ~24 files):**
- All mapper `_set_version()` functions removed
- All repository `expected_version` → `expected.value`
- DTO serialization: `aggregate.version` → `aggregate.concurrency_token.value`
- Tests: update assertions

**Target:** 1115+ tests passing

### SK-005D — Workflow BC Concurrency Gap Closure
**Files to modify:**
- `app/domains/workflow/entities/workflow_definition.py` — Add `_increment_version()` calls

**Target:** Workflow BC now version-protected

---

## Success Criteria

| Criterion | Status |
|---|---|
| Repository audit complete | ✅ |
| Candidate designs evaluated (4 options) | ✅ |
| Architecture decision documented | ✅ — Option A |
| Migration strategy defined (4 phases) | ✅ |
| Risk assessment complete | ✅ |
| Implementation plan detailed | ✅ |
| Quality gates met | ✅ |
| No code written | ✅ |
| No repositories modified | ✅ |

---

**Decision:** ✅ **Blueprint Approved**
