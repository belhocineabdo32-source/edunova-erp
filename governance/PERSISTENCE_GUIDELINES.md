# Persistence Guidelines

*Reference persistence standards for all EduNova domain implementations, derived from the Program BC architecture.*

---

## 1. Principles

### 1.1 Domain Never Knows About Persistence

Domain objects are pure Python. They must not:
- Import ORM or database modules
- Use ORM decorators or base classes
- Have `save()`, `commit()`, or `rollback()` methods
- Reference database columns, tables, or SQL
- Use lazy-loading proxies or ORM-managed relationships

### 1.2 Repository Is the Only Bridge

```
Domain ABC ← Infrastructure Implementation
```

- Domain defines the Repository as an abstract interface
- Infrastructure provides the concrete implementation
- Application code depends on the Repository ABC, never the implementation

### 1.3 One Repository Per Aggregate Root

Every aggregate root has exactly one repository. No repository serves multiple aggregates.

### 1.4 Data Mapper Over Active Record

Always use Data Mapper. Never extend domain objects with persistence behavior.

---

## 2. Database Choice

### Primary: PostgreSQL

PostgreSQL is the required database for all EduNova deployments.

Rationale:
- Mature SQLAlchemy support (native UUID, JSONB, array columns)
- Strong transactional guarantees
- `TIMESTAMP WITH TIME ZONE` support
- `SERIALIZABLE` isolation when needed
- Open source, widely hosted

### Secondary (Testing): SQLite + aiosqlite

- Use for unit/integration tests
- Use SQLAlchemy's `create_engine("sqlite:///:memory:")` for fast test runs
- One integration test suite runs against PostgreSQL to verify dialect compatibility

---

## 3. ORM Standard

### 3.1 Technology

SQLAlchemy 2.0+ with `mapped_column()` and imperative mapping.

### 3.2 Mapping Style

**DO NOT** use the legacy `declarative_base()` style or `mapped_column` on domain classes.

**DO** use separate persistence models or raw table definitions:

```python
# ✅ Correct: Separate table definition
program_table = Table(
    "programs",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("code", String(20), nullable=False, unique=True),
    Column("version", Integer, nullable=False, default=1),
)
```

```python
# ❌ Wrong: ORM mixed into domain
@dataclass
class Program(AggregateRoot[str]):
    id: str = mapped_column(primary_key=True)  # ORM leak
```

### 3.3 Composite Columns

Value objects that map to multiple columns use explicit mapper functions:

```python
def domain_book_price_to_columns(price: BookPrice | None) -> dict:
    if price is None:
        return {"price_amount": None, "price_currency": None}
    return {
        "price_amount": price.amount,
        "price_currency": price.currency,
    }

def columns_to_domain_book_price(row: RowMapping) -> BookPrice | None:
    if row.get("price_amount") is None:
        return None
    return BookPrice(amount=row["price_amount"], currency=row.get("price_currency", "DZD"))
```

---

## 4. Transaction Management

### 4.1 Who Owns the Transaction

| Layer | Responsibility |
|---|---|
| Application | Calls `UnitOfWork.commit()` |
| Repository | Calls `session.add()`, `session.execute()` — never commit/rollback |
| Domain | No transaction awareness at all |

### 4.2 UnitOfWork Implementation

```python
class SessionUnitOfWork(UnitOfWork):
    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def flush(self) -> None:
        self._session.flush()

    @property
    def session(self) -> Session:
        return self._session
```

### 4.3 Transaction Flow

```
1. Open session
2. Begin transaction (implicit on first SQL)
3. Load aggregate
4. Execute aggregate behavior
5. Flush (optional — for ID generation)
6. Commit transaction
7. Extract and publish events
8. Close session
```

---

## 5. Optimistic Locking

### 5.1 Version Field

Every aggregate root table must have a `version: INTEGER NOT NULL DEFAULT 1` column.

### 5.2 Update Pattern

```sql
UPDATE programs
SET version = version + 1, name = 'New Name', ...
WHERE id = 'abc-123' AND version = 1;
```

If `rowcount == 0`, raise `ConcurrencyConflictError`.

### 5.3 Domain Integration

Every aggregate root behavior method must call `self._increment_version()`:

```python
def do_something(self, ...) -> None:
    self._validate_invariants()
    self._mutate_state()
    self._increment_version()       # ← REQUIRED
    self.record_event(Event(...))   # ← REQUIRED
```

### 5.4 No Retry

Concurrency conflicts propagate to the caller. Retry is the caller's responsibility.

---

## 6. Aggregate Loading

### 6.1 Eager Loading

Always load the **full aggregate** in a single round-trip. Join child tables or use sequential queries — never lazy-load.

### 6.2 List Operations

List queries (`list_all`, `get_active`) load aggregate roots only — no children. Levels and child entities are loaded on demand via `get_by_id`.

### 6.3 Materialization

After loading, the aggregate must be **fully materialized**. No placeholders, proxies, or deferred loads. Every entity and value object must be a real Python object.

---

## 7. Value Object Persistence

### 7.1 Mapping Rules

| VO Type | Storage Strategy |
|---|---|
| Simple (single primitive) | Single column — e.g., `ProgramCode.value → programs.code` |
| Composite (multiple fields) | Multiple columns — e.g., `BookPrice(amount, currency) → book_packages.price_amount, book_packages.price_currency` |
| Status/Enum | String column — e.g., `programs.status VARCHAR(20)` |
| Optional | Nullable column — e.g., `levels.code VARCHAR(10)` when `LevelCode` is `None` |

### 7.2 No ORM Custom Types on VOs

Never add `@composite`, `TypeDecorator`, or custom SQLAlchemy types to a value object class.

### 7.3 Validation Duplication

VOs validate in `__post_init__`. The database should enforce the same constraints (NOT NULL, UNIQUE, CHECK) as a defense-in-depth measure, not as the primary validation layer.

---

## 8. Domain Events Persistence

### 8.1 Current (MVP)

Events are held in-memory on the aggregate root (`AggregateRoot._events`). They are:
- Extracted via `pull_events()` after successful commit
- Published via `EventPublisher.publish_many()`
- Discarded after publish (not persisted)

### 8.2 Future (Production)

Implement an event outbox table:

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

And a relay process that reads unpublished events and forwards them to the message bus.

---

## 9. Error Handling

### 9.1 Exception Translation Map

| Source | Exception | Application Failure Code |
|---|---|---|
| Domain | `InvariantViolation` | `"INVALID_STATE"` |
| Domain | `NotFoundError` | `"NOT_FOUND"` |
| Domain | `ConflictError` | `"CONFLICT"` |
| Domain | `ValidationError` (VO) | `"VALIDATION"` |
| Infrastructure | `ConcurrencyConflictError` | `"CONFLICT"` |
| Infrastructure | `IntegrityError` | `"CONSTRAINT"` |
| Infrastructure | `DBAPIError` | `"DATABASE_ERROR"` |

### 9.2 Translation Location

Exception translation occurs in the **Application Handler**, never in the Domain or Infrastructure layers.

---

## 10. Testing Strategy

### 10.1 Repository Tests

- One test class per repository method
- Use SQLite in-memory for fast test runs
- One test per method runs against PostgreSQL for dialect validation
- Test data is isolated (clean database between tests)

### 10.2 Test Structure

```python
class TestSqlAlchemyProgramRepository:
    def test_add_and_get_by_id(self, pg_session: Session) -> None:
        repo = SqlAlchemyProgramRepository(pg_session)
        program = _create_test_program()
        repo.add(program)
        pg_session.flush()
        loaded = repo.get_by_id(program.id)
        assert loaded is not None
        assert loaded.code == program.code
        assert loaded.name == program.name
```

### 10.3 Fixture Pattern

```python
@pytest.fixture
def pg_session(postgresql: PostgreSQL) -> Session:
    engine = create_engine(postgresql.url)
    metadata.create_all(engine)
    session = Session(engine)
    yield session
    session.close()
    metadata.drop_all(engine)
```

---

## 11. File Structure Standard

```
backend/app/infrastructure/
    __init__.py
    persistence/
        __init__.py
        database.py                  # Engine, session factory, metadata
        unit_of_work.py              # SQLAlchemyUnitOfWork
        <domain>/
            __init__.py
            <entity>_table.py        # Table definitions
            <entity>_mapper.py       # Domain ↔ persistence
            <entity>_repository.py   # Repository implementation
    messaging/
        __init__.py
        event_publisher.py           # EventPublisher implementation
    di/
        __init__.py
        container.py                 # DI configuration
```

---

## 12. Migration Strategy

- Use Alembic for schema migrations
- One migration per DWP that changes the schema
- Migrations are version-controlled alongside code
- Rolling forward only (no downgrade required for MVP)

---

## 13. Golden Reference

The Program BC infrastructure implementation at `backend/app/infrastructure/persistence/program/` is the Golden Reference for all future infrastructure implementations. Every new bounded context must follow:

- Same repository structure (`<entity>_table.py`, `<entity>_mapper.py`, `<entity>_repository.py`)
- Same mapper pattern (explicit domain ↔ column functions)
- Same transaction management (SessionUnitOfWork)
- Same optimistic locking (version column + WHERE clause)
- Same event extraction (pull_events() after commit)
- Same error translation map

---

*Reference implementation: `backend/app/infrastructure/persistence/program/` (DWP-PROGRAM-005)*
*Review document: `governance/PROGRAM_INFRASTRUCTURE_ARCHITECTURE.md`*
*Established: 2026-07-26*
