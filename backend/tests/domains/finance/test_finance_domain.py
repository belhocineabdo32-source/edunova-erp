from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest

from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.financial_discount import FinancialDiscount
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.events.cash_movement_recorded import CashMovementRecorded
from app.domains.finance.events.cash_session_audited import CashSessionAudited
from app.domains.finance.events.cash_session_closed import CashSessionClosed
from app.domains.finance.events.cash_session_opened import CashSessionOpened
from app.domains.finance.events.cash_session_reconciled import CashSessionReconciled
from app.domains.finance.events.cash_variance_exceeded import CashVarianceExceeded
from app.domains.finance.events.credit_created import CreditCreated
from app.domains.finance.events.credit_transferred import CreditTransferred
from app.domains.finance.events.financial_discount_applied import (
    FinancialDiscountApplied,
)
from app.domains.finance.events.payment_allocation_recorded import (
    PaymentAllocationRecorded,
)
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.events.payment_request_created import PaymentRequestCreated
from app.domains.finance.events.payment_request_overdue import PaymentRequestOverdue
from app.domains.finance.events.payment_request_paid import PaymentRequestPaid
from app.domains.finance.events.payment_request_sent import PaymentRequestSent
from app.domains.finance.events.receipt_issued import ReceiptIssued
from app.domains.finance.events.refund_issued import RefundIssued
from app.domains.finance.events.refund_processed import RefundProcessed
from app.domains.finance.exceptions.finance_exceptions import (
    CashSessionClosedError,
    InvalidPaymentAllocationError,
    InvalidStateTransitionError,
    LedgerInvariantViolationError,
    OutstandingNegativeError,
    RefundLimitExceededError,
)
from app.domains.finance.policies.audit_policy import AuditPolicy
from app.domains.finance.policies.billing_policy import BillingPolicy
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.policies.discount_policy import DiscountPolicy
from app.domains.finance.policies.refund_policy import RefundPolicy
from app.domains.finance.value_objects.balance import Balance
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.discount_type import DiscountType
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.finance.value_objects.payment_request_status import (
    PaymentRequestStatus,
)
from app.domains.finance.value_objects.refund_type import RefundType
from app.domains.finance.value_objects.session_status import SessionStatus


def make_account(**kwargs: Any) -> BillingAccount:
    defaults: dict = {
        "id": str(uuid4()),
        "student_id": "s1",
    }
    merged = {**defaults, **kwargs}
    return BillingAccount(**merged)


def make_pr_line_item(**kwargs: Any) -> PaymentRequestLineItem:
    defaults = {
        "id": str(uuid4()),
        "fee_type": FeeType.TUITION,
        "description": "Tuition fee",
        "amount": Money(amount=Decimal(1000)),
        "quantity": 1,
    }
    merged = {**defaults, **kwargs}
    return PaymentRequestLineItem(**merged)


def add_pr(account: BillingAccount, **overrides: Any) -> tuple[BillingAccount, str]:
    period_start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    period_end = datetime(2025, 1, 31, tzinfo=timezone.utc)
    due_date = datetime(2025, 2, 15, tzinfo=timezone.utc)
    line_items = [make_pr_line_item()]
    params = {
        "enrollment_id": "e1",
        "group_id": "g1",
        "period_start": period_start,
        "period_end": period_end,
        "due_date": due_date,
        "line_items": line_items,
    }
    params.update(overrides)
    pr_id = account.create_payment_request(**params)  # type: ignore[arg-type]
    return account, pr_id


class TestMoney:
    def test_creation(self):
        m = Money(amount=Decimal(100))
        assert m.amount == Decimal(100)
        assert m.currency == "DZD"

    def test_immutability(self):
        m = Money(amount=Decimal(50))
        with pytest.raises(AttributeError):
            m.amount = Decimal(100)

    def test_addition(self):
        a = Money(amount=Decimal(100))
        b = Money(amount=Decimal(50))
        result = a + b
        assert result.amount == Decimal(150)

    def test_subtraction(self):
        a = Money(amount=Decimal(100))
        b = Money(amount=Decimal(30))
        result = a - b
        assert result.amount == Decimal(70)

    def test_multiplication(self):
        m = Money(amount=Decimal(100))
        result = m * 3
        assert result.amount == Decimal(300)

    def test_is_zero(self):
        assert Money.zero().is_zero() is True
        assert Money(amount=Decimal(1)).is_zero() is False

    def test_is_positive(self):
        assert Money(amount=Decimal(1)).is_positive() is True
        assert Money(amount=Decimal(0)).is_positive() is False

    def test_negative_amount_raises(self):
        with pytest.raises(ValueError, match="Money amount cannot be negative"):
            Money(amount=Decimal(-1))

    def test_zero_factory(self):
        z = Money.zero()
        assert z.amount == Decimal(0)

    def test_currency_mismatch_raises(self):
        a = Money(amount=Decimal(10), currency="DZD")
        b = Money(amount=Decimal(5), currency="EUR")
        with pytest.raises(ValueError):
            a + b

    def test_empty_currency_raises(self):
        with pytest.raises(ValueError, match="Currency cannot be empty"):
            Money(amount=Decimal(10), currency="")


class TestPaymentRequestStatus:
    def test_can_transition_draft_to_sent(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.DRAFT, PaymentRequestStatus.SENT) is True

    def test_can_transition_draft_to_cancelled(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.DRAFT, PaymentRequestStatus.CANCELLED) is True

    def test_can_transition_sent_to_partially_paid(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.SENT, PaymentRequestStatus.PARTIALLY_PAID) is True

    def test_can_transition_sent_to_paid(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.SENT, PaymentRequestStatus.PAID) is True

    def test_can_transition_sent_to_overdue(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.SENT, PaymentRequestStatus.OVERDUE) is True

    def test_can_transition_sent_to_cancelled(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.SENT, PaymentRequestStatus.CANCELLED) is True

    def test_can_transition_partially_paid_to_paid(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.PARTIALLY_PAID, PaymentRequestStatus.PAID) is True

    def test_can_transition_partially_paid_to_overdue(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.PARTIALLY_PAID, PaymentRequestStatus.OVERDUE) is True

    def test_can_transition_paid_to_refunded(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.PAID, PaymentRequestStatus.REFUNDED) is True

    def test_can_transition_paid_to_cancelled(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.PAID, PaymentRequestStatus.CANCELLED) is True

    def test_can_transition_overdue_to_paid(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.OVERDUE, PaymentRequestStatus.PAID) is True

    def test_forbidden_transitions(self):
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.DRAFT, PaymentRequestStatus.PAID) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.DRAFT, PaymentRequestStatus.OVERDUE) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.DRAFT, PaymentRequestStatus.REFUNDED) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.CANCELLED, PaymentRequestStatus.DRAFT) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.REFUNDED, PaymentRequestStatus.DRAFT) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.OVERDUE, PaymentRequestStatus.DRAFT) is False
        assert PaymentRequestStatus.can_transition(PaymentRequestStatus.PAID, PaymentRequestStatus.SENT) is False

    def test_terminal_statuses(self):
        terminal = PaymentRequestStatus._terminal
        assert PaymentRequestStatus.CANCELLED in terminal
        assert PaymentRequestStatus.REFUNDED in terminal
        assert PaymentRequestStatus.DRAFT not in terminal
        assert PaymentRequestStatus.PAID not in terminal

    def test_is_terminal(self):
        assert PaymentRequestStatus.is_terminal(PaymentRequestStatus.CANCELLED) is True
        assert PaymentRequestStatus.is_terminal(PaymentRequestStatus.REFUNDED) is True
        assert PaymentRequestStatus.is_terminal(PaymentRequestStatus.DRAFT) is False
        assert PaymentRequestStatus.is_terminal(PaymentRequestStatus.SENT) is False

    def test_valid_statuses(self):
        statuses = PaymentRequestStatus.valid_statuses()
        assert PaymentRequestStatus.DRAFT in statuses
        assert PaymentRequestStatus.SENT in statuses
        assert PaymentRequestStatus.PARTIALLY_PAID in statuses
        assert PaymentRequestStatus.PAID in statuses
        assert PaymentRequestStatus.OVERDUE in statuses
        assert PaymentRequestStatus.CANCELLED in statuses
        assert PaymentRequestStatus.REFUNDED in statuses
        assert len(statuses) == 7


class TestSessionStatus:
    def test_valid_transitions(self):
        assert SessionStatus.can_transition(SessionStatus.OPEN, SessionStatus.RECEIVING_PAYMENTS) is True
        assert SessionStatus.can_transition(SessionStatus.RECEIVING_PAYMENTS, SessionStatus.CLOSED) is True
        assert SessionStatus.can_transition(SessionStatus.CLOSED, SessionStatus.AUDITED) is True
        assert SessionStatus.can_transition(SessionStatus.CLOSED, SessionStatus.NEEDS_INVESTIGATION) is True
        assert SessionStatus.can_transition(SessionStatus.AUDITED, SessionStatus.RECONCILED) is True
        assert SessionStatus.can_transition(SessionStatus.NEEDS_INVESTIGATION, SessionStatus.RECONCILED) is True

    def test_forbidden_transitions(self):
        assert SessionStatus.can_transition(SessionStatus.OPEN, SessionStatus.CLOSED) is False
        assert SessionStatus.can_transition(SessionStatus.OPEN, SessionStatus.AUDITED) is False
        assert SessionStatus.can_transition(SessionStatus.RECEIVING_PAYMENTS, SessionStatus.AUDITED) is False
        assert SessionStatus.can_transition(SessionStatus.CLOSED, SessionStatus.RECONCILED) is False
        assert SessionStatus.can_transition(SessionStatus.AUDITED, SessionStatus.CLOSED) is False
        assert SessionStatus.can_transition(SessionStatus.RECONCILED, SessionStatus.OPEN) is False

    def test_terminal_statuses(self):
        terminal = SessionStatus._terminal
        assert SessionStatus.RECONCILED in terminal
        assert SessionStatus.OPEN not in terminal
        assert SessionStatus.CLOSED not in terminal

    def test_is_terminal(self):
        assert SessionStatus.is_terminal(SessionStatus.RECONCILED) is True
        assert SessionStatus.is_terminal(SessionStatus.OPEN) is False
        assert SessionStatus.is_terminal(SessionStatus.CLOSED) is False


class TestBillingAccountStatus:
    def test_valid_transitions(self):
        assert BillingAccountStatus.can_transition(BillingAccountStatus.ACTIVE, BillingAccountStatus.INACTIVE) is True
        assert BillingAccountStatus.can_transition(BillingAccountStatus.INACTIVE, BillingAccountStatus.ACTIVE) is True
        assert BillingAccountStatus.can_transition(BillingAccountStatus.INACTIVE, BillingAccountStatus.CLOSED) is True

    def test_forbidden_transitions(self):
        assert BillingAccountStatus.can_transition(BillingAccountStatus.ACTIVE, BillingAccountStatus.CLOSED) is False
        assert BillingAccountStatus.can_transition(BillingAccountStatus.CLOSED, BillingAccountStatus.ACTIVE) is False
        assert BillingAccountStatus.can_transition(BillingAccountStatus.CLOSED, BillingAccountStatus.INACTIVE) is False

    def test_terminal(self):
        assert BillingAccountStatus.is_terminal(BillingAccountStatus.CLOSED) is True
        assert BillingAccountStatus.is_terminal(BillingAccountStatus.ACTIVE) is False
        assert BillingAccountStatus.is_terminal(BillingAccountStatus.INACTIVE) is False


class TestCashMovementType:
    def test_enum_values(self):
        assert CashMovementType.PAYMENT_RECEIVED == "PAYMENT_RECEIVED"
        assert CashMovementType.DISBURSEMENT == "DISBURSEMENT"
        assert CashMovementType.ADJUSTMENT == "ADJUSTMENT"

    def test_members(self):
        assert len(CashMovementType) == 3


class TestBillingAccount:
    def test_activate_default_status(self):
        account = make_account()
        assert account.status == BillingAccountStatus.ACTIVE
        assert account.student_id == "s1"

    def test_deactivate(self):
        account = make_account()
        account.pull_events()
        account.deactivate()
        assert account.status == BillingAccountStatus.INACTIVE

    def test_deactivate_raises_with_open_pr(self):
        account = make_account()
        account.pull_events()
        add_pr(account)
        with pytest.raises(InvalidStateTransitionError):
            account.deactivate()

    def test_reactivate(self):
        account = make_account()
        account.pull_events()
        account.deactivate()
        account.reactivate()
        assert account.status == BillingAccountStatus.ACTIVE

    def test_reactivate_raises_if_not_inactive(self):
        account = make_account()
        account.pull_events()
        with pytest.raises(InvalidStateTransitionError):
            account.reactivate()

    def test_close(self):
        account = make_account()
        account.pull_events()
        account.deactivate()
        account.close()
        assert account.status == BillingAccountStatus.CLOSED

    def test_close_raises_if_not_inactive(self):
        account = make_account()
        account.pull_events()
        with pytest.raises(InvalidStateTransitionError):
            account.close()

    def test_create_payment_request(self):
        account = make_account()
        account.pull_events()
        period_start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        period_end = datetime(2025, 1, 31, tzinfo=timezone.utc)
        due_date = datetime(2025, 2, 15, tzinfo=timezone.utc)
        line_items = [make_pr_line_item()]
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            line_items=line_items,
        )
        assert pr_id is not None
        pr = account.payment_requests[pr_id]
        assert pr.status == PaymentRequestStatus.DRAFT
        assert pr.subtotal.amount == Decimal(1000)
        assert pr.enrollment_id == "e1"

    def test_create_payment_request_raises_if_not_active(self):
        account = make_account()
        account.pull_events()
        account.deactivate()
        with pytest.raises(InvalidStateTransitionError):
            add_pr(account)

    def test_send_payment_request(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        pr = account.payment_requests[pr_id]
        assert pr.status == PaymentRequestStatus.SENT

    def test_send_payment_request_raises_wrong_state(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        with pytest.raises(InvalidStateTransitionError):
            account.send_payment_request(pr_id)

    def test_apply_discount(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        discount = FinancialDiscount(
            id=str(uuid4()),
            type=DiscountType.PERCENTAGE,
            value=10.0,
            reason="Promo",
            authorized_by="admin",
            applied_at=datetime.now(timezone.utc),
        )
        account.apply_discount(pr_id, discount)
        pr = account.payment_requests[pr_id]
        assert pr.discount_total.amount == Decimal(100)

    def test_apply_discount_exceeds_subtotal(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        discount = FinancialDiscount(
            id=str(uuid4()),
            type=DiscountType.PERCENTAGE,
            value=110.0,
            reason="Too much",
            authorized_by="admin",
            applied_at=datetime.now(timezone.utc),
        )
        with pytest.raises(LedgerInvariantViolationError):
            account.apply_discount(pr_id, discount)

    def test_apply_discount_raises_when_not_draft_or_sent(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        account.pull_events()
        account, pr_id2 = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id2)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(2000)))
        account.allocate_payment(payment_id, pr_id2, Money(amount=Decimal(1000)))
        discount = FinancialDiscount(
            id=str(uuid4()),
            type=DiscountType.PERCENTAGE,
            value=Decimal(10),
            reason="Late",
            authorized_by="admin",
            applied_at=datetime.now(timezone.utc),
        )
        with pytest.raises(InvalidStateTransitionError):
            account.apply_discount(pr_id2, discount)

    def test_record_payment(self):
        account = make_account()
        account.pull_events()
        account, _ = add_pr(account)
        account.pull_events()
        payment_id = account.record_payment(
            amount=Money(amount=Decimal(500)),
            method=PaymentMethod.CASH,
            received_by="cashier",
        )
        assert payment_id is not None
        payment = account.payments[payment_id]
        assert payment.amount.amount == Decimal(500)
        assert payment.receipt_number.startswith("RCP-")

    def test_record_payment_non_cash_raises(self):
        account = make_account()
        account.pull_events()
        account, _ = add_pr(account)
        account.pull_events()
        with pytest.raises(InvalidPaymentAllocationError):
            account.record_payment(
                amount=Money(amount=Decimal(500)),
                method=PaymentMethod.CARD,
            )

    def test_record_payment_zero_amount_raises(self):
        account = make_account()
        account.pull_events()
        account, _ = add_pr(account)
        account.pull_events()
        with pytest.raises(InvalidPaymentAllocationError, match="Payment amount must be positive"):
            account.record_payment(amount=Money.zero())

    def test_allocate_payment(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        pr = account.payment_requests[pr_id]
        assert len(pr.allocations) == 1
        assert pr.allocations[0].amount.amount == Decimal(1000)

    def test_allocate_payment_exceeds_balance(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account, _ = add_pr(account, enrollment_id="e2")
        account, _ = add_pr(account, enrollment_id="e3")
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1500)))
        account.pull_events()
        with pytest.raises(InvalidPaymentAllocationError, match="exceeds PaymentRequest balance"):
            account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1500)))

    def test_allocate_payment_exceeds_payment_amount(self):
        account = make_account()
        account.pull_events()
        account, pr_id1 = add_pr(account, enrollment_id="e1")
        account, pr_id2 = add_pr(account, enrollment_id="e2")
        account.send_payment_request(pr_id1)
        account.send_payment_request(pr_id2)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(500)))
        account.allocate_payment(payment_id, pr_id1, Money(amount=Decimal(500)))
        with pytest.raises(InvalidPaymentAllocationError, match="exceeds Payment amount"):
            account.allocate_payment(payment_id, pr_id2, Money(amount=Decimal(1)))

    def test_allocate_payment_paid_transition(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        pr = account.payment_requests[pr_id]
        assert pr.status == PaymentRequestStatus.PAID

    def test_allocate_payment_cancelled_raises(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        payment_id = account.record_payment(Money(amount=Decimal(500)))
        account.cancel_payment_request(pr_id)
        with pytest.raises(InvalidStateTransitionError):
            account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(100)))

    def test_cancel_payment_request(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.cancel_payment_request(pr_id)
        pr = account.payment_requests[pr_id]
        assert pr.status == PaymentRequestStatus.CANCELLED

    def test_cancel_paid_payment_request(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.cancel_payment_request(pr_id)
        assert account.payment_requests[pr_id].status == PaymentRequestStatus.CANCELLED

    def test_mark_payment_request_overdue(self):
        past_due = datetime(2024, 1, 1, tzinfo=timezone.utc)
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account, due_date=past_due)
        account.send_payment_request(pr_id)
        account.pull_events()
        account.mark_payment_request_overdue(pr_id)
        pr = account.payment_requests[pr_id]
        assert pr.status == PaymentRequestStatus.OVERDUE

    def test_mark_payment_request_overdue_before_due_date(self):
        future_due = datetime(2099, 1, 1, tzinfo=timezone.utc)
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account, due_date=future_due)
        account.send_payment_request(pr_id)
        account.pull_events()
        with pytest.raises(InvalidStateTransitionError, match="Due date not passed"):
            account.mark_payment_request_overdue(pr_id)

    def test_mark_payment_request_overdue_zero_balance_raises(self):
        past_due = datetime(2024, 1, 1, tzinfo=timezone.utc)
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account, due_date=past_due)
        account.send_payment_request(pr_id)
        account.pull_events()
        discount = FinancialDiscount(
            id=str(uuid4()),
            type=DiscountType.FIXED,
            value=Money(amount=Decimal(1000)),
            reason="Full discount",
            authorized_by="admin",
            applied_at=datetime.now(timezone.utc),
        )
        account.apply_discount(pr_id, discount)
        with pytest.raises(OutstandingNegativeError):
            account.mark_payment_request_overdue(pr_id)

    def test_issue_refund(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        refund_id = account.issue_refund(
            pr_id,
            amount=Money(amount=Decimal(500)),
            refund_type=RefundType.CASH_RETURN,
            reason="Overpayment",
            authorized_by="admin",
        )
        assert refund_id is not None
        assert refund_id in account.refunds

    def test_issue_refund_not_paid(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        with pytest.raises(InvalidStateTransitionError):
            account.issue_refund(
                pr_id,
                amount=Money(amount=Decimal(100)),
                refund_type=RefundType.CASH_RETURN,
                reason="Test",
                authorized_by="admin",
            )

    def test_issue_refund_exceeds_paid(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        with pytest.raises(RefundLimitExceededError):
            account.issue_refund(
                pr_id,
                amount=Money(amount=Decimal(2000)),
                refund_type=RefundType.CASH_RETURN,
                reason="Too much",
                authorized_by="admin",
            )

    def test_issue_refund_requires_authorization(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        with pytest.raises(LedgerInvariantViolationError):
            account.issue_refund(
                pr_id,
                amount=Money(amount=Decimal(100)),
                refund_type=RefundType.CASH_RETURN,
                reason="No auth",
                authorized_by="",
            )

    def test_transfer_credit(self):
        account = make_account(id=str(uuid4()), student_id="s1")
        target = make_account(id=str(uuid4()), student_id="s2")
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        transfer_id = account.transfer_credit(
            target_billing_account_id=target.id,
            amount=Money(amount=Decimal(500)),
            authorized_by="admin",
        )
        assert transfer_id is not None
        assert transfer_id in account.credit_transfers

    def test_transfer_credit_insufficient_raises(self):
        account = make_account()
        account.pull_events()
        with pytest.raises(LedgerInvariantViolationError, match="Insufficient credit"):
            account.transfer_credit(
                target_billing_account_id=str(uuid4()),
                amount=Money(amount=Decimal(100)),
                authorized_by="admin",
            )

    def test_transfer_credit_requires_authorization(self):
        account = make_account()
        with pytest.raises(LedgerInvariantViolationError):
            account.transfer_credit(
                target_billing_account_id=str(uuid4()),
                amount=Money.zero(),
                authorized_by="",
            )

    def test_get_derived_balance_zero(self):
        account = make_account()
        balance = account.get_derived_balance()
        assert balance.amount == Decimal(0)
        assert isinstance(balance, Balance)

    def test_get_derived_balance_positive(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(500)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(500)))
        account.pull_events()
        balance = account.get_derived_balance()
        assert balance.amount == Decimal(500)
        assert balance.is_positive()

    def test_get_derived_balance_negative(self):
        account = make_account()
        account.pull_events()
        account.record_payment(Money(amount=Decimal(1000)))
        account.pull_events()
        balance = account.get_derived_balance()
        assert balance.amount == Decimal(-1000)
        assert balance.is_negative()

    def test_get_derived_balance_large(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account, pr_id2 = add_pr(account, enrollment_id="e2")
        account.pull_events()
        account, pr_id3 = add_pr(account, enrollment_id="e3")
        account.pull_events()
        account.send_payment_request(pr_id)
        account.send_payment_request(pr_id2)
        account.send_payment_request(pr_id3)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(500)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(500)))
        account.pull_events()
        balance = account.get_derived_balance()
        assert balance.amount == Decimal(2500)
        assert balance.is_positive()

    def test_get_derived_outstanding(self):
        past_due = datetime(2024, 1, 1, tzinfo=timezone.utc)
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account, due_date=past_due)
        account.send_payment_request(pr_id)
        account.pull_events()
        outstanding = account.get_derived_outstanding()
        assert outstanding.amount == Decimal(1000)

    def test_get_derived_credit(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        credit = account.get_derived_credit()
        assert credit.amount == Decimal(1000)

    def test_version_increment_on_mutations(self):
        account = make_account()
        v0 = account.version
        account.pull_events()
        account, _ = add_pr(account)
        assert account.version == v0 + 1

    def test_event_emission_for_create_payment_request(self):
        account = make_account()
        account.pull_events()
        period_start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        period_end = datetime(2025, 1, 31, tzinfo=timezone.utc)
        due_date = datetime(2025, 2, 15, tzinfo=timezone.utc)
        line_items = [make_pr_line_item()]
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            line_items=line_items,
        )
        events = account.pull_events()
        created_events = [e for e in events if isinstance(e, PaymentRequestCreated)]
        assert len(created_events) == 1
        event = created_events[0]
        assert event.payment_request_id == pr_id
        assert event.subtotal.amount == Decimal(1000)

    def test_event_emission_for_send_payment_request(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        events = account.pull_events()
        sent_events = [e for e in events if isinstance(e, PaymentRequestSent)]
        assert len(sent_events) == 1

    def test_event_emission_for_apply_discount(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        discount = FinancialDiscount(
            id=str(uuid4()),
            type=DiscountType.PERCENTAGE,
            value=10.0,
            reason="Promo",
            authorized_by="admin",
            applied_at=datetime.now(timezone.utc),
        )
        account.apply_discount(pr_id, discount)
        events = account.pull_events()
        discount_events = [e for e in events if isinstance(e, FinancialDiscountApplied)]
        assert len(discount_events) == 1

    def test_event_emission_for_record_payment(self):
        account = make_account()
        account.pull_events()
        account, _ = add_pr(account)
        account.pull_events()
        account.record_payment(Money(amount=Decimal(500)))
        events = account.pull_events()
        payment_events = [e for e in events if isinstance(e, PaymentRecorded)]
        assert len(payment_events) == 1
        receipt_events = [e for e in events if isinstance(e, ReceiptIssued)]
        assert len(receipt_events) == 1

    def test_event_emission_for_allocate_payment(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.pull_events()
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        events = account.pull_events()
        alloc_events = [e for e in events if isinstance(e, PaymentAllocationRecorded)]
        assert len(alloc_events) == 1
        paid_events = [e for e in events if isinstance(e, PaymentRequestPaid)]
        assert len(paid_events) == 1

    def test_event_emission_for_mark_overdue(self):
        past_due = datetime(2024, 1, 1, tzinfo=timezone.utc)
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account, due_date=past_due)
        account.send_payment_request(pr_id)
        account.pull_events()
        account.mark_payment_request_overdue(pr_id)
        events = account.pull_events()
        overdue_events = [e for e in events if isinstance(e, PaymentRequestOverdue)]
        assert len(overdue_events) == 1

    def test_event_emission_for_refund(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        account.issue_refund(
            pr_id,
            amount=Money(amount=Decimal(500)),
            refund_type=RefundType.CASH_RETURN,
            reason="Overpayment",
            authorized_by="admin",
        )
        events = account.pull_events()
        assert len([e for e in events if isinstance(e, RefundIssued)]) == 1
        assert len([e for e in events if isinstance(e, RefundProcessed)]) == 1

    def test_event_emission_for_refund_credit(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account, pr_id2 = add_pr(account, enrollment_id="e2")
        account, pr_id3 = add_pr(account, enrollment_id="e3")
        account, pr_id4 = add_pr(account, enrollment_id="e4")
        account.send_payment_request(pr_id)
        account.send_payment_request(pr_id2)
        account.send_payment_request(pr_id3)
        account.send_payment_request(pr_id4)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(3000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id2, Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id3, Money(amount=Decimal(1000)))
        account.pull_events()
        account.issue_refund(
            pr_id,
            amount=Money(amount=Decimal(500)),
            refund_type=RefundType.CREDIT,
            reason="Credit",
            authorized_by="admin",
        )
        events = account.pull_events()
        credit_events = [e for e in events if isinstance(e, CreditCreated)]
        assert len(credit_events) == 1

    def test_event_emission_for_transfer_credit(self):
        account = make_account()
        target = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.send_payment_request(pr_id)
        account.pull_events()
        payment_id = account.record_payment(Money(amount=Decimal(1000)))
        account.allocate_payment(payment_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        account.transfer_credit(target.id, Money(amount=Decimal(500)), authorized_by="admin")
        events = account.pull_events()
        transfer_events = [e for e in events if isinstance(e, CreditTransferred)]
        assert len(transfer_events) == 1

    def test_pull_events_clears_events(self):
        account = make_account()
        events1 = account.pull_events()
        assert len(events1) == 0
        events2 = account.pull_events()
        assert len(events2) == 0

    def test_multiple_operations_accumulate_events(self):
        account = make_account()
        account.pull_events()
        account, pr_id = add_pr(account)
        account.pull_events()
        account.send_payment_request(pr_id)
        events = account.pull_events()
        assert len(events) >= 1
        assert any(isinstance(e, PaymentRequestSent) for e in events)

    def test_version_initial(self):
        account = make_account()
        assert account.version == 1

    def test_version_increment_multiple_ops(self):
        account = make_account()
        account.pull_events()
        v0 = account.version
        account, pr_id = add_pr(account)
        assert account.version == v0 + 1
        account.send_payment_request(pr_id)
        assert account.version == v0 + 2

    def test_pull_events_does_not_affect_version(self):
        account = make_account()
        v0 = account.version
        account.pull_events()
        assert account.version == v0


class TestCashSession:
    def test_open(self):
        session = CashSession.open(cashier_id="c1")
        assert session.status == SessionStatus.OPEN
        assert session.cashier_id == "c1"
        assert session.opening_balance.amount == Decimal(0)

    def test_open_with_balance(self):
        session = CashSession.open(cashier_id="c1", opening_balance=Money(amount=Decimal(500)))
        assert session.opening_balance.amount == Decimal(500)

    def test_open_emits_event(self):
        session = CashSession.open(cashier_id="c1")
        events = session.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, CashSessionOpened)
        assert event.cashier_id == "c1"

    def test_record_movement_transitions_to_receiving(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(
            type=CashMovementType.PAYMENT_RECEIVED,
            amount=Money(amount=Decimal(100)),
            payment_id=payment_id,
            recorded_by="cashier",
        )
        assert session.status == SessionStatus.RECEIVING_PAYMENTS

    def test_record_movement_raises_when_closed(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        with pytest.raises(CashSessionClosedError):
            session.record_movement(
                type=CashMovementType.PAYMENT_RECEIVED,
                amount=Money(amount=Decimal(100)),
                payment_id=str(uuid4()),
            )

    def test_record_movement_requires_payment_id(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        with pytest.raises(ValueError, match="requires payment_id"):
            session.record_movement(
                type=CashMovementType.PAYMENT_RECEIVED,
                amount=Money(amount=Decimal(100)),
            )

    def test_close(self):
        session = CashSession.open(cashier_id="c1", opening_balance=Money(amount=Decimal(100)))
        session.pull_events()
        session.close(closing_balance=Money(amount=Decimal(100)))
        assert session.status == SessionStatus.CLOSED
        assert session.closing_balance is not None

    def test_close_emits_events(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(500)), payment_id=payment_id)
        session.pull_events()
        session.close(closing_balance=Money(amount=Decimal(500)))
        events = session.pull_events()
        close_events = [e for e in events if isinstance(e, CashSessionClosed)]
        assert len(close_events) == 1

    def test_close_with_variance_threshold_exceeded(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(500)), payment_id=payment_id)
        session.pull_events()
        session.close(closing_balance=Money(amount=Decimal(0)), variance_threshold=100.0)
        events = session.pull_events()
        variance_events = [e for e in events if isinstance(e, CashVarianceExceeded)]
        assert len(variance_events) == 1

    def test_close_with_variance_within_threshold(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(500)), payment_id=payment_id)
        session.pull_events()
        session.close(closing_balance=Money(amount=Decimal(490)), variance_threshold=100.0)
        events = session.pull_events()
        variance_events = [e for e in events if isinstance(e, CashVarianceExceeded)]
        assert len(variance_events) == 0

    def test_close_raises_if_already_closed(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        with pytest.raises(InvalidStateTransitionError):
            session.close(closing_balance=Money.zero())

    def test_audit(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        session.pull_events()
        session.audit(audited_by="auditor1")
        assert session.status == SessionStatus.AUDITED

    def test_audit_emits_event(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        session.pull_events()
        session.audit(audited_by="auditor1")
        events = session.pull_events()
        audit_events = [e for e in events if isinstance(e, CashSessionAudited)]
        assert len(audit_events) == 1
        assert audit_events[0].audited_by == "auditor1"

    def test_audit_raises_when_not_closed(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        with pytest.raises(InvalidStateTransitionError):
            session.audit(audited_by="auditor1")

    def test_reconcile(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        session.audit(audited_by="auditor1")
        session.pull_events()
        session.reconcile(reconciled_by="reconciler1")
        assert session.status == SessionStatus.RECONCILED

    def test_reconcile_emits_event(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        session.close(closing_balance=Money.zero())
        session.audit(audited_by="auditor1")
        session.pull_events()
        session.reconcile(reconciled_by="reconciler1")
        events = session.pull_events()
        reconcile_events = [e for e in events if isinstance(e, CashSessionReconciled)]
        assert len(reconcile_events) == 1

    def test_reconcile_raises_when_not_audited(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        with pytest.raises(InvalidStateTransitionError):
            session.reconcile(reconciled_by="reconciler1")

    def test_expected_balance(self):
        session = CashSession.open(cashier_id="c1", opening_balance=Money(amount=Decimal(200)))
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(300)), payment_id=payment_id)
        expected = session.expected_balance()
        assert expected.amount == Decimal(500)

    def test_expected_balance_with_disbursement(self):
        session = CashSession.open(cashier_id="c1", opening_balance=Money(amount=Decimal(500)))
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(300)), payment_id=payment_id)
        session.record_movement(CashMovementType.DISBURSEMENT, Money(amount=Decimal(100)), recorded_by="cashier")
        expected = session.expected_balance()
        assert expected.amount == Decimal(700)

    def test_calculate_variance(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(500)), payment_id=payment_id)
        session.close(closing_balance=Money(amount=Decimal(480)))
        variance = session.calculate_variance()
        assert variance.amount == Decimal(20)

    def test_calculate_variance_no_closing_balance(self):
        session = CashSession.open(cashier_id="c1")
        variance = session.calculate_variance()
        assert variance.amount == Decimal(0)

    def test_version_increment(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        v0 = session.version
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(100)), payment_id=payment_id)
        assert session.version == v0 + 1

    def test_event_emission_for_record_movement(self):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        payment_id = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(200)), payment_id=payment_id, recorded_by="cashier")
        events = session.pull_events()
        movement_events = [e for e in events if isinstance(e, CashMovementRecorded)]
        assert len(movement_events) == 1
        assert movement_events[0].type == "PAYMENT_RECEIVED"

    def test_full_lifecycle(self):
        session = CashSession.open(cashier_id="c1", opening_balance=Money(amount=Decimal(100)))
        session.pull_events()
        pid = str(uuid4())
        session.record_movement(CashMovementType.PAYMENT_RECEIVED, Money(amount=Decimal(500)), payment_id=pid)
        session.close(closing_balance=Money(amount=Decimal(600)))
        session.audit(audited_by="auditor1")
        session.reconcile(reconciled_by="reconciler1")
        assert session.status == SessionStatus.RECONCILED


class TestPolicies:
    def test_billing_policy_defaults(self):
        policy = BillingPolicy()
        assert policy.billing_period_days == 30
        assert policy.payment_due_days == 15

    def test_billing_policy_calculate_due_date(self):
        policy = BillingPolicy(payment_due_days=10)
        from_date = datetime(2025, 1, 1, tzinfo=timezone.utc)
        due = policy.calculate_due_date(from_date)
        assert due == datetime(2025, 1, 11, tzinfo=timezone.utc)

    def test_billing_policy_calculate_pro_rated(self):
        policy = BillingPolicy(billing_period_days=30)
        ratio = policy.calculate_pro_rated(100, 15)
        assert ratio == 0.5

    def test_discount_policy_defaults(self):
        policy = DiscountPolicy()
        assert policy.max_percentage_discount == 50.0
        assert "PERCENTAGE" in (policy.allowed_discount_types or [])

    def test_discount_policy_validates_percentage_within(self):
        policy = DiscountPolicy()
        assert policy.validate_discount(30.0, "PERCENTAGE") is True

    def test_discount_policy_validates_percentage_exceeds(self):
        policy = DiscountPolicy()
        assert policy.validate_discount(60.0, "PERCENTAGE") is False

    def test_discount_policy_validates_fixed_below_threshold(self):
        policy = DiscountPolicy()
        assert policy.validate_discount(1000.0, "FIXED") is True

    def test_discount_policy_validates_fixed_exceeds_threshold(self):
        policy = DiscountPolicy()
        result = policy.validate_discount(10000.0, "FIXED")
        assert result is policy.require_approval_above_threshold

    def test_discount_policy_invalid_type(self):
        policy = DiscountPolicy()
        assert policy.validate_discount(10.0, "UNKNOWN") is False

    def test_refund_policy_defaults(self):
        policy = RefundPolicy()
        assert policy.full_refund_period_days == 7
        assert policy.partial_refund_percentage == 50.0

    def test_refund_policy_full_refund(self):
        policy = RefundPolicy(full_refund_period_days=7)
        amount = policy.calculate_refund_amount(1000.0, 3)
        assert amount == 1000.0

    def test_refund_policy_partial_refund(self):
        policy = RefundPolicy(partial_refund_percentage=50.0)
        amount = policy.calculate_refund_amount(1000.0, 14)
        assert amount == 500.0

    def test_cash_session_policy_defaults(self):
        policy = CashSessionPolicy()
        assert policy.max_session_duration_hours == 12
        assert policy.variance_threshold == 500.0

    def test_cash_session_policy_variance_significant(self):
        policy = CashSessionPolicy(variance_threshold=100.0)
        assert policy.is_variance_significant(200.0) is True
        assert policy.is_variance_significant(50.0) is False

    def test_cash_session_policy_duration_exceeded(self):
        policy = CashSessionPolicy(max_session_duration_hours=1)
        old_time = datetime(2020, 1, 1)
        assert policy.is_duration_exceeded(old_time) is True

    def test_audit_policy_defaults(self):
        policy = AuditPolicy()
        assert policy.retain_transaction_days == 3650
        assert policy.require_refund_authorization is True
        assert policy.require_discount_authorization is True


class TestFinanceExceptions:
    def test_invalid_state_transition_error(self):
        err = InvalidStateTransitionError("BillingAccount", "ACTIVE", "CLOSED")
        assert "Cannot transition BillingAccount from ACTIVE to CLOSED" in str(err)
        assert err.entity == "BillingAccount"
        assert err.current == "ACTIVE"
        assert err.target == "CLOSED"

    def test_invalid_payment_allocation_error(self):
        err = InvalidPaymentAllocationError("Test detail")
        assert "Invalid payment allocation: Test detail" in str(err)

    def test_refund_limit_exceeded_error(self):
        err = RefundLimitExceededError(1000, 500)
        assert "Refund amount 1000 exceeds available 500" in str(err)
        assert err.requested == 1000
        assert err.available == 500

    def test_ledger_invariant_violation_error(self):
        err = LedgerInvariantViolationError("INV-FIN-007", "Discount too high")
        assert "INV-FIN-007" in str(err)
        assert err.invariant == "INV-FIN-007"

    def test_cash_session_closed_error(self):
        err = CashSessionClosedError("session-1")
        assert "Cash session session-1 is closed" in str(err)
        assert err.session_id == "session-1"

    def test_outstanding_negative_error(self):
        err = OutstandingNegativeError("Balance is -5")
        assert "Outstanding balance cannot be negative: Balance is -5" in str(err)
