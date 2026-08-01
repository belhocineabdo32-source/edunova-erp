# FIN-006B — Derived Balance Production Defect

**Date:** 2026-07-29
**Task:** Resolve `get_derived_balance()` crash on negative balance
**Invariant:** INV-FIN-010 (Outstanding balance derived from ledger)

---

## Root Cause

`BillingAccount.get_derived_balance()` computes `debit_total - credit_total` from ledger entries and attempted to construct `Money(amount=negative_amount)`. The `Money` Value Object rejects negative amounts in `__post_init__`, causing a `ValueError` crash.

The net position of an account can legitimately be negative when total credits (payments) exceed total debits (charges) — a valid credit balance situation (e.g., overpayment, prepayment).

## Business Decision

**Outcome A — Negative balance is a valid business state.**

A `Balance` Value Object was introduced to represent a signed account balance, distinct from `Money` (which represents a non-negative monetary amount).

## Representation Decision

| Option | Decision |
|--------|----------|
| Modify Money to allow negatives | **Rejected** — Money is fundamentally a non-negative amount of currency. Changing it would break its semantics everywhere. |
| Clamp to zero | **Rejected** — Hides information. The actual balance matters for audit. |
| Introduce `Balance` VO | **Selected** — A new VO representing a signed financial position. Used only where net balance semantics apply. |

## Files Changed

| File | Change |
|------|--------|
| `app/domains/finance/value_objects/balance.py` | **New** — `Balance` Value Object (signed `amount: Decimal`, `currency: str`, methods `is_zero()`, `is_positive()`, `is_negative()`) |
| `app/domains/finance/value_objects/__init__.py` | Export `Balance` |
| `app/domains/finance/aggregates/billing_account.py` | Import `Balance`; `get_derived_balance()` now returns `Balance(amount=debit_total - credit_total)` instead of `Money(...)` |
| `app/domains/finance/events/ledger_entry_recorded.py` | `balance_after` field type changed from `Money \| None` to `Balance \| None` (semantically represents net account balance, not a monetary amount) |
| `app/application/finance/handlers.py` | `_d2f()` helper updated to handle `Balance` type; import added |

## Tests Added

| Test | Scenario | Result |
|------|----------|--------|
| `test_get_derived_balance_zero` | No ledger entries | `Balance(0)` |
| `test_get_derived_balance_positive` | Debits > Credits (customer owes) | `Balance(500)` positive |
| `test_get_derived_balance_negative` | Credits > Debits (customer has credit) | `Balance(-1000)` negative — **was crashing** |
| `test_get_derived_balance_large` | Multiple PRs, partial payment | `Balance(2500)` positive |

## Regression Analysis

- `get_derived_balance()` is called in exactly one production location: `_record_ledger_entry()` for the `LedgerEntryRecorded.balance_after` field.
- `balance_after` semantically represents a net account balance → `Balance` is the correct type.
- `get_derived_credit()` and `get_derived_outstanding()` are unaffected (they return `Money`, always non-negative).
- `_d2f()` helper in `handlers.py` handles both `Money` and `Balance` by extracting `.amount`.
- All DTOs use `float` for derived balance fields — no change needed.
- No persistence changes, no API changes, no event schema changes beyond type narrowing.
- All 210 tests pass.

## Backward Compatibility

| Concern | Impact |
|---------|--------|
| `get_derived_balance()` return type | `Balance` instead of `Money`. No external consumers call this method directly (confirmed via grep). Only internal caller is `_record_ledger_entry()` which was updated. |
| `LedgerEntryRecorded.balance_after` field type | `Balance \| None` instead of `Money \| None`. No event handlers consume this field (confirmed via grep). |
| DTO `derived_balance: float` | Unchanged. `_d2f()` converts `Balance` to float via `.amount`. |
| Serialization | Events are not persisted or serialized in the current test scope. Backward compatible. |

## Verification

| Gate | Status |
|------|--------|
| 136 domain tests | PASS |
| 48 application tests | PASS |
| 21 infrastructure tests | PASS |
| 5 integration tests | PASS |
| **Total: 210** | **ALL PASS** |
| Ruff | Clean (5 pre-existing warnings only) |
| Mypy | Clean (88 source files) |

(End of report)
