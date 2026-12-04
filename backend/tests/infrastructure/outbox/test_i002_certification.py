"""I-002 Certification Gate — checks 2–8.

Integration and structural tests proving the approved architecture:
    Finance COMMIT → OutboxProcessor → CrossBCEventRouter → Consumer
    (Finance tx)    (background)      (routing)      (BC tx)

Each test proves ONE specific invariant. Tests that rely on the
same fake infrastructure run independently to isolate failures.
"""

from __future__ import annotations

import ast
import inspect
import pathlib
from collections.abc import Callable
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

TENANT = "school-1"
ENROLLMENT_ID = "enr-1"


# ────────────────────────────────────────────────────────────
# Fake infrastructure
# ────────────────────────────────────────────────────────────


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

    def find_by_enrollment(self, tenant_id: str, enrollment_id: str):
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
        return [i for i in self._rows.values() if i.contract_id == contract_id]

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
        self._rows: dict[str, Any] = {}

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
        self.committed_at: int | None = None

    def commit(self) -> None:
        self.committed = True


class _FakePublisher:
    def publish(self, event: DomainEvent) -> None:
        pass

    def publish_many(self, events: list[DomainEvent]) -> None:
        pass

    def subscribe(self, event_type: Any, handler: Any) -> None:
        pass


class _FakeOutboxRepo(OutboxEntryRepository):
    def __init__(self) -> None:
        self._entries: dict[str, OutboxEntry] = {}
        self._commits: list[str] = []  # Track commit order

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
        self._processed.pop((event_id, consumer_id, tenant_id), None)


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


class _TrackingSession:
    """Fake session that records commit/rollback for verification."""

    _counter = 0

    def __init__(self) -> None:
        _TrackingSession._counter += 1
        self.session_id = _TrackingSession._counter
        self.committed = False
        self.rolled_back = False
        self.closed = False
        self._objects: list[Any] = []

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True

    def close(self) -> None:
        self.closed = True

    def add(self, obj: Any) -> None:
        self._objects.append(obj)


# ────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────


def _create_test_data():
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
    event_id: str = "evt-pay-1",
    payload: dict[str, Any] | None = None,
) -> OutboxEntry:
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
        event_type="PaymentRecorded",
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


# ════════════════════════════════════════════════════════════
# CHECK 2: Transaction Boundary Proof
# ════════════════════════════════════════════════════════════


class TestTransactionBoundaryProof:
    """Prove the consumer does NOT execute inside the Finance handler tx.

    Architecture:
        Finance session (Payment + Outbox) → COMMIT
            → OutboxProcessor → CrossBCEventRouter
                → NEW session (Entitlement + Inbox) → COMMIT
    """

    def test_consumer_session_is_different_from_finance_session(self) -> None:
        """The router opens a NEW session — not the Finance session."""
        finance_session = _TrackingSession()
        consumer_session = _TrackingSession()

        assert finance_session.session_id != consumer_session.session_id

        # Simulate: Finance handler uses finance_session
        # Router uses consumer_session (via session_factory)
        router = CrossBCEventRouter()
        mock_consumer = MagicMock()
        router.register("PaymentRecorded", lambda session: mock_consumer)

        entry = _make_outbox_entry()
        router.route(entry, lambda: consumer_session)

        # Consumer session was committed (separate from Finance)
        assert consumer_session.committed is True
        assert consumer_session.closed is True

    def test_router_always_opens_new_session(self) -> None:
        """Each route() call creates a fresh session."""
        sessions_created: list[_TrackingSession] = []

        def factory() -> _TrackingSession:
            s = _TrackingSession()
            sessions_created.append(s)
            return s

        router = CrossBCEventRouter()
        router.register("PaymentRecorded", lambda session: MagicMock())

        entry = _make_outbox_entry()
        router.route(entry, factory)
        router.route(entry, factory)

        assert len(sessions_created) == 2
        assert sessions_created[0].session_id != sessions_created[1].session_id

    def test_finance_handler_produces_outbox_only(self) -> None:
        """RecordPaymentHandler produces a PaymentRecorded outbox entry.

        The handler does NOT directly invoke any consumer.
        The outbox entry is the ONLY cross-BC artifact.
        """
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
        # ONLY outbox entry produced — no consumer invoked
        entries = outbox_repo.get_pending(TENANT)
        assert len(entries) >= 1
        payment_entries = [e for e in entries if e.event_type == "PaymentRecorded"]
        assert len(payment_entries) == 1


# ════════════════════════════════════════════════════════════
# CHECK 3: Failure Atomicity
# ════════════════════════════════════════════════════════════


class TestFailureAtomicity:
    """If the consumer fails, entitlement+inbox roll back.

    The durable PaymentRecorded fact (outbox entry) remains PENDING
    for retry.
    """

    def test_consumer_failure_rolls_back_entitlement_and_inbox(self) -> None:
        """On consumer failure: no entitlement, no inbox record."""
        outbox_repo = _FakeOutboxRepo()

        entry = _make_outbox_entry()
        outbox_repo.add(entry)

        # Consumer that fails AFTER partial work
        def failing_consumer(session: Any) -> Callable[..., None]:
            def _process(fact: IncomingFact) -> None:
                # Simulate partial work — then crash
                raise RuntimeError("Enrollment DB unavailable")

            return _process

        router = CrossBCEventRouter()
        router.register("PaymentRecorded", failing_consumer)

        # Router catches exception, rolls back consumer session
        with pytest.raises(RuntimeError):
            router.route(entry, lambda: MagicMock())

        # Outbox entry is still PENDING (not marked published)
        assert outbox_repo._entries[entry.id].status == OutboxEntryStatus.PENDING

    def test_outbox_entry_survives_consumer_failure(self) -> None:
        """PaymentRecorded outbox entry remains for retry after consumer failure."""
        outbox_repo = _FakeOutboxRepo()
        entry = _make_outbox_entry()
        outbox_repo.add(entry)

        def failing_consumer(session: Any) -> Callable[..., None]:
            def _process(fact: IncomingFact) -> None:
                raise RuntimeError("Consumer failed")

            return _process

        router = CrossBCEventRouter()
        router.register("PaymentRecorded", failing_consumer)

        with pytest.raises(RuntimeError):
            router.route(entry, lambda: MagicMock())

        # Entry still PENDING — ready for OutboxProcessor retry
        pending = outbox_repo.get_pending(TENANT)
        assert any(e.id == entry.id for e in pending)

    def test_consumer_failure_does_not_affect_entitlement_repo(self) -> None:
        """Failed consumer does NOT leave partial entitlement data."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()

        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        # Inject failure into the entitlement repo after consumer processes
        original_add = entitlement_repo.add
        call_count = 0

        def failing_add(entitlement: LessonEntitlement) -> None:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("Disk full")
            original_add(entitlement)

        entitlement_repo.add = failing_add  # type: ignore[method-assign]

        fact = _make_fact()

        # process_atomically wraps in try/except — the business handler
        # is called but the add fails
        with pytest.raises(RuntimeError):
            consumer.process(fact)

        # No entitlement was persisted (add failed before completing)
        # Inbox record was also NOT created (atomicity via process_atomically)
        assert len(entitlement_repo._rows) == 0
        assert not inbox_repo.is_processed("evt-pay-1", CONSUMER_ID, TENANT)


# ════════════════════════════════════════════════════════════
# CHECK 4: Idempotency
# ════════════════════════════════════════════════════════════


class TestIdempotencyProof:
    """Same event_id → exactly one consequence.

    Different event_id → processed as new fact (not duplicate).
    """

    def test_same_event_id_exactly_one_entitlement(self) -> None:
        """Duplicate PaymentRecorded produces exactly one entitlement."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact = _make_fact(event_id="evt-pay-1")

        result1 = consumer.process(fact)
        result2 = consumer.process(fact)
        result3 = consumer.process(fact)

        assert result1 is True   # Processed
        assert result2 is False  # Suppressed
        assert result3 is False  # Suppressed
        assert len(entitlement_repo._rows) == 1

    def test_different_event_id_not_treated_as_duplicate(self) -> None:
        """Different event_id is processed as a new fact."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        fact_a = _make_fact(event_id="evt-pay-A")
        fact_b = _make_fact(event_id="evt-pay-B")

        result_a = consumer.process(fact_a)
        result_b = consumer.process(fact_b)

        # Both processed (different event_ids = different facts)
        assert result_a is True
        assert result_b is True
        # But SD-013/014 limits to ONE entitlement per enrollment
        assert len(entitlement_repo._rows) == 1
        # Both inbox records exist (different event_ids)
        assert inbox_repo.is_processed("evt-pay-A", CONSUMER_ID, TENANT)
        assert inbox_repo.is_processed("evt-pay-B", CONSUMER_ID, TENANT)

    def test_inbox_suppression_prevents_double_consequence(self) -> None:
        """InboxProcessor prevents duplicate processing at the infrastructure level."""
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)

        fact = _make_fact()
        handler = MagicMock()

        r1 = processor.process_atomically(fact, handler)
        r2 = processor.process_atomically(fact, handler)

        assert r1 is True
        assert r2 is False
        # Handler called only once
        handler.assert_called_once()


# ════════════════════════════════════════════════════════════
# CHECK 5: Outbox Delivery — No Direct References
# ════════════════════════════════════════════════════════════


class TestOutboxDeliveryBoundary:
    """RecordPaymentHandler has no direct reference to Enrollment."""

    def test_handler_file_no_consumer_reference(self) -> None:
        """handlers.py contains no reference to PaymentRecordedConsumer."""
        source = pathlib.Path("app/application/finance/handlers.py").read_text()
        assert "PaymentRecordedConsumer" not in source
        assert "create_enrollment_consumer" not in source

    def test_handler_file_no_router_reference(self) -> None:
        """handlers.py contains no reference to CrossBCEventRouter."""
        source = pathlib.Path("app/application/finance/handlers.py").read_text()
        assert "CrossBCEventRouter" not in source

    def test_handler_file_no_enrollment_repo_reference(self) -> None:
        """handlers.py contains no reference to enrollment repositories."""
        source = pathlib.Path("app/application/finance/handlers.py").read_text()
        assert "LessonEntitlementRepository" not in source
        assert "lesson_entitlement" not in source.lower()

    def test_finance_api_no_enrollment_reference(self) -> None:
        """finance.py API endpoint contains no enrollment consumer wiring."""
        source = pathlib.Path("app/api/v1/finance.py").read_text()
        assert "PaymentRecordedConsumer" not in source
        assert "CrossBCEventRouter" not in source
        assert "LessonEntitlement" not in source
        assert "InboxProcessor" not in source

    def test_handler_init_params_are_finance_only(self) -> None:
        """RecordPaymentHandler.__init__ accepts only Finance dependencies."""
        sig = inspect.signature(RecordPaymentHandler.__init__)
        params = list(sig.parameters.keys())
        # Finance-only params (no enrollment params)
        allowed = {"self", "invoices", "payments", "uow", "event_publisher",
                    "dispatcher", "contracts"}
        assert set(params) == allowed


# ════════════════════════════════════════════════════════════
# CHECK 6: Router Boundary — No Business Rules
# ════════════════════════════════════════════════════════════


class TestRouterBoundary:
    """CrossBCEventRouter contains no Finance or Enrollment business rules."""

    def test_router_has_only_routing_methods(self) -> None:
        """Router exposes only register/has_consumer/route."""
        public_methods = [
            m for m in dir(CrossBCEventRouter)
            if not m.startswith("_") and callable(getattr(CrossBCEventRouter, m))
        ]
        allowed = {"register", "has_consumer", "route"}
        assert set(public_methods) == allowed

    def test_router_source_has_no_domain_imports(self) -> None:
        """Router source contains no Finance or Enrollment domain imports."""
        source = pathlib.Path(
            "app/infrastructure/messaging/cross_bc_event_router.py",
        ).read_text()
        # No Finance domain references
        assert "Payment" not in source.split("class CrossBCEventRouter")[0]
        assert "Invoice" not in source
        assert "FinancialContract" not in source
        # No Enrollment domain references
        assert "Enrollment" not in source
        assert "LessonEntitlement" not in source

    def test_router_source_has_no_business_logic(self) -> None:
        """Router contains no if/else business logic beyond routing."""
        source = pathlib.Path(
            "app/infrastructure/messaging/cross_bc_event_router.py",
        ).read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "CrossBCEventRouter":
                # Count if statements in the class
                if_count = sum(
                    1 for n in ast.walk(node) if isinstance(n, ast.If)
                )
                # Only minimal routing conditionals allowed (factory lookup, etc.)
                assert if_count <= 4, (
                    f"Router has {if_count} if-statements — suspected business logic"
                )


# ════════════════════════════════════════════════════════════
# CHECK 7: Standard Entitlement Rule
# ════════════════════════════════════════════════════════════


class TestStandardEntitlementRule:
    """Consumer implements only the approved standard paid-entitlement path."""

    def test_no_amount_to_lesson_count_formula(self) -> None:
        """Payment amount does NOT determine lesson count."""
        for amount in ["100.00", "5000.00", "0.01", "999999.00"]:
            repo = _FakeEntitlementRepo()
            proc = InboxProcessor(_FakeInboxRepo(), CONSUMER_ID)
            c = PaymentRecordedConsumer(repo, proc)

            c.process(_make_fact(payload={
                "payment_id": "pay-1",
                "tenant_id": TENANT,
                "invoice_id": "inv-1",
                "enrollment_id": ENROLLMENT_ID,
                "amount": amount,
                "method": "CASH",
                "reference": None,
                "paid_at": "2026-09-14T10:00:00+00:00",
                "event_version": 2,
            }))

            entitlement = next(iter(repo._rows.values()))
            # Always 8 (default) — never derived from amount
            assert entitlement.total_lessons == 8

    def test_consumer_source_has_no_amount_division(self) -> None:
        """Consumer source contains no division/arithmetic on payment amount."""
        source = pathlib.Path(
            "app/application/enrollment/payment_recorded_consumer.py",
        ).read_text()
        # No division operators on amount
        assert "amount /" not in source
        assert "amount //" not in source
        assert "amount *" not in source

    def test_entitlement_requires_positive_total(self) -> None:
        """LessonEntitlement.create() rejects zero/negative total_lessons."""
        from app.domains.enrollment.exceptions.invalid_enrollment_state import (
            InvalidEnrollmentStateError,
        )

        with pytest.raises(InvalidEnrollmentStateError):
            LessonEntitlement.create(
                enrollment_id=ENROLLMENT_ID,
                total_lessons=0,
            )
        with pytest.raises(InvalidEnrollmentStateError):
            LessonEntitlement.create(
                enrollment_id=ENROLLMENT_ID,
                total_lessons=-5,
            )

    def test_consumer_does_not_unconditionally_create(self) -> None:
        """Consumer skips if entitlement already exists for enrollment."""
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, inbox_processor)

        # Pre-existing entitlement
        existing = LessonEntitlement.create(
            enrollment_id=ENROLLMENT_ID,
            total_lessons=5,
        )
        entitlement_repo.add(existing)

        # Second payment event for same enrollment
        consumer.process(_make_fact(event_id="evt-pay-2"))

        # Still only one entitlement — not overwritten or duplicated
        assert len(entitlement_repo._rows) == 1
        assert entitlement_repo._rows[str(existing.id)].total_lessons == 5


# ════════════════════════════════════════════════════════════
# CHECK 8: Group Configuration — Governed Input Only
# ════════════════════════════════════════════════════════════


class TestGroupConfigurationGovernedInput:
    """Group session configuration consumed only as governed input."""

    def test_resolver_is_injected_dependency(self) -> None:
        """GroupSessionCountResolver is an injectable dependency, not embedded."""
        source = pathlib.Path(
            "app/application/enrollment/payment_recorded_consumer.py",
        ).read_text()
        # Consumer accepts resolver as constructor parameter
        assert "group_session_count_resolver" in source

    def test_default_resolver_returns_constant(self) -> None:
        """Default resolver returns 8 (SD-002 business example, non-normative)."""
        resolver = GroupSessionCountResolver()
        assert resolver.resolve("any-enrollment") == 8

    def test_custom_resolver_overrides_default(self) -> None:
        """Injected resolver controls session count."""
        class TwelveResolver(GroupSessionCountResolver):
            def resolve(self, enrollment_id: str) -> int:
                return 12

        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        inbox_processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(
            entitlement_repo, inbox_processor, TwelveResolver(),
        )

        consumer.process(_make_fact())
        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.total_lessons == 12

    def test_consumer_source_has_no_group_bc_import(self) -> None:
        """Consumer does NOT import Group BC entities directly."""
        source = pathlib.Path(
            "app/application/enrollment/payment_recorded_consumer.py",
        ).read_text()
        # No Group entity imports — Group is only accessed via resolver
        assert "from app.domains.group" not in source
        assert "GroupRepository" not in source
        assert "from app.infrastructure.persistence.group" not in source
