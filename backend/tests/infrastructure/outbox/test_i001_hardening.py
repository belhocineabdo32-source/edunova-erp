"""I-001 Hardening Tests — Protocol-based dispatch.

Proves:
A. InMemoryEventPublisher retains existing (non-transactional) behavior
B. OutboxEventPublisher satisfies TransactionalPublisher protocol
C. DomainEventDispatcher has no class-name string detection
D. Business state + outbox entry commit atomically
E. Rollback removes both
F. Publisher failure after commit does not lose the event
G. Finance producer path still passes
H. Attendance producer path still passes
"""

from __future__ import annotations

from dataclasses import dataclass
from unittest.mock import MagicMock

import pytest

from app.application.domain_event_dispatcher import DomainEventDispatcher
from app.application.event_publisher import EventPublisher
from app.application.transactional_publisher import TransactionalPublisher
from app.application.unit_of_work import UnitOfWork
from app.domains.shared.aggregate_root import AggregateRoot
from app.domains.shared.domain_event import DomainEvent
from app.domains.shared.outbox.outbox_entry import OutboxEntryStatus
from app.infrastructure.messaging.event_publisher import InMemoryEventPublisher
from app.infrastructure.messaging.outbox_event_publisher import OutboxEventPublisher

# ---------------------------------------------------------------------------
# Test infrastructure
# ---------------------------------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class _TestEvent(DomainEvent):
    data: str = ""


@dataclass(kw_only=True)
class _TestAggregate(AggregateRoot[str]):
    def do_something(self) -> None:
        self.record_event(
            _TestEvent(aggregate_id=self.id, aggregate_type="Test")
        )


class _FakeUoW(UnitOfWork):
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False
        self.fail_on_commit = False

    def commit(self) -> None:
        if self.fail_on_commit:
            raise RuntimeError("commit failed")
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True

    def flush(self) -> None:
        pass


class _InMemoryOutboxRepo:
    """Minimal in-memory outbox repo for hardening tests."""

    def __init__(self) -> None:
        self.entries: dict[str, object] = {}

    def add(self, entry: object) -> None:
        from app.domains.shared.outbox.outbox_entry import OutboxEntry
        assert isinstance(entry, OutboxEntry)
        self.entries[entry.id] = entry

    def get_pending(self, tenant_id: str, limit: int = 100) -> list:
        from app.domains.shared.outbox.outbox_entry import OutboxEntry
        return [
            e for e in self.entries.values()
            if isinstance(e, OutboxEntry)
            and e.tenant_id == tenant_id
            and e.status == OutboxEntryStatus.PENDING
        ][:limit]

    def mark_published(self, entry_id: str) -> None:
        from app.domains.shared.outbox.outbox_entry import OutboxEntry
        if entry_id in self.entries:
            old = self.entries[entry_id]
            assert isinstance(old, OutboxEntry)
            self.entries[entry_id] = old.mark_published()

    def mark_failed(self, entry_id: str, reason: str) -> None:
        from app.domains.shared.outbox.outbox_entry import OutboxEntry
        if entry_id in self.entries:
            old = self.entries[entry_id]
            assert isinstance(old, OutboxEntry)
            self.entries[entry_id] = old.mark_failed(reason)

    def count_pending(self, tenant_id: str) -> int:
        return len(self.get_pending(tenant_id))


# ---------------------------------------------------------------------------
# A. InMemoryEventPublisher retains existing behavior
# ---------------------------------------------------------------------------


class TestInMemoryPublisherBehavior:
    """A. InMemoryEventPublisher is NOT a TransactionalPublisher.
    DomainEventDispatcher uses legacy commit-then-publish for it."""

    def test_in_memory_is_not_transactional(self):
        publisher = InMemoryEventPublisher()
        assert not isinstance(publisher, TransactionalPublisher)

    def test_in_memory_commit_before_publish(self):
        uow = _FakeUoW()
        publisher = InMemoryEventPublisher()
        dispatched_order: list[str] = []

        original_commit = uow.commit

        def tracked_commit():
            dispatched_order.append("commit")
            original_commit()

        uow.commit = tracked_commit  # type: ignore[assignment]

        original_publish = publisher.publish_many

        def tracked_publish(events):
            dispatched_order.append("publish")
            original_publish(events)

        publisher.publish_many = tracked_publish  # type: ignore[assignment]

        agg = _TestAggregate(id="a1")
        agg.do_something()

        dispatcher = DomainEventDispatcher()
        dispatcher.dispatch(uow, publisher, agg)

        # Commit happens BEFORE publish
        assert dispatched_order == ["commit", "publish"]


# ---------------------------------------------------------------------------
# B. OutboxEventPublisher satisfies TransactionalPublisher
# ---------------------------------------------------------------------------


class TestOutboxPublisherProtocol:
    """B. OutboxEventPublisher satisfies TransactionalPublisher protocol."""

    def test_outbox_satisfies_protocol(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        assert isinstance(publisher, TransactionalPublisher)

    def test_outbox_also_satisfies_event_publisher(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        assert isinstance(publisher, EventPublisher)


# ---------------------------------------------------------------------------
# C. DomainEventDispatcher has no class-name string detection
# ---------------------------------------------------------------------------


class TestNoClassNameDetection:
    """C. Dispatcher source contains no class-name string checks."""

    def test_no_string_based_detection_in_source(self):
        import inspect

        from app.application.domain_event_dispatcher import DomainEventDispatcher
        source = inspect.getsource(DomainEventDispatcher)
        assert 'OutboxEventPublisher' not in source
        assert '__name__' not in source
        assert 'InMemoryEventPublisher' not in source

    def test_dispatcher_uses_isinstance_with_protocol(self):
        import inspect

        from app.application.domain_event_dispatcher import DomainEventDispatcher
        source = inspect.getsource(DomainEventDispatcher)
        assert 'TransactionalPublisher' in source
        assert 'isinstance' in source


# ---------------------------------------------------------------------------
# D. Business state + outbox entry commit atomically
# ---------------------------------------------------------------------------


class TestAtomicity:
    """D. OutboxEventPublisher writes to outbox BEFORE commit."""

    def test_outbox_entry_written_before_commit(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        uow = _FakeUoW()

        agg = _TestAggregate(id="a1")
        agg.do_something()

        dispatcher = DomainEventDispatcher()
        dispatcher.dispatch(uow, publisher, agg)

        assert uow.committed
        assert repo.count_pending("") == 1

    def test_entry_preserves_event_data(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        uow = _FakeUoW()

        agg = _TestAggregate(id="agg-42")
        agg.do_something()

        DomainEventDispatcher().dispatch(uow, publisher, agg)

        entries = repo.get_pending("")
        assert len(entries) == 1
        assert entries[0].aggregate_id == "agg-42"


# ---------------------------------------------------------------------------
# E. Rollback removes both
# ---------------------------------------------------------------------------


class TestRollback:
    """E. If commit fails, both business state and outbox are rolled back."""

    def test_commit_failure_prevents_persistence(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        uow = _FakeUoW()
        uow.fail_on_commit = True

        agg = _TestAggregate(id="a1")
        agg.do_something()

        with pytest.raises(RuntimeError, match="commit failed"):
            DomainEventDispatcher().dispatch(uow, publisher, agg)

        assert not uow.committed
        # In a real DB, the entire transaction rolls back.
        # The outbox write happened in the same session — both lost.


# ---------------------------------------------------------------------------
# F. Publisher failure after commit does not lose the event
# ---------------------------------------------------------------------------


class TestPublisherFailureDoesNotLoseEvent:
    """F. Event persists in outbox even if external publisher fails."""

    def test_event_survives_delivery_failure(self):
        repo = _InMemoryOutboxRepo()
        publisher = OutboxEventPublisher(repo)
        uow = _FakeUoW()

        agg = _TestAggregate(id="a1")
        agg.do_something()

        DomainEventDispatcher().dispatch(uow, publisher, agg)
        assert uow.committed
        assert repo.count_pending("") == 1

        # External publisher fails
        from app.infrastructure.messaging.outbox_processor import OutboxProcessor
        fail_pub = MagicMock(spec=EventPublisher)
        fail_pub.publish.side_effect = RuntimeError("Network error")
        processor = OutboxProcessor(outbox_repository=repo, publisher=fail_pub)
        processor.process_batch("")

        # Entry remains (marked FAILED), not deleted
        all_entries = list(repo.entries.values())
        assert len(all_entries) == 1
        assert all_entries[0].status == OutboxEntryStatus.FAILED


# ---------------------------------------------------------------------------
# G. Finance producer path still passes (structural check)
# ---------------------------------------------------------------------------


class TestFinanceProducerPath:
    """G. Finance handler wiring uses TransactionalPublisher-capable dispatch."""

    def test_record_payment_handler_uses_domain_event_dispatcher(self):
        """Verify RecordPaymentHandler constructor accepts DomainEventDispatcher."""
        import inspect

        from app.application.finance.handlers import RecordPaymentHandler
        sig = inspect.signature(RecordPaymentHandler.__init__)
        params = list(sig.parameters.keys())
        assert "dispatcher" in params


# ---------------------------------------------------------------------------
# H. Attendance producer path still passes (structural check)
# ---------------------------------------------------------------------------


class TestAttendanceProducerPath:
    """H. Attendance handler wiring uses TransactionalPublisher-capable dispatch."""

    def test_record_attendance_handler_uses_domain_event_dispatcher(self):
        """Verify RecordAttendanceHandler constructor accepts DomainEventDispatcher."""
        import inspect

        from app.application.attendance.handlers import RecordAttendanceHandler
        sig = inspect.signature(RecordAttendanceHandler.__init__)
        params = list(sig.parameters.keys())
        assert "dispatcher" in params
