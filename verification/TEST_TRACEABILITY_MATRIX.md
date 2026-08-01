# Test Traceability Matrix — Finance BC

**Date:** 2026-07-29
**Maps:** Invariant (INV-FIN) → Implementation → Test

---

## Invariant Coverage

| ID | Description | Enforced In | Domain Test | App Test | Infra Test | Integration |
|----|-------------|-------------|-------------|----------|------------|-------------|
| INV-FIN-001 | Money must be positive | Money.__post_init__ | `test_creation` | — | — | — |
| INV-FIN-002 | Money arithmetic preserves currency | Money.__add__, __sub__ | `test_addition`, `test_subtraction` | — | — | — |
| INV-FIN-003 | PaymentRequest 7-state transitions | PaymentRequestStatus.can_transition_to | `test_*` state machine VOs | — | — | — |
| INV-FIN-004 | SEND→SENT requires DRAFT | BillingAccount.send_payment_request | `test_send_payment_request` | `test_send_payment_request_handler` | — | `test_full_payment_lifecycle` |
| INV-FIN-005 | PAY→paid allocs must not exceed PR balance | BillingAccount.allocate_payment | `test_allocate_payment_exceeds_balance` | — | — | — |
| INV-FIN-006 | Payment alloc must be positive | BillingAccount.allocate_payment | `test_allocate_payment_zero_amount_raises` | — | — | — |
| INV-FIN-007 | Allocations→PAID→PARTIALLY_PAID→PAID | BillingAccount.allocate_payment | `test_allocate_payment_paid_transition` | — | — | — |
| INV-FIN-008 | Recording payment on closed BA raises | BillingAccount.record_payment | `test_deactivated_account_blocks_operations` | — | — | — |
| INV-FIN-009 | Credit transfers tracked on BillingAccount | BillingAccount.transfer_credit | `test_transfer_credit` | `test_transfer_credit_handler` | `test_persists_credit_transfers` | `test_credit_transfer_flow` |
| INV-FIN-010 | Outstanding balance derived from ledger | BillingAccount.get_derived_outstanding | `test_get_derived_outstanding` | — | — | — |
| INV-FIN-011 | PaymentRequest cancellable from DRAFT only | BillingAccount.cancel_payment_request | `test_cancel_payment_request` | `test_cancel_payment_request_handler` | — | — |
| INV-FIN-012 | Cancel PAID PR raises | BillingAccount.cancel_payment_request | `test_cancel_paid_payment_request` | — | — | — |
| INV-FIN-013 | BillingAccount 3-state lifecycle | BillingAccountStatus | `test_deactivate`, `test_reactivate`, `test_close` | `test_deactivate_handler`, `test_reactivate_handler`, `test_close_handler` | `test_update_scalar_fields` | — |
| INV-FIN-014 | CashSession 6-state lifecycle | SessionStatus.can_transition_to | `test_full_lifecycle` | — | — | `test_cash_session_lifecycle_with_variance` |
| INV-FIN-015 | CashMovement must reference valid session | (domain constraint) | — | — | — | — |
| INV-FIN-016 | CashMovement records on open session only | CashSession.record_movement | `test_record_movement_payment_received` | `test_record_cash_movement_handler` | — | — |
| INV-FIN-017 | Close on non-open session raises | CashSession.close | `test_close_without_open_raises` | — | — | — |
| INV-FIN-018 | Audit on non-closed session raises | CashSession.audit | `test_double_audit_raises` | — | — | — |
| INV-FIN-019 | Only one active CashSession per cashier | OpenCashSessionHandler | — | `test_open_cash_session_session_exists` | `test_get_active_by_cashier` | — |
| INV-FIN-020 | Ledger entries are immutable (append-only) | LedgerEntry | `test_ledger_entry_automatically_recorded` | — | `test_persists_ledger_entries` | — |
| INV-FIN-021 | Payment must have positive amount | BillingAccount.record_payment | `test_record_payment_zero_amount_raises` | — | — | — |
| INV-FIN-022 | Non-cash payment recorded without cash session | BillingAccount.record_payment | `test_record_payment_non_cash_raises` | — | — | — |
| INV-FIN-023 | Refund must not exceed paid amount | BillingAccount.issue_refund | `test_issue_refund_exceeds_paid` | — | — | — |
| INV-FIN-024 | Refund must reference paid PR | BillingAccount.issue_refund | `test_issue_refund_not_paid` | — | — | — |
| INV-FIN-025 | Refund requires authorization | BillingAccount.issue_refund | `test_issue_refund_requires_authorization` | — | — | — |
| INV-FIN-026 | Variance threshold escalation | CashSession.close | `test_close_with_variance_threshold_exceeded` | `test_close_cash_session_handler` | — | `test_cash_session_lifecycle_with_variance` |
| INV-FIN-027 | Discount must not exceed line item subtotal | BillingAccount.apply_discount | `test_apply_discount_exceeds_subtotal` | — | — | — |
| INV-FIN-028 | Discount applied to DRAFT or SENT only | BillingAccount.apply_discount | `test_apply_discount_raises_when_not_draft_or_sent` | — | — | — |
| INV-FIN-029 | Credit must have positive balance | BillingAccount.transfer_credit | (tested via get_derived_credit) | — | — | — |
| INV-FIN-030 | DiscountPolicy validates percentage range | DiscountPolicy.validate_discount | `test_discount_policy_validates_percentage_exceeds` | — | — | — |
| INV-FIN-031 | DiscountPolicy validates fixed amount threshold | DiscountPolicy.validate_discount | `test_discount_policy_validates_fixed_exceeds_threshold` | — | — | — |
| INV-FIN-032 | Due date calculation via BillingPolicy | BillingPolicy.calculate_due_date | `test_billing_policy_calculate_due_date` | — | — | — |
| INV-FIN-033 | Pro-rated amount via BillingPolicy | BillingPolicy.calculate_pro_rated_amount | `test_billing_policy_calculate_pro_rated` | — | — | — |
| INV-FIN-034 | RefundPolicy caps refund at paid amount | RefundPolicy.validate_refund | `test_refund_policy_full_refund`, `test_refund_policy_partial_refund` | — | — | — |
| INV-FIN-035 | CashSessionPolicy detects significant variance | CashSessionPolicy.is_variance_significant | `test_cash_session_policy_variance_significant` | — | — | — |
| INV-FIN-036 | CashSessionPolicy detects duration exceeded | CashSessionPolicy.is_duration_exceeded | `test_cash_session_policy_duration_exceeded` | — | — | — |
| INV-FIN-037 | AuditPolicy defines audit window | AuditPolicy.max_duration_hours | `test_audit_policy_defaults` | — | — | — |
| INV-FIN-038 | Version increment on each mutation | AggregateRoot | `test_version_increment_on_mutations` | — | `test_optimistic_locking_conflict` | — |
| INV-FIN-039 | Optimistic locking prevents stale writes | SqlAlchemy*Repository.update | — | — | `test_optimistic_locking_conflict` | — |
| INV-FIN-040 | Positive closing balance required for reconcile | CashSession.reconcile | `test_reconcile_requires_closing_balance` | — | — | — |
| INV-FIN-041 | Reconcile requires AUDITED state | CashSession.reconcile | `test_reconcile_raises_in_wrong_state` | — | — | — |
| INV-FIN-042 | PR overdue only after due date | BillingAccount.mark_payment_request_overdue | `test_mark_payment_request_overdue_before_due_date` | `test_mark_overdue_handler` | — | `test_overdue_and_cancellation` |
| INV-FIN-043 | PR with zero balance not overdue | BillingAccount.mark_payment_request_overdue | `test_mark_payment_request_overdue_zero_balance_raises` | — | — | — |
| INV-FIN-044 | PR sent before payment | BillingAccount.send_payment_request | (implicit in send→record flow) | — | — | `test_full_payment_lifecycle` |
| INV-FIN-045 | Cross-aggregate: RecordPayment → CashMovement | RecordPaymentHandler | — | `test_record_payment_handler_with_cash_movement` | — | `test_full_payment_lifecycle` |
| INV-FIN-046 | Duplicate refund on same PR raises | BillingAccount.issue_refund | `test_issue_refund_duplicate_raises` | — | — | — |
| INV-FIN-047 | Discount percentage within policy range | ApplyDiscountHandler | — | `test_apply_discount_handler_policy_violation` | — | — |

## State Machine Coverage

| State Machine | States | Transitions Tested |
|---|---|---|
| BillingAccountStatus | ACTIVE, INACTIVE, CLOSED | deactivate, reactivate, close |
| PaymentRequestStatus | 7 states | DRAFT→SENT, SENT→PAID, PARTIALLY_PAID→PAID, DRAFT→CANCELLED, SENT→OVERDUE, all state guards |
| SessionStatus | 6 states | OPEN→RECEIVING_PAYMENTS, RECEIVING_PAYMENTS→CLOSED, CLOSED→AUDITED, AUDITED→RECONCILED, variance→NEEDS_INVESTIGATION |
| OutstandingStatus | 5 states | CURRENT→AGING, AGING→DELINQUENT (via test data setup) |
| CreditStatus | 4 states | ACTIVE→PARTIALLY_USED, PARTIALLY_USED→FULLY_USED (via refund flow) |

## Policy Coverage

| Policy | Tests | Config Params |
|---|---|---|
| BillingPolicy | 3 | payment_due_days, pro_rated_days, ... |
| DiscountPolicy | 5 | max_percentage, max_fixed_amount, ... |
| RefundPolicy | 3 | refund_cap_percentage, ... |
| CashSessionPolicy | 3 | max_session_duration_hours, variance_threshold, ... |
| AuditPolicy | 1 | max_duration_hours, ... |

## Test File Reference

| File | Tests | Purpose |
|---|---|---|
| `tests/domains/finance/test_finance_domain.py` | 133 | Value objects, aggregates, policies, exceptions, domain invariants |
| `tests/application/finance/test_finance_application.py` | 48 | All 18 command handlers + 5 query handlers, success + failure paths |
| `tests/infrastructure/finance/test_repository.py` | 21 | SQLAlchemy repo CRUD, child persistence, optimistic locking |
| `tests/integration/test_finance_integration.py` | 5 | End-to-end flows: payment lifecycle, discount, credit, cash session, overdue |

(End of matrix)
