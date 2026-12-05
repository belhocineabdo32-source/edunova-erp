"""ADR-049 / ADR-050 — billing account + allocation aggregate tests.

Papers the domain half of the S2+S3 acceptance tests
(FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05 §3):
the XOR is enforced by the factories (T-1), the account stores no
balance (T-2), closing is terminal and requires zero credit (T-9), and
a reversal is a new row that never edits the original (T-6).
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domains.finance.entities.billing_account import BillingAccount
from app.domains.finance.entities.payment import Payment
from app.domains.finance.entities.payment_allocation import PaymentAllocation
from app.domains.finance.events.billing_account_closed import (
    BillingAccountClosed,
)
from app.domains.finance.events.billing_account_opened import (
    BillingAccountOpened,
)
from app.domains.finance.events.billing_account_payment_recorded import (
    BillingAccountPaymentRecorded,
)
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.events.payment_allocated import PaymentAllocated
from app.domains.finance.events.payment_allocation_reversed import (
    PaymentAllocationReversed,
)
from app.domains.finance.exceptions import (
    InvalidFinanceResultError,
    InvalidFinanceStateError,
)
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.payment_method import PaymentMethod

TENANT = "school-1"


def _account(**kw) -> BillingAccount:
    base = {"tenant_id": TENANT, "label": "Family"}
    base.update(kw)
    return BillingAccount.create(**base)


def _allocation(**kw) -> PaymentAllocation:
    base = {
        "tenant_id": TENANT,
        "billing_account_id": "acc-1",
        "invoice_id": "inv-1",
        "amount": Decimal("100.00"),
        "actor_id": "user-1",
        "reason": "FIFO confirmed",
    }
    base.update(kw)
    return PaymentAllocation.create(**base)


class TestPaymentAnchorXor:
    def test_invoice_payment_carries_only_the_invoice_anchor(self) -> None:
        payment = Payment.create(
            tenant_id=TENANT,
            invoice_id="inv-1",
            enrollment_id="enr-1",
            amount=Decimal("100.00"),
            method=PaymentMethod.CASH,
        )
        assert payment.invoice_id == "inv-1"
        assert payment.billing_account_id is None
        events = payment.pull_events()
        assert [type(e) for e in events] == [PaymentRecorded]
        assert events[0].invoice_id == "inv-1"

    def test_account_payment_carries_only_the_account_anchor(self) -> None:
        payment = Payment.record_for_account(
            tenant_id=TENANT,
            billing_account_id="acc-1",
            amount=Decimal("100.00"),
            method=PaymentMethod.CASH,
        )
        assert payment.invoice_id is None
        assert payment.billing_account_id == "acc-1"
        events = payment.pull_events()
        assert [type(e) for e in events] == [BillingAccountPaymentRecorded]
        assert events[0].billing_account_id == "acc-1"

    def test_factories_refuse_a_missing_anchor(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            Payment.create(
                tenant_id=TENANT,
                invoice_id="",
                enrollment_id="enr-1",
                amount=Decimal("100.00"),
                method=PaymentMethod.CASH,
            )
        with pytest.raises(InvalidFinanceResultError):
            Payment.record_for_account(
                tenant_id=TENANT,
                billing_account_id="",
                amount=Decimal("100.00"),
                method=PaymentMethod.CASH,
            )

    def test_account_payment_requires_a_positive_amount(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            Payment.record_for_account(
                tenant_id=TENANT,
                billing_account_id="acc-1",
                amount=Decimal("0.00"),
                method=PaymentMethod.CASH,
            )


class TestBillingAccountLifecycle:
    def test_create_is_open_and_emits_opened(self) -> None:
        account = _account(currency="DZD")
        assert account.status is BillingAccountStatus.OPEN
        assert account.closed_at is None
        # No stored balance exists on the aggregate (D-4: derived).
        assert not hasattr(account, "derived_credit")
        events = account.pull_events()
        assert [type(e) for e in events] == [BillingAccountOpened]
        assert events[0].currency == "DZD"

    def test_label_and_currency_are_required(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _account(label="  ")
        with pytest.raises(InvalidFinanceResultError):
            _account(currency="")

    def test_close_refused_while_credit_remains(self) -> None:
        account = _account()
        with pytest.raises(InvalidFinanceStateError):
            account.close(derived_credit=Decimal("100.00"))
        assert account.status is BillingAccountStatus.OPEN

    def test_close_is_terminal(self) -> None:
        account = _account()
        account.close(derived_credit=Decimal("0"))
        assert account.status is BillingAccountStatus.CLOSED
        assert account.closed_at is not None
        assert [type(e) for e in account.pull_events()] == [
            BillingAccountOpened,
            BillingAccountClosed,
        ]
        with pytest.raises(InvalidFinanceStateError):
            account.close(derived_credit=Decimal("0"))


class TestPaymentAllocation:
    def test_create_requires_positive_amount_and_reason(self) -> None:
        with pytest.raises(InvalidFinanceResultError):
            _allocation(amount=Decimal("0.00"))
        with pytest.raises(InvalidFinanceResultError):
            _allocation(reason="  ")

    def test_create_emits_payment_allocated(self) -> None:
        allocation = _allocation()
        assert allocation.reversal_of_id is None
        events = allocation.pull_events()
        assert [type(e) for e in events] == [PaymentAllocated]
        assert events[0].amount == Decimal("100.00")

    def test_reversal_is_a_new_row_and_never_edits_the_original(self) -> None:
        original = _allocation()
        original.pull_events()
        reversal = PaymentAllocation.create_reversal(
            original, actor_id="user-2", reason="mistake"
        )
        assert reversal.id != original.id
        assert reversal.reversal_of_id == str(original.id)
        assert reversal.amount == original.amount
        assert original.reversal_of_id is None
        events = reversal.pull_events()
        assert [type(e) for e in events] == [PaymentAllocationReversed]
        assert events[0].allocation_id == str(original.id)
        assert events[0].reversal_id == str(reversal.id)

    def test_a_reversal_cannot_itself_be_reversed(self) -> None:
        original = _allocation()
        reversal = PaymentAllocation.create_reversal(
            original, actor_id="user-2", reason="mistake"
        )
        with pytest.raises(InvalidFinanceResultError):
            PaymentAllocation.create_reversal(
                reversal, actor_id="user-2", reason="again"
            )
