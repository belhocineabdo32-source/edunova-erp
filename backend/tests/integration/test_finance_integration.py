from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.application.finance.commands import (
    AllocatePaymentCommand,
    ApplyDiscountCommand,
    AuditCashSessionCommand,
    CloseCashSessionCommand,
    CreateBillingAccountCommand,
    CreatePaymentRequestCommand,
    IssueRefundCommand,
    MarkPaymentRequestOverdueCommand,
    OpenCashSessionCommand,
    ReconcileCashSessionCommand,
    RecordCashMovementCommand,
    RecordPaymentCommand,
    SendPaymentRequestCommand,
    TransferCreditCommand,
)
from app.application.finance.handlers import (
    AllocatePaymentHandler,
    ApplyDiscountHandler,
    AuditCashSessionHandler,
    CloseCashSessionHandler,
    CreateBillingAccountHandler,
    CreatePaymentRequestHandler,
    IssueRefundHandler,
    MarkPaymentRequestOverdueHandler,
    OpenCashSessionHandler,
    ReconcileCashSessionHandler,
    RecordCashMovementHandler,
    RecordPaymentHandler,
    SendPaymentRequestHandler,
    TransferCreditHandler,
)
from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.events.cash_variance_exceeded import CashVarianceExceeded
from app.domains.finance.events.credit_transferred import CreditTransferred
from app.domains.finance.events.financial_discount_applied import (
    FinancialDiscountApplied,
)
from app.domains.finance.events.payment_recorded import PaymentRecorded
from app.domains.finance.events.payment_request_created import PaymentRequestCreated
from app.domains.finance.events.payment_request_overdue import PaymentRequestOverdue
from app.domains.finance.events.payment_request_paid import PaymentRequestPaid
from app.domains.finance.events.payment_request_sent import PaymentRequestSent
from app.domains.finance.events.refund_issued import RefundIssued
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.session_status import SessionStatus


class InMemoryBillingAccountRepository(BillingAccountRepository):
    def __init__(self) -> None:
        self._store: dict[str, BillingAccount] = {}

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, account: BillingAccount) -> None:
        self._store[account.id] = account

    def get_by_id(self, account_id: str) -> BillingAccount | None:
        return self._store.get(account_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def get_by_student(self, student_id: str) -> BillingAccount | None:
        for a in self._store.values():
            if a.student_id == student_id:
                return a
        return None

    def get(self, object_id: str) -> BillingAccount | None:
        return self.get_by_id(object_id)

    def update(self, account: BillingAccount) -> None:
        self._store[account.id] = account

    def remove(self, account: BillingAccount) -> None:
        self._store.pop(account.id, None)

    def exists(self, **filters: object) -> bool:
        for a in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(a, col, None) != val:
                    match = False
                    break
            if match:
                return True
        return False


class InMemoryCashSessionRepository(CashSessionRepository):
    def __init__(self) -> None:
        self._store: dict[str, CashSession] = {}

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, session: CashSession) -> None:
        self._store[session.id] = session

    def get_by_id(self, session_id: str) -> CashSession | None:
        return self._store.get(session_id)

    def exists_by_id(self, id: str) -> bool:
        return id in self._store

    def get_active_by_cashier(self, cashier_id: str) -> CashSession | None:
        for s in self._store.values():
            if (
                s.cashier_id == cashier_id
                and s.status in ("OPEN", "RECEIVING_PAYMENTS")
            ):
                return s
        return None

    def get(self, object_id: str) -> CashSession | None:
        return self.get_by_id(object_id)

    def update(self, session: CashSession) -> None:
        self._store[session.id] = session

    def remove(self, session: CashSession) -> None:
        self._store.pop(session.id, None)

    def exists(self, **filters: object) -> bool:
        for s in self._store.values():
            match = True
            for col, val in filters.items():
                if getattr(s, col, None) != val:
                    match = False
                    break
            if match:
                return True
        return False


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.committed = False

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class FakeEventPublisher:
    def __init__(self) -> None:
        self.published_events: list = []

    def publish(self, event: object) -> None:
        self.published_events.append(event)

    def publish_many(self, events: list) -> None:
        self.published_events.extend(events)

    def subscribe(self, event_type: type, handler: object) -> None:
        pass


class TestEndToEndPaymentFlow:

    def test_full_payment_lifecycle(self):
        ba_repo = InMemoryBillingAccountRepository()
        cs_repo = InMemoryCashSessionRepository()

        # Step 1: Create BillingAccount
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreateBillingAccountHandler(ba_repo, uow, publisher).handle(
            CreateBillingAccountCommand(student_id="s1")
        )
        assert result.is_success
        account_dto = result.unwrap()
        account_id = account_dto.id
        assert account_dto.student_id == "s1"
        assert account_dto.status == "ACTIVE"
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account is not None
        assert account.version == 1

        # Step 2: Create PaymentRequest with TUITION line item of 1000 DZD
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreatePaymentRequestHandler(ba_repo, uow, publisher).handle(
            CreatePaymentRequestCommand(
                billing_account_id=account_id,
                enrollment_id="e1",
                group_id="g1",
                period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
                period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
                due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
                line_item_fee_types=["TUITION"],
                line_item_descriptions=["Tuition Fee"],
                line_item_amounts=[1000.0],
                line_item_quantities=[1],
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr_id = account_dto.payment_requests[0].id
        assert account_dto.payment_requests[0].status == "DRAFT"
        assert account_dto.payment_requests[0].subtotal == 1000.0
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account.version == 2
        assert any(isinstance(e, PaymentRequestCreated) for e in publisher.published_events)

        # Step 3: Send the payment request
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = SendPaymentRequestHandler(ba_repo, uow, publisher).handle(
            SendPaymentRequestCommand(
                billing_account_id=account_id, payment_request_id=pr_id
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "SENT"
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account.version == 3
        assert any(isinstance(e, PaymentRequestSent) for e in publisher.published_events)

        # Step 4: Create CashSession for cashier
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = OpenCashSessionHandler(cs_repo, uow, publisher).handle(
            OpenCashSessionCommand(cashier_id="c1", opening_balance=0.0)
        )
        assert result.is_success
        session_dto = result.unwrap()
        session_id = session_dto.id
        assert session_dto.status == "OPEN"
        assert session_dto.cashier_id == "c1"
        assert uow.committed

        # Step 5: Record a payment of 1000 DZD in the cash session
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordPaymentHandler(ba_repo, cs_repo, uow, publisher).handle(
            RecordPaymentCommand(
                billing_account_id=account_id,
                amount=1000.0,
                method="CASH",
                cash_session_id=session_id,
                received_by="cashier",
            )
        )
        assert result.is_success
        payment_result = result.unwrap()
        payment_id = payment_result.payment_id
        assert payment_result.billing_account_id == account_id
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account.version == 4
        assert any(isinstance(e, PaymentRecorded) for e in publisher.published_events)

        # Verify CashSession has the movement recorded
        session = cs_repo.get_by_id(session_id)
        assert session is not None
        assert len(session.movements) == 1
        assert session.movements[0].type == CashMovementType.PAYMENT_RECEIVED
        assert session.movements[0].amount.amount == Decimal(1000)

        # Verify CashSession's expected_balance matches
        assert session.expected_balance().amount == Decimal(1000)

        # Step 6: Allocate the full payment to the payment request
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = AllocatePaymentHandler(ba_repo, uow, publisher).handle(
            AllocatePaymentCommand(
                billing_account_id=account_id,
                payment_id=payment_id,
                payment_request_id=pr_id,
                amount=1000.0,
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "PAID"
        assert len(pr.allocations) == 1
        assert pr.allocations[0].amount == 1000.0
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account.version == 5
        assert any(isinstance(e, PaymentRequestPaid) for e in publisher.published_events)

        # Step 7: Close the CashSession
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CloseCashSessionHandler(cs_repo, uow, publisher).handle(
            CloseCashSessionCommand(
                cash_session_id=session_id, closing_balance=1000.0
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert session_dto.status == "CLOSED"
        assert session_dto.closing_balance == 1000.0
        assert uow.committed

        # Step 8: Issue a refund of 200 DZD
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = IssueRefundHandler(ba_repo, uow, publisher).handle(
            IssueRefundCommand(
                billing_account_id=account_id,
                payment_request_id=pr_id,
                amount=200.0,
                refund_type="CASH_RETURN",
                reason="Partial refund",
                authorized_by="admin",
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        assert len(account_dto.refunds) == 1
        assert account_dto.refunds[0].amount == 200.0
        assert account_dto.refunds[0].type == "CASH_RETURN"
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "REFUNDED"
        assert uow.committed
        account = ba_repo.get_by_id(account_id)
        assert account.version == 6
        assert any(isinstance(e, RefundIssued) for e in publisher.published_events)

    def test_payment_with_discount(self):
        ba_repo = InMemoryBillingAccountRepository()
        cs_repo = InMemoryCashSessionRepository()

        # Create BillingAccount
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreateBillingAccountHandler(ba_repo, uow, publisher).handle(
            CreateBillingAccountCommand(student_id="s2")
        )
        assert result.is_success
        account_id = result.unwrap().id

        # Create PR for 1000
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreatePaymentRequestHandler(ba_repo, uow, publisher).handle(
            CreatePaymentRequestCommand(
                billing_account_id=account_id,
                enrollment_id="e2",
                group_id="g2",
                period_start=datetime(2026, 3, 1, tzinfo=timezone.utc),
                period_end=datetime(2026, 3, 31, tzinfo=timezone.utc),
                due_date=datetime(2026, 4, 15, tzinfo=timezone.utc),
                line_item_fee_types=["TUITION"],
                line_item_descriptions=["Tuition Fee"],
                line_item_amounts=[1000.0],
                line_item_quantities=[1],
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr_id = account_dto.payment_requests[0].id

        # Send PR
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = SendPaymentRequestHandler(ba_repo, uow, publisher).handle(
            SendPaymentRequestCommand(
                billing_account_id=account_id, payment_request_id=pr_id
            )
        )
        assert result.is_success

        # Apply a 10% PERCENTAGE discount
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = ApplyDiscountHandler(ba_repo, uow, publisher).handle(
            ApplyDiscountCommand(
                billing_account_id=account_id,
                payment_request_id=pr_id,
                discount_type="PERCENTAGE",
                discount_value=10.0,
                reason="Loyalty discount",
                authorized_by="admin",
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert len(pr.discounts) == 1
        # 10% of 1000 = 100
        assert pr.discount_total == 100.0
        assert uow.committed
        assert any(
            isinstance(e, FinancialDiscountApplied) for e in publisher.published_events
        )

        # Record payment of 900
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordPaymentHandler(ba_repo, cs_repo, uow, publisher).handle(
            RecordPaymentCommand(
                billing_account_id=account_id,
                amount=900.0,
                method="CASH",
                received_by="cashier",
            )
        )
        assert result.is_success
        payment_id = result.unwrap().payment_id

        # Allocate full 900 to PR
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = AllocatePaymentHandler(ba_repo, uow, publisher).handle(
            AllocatePaymentCommand(
                billing_account_id=account_id,
                payment_id=payment_id,
                payment_request_id=pr_id,
                amount=900.0,
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "PAID"
        assert any(
            isinstance(e, PaymentRequestPaid) for e in publisher.published_events
        )

    def test_credit_transfer_flow(self):
        ba_repo = InMemoryBillingAccountRepository()
        cs_repo = InMemoryCashSessionRepository()

        # Create source billing account
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreateBillingAccountHandler(ba_repo, uow, publisher).handle(
            CreateBillingAccountCommand(student_id="src")
        )
        assert result.is_success
        source_id = result.unwrap().id

        # Create target billing account
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreateBillingAccountHandler(ba_repo, uow, publisher).handle(
            CreateBillingAccountCommand(student_id="tgt")
        )
        assert result.is_success
        target_id = result.unwrap().id

        # Create PR on source account
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreatePaymentRequestHandler(ba_repo, uow, publisher).handle(
            CreatePaymentRequestCommand(
                billing_account_id=source_id,
                enrollment_id="e3",
                group_id="g3",
                period_start=datetime(2026, 5, 1, tzinfo=timezone.utc),
                period_end=datetime(2026, 5, 31, tzinfo=timezone.utc),
                due_date=datetime(2026, 6, 15, tzinfo=timezone.utc),
                line_item_fee_types=["TUITION"],
                line_item_descriptions=["Tuition Fee"],
                line_item_amounts=[2000.0],
                line_item_quantities=[1],
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr_id = account_dto.payment_requests[0].id

        # Send PR, record payment of 1000, allocate fully
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = SendPaymentRequestHandler(ba_repo, uow, publisher).handle(
            SendPaymentRequestCommand(
                billing_account_id=source_id, payment_request_id=pr_id
            )
        )
        assert result.is_success

        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordPaymentHandler(ba_repo, cs_repo, uow, publisher).handle(
            RecordPaymentCommand(
                billing_account_id=source_id,
                amount=1000.0,
                method="CASH",
                received_by="cashier",
            )
        )
        assert result.is_success
        payment_id = result.unwrap().payment_id

        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = AllocatePaymentHandler(ba_repo, uow, publisher).handle(
            AllocatePaymentCommand(
                billing_account_id=source_id,
                payment_id=payment_id,
                payment_request_id=pr_id,
                amount=1000.0,
            )
        )
        assert result.is_success

        # Verify credit exists on source
        source = ba_repo.get_by_id(source_id)
        assert source is not None
        assert source.get_derived_credit().amount == Decimal(1000)

        # Transfer credit from source to target
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = TransferCreditHandler(ba_repo, uow, publisher).handle(
            TransferCreditCommand(
                billing_account_id=source_id,
                target_billing_account_id=target_id,
                amount=400.0,
                authorized_by="admin",
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        assert len(account_dto.credit_transfers) == 1
        assert account_dto.credit_transfers[0].amount == 400.0
        assert account_dto.credit_transfers[0].target_billing_account_id == target_id
        assert uow.committed
        assert any(
            isinstance(e, CreditTransferred) for e in publisher.published_events
        )

        # Verify derived credit decreased by transfer amount
        source = ba_repo.get_by_id(source_id)
        assert source is not None
        assert source.get_derived_credit().amount == Decimal(600)
        assert len(source.credit_transfers) == 1

    def test_cash_session_lifecycle_with_variance(self):
        cs_repo = InMemoryCashSessionRepository()

        # Open session with 500 opening balance
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = OpenCashSessionHandler(cs_repo, uow, publisher).handle(
            OpenCashSessionCommand(cashier_id="c2", opening_balance=500.0)
        )
        assert result.is_success
        session_dto = result.unwrap()
        session_id = session_dto.id
        assert session_dto.opening_balance == 500.0
        assert session_dto.status == "OPEN"
        assert uow.committed

        # Record payment of 1000
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordCashMovementHandler(cs_repo, uow, publisher).handle(
            RecordCashMovementCommand(
                cash_session_id=session_id,
                movement_type="PAYMENT_RECEIVED",
                amount=1000.0,
                payment_id=str(uuid4()),
                recorded_by="cashier",
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert len(session_dto.movements) == 1
        assert uow.committed

        # Record disbursement of 200
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordCashMovementHandler(cs_repo, uow, publisher).handle(
            RecordCashMovementCommand(
                cash_session_id=session_id,
                movement_type="DISBURSEMENT",
                amount=200.0,
                recorded_by="cashier",
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert len(session_dto.movements) == 2

        # Close with closing_balance = 1200
        # Expected = 500 + 1000 - 200 = 1300
        # Variance = 1300 - 1200 = 100
        # Threshold = 50 => variance exceeds, CashVarianceExceeded event fires
        policy = CashSessionPolicy(variance_threshold=50.0)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CloseCashSessionHandler(
            cs_repo, uow, publisher, cash_session_policy=policy
        ).handle(
            CloseCashSessionCommand(
                cash_session_id=session_id, closing_balance=1200.0
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert session_dto.status == "CLOSED"
        assert session_dto.closing_balance == 1200.0
        assert session_dto.variance == 100.0
        assert uow.committed
        assert any(
            isinstance(e, CashVarianceExceeded) for e in publisher.published_events
        )

        # Audit the session
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = AuditCashSessionHandler(cs_repo, uow, publisher).handle(
            AuditCashSessionCommand(
                cash_session_id=session_id, audited_by="auditor1"
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert session_dto.status == "AUDITED"
        assert uow.committed

        # Reconcile the session
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = ReconcileCashSessionHandler(cs_repo, uow, publisher).handle(
            ReconcileCashSessionCommand(
                cash_session_id=session_id, reconciled_by="reconciler1"
            )
        )
        assert result.is_success
        session_dto = result.unwrap()
        assert session_dto.status == "RECONCILED"
        assert uow.committed

        # Verify full lifecycle on the aggregate
        session = cs_repo.get_by_id(session_id)
        assert session is not None
        assert session.status == SessionStatus.RECONCILED
        assert session.calculate_variance().amount == Decimal(100)

    def test_overdue_and_cancellation(self):
        ba_repo = InMemoryBillingAccountRepository()
        cs_repo = InMemoryCashSessionRepository()

        # Create account
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreateBillingAccountHandler(ba_repo, uow, publisher).handle(
            CreateBillingAccountCommand(student_id="s5")
        )
        assert result.is_success
        account_id = result.unwrap().id

        # Create PR with past due_date
        past_due = datetime(2024, 1, 15, tzinfo=timezone.utc)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = CreatePaymentRequestHandler(ba_repo, uow, publisher).handle(
            CreatePaymentRequestCommand(
                billing_account_id=account_id,
                enrollment_id="e5",
                group_id="g5",
                period_start=datetime(2024, 1, 1, tzinfo=timezone.utc),
                period_end=datetime(2024, 1, 31, tzinfo=timezone.utc),
                due_date=past_due,
                line_item_fee_types=["TUITION"],
                line_item_descriptions=["Tuition Fee"],
                line_item_amounts=[1000.0],
                line_item_quantities=[1],
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr_id = account_dto.payment_requests[0].id

        # Send the PR
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = SendPaymentRequestHandler(ba_repo, uow, publisher).handle(
            SendPaymentRequestCommand(
                billing_account_id=account_id, payment_request_id=pr_id
            )
        )
        assert result.is_success

        # Mark as overdue
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = MarkPaymentRequestOverdueHandler(ba_repo, uow, publisher).handle(
            MarkPaymentRequestOverdueCommand(
                billing_account_id=account_id, payment_request_id=pr_id
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "OVERDUE"
        assert uow.committed
        assert any(
            isinstance(e, PaymentRequestOverdue) for e in publisher.published_events
        )

        # Record payment and allocate to make it PAID (OVERDUE -> PAID is valid)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = RecordPaymentHandler(ba_repo, cs_repo, uow, publisher).handle(
            RecordPaymentCommand(
                billing_account_id=account_id,
                amount=1000.0,
                method="CASH",
                received_by="cashier",
            )
        )
        assert result.is_success
        payment_id = result.unwrap().payment_id

        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        result = AllocatePaymentHandler(ba_repo, uow, publisher).handle(
            AllocatePaymentCommand(
                billing_account_id=account_id,
                payment_id=payment_id,
                payment_request_id=pr_id,
                amount=1000.0,
            )
        )
        assert result.is_success
        account_dto = result.unwrap()
        pr = next(p for p in account_dto.payment_requests if p.id == pr_id)
        assert pr.status == "PAID"
