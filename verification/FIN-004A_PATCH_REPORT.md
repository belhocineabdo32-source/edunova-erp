# FIN-004A — Patch Report

**Date:** 2026-07-29
**Task:** Close remaining FIN-004 implementation gap
**Invariant:** INV-FIN-047

---

## Previous Behavior

`ApplyDiscountHandler` injected `DiscountPolicy` into its constructor but never called `validate_discount()` before invoking `BillingAccount.apply_discount()`. The policy object was dead code.

## New Behavior

`ApplyDiscountHandler.handle()` calls `self._discount_policy.validate_discount(value, discount_type)` before constructing the `FinancialDiscount` domain object and invoking the aggregate. If validation returns `False`, the handler returns `Failure(code="DISCOUNT_POLICY_VIOLATION", ...)` and aborts immediately — the aggregate is never loaded for mutation.

## Affected Invariant

**INV-FIN-047 — Discount Percentage Range**: A percentage-based FinancialDiscount's value must be between 0.0 (exclusive) and DiscountPolicy.max_percentage_discount (inclusive). Fixed discounts above threshold require approval (per policy config).

## Files Changed

| File | Change |
|------|--------|
| `backend/app/application/finance/handlers.py` | Added `validate_discount()` call in `ApplyDiscountHandler.handle()` before `account.apply_discount()` |

## Verification Criteria

| Criterion | Result |
|-----------|--------|
| `DiscountPolicy.validate_discount()` executes exactly once per command | ✓ |
| Validation failure aborts command execution (returns Failure) | ✓ |
| Aggregate is never modified after failed validation | ✓ — failure returned before `self._repository.get_by_id()` result is used for mutation |
| No domain logic moved to Application layer | ✓ — validation delegated entirely to `DiscountPolicy` |
| No duplicate validation | ✓ — single call, no inline checks |
| No modifications to Aggregate, Domain Policy, DTOs, or Repository | ✓ |
| Ruff | ✓ — 0 errors |
| mypy | ✓ — 0 errors |

## Result

**FIN-004 = COMPLETE — Remaining gaps = 0**
