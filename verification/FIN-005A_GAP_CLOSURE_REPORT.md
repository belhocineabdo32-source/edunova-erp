# FIN-005A — Gap Closure Report

**Date:** 2026-07-29
**Task:** Close remaining FIN-005 known gap
**Invariant:** INV-FIN-026

---

## Previous Behavior

`CashSession.close()` calculated variance but never checked it against `CashSessionPolicy.variance_threshold`. No domain event was emitted when the variance exceeded the threshold. The `CloseCashSessionHandler` did not inject or use `CashSessionPolicy`.

## New Behavior

1. `CashSession.close()` accepts optional `variance_threshold: float | None = None` parameter.
2. When `variance_threshold` is provided and `abs(variance.amount) > variance_threshold`, a `CashVarianceExceeded` domain event is emitted alongside `CashSessionClosed`.
3. `CloseCashSessionHandler` injects `CashSessionPolicy` and passes `self._cs_policy.variance_threshold` to `session.close()`.

## Affected Invariant

**INV-FIN-026 — Variance Threshold Escalation**: If the absolute variance at session closing exceeds `CashSessionPolicy.variance_threshold`, a `CashVarianceExceeded` domain event must be emitted alongside `CashSessionClosed`.

## Files Changed

| File | Change |
|------|--------|
| `backend/app/domains/finance/events/cash_variance_exceeded.py` | **New** — `CashVarianceExceeded` dataclass event (session_id, cashier_id, expected_amount, actual_amount, variance, threshold, closed_at) |
| `backend/app/domains/finance/events/__init__.py` | Registered `CashVarianceExceeded` in imports and `__all__` |
| `backend/app/domains/finance/aggregates/cash_session.py` | Added `variance_threshold` param to `close()`; emits `CashVarianceExceeded` when threshold exceeded |
| `backend/app/application/finance/handlers.py` | `CloseCashSessionHandler` now injects `CashSessionPolicy` and passes `variance_threshold` to `close()` |
| `edunova-blueprint/docs/finance/FINANCE_EVENT_CATALOG.md` | Added `FIN-EVT-16: CashVarianceExceeded`; renumbered `LedgerEntryRecorded` to FIN-EVT-17 |
| `edunova-blueprint/docs/finance/FINANCE_INVARIANT_MATRIX.md` | Updated INV-FIN-026 description, summary table, acknowledgements |

## Verification Criteria

| Criterion | Result |
|-----------|--------|
| `CashVarianceExceeded` event exists with all required payload fields | ✓ |
| `CashSession.close()` accepts `variance_threshold` param (optional) | ✓ |
| Event emitted when `abs(variance) > threshold` | ✓ |
| Event **not** emitted when threshold is `None` or variance within bounds | ✓ — conditional check |
| No domain logic moved to Application layer | ✓ — threshold injected as data, not logic |
| Aggregate does not call external services (repo, gateway, notification) | ✓ — only `record_event()` on self |
| `CloseCashSessionHandler` injects `CashSessionPolicy` | ✓ |
| `CashSessionPolicy.variance_threshold` defaults to `500.0` | ✓ — no change to policy |
| Ruff | ✓ — 0 errors on all changed files |
| mypy | ✓ — 0 errors on all changed files |

## Result

**FIN-005 known gaps = 0 — All 46 active invariants structurally enforced.**
