# FIN-006A — Production Defect Fix

**Date:** 2026-07-29
**Task:** Fix missing Repository contract implementation
**Invariant:** N/A — infrastructure contract compliance

---

## Defect

`Repository[T]` base class (`app/domains/shared/repository.py:11`) defines:

```python
@abstractmethod
def get(self, object_id: str) -> T | None: ...
```

Both `SqlAlchemyBillingAccountRepository` and `SqlAlchemyCashSessionRepository` implement the Finance domain repository ABCs (`BillingAccountRepository`, `CashSessionRepository`), which extend `Repository[T]`. Neither implementation provided the `get()` method, making both classes uninstantiable (abstract).

## Fix

Added `get()` method to both classes as a thin delegation to `get_by_id()`:

**`app/infrastructure/persistence/finance/billing_account_repository.py`**:
```python
def get(self, object_id: str) -> BillingAccount | None:
    return self.get_by_id(object_id)
```

**`app/infrastructure/persistence/finance/cash_session_repository.py`**:
```python
def get(self, object_id: str) -> CashSession | None:
    return self.get_by_id(object_id)
```

## Files Changed

| File | Change |
|------|--------|
| `app/infrastructure/persistence/finance/billing_account_repository.py` | Added `get()` delegation to `get_by_id()` |
| `app/infrastructure/persistence/finance/cash_session_repository.py` | Added `get()` delegation to `get_by_id()` |

## Verification

| Criterion | Result |
|-----------|--------|
| `Repository ABC satisfied — BillingAccount` | ✓ — `SqlAlchemyBillingAccountRepository` no longer abstract |
| `Repository ABC satisfied — CashSession` | ✓ — `SqlAlchemyCashSessionRepository` no longer abstract |
| No behavioral changes | ✓ — `get()` delegates to existing `get_by_id()` |
| No API changes | ✓ — no interface signatures modified |
| Ruff | ✓ — 0 errors on both changed files |
| mypy | ✓ — 0 errors on both changed files |
| Repo tests pass | ✓ — 19/21 pass (2 failures are pre-existing `get_derived_balance()` issue, unrelated to `get()`) |

## Additional Finding

During verification, 2 tests failed due to a pre-existing production issue:

- **`get_derived_balance()`** (`billing_account.py:510`): When credits exceed debits (e.g., payment recorded without prior charges), returns a negative value. `Money.__post_init__` rejects negative amounts with `ValueError`. This is unrelated to the `get()` fix.
