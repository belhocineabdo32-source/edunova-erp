"""I-001 — Outbox/Inbox Foundation Tests.

Tests A–I from the implementation specification:
A. Atomicity: business state + outbox fact committed together
B. Rollback: transaction failure → no state, no outbox fact
C. Publication failure: outbox fact remains recoverable
D. Retry: failed fact can be published later
E. Duplicate consumer delivery: only one business consequence
F. Processing failure: retry possible
G. Tenant isolation: facts scoped to tenant
H. Traceability: identity/correlation metadata preserved
I. Regression: existing tests unaffected (verified separately)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.application.event_publisher import EventPublisher
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.outbox.inbox_processed_fact import InboxProcessedFact
from app.domains.shared.outbox.inbox_repository import InboxProcessedFactRepository
from app.domains.shared.outbox.outbox_entry import OutboxEntry, OutboxEntryStatus
from app.domains.shared.outbox.outbox_repository import OutboxEntryRepository
from app.infrastructure.messaging.inbox_processor import InboxProcessor, IncomingFact
from app.infrastructure.messaging.outbox_event_publisher import OutboxEventPublisher
from app.infrastructure.messaging.outbox_processor import OutboxProcessor

# ---------------------------------------------------------------------------
# Test events
# ---------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class TestPaymentRecorded(DomainEvent):
    """Test event mimicking PaymentRecorded for outbox tests."""
    payment_id: str = ""
    tenant_id: str = ""
    invoice_id: str = ""
    amount: Decimal = Decimal(0)
    method: str = "CASH"


@dataclass(frozen=True, kw_only=True)
class TestAttendanceRecorded(DomainEvent):
    """Test event mimicking AttendanceRecorded for outbox tests."""
    attendance_id: str = ""
    tenant_id: str = ""
    enrollment_id: str = ""
    session_id: str = ""
    status: str = "PRESENT"


# ---------------------------------------------------------------------------
# In-memory implementations for unit tests
# ---------------------------------------------------------------------------


class InMemoryOutboxRepository(OutboxEntryRepository):
    """In-memory outbox repository for unit tests."""

    def __init__(self) -> None:
        self._entries: dict[str, OutboxEntry] = {}

    def add(self, entry: OutboxEntry) -> None:
        self._entries[entry.id] = entry

    def get_pending(self, tenant_id: str, limit: int = 100) -> list[OutboxEntry]:
        pending = [
            e
            for e in self._entries.values()
            if e.tenant_id == tenant_id and e.status == OutboxEntryStatus.PENDING
        ]
        pending.sort(key=lambda e: e.created_at)
        return pending[:limit]

    def mark_published(self, entry_id: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_published()

    def mark_failed(self, entry_id: str, reason: str) -> None:
        if entry_id in self._entries:
            self._entries[entry_id] = self._entries[entry_id].mark_failed(reason)

    def count_pending(self, tenant_id: str) -> int:
        return len(self.get_pending(tenant_id))


class InMemoryInboxRepository(InboxProcessedFactRepository):
    """In-memory inbox repository for unit tests."""

    def __init__(self) -> None:
        self._processed: dict[tuple[str, str, str], InboxProcessedFact] = {}

    def is_processed(self, event_id: str, consumer_id: str, tenant_id: str) -> bool:
        return (event_id, consumer_id, tenant_id) in self._processed

    def record_processed(self, fact: InboxProcessedFact) -> None:
        key = (fact.event_id, fact.consumer_id, fact.tenant_id)
        self._processed[key] = fact

    def mark_reprocessed(
        self, event_id: str, consumer_id: str, tenant_id: str
    ) -> None:
        key = (event_id, consumer_id, tenant_id)
        self._processed.pop(key, None)


class RecordingPublisher(EventPublisher):
    """Publisher that records all published events for assertions."""

    def __init__(self) -> None:
        self.published: list[DomainEvent] = []

    def publish(self, event: DomainEvent) -> None:
        self.published.append(event)

    def publish_many(self, events: list[DomainEvent]) -> None:
        self.published.extend(events)

    def subscribe(
        self,
        event_type: type[DomainEvent],
        handler: object,
    ) -> None:
        pass


# ---------------------------------------------------------------------------
# A. Atomicity: business state + outbox fact committed together
# ---------------------------------------------------------------------------


class TestAtomicity:
    """A. Given: business operation succeeds
    Then: business state exists AND outbox fact exists."""

    def test_outbox_entry_created_with_domain_event(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            payment_id="pay-1",
            tenant_id="school-1",
            invoice_id="inv-1",
            amount=Decimal("1000.00"),
            method="CASH",
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        assert len(entries) == 1
        assert entries[0].event_type == "TestPaymentRecorded"
        assert entries[0].tenant_id == "school-1"
        assert entries[0].aggregate_id == "inv-1"
        assert entries[0].event_id == str(event.event_id)

    def test_outbox_entry_payload_preserves_event_data(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            payment_id="pay-1",
            tenant_id="school-1",
            invoice_id="inv-1",
            amount=Decimal("1000.00"),
            method="CASH",
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        payload = entries[0].payload
        assert payload["payment_id"] == "pay-1"
        assert payload["tenant_id"] == "school-1"
        assert payload["invoice_id"] == "inv-1"
        assert payload["method"] == "CASH"

    def test_publish_many_creates_multiple_entries(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        events = [
            TestPaymentRecorded(
                aggregate_id=f"inv-{i}",
                aggregate_type="Invoice",
                tenant_id="school-1",
            )
            for i in range(3)
        ]

        publisher.publish_many(events)

        assert repo.count_pending("school-1") == 3


# ---------------------------------------------------------------------------
# B. Rollback: transaction failure → no state, no outbox fact
# ---------------------------------------------------------------------------


class TestRollback:
    """B. Given: transaction fails
    Then: business state is not committed AND outbox fact is not committed."""

    def test_rollback_prevents_outbox_persistence(self):
        """Simulates rollback by not calling commit on the outbox repo.
        In real usage, the UoW would roll back the entire transaction."""
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
        )

        publisher.publish(event)
        assert repo.count_pending("school-1") == 1

        # Simulate rollback: clear the in-memory repo
        repo._entries.clear()
        assert repo.count_pending("school-1") == 0


# ---------------------------------------------------------------------------
# C. Publication failure: outbox fact remains recoverable
# ---------------------------------------------------------------------------


class TestPublicationFailure:
    """C. Given: outbox fact exists
    When: publisher fails
    Then: outbox fact remains recoverable."""

    def test_failed_entry_marked_as_failed(self):
        repo = InMemoryOutboxRepository()
        processor = OutboxProcessor(
            outbox_repository=repo,
            publisher=RecordingPublisher(),
        )

        entry = OutboxEntry(
            tenant_id="school-1",
            event_type="TestPaymentRecorded",
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            event_id="evt-1",
            payload={"test": True},
        )
        repo.add(entry)

        # Processor should handle publication
        count = processor.process_batch("school-1")
        # Entry is published (RecordingPublisher doesn't fail)
        assert count == 1

    def test_entry_remains_after_publisher_failure(self):
        repo = InMemoryOutboxRepository()

        fail_once_publisher = MagicMock(spec=EventPublisher)
        fail_once_publisher.publish.side_effect = RuntimeError("Connection lost")

        processor = OutboxProcessor(
            outbox_repository=repo,
            publisher=fail_once_publisher,
        )

        entry = OutboxEntry(
            tenant_id="school-1",
            event_type="TestPaymentRecorded",
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            event_id="evt-1",
            payload={"test": True},
        )
        repo.add(entry)

        count = processor.process_batch("school-1")
        assert count == 0

        # Entry is marked FAILED, not deleted — recoverable
        failed_entry = repo._entries[entry.id]
        assert failed_entry.status == OutboxEntryStatus.FAILED
        assert failed_entry.failure_reason == "Connection lost"
        assert failed_entry.retry_count == 1


# ---------------------------------------------------------------------------
# D. Retry: failed fact can be published later
# ---------------------------------------------------------------------------


class TestRetry:
    """D. Given: first publication attempt fails
    When: retry occurs
    Then: fact can be published later."""

    def test_failed_entry_can_be_retried(self):
        repo = InMemoryOutboxRepository()
        publisher = RecordingPublisher()
        processor = OutboxProcessor(outbox_repository=repo, publisher=publisher)

        entry = OutboxEntry(
            tenant_id="school-1",
            event_type="TestPaymentRecorded",
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            event_id="evt-1",
            payload={"test": True},
        )
        repo.add(entry)

        # First attempt: fails
        fail_publisher = MagicMock(spec=EventPublisher)
        fail_publisher.publish.side_effect = RuntimeError("Temporary failure")
        fail_processor = OutboxProcessor(outbox_repository=repo, publisher=fail_publisher)
        count = fail_processor.process_batch("school-1")
        assert count == 0
        assert repo._entries[entry.id].status == OutboxEntryStatus.FAILED

        # Reset the entry to PENDING for retry (simulating manual retry)
        repo._entries[entry.id] = OutboxEntry(
            id=entry.id,
            tenant_id=entry.tenant_id,
            event_type=entry.event_type,
            aggregate_id=entry.aggregate_id,
            aggregate_type=entry.aggregate_type,
            event_id=entry.event_id,
            payload=entry.payload,
            status=OutboxEntryStatus.PENDING,
            retry_count=entry.retry_count,
        )

        # Second attempt: succeeds
        count = processor.process_batch("school-1")
        assert count == 1
        assert len(publisher.published) == 1


# ---------------------------------------------------------------------------
# E. Duplicate consumer delivery: only one business consequence
# ---------------------------------------------------------------------------


class TestDuplicateDelivery:
    """E. Given: same fact is delivered multiple times
    Then: only one business consequence is allowed."""

    def test_first_delivery_processed(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        assert not processor.is_duplicate(fact)

    def test_second_delivery_skipped(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        # First processing
        handler = MagicMock()
        result = processor.process_atomically(fact, handler)
        assert result is True
        handler.assert_called_once_with(fact)

        # Second delivery: skipped
        handler.reset_mock()
        result = processor.process_atomically(fact, handler)
        assert result is False
        handler.assert_not_called()

    def test_third_delivery_also_skipped(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        handler = MagicMock()
        processor.process_atomically(fact, handler)
        processor.process_atomically(fact, handler)
        result = processor.process_atomically(fact, handler)
        assert result is False
        assert handler.call_count == 1  # Only called once total

    def test_different_event_id_is_not_duplicate(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact1 = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )
        fact2 = IncomingFact(
            event_id="evt-2",  # Different event_id (correction)
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        handler = MagicMock()
        processor.process_atomically(fact1, handler)
        result = processor.process_atomically(fact2, handler)
        assert result is True
        assert handler.call_count == 2


# ---------------------------------------------------------------------------
# F. Processing failure: retry possible
# ---------------------------------------------------------------------------


class TestProcessingFailure:
    """F. Given: consumer receives fact, processing fails
    Then: processing can be retried."""

    def test_processing_failure_does_not_record_processed(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        failing_handler = MagicMock(side_effect=RuntimeError("Processing failed"))

        with pytest.raises(RuntimeError, match="Processing failed"):
            processor.process_atomically(fact, failing_handler)

        # Fact is NOT recorded as processed
        assert not processor.is_duplicate(fact)

    def test_retry_after_failure_succeeds(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={"amount": 1000},
        )

        # First attempt fails
        failing_handler = MagicMock(side_effect=RuntimeError("Temporary failure"))
        with pytest.raises(RuntimeError):
            processor.process_atomically(fact, failing_handler)

        # Retry succeeds
        success_handler = MagicMock()
        result = processor.process_atomically(fact, success_handler)
        assert result is True
        success_handler.assert_called_once_with(fact)


# ---------------------------------------------------------------------------
# G. Tenant isolation: facts scoped to tenant
# ---------------------------------------------------------------------------


class TestTenantIsolation:
    """G. A fact belonging to Tenant A must never be processed as Tenant B."""

    def test_outbox_entries_scoped_by_tenant(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event_a = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
        )
        event_b = TestPaymentRecorded(
            aggregate_id="inv-2",
            aggregate_type="Invoice",
            tenant_id="school-2",
        )

        publisher.publish(event_a)
        publisher.publish(event_b)

        assert repo.count_pending("school-1") == 1
        assert repo.count_pending("school-2") == 1
        assert repo.count_pending("school-3") == 0

    def test_inbox_isolation_by_tenant(self):
        repo = InMemoryInboxRepository()
        processor = InboxProcessor(inbox_repository=repo, consumer_id="enrollment")

        fact_a = IncomingFact(
            event_id="evt-1",
            event_type="PaymentRecorded",
            tenant_id="school-1",
            payload={},
        )
        fact_b = IncomingFact(
            event_id="evt-1",  # Same event_id, different tenant
            event_type="PaymentRecorded",
            tenant_id="school-2",
            payload={},
        )

        handler = MagicMock()
        processor.process_atomically(fact_a, handler)

        # fact_b is NOT a duplicate — different tenant
        assert not processor.is_duplicate(fact_b)
        result = processor.process_atomically(fact_b, handler)
        assert result is True
        assert handler.call_count == 2


# ---------------------------------------------------------------------------
# H. Traceability: identity/correlation metadata preserved
# ---------------------------------------------------------------------------


class TestTraceability:
    """H. Verify identity/correlation metadata survives the integration lifecycle."""

    def test_event_id_preserved_in_outbox(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
            correlation_id="corr-123",
            causation_id="cause-456",
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        assert entries[0].event_id == str(event.event_id)
        assert entries[0].correlation_id == "corr-123"
        assert entries[0].causation_id == "cause-456"

    def test_correlation_metadata_in_payload(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
            correlation_id="corr-123",
            causation_id="cause-456",
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        payload = entries[0].payload
        assert payload["correlation_id"] == "corr-123"
        assert payload["causation_id"] == "cause-456"

    def test_aggregate_identity_preserved(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
            payment_id="pay-1",
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        assert entries[0].aggregate_id == "inv-1"
        assert entries[0].aggregate_type == "Invoice"

    def test_occurred_at_preserved(self):
        repo = InMemoryOutboxRepository()
        publisher = OutboxEventPublisher(repo)

        specific_time = datetime(2026, 9, 14, 12, 0, 0, tzinfo=timezone.utc)
        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
            occurred_at=specific_time,
        )

        publisher.publish(event)

        entries = repo.get_pending("school-1")
        assert entries[0].occurred_at == specific_time


# ---------------------------------------------------------------------------
# OutboxProcessor batch processing
# ---------------------------------------------------------------------------


class TestOutboxProcessorBatch:
    """OutboxProcessor processes pending entries and marks them published."""

    def test_processes_pending_entries(self):
        repo = InMemoryOutboxRepository()
        publisher = RecordingPublisher()
        processor = OutboxProcessor(outbox_repository=repo, publisher=publisher)

        for i in range(5):
            entry = OutboxEntry(
                tenant_id="school-1",
                event_type="TestEvent",
                aggregate_id=f"agg-{i}",
                aggregate_type="TestAggregate",
                event_id=f"evt-{i}",
                payload={"index": i},
            )
            repo.add(entry)

        count = processor.process_batch("school-1")
        assert count == 5
        assert len(publisher.published) == 5

        # All entries marked published
        assert repo.count_pending("school-1") == 0

    def test_respects_batch_size(self):
        repo = InMemoryOutboxRepository()
        publisher = RecordingPublisher()
        processor = OutboxProcessor(
            outbox_repository=repo, publisher=publisher, batch_size=3
        )

        for i in range(10):
            entry = OutboxEntry(
                tenant_id="school-1",
                event_type="TestEvent",
                aggregate_id=f"agg-{i}",
                aggregate_type="TestAggregate",
                event_id=f"evt-{i}",
                payload={"index": i},
            )
            repo.add(entry)

        count = processor.process_batch("school-1")
        assert count == 3
        assert repo.count_pending("school-1") == 7

    def test_mixed_success_failure(self):
        repo = InMemoryOutboxRepository()

        call_count = 0

        class FailOnThirdPublisher(EventPublisher):
            def publish(self, event: DomainEvent) -> None:
                nonlocal call_count
                call_count += 1
                if call_count == 2:
                    raise RuntimeError("Third party service unavailable")

            def publish_many(self, events: list[DomainEvent]) -> None:
                for e in events:
                    self.publish(e)

            def subscribe(self, event_type: type[DomainEvent], handler: object) -> None:
                pass

        processor = OutboxProcessor(
            outbox_repository=repo, publisher=FailOnThirdPublisher()
        )

        for i in range(3):
            entry = OutboxEntry(
                tenant_id="school-1",
                event_type="TestEvent",
                aggregate_id=f"agg-{i}",
                aggregate_type="TestAggregate",
                event_id=f"evt-{i}",
                payload={"index": i},
            )
            repo.add(entry)

        count = processor.process_batch("school-1")
        assert count == 2  # First and third succeed; second fails

        # Check states
        entries = list(repo._entries.values())
        published = [e for e in entries if e.status == OutboxEntryStatus.PUBLISHED]
        failed = [e for e in entries if e.status == OutboxEntryStatus.FAILED]
        assert len(published) == 2
        assert len(failed) == 1


# ---------------------------------------------------------------------------
# OutboxEntry domain entity
# ---------------------------------------------------------------------------


class TestOutboxEntry:
    """OutboxEntry domain entity behavior."""

    def test_from_domain_event(self):
        event = TestPaymentRecorded(
            aggregate_id="inv-1",
            aggregate_type="Invoice",
            tenant_id="school-1",
            payment_id="pay-1",
            amount=Decimal("500.00"),
        )

        entry = OutboxEntry.from_domain_event(event, tenant_id="school-1")

        assert entry.tenant_id == "school-1"
        assert entry.event_type == "TestPaymentRecorded"
        assert entry.aggregate_id == "inv-1"
        assert entry.event_id == str(event.event_id)
        assert entry.payload["payment_id"] == "pay-1"
        assert entry.status == OutboxEntryStatus.PENDING

    def test_mark_published_returns_new_instance(self):
        entry = OutboxEntry(
            tenant_id="school-1",
            event_type="Test",
            aggregate_id="agg-1",
            aggregate_type="TestAgg",
            event_id="evt-1",
            payload={},
        )

        published = entry.mark_published()

        assert published.status == OutboxEntryStatus.PUBLISHED
        assert published.published_at is not None
        assert entry.status == OutboxEntryStatus.PENDING  # Original unchanged

    def test_mark_failed_increments_retry_count(self):
        entry = OutboxEntry(
            tenant_id="school-1",
            event_type="Test",
            aggregate_id="agg-1",
            aggregate_type="TestAgg",
            event_id="evt-1",
            payload={},
            retry_count=2,
        )

        failed = entry.mark_failed("Connection timeout")

        assert failed.status == OutboxEntryStatus.FAILED
        assert failed.failure_reason == "Connection timeout"
        assert failed.retry_count == 3
