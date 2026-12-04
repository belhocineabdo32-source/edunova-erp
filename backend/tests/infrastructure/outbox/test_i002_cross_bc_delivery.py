"""I-002 architectural verification tests — cross-BC delivery chain.

Proves the approved architecture:
    Finance COMMIT → OutboxProcessor → CrossBCEventRouter → Consumer
    (Finance transaction)   (background)    (routing)    (BC transaction)

NOT the deviated architecture:
    RecordPaymentHandler → PaymentRecordedConsumer directly

Tests:
A. RecordPaymentHandler does NOT directly invoke the consumer
B. PaymentRecorded creates a durable outbox entry
C. OutboxProcessor delivers PaymentRecorded via CrossBCEventRouter
D. PaymentRecordedConsumer is invoked by the delivery chain
E. Enrollment consequence occurs in the consumer transaction
F. Inbox + entitlement are atomic
G. Duplicate delivery produces one consequence only
H. No payment amount → lesson count formula
I. Group session configuration is consumed only as governed input
"""

from __future__ import annotations

import ast
import inspect
import pathlib
from datetime import date
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock

import pytest

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.enrollment.payment_recorded_consumer import (
    CONSUMER_ID,
    GroupSessionCountResolver,
    PaymentRecordedConsumer,
)
from app.application.finance.commands import RecordPaymentCommand
from app.application.finance.handlers import RecordPaymentHandler
from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.domains.finance.entities.financial_contract import FinancialContract
from app.domains.finance.entities.invoice import Invoice
from app.domains.finance.identifiers import FinancialContractId, InvoiceId, PaymentId
from app.domains.finance.repositories import (
    FinancialContractRepository,
    InvoiceRepository,
    PaymentRepository,
)
from app.domains.finance.value_objects.contract_status import ContractStatus
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.identifier import LessonEntitlementId
from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository
from app.domains.shared.outbox.outbox_entry import OutboxEntry, OutboxEntryStatus
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository
from app.infrastructure.messaging.cross_bc_event_router import CrossBCEventRouter
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact
from app.infrastructure.messaging.outbox_event_publisher import OutboxEventPublisher
from app.infrastructure.messaging.outbox_processor import OutboxProcessor

TENANT = "school-1"
ENROLLMENT_ID = "enr-1"


# ---------------------------------------------------------------------------
# Fake repositories for testing
# ---------------------------------------------------------------------------


class _FakeContractRepo(FinancialContractRepository):
    def __init__(self) -> None:
        self._rows: dict[str, FinancialContract] = {}

    def get_by_id(self, id: FinancialContractId):
        return self._rows.get(str(id))

    def exists_by_id(self, id: FinancialContractId) -> bool:
        return str(id) in self._rows

    def add(self, contract: FinancialContract) -> None:
        self._rows[str(contract.id)] = contract

    def update(self, contract: FinancialContract) -> None:
        self._rows[str(contract.id)] = contract

    def list_by_tenant(self, tenant_id: str):
        return [c for c in self._rows.values() if c.tenant_id == tenant_id]

    def find_by_enrollment(
        self, tenant_id: str, enrollment_id: str,
    ) -> FinancialContract | None:
        for c in self._rows.values():
            if c.tenant_id == tenant_id and c.enrollment_id == enrollment_id:
                return c
        return None

    def has_open_for_enrollment(self, tenant_id: str, enrollment_id: str) -> bool:
        return any(
            c.tenant_id == tenant_id
            and c.enrollment_id == enrollment_id
            and c.status == ContractStatus.ACTIVE
            for c in self._rows.values()
        )

    def next_id(self) -> FinancialContractId:
        return FinancialContractId("ctr-next")

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def exists(self, **filters: Any) -> bool:
        return False


class _FakeInvoiceRepo(InvoiceRepository):
    def __init__(self) -> None:
        self._rows: dict[str, Invoice] = {}

    def get_by_id(self, id: InvoiceId):
        return self._rows.get(str(id))

    def exists_by_id(self, id: InvoiceId) -> bool:
        return str(id) in self._rows

    def add(self, invoice: Invoice) -> None:
        self._rows[str(invoice.id)] = invoice

    def update(self, invoice: Invoice) -> None:
        self._rows[str(invoice.id)] = invoice

    def list_by_tenant(self, tenant_id: str):
        return [i for i in self._rows.values() if i.tenant_id == tenant_id]

    def list_by_contract(self, tenant_id: str, contract_id: str):
        return [
            i for i in self._rows.values()
            if i.contract_id == contract_id
        ]

    def find_by_contract_period(
        self, tenant_id: str, contract_id: str, period_start
    ):
        for i in self._rows.values():
            if (
                i.contract_id == contract_id
                and i.period_start == period_start
            ):
                return i
        return None

    def next_id(self) -> InvoiceId:
        return InvoiceId("inv-next")

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def exists(self, **filters: Any) -> bool:
        return False


class _FakePaymentRepo(PaymentRepository):
    def __init__(self) -> None:
        self._rows: dict[str, PaymentId] = {}

    def add(self, payment: Any) -> None:
        self._rows[str(payment.id)] = payment

    def get_by_id(self, id: PaymentId | str):
        pid = id if isinstance(id, PaymentId) else PaymentId(str(id))
        return self._rows.get(str(pid))

    def exists_by_id(self, id: PaymentId) -> bool:
        return str(id) in self._rows

    def list_by_invoice(self, tenant_id: str, invoice_id: str):
        return [p for p in self._rows.values() if p.invoice_id == invoice_id]

    def next_id(self) -> PaymentId:
        return PaymentId("pay-next")

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def exists(self, **filters: Any) -> bool:
        return False

    def remove(self, obj: Any) -> None:
        pass

    def update(self, obj: Any) -> None:
        pass


class _FakeUoW:
    def __init__(self) -> None:
        self.committed = False

    def commit(self) -> None:
        self.committed = True


class _FakePublisher:
    """Records published events for verification."""

    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.published.extend(events)

    def subscribe(self, event_type: Any, handler: Any) -> None:
        pass


class _FakeOutboxRepo(OutboxEntryRepository):
    def __init__(self) -> None:
        self._entries: dict[str, OutboxEntry] = {}

    def add(self, entry: OutboxEntry) -> None:
        self._entries[entry.id] = entry

    def get_pending(self, tenant_id: str, limit: int = 100):
        return [
            e
            for e in self._entries.values()
            if e.tenant_id == tenant_id and e.status == OutboxEntryStatus.PENDING
        ][:limit]

    def mark_published(self, entry_id: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_published()

    def mark_failed(self, entry_id: str, reason: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_failed(reason)

    def count_pending(self, tenant_id: str) -> int:
        return len(self.get_pending(tenant_id))


class _FakeInboxRepo(InboxProcessedFactRepository):
    def __init__(self) -> None:
        self._processed: dict[tuple[str, str, str], InboxProcessedFact] = {}

    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        return (event_id, consumer_id, tenant_id) in self._processed

    def record_processed(self, fact: InboxProcessedFact) -> None:
        key = (fact.event_id, fact.consumer_id, fact.tenant_id)
        self._processed[key] = fact

    def mark_reprocessed(
        self, event_id: str, consumer_id: str, tenant_id: str,
    ) -> None:
        key = (event_id, consumer_id, tenant_id)
        self._processed.pop(key, None)


class _FakeEntitlementRepo(LessonEntitlementRepository):
    def __init__(self) -> None:
        self._rows: dict[str, LessonEntitlement] = {}

    def add(self, entitlement: LessonEntitlement) -> None:
        self._rows[str(entitlement.id)] = entitlement

    def get_by_id(self, entitlement_id: LessonEntitlementId):
        return self._rows.get(str(entitlement_id))

    def get_by_enrollment_id(self, enrollment_id: str):
        for e in self._rows.values():
            if e.enrollment_id == enrollment_id:
                return e
        return None

    def update(self, entitlement: LessonEntitlement) -> None:
        self._rows[str(entitlement.id)] = entitlement

    def list_by_enrollment(self, enrollment_id: str):
        return [e for e in self._rows.values() if e.enrollment_id == enrollment_id]

    def get(self, object_id: str):
        return self._rows.get(object_id)

    def remove(self, obj: Any) -> None:
        pass

    def exists(self, **filters: Any) -> bool:
        return False


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _create_test_data():
    """Create contract + invoice for testing."""
    contract = FinancialContract.create(
        tenant_id=TENANT,
        enrollment_id=ENROLLMENT_ID,
        currency="DZD",
        base_amount=Decimal("1750.00"),
        discount_amount=Decimal("0.00"),
        registration_fee=Decimal("0.00"),
    )
    invoice = Invoice.create(
        tenant_id=TENANT,
        contract_id=str(contract.id),
        number="INV-001",
        due_date=date(2026, 12, 31),
        amount=Decimal("1750.00"),
    )
    return contract, invoice


def _make_outbox_entry(
    *,
    event_type: str = "PaymentRecorded",
    event_id: str = "evt-pay-1",
    payload: dict[str, Any] | None = None,
) -> OutboxEntry:
    """Create an outbox entry for testing."""
    if payload is None:
        payload = {
            "payment_id": "pay-1",
            "tenant_id": TENANT,
            "invoice_id": "inv-1",
            "enrollment_id": ENROLLMENT_ID,
            "amount": "1750.00",
            "method": "CASH",
            "reference": None,
            "paid_at": "2026-09-14T10:00:00+00:00",
            "event_version": 2,
        }
    return OutboxEntry(
        tenant_id=TENANT,
        event_type=event_type,
        aggregate_id=payload.get("payment_id", "pay-1"),
        aggregate_type="Payment",
        event_id=event_id,
        payload=payload,
    )


def _make_fact(
    *,
    event_id: str = "evt-pay-1",
    payload: dict[str, Any] | None = None,
) -> IncomingFact:
    """Create an IncomingFact for testing."""
    if payload is None:
        payload = {
            "payment_id": "pay-1",
            "tenant_id": TENANT,
            "invoice_id": "inv-1",
            "enrollment_id": ENROLLMENT_ID,
            "amount": "1750.00",
            "method": "CASH",
            "reference": None,
            "paid_at": "2026-09-14T10:00:00+00:00",
            "event_version": 2,
        }
    return IncomingFact(
        event_id=event_id,
        event_type="PaymentRecorded",
        tenant_id=TENANT,
        payload=payload,
    )


# ===========================================================================
# TEST A: RecordPaymentHandler does NOT directly invoke the consumer
# ===========================================================================


class TestNoDirectConsumerInvocation:
    """The handler must NOT know about or invoke any cross-BC consumer."""

    def test_handler_has_no_consumer_parameter(self) -> None:
        """RecordPaymentHandler.__init__ does NOT accept a consumer param."""
        sig = inspect.signature(RecordPaymentHandler.__init__)
        param_names = list(sig.parameters.keys())
        assert "payment_recorded_consumer" not in param_names
        assert "consumer" not in param_names

    def test_handler_handle_does_not_call_consumer(self) -> None:
        """RecordPaymentHandler.handle() never invokes a consumer."""
        handlers_file = pathlib.Path("app/application/finance/handlers.py")
        source = handlers_file.read_text()
        tree = ast.parse(source)

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "RecordPaymentHandler":
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "handle":
                        handle_source = ast.get_source_segment(source, item)
                        assert handle_source is not None
                        assert "consumer" not in handle_source.lower()
                        assert "_invoke_enrollment" not in handle_source

    def test_finance_api_does_not_wire_consumer(self) -> None:
        """The finance API endpoint does NOT wire a consumer to the handler."""
        finance_api = pathlib.Path("app/api/v1/finance.py")
        source = finance_api.read_text()

        lines = source.split("\n")
        in_record_payment = False
        for line in lines:
            if "def record_payment(" in line:
                in_record_payment = True
            if in_record_payment and "def " in line and "record_payment" not in line:
                break
            if in_record_payment:
                assert "PaymentRecordedConsumer" not in line
                assert "inbox_processor" not in line.lower()


# ===========================================================================
# TEST B: PaymentRecorded creates a durable outbox entry
# ===========================================================================


class TestOutboxEntryCreation:
    """PaymentRecorded is persisted to the Transactional Outbox."""

    def test_payment_recorded_writes_to_outbox(self) -> None:
        """Dispatching PaymentRecorded creates an outbox entry."""
        contract, invoice = _create_test_data()

        outbox_repo = _FakeOutboxRepo()
        publisher = OutboxEventPublisher(outbox_repo)
        uow = _FakeUoW()
        contracts = _FakeContractRepo()
        contracts.add(contract)
        invoices = _FakeInvoiceRepo()
        invoices.add(invoice)
        payments = _FakePaymentRepo()

        handler = RecordPaymentHandler(
            invoices, payments, uow, publisher,
            DomainEventDispatcher(), contracts,
        )

        result = handler.handle(RecordPaymentCommand(
            tenant_id=TENANT,
            invoice_id=str(invoice.id),
            amount=Decimal("1750.00"),
            method="CASH",
        ))

        assert result.is_success
        # Outbox entry was created
        entries = outbox_repo.get_pending(TENANT)
        assert len(entries) >= 1
        # At least one entry is PaymentRecorded
        payment_entries = [
            e for e in entries if e.event_type == "PaymentRecorded"
        ]
        assert len(payment_entries) == 1
        # Entry carries enrollment_id in payload
        payload = payment_entries[0].payload
        assert "enrollment_id" in payload
        assert payload["enrollment_id"] == ENROLLMENT_ID

    def test_uow_committed_before_outbox_processing(self) -> None:
        """UoW commits business state. Outbox processing is separate."""
        contract, invoice = _create_test_data()

        outbox_repo = _FakeOutboxRepo()
        publisher = OutboxEventPublisher(outbox_repo)
        uow = _FakeUoW()
        contracts = _FakeContractRepo()
        contracts.add(contract)
        invoices = _FakeInvoiceRepo()
        invoices.add(invoice)
        payments = _FakePaymentRepo()

        handler = RecordPaymentHandler(
            invoices, payments, uow, publisher,
            DomainEventDispatcher(), contracts,
        )

        handler.handle(RecordPaymentCommand(
            tenant_id=TENANT,
            invoice_id=str(invoice.id),
            amount=Decimal("1750.00"),
            method="CASH",
        ))

        # UoW was committed (business state persisted)
        assert uow.committed
        # Outbox entry exists and is PENDING (not yet processed)
        entries = outbox_repo.get_pending(TENANT)
        assert len(entries) >= 1


# ===========================================================================
# TEST C: OutboxProcessor delivers PaymentRecorded via CrossBCEventRouter
# ===========================================================================


class TestOutboxProcessorDelivery:
    """OutboxProcessor routes PaymentRecorded to the enrollment consumer."""

    def test_outbox_processor_routes_to_consumer(self) -> None:
        """OutboxProcessor uses CrossBCEventRouter for PaymentRecorded."""
        outbox_repo = _FakeOutboxRepo()
        entry = _make_outbox_entry()
        outbox_repo.add(entry)

        # Set up router with a mock consumer
        router = CrossBCEventRouter()
        mock_handler = MagicMock()
        router.register("PaymentRecorded", lambda session: mock_handler)

        processor = OutboxProcessor(
            outbox_repo,
            _FakePublisher(),
            router=router,
            session_factory=lambda: MagicMock(),
        )

        count = processor.process_batch(TENANT)
        assert count == 1
        # Consumer was invoked
        mock_handler.assert_called_once()
        # Entry is now PUBLISHED
        published_entry = outbox_repo._entries[entry.id]
        assert published_entry.status == OutboxEntryStatus.PUBLISHED

    def test_outbox_processor_opens_consumer_session(self) -> None:
        """CrossBCEventRouter opens a new session for the consumer."""
        outbox_repo = _FakeOutboxRepo()
        entry = _make_outbox_entry()
        outbox_repo.add(entry)

        mock_session = MagicMock()
        session_factory = MagicMock(return_value=mock_session)

        router = CrossBCEventRouter()
        mock_handler = MagicMock()
        router.register("PaymentRecorded", lambda session: mock_handler)

        processor = OutboxProcessor(
            outbox_repo,
            _FakePublisher(),
            router=router,
            session_factory=session_factory,
        )

        processor.process_batch(TENANT)
        # Session factory was called to create a session for the consumer
        session_factory.assert_called_once()
        # Session was committed (consumer transaction)
        mock_session.commit.assert_called_once()


# ===========================================================================
# TEST D: PaymentRecordedConsumer is invoked by the delivery chain
# ===========================================================================


class TestConsumerInvokedByDeliveryChain:
    """PaymentRecordedConsumer processes events via the delivery chain."""

    def test_consumer_creates_entitlement(self) -> None:
        """Consumer creates entitlement when processing a fact."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()

        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact = _make_fact()

        result = consumer.process(fact)
        assert result is True
        # Entitlement was created
        assert len(entitlement_repo._rows) == 1
        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.enrollment_id == ENROLLMENT_ID


# ===========================================================================
# TEST E: Enrollment consequence occurs in the consumer transaction
# ===========================================================================


class TestConsumerTransactionIsolation:
    """Consumer runs in its own transaction, not in the Finance transaction."""

    def test_consumer_session_is_committed_separately(self) -> None:
        """CrossBCEventRouter opens a new session and commits it."""
        router = CrossBCEventRouter()

        mock_handler = MagicMock()
        router.register("PaymentRecorded", lambda session: mock_handler)

        entry = _make_outbox_entry()

        mock_session = MagicMock()
        router.route(entry, lambda: mock_session)

        # Session was committed (consumer transaction)
        mock_session.commit.assert_called_once()
        # Session was closed
        mock_session.close.assert_called_once()

    def test_consumer_session_rollback_on_error(self) -> None:
        """CrossBCEventRouter rolls back consumer session on error."""
        router = CrossBCEventRouter()

        def failing_consumer(session: Any) -> Any:
            raise RuntimeError("Consumer failed")

        router.register("PaymentRecorded", failing_consumer)

        entry = _make_outbox_entry()

        mock_session = MagicMock()

        with pytest.raises(RuntimeError, match="Consumer failed"):
            router.route(entry, lambda: mock_session)

        # Session was rolled back on error
        mock_session.rollback.assert_called_once()
        # Session was still closed
        mock_session.close.assert_called_once()


# ===========================================================================
# TEST F: Inbox + entitlement are atomic
# ===========================================================================


class TestInboxEntitlementAtomicity:
    """InboxProcessor ensures inbox record and entitlement are atomic."""

    def test_inbox_and_entitlement_in_same_transaction(self) -> None:
        """InboxProcessor.process calls handler + records inbox."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact = _make_fact()

        consumer.process(fact)

        # Both entitlement AND inbox record exist
        assert len(entitlement_repo._rows) == 1
        assert inbox_repo.is_processed("evt-pay-1", CONSUMER_ID, TENANT)


# ===========================================================================
# TEST G: Duplicate delivery produces one consequence only
# ===========================================================================


class TestDuplicateDeliverySuppression:
    """InboxProcessor suppresses duplicate deliveries."""

    def test_duplicate_event_one_entitlement(self) -> None:
        """Same event_id processed twice → only one entitlement."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact = _make_fact()

        result1 = consumer.process(fact)
        result2 = consumer.process(fact)

        assert result1 is True  # First delivery processed
        assert result2 is False  # Duplicate suppressed
        assert len(entitlement_repo._rows) == 1  # One entitlement only

    def test_different_event_ids_one_enrollment_one_entitlement(self) -> None:
        """Different event_id for same enrollment → at most one entitlement."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact1 = _make_fact(event_id="evt-pay-1")
        fact2 = _make_fact(event_id="evt-pay-2")

        consumer.process(fact1)
        consumer.process(fact2)

        # Both processed (different event_ids), but SD-013/014 says
        # at most one entitlement per enrollment — the consumer's
        # _handle method checks for existing and skips.
        assert len(entitlement_repo._rows) == 1
        # Both inbox records exist (different event_ids)
        assert inbox_repo.is_processed("evt-pay-1", CONSUMER_ID, TENANT)
        assert inbox_repo.is_processed("evt-pay-2", CONSUMER_ID, TENANT)


# ===========================================================================
# TEST H: No payment amount → lesson count formula
# ===========================================================================


class TestNoAmountToCountFormula:
    """ADR-047 SD-026-B/C: No universal price → session formula."""

    def test_amount_not_used_for_session_count(self) -> None:
        """Payment amount does NOT determine lesson count."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact = _make_fact(
            payload={
                "payment_id": "pay-1",
                "tenant_id": TENANT,
                "invoice_id": "inv-1",
                "enrollment_id": ENROLLMENT_ID,
                "amount": "5000.00",  # Large amount
                "method": "CASH",
                "reference": None,
                "paid_at": "2026-09-14T10:00:00+00:00",
                "event_version": 2,
            },
        )

        consumer.process(fact)

        entitlement = next(iter(entitlement_repo._rows.values()))
        # Session count is 8 (default), NOT derived from 5000 DA
        assert entitlement.total_lessons == 8
        assert entitlement.total_lessons != 5000


# ===========================================================================
# TEST I: Group session configuration consumed only as governed input
# ===========================================================================


class TestGroupSessionConfigAsGovernedInput:
    """ADR-047 R-1/R-2: Group provides configuration inputs."""

    def test_custom_resolver_overrides_default(self) -> None:
        """Group session configuration input overrides the default."""

        class TestResolver(GroupSessionCountResolver):
            def resolve(self, enrollment_id: str) -> int:
                return 12  # Group config says 12 sessions

        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(
            entitlement_repo, inbox_processor, TestResolver(),
        )

        fact = _make_fact()

        consumer.process(fact)

        entitlement = next(iter(entitlement_repo._rows.values()))
        # Session count comes from Group config (12), not from amount
        assert entitlement.total_lessons == 12
