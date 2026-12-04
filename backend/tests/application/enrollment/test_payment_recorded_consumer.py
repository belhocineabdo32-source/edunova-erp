"""I-002 — PaymentRecordedConsumer tests.

Covers: idempotent processing via InboxProcessor, LessonEntitlement
creation on PaymentRecorded, duplicate suppression, enrichment
verification (enrollment_id on PaymentRecorded).
"""

from __future__ import annotations

from app.application.enrollment.payment_recorded_consumer import (
    CONSUMER_ID,
    GroupSessionCountResolver,
    PaymentRecordedConsumer,
)
from app.domains.enrollment.entities.lesson_entitlement import LessonEntitlement
from app.domains.enrollment.repositories.lesson_entitlement_repository import (
    LessonEntitlementRepository,
)
from app.domains.shared.identifier import LessonEntitlementId
from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact

TENANT = "school-1"
ENROLLMENT_ID = "enr-1"
PAYMENT_ID = "pay-1"


class _FakeInboxRepo(InboxProcessedFactRepository):
    """In-memory inbox for testing."""

    def __init__(self) -> None:
        self._processed: dict[tuple[str, str, str], InboxProcessedFact] = {}

    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        return (event_id, consumer_id, tenant_id) in self._processed

    def record_processed(self, fact: InboxProcessedFact) -> None:
        key = (fact.event_id, fact.consumer_id, fact.tenant_id)
        self._processed[key] = fact

    def mark_reprocessed(self, event_id: str, consumer_id: str, tenant_id: str) -> None:
        key = (event_id, consumer_id, tenant_id)
        self._processed.pop(key, None)


class _FakeEntitlementRepo(LessonEntitlementRepository):
    """In-memory entitlement repo for testing."""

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

    def remove(self, entitlement: LessonEntitlement) -> None:
        self._rows.pop(str(entitlement.id), None)

    def exists(self, **filters):
        return False


def _make_fact(**kw) -> IncomingFact:
    defaults = {
        "event_id": "evt-1",
        "event_type": "PaymentRecorded",
        "tenant_id": TENANT,
        "payload": {
            "payment_id": PAYMENT_ID,
            "tenant_id": TENANT,
            "invoice_id": "inv-1",
            "enrollment_id": ENROLLMENT_ID,
            "amount": "1750.00",
            "method": "CASH",
            "reference": None,
            "paid_at": "2026-09-14T10:00:00+00:00",
            "event_version": 2,
        },
    }
    defaults.update(kw)
    return IncomingFact(**defaults)


class TestPaymentRecordedConsumerCreation:
    """LessonEntitlement is created on PaymentRecorded."""

    def test_creates_entitlement(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact = _make_fact()
        result = consumer.process(fact)

        assert result is True
        assert len(entitlement_repo._rows) == 1
        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.enrollment_id == ENROLLMENT_ID
        assert entitlement.total_lessons == 8  # Default from resolver

    def test_entitlement_scoped_to_enrollment(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact = _make_fact()
        consumer.process(fact)

        # SD-013 / SD-014: entitlement scoped to enrollment
        found = entitlement_repo.get_by_enrollment_id(ENROLLMENT_ID)
        assert found is not None
        assert found.enrollment_id == ENROLLMENT_ID


class TestPaymentRecordedConsumerIdempotency:
    """InboxProcessor ensures duplicate events are silently ignored."""

    def test_duplicate_event_suppressed(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact = _make_fact()
        result1 = consumer.process(fact)
        result2 = consumer.process(fact)

        assert result1 is True
        assert result2 is False  # Duplicate suppressed
        assert len(entitlement_repo._rows) == 1  # Only one entitlement created

    def test_different_event_ids_processed(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact1 = _make_fact(event_id="evt-1")
        fact2 = _make_fact(event_id="evt-2")

        consumer.process(fact1)
        consumer.process(fact2)

        # Two different events → two entitlements (but SD-013/014 says
        # at most one per enrollment, so the second should be idempotent
        # at the business level even if not at the inbox level).
        # For I-002 minimum scope, the consumer checks for existing
        # entitlement and skips if one exists.
        assert len(entitlement_repo._rows) == 1


class TestPaymentRecordedConsumerSessionCount:
    """ADR-047 R-1: total_lessons from Group session-configuration input."""

    def test_default_session_count(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact = _make_fact()
        consumer.process(fact)

        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.total_lessons == 8  # SD-002 business example

    def test_custom_resolver(self) -> None:
        class CustomResolver(GroupSessionCountResolver):
            def resolve(self, enrollment_id: str) -> int:
                return 12

        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(
            entitlement_repo, processor, CustomResolver(),
        )

        fact = _make_fact()
        consumer.process(fact)

        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.total_lessons == 12


class TestPaymentRecordedConsumerEnrichment:
    """I-002: PaymentRecorded carries enrollment_id."""

    def test_enrollment_id_from_payload(self) -> None:
        entitlement_repo = _FakeEntitlementRepo()
        inbox_repo = _FakeInboxRepo()
        processor = InboxProcessor(inbox_repo, CONSUMER_ID)
        consumer = PaymentRecordedConsumer(entitlement_repo, processor)

        fact = _make_fact(
            payload={
                "payment_id": "pay-42",
                "tenant_id": TENANT,
                "invoice_id": "inv-42",
                "enrollment_id": "enr-42",
                "amount": "1750.00",
                "method": "CASH",
                "reference": None,
                "paid_at": "2026-09-14T10:00:00+00:00",
                "event_version": 2,
            },
        )
        consumer.process(fact)

        entitlement = next(iter(entitlement_repo._rows.values()))
        assert entitlement.enrollment_id == "enr-42"
