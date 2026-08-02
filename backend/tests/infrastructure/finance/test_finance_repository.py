from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.value_objects.billing_account_status import (
    BillingAccountStatus,
)
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.ledger_entry_type import LedgerEntryType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod
from app.domains.finance.value_objects.payment_request_status import (
    PaymentRequestStatus,
)
from app.domains.finance.value_objects.refund_type import RefundType
from app.domains.finance.value_objects.session_status import SessionStatus
from app.domains.shared.exceptions import ConflictError


class TestSqlAlchemyBillingAccountRepository:
    def test_add_and_get_by_id(self, billing_repo):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        billing_repo.add(account)

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert loaded.id == account.id
        assert loaded.student_id == "s1"
        assert loaded.status == BillingAccountStatus.ACTIVE

    def test_get_by_id_returns_none(self, billing_repo):
        loaded = billing_repo.get_by_id("not-found")
        assert loaded is None

    def test_exists_by_id(self, billing_repo):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        billing_repo.add(account)

        assert billing_repo.exists_by_id(account.id) is True
        assert billing_repo.exists_by_id("not-found") is False

    def test_get_by_student(self, billing_repo):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        billing_repo.add(account)

        loaded = billing_repo.get_by_student("s1")
        assert loaded is not None
        assert loaded.id == account.id
        assert loaded.student_id == "s1"

    def test_get_by_student_returns_none(self, billing_repo):
        loaded = billing_repo.get_by_student("not-found")
        assert loaded is None

    def test_update_scalar_fields(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        loaded.deactivate()
        loaded.pull_events()
        billing_repo.update(loaded)
        session.flush()

        reloaded = billing_repo.get_by_id(account.id)
        assert reloaded is not None
        assert reloaded.status == BillingAccountStatus.INACTIVE
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        billing_repo.add(account)
        session.flush()

        a1 = billing_repo.get_by_id(account.id)
        a2 = billing_repo.get_by_id(account.id)
        a1.deactivate()
        a1.pull_events()
        billing_repo.update(a1)
        session.flush()

        with pytest.raises(ConflictError):
            a2.deactivate()
            a2.pull_events()
            billing_repo.update(a2)

    def test_persists_payment_requests(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert len(loaded.payment_requests) == 1
        assert loaded.payment_requests[pr_id].status == PaymentRequestStatus.DRAFT
        assert loaded.payment_requests[pr_id].enrollment_id == "e1"

    def test_persists_payments(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        account.record_payment(amount=Money(amount=Decimal(500)), method=PaymentMethod.CASH, received_by="cashier1")
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert len(loaded.payments) == 1
        payment = next(iter(loaded.payments.values()))
        assert payment.amount == Money(amount=Decimal(500))
        assert payment.method == PaymentMethod.CASH
        assert payment.received_by == "cashier1"

    def test_persists_refunds(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        account.send_payment_request(pr_id)
        account.pull_events()
        pay_id = account.record_payment(amount=Money(amount=Decimal(1000)), received_by="cashier1")
        account.pull_events()
        account.allocate_payment(pay_id, pr_id, Money(amount=Decimal(1000)))
        account.pull_events()
        account.issue_refund(pr_id, Money(amount=Decimal(500)), RefundType.CASH_RETURN, "Overpayment", "admin")
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert len(loaded.refunds) == 1
        refund = next(iter(loaded.refunds.values()))
        assert refund.amount == Money(amount=Decimal(500))
        assert refund.type == RefundType.CASH_RETURN
        assert refund.authorized_by == "admin"

    def test_persists_credit_transfers(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        account.record_payment(amount=Money(amount=Decimal(1000)), received_by="cashier1")
        account.pull_events()
        account.transfer_credit(target_billing_account_id="target1", amount=Money(amount=Decimal(500)), authorized_by="admin")
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert len(loaded.credit_transfers) == 1
        ct = next(iter(loaded.credit_transfers.values()))
        assert ct.amount == Money(amount=Decimal(500))
        assert ct.target_billing_account_id == "target1"
        assert ct.authorized_by == "admin"

    def test_persists_ledger_entries(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        account.record_payment(amount=Money(amount=Decimal(500)), received_by="cashier1")
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        assert len(loaded.ledger_entries) >= 2
        entry_types = [e.entry_type for e in loaded.ledger_entries]
        assert LedgerEntryType.DEBIT in entry_types
        assert LedgerEntryType.CREDIT in entry_types

    def test_update_with_children(self, billing_repo, session):
        account = BillingAccount(id=str(uuid4()), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime.now(timezone.utc),
            period_end=datetime.now(timezone.utc),
            due_date=datetime.now(timezone.utc),
            line_items=[PaymentRequestLineItem(id=str(uuid4()), fee_type=FeeType.TUITION, description="Tuition", amount=Money(amount=Decimal(1000)), quantity=1)],
        )
        account.pull_events()
        billing_repo.add(account)
        session.flush()

        loaded = billing_repo.get_by_id(account.id)
        assert loaded is not None
        loaded.send_payment_request(pr_id)
        loaded.pull_events()
        billing_repo.update(loaded)
        session.flush()

        reloaded = billing_repo.get_by_id(account.id)
        assert reloaded is not None
        assert reloaded.payment_requests[pr_id].status == PaymentRequestStatus.SENT

    def test_next_id_returns_string(self, billing_repo):
        next_id = billing_repo.next_id()
        assert isinstance(next_id, str)
        assert len(next_id) == 36


class TestSqlAlchemyCashSessionRepository:
    def test_add_and_get_by_id(self, cash_repo):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        cash_repo.add(session)

        loaded = cash_repo.get_by_id(session.id)
        assert loaded is not None
        assert loaded.id == session.id
        assert loaded.cashier_id == "c1"
        assert loaded.status == SessionStatus.OPEN

    def test_get_by_id_returns_none(self, cash_repo):
        loaded = cash_repo.get_by_id("not-found")
        assert loaded is None

    def test_exists_by_id(self, cash_repo):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        cash_repo.add(session)

        assert cash_repo.exists_by_id(session.id) is True
        assert cash_repo.exists_by_id("not-found") is False

    def test_get_active_by_cashier(self, cash_repo):
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        cash_repo.add(session)

        loaded = cash_repo.get_active_by_cashier("c1")
        assert loaded is not None
        assert loaded.id == session.id

    def test_get_active_by_cashier_returns_none_for_closed(self, cash_repo, session):
        cs = CashSession.open(cashier_id="c1")
        cs.pull_events()
        cash_repo.add(cs)
        session.flush()

        loaded = cash_repo.get_by_id(cs.id)
        assert loaded is not None
        loaded.close(closing_balance=Money(amount=Decimal(0)))
        loaded.pull_events()
        cash_repo.update(loaded)
        session.flush()

        result = cash_repo.get_active_by_cashier("c1")
        assert result is None

    def test_update(self, cash_repo, session):
        cs = CashSession.open(cashier_id="c1")
        cs.pull_events()
        cash_repo.add(cs)
        session.flush()

        loaded = cash_repo.get_by_id(cs.id)
        assert loaded is not None
        loaded.record_movement(type=CashMovementType.PAYMENT_RECEIVED, amount=Money(amount=Decimal(100)), payment_id=str(uuid4()))
        loaded.pull_events()
        cash_repo.update(loaded)
        session.flush()

        reloaded = cash_repo.get_by_id(cs.id)
        assert reloaded is not None
        assert reloaded.status == SessionStatus.RECEIVING_PAYMENTS
        assert reloaded.version == 2

    def test_optimistic_locking_conflict(self, cash_repo, session):
        cs = CashSession.open(cashier_id="c1")
        cs.pull_events()
        cash_repo.add(cs)
        session.flush()

        c1 = cash_repo.get_by_id(cs.id)
        c2 = cash_repo.get_by_id(cs.id)
        c1.record_movement(type=CashMovementType.PAYMENT_RECEIVED, amount=Money(amount=Decimal(100)), payment_id=str(uuid4()))
        c1.pull_events()
        cash_repo.update(c1)
        session.flush()

        with pytest.raises(ConflictError):
            c2.record_movement(type=CashMovementType.PAYMENT_RECEIVED, amount=Money(amount=Decimal(200)), payment_id=str(uuid4()))
            c2.pull_events()
            cash_repo.update(c2)

    def test_persists_movements(self, cash_repo, session):
        cs = CashSession.open(cashier_id="c1")
        cs.record_movement(type=CashMovementType.PAYMENT_RECEIVED, amount=Money(amount=Decimal(100)), payment_id=str(uuid4()), recorded_by="cashier1")
        cs.pull_events()
        cash_repo.add(cs)
        session.flush()

        loaded = cash_repo.get_by_id(cs.id)
        assert loaded is not None
        assert len(loaded.movements) == 1
        assert loaded.movements[0].type == CashMovementType.PAYMENT_RECEIVED
        assert loaded.movements[0].amount == Money(amount=Decimal(100))
        assert loaded.movements[0].recorded_by == "cashier1"

    def test_next_id_returns_string(self, cash_repo):
        next_id = cash_repo.next_id()
        assert isinstance(next_id, str)
        assert len(next_id) == 36
