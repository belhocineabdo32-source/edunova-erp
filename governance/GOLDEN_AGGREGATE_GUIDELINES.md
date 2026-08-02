# Golden Aggregate Guidelines

*The reference implementation standard for all EduNova Aggregate Roots, derived from the certified Program aggregate.*

---

## 1. Purpose

These guidelines define the non-negotiable implementation standards for every aggregate root in EduNova ERP. They are derived from the Program aggregate, which has been formally reviewed and certified as the Golden Reference.

Every new aggregate must follow these guidelines exactly. Code review will reject aggregates that deviate without explicit architectural justification and ADR documentation.

---

## 2. Aggregate Structure

### 2.1 File Location

```
app/domains/<domain>/entities/<aggregate_name>.py
```

Use the plural `entities/` directory. One file per aggregate root entity.

### 2.2 Base Class

```python
from app.domains.shared.aggregate_root import AggregateRoot

@dataclass(kw_only=True)
class MyAggregate(AggregateRoot[str]):  # or AggregateRoot[UUID]
    ...
```

- Extend `AggregateRoot[T]` with the appropriate ID type parameter
- Use `@dataclass(kw_only=True)` — never plain `@dataclass` or `@dataclass(frozen=True)`
- Do NOT extend `AggregateRoot` indirectly — always inherit directly

### 2.3 Factory Method

```python
@staticmethod
def create(...) -> MyAggregate:
    aggregate = MyAggregate(
        id=str(uuid.uuid4()),  # or id=uuid.uuid4() for UUID-based IDs
        ...
    )
    aggregate.record_event(
        MyAggregateCreated(
            aggregate_id=aggregate.id,
            aggregate_type="MyAggregate",
            ...  # event-specific payload
        )
    )
    return aggregate
```

Rules:
- The factory method is `@staticmethod` (not `@classmethod`, not a constructor)
- The factory must set a valid initial state
- The factory must record an `{Name}Created` event
- The factory may accept an optional explicit ID for testability
- Consumers must never call `MyAggregate(...)` directly; only use `MyAggregate.create(...)`

---

## 3. State Management

### 3.1 All Mutations Through Behavior Methods

```python
def do_something(self, param: SomeType) -> None:
    """Business-meaningful name, not 'update' or 'set'."""
    self._validate_invariant()
    self._mutate_state()
    self.record_event(
        SomethingHappened(
            ...
        )
    )
```

Rules:
- Every state change is a public method with a business-meaningful name
- No `set_*` or `update_*` methods — use domain language (e.g., `activate`, `archive`, `assign_to_level`)
- Every state-changing method records exactly one domain event
- Every state-changing method validates invariants before mutating

### 3.2 Read-Only Collections

DO:
```python
from collections.abc import Sequence

@dataclass(kw_only=True)
class MyAggregate(AggregateRoot[str]):
    _items: list[Item] = field(default_factory=list, repr=False)

    @property
    def items(self) -> Sequence[Item]:
        return tuple(self._items)
```

DO NOT:
```python
items: list[Item] = field(default_factory=list)
```

Rules:
- Collections are backed by private `_name` fields
- Public access is via a `@property` returning `Sequence[T]` (or a tuple view)
- This prevents external mutation while allowing iteration, indexing, and len()

### 3.3 Protected Fields

- Internal mechanics (`_events`, `_version`) use underscore prefix
- Public fields are acceptable for immutable or semantically-safe values (e.g., `name`, `code`)
- Write-sensitive fields should use `@property` getters with private backing fields when feasible

---

## 4. Invariant Protection

### 4.1 Ownership

ALL business rules must be enforced inside the aggregate root. **Never** place invariant logic in:
- Repositories
- Application services
- Infrastructure
- Test assertions alone

### 4.2 Error Type

```python
from app.domains.shared.exceptions import InvariantViolation

class InvalidMyStateError(InvariantViolation):
    def __init__(self, message: str) -> None:
        super().__init__(invariant="some_name", detail=message)
```

Rules:
- Extend `InvariantViolation` from the Shared Kernel
- The `invariant` parameter is a short kebab-case identifier (e.g., `"level_sequence"`)
- The `detail` parameter is a human-readable explanation

### 4.3 Pattern

```python
def do_something(self, ...) -> None:
    if not self._can_do_something():
        raise InvalidMyStateError("Cannot do something when ...")
    if <bad_condition>:
        raise InvalidMyStateError("...")
    # mutate
```

Rules:
- Check invariants at the START of the method, before any mutation
- One check per invariant violation
- Use guard clauses, not nested conditionals

---

## 5. Entity Integrity

### 5.1 Sub-Entities

Entities owned by the aggregate (e.g., Level inside Program):
- Are `Entity[UUID]` — NOT `AggregateRoot`
- Have NO lifecycle methods (no `activate`, `archive`, etc.)
- Have NO event recording capability (no `record_event`)
- Have NO standalone factory methods
- Are constructed externally and passed to the aggregate's behavior methods

```python
@dataclass(kw_only=True)
class MySubEntity(Entity[UUID]):
    # state fields only
    # utility methods only (called by aggregate, not externally)
    pass
```

### 5.2 Behavior Delegation

Sub-entities may have methods, but these are called ONLY by the aggregate root:

```python
# In aggregate:
def assign_something(self, entity_id: str, thing: Thing) -> None:
    entity = self._find_entity(entity_id)
    entity.do_thing(thing)
    self.record_event(ThingAssigned(...))

# In entity:
def do_thing(self, thing: Thing) -> None:
    self.thing = thing  # just sets state, no event, no invariant check
```

---

## 6. Event Integrity

### 6.1 Event Definition

```python
@dataclass(frozen=True, kw_only=True)
class SomethingHappened(DomainEvent):
    entity_id: str
    value: str
```

Rules:
- One file per event in `events/`
- Export from `events/__init__.py`
- Event name = `EntityName + PastParticiple` (e.g., `ProgramArchived`, `LevelCreated`)
- Events are `frozen=True` dataclasses — immutable
- Include all payload fields consumers will need
- Always include `aggregate_id` and `aggregate_type` (inherited from `DomainEvent`)

### 6.2 Event Recording

```python
self.record_event(
    SomethingHappened(
        aggregate_id=self.id,
        aggregate_type="MyAggregate",
        entity_id=str(some_id),
        some_value=value,
    )
)
```

Rules:
- Recorded INSIDE the aggregate's behavior method, after state mutation
- Never recorded by entities or services
- Exactly one event per mutation
- Verify with `pull_events()` in tests

### 6.3 Required Events

| Operation | Event |
|---|---|
| Create | `{Name}Created` |
| State transition | `{Name}{PastParticiple}` (e.g., `ProgramArchived`) |
| Child added | `{Child}Created` |
| Child removed | `{Child}Removed` |
| Assignment | `{Item}Assigned` |

---

## 7. Lifecycle Management

### 7.1 Status Value Object

```python
class MyStatus:
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"

    _valid_transitions: ClassVar[dict[str, set[str]]] = {
        DRAFT: {ACTIVE},
        ACTIVE: {ARCHIVED},
        ARCHIVED: {ACTIVE},
    }

    @classmethod
    def can_transition_to(cls, current: str, target: str) -> bool:
        return target in cls._valid_transitions.get(current, set())
```

Rules:
- Status is a class with string constants and a `can_transition_to` classmethod
- The transition table is a `ClassVar[dict[str, set[str]]]`
- The aggregate calls `can_transition_to` in each lifecycle method
- No-ops (transitioning to the same state) should return early without error

### 7.2 Lifecycle Methods Pattern

```python
def activate(self) -> None:
    if self.status == MyStatus.ACTIVE:  # no-op
        return
    if not MyStatus.can_transition_to(self.status, MyStatus.ACTIVE):
        raise InvalidStateError(f"Cannot transition from {self.status} to ACTIVE")
    self.status = MyStatus.ACTIVE
    self.record_event(Activated(...))
```

Rules:
- Idempotent transitions (same state → same state) are no-ops, not errors
- Invalid transitions raise `InvariantViolation` subclass
- Valid transitions update state AND record event

---

## 8. Repository Interfaces

```python
from abc import abstractmethod
from app.domains.shared.repository import Repository

class MyAggregateRepository(Repository["MyAggregate"]):
    @abstractmethod
    def add(self, aggregate: MyAggregate) -> None: ...

    @abstractmethod
    def get_by_id(self, id: str) -> MyAggregate | None: ...

    @abstractmethod
    def exists_by_code(self, code: MyCode) -> bool: ...
```

Rules:
- Extend `Repository[T]` from Shared Kernel
- Pure interface in domain layer — no implementation
- Use business-meaningful method names
- Only essential query methods — don't over-specify

---

## 9. Domain Purity Checklist

Every aggregate file must pass this checklist:

- [ ] No `from fastapi import ...`
- [ ] No `from sqlalchemy import ...`
- [ ] No `import json` or serialization code
- [ ] No `import httpx`, `import requests`, or HTTP imports
- [ ] No infrastructure imports of any kind
- [ ] No Pydantic models (use dataclasses)
- [ ] No database, cache, or file system references
- [ ] No environment variable access
- [ ] No `print()` or logging calls (logging belongs in infrastructure)
- [ ] Only imports from: standard library, Shared Kernel, same-domain modules

---

## 10. Shared Kernel Compliance

Every aggregate must use the Shared Kernel exclusively:

| Concept | Shared Kernel Source |
|---|---|
| Aggregate root base | `app.domains.shared.aggregate_root.AggregateRoot` |
| Entity base | `app.domains.shared.entity.Entity` |
| Value object base | `app.domains.shared.value_object.ValueObject` |
| Domain event base | `app.domains.shared.domain_event.DomainEvent` |
| Repository base | `app.domains.shared.repository.Repository` |
| Invariant exceptions | `app.domains.shared.exceptions.InvariantViolation` |
| Conflict exceptions | `app.domains.shared.exceptions.ConflictError` |
| NotFound exceptions | `app.domains.shared.exceptions.NotFoundError` |

No local reimplementation of any of these is permitted.

---

## 11. Testing Standards for Aggregates

Every aggregate must have tests for:

| Category | What to test | Minimum count |
|---|---|---|
| Creation | Factory creates valid state, emits event | 3 |
| Value Objects | Each VO: valid creation, invalid rejected, equality | 4 per VO |
| Lifecycle | Each transition: valid, invalid, no-op, event | 3 per method |
| Entity management | Add, remove, find, duplicate rejection | 4+ |
| Assignment | Assign, assign to missing, assign in invalid state | 3+ per assignment type |
| Invariants | Each business rule violation | 1 per invariant |
| Event collection | Events collected, pull clears list, multiple events | 3 |

All tests must be pure domain tests — no database, no infrastructure, no mocking.

---

## 12. Guidelines Derived From Program

These guidelines are extracted from the certified Program aggregate implementation at `app/domains/academic/entities/program.py`. Program was reviewed against 10 criteria in DWP-PROGRAM-003A and received:

**GOLDEN AGGREGATE CERTIFIED**

Any aggregate that deviates from these guidelines must:
1. Document the deviation in an ADR
2. Justify why the Program pattern does not apply
3. Pass a separate aggregate integrity review

---

*Reference implementation: `app/domains/academic/entities/program.py`*
*Review document: `governance/PROGRAM_AGGREGATE_INTEGRITY_REVIEW.md`*
*Established: 2026-07-26*
