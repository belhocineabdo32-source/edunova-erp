# Program Infrastructure Architecture

**DWP-PROGRAM-005A** — Infrastructure architecture definition for Program BC.

---

## Executive Summary

This document defines the infrastructure architecture for the Program Bounded Context. It establishes the persistence strategy, ORM mapping, transaction management, optimistic locking, event extraction, and error handling patterns that will be implemented in DWP-PROGRAM-005 (Infrastructure Implementation).

All decisions are designed to serve as the reference implementation pattern for every future EduNova bounded context.

**Verdict: APPROVED** — Ready for DWP-PROGRAM-005 implementation.

---

## 1. Repository Pattern

### Decision: Data Mapper

The Program BC uses the **Data Mapper** pattern. Domain objects are pure Python dataclasses with no knowledge of persistence. A separate mapper layer translates between domain objects and database rows.

**Why not Active Record:**
- Active Record couples domain logic to persistence (violates Clean Architecture)
- Domain objects would need ORM base classes (SQLAlchemy `declarative_base()`)
- Tests would require database setup even for pure domain logic
- Domain invariants would depend on `.commit()` / `.save()` calls

### Layer Isolation

```
┌─────────────────────────────┐
│       Domain Layer          │  Pure Python dataclasses
│   Program, Level, VOs       │  No SQLAlchemy, no ORM
├─────────────────────────────┤
│     Application Layer       │  Orchestra: load → execute → save → publish
│   Handlers, UoW, EP         │  Depends on Repository ABC only
├─────────────────────────────┤
│   Infrastructure Layer      │  SQLAlchemy implementation
│   SqlAlchemyProgramRepo     │  Implements ProgramRepository
│   SessionUnitOfWork          │  Implements UnitOfWork
│   SqlAlchemyEventPublisher   │  Implements EventPublisher
└─────────────────────────────┘
```

**Rules:**
- Domain layer imports **zero** infrastructure or ORM types
- Repository ABC is the **only** domain–infrastructure bridge
- Infrastructure imports domain types (Program, Level, VOs) — never the reverse

---

## 2. ORM Mapping Strategy

### Technology: SQLAlchemy 2.0+ with Core/ORM hybrid

SQLAlchemy is chosen for:
- Mature Python ORM with strict separation of domain vs. persistence models
- Support for `mapped_column()`, `relationship()`, composite types
- `Session` fits the UnitOfWork pattern naturally
- `asyncio` support for future scalability

### Mapping Approach: Explicit Mapper Configuration

**Rejected:** Declarative base class on domain objects (Active Record leak)
**Chosen:** Imperative/mapper configuration OR secondary `@dataclass` persistence model

Strategy: **Separate persistence models** in the infrastructure layer that mirror the domain structure, with explicit conversion functions.

```
backend/app/infrastructure/persistence/program/
    program_table.py           # SQLAlchemy table definition
    program_mapper.py          # ↔ Domain Mapper (domain → ORM, ORM → domain)
    level_table.py             # SQLAlchemy table definition
    level_mapper.py            # ↔ Domain Mapper
    book_package_table.py
    book_package_mapper.py
    assessment_plan_table.py
    assessment_plan_mapper.py
```

### Table Structure

**programs table:**
```sql
CREATE TABLE programs (
    id              VARCHAR(36) PRIMARY KEY,
    code            VARCHAR(20) NOT NULL UNIQUE,
    name            VARCHAR(255) NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'DRAFT',
    version         INTEGER NOT NULL DEFAULT 1,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX idx_programs_code ON programs(code);
CREATE INDEX idx_programs_status ON programs(status);
```

**levels table:**
```sql
CREATE TABLE levels (
    id                      UUID PRIMARY KEY,
    program_id              VARCHAR(36) NOT NULL REFERENCES programs(id),
    sequence_number         INTEGER NOT NULL,
    code                    VARCHAR(10),
    name                    VARCHAR(255) NOT NULL DEFAULT '',
    book_package_id         UUID REFERENCES book_packages(id),
    assessment_plan_id      UUID REFERENCES assessment_plans(id),
    created_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    UNIQUE(program_id, sequence_number)
);
CREATE INDEX idx_levels_program_id ON levels(program_id);
```

**book_packages table:**
```sql
CREATE TABLE book_packages (
    id              UUID PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    price_amount    NUMERIC(12, 2),
    price_currency  VARCHAR(3) DEFAULT 'DZD',
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

**assessment_plans table:**
```sql
CREATE TABLE assessment_plans (
    id              UUID PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
```

---

## 3. Aggregate Persistence

### Load Aggregate

```python
def get_by_id(self, program_id: str) -> Program | None:
    row = self._session.execute(
        select(program_table).where(program_table.c.id == program_id)
    ).mappings().one_or_none()
    if row is None:
        return None

    level_rows = self._session.execute(
        select(level_table)
        .where(level_table.c.program_id == program_id)
        .order_by(level_table.c.sequence_number)
    ).mappings().all()

    return self._map_to_domain(row, level_rows)
```

**Eager loading:** Levels are loaded in the same query round-trip as the Program (see Section 6).

### Save Aggregate

On `update()`:
```python
def update(self, program: Program) -> None:
    # Upsert program row
    self._session.execute(
        update(program_table)
        .where(program_table.c.id == program.id)
        .values(
            code=str(program.code),
            name=program.name,
            status=program.status,
            version=program.version,
            updated_at=datetime.now(timezone.utc),
        )
    )
    # Delete removed levels, insert/update current levels
    self._sync_levels(program)
```

On `add()`:
```python
def add(self, program: Program) -> None:
    self._session.execute(
        insert(program_table).values(
            id=program.id,
            code=str(program.code),
            name=program.name,
            status=program.status,
            version=program.version,
        )
    )
    self._save_levels(program)
```

### Delete (Archive Only)

There is no physical `DELETE` for Program. The `archive()` lifecycle method transitions the program to `ARCHIVED` status. The repository's `remove()` method reflects the domain concept of lifecycle-only mutability:

```python
def remove(self, program: Program) -> None:
    self._program_store.pop(program.id, None)  # In-memory
    # In SQL: soft-delete or hard-delete depending on business policy
    # For Program: hard-delete is acceptable if never referenced
```

### Version Update

The `AggregateRoot._version` field is incremented by the aggregate on every mutation:
- Currently `_increment_version()` exists but is not called in Program — this must be added in DWP-PROGRAM-005
- The version column in the `programs` table is used for optimistic locking (see Section 5)

### Event Extraction

After loading, events exist only on the aggregate (`program._events`). After save:
1. Handler calls `program.pull_events()`
2. Events are serialized and published via `EventPublisher.publish_many()`
3. Events are cleared from the aggregate

---

## 4. Transaction Strategy

### Verified Flow

```
Application Handler
  ↓
Repository.load()           ← no transaction boundary
  ↓
Aggregate behavior()        ← pure domain, no persistence
  ↓
Repository.save()           ← within UnitOfWork
  ↓
UnitOfWork.commit()         ← transaction committed
  ↓
EventPublisher.publish()    ← after commit, outside transaction
```

**Rules:**
- Transaction begins in Application Layer, **not** in Repository
- Repository **never** calls `commit()` or `rollback()`
- `UnitOfWork.commit()` owns the transaction boundary
- Events are published **only after** successful commit
- If commit fails, events are discarded (never published)

### UnitOfWork Implementation

```python
class SqlAlchemyUnitOfWork(UnitOfWork):
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory
        self._session: Session | None = None

    def __enter__(self) -> SqlAlchemyUnitOfWork:
        self._session = self._session_factory()
        return self

    def __exit__(self, *args: object) -> None:
        if self._session:
            self._session.close()

    @property
    def session(self) -> Session:
        assert self._session is not None
        return self._session

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def flush(self) -> None:
        self.session.flush()
```

---

## 5. Optimistic Locking

### Current State

`AggregateRoot._version` starts at `1`. The `_increment_version()` method exists but is **not currently called** by `Program`'s behavior methods. This is a known gap.

### Required Changes for DWP-PROGRAM-005

**In Domain:**
- Add `self._increment_version()` at the end of every mutation method in `Program`:
  - `add_level`
  - `remove_level`
  - `assign_book_package_to_level`
  - `assign_assessment_plan_to_level`
  - `activate`
  - `archive`
  - `restore`

**In Infrastructure:**
- On `update()`, include version in WHERE clause:
```python
result = self._session.execute(
    update(program_table)
    .where(program_table.c.id == program.id)
    .where(program_table.c.version == expected_version)
    .values(version=expected_version + 1, ...)
)
if result.rowcount == 0:
    raise ConcurrencyConflictError(
        f"Program {program.id} was modified by another transaction"
    )
```

### Conflict Detection

| Event | Behavior |
|---|---|
| `rowcount == 1` | Update succeeded — version was current |
| `rowcount == 0` | Version mismatch — another transaction modified the aggregate |
| Exception type | `ConcurrencyConflictError` (extends `DomainError`) |

### Retry Strategy

**Rejected:** Automatic retry (could mask logic bugs, idempotency not guaranteed)
**Chosen:** Propagate to Application Layer → `Failure("CONFLICT", ...)` → caller decides

```python
# Infrastructure
class ConcurrencyConflictError(DomainError): ...

# Application translation
except ConcurrencyConflictError:
    return Result.failure(Failure("CONFLICT", "Concurrent modification detected"))
```

---

## 6. Loading Strategy

### Decision: Eager Loading

The entire Program aggregate (Program + Levels + BookPackages + AssessmentPlans) is loaded in a **single database round-trip** using `JOIN` or two sequential queries (program + levels with joined book packages and assessment plans).

**Why Eager (not Lazy):**
- **Aggregate boundary**: An aggregate must be loaded in a consistent state. Lazy loading would leave parts of the aggregate unloaded, risking stale data or N+1 queries.
- **Performance**: The Program aggregate is small (typically 1–20 levels). Eager loading adds negligible overhead.
- **Simplicity**: One load method, one code path. No `lazy="select"` or `lazy="joined"` configuration.
- **Event extraction**: `pull_events()` requires the fully materialized aggregate. Partial loading would miss events.

**Query pattern:**
```python
# Single method that loads the full aggregate
def _load_program_with_children(self, program_id: str) -> Program | None:
    # Load program row
    program_row = ...
    # Load all levels with book packages and assessment plans
    level_rows = self._session.execute(
        select(level_table, book_packages, assessment_plans)
        .outerjoin(book_packages, ...)
        .outerjoin(assessment_plans, ...)
        .where(level_table.c.program_id == program_id)
        .order_by(level_table.c.sequence_number)
    ).all()
    return self._map_to_domain(program_row, level_rows)
```

**For list queries** (`list_all`, `get_active`): Load programs only (no levels). Levels are loaded lazily on demand via `get_by_id`.

---

## 7. Value Object Mapping

### Mapping Strategy

All value objects are mapped **explicitly** in the mappers. No ORM-specific behavior (composite types, custom type decorators) is added to the VO classes.

### Mapping Table

| Domain VO | DB Column(s) | Mapper Logic |
|---|---|---|
| `ProgramCode(value: str)` | `programs.code` (VARCHAR(20)) | `row.code` ↔ `ProgramCode(value=row.code)` |
| `ProgramStatus.DRAFT/ACTIVE/ARCHIVED` | `programs.status` (VARCHAR(20)) | `row.status` ↔ string constant |
| `LevelCode(value: str \| None)` | `levels.code` (VARCHAR(10), nullable) | `row.code` ↔ `LevelCode(value=row.code)` if not None else `None` |
| `BookPrice(amount: Decimal, currency: str)` | `book_packages.price_amount`, `book_packages.price_currency` | Composite: two columns → one VO |

### Example: BookPrice Mapping

```python
# Db → Domain
def _map_price(row: Mapping) -> BookPrice | None:
    if row.get("price_amount") is None:
        return None
    return BookPrice(
        amount=Decimal(str(row["price_amount"])),
        currency=row.get("price_currency", "DZD"),
    )

# Domain → Db
def _unmap_price(price: BookPrice | None) -> dict:
    if price is None:
        return {"price_amount": None, "price_currency": None}
    return {
        "price_amount": float(price.amount),
        "price_currency": price.currency,
    }
```

**Critical Rule: VOs must not be modified by the mapper.** VOs are `frozen=True` dataclasses. The mapper creates new instances; it never mutates existing ones.

---

## 8. Domain Events

### Where Pending Events Live

Pending events are stored on the aggregate root in `AggregateRoot._events: list[DomainEvent]`. They are:
- Added by `record_event()` during domain operations
- Cleared by `pull_events()` after successful commit and publish
- Not persisted to the database (events are notification records, not state)

### How Infrastructure Extracts Them

```python
def _save_and_publish(program: Program, repo: ProgramRepository, uow: UnitOfWork, publisher: EventPublisher) -> None:
    repo.update(program)
    uow.commit()
    events = program.pull_events()
    if events:
        publisher.publish_many(events)
```

### When EventPublisher Is Invoked

**After** `UnitOfWork.commit()` succeeds. If commit fails:
- No events are published
- Events remain on the aggregate (they will be republished on retry — the aggregate's `_events` list was not cleared)

### How Events Are Cleared

`program.pull_events()` both returns and clears the list:
```python
def pull_events(self) -> list[DomainEvent]:
    events = list(self._events)
    self._events.clear()
    return events
```

### Future: Event Persistence (Outbox Pattern)

For production reliability, events should be persisted in an **outbox table** within the same transaction:

```sql
CREATE TABLE domain_event_outbox (
    id              UUID PRIMARY KEY,
    event_type      VARCHAR(255) NOT NULL,
    aggregate_id    VARCHAR(36) NOT NULL,
    aggregate_type  VARCHAR(100) NOT NULL,
    payload         JSONB NOT NULL,
    occurred_at     TIMESTAMP WITH TIME ZONE NOT NULL,
    published_at    TIMESTAMP WITH TIME ZONE
);
```

This is **deferred** to post-MVP as it requires a separate event relay process.

---

## 9. Error Translation

### Translation Layer

Infrastructure exceptions are translated to application `Failure` objects at the handler boundary. Domain exceptions are translated separately.

```
┌──────────────────────────────────────────────┐
│               Domain Layer                    │
│  InvalidLevelSequenceError                    │
│  (extends InvariantViolation)                 │
└──────────────┬───────────────────────────────┘
               │ caught by handler
               ▼
┌──────────────────────────────────────────────┐
│           Application Layer (Handler)         │
│  InvalidLevelSequenceError → Failure(         │
│    code="INVALID_STATE",                      │
│    message=str(e)                             │
│  )                                            │
└──────────────┬───────────────────────────────┘
               │
               ▼
┌──────────────────────────────────────────────┐
│          Infrastructure Layer                 │
│  ConcurrencyConflictError  →  Failure(        │
│    code="CONFLICT",                           │
│    message="Concurrent modification detected" │
│  )                                            │
│  IntegrityError         →  Failure(           │
│    code="CONSTRAINT",                         │
│    message="Database constraint violation"    │
│  )                                            │
│  DBAPIError             →  Failure(           │
│    code="DATABASE_ERROR",                     │
│    message="Internal database error"          │
│  )                                            │
└──────────────────────────────────────────────┘
```

### Error Map

| Infrastructure Exception | Application Failure Code |
|---|---|
| `ConcurrencyConflictError` | `"CONFLICT"` |
| `IntegrityError` (duplicate code) | `"CONSTRAINT"` |
| `DBAPIError` / `OperationalError` | `"DATABASE_ERROR"` |
| `StatementError` | `"DATABASE_ERROR"` |

### Domain Isolation

Domain objects never catch or handle infrastructure exceptions. The dependency arrow ensures:
- Domain → Domain exceptions only
- Application catches Domain exceptions → translates to Failure
- Application catches Infrastructure exceptions → (future) translates to Failure
- Infrastructure never catches Domain exceptions

---

## 10. Performance Considerations

### Indexes

| Table | Index | Purpose |
|---|---|---|
| `programs` | PK on `id` | Primary lookup |
| `programs` | UNIQUE on `code` | `get_by_code`, `exists_by_code` |
| `programs` | INDEX on `status` | `list_active`, `get_active` |
| `levels` | PK on `id` | Primary lookup |
| `levels` | INDEX on `program_id` | Load levels by program |
| `levels` | UNIQUE on `(program_id, sequence_number)` | Enforce domain invariant at DB level |
| `book_packages` | PK on `id` | Primary lookup |
| `assessment_plans` | PK on `id` | Primary lookup |

### Batch Loading

- `list_all` / `get_active`: Load programs only (no levels). This is acceptable because:
  - List operations do not need level data
  - Level data is loaded on demand via `get_by_id` → `GetProgramById` → `GetProgramLevelsQuery`
- Program creation returns a `ProgramDTO` with level information (levels are empty at creation)

### N+1 Prevention

| Scenario | Strategy |
|---|---|
| Get single program + levels | Eager load (single JOIN or 2 queries) |
| List all programs | Programs only, no levels |
| Get levels for a program | Load from program.levels (already materialized) |

### Future Scalability

- **Read replicas**: Queries (`list_all`, `get_by_id`) can be routed to read replicas; commands must use the primary
- **Caching**: When read throughput increases, `get_by_id` results can be cached (Redis, Memcached) with cache invalidation on `update()`
- **Pagination**: When `list_all` exceeds ~1000 programs, add `offset`/`limit` parameters

**No premature optimization.** The above strategies are sufficient for the initial implementation (estimated <100 programs per deployment).

---

## 11. File Structure

```
backend/app/infrastructure/
    __init__.py
    persistence/
        __init__.py
        database.py              # Engine, session factory, base metadata
        unit_of_work.py          # SqlAlchemyUnitOfWork
        program/
            __init__.py
            program_table.py     # Table definitions
            program_mapper.py    # Domain ↔ persistence mapping
            program_repository.py # SqlAlchemyProgramRepository
    messaging/
        __init__.py
        event_publisher.py       # SqlAlchemyEventPublisher (in-memory for MVP)
    di/
        __init__.py
        container.py             # Dependency injection configuration
```

---

## 12. Implementation Order (DWP-PROGRAM-005)

1. Create SQLAlchemy table definitions
2. Create mapper functions (domain → ORM, ORM → domain)
3. Implement `SqlAlchemyProgramRepository`
4. Add `_increment_version()` calls to Program domain methods
5. Implement `SqlAlchemyUnitOfWork`
6. Implement `InMemoryEventPublisher` (MVP)
7. Wire up dependency injection
8. Write integration tests
9. Add migration script

---

## Acceptance Criteria

| Criterion | Status |
|---|---|
| Repository pattern approved | ✓ Data Mapper chosen |
| ORM strategy approved | ✓ SQLAlchemy, explicit mappers, separate persistence models |
| Transaction strategy approved | ✓ UoW owned by Application, Repository never commits |
| Optimistic locking defined | ✓ Version field, WHERE clause on update, ConflictError |
| Event persistence defined | ✓ In-memory for MVP, outbox pattern documented for future |
| Value Object mapping defined | ✓ Explicit mapper functions, no ORM in VOs |
| No Domain leakage | ✓ Domain has zero infrastructure imports |
| Ready for Infrastructure implementation | ✓ Yes |

---

*Review conducted: 2026-07-26*
*Review type: DWP-PROGRAM-005A Infrastructure Architecture Review*
*Status: APPROVED — Ready for DWP-PROGRAM-005*
