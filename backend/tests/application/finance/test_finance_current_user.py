from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.application.finance.commands import (
    ApplyDiscountCommand,
    AuditCashSessionCommand,
    IssueRefundCommand,
    ReconcileCashSessionCommand,
    RecordCashMovementCommand,
    RecordPaymentCommand,
    TransferCreditCommand,
)
from app.application.finance.handlers import (
    ApplyDiscountHandler,
    AuditCashSessionHandler,
    IssueRefundHandler,
    ReconcileCashSessionHandler,
    RecordCashMovementHandler,
    RecordPaymentHandler,
    TransferCreditHandler,
)
from app.domains.finance.aggregates.billing_account import BillingAccount
from app.domains.finance.aggregates.cash_session import CashSession
from app.domains.finance.entities.payment_request_line_item import (
    PaymentRequestLineItem,
)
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
from app.domains.shared.current_user import AnonymousIdentity, ICurrentUser
from app.infrastructure.current_user import InfrastructureCurrentUser
from app.infrastructure.di import CompositionRoot, provide_current_user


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


def _billing_account(repo: InMemoryBillingAccountRepository) -> BillingAccount:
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
    return account


def _paid_billing_account(repo: InMemoryBillingAccountRepository) -> tuple[BillingAccount, str]:
    account = _billing_account(repo)
    pr_id = account.create_payment_request(
        enrollment_id="e2",
        group_id="g2",
        period_start=datetime(2026, 2, 1, tzinfo=timezone.utc),
        period_end=datetime(2026, 2, 28, tzinfo=timezone.utc),
        due_date=datetime(2026, 3, 15, tzinfo=timezone.utc),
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
    return account, pr_id


def _authenticated_user() -> InfrastructureCurrentUser:
    return InfrastructureCurrentUser.from_claims(
        {"sub": "user-42", "username": "jdoe", "roles": ["admin"]}
    )


class TestRecordPaymentHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        cs_repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(
            repo, cs_repo, uow, publisher, current_user=_authenticated_user()
        )

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        payment = next(iter(updated.payments.values()))
        assert payment.received_by == "user-42"

    def test_explicit_command_actor_wins_over_current_user(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(
            repo, InMemoryCashSessionRepository(), uow, publisher,
            current_user=_authenticated_user(),
        )

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="cashier-explicit",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        payment = next(iter(updated.payments.values()))
        assert payment.received_by == "cashier-explicit"

    def test_default_anonymous_preserves_empty_actor(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(repo, InMemoryCashSessionRepository(), uow, publisher)

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        payment = next(iter(updated.payments.values()))
        assert payment.received_by == ""


class TestRecordCashMovementHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
        repo = InMemoryCashSessionRepository()
        session = CashSession.open(cashier_id="c1")
        session.pull_events()
        repo.add(session)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordCashMovementHandler(
            repo, uow, publisher, current_user=_authenticated_user()
        )

        result = handler.handle(
            RecordCashMovementCommand(
                cash_session_id=session.id,
                movement_type="PAYMENT_RECEIVED",
                amount=500.0,
                payment_id="p1",
                recorded_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(session.id)
        assert updated.movements[-1].recorded_by == "user-42"

    def test_default_anonymous_preserves_empty_actor(self):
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
                recorded_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(session.id)
        assert updated.movements[-1].recorded_by == ""


class TestApplyDiscountHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        pr_id = next(iter(account.payment_requests))
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = ApplyDiscountHandler(repo, uow, publisher, current_user=_authenticated_user())

        result = handler.handle(
            ApplyDiscountCommand(
                billing_account_id=account.id,
                payment_request_id=pr_id,
                discount_type="PERCENTAGE",
                discount_value=10.0,
                reason="Loyalty discount",
                authorized_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        pr = updated.payment_requests[pr_id]
        assert pr.discounts[-1].authorized_by == "user-42"


class TestIssueRefundHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
        repo = InMemoryBillingAccountRepository()
        account, pr_id = _paid_billing_account(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = IssueRefundHandler(repo, uow, publisher, current_user=_authenticated_user())

        result = handler.handle(
            IssueRefundCommand(
                billing_account_id=account.id,
                payment_request_id=pr_id,
                amount=500.0,
                refund_type="CASH_RETURN",
                reason="Overpayment refund",
                authorized_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        refund = next(iter(updated.refunds.values()))
        assert refund.authorized_by == "user-42"


class TestTransferCreditHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        account.record_payment(
            amount=Money(amount=Decimal(1000)),
            method=PaymentMethod.CASH,
            received_by="cashier",
        )
        account.pull_events()
        repo.add(account)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = TransferCreditHandler(repo, uow, publisher, current_user=_authenticated_user())

        result = handler.handle(
            TransferCreditCommand(
                billing_account_id=account.id,
                target_billing_account_id="target-account",
                amount=200.0,
                authorized_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        transfer = next(iter(updated.credit_transfers.values()))
        assert transfer.authorized_by == "user-42"


class TestAuditCashSessionHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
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
        handler = AuditCashSessionHandler(repo, uow, publisher, current_user=_authenticated_user())

        result = handler.handle(
            AuditCashSessionCommand(cash_session_id=session.id, audited_by="")
        )

        assert result.is_success
        audited_event = next(
            e for e in publisher.published_events
            if type(e).__name__ == "CashSessionAudited"
        )
        assert audited_event.audited_by == "user-42"


class TestReconcileCashSessionHandlerCurrentUser:
    def test_falls_back_to_current_user_when_command_omits_actor(self):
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
        handler = ReconcileCashSessionHandler(
            repo, uow, publisher, current_user=_authenticated_user()
        )

        result = handler.handle(
            ReconcileCashSessionCommand(cash_session_id=session.id, reconciled_by="")
        )

        assert result.is_success
        reconciled_event = next(
            e for e in publisher.published_events
            if type(e).__name__ == "CashSessionReconciled"
        )
        assert reconciled_event.reconciled_by == "user-42"


class TestDependencyInjectionWiring:
    def test_composition_root_supplies_current_user_to_handler(self):
        root = CompositionRoot()
        current_user = root.resolve(ICurrentUser)
        assert isinstance(current_user, ICurrentUser)
        assert isinstance(current_user, AnonymousIdentity)

    def test_provide_current_user_drives_handler_end_to_end(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        cs_repo = InMemoryCashSessionRepository()
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        current_user = provide_current_user({"sub": "user-99", "roles": ["cashier"]})
        handler = RecordPaymentHandler(repo, cs_repo, uow, publisher, current_user=current_user)

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        payment = next(iter(updated.payments.values()))
        assert payment.received_by == "user-99"

    def test_provide_current_user_without_claims_keeps_anonymous_default(self):
        repo = InMemoryBillingAccountRepository()
        account = _billing_account(repo)
        uow = FakeUnitOfWork()
        publisher = FakeEventPublisher()
        handler = RecordPaymentHandler(
            repo,
            InMemoryCashSessionRepository(),
            uow,
            publisher,
            current_user=provide_current_user(),
        )

        result = handler.handle(
            RecordPaymentCommand(
                billing_account_id=account.id,
                amount=500.0,
                method="CASH",
                received_by="",
            )
        )

        assert result.is_success
        updated = repo.get_by_id(account.id)
        payment = next(iter(updated.payments.values()))
        assert payment.received_by == ""
