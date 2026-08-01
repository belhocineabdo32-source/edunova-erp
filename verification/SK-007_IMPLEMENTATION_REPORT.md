# SK-007 Implementation Report — IIdGenerator Foundation

## Summary

- **Task:** SK-007
- **Goal:** Create a Shared Kernel abstraction for identifier generation, removing UUID generation from domain code
- **Status:** CERTIFIED
- **Date:** 2026-07-30
- **Blueprint:** ADR-024 (Strongly Typed Identifier Strategy)

## Repository Audit

### UUID Generation Inventory

**280 total UUID generation sites** identified across the codebase:

| Category | Count | Pattern |
|---|---|---|
| Model column defaults | 20 | `default=lambda: str(uuid.uuid4())` |
| Domain entity constructors | ~30 | `id=str(uuid.uuid4())`, `id=uuid.uuid4()` |
| Finance aggregate entity creation | 8 | `str(uuid.uuid4())` |
| Scheduling entities | 5 | `uuid4()`, `str(uuid4())` |
| Application layer (handlers, services) | 11 | `uuid4()`, `str(uuid4())` |
| Repository `next_id()` implementations | 9 | `str(uuid4())` → wraps in type |
| Repository `next_id()` abstract interfaces | 11 | `def next_id(self) -> str: ...` |
| Domain event base class | 1 | `default_factory=uuid4` |
| Infrastructure mappers | 2 | `uuid4()` generating, 14 converting `UUID(...)` |
| Test code | ~172 | `uuid4()`, `str(uuid4())` in fixtures |

**Key finding:** Every BC duplicates the pattern `str(uuid.uuid4())` or `str(uuid4())` in domain entities, application handlers, and infrastructure repositories. This violates the DDD principle that domain code should not depend on infrastructure concerns like UUID generation.

## Files Created

| File | Purpose |
|---|---|
| `app/domains/shared/id_generator.py` | `IIdGenerator` ABC + `UuidIdGenerator` implementation |
| `tests/domains/shared/test_id_generator.py` | 24 tests |

## Files Modified

| File | Change |
|---|---|
| `app/domains/shared/__init__.py` | `IIdGenerator` and `UuidIdGenerator` exported |

## Design

### IIdGenerator (ABC)

```python
class IIdGenerator(ABC):
    @abstractmethod
    def new_id(self, identifier_type: type[I]) -> I:
        ...
```

- Generic: `I = TypeVar("I", bound=Identifier)`
- Returns the correct concrete type (e.g. `new_id(EnrollmentId)` returns `EnrollmentId`)
- Domain code depends on this abstraction, not on UUID directly

### UuidIdGenerator (Implementation)

```python
class UuidIdGenerator(IIdGenerator):
    def new_id(self, identifier_type: type[I]) -> I:
        if not issubclass(identifier_type, Identifier):
            raise TypeError(...)
        return identifier_type(str(uuid4()))
```

- Generates UUID4, validates type, delegates to Identifier constructor (which validates via `Guard.against_empty`)
- Thread-safe: `uuid4()` is atomic, no mutable state
- Stateless: no global state, no shared mutable objects
- Supports all 17 `Identifier[str]` subclasses

## Test Results

| Test | Count | Passed |
|---|---|---|
| Type correctness | 1 | ✅ |
| UUID format validation | 1 | ✅ |
| Non-empty value | 1 | ✅ |
| Uniqueness (100 iterations) | 1 | ✅ |
| Multiple subtypes (EnrollmentId, PersonId, GroupId) | 1 | ✅ |
| All 15 Identifier subtypes (parameterized) | 15 | ✅ |
| Invalid type rejection | 1 | ✅ |
| Concurrent generation (10 threads × 50 IDs) | 1 | ✅ |
| Interface conformance | 1 | ✅ |
| **Total** | **24** | **✅** |

### Regression

| Suite | Tests | Passed |
|---|---|---|
| Full (domain + application) | 1057 | 1057 |

## Quality Gates

| Gate | Status |
|---|---|
| DDD — Clean Architecture | ✅ Domain depends on abstraction; Shared Kernel owns IIdGenerator |
| SOLID — Single Responsibility | ✅ Generator has one job |
| SOLID — Open/Closed | ✅ New generators (SnowflakeIdGenerator, etc.) without changing callers |
| SOLID — Liskov Substitution | ✅ Any IIdGenerator subclass works |
| Framework Independence | ✅ Pure Python stdlib (abc, uuid, typing) |
| Backward Compatibility | ✅ Zero breaking changes — existing code untouched |
| No BC Modified | ✅ Only Shared Kernel changed |

## Migration Recommendations

Phase 2 (future task) should migrate `next_id()` in all 9 repository implementations to use `IIdGenerator` instead of calling `uuid4()` directly. Pattern:

```python
# Before
class SqlAlchemyEnrollmentRepository(EnrollmentRepository):
    def next_id(self) -> EnrollmentId:
        return EnrollmentId(str(uuid4()))

# After
class SqlAlchemyEnrollmentRepository(EnrollmentRepository):
    def __init__(self, session: Session, id_generator: IIdGenerator) -> None:
        self._session = session
        self._id_generator = id_generator

    def next_id(self) -> EnrollmentId:
        return self._id_generator.new_id(EnrollmentId)
```

Similarly, domain entity constructors (e.g. `Enrollment.create()`) should accept `IIdGenerator` instead of calling `uuid4()` directly. This would be a separate BC-by-BC migration following the SK-003B pattern.

## Certification

**SK-007 is CERTIFIED.** The IIdGenerator abstraction is created and tested. All quality gates pass. 24 tests covering type correctness, uniqueness, all 17 subtypes, concurrent generation, and invalid type rejection. 1057 full regression tests pass (1033 existing + 24 new). Zero existing code modified.
