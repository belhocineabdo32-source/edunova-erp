from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.application.finance.commands import (
    AllocatePaymentCommand,
    ApplyDiscountCommand,
    AuditCashSessionCommand,
    CancelPaymentRequestCommand,
    CloseBillingAccountCommand,
    CloseCashSessionCommand,
    CreateBillingAccountCommand,
    CreatePaymentRequestCommand,
    DeactivateBillingAccountCommand,
    IssueRefundCommand,
    MarkPaymentRequestOverdueCommand,
    OpenCashSessionCommand,
    ReactivateBillingAccountCommand,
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
    CancelPaymentRequestHandler,
    CloseBillingAccountHandler,
    CloseCashSessionHandler,
    CreateBillingAccountHandler,
    CreatePaymentRequestHandler,
    DeactivateBillingAccountHandler,
    GetActiveCashSessionByCashierHandler,
    GetBillingAccountByIdHandler,
    GetBillingAccountByStudentHandler,
    GetCashSessionByIdHandler,
    GetPaymentRequestHandler,
    IssueRefundHandler,
    MarkPaymentRequestOverdueHandler,
    OpenCashSessionHandler,
    ReactivateBillingAccountHandler,
    ReconcileCashSessionHandler,
    RecordCashMovementHandler,
    RecordPaymentHandler,
    SendPaymentRequestHandler,
    TransferCreditHandler,
)
from app.application.finance.queries import (
    GetActiveCashSessionByCashierQuery,
    GetBillingAccountByIdQuery,
    GetBillingAccountByStudentQuery,
    GetCashSessionByIdQuery,
    GetPaymentRequestQuery,
)
from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
from app.domains.finance.policies.cash_session_policy import CashSessionPolicy
from app.domains.finance.repositories.billing_account_repository import (
    BillingAccountRepository,
)
from app.domains.finance.repositories.cash_session_repository import (
    CashSessionRepository,
)
from app.domains.finance.value_objects.cash_movement_type import CashMovementType
from app.domains.finance.value_objects.fee_type import FeeType
from app.domains.finance.value_objects.money import Money
from app.domains.finance.value_objects.payment_method import PaymentMethod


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
            if s.cashier_id == cashier_id and s.status in ("OPEN", "RECEIVING_PAYMENTS"):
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


class TestCreateBillingAccountHandler:
    def test_creates(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(CreateBillingAccountCommand(student_id="s1"))

        assert result.is_success
        dto = result.unwrap()
        assert dto.student_id == "s1"
        assert dto.status == "ACTIVE"
        assert uow.committed

    def test_creates_with_contact(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            CreateBillingAccountCommand(student_id="s1", billing_contact_id="bc1")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.student_id == "s1"
        assert dto.status == "ACTIVE"


class TestCreatePaymentRequestHandler:
    def test_creates(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        repo.add(account)
        account.pull_events()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreatePaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            CreatePaymentRequestCommand(
                billing_account_id=account.id,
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
        dto = result.unwrap()
        assert len(dto.payment_requests) == 1
        assert dto.payment_requests[0].status == "DRAFT"
        assert uow.committed

    def test_account_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CreatePaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            CreatePaymentRequestCommand(
                billing_account_id="not-found",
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

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestSendPaymentRequestHandler:
    def test_sends(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = SendPaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            SendPaymentRequestCommand(
                billing_account_id=account.id, payment_request_id=pr_id
            )
        )

        assert result.is_success
        dto = result.unwrap()
        pr = next(p for p in dto.payment_requests if p.id == pr_id)
        assert pr.status == "SENT"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = SendPaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            SendPaymentRequestCommand(
                billing_account_id="not-found", payment_request_id="pr1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestRecordPaymentHandler:
    def test_records_payment(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(repo, InMemoryCashSessionRepository(), uow, publisher)

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="cashier",
            )
        )

        assert result.is_success
        payment_result = result.unwrap()
        assert payment_result.payment_id is not None
        assert payment_result.billing_account_id == account.id
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(repo, InMemoryCashSessionRepository(), uow, publisher)

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id="not-found",
                amount=500.0,
                method="CASH",
                received_by="cashier",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_records_cash_movement(self):
        ba_repo = InMemoryBillingAccountRepository()
        cs_repo = InMemoryCashSessionRepository()
        account = BillingAccount(id=ba_repo.next_id(), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=ba_repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        ba_repo.add(account)
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        cs_repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(ba_repo, cs_repo, uow, publisher)

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                cash_session_id=session.id,
                received_by="cashier",
            )
        )

        assert result.is_success
        payment_result = result.unwrap()
        assert payment_result.payment_id is not None
        assert len(publisher.published_events) > 0
        assert uow.committed

        updated_session = cs_repo.get_by_id(session.id)
        assert updated_session is not None
        assert len(updated_session.movements) == 1


class TestAllocatePaymentHandler:
    def test_allocates(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        payment_id = account.record_payment(
            amount=Money(amount=Decimal(500)),
            method=PaymentMethod.CASH,
            received_by="cashier",
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AllocatePaymentHandler(repo, uow, publisher)

        result = handler.handle(
            AllocatePaymentCommand(
                billing_account_id=account.id,
                payment_id=payment_id,
                payment_request_id=pr_id,
                amount=500.0,
            )
        )

        assert result.is_success
        dto = result.unwrap()
        pr = next(p for p in dto.payment_requests if p.id == pr_id)
        assert len(pr.allocations) == 1
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AllocatePaymentHandler(repo, uow, publisher)

        result = handler.handle(
            AllocatePaymentCommand(
                billing_account_id="not-found",
                payment_id="p1",
                payment_request_id="pr1",
                amount=500.0,
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestApplyDiscountHandler:
    def test_applies_discount(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ApplyDiscountHandler(repo, uow, publisher)

        result = handler.handle(
            ApplyDiscountCommand(
                billing_account_id=account.id,
                payment_request_id=pr_id,
                discount_type="PERCENTAGE",
                discount_value=10.0,
                reason="Loyalty discount",
                authorized_by="admin",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        pr = next(p for p in dto.payment_requests if p.id == pr_id)
        assert len(pr.discounts) == 1
        assert pr.discount_total > 0
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ApplyDiscountHandler(repo, uow, publisher)

        result = handler.handle(
            ApplyDiscountCommand(
                billing_account_id="not-found",
                payment_request_id="pr1",
                discount_type="PERCENTAGE",
                discount_value=10.0,
                reason="Loyalty discount",
                authorized_by="admin",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestIssueRefundHandler:
    def test_issues_refund(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        payment_id = account.record_payment(
            amount=Money(amount=Decimal(1000)),
            method=PaymentMethod.CASH,
            received_by="cashier",
        )
        account.allocate_payment(
            payment_id=payment_id,
            payment_request_id=pr_id,
            amount=Money(amount=Decimal(1000)),
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = IssueRefundHandler(repo, uow, publisher)

        result = handler.handle(
            IssueRefundCommand(
                billing_account_id=account.id,
                payment_request_id=pr_id,
                amount=500.0,
                refund_type="CASH_RETURN",
                reason="Overpayment refund",
                authorized_by="admin",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert len(dto.refunds) == 1
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = IssueRefundHandler(repo, uow, publisher)

        result = handler.handle(
            IssueRefundCommand(
                billing_account_id="not-found",
                payment_request_id="pr1",
                amount=500.0,
                refund_type="CASH_RETURN",
                reason="Overpayment refund",
                authorized_by="admin",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestTransferCreditHandler:
    def test_transfers_credit(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(2000)),
                    quantity=1,
                )
            ],
        )
        account.record_payment(
            amount=Money(amount=Decimal(1000)),
            method=PaymentMethod.CASH,
            received_by="cashier",
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferCreditHandler(repo, uow, publisher)

        result = handler.handle(
            TransferCreditCommand(
                billing_account_id=account.id,
                target_billing_account_id="target-account",
                amount=200.0,
                authorized_by="admin",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert len(dto.credit_transfers) == 1
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferCreditHandler(repo, uow, publisher)

        result = handler.handle(
            TransferCreditCommand(
                billing_account_id="not-found",
                target_billing_account_id="target-account",
                amount=200.0,
                authorized_by="admin",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestMarkPaymentRequestOverdueHandler:
    def test_marks_overdue(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2025, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2025, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2025, 1, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.send_payment_request(pr_id)
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = MarkPaymentRequestOverdueHandler(repo, uow, publisher)

        result = handler.handle(
            MarkPaymentRequestOverdueCommand(
                billing_account_id=account.id, payment_request_id=pr_id
            )
        )

        assert result.is_success
        dto = result.unwrap()
        pr = next(p for p in dto.payment_requests if p.id == pr_id)
        assert pr.status == "OVERDUE"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = MarkPaymentRequestOverdueHandler(repo, uow, publisher)

        result = handler.handle(
            MarkPaymentRequestOverdueCommand(
                billing_account_id="not-found", payment_request_id="pr1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCancelPaymentRequestHandler:
    def test_cancels(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelPaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            CancelPaymentRequestCommand(
                billing_account_id=account.id, payment_request_id=pr_id
            )
        )

        assert result.is_success
        dto = result.unwrap()
        pr = next(p for p in dto.payment_requests if p.id == pr_id)
        assert pr.status == "CANCELLED"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CancelPaymentRequestHandler(repo, uow, publisher)

        result = handler.handle(
            CancelPaymentRequestCommand(
                billing_account_id="not-found", payment_request_id="pr1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestDeactivateBillingAccountHandler:
    def test_deactivates(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = DeactivateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            DeactivateBillingAccountCommand(billing_account_id=account.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "INACTIVE"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = DeactivateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            DeactivateBillingAccountCommand(billing_account_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestReactivateBillingAccountHandler:
    def test_reactivates(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.deactivate()
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReactivateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            ReactivateBillingAccountCommand(billing_account_id=account.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "ACTIVE"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReactivateBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            ReactivateBillingAccountCommand(billing_account_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCloseBillingAccountHandler:
    def test_closes(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.deactivate()
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CloseBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            CloseBillingAccountCommand(billing_account_id=account.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CLOSED"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryBillingAccountRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CloseBillingAccountHandler(repo, uow, publisher)

        result = handler.handle(
            CloseBillingAccountCommand(billing_account_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestOpenCashSessionHandler:
    def test_opens(self):
        repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = OpenCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            OpenCashSessionCommand(cashier_id="c1", opening_balance=100.0)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.cashier_id == "c1"
        assert dto.status == "OPEN"
        assert dto.opening_balance == 100.0
        assert uow.committed

    def test_prevents_duplicate_active(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = OpenCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            OpenCashSessionCommand(cashier_id="c1", opening_balance=200.0)
        )

        assert result.is_failure
        assert result.error_or_none().code == "ACTIVE_SESSION_EXISTS"


class TestRecordCashMovementHandler:
    def test_records(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordCashMovementHandler(repo, uow, publisher)

        result = handler.handle(
            RecordCashMovementCommand(
                cash_session_id=session.id,
                movement_type="PAYMENT_RECEIVED",
                amount=500.0,
                payment_id="p1",
                recorded_by="cashier",
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert len(dto.movements) == 1
        assert dto.movements[0].type == "PAYMENT_RECEIVED"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordCashMovementHandler(repo, uow, publisher)

        result = handler.handle(
            RecordCashMovementCommand(
                cash_session_id="not-found",
                movement_type="PAYMENT_RECEIVED",
                amount=500.0,
                payment_id="p1",
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestCloseCashSessionHandler:
    def test_closes(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.record_movement(
            type=CashMovementType.PAYMENT_RECEIVED,
            amount=Money(amount=Decimal(500)),
            payment_id="p1",
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CloseCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            CloseCashSessionCommand(cash_session_id=session.id, closing_balance=500.0)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CLOSED"
        assert dto.closing_balance == 500.0
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CloseCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            CloseCashSessionCommand(cash_session_id="not-found", closing_balance=500.0)
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"

    def test_closes_with_variance(self):
        policy = CashSessionPolicy(variance_threshold=0.01)
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.record_movement(
            type=CashMovementType.PAYMENT_RECEIVED,
            amount=Money(amount=Decimal(500)),
            payment_id="p1",
        )
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = CloseCashSessionHandler(repo, uow, publisher, cash_session_policy=policy)

        result = handler.handle(
            CloseCashSessionCommand(cash_session_id=session.id, closing_balance=400.0)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "CLOSED"
        assert dto.variance != 0.0
        assert any(
            type(e).__name__ == "CashVarianceExceeded"
            for e in publisher.published_events
        )


class TestAuditCashSessionHandler:
    def test_audits(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.record_movement(
            type=CashMovementType.PAYMENT_RECEIVED,
            amount=Money(amount=Decimal(500)),
            payment_id="p1",
        )
        session.close(closing_balance=Money(amount=Decimal(500)))
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AuditCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            AuditCashSessionCommand(cash_session_id=session.id, audited_by="auditor1")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "AUDITED"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = AuditCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            AuditCashSessionCommand(cash_session_id="not-found", audited_by="auditor1")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestReconcileCashSessionHandler:
    def test_reconciles(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.record_movement(
            type=CashMovementType.PAYMENT_RECEIVED,
            amount=Money(amount=Decimal(500)),
            payment_id="p1",
        )
        session.close(closing_balance=Money(amount=Decimal(500)))
        session.audit(audited_by="auditor1")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReconcileCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            ReconcileCashSessionCommand(
                cash_session_id=session.id, reconciled_by="reconciler1"
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.status == "RECONCILED"
        assert uow.committed

    def test_not_found(self):
        repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ReconcileCashSessionHandler(repo, uow, publisher)

        result = handler.handle(
            ReconcileCashSessionCommand(
                cash_session_id="not-found", reconciled_by="reconciler1"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetBillingAccountByIdHandler:
    def test_returns_account(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.pull_events()
        repo.add(account)
        handler = GetBillingAccountByIdHandler(repo)

        result = handler.handle(
            GetBillingAccountByIdQuery(billing_account_id=account.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == account.id
        assert dto.student_id == "s1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryBillingAccountRepository()
        handler = GetBillingAccountByIdHandler(repo)

        result = handler.handle(
            GetBillingAccountByIdQuery(billing_account_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetBillingAccountByStudentHandler:
    def test_returns_account(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.pull_events()
        repo.add(account)
        handler = GetBillingAccountByStudentHandler(repo)

        result = handler.handle(
            GetBillingAccountByStudentQuery(student_id="s1")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.student_id == "s1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryBillingAccountRepository()
        handler = GetBillingAccountByStudentHandler(repo)

        result = handler.handle(
            GetBillingAccountByStudentQuery(student_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetCashSessionByIdHandler:
    def test_returns_session(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        repo.add(session)
        handler = GetCashSessionByIdHandler(repo)

        result = handler.handle(
            GetCashSessionByIdQuery(cash_session_id=session.id)
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == session.id
        assert dto.cashier_id == "c1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryCashSessionRepository()
        handler = GetCashSessionByIdHandler(repo)

        result = handler.handle(
            GetCashSessionByIdQuery(cash_session_id="not-found")
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"


class TestGetActiveCashSessionByCashierHandler:
    def test_returns_session(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        repo.add(session)
        handler = GetActiveCashSessionByCashierHandler(repo)

        result = handler.handle(
            GetActiveCashSessionByCashierQuery(cashier_id="c1")
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto is not None
        assert dto.cashier_id == "c1"

    def test_returns_none_when_not_found(self):
        repo = InMemoryCashSessionRepository()
        handler = GetActiveCashSessionByCashierHandler(repo)

        result = handler.handle(
            GetActiveCashSessionByCashierQuery(cashier_id="not-found")
        )

        assert result.is_success
        assert result._value is None


class TestGetPaymentRequestHandler:
    def test_returns_payment_request(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        pr_id = account.create_payment_request(
            enrollment_id="e1",
            group_id="g1",
            period_start=datetime(2026, 1, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 1, 31, tzinfo=timezone.utc),
            due_date=datetime(2026, 2, 15, tzinfo=timezone.utc),
            line_items=[
                PaymentRequestLineItem(
                    id=repo.next_id(),
                    fee_type=FeeType("TUITION"),
                    description="Tuition Fee",
                    amount=Money(amount=Decimal(1000)),
                    quantity=1,
                )
            ],
        )
        account.pull_events()
        repo.add(account)
        handler = GetPaymentRequestHandler(repo)

        result = handler.handle(
            GetPaymentRequestQuery(
                billing_account_id=account.id, payment_request_id=pr_id
            )
        )

        assert result.is_success
        dto = result.unwrap()
        assert dto.id == pr_id
        assert dto.enrollment_id == "e1"

    def test_returns_failure_when_not_found(self):
        repo = InMemoryBillingAccountRepository()
        account = BillingAccount(id=repo.next_id(), student_id="s1")
        account.pull_events()
        repo.add(account)
        handler = GetPaymentRequestHandler(repo)

        result = handler.handle(
            GetPaymentRequestQuery(
                billing_account_id=account.id, payment_request_id="not-found"
            )
        )

        assert result.is_failure
        assert result.error_or_none().code == "NOT_FOUND"
